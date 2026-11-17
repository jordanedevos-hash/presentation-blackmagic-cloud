"""Turn an engine Film into a Blender scene: set, pills/props, one camera per shot, baked keys.

Engine coordinates are Y-up (x, y, z); Blender is Z-up: (x, y, z)_engine -> (x, -z, y)_blender.
An optional placement (anchor location + yaw) puts the whole film anywhere in the world.
"""

from __future__ import annotations

import json
import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from ..engine.core import V
from ..engine.film import ASPECTS, Film
from . import geometry as G
from .sets import build_set

COLL_SET, COLL_CAST, COLL_SHOTS = "BD_Set", "BD_Cast", "BD_Shots"
RENDER_WIDTH = 1280


def to_bl(v):
    return Vector((v.x, -v.z, v.y))


class Placement:
    def __init__(self, loc=(0, 0, 0), yaw=0.0):
        self.m = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(yaw, 4, "Z")
        self.yaw = yaw

    def p(self, v):
        return self.m @ to_bl(v)


def _collection(scene, name, clear=True):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    if clear:
        for o in list(col.objects):
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data is not None and getattr(data, "users", 1) == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
    return col


def look_rotation(pos: Vector, target: Vector, roll: float, shake, prev: Euler | None):
    d = target - pos
    if d.length < 1e-9:
        d = Vector((0, 1, 0))
    dn = d.normalized()
    if abs(dn.z) > 0.999:
        h = Vector((d.x, d.y))
        yaw = math.atan2(-h.x, h.y) if h.length > 1e-9 else (prev.z if prev else 0.0)
        base = Euler((0.0 if dn.z < 0 else math.pi, 0.0, yaw)).to_quaternion()
    else:
        base = dn.to_track_quat("-Z", "Y")
    q = base @ Quaternion((0, 0, 1), -roll)
    if shake and (shake[0] or shake[1]):
        q = q @ Euler((shake[1], shake[0], 0)).to_quaternion()
    return q.to_euler("XYZ", prev) if prev is not None else q.to_euler("XYZ")


def frames(film: Film, t0: float, t1: float):
    fps = film.fps
    f0 = int(round(t0 * fps)) + 1
    f1 = int(round(t1 * fps)) + 1
    for f in range(f0, f1 + 1):
        yield f, (f - 1) / fps


class _LinearKeys:
    def __enter__(self):
        self.prefs = bpy.context.preferences.edit
        self.old = self.prefs.keyframe_new_interpolation_type
        self.prefs.keyframe_new_interpolation_type = "LINEAR"

    def __exit__(self, *exc):
        self.prefs.keyframe_new_interpolation_type = self.old
        return False


def setup_render(scene, film: Film, look="CLAY"):
    a = ASPECTS.get(film.aspect, 16 / 9)
    w = RENDER_WIDTH if a >= 1 else int(round(RENDER_WIDTH * a / 2) * 2)
    h = int(round(w / a / 2) * 2) if a >= 1 else RENDER_WIDTH
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.fps, scene.render.fps_base = film.fps, 1.0
    scene.frame_start = 1
    scene.frame_end = int(round(film.duration * film.fps))
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL" if look != "RANDOM" else "RANDOM"
    sh.show_shadows = True
    sh.shadow_intensity = 0.55
    sh.show_cavity = True
    sh.cavity_type = "WORLD"
    sh.show_object_outline = False
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.80, 0.82, 0.85)  # a plain pale sky
    scene.display.render_aa = "8"
    scene.unit_settings.system = "METRIC"


def build_film(film: Film, scene=None, placement: Placement | None = None, look="CLAY", seed=7):
    """Build everything for `film` in `scene` (default: the current scene). Returns the shot cameras."""
    scene = scene or bpy.context.scene
    P = placement or Placement()
    setup_render(scene, film, look)

    # ---------------------------------------------------------------- set
    col_set = _collection(scene, COLL_SET)
    bm, floor_z = build_set(film.set_name, film.set_options.get("seed", seed), film.set_options.get("scale", 1.0))
    mats = [G.grey("set"), G.grey("light"), G.grey("light"), G.grey("dark")]
    set_obj = G.mesh_object(f"BD_Set_{film.set_name}", bm, mats, col_set)
    set_obj.matrix_world = P.m
    import bmesh
    gb = bmesh.new()
    bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=600.0)
    ground = G.mesh_object("BD_Ground", gb, [G.grey("ground")], col_set)
    ground.matrix_world = P.m
    ground.location.z += (floor_z or 0.0) - 0.002
    for i, o in enumerate(film.objects):  # extra set pieces (template blocks, user boxes)
        ob = bmesh.new()
        w, h, d = o["size"]
        model = "cylinder" if o.get("type") == "cylinder" else "block"
        G.build_prop(ob, model, [w, h, d])
        obj = G.mesh_object(f"BD_Piece_{o.get('label', i)}", ob, [G.grey("light")], col_set)
        at = o["at"]
        base = to_bl(V(at[0], at[1] if len(at) == 3 else 0.0, at[-1]))
        obj.matrix_world = P.m @ Matrix.Translation(base) @ Matrix.Rotation(math.radians(o.get("yaw", 0)), 4, "Z")

    # ---------------------------------------------------------------- cast
    col_cast = _collection(scene, COLL_CAST)
    W = film.clock
    with _LinearKeys():
        for a in film.actors:
            if a.kind == "human":
                obj = G.pill_object(f"BD_{a.id}", a.tint, col_cast, a.height)
            else:
                model = a.spec.get("model", "glider" if a.kind == "flyer" else "block")
                size = a.size or [1, 1, 1]
                obj = G.prop_object(f"BD_{a.id}", model, size, a.tint, col_cast)
            obj["bd_actor"] = json.dumps({"id": a.id, "name": a.name, "kind": a.kind, "tint": a.tint,
                                          "model": a.spec.get("model")})
            obj.rotation_mode = "XYZ"
            prev = None
            for f, t in frames(film, 0, film.duration):
                w = W(t)
                p = a.pos(w)
                yaw = a.yaw(w) + P.yaw
                fall = a.act("fall", w) if a.kind == "human" else 0.0
                rot = Euler((-math.pi / 2 * fall, 0, yaw), "XYZ")
                if prev is not None:
                    rot.make_compatible(prev)
                prev = rot
                obj.location = P.p(p) + Vector((0, 0, 0.0))
                obj.rotation_euler = rot
                if a.kind == "human":
                    lad = a.ladder(w, skip=("fall",))
                    obj.scale = (1, 1, max(0.3, lad["top"] / a.height))
                    obj.keyframe_insert("scale", frame=f)
                obj.keyframe_insert("location", frame=f)
                obj.keyframe_insert("rotation_euler", frame=f)

    # ---------------------------------------------------------------- cameras
    col_shots = _collection(scene, COLL_SHOTS)
    for m in list(scene.timeline_markers):
        if m.name.startswith("SH"):
            scene.timeline_markers.remove(m)
    cams = []
    with _LinearKeys():
        for i, s in enumerate(film.shots):
            data = bpy.data.cameras.new(f"SH{i + 1:02d}")
            data.sensor_fit = "HORIZONTAL"
            data.sensor_width = 36.0
            data.clip_start, data.clip_end = 0.05, 3000.0
            data.show_passepartout = True
            data.passepartout_alpha = 0.9
            name = f"SH{i + 1:02d}_{(s.label or 'shot').replace(' ', '_')[:40]}"
            cam = bpy.data.objects.new(name, data)
            col_shots.objects.link(cam)
            cam.rotation_mode = "XYZ"
            cam["bd_shot"] = json.dumps({"index": i, "start": s.start, "end": s.end, "label": s.label, "rig": s.rig,
                                         "size": s.size, "size_end": s.size_end})
            prev = None
            # one frame of margin either side so a cut never shows an unkeyed pose
            for f, t in frames(film, max(0.0, s.start - 1 / film.fps), min(film.duration, s.end + 1 / film.fps)):
                c = s.cam(t)
                pos, tgt = P.p(c.pos), P.p(c.target)
                rot = look_rotation(pos, tgt, c.roll, c.shake, prev)
                prev = rot
                cam.location = pos
                cam.rotation_euler = rot
                data.lens = max(1.0, c.mm)
                cam.keyframe_insert("location", frame=f)
                cam.keyframe_insert("rotation_euler", frame=f)
                data.keyframe_insert("lens", frame=f)
            mk = scene.timeline_markers.new(f"SH{i + 1:02d}", frame=int(round(s.start * film.fps)) + 1)
            mk.camera = cam
            cams.append(cam)
    scene.camera = cams[0] if cams else None
    scene["bd_film"] = json.dumps({"title": film.title, "template": film.template.id if film.template else None,
                                   "aspect": film.aspect, "fps": film.fps, "duration": film.duration,
                                   "set": film.set_name})
    scene.frame_set(1)
    return cams
