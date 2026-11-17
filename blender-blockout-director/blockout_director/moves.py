"""Camera move library.

Every move is a pure function of normalized time ``t`` (0..1, already eased
unless the move handles its own timing) and a :class:`MoveContext`. It returns a
:class:`Pose`: camera position, aim point, focal length and roll. ``rig.py``
turns poses into keyframes. No bpy here, only mathutils, so moves are easy to
test and to add.
"""

import math
from dataclasses import dataclass, field
from typing import Callable, Optional

from mathutils import Vector

Z = Vector((0.0, 0.0, 1.0))


@dataclass
class MoveContext:
    target: Vector  # subject ground position at t=0
    aim_height: float  # height of the point we look at, above target
    distance: float
    height: float
    lens: float
    azimuth: float  # radians, 0 = camera in front of subject (-Y side)
    sweep: float  # radians, for orbit / pan type moves
    intensity: float  # scales the amplitude of the move
    subject_at: Optional[Callable[[float], Vector]] = None  # moving subject

    def subject(self, t: float) -> Vector:
        if self.subject_at is not None:
            return self.subject_at(t)
        return self.target.copy()

    def aim(self, t: float = 0.0) -> Vector:
        return self.subject(t) + Z * self.aim_height


@dataclass
class Pose:
    pos: Vector
    aim: Vector
    lens: float
    roll: float = 0.0  # radians, around the view axis
    yaw_hint: float = 0.0  # used when looking straight up/down


@dataclass
class Move:
    id: str
    label: str  # UI label (French)
    icon: str
    prompt: str  # English camera description for AI video prompts
    fn: Callable[[float, MoveContext], Pose]
    lens: float = 35.0  # preset default focal length
    distance: float = 6.0
    height: float = 1.6
    sweep_deg: float = 90.0
    own_timing: bool = False  # move ignores the user easing
    tags: list = field(default_factory=list)


# --------------------------------------------------------------------------
# helpers


def horiz(az: float) -> Vector:
    """Unit vector from subject toward camera for azimuth ``az``."""
    return Vector((math.sin(az), -math.cos(az), 0.0))


def side(az: float) -> Vector:
    return Vector((math.cos(az), math.sin(az), 0.0))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return p0 * (u ** 3) + p1 * (3 * u * u * t) + p2 * (3 * u * t * t) + p3 * (t ** 3)


def bezier_tangent(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (p1 - p0) * (3 * u * u) + (p2 - p1) * (6 * u * t) + (p3 - p2) * (3 * t * t)


# --------------------------------------------------------------------------
# moves


def orbit(t, c):
    a = c.azimuth + c.sweep * c.intensity * t
    pos = c.subject(t) + horiz(a) * c.distance + Z * c.height
    return Pose(pos, c.aim(t), c.lens)


def spiral(t, c):
    a = c.azimuth + c.sweep * c.intensity * t
    d = c.distance * (1.0 + 0.4 * t)
    h = lerp(0.4, c.height + 6.0 * c.intensity, t)
    return Pose(c.subject(t) + horiz(a) * d + Z * h, c.aim(t), c.lens)


def bullet(t, c):
    span = c.sweep * c.intensity
    a = c.azimuth - span / 2 + span * t
    pos = c.subject(t) + horiz(a) * c.distance + Z * c.aim_height
    return Pose(pos, c.aim(t), c.lens)


def dolly_in(t, c):
    d = max(0.5, c.distance * (1.6 - 1.1 * c.intensity * t))
    return Pose(c.subject(t) + horiz(c.azimuth) * d + Z * c.height, c.aim(t), c.lens)


def dolly_out(t, c):
    d = c.distance * (0.5 + 1.4 * c.intensity * t)
    return Pose(c.subject(t) + horiz(c.azimuth) * d + Z * c.height, c.aim(t), c.lens)


def dolly_zoom(t, c):
    # Camera pulls back while the focal length grows so the subject keeps
    # the same size on screen: lens / distance stays constant.
    d0 = c.distance * 0.6
    d = d0 * (1.0 + 2.2 * c.intensity * t)
    lens = c.lens * d / d0
    pos = c.subject(t) + horiz(c.azimuth) * d + Z * c.aim_height
    return Pose(pos, c.aim(t), lens)


def crane_up(t, c):
    h = lerp(0.4, 0.4 + 7.0 * c.intensity, t)
    return Pose(c.subject(t) + horiz(c.azimuth) * c.distance + Z * h, c.aim(t), c.lens)


def crane_down(t, c):
    return crane_up(1.0 - t, c)


def drone_reveal(t, c):
    behind = horiz(c.azimuth + math.pi)
    ahead = -behind
    d = c.distance * lerp(0.4, 0.4 + 3.0 * c.intensity, t)
    h = lerp(c.aim_height + 0.3, c.aim_height + 14.0 * c.intensity, t)
    pos = c.subject(t) + behind * d + Z * h
    far = c.subject(t) + ahead * 60.0 + Z * 4.0
    aim = c.aim(t).lerp(far, smooth(t) * 0.85)
    return Pose(pos, aim, c.lens)


def _fpv_points(c):
    u = horiz(c.azimuth)
    s = side(c.azimuth)
    k = c.intensity
    T = c.target
    p0 = T + u * c.distance * 4.0 + Z * 14.0 * k
    p1 = T + u * c.distance * 2.0 + Z * 10.0 * k
    p2 = T + u * 1.5 + s * 1.8 + Z * 0.6
    p3 = T - u * c.distance * 2.0 + s * 1.2 + Z * 1.2
    return p0, p1, p2, p3


def _heading(v):
    return math.atan2(v.y, v.x)


def fpv_dive(t, c):
    pts = _fpv_points(c)
    pos = bezier(*pts, t)
    tan = bezier_tangent(*pts, t)
    if tan.length < 1e-6:
        tan = Vector((0, 1, 0))
    look_ahead = pos + tan.normalized() * 6.0
    aim = c.aim(t).lerp(look_ahead, smooth(t * 1.4))
    # bank into the turn: roll follows the heading change rate
    dt = 0.02
    h0 = _heading(bezier_tangent(*pts, max(0.0, t - dt)))
    h1 = _heading(bezier_tangent(*pts, min(1.0, t + dt)))
    dh = (h1 - h0 + math.pi) % (2 * math.pi) - math.pi
    roll = max(-0.6, min(0.6, -dh / (2 * dt) * 0.25))
    return Pose(pos, aim, c.lens, roll)


def top_down(t, c):
    h = lerp(c.distance * 2.5, c.distance * 2.5 * (1.0 - 0.5 * c.intensity), t)
    pos = c.subject(t) + Z * h
    yaw = c.azimuth + c.sweep * t
    return Pose(pos, c.subject(t), c.lens, 0.0, yaw)


def hero_low(t, c):
    d = c.distance * lerp(0.9, 0.9 - 0.45 * c.intensity, t)
    pos = c.subject(t) + horiz(c.azimuth) * d + Z * 0.25
    return Pose(pos, c.aim(t) + Z * 0.2, c.lens)


def dutch(t, c):
    d = max(0.6, c.distance * (1.3 - 0.6 * c.intensity * t))
    pos = c.subject(t) + horiz(c.azimuth) * d + Z * c.height
    roll = math.radians(28.0) * c.intensity * t
    return Pose(pos, c.aim(t), c.lens, roll)


def tracking(t, c):
    s = side(c.azimuth)
    truck = s * c.distance * 0.8 * c.intensity * (t - 0.5) * 2.0
    pos = c.subject(t) + horiz(c.azimuth) * c.distance + Z * c.height + truck * 0.5
    return Pose(pos, c.aim(t), c.lens)


def whip_pan(t, c):
    pos = c.target + horiz(c.azimuth) * c.distance + Z * c.height
    to_subj = c.aim(0.0) - pos
    w = 1.0 / (1.0 + math.exp(-(t - 0.5) * 22.0))  # fast snap in the middle
    ang = c.sweep * w
    ca, sa = math.cos(ang), math.sin(ang)
    v = Vector((to_subj.x * ca - to_subj.y * sa, to_subj.x * sa + to_subj.y * ca, to_subj.z))
    return Pose(pos, pos + v, c.lens)


def push_through(t, c):
    # Fast push from far away straight at the subject, passing just over its
    # head: the classic "fly through" transition.
    u = horiz(c.azimuth)
    start = c.subject(t) + u * c.distance * 3.0 + Z * (c.aim_height + 0.2)
    end = c.subject(t) - u * c.distance * 0.8 * c.intensity + Z * (c.aim_height + 0.6)
    pos = start.lerp(end, t)
    aim = pos - u * 10.0 + Z * (-0.15)
    return Pose(pos, aim, c.lens)


MOVES = [
    Move("ORBIT", "Orbite", "ORIENTATION_GIMBAL",
         "slow orbiting camera circling around the subject", orbit,
         lens=35, distance=6, height=1.8, sweep_deg=120),
    Move("SPIRAL", "Spirale montante", "FORCE_VORTEX",
         "spiraling camera rising up around the subject", spiral,
         lens=28, distance=6, height=1.0, sweep_deg=270),
    Move("BULLET", "Bullet time", "TIME",
         "bullet-time camera sweeping a fast 180-degree arc around the frozen subject", bullet,
         lens=35, distance=3.5, height=1.6, sweep_deg=180),
    Move("DOLLY_IN", "Travelling avant", "TRIA_UP",
         "smooth dolly push-in toward the subject", dolly_in,
         lens=40, distance=6, height=1.6),
    Move("DOLLY_OUT", "Travelling arrière", "TRIA_DOWN",
         "slow dolly pull-back away from the subject", dolly_out,
         lens=35, distance=6, height=1.6),
    Move("DOLLY_ZOOM", "Dolly zoom (Vertigo)", "VIEW_ZOOM",
         "dolly zoom vertigo effect: the camera pulls back while zooming in, "
         "the subject stays the same size while the background stretches", dolly_zoom,
         lens=24, distance=6, height=1.6),
    Move("CRANE_UP", "Grue montante", "SORT_DESC",
         "crane shot rising high above the subject while tilting down", crane_up,
         lens=28, distance=7, height=1.6),
    Move("CRANE_DOWN", "Grue descendante", "SORT_ASC",
         "crane shot descending from high above down to the subject's eye level", crane_down,
         lens=28, distance=7, height=1.6),
    Move("DRONE_REVEAL", "Révélation drone", "WORLD",
         "aerial drone shot starting close behind the subject, then rising and pulling back "
         "to reveal the vast environment ahead", drone_reveal,
         lens=24, distance=5, height=1.6),
    Move("FPV_DIVE", "Plongée FPV", "MOD_PHYSICS",
         "high-speed FPV drone dive from the sky, banking hard and skimming right past the subject",
         fpv_dive, lens=16, distance=8, height=2.0),
    Move("TOP_DOWN", "Zénithale rotative", "AXIS_TOP",
         "overhead top-down god's-eye shot, slowly rotating while descending", top_down,
         lens=28, distance=6, height=1.6, sweep_deg=90),
    Move("HERO_LOW", "Contre-plongée héroïque", "OUTLINER_OB_ARMATURE",
         "low-angle hero shot from ground level, pushing in on the subject", hero_low,
         lens=18, distance=5, height=0.25),
    Move("DUTCH", "Dutch angle", "DRIVER_ROTATIONAL_DIFFERENCE",
         "push-in with a progressively increasing dutch tilt, uneasy tension", dutch,
         lens=32, distance=5, height=1.6),
    Move("TRACKING", "Travelling latéral", "ARROW_LEFTRIGHT",
         "lateral tracking shot moving alongside the subject", tracking,
         lens=50, distance=5, height=1.5),
    Move("WHIP_PAN", "Whip pan", "FORWARD",
         "static camera snapping into a fast whip pan away from the subject", whip_pan,
         lens=35, distance=5, height=1.6, sweep_deg=100, own_timing=True),
    Move("PUSH_THROUGH", "Fly-through", "PLAY",
         "fast fly-through: the camera rushes toward the subject and passes just over its head",
         push_through, lens=20, distance=6, height=1.6),
]

BY_ID = {m.id: m for m in MOVES}


def ease(t: float, mode: str) -> float:
    t = min(max(t, 0.0), 1.0)
    if mode == "LINEAR":
        return t
    if mode == "IN":
        return t ** 3
    if mode == "OUT":
        return 1.0 - (1.0 - t) ** 3
    if mode == "SNAP":
        return 1.0 / (1.0 + math.exp(-(t - 0.5) * 14.0))
    # IN_OUT (smootherstep)
    return t * t * t * (t * (t * 6 - 15) + 10)
