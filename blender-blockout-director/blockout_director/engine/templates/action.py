"""ACT: camera moves on people in motion (jumps, fights, falls, sprints).

Adapted from Sirio Berati's camera-control engine (MIT): templates/action.ts.
The originals are built on captured body clips (punches, rolls, falls) and real film camera
paths. Pills have no limbs (by design: the body comes from the prompt), so these versions
keep each template's camera idea, timing and numbers, and move the pills with paths,
crouches and falls only. The prompt carries the actual action.
"""

import math

from .. import rigs as R
from ..actors import human, mark
from ..core import V, clamp, lerp, ramp, run_path, speed_ramp
from ..film import shot
from ..framer import aim_for, frame_for, frame_height, sensor_h
from ..rigs import F, around, lag
from . import T

PI = math.pi


def block(x, z, w, h, d, label="block"):
    return {"type": "box", "at": [x, 0, z], "size": [w, h, d], "label": label}


# ---------------------------------------------------------------- ACT01 bullet time
def _jump_keys():
    top, z0, vy, vz, t_take = 1.0, -1.2, 4.0, 3.3, 1.27
    fall = (vy + math.sqrt(vy * vy + 2 * 9.81 * top)) / 9.81
    t_land = t_take + fall
    keys = [mark(0, 0, z0, 0, y=top), mark(0.6, 0, z0, y=top), mark(t_take - 0.03, 0, z0, y=top)]
    for k in range(25):
        s = fall * k / 24
        keys.append(mark(t_take + s, 0, z0 + vz * s, y=max(0.0, top + vy * s - 4.9 * s * s)))
    keys += [mark(t_land + 1 / 24, 0, z0 + vz * fall + 0.04, y=0), mark(t_land + 1.5, 0, z0 + vz * fall + 0.06, 0, y=0)]
    acts = [{"kind": "crouch", "t0": 0.85, "t1": t_take, "ease": 0.35},
            {"kind": "crouch", "t0": t_land - 0.05, "t1": t_land + 0.7, "ease": 0.2}]
    return keys, acts


_K1, _A1 = _jump_keys()
_CLOCK1 = speed_ramp([(0, 1), (1.3, 1), (1.6, 0.02), (5.4, 0.02), (5.8, 1), (9, 1)])


def _act01(P):
    A, mm = P("ALEX"), 28
    m0 = A(0)

    def cam(t):
        m = A(t)
        mid = m.sole.lerp(m.eye, 0.55)
        deg = 70 - 180 * ramp(t, 1.55, 5.75)
        d = 1.25 * frame_height(m, "FS") * mm / sensor_h()
        pos = mid + around(m0, deg) * d
        pos = pos.with_y(1.55 + 1.1 * ramp(t, 1.05, 2.0) - 1.45 * ramp(t, 5.5, 6.6))
        return R.Cam(pos, aim_for(pos, mid, mm, (0, 0.08)), mm)
    return [shot(0, 8, "28mm BULLET-TIME ORBIT 180", "VIRTUAL CAMERA ARRAY · ORBIT", "ALEX", "FS", cam)]


T("ACT01-BulletTimeOrbit", "Bullet time (orbite figée)", "Bullet-time orbit",
  "Le temps s'arrête pour cet instant : on en fait le tour pendant que le monde reste suspendu.",
  "Time stops for this one moment: we walk round it while the world hangs.",
  "28 mm, full shot with the block in it; the world clock eases to 0.02 at the apex of the leap and holds "
  "about 3.8 s while the camera orbits 180 degrees, then eases back to real time for the landing.",
  [human("ALEX", "Alex", "red", _K1, _A1)], _act01, clock=_CLOCK1, objects=[block(0, -1.45, 1.4, 1.0, 1.2)])


# ---------------------------------------------------------------- ACT02 snorricam
_PATH2 = run_path([(-14, 5), (-8, 0.5), (-1.5, 3.2), (4.5, -0.8), (11.5, 1.8)],
                  [(-1.3, 0), (-0.3, 4.6), (5.0, 4.6), (5.3, 2.1), (6.3, 0), (7.8, 0)])

T("ACT02-Snorricam", "Snorricam (caméra harnachée)", "Snorricam",
  "On est sanglé à eux : ils restent immobiles dans le cadre et le monde tangue ; la panique, la fuite.",
  "We are strapped to them: they hold still and the world lurches; panic, flight, a body out of control.",
  "18 mm, a 1.4 m arm off the chest facing back at the face; the figure holds still in frame while the world "
  "swings past; the rig leans into the turns.",
  [human("ALEX", "Alex", "red", _PATH2)],
  lambda P: [shot(0, 7.25, "18mm SNORRICAM · CHEST RIG", "BODY MOUNT · SNORRICAM", "ALEX", "MWS",
                  R.shake(R.snorricam(P("ALEX"), (0, 0.1, 1.42), 18), 0.8, 2))])


# ---------------------------------------------------------------- ACT03 crash zoom fight
_KO3 = 2.85


def _act03(P):
    A, S = P("ALEX"), P("SAM")
    pos = V(0.05, 1.5, 3.3)

    def pair(t):
        return A(t).eye.lerp(S(t).eye, 0.5) + V(0, -0.25, 0)

    def hit(t):
        return V(0.36, 1.38, 0).lerp(S(t).eye, 0.45)

    def zoom(t):
        k = ramp(t, 2.42, 2.62)
        mm = 35 * (85 / 35) ** k
        base = aim_for(pos, pair(t), 35, (0, 0))
        to = aim_for(pos, hit(t), mm, (0, 0))
        d = (base - pos).normalized().lerp((to - pos).normalized(), k).normalized()
        return R.Cam(pos.copy(), pos + d * 10, mm)

    def on_floor(t):
        m = S(t)
        return R.Cam(pos.copy(), aim_for(pos, m.eye.lerp(m.sole, 0.4), 45, (0.05, -0.05)), 45)

    low = V(2.6, 0.35, 2.4)
    return [shot(0, 5, "35>85mm CRASH ZOOM · WHIP TO FALL", "HANDHELD", "SAM", "MWS",
                 R.shake(R.whip(zoom, on_floor, 3.62, 0.28), 1.2, 3), size_end="WS"),
            shot(5, 7.5, "24mm LOW WIDE · STANDING OVER", "TRIPOD", "ALEX", "FS",
                 lambda t: R.Cam(low.copy(), aim_for(low, V(0.35, 0.8, 0), 24, (0, 0.05)), 24))]


T("ACT03-CrashZoomFight", "Crash zoom et whip (combat)", "Crash zoom and whip (fight)",
  "Celui-là a porté : le zoom claque sur l'impact et le whip suit la chute.",
  "That one landed: the zoom slams in on the hit and the whip throws us down with the fall.",
  "Handheld 35 mm two-shot; crash zoom 35 to 85 mm in 0.2 s as the cross lands in the chest; hold on the hit; "
  "whip 0.28 s down with the fall, landing on 45 mm; cut to a low 24 mm wide on the same side of the line.",
  [human("ALEX", "Alex", "red", [mark(0, -0.5, 0, PI / 2), mark(1.5, -0.5, 0, PI / 2), mark(2.3, -0.35, 0, PI / 2)]),
   human("SAM", "Sam", "yellow", [mark(0, 0.5, 0, -PI / 2)], [{"kind": "fall", "t0": _KO3, "ease": 0.7}])],
  _act03)


# ---------------------------------------------------------------- ACT04 sprint dolly zoom
_PATH4 = run_path([(0, -33.4), (0, 13), (0, 60)], [(-1.6, 0), (-0.2, 5.2), (7.2, 5.2)])


def _act04(P):
    A = P("ALEX")
    a0 = A(0)

    def cam(t):
        m = A(t)
        k = ramp(t, 0.45, 6.05)
        mm = 24 * (85 / 24) ** k
        mid = m.top.lerp(m.sole, 0.5)
        d = frame_height(m, "FS") * mm / sensor_h()
        pos = mid + around(a0, 0) * d + V(0, -0.15, 0)
        return R.Cam(pos, aim_for(pos, mid, mm, (0, 0)), mm)
    return [shot(0, 6.5, "24>85mm DOLLY ZOOM · SPRINT", "CAMERA CAR · DOLLY ZOOM", "ALEX", "FS", cam)]


T("ACT04-SprintDollyZoom", "Dolly zoom en sprint", "Sprint dolly zoom",
  "Ils courent et le monde les poursuit : le fond grossit à mesure qu'ils accélèrent.",
  "They run and the world chases them: the far end looms closer the harder they run.",
  "Camera car leading the runner at 5.2 m/s; 24 to 85 mm over 5.6 s while it pulls back in proportion, hip high "
  "and level, so the runner holds a full shot and the far end of the avenue grows about 3.5 times.",
  [human("ALEX", "Alex", "red", _PATH4)], _act04, set="avenue")


# ---------------------------------------------------------------- ACT05 parkour track
def _parkour():
    keys = []
    z = 1.5
    for i in range(0, 211):
        t = -1.4 + i / 24
        x = -8.5 + 4.6 * (t + 1.4)
        if 0.95 <= t < 1.9:
            y = clamp((t - 0.95) / 0.4) * 1.0
        elif 1.9 <= t < 2.4:
            s = t - 1.9
            y = max(0.0, 1.0 + 1.2 * s - 4.9 * s * s)
        else:
            y = 0.0
        keys.append(mark(round(t, 4), x, z, y=y))
    acts = [{"kind": "crouch", "t0": 0.9, "t1": 1.4, "ease": 0.2}, {"kind": "crouch", "t0": 2.35, "t1": 2.95, "ease": 0.15}]
    return keys, acts


_K5, _A5 = _parkour()
T("ACT05-ParkourTrack", "Travelling parkour", "Parkour track",
  "On court avec eux et on voit tout le corps franchir l'obstacle : l'adresse, la vitesse, le flow.",
  "We run with them and see the whole body solve the obstacle: skill, speed, flow.",
  "35 mm full shot side-on from a tracking vehicle about 5 m off, low (1.4 m below eye level); the rig does not "
  "hop with the runner: climb onto a 1 m block, run its top, drop into a roll, run out.",
  [human("ALEX", "Alex", "red", _K5, _A5)],
  lambda P: [shot(0, 7, "35mm TRACKING · CLIMB, DROP, ROLL", "TRACKING VEHICLE · REMOTE HEAD", "ALEX", "FS",
                  R.track_side(P("ALEX"), F("FS", 35, rise=-1.4), 1, 0.4))],
  objects=[block(4.6, 1.5, 4.2, 1.0, 1.4)])  # the runner climbs at x 2.3 (t 0.95), drops off at x 6.7 (t 1.9)


# ---------------------------------------------------------------- ACT06 hero low arc
_CLOCK6 = speed_ramp([(0, 1), (2.4, 1), (3.3, 0.3), (4.8, 0.3), (5.6, 1), (9, 1)])
_K6 = [mark(w, 0.3, -6.2 + 1.3 * w) for w in range(-2, 12)]


def _act06(P):
    A = P("ALEX")
    a0 = A(0)

    def cam(t):
        m = A(t)
        deg = lerp(40, -40, clamp((t + 0.5) / 9))
        c = frame_for(m, "MWS", 21, around(a0, deg), -1.19)
        pos = m.eye + (c.pos - m.eye) * 1.12
        return R.Cam(pos, aim_for(pos, m.eye, 21, (0, 0.45)), 21)
    return [shot(0, 8, "21mm LOW ARC · SPEED RAMP", "STEADICAM · LOW MODE", "ALEX", "MWS", cam)]


T("ACT06-HeroLowArc", "Arc héroïque en contre-plongée", "Hero low arc",
  "Les voilà : plus grands que nature, et le temps se courbe autour d'eux.",
  "Here they come: bigger than life, and time bends round them.",
  "21 mm, lens 0.45 m off the ground, medium wide looking up about 30 degrees; an 80 degree arc round the front; "
  "the world slows to 0.3 for 1.5 s in the middle of the arc.",
  [human("ALEX", "Alex", "red", _K6)], _act06, clock=_CLOCK6)


# ---------------------------------------------------------------- ACT07 fight coverage
_KO7 = 4.47


def _act07(P):
    A, S = P("ALEX"), P("SAM")
    master = R.shake(R.orbit(A, F("FS", 28, rise=-0.6), 90, 75, 0, 2.25, None, 0.2), 1.5, 2)

    def master_aim(t):
        c = master(t)
        mid = A(t).sole.lerp(A(t).eye, 0.6).lerp(S(t).sole.lerp(S(t).eye, 0.6), 0.5)
        return c.copy(target=aim_for(c.pos, mid, c.mm, (0, 0)))

    ots2 = R.ots(S, A, 50, -1, 2.6, 2.0)
    ins = V(-0.8, 1.5, 2.95)
    single = V(-0.5, 1.55, 2.6)

    def down(t):
        m = S(t)
        return R.Cam(single.copy(), aim_for(single, m.eye.lerp(m.sole, 0.3), 32, (0.25, 0.3)), 32)
    return [shot(0, 2.25, "28mm WIDE MASTER · HANDHELD", "HANDHELD", "ALEX", "FS", master_aim),
            shot(2.25, 3.55, "50mm OTS · SAM ON ALEX", "HANDHELD", "ALEX", "MS", R.shake(ots2, 1, 3)),
            shot(3.55, 4.25, "85mm INSERT · THE JAB LANDS", "TRIPOD", "SAM", "INSERT",
                 lambda t: R.Cam(ins.copy(), aim_for(ins, V(0.4, 1.52, 0), 85, (0.25, 0)), 85)),
            shot(4.25, 7.25, "32mm SINGLE · SAM GOES DOWN", "HANDHELD", "SAM", "MWS", R.shake(down, 1.2, 5), size_end="WS")]


T("ACT07-FightCoverage", "Couverture de combat", "Fight coverage",
  "Qui frappe qui, dans l'ordre : un large pour la géographie, puis plus serré à mesure que le combat se décide.",
  "Who hits whom, in order: a wide for the geography, then closer as the fight decides itself.",
  "28 mm handheld master, a 50 mm over-the-shoulder on Alex, an 85 mm insert on the jab, a 32 mm single on Sam "
  "for the knockdown, all from one side of the line; cut on the start of each blow, never during it.",
  [human("ALEX", "Alex", "red", [mark(0, -0.5, 0, PI / 2), mark(1.8, -0.5, 0, PI / 2), mark(2.3, -0.43, 0, PI / 2)]),
   human("SAM", "Sam", "yellow", [mark(0, 0.5, 0, -PI / 2)], [{"kind": "fall", "t0": _KO7, "ease": 0.6}])],
  _act07)


# ---------------------------------------------------------------- ACT08 fall drop
_D8 = 2.2


def _act08(P):
    S = P("SAM")
    c0, c1 = V(1.3, 1.62, -2.3), V(0.9, 0.24, -2.95)

    def drop(t):
        k = ramp(t, 2.95, 3.75)
        e = k * k * (1.6 - 0.6 * k)
        pos = c0.lerp(c1, e)
        mm = 35 * (28 / 35) ** e
        a = ramp(t, 2.95, 3.9)
        return R.Cam(pos, aim_for(pos, lag(lambda x: S(x).eye, t, 0.35), mm, (lerp(0.28, 0.32, a), lerp(0.2, -0.4, a))), mm)
    return [shot(0, 7.5, "35>28mm FALL DROP TO THE FLOOR", "TECHNOCRANE · DROP",
                 lambda t: "SAM" if t < 3.3 else "ALEX", "MWS", drop, size_end="WS")]


T("ACT08-FallDrop", "Chute avec la caméra", "Fall drop",
  "On tombe avec eux : le sol monte, et celui qui reste debout domine.",
  "We go down with them: the floor comes up, and the one left standing towers.",
  "35 to 28 mm; the camera falls from 1.6 m to 0.24 m off the floor in 0.75 s with a gravity ease, a beat behind "
  "the body, and lands about 1.6 m from the head.",
  [human("ALEX", "Alex", "red", [mark(0, 0, 1.0, PI)]),
   human("SAM", "Sam", "yellow", [mark(0, 0, 0, 0)], [{"kind": "fall", "t0": _D8, "ease": 0.7}])],
  _act08)
