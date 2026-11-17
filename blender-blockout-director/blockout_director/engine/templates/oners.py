"""ONE: one-take shots, several camera moves chained into one continuous shot.

Adapted from Sirio Berati's camera-control engine (MIT): templates/oners.ts.
The originals replay real film camera paths (E.T. dataset) for some segments; here those
segments use the equivalent named rigs (orbit, chase rise).
"""

import math

from .. import rigs as R
from ..actors import Marks, human, mark
from ..core import V, lerp, ramp, smooth, smoother
from ..film import shot
from ..framer import aim_for
from ..rigs import F
from . import T
from .objects import prop

PI = math.pi


def reframe(cam_fn, S, at):
    def cam(t):
        c = cam_fn(t)
        return c.copy(target=aim_for(c.pos, S(t).eye, c.mm, at(t)))
    return cam


def pair_of(A, B, facing, at=0.0):
    a, b = A(at), B(at)

    def mid(p, q):
        return p.lerp(q, 0.5)
    lad = {k: mid(a.ladder[k], b.ladder[k]) for k in a.ladder} if a.ladder and b.ladder else None
    m = Marks("PAIR", mid(a.eye, b.eye), mid(a.top, b.top), mid(a.sole, b.sole), (a.height + b.height) / 2,
              facing, facing, lad)
    return lambda t: m


# ---------------------------------------------------------------- ONE01
def _one01(P):
    A, S = P("ALEX"), P("STATUE")
    lead = R.follow(A, F("MWS", 32, deg=35, rise=0.05))
    tw = 8.95
    pw = lead(tw).pos
    on_statue = lambda t: R.Cam(pw.copy(), aim_for(pw, S(0).eye + V(0, -1.0, 0), 32, (-0.12, 0.0)), 32)  # noqa: E731
    cam = R.chain([(0, reframe(R.crane(A, F("WS", 32, deg=35), 7, 0.05, 0, 4.9, 0.41, 0.5), A,
                               lambda t: (0, (1 / 3) * smoother(ramp(t, 1.2, 4.6))))),
                   (4.5, R.whip(lead, on_statue, tw, 0.45))], 1.0)
    return [shot(0, 13.5, "32mm CRANE DOWN > LEAD > WHIP", "TECHNOCRANE > STEADICAM",
                 lambda t: "ALEX" if t < tw + 0.2 else "STATUE", "WS", cam, size_end="FS")]


T("ONE01-CraneToFollowWhip", "Grue, suivi, whip de révélation", "Crane to follow, whip reveal",
  "On arrive d'en haut, on se cale sur leur marche, puis on se retourne vers ce qu'ils vont trouver.",
  "We arrive from above, fall in with them, and turn to see what they are walking toward.",
  "32 mm throughout. Crane from 7 m above to eye level in front over 4.5 s, a Steadicam lead at her pace, then the "
  "operator plants and whips 0.45 s (about 140 degrees) onto the destination, held while she walks on past the lens.",
  [human("ALEX", "Alex", "red", [mark(0.4, 0.8, 9.0), mark(16, 0.2, -9.5)]),
   prop("STATUE", "Statue", "statue", (-1.2, -11.5), 0, "orange")],
  _one01)


# ---------------------------------------------------------------- ONE02
def _road_z(x):
    return 16 * math.sin(x / 48)


def _road_keys(v=14.0, x0=-95.0, t0=-1.5, t1=15.0):
    keys, x, s, t = [], x0, 0.0, t0
    while t <= t1 + 1e-6:
        keys.append(mark(t, x, _road_z(x)))
        goal = s + v * 0.5
        while s < goal:
            dx = 0.05
            s += math.hypot(dx, _road_z(x + dx) - _road_z(x))
            x += dx
        t += 0.5
    return keys


def _one02(P):
    C = P("CAR")

    def dive(t):
        k = min(1, max(0, (t - 0.4) / 5.0))
        e = k * k * (3 - 2 * k)
        return R.chase(C, lerp(56, 9, e), lerp(30, 2.2, e), 35, lerp(22, 1.4, e), 0.9)(t)

    def rise(t):
        k = smooth((t - 8.6) / 3.4)
        return reframe(R.chase(C, lerp(9, 30, k), lerp(2.2, 16, k), 35, lerp(1.4, -8, k), 0.9), C, lambda x: (0, 0.15))(t)
    cam = R.chain([(0, dive), (5.6, R.chase(C, 9, 2.2, 35, 1.4, 0.9)), (8.6, rise)], 1.4)
    return [shot(0, 12, "35mm DRONE DIVE > CHASE > RISE", "DRONE · GIMBAL", "CAR", "EWS", cam)]


T("ONE02-DroneDiveChase", "Piqué de drone dans une poursuite", "Drone dive into a chase",
  "D'abord le monde vu de très haut ; puis on tombe du ciel et on roule avec eux.",
  "From far above, the world; then we drop out of the sky and ride with them.",
  "35 mm. The drone starts 56 m back and 30 m up, dives over 5 s to 9 m behind and 2.2 m up at the car's 14 m/s, "
  "chases 3 s, then climbs and falls back to end high and wide.",
  [prop("CAR", "Car", "car", None, tint="blue", path=_road_keys())], _one02, set="road")


# ---------------------------------------------------------------- ONE04
_ALEX4, _SAM4 = (-0.65, 0.0), (0.65, 0.0)


def _one04(P):
    A, S = P("ALEX"), P("SAM")
    pair = pair_of(A, S, V(0, 0, 1))
    orbit = R.orbit(pair, F("MWS", 40, rise=-0.25), 0, 115, 0.9, 7.0, 0.1, 0.3)
    E = orbit(7.0).pos
    C = V(_ALEX4[0] - 2.0, S(0).eye.y + 0.06, _ALEX4[1] + math.copysign(0.95, E.z))

    def push(t):
        e = smooth((t - 6.8) / 4.0)
        pos = E.lerp(C, e)
        return R.Cam(pos, aim_for(pos, S(t).eye, 40, (lerp(0.1, -0.2, e), 1 / 3)), 40)
    cam = R.chain([(0, reframe(orbit, pair, lambda t: (0, 0.3))), (6.9, push)], 1.2)
    return [shot(0, 14, "40mm ORBIT > PUSH > RACK", "TECHNOCRANE > DOLLY", "SAM", "FS", cam, size_end="MCU",
                 focus=lambda t: ("SAM", "ALEX", smoother(ramp(t, 11.0, 12.2))))]


T("ONE04-OrbitPushRack", "Orbite, avancée, bascule de point", "Orbit, push, rack",
  "On tourne autour d'une conversation, on avance vers elle par-dessus son épaule à lui, et quand il baisse les "
  "yeux, le point bascule sur lui.",
  "We circle a conversation, then close in on her over his shoulder, and when he looks down the focus goes to him.",
  "40 mm at T2. A held two-shot, an orbit of about 115 degrees round the pair over 6 s, a 2 m push to a dirty MCU "
  "of Sam over Alex's shoulder in 4 s, a 1.2 s rack focus from her to him as he looks down.",
  [human("ALEX", "Alex", "red", [mark(0, _ALEX4[0], _ALEX4[1], PI / 2)], [{"kind": "lookDown", "t0": 10.6}], "SAM"),
   human("SAM", "Sam", "yellow", [mark(0, _SAM4[0], _SAM4[1], -PI / 2)], None, "ALEX")],
  _one04)
