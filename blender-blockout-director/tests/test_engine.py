"""Engine + prompt tests, plain Python (no Blender): python tests/test_engine.py"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from blockout_director.engine.film import Film  # noqa: E402
from blockout_director.engine.templates import all_templates  # noqa: E402
from blockout_director.prompt import build_prompt, check_prompt  # noqa: E402

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("  FAIL", msg)


# framing: a medium shot on 35 mm at 16:9 puts the camera ~1.44 m from the eyes, eyes on the upper third
f = Film.from_spec({"actors": [{"id": "A", "path": [{"t": 0, "at": [0, 0], "yaw": 0}]}],
                    "shots": [{"start": 0, "end": 7, "camera": {"rig": "orbit", "frame": {"size": "MS", "mm": 35},
                                                                 "a0": 20, "a1": 140}}]})
c, m = f.camera_at(0), f.P("A")(0)
check(abs((c.pos - m.eye).length() - 1.44) < 0.05, f"MS 35mm distance {(c.pos - m.eye).length():.2f}")
check(c.target.y < m.eye.y, "eyes on the upper third (aim below the eyes)")

# every template evaluates, no NaN, and moving templates actually move
moving = 0
for t in all_templates():
    film = Film.from_template(t.id)
    pts = []
    for i in range(int(film.duration * 12) + 1):
        cam = film.camera_at(i / 12)
        vals = list(cam.pos) + list(cam.target) + [cam.mm, cam.roll]
        if any(math.isnan(v) or math.isinf(v) for v in vals):
            check(False, f"{t.id}: NaN at {i / 12:.2f}s")
            break
        pts.append(cam)
    travel = max((p.pos - pts[0].pos).length() for p in pts)
    turn = max(((p.target - p.pos).normalized() - (pts[0].target - pts[0].pos).normalized()).length() for p in pts)
    zoom = max(abs(p.mm - pts[0].mm) for p in pts) + max(abs(p.roll - pts[0].roll) for p in pts)
    if travel > 0.05 or turn > 0.02 or zoom > 0.01:
        moving += 1
    prompt = build_prompt(film)
    issues = check_prompt(prompt, film)
    check(not issues, f"{t.id}: prompt gate {issues}")
print(f"templates: {len(all_templates())}, with camera motion: {moving}")
check(len(all_templates()) >= 100, "library has at least 100 templates")
check(moving >= len(all_templates()) - 45, "most templates move the camera")

# the gate catches the classic mistakes
bad = check_prompt("Alex stands very still on a tripod (music). 16:9 aspect ratio.", None)
check(len(bad) >= 4, f"gate catches statue/tripod/brackets/settings: {bad}")

print("\n" + ("ALL ENGINE TESTS PASSED" if not fails else f"{len(fails)} FAILURE(S)"))
sys.exit(1 if fails else 0)
