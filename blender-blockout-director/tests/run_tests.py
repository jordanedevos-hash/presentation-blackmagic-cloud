"""Blender tests (needs bpy): build templates and a JSON spec through the add-on, prompt, export.

    python tests/run_tests.py [--render] [--out DIR]        (pip install bpy)
    blender -b --factory-startup --python tests/run_tests.py -- --render
On Linux without a display, rendering needs Mesa EGL and EGL_PLATFORM=surfaceless.
"""

import argparse
import json
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

import blockout_director as bd  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--render", action="store_true")
ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "bd_test_out"))
args = ap.parse_args(argv)
fails = []


def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


bpy.ops.wm.read_factory_settings(use_empty=True)
bd.register()
scene = bpy.context.scene
s = scene.bd_settings

print("templates through the add-on")
for fam, tid in (("CAM", "CAM06-Orbit"), ("ACT", "ACT03-CrashZoomFight"), ("OBJ", "OBJ02-OrbitHero"),
                 ("ONE", "ONE01-CraneToFollowWhip"), ("ANG", "ANG12-WormsEye")):
    s.family = fam
    s.template = tid
    r = bpy.ops.bd.build_template()
    cams = [o for o in bpy.data.collections["BD_Shots"].objects if o.type == "CAMERA"]
    film = bd.addon._film_from_scene(scene)
    check(r == {"FINISHED"} and len(cams) == len(film.shots), f"{tid}: {len(cams)} camera(s)")
    check(scene.frame_end == int(round(film.duration * film.fps)), f"{tid}: frame range {scene.frame_end}")
    # the subject's pill is where the engine says, and the camera agrees with the engine
    for f_t in (0.5, film.duration / 2):
        frame = int(round(f_t * film.fps)) + 1
        scene.frame_set(frame)
        t = (frame - 1) / film.fps
        c = film.camera_at(t)
        cam = scene.camera
        exp = (c.pos.x, -c.pos.z, c.pos.y)
        got = tuple(cam.matrix_world.translation)
        check(math.dist(exp, got) < 0.02, f"{tid}: camera at {t:.2f}s matches the engine ({math.dist(exp, got):.3f} m)")
        check(abs(cam.data.lens - c.mm) < 0.05, f"{tid}: lens {cam.data.lens:.1f} mm")

print("json spec")
spec_path = os.path.join(ROOT, "examples", "rooftop_decision.json")
r = bpy.ops.bd.build_spec(filepath=spec_path)
check(r == {"FINISHED"} and "BD_MAYA" in bpy.data.objects, "rooftop spec builds, pill BD_MAYA exists")
s.place = "A rooftop above a city at dusk."
r = bpy.ops.bd.prompt()
txt = bpy.data.texts["BD_prompt"].as_string()
check(r == {"FINISHED"} and "【Camera and Event Script】" in txt, f"prompt written ({len(txt.split())} words)")
check(json.loads(scene.get("bd_prompt_issues", "[]")) == [], "prompt passes the gate")

print("cli contact sheet + placement at the cursor")
scene.cursor.location = (10, 5, 0)
s.at_cursor = True
s.family, s.template = "CAM", "CAM06-Orbit"
bpy.ops.bd.build_template()
pill = bpy.data.objects["BD_ALEX"]
check(math.dist(tuple(pill.matrix_world.translation), (10, 5, 0)) < 0.01, "template placed at the 3D cursor")
s.at_cursor = False

if args.render:
    print("export")
    s.output_dir = args.out
    s.percent = 25
    bpy.ops.bd.build_template()
    r = bpy.ops.bd.export()
    folder = bd.addon._out_dir(scene)
    for f in ("reference.mp4", "first_frame.png", "last_frame.png", "prompt.txt", "camera.json", "report.json"):
        p = os.path.join(folder, f)
        check(os.path.isfile(p) and os.path.getsize(p) > 0, f"wrote {f}")
    cam_json = json.load(open(os.path.join(folder, "camera.json")))
    check(len(cam_json["frames"]) == scene.frame_end, "camera.json has every frame")

bd.unregister()
print("\n" + ("ALL BLENDER TESTS PASSED" if not fails else f"{len(fails)} FAILURE(S)"))
sys.exit(1 if fails else 0)
