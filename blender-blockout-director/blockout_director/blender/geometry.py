"""Meshes and materials for the blockout: striped pills, flat-colour props, grey set pieces.

Rules kept from the original engine's tests (Sirio Berati, MIT, docs/rules.md):
* every person is a striped pill with no limbs, as tall as the person, shoulder-wide,
  with a white dot at eye height on the side it faces;
* one colour pair per character; a prop that acts gets one flat label colour;
* the set is coarse and colourless grey.
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from ..engine.actors import TINTS

GREYS = {
    "ground": (0.42, 0.42, 0.42, 1), "set": (0.62, 0.62, 0.61, 1), "light": (0.74, 0.74, 0.73, 1),
    "mid": (0.52, 0.52, 0.52, 1), "dark": (0.30, 0.30, 0.31, 1), "paper": (0.92, 0.92, 0.90, 1),
}


def material(name, rgba, roughness=0.9):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.roughness = roughness
    return mat


def grey(kind):
    return material(f"BD_{kind}", GREYS[kind])


def tint_material(tint):
    r, g, b = TINTS.get(tint, TINTS["red"])
    return material(f"BD_tint_{tint}", (r, g, b, 1.0), 0.6)


# ------------------------------------------------------------------ bmesh helpers

def add_box(bm, center, size, rot_z=0.0, mat=0):
    m = Matrix.LocRotScale(Vector(center), Euler((0, 0, rot_z)), Vector(size))
    geom = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in {f for v in geom["verts"] for f in v.link_faces}:
        f.material_index = mat


def add_cyl(bm, center, radius, depth, segments=16, rot=(0, 0, 0), mat=0, radius2=None):
    m = Matrix.LocRotScale(Vector(center), Euler(rot), Vector((1, 1, 1)))
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                                 radius2=radius if radius2 is None else radius2, depth=depth, matrix=m)
    for f in {f for v in geom["verts"] for f in v.link_faces}:
        f.material_index = mat


def add_sphere(bm, center, radius, mat=0, scale=(1, 1, 1)):
    m = Matrix.LocRotScale(Vector(center), Euler((0, 0, 0)), Vector(scale))
    geom = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=radius, matrix=m)
    for f in {f for v in geom["verts"] for f in v.link_faces}:
        f.material_index = mat


def mesh_object(name, bm, mats, collection, location=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, me)
    obj.location = location
    collection.objects.link(obj)
    return obj


# ------------------------------------------------------------------ the pill

def build_pill(bm, height=1.78, radius=0.23, eye=1.64, segments=24, rings=40, stripe=0.16):
    """A capsule standing on z=0, facing -Y, with diagonal stripes (material 0/1) and an eye dot (material 2)."""
    cap = radius
    body = max(0.01, height - 2 * cap)
    verts_rows = []
    # profile: bottom hemisphere, cylinder, top hemisphere
    prof = []
    n_cap = 8
    for i in range(n_cap + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / n_cap
        prof.append((cap * math.cos(a), cap + cap * math.sin(a)))
    n_body = rings
    for i in range(1, n_body):
        prof.append((cap, cap + body * i / n_body))
    for i in range(n_cap + 1):
        a = (math.pi / 2) * i / n_cap
        prof.append((cap * math.cos(a), cap + body + cap * math.sin(a)))
    for r, z in prof:
        row = []
        if r < 1e-5:
            row.append(bm.verts.new((0, 0, z)))
        else:
            for s in range(segments):
                a = 2 * math.pi * s / segments
                row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        verts_rows.append(row)
    for ra, rb in zip(verts_rows, verts_rows[1:]):
        for s in range(segments):
            if len(ra) == 1:
                f = bm.faces.new((ra[0], rb[s], rb[(s + 1) % segments]))
            elif len(rb) == 1:
                f = bm.faces.new((ra[s], ra[(s + 1) % segments], rb[0]))
            else:
                f = bm.faces.new((ra[s], ra[(s + 1) % segments], rb[(s + 1) % segments], rb[s]))
            c = f.calc_center_median()
            ang = math.atan2(c.y, c.x)
            band = int(math.floor((c.z + ang / (2 * math.pi) * 0.9) / stripe))  # helical (diagonal) stripes
            f.material_index = band % 2
    # the eye dot: a flat white disc on the front (-Y) at eye height
    m = Matrix.LocRotScale(Vector((0, -radius - 0.005, eye)), Euler((math.pi / 2, 0, 0)), Vector((1, 1, 1)))
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.055, radius2=0.055, depth=0.02, matrix=m)
    for f in {f for v in geom["verts"] for f in v.link_faces}:
        f.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def pill_object(name, tint, collection, height=1.78):
    bm = bmesh.new()
    build_pill(bm, height=height, eye=height * 1.64 / 1.78)
    mats = [tint_material(tint), material("BD_stripe_black", (0.03, 0.03, 0.03, 1)), material("BD_dot", (1, 1, 1, 1), 0.3)]
    return mesh_object(name, bm, mats, collection)


# ------------------------------------------------------------------ props (flat label colour)

def build_prop(bm, model, size):
    w, h, d = size
    if model == "car":
        add_box(bm, (0, 0, 0.5), (w, d, 0.62))
        add_box(bm, (0, 0.25, 1.1), (w * 0.88, d * 0.5, 0.55))
        for x in (-w / 2 + 0.05, w / 2 - 0.05):
            for y in (-d * 0.32, d * 0.32):
                add_cyl(bm, (x, y, 0.34), 0.34, 0.24, 16, rot=(0, math.pi / 2, 0))
    elif model == "statue":
        add_box(bm, (0, 0, 0.45), (w, d, 0.9))
        add_box(bm, (0, 0, 0.9 + (h - 0.9) * 0.42), (w * 0.45, d * 0.4, (h - 0.9) * 0.84))
        add_sphere(bm, (0, 0, h - 0.22), 0.22)
    elif model == "doorway":
        post = 0.4
        add_box(bm, (-w / 2 + post / 2, 0, h / 2), (post, d, h))
        add_box(bm, (w / 2 - post / 2, 0, h / 2), (post, d, h))
        add_box(bm, (0, 0, h - 0.25), (w, d, 0.5))
    elif model == "pine":
        add_cyl(bm, (0, 0, 1.0), 0.25, 2.0, 10)
        add_cyl(bm, (0, 0, 2 + (h - 2) / 2), w / 2, h - 2, 14, radius2=0.02)
    elif model == "barrel":
        add_cyl(bm, (0, 0, h / 2), w / 2, h, 20)
    elif model == "ship":
        add_box(bm, (0, 0, h / 2), (w * 0.3, d, h))
        add_box(bm, (0, d * 0.1, h * 0.45), (w, d * 0.35, h * 0.2))
        add_cyl(bm, (0, -d / 2, h / 2), h / 2, 0.01, 12, rot=(math.pi / 2, 0, 0))
    elif model == "glider":
        add_box(bm, (0, 0, h / 2), (w, d * 0.25, h * 0.15))
        add_box(bm, (0, 0, h / 2), (0.6, d, h * 0.5))
    elif model == "cylinder":
        add_cyl(bm, (0, 0, h / 2), w / 2, h, 48)
    else:  # suitcase, crate, monolith, block: a plain box
        add_box(bm, (0, 0, h / 2), (w, d, h))


def prop_object(name, model, size, tint, collection):
    bm = bmesh.new()
    build_prop(bm, model, size)
    return mesh_object(name, bm, [tint_material(tint)], collection)
