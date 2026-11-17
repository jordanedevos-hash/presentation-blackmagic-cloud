"""Bake a camera move (moves.py) onto a Blender camera as keyframes."""

import json
import math

import bpy
from mathutils import Euler, Quaternion, Vector, noise

from . import moves as M

SHOTS_COLLECTION = "BD_Shots"


def look_rotation(pos: Vector, aim: Vector, roll: float, yaw_hint: float, prev: Euler | None) -> Euler:
    d = aim - pos
    if d.length < 1e-6:
        d = Vector((0.0, 1.0, 0.0))
    dn = d.normalized()
    if abs(dn.z) > 0.999:
        # Looking straight down/up: to_track_quat is undefined, build it by hand.
        base = Euler((0.0 if dn.z < 0 else math.pi, 0.0, yaw_hint)).to_quaternion()
    else:
        base = dn.to_track_quat("-Z", "Y")
    q = base @ Quaternion((0.0, 0.0, 1.0), roll)
    return q.to_euler("XYZ", prev) if prev is not None else q.to_euler("XYZ")


def shots_collection(scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(SHOTS_COLLECTION)
    if col is None:
        col = bpy.data.collections.new(SHOTS_COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def shot_cameras(scene):
    col = bpy.data.collections.get(SHOTS_COLLECTION)
    if col is None:
        return []
    cams = [o for o in col.objects if o.type == "CAMERA"]
    return sorted(cams, key=lambda o: o.name)


def next_shot_name(scene, move_label: str) -> str:
    n = len(shot_cameras(scene)) + 1
    while True:
        name = f"SH{n * 10:03d}_{move_label}"
        if name not in bpy.data.objects:
            return name
        n += 1


def subject_sampler(scene, obj, frame_start, frame_end):
    """Return f(t) -> world position of ``obj`` (sampled per frame) if animated."""
    if obj is None or obj.animation_data is None or obj.animation_data.action is None:
        return None
    cur = scene.frame_current
    samples = []
    for f in range(frame_start, frame_end + 1):
        scene.frame_set(f)
        samples.append(obj.matrix_world.translation.copy())
    scene.frame_set(cur)
    n = len(samples) - 1

    def at(t):
        x = min(max(t, 0.0), 1.0) * n
        i = int(x)
        if i >= n:
            return samples[n].copy()
        return samples[i].lerp(samples[i + 1], x - i)

    return at


def bake(scene, cam_obj, move: M.Move, ctx: M.MoveContext, ease_mode: str, shake: float,
         frame_start: int, frame_end: int):
    cam_obj.animation_data_clear()
    if cam_obj.data.animation_data:
        cam_obj.data.animation_data_clear()
    cam_obj.rotation_mode = "XYZ"

    prefs = bpy.context.preferences.edit
    old_interp = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    span = max(1, frame_end - frame_start)
    seed = Vector((sum(map(ord, cam_obj.name)) % 997, 13.0, 71.0))  # deterministic
    prev = None
    lens_values = []
    try:
        for f in range(frame_start, frame_end + 1):
            raw_t = (f - frame_start) / span
            t = raw_t if move.own_timing else M.ease(raw_t, ease_mode)
            pose = move.fn(t, ctx)
            pos = pose.pos
            rot = look_rotation(pos, pose.aim, pose.roll, pose.yaw_hint, prev)
            if shake > 0.0:
                # Handheld feel: low-frequency smooth noise on position + rotation.
                p = seed + Vector((raw_t * span / 12.0, 0.0, 0.0))
                n1 = noise.noise_vector(p)
                n2 = noise.noise_vector(p + Vector((0.0, 40.0, 0.0)))
                pos = pos + n1 * 0.06 * shake
                rot = Euler((rot.x + n2.x * 0.02 * shake, rot.y + n2.y * 0.015 * shake,
                             rot.z + n2.z * 0.02 * shake), "XYZ")
            prev = rot
            cam_obj.location = pos
            cam_obj.rotation_euler = rot
            cam_obj.data.lens = max(1.0, pose.lens)
            lens_values.append(cam_obj.data.lens)
            cam_obj.keyframe_insert("location", frame=f)
            cam_obj.keyframe_insert("rotation_euler", frame=f)
            cam_obj.data.keyframe_insert("lens", frame=f)
    finally:
        prefs.keyframe_new_interpolation_type = old_interp
    return min(lens_values), max(lens_values), lens_values[0], lens_values[-1]


def store_params(cam_obj, params: dict):
    cam_obj["bd_params"] = json.dumps(params)


def load_params(cam_obj) -> dict:
    try:
        return json.loads(cam_obj.get("bd_params", "{}"))
    except (TypeError, ValueError):
        return {}
