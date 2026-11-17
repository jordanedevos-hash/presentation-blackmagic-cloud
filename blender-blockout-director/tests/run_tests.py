"""Headless smoke tests.

Run with the `bpy` module (pip install bpy) or with Blender itself:
    python tests/run_tests.py [--render] [--out DIR]
    blender -b --factory-startup --python tests/run_tests.py -- --render
"""

import argparse
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

import blockout_director as bd  # noqa: E402
from blockout_director import moves as M  # noqa: E402
from blockout_director import rig  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--render", action="store_true", help="also render a short export + contact sheet")
ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "bd_test_out"))
args = ap.parse_args(argv)

failures = []


def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        failures.append(msg)


bpy.ops.wm.read_factory_settings(use_empty=True)
bd.register()
scene = bpy.context.scene
s = scene.bd_settings

print("stage")
s.duration = 3.0
s.fps = 24
bpy.ops.bd.setup_stage()
check(scene.frame_end == 72, f"duration -> frame_end {scene.frame_end}")
check("BD_Floor" in bpy.data.objects, "floor created")
check(scene.render.engine == "BLENDER_WORKBENCH", "workbench engine")

print("sets")
for key in bd.stage.KITS:
    bpy.ops.bd.add_set(kind=key, seed=3)
    obj = bpy.context.active_object
    check(obj is not None and len(obj.data.polygons) > 20, f"set {key}: {len(obj.data.polygons)} faces")
    bpy.data.objects.remove(obj)
if "BD_Floor" in bpy.data.objects:
    bpy.data.objects["BD_Floor"].location.z = 0.0
bpy.ops.bd.add_set(kind="CITY", seed=3)

print("props")
for key, _l, _d in bd.stage.PROPS:
    bpy.ops.bd.add_prop(kind=key)
    obj = bpy.context.active_object
    check(obj.name.startswith("BD_"), f"prop {key}")
    bpy.data.objects.remove(obj)

print("actor")
scene.cursor.location = (0, 0, 0)
bpy.ops.bd.add_mannequin(height=1.8)
actor = bpy.context.active_object
dims = actor.dimensions
check(1.6 < dims.z < 1.9, f"mannequin height {dims.z:.2f}")
bpy.ops.bd.animate_subject(distance=4.0)
scene.frame_set(scene.frame_end)
check(abs(actor.matrix_world.translation.y + 4.0) < 0.05, f"walks forward (-Y): y={actor.matrix_world.translation.y:.2f}")
scene.frame_set(1)

print("camera moves")
for m in M.MOVES:
    # Regression: creating a shot while the timeline is NOT on the first frame
    # (subject animated) must still aim at the subject's trajectory.
    scene.frame_set(scene.frame_end)
    r = bpy.ops.bd.camera_move("EXEC_DEFAULT", move=m.id, target_name=actor.name, use_preset=True)
    cam = bpy.context.active_object
    ok = r == {"FINISHED"} and cam.type == "CAMERA"
    check(ok, f"{m.id}: created {cam.name}")
    positions, aims_ok = [], True
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        positions.append(cam.matrix_world.translation.copy())
        # finite values
        if any(math.isnan(v) for v in cam.matrix_world.translation) or math.isnan(cam.data.lens):
            aims_ok = False
    moved = (positions[0] - positions[-1]).length
    if m.id == "WHIP_PAN":
        scene.frame_set(scene.frame_start)
        r0 = cam.matrix_world.to_quaternion()
        scene.frame_set(scene.frame_end)
        ang = math.degrees(r0.rotation_difference(cam.matrix_world.to_quaternion()).angle)
        check(ang > 60, f"{m.id}: pans {ang:.0f} deg")
    else:
        check(moved > 0.3, f"{m.id}: camera travels {moved:.2f} m")
    check(aims_ok, f"{m.id}: no NaN")
    # Subject should be in front of the camera on the first frame for most moves.
    if m.id not in {"WHIP_PAN", "DRONE_REVEAL", "PUSH_THROUGH", "FPV_DIVE"}:
        worst = 1.0
        for f in range(scene.frame_start, scene.frame_end + 1, 6):
            scene.frame_set(f)
            to_subj = (actor.matrix_world.translation - cam.matrix_world.translation).normalized()
            view = cam.matrix_world.to_quaternion() @ M.Vector((0, 0, -1))
            worst = min(worst, view.dot(to_subj))
        check(worst > 0.6, f"{m.id}: subject stays in view whole shot (min cos {worst:.2f})")

dz = scene.objects[[c.name for c in rig.shot_cameras(scene) if c["bd_move"] == "DOLLY_ZOOM"][0]]
scene.frame_set(scene.frame_start)
l0, d0 = dz.data.lens, (dz.matrix_world.translation - actor.matrix_world.translation).length
scene.frame_set(scene.frame_end)
l1, d1 = dz.data.lens, (dz.matrix_world.translation - actor.matrix_world.translation).length
check(l1 > l0 * 2, f"dolly zoom lens {l0:.0f} -> {l1:.0f} mm")

print("edit / prompt / json")
cams = rig.shot_cameras(scene)
check(len(cams) == len(M.MOVES), f"{len(cams)} shots listed")
first = cams[0]
params = rig.load_params(first)
check(params.get("move") in M.BY_ID, "params stored on camera")
bpy.ops.bd.camera_move("EXEC_DEFAULT", **{**params, "replace_camera": first.name, "intensity": 2.0})
check(len(rig.shot_cameras(scene)) == len(M.MOVES), "re-bake replaces camera instead of adding one")
s.scene_description = "A lone figure stands in a neon-lit city plaza at night"
prompt = bd.export.build_prompt(scene, first)
print("   prompt:", prompt)
check("Camera:" in prompt and "seconds" in prompt, "prompt built")
track = bd.export.camera_track(scene, first)
check(len(track["frames"]) == 72, "camera track has every frame")

if args.render:
    print("render export")
    os.makedirs(args.out, exist_ok=True)
    s.output_dir = args.out
    s.resolution_percent = 20
    fpv = [c for c in cams if c["bd_move"] == "FPV_DIVE"][0]
    files = bd.export.export_shot(scene, fpv, args.out)
    for f in files:
        check(os.path.isfile(f) and os.path.getsize(f) > 0, f"wrote {os.path.basename(f)}")

    # Contact sheet: start / middle / end of every move, at 16:9 thumbnails.
    print("contact sheet")
    s.look = "COLOR"
    bd.stage.apply_look(scene, "COLOR")
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 320, 180
    bd.export.set_png(scene)
    thumbs = os.path.join(args.out, "thumbs")
    os.makedirs(thumbs, exist_ok=True)
    for cam in rig.shot_cameras(scene):
        scene.camera = cam
        for i, f in enumerate((scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end)):
            scene.frame_set(f)
            scene.render.filepath = os.path.join(thumbs, f"{cam.name}_{i}.png")
            bpy.ops.render.render(write_still=True)
    print("   thumbnails in", thumbs)

print()
if failures:
    print(f"{len(failures)} FAILURE(S)")
    sys.exit(1)
print("ALL TESTS PASSED")
