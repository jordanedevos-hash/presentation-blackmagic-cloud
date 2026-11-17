"""Grey-box sets, built in Blender coordinates (Z up) around the origin.

`lab`, `avenue`, `road` and `studio` follow the original engine's sets (Sirio Berati, MIT,
templates/lab.ts and friends): coarse, colourless, the centre kept clear for the action.
The other kits (city, corridor...) are this add-on's own.
All builders take (bm, rng, scale) and return the floor height (or None for z = 0).
"""

import math
import random

import bmesh

from .geometry import add_box, add_cyl, add_sphere


def _pine(bm, x, y, h, mat=0):
    add_cyl(bm, (x, y, h * 0.1), 0.18, h * 0.2, 8, mat=mat)
    add_cyl(bm, (x, y, h * 0.2 + h * 0.4), h * 0.18, h * 0.8, 10, radius2=0.03, mat=mat)


def _broad_tree(bm, x, y, h, mat=0):
    add_cyl(bm, (x, y, h * 0.3), 0.22, h * 0.6, 8, mat=mat)
    add_sphere(bm, (x, y, h * 0.68), h * 0.3, mat=mat)


def _scatter(bm, rng, n, rmin, rmax, fn, keep_out=()):
    for i in range(n):
        for _ in range(20):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(rmin, rmax)
            x, y = math.cos(a) * d, math.sin(a) * d
            if all(math.hypot(x - kx, y - ky) > kr for kx, ky, kr in keep_out):
                fn(i, x, y)
                break


def kit_lab(bm, rng, k):
    """The camera lab: a plaza (r 17 m) with a colonnade on the north half, a stair to a west terrace,
    low walls and props at the edges, trees and rocks beyond, blocks on the horizon."""
    add_cyl(bm, (0, 0, 0.04), 17, 0.08, 96, mat=1)
    for i in range(9):  # colonnade (engine z = -sin -> Blender y = +sin)
        a = math.pi * (0.05 + 0.9 * i / 8)
        x, y = math.cos(a) * 14.5, math.sin(a) * 14.5
        add_cyl(bm, (x, y, 0.08 + 2.75), 0.36, 5.5, 16)
        add_box(bm, (x, y, 0.2), (1.0, 1.0, 0.4))
    for i in range(28):  # the beam on top, as short segments along the arc
        a0 = math.pi * (0.05 + 0.9 * i / 28)
        a1 = math.pi * (0.05 + 0.9 * (i + 1) / 28)
        am = (a0 + a1) / 2
        L = 14.5 * (a1 - a0) + 0.05
        add_box(bm, (math.cos(am) * 14.5, math.sin(am) * 14.5, 5.6), (0.5, L, 0.5), rot_z=am)
    for s in range(7):  # stair rising west to a terrace
        add_box(bm, (-15.5 - s * 0.4 - 0.2, -1.4, (s + 1) * 0.17 / 2 + 0.04), (0.4, 7, (s + 1) * 0.17))
    add_box(bm, (-21.2, -1.4, 0.6), (8, 9, 1.2))
    for x, z, ry, L in ((11, 9, 0.6, 6), (-9, 11.5, -0.4, 5)):  # low walls
        add_box(bm, (x, -z, 0.53), (L, 0.4, 0.9), rot_z=ry, mat=2)
    for x, z, ry in ((6.5, 11.8, 0.3), (-11.5, -6.5, 1.2)):  # benches
        add_box(bm, (x, -z, 0.45), (1.8, 0.5, 0.1), rot_z=ry, mat=2)
        add_box(bm, (x, -z, 0.22), (1.6, 0.4, 0.44), rot_z=ry, mat=2)
    add_box(bm, (13.2, -4.2, 0.53), (0.9, 0.9, 0.9), rot_z=0.3)
    add_box(bm, (13.6, -5.3, 0.43), (0.7, 0.7, 0.7), rot_z=0.9)
    add_cyl(bm, (12.4, -5.6, 0.58), 0.3, 1.0, 14)
    for x, z in ((9.5, -12.5), (-3, 16), (16.5, 2)):  # lamp posts
        add_cyl(bm, (x, -z, 2.3), 0.08, 4.6, 8)
        add_box(bm, (x, -z, 4.6), (0.35, 0.35, 0.3))
    _scatter(bm, rng, 46, 22, 60, lambda i, x, y: (_broad_tree(bm, x, y, (7 + i % 4) * k) if i % 3 == 0
                                                     else _pine(bm, x, y, (9 + (i % 5) * 1.5) * k)), [(-21, -1.4, 7)])
    _scatter(bm, rng, 26, 19, 45, lambda i, x, y: add_box(bm, (x, y, 0.4), (0.8 + (i % 4) * 0.6,) * 3,
                                                           rot_z=rng.uniform(0, 3)), [(-21, -1.4, 7)])
    for i in range(10):
        a = i / 10 * math.pi * 2 + 0.3
        d = 110 + (i % 3) * 25
        h = (18 + (i % 4) * 9) * k
        add_box(bm, (math.cos(a) * d, math.sin(a) * d, h / 2), (14 + (i % 3) * 4, 12, h), rot_z=a, mat=2)


def kit_avenue(bm, rng, k):
    """A long colonnade avenue running north (Blender +Y), a tall gate block at its far end."""
    add_box(bm, (0, 25, 0.03), (7, 150, 0.06), mat=1)
    for z in range(-95, 46, 5):
        for s in (-1, 1):
            add_cyl(bm, (s * 4.6, -z, 2.75), 0.34, 5.5, 14)
    for s in (-1, 1):
        add_box(bm, (s * 4.6, 25, 5.75), (0.6, 141, 0.5))
    add_box(bm, (0, 112, 15 * k), (26, 10, 30 * k), mat=2)
    for s in (-1, 1):
        for z in range(-100, 51, 9):
            x = s * (14 + (z * 13) % 5)
            (_pine if z % 2 else _broad_tree)(bm, x, -z, 9 + (z * 7) % 5)


def _road_y(x):
    return -16 * math.sin(x / 48)  # engine road z -> Blender y = -z


def kit_road(bm, rng, k):
    """An open road through low hills, poles along the verge, trees and rocks well clear."""
    for x in range(-220, 220, 2):
        y0, y1 = _road_y(x), _road_y(x + 2)
        a = math.atan2(y1 - y0, 2)
        add_box(bm, (x + 1, (y0 + y1) / 2, 0.01), (2.15 / math.cos(a), 7.5, 0.02), rot_z=a, mat=3)
    for x in range(-200, 200, 18):
        add_cyl(bm, (x, _road_y(x) - 6.2, 3.25), 0.1, 6.5, 8)
    for i in range(220):
        x = rng.uniform(-210, 210)
        side = 1 if rng.random() > 0.5 else -1
        y = _road_y(x) + side * (10 + rng.random() * 70)
        r = rng.random()
        if r > 0.35:
            _pine(bm, x, y, 7 + rng.random() * 9)
        elif r > 0.15:
            _broad_tree(bm, x, y, 6 + rng.random() * 4)
        else:
            add_box(bm, (x, y, 0.6), (1 + rng.random() * 2,) * 3, rot_z=rng.random() * 3)


def kit_studio(bm, rng, k):
    """An open photo studio: a pale floor (the turntable comes from the template)."""
    add_cyl(bm, (0, 0, 0.0125), 3.7, 0.025, 96, mat=2)


def kit_empty(bm, rng, k):
    pass


def kit_city(bm, rng, k):
    block, street = 22.0, 12.0
    n = 4
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if abs(i) <= 0 and abs(j) <= 0:
                continue  # central plaza for the subject
            cx, cy = i * (block + street), j * (block + street)
            for a in (-1, 1):
                for b in (-1, 1):
                    w = rng.uniform(7, 10)
                    d = rng.uniform(7, 10)
                    hgt = rng.uniform(10, 45) * (1.0 + 1.5 * k * rng.random() ** 3)
                    if rng.random() < 0.08:
                        hgt *= 2.5  # a few towers
                    add_box(bm, (cx + a * block / 4, cy + b * block / 4, hgt / 2), (w, d, hgt))


def kit_corridor(bm, rng, k):
    length, width, height = 60.0, 5.0, 5.0 * k
    for sgn in (-1, 1):
        y = -length / 2
        while y < length / 2:
            seg = rng.uniform(3, 6)
            if rng.random() > 0.2:  # leave some openings
                add_box(bm, (sgn * width / 2, y + seg / 2, height / 2), (0.4, seg, height))
            y += seg
    for y in range(int(-length / 2), int(length / 2), 5):
        for sgn in (-1, 1):
            add_box(bm, (sgn * (width / 2 - 0.5), y, height / 2), (0.6, 0.6, height))
        if y % 10:
            add_box(bm, (0, y, height + 0.2), (width + 0.4, 3.0, 0.4))  # ceiling w/ skylights


def kit_pillars(bm, rng, k):
    for x in range(-40, 41, 5):
        for y in range(-40, 41, 5):
            if math.hypot(x, y) < 4:
                continue
            px, py = x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5)
            hgt = rng.uniform(5, 25) * k
            add_cyl(bm, (px, py, hgt / 2), rng.uniform(0.3, 0.8), hgt)


def kit_stairs(bm, rng, k):
    steps, rise, run, width = int(30 * k), 0.18, 0.4, 14.0
    for i in range(steps):
        z = rise * (i + 1)
        add_box(bm, (0, 4 + i * run + run / 2, z / 2), (width, run, z))
    top_y = 4 + steps * run
    top_z = rise * steps
    add_box(bm, (0, top_y + 5, top_z / 2), (width, 10, top_z))
    for sgn in (-1, 1):
        add_box(bm, (sgn * (width / 2 + 0.6), 4 + steps * run / 2 + 2, top_z / 2 + 0.6),
                (1.2, steps * run + 4, top_z + 1.2))
        for i in range(4):
            add_cyl(bm, (sgn * (width / 2 - 1), top_y + 2 + i * 2.5, top_z + 4), 0.5, 8)


def kit_arena(bm, rng, k):
    r = 16.0
    for i in range(24):
        a = i / 24 * 2 * math.pi
        add_cyl(bm, (math.cos(a) * r, math.sin(a) * r, 6 * k), 0.7, 12 * k)
    for i in range(48):
        a = i / 48 * 2 * math.pi
        add_box(bm, (math.cos(a) * (r + 6), math.sin(a) * (r + 6), 4 * k),
                (2.8, 1.0, 8 * k), rot_z=a + math.pi / 2)
    add_cyl(bm, (0, 0, 0.15), 6.0, 0.3, 48)  # center dais


def kit_rooftop(bm, rng, k):
    drop = 60.0 * k
    add_box(bm, (0, 0, -drop / 2), (24, 24, drop))  # our building, roof at z=0
    add_box(bm, (0, -12.2, 0.6), (24, 0.4, 1.2))  # parapet front edge
    add_box(bm, (5, 5, 1.5), (4, 4, 3))  # roof access
    for _ in range(40):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(35, 140)
        hgt = rng.uniform(20, 140) * k
        add_box(bm, (math.cos(a) * d, math.sin(a) * d, -drop + hgt / 2),
                (rng.uniform(12, 25), rng.uniform(12, 25), hgt), rot_z=rng.uniform(-0.2, 0.2))
    return -drop  # new floor height


def kit_canyon(bm, rng, k):
    for sgn in (-1, 1):
        y = -120.0
        while y < 120.0:
            seg = rng.uniform(4, 10)
            x = sgn * rng.uniform(6, 11)
            hgt = rng.uniform(18, 45) * k
            add_box(bm, (x + sgn * 4, y, hgt / 2), (8 + rng.uniform(0, 6), seg, hgt),
                    rot_z=rng.uniform(-0.25, 0.25))
            y += seg * 0.8
    for _ in range(12):  # boulders on the canyon floor
        add_box(bm, (rng.uniform(-4, 4), rng.uniform(-100, 100), 0.8),
                (rng.uniform(1, 2.5),) * 3, rot_z=rng.uniform(0, 3))




KITS = {
    "lab": ("Labo caméra (place à colonnade)", kit_lab),
    "avenue": ("Avenue à colonnades", kit_avenue),
    "road": ("Route de campagne", kit_road),
    "studio": ("Studio photo", kit_studio),
    "city": ("Ville (gratte-ciel)", kit_city),
    "corridor": ("Couloir monumental", kit_corridor),
    "pillars": ("Forêt de piliers", kit_pillars),
    "stairs": ("Escalier monumental", kit_stairs),
    "arena": ("Arène", kit_arena),
    "rooftop": ("Toit d'immeuble", kit_rooftop),
    "canyon": ("Canyon", kit_canyon),
    "empty": ("Sol nu", kit_empty),
}


def build_set(name, seed=7, scale=1.0):
    """Return (bmesh, floor_z or None). Material slots: 0 set, 1 paving, 2 light, 3 dark."""
    bm = bmesh.new()
    _label, fn = KITS[name]
    floor = fn(bm, random.Random(seed), scale)
    return bm, floor
