"""Named camera moves (rigs).

Each rig places the camera from the subject and the planned shot size (the framer),
then moves it the way that rig moves: eased in and out of composed holds, one
dominant axis, the aim kept on the subject's eyes. Every rig returns a pure function
of time t (seconds) -> Cam, so any frame can be evaluated on its own.

`S` below is a subject: a function t -> Marks (see actors.Actor.marks).

Ported from Sirio Berati's camera-control engine (MIT),
engine/cinematic/src/kit/rigs.ts. The film-path presets (E.T. dataset) are not ported.
"""

from __future__ import annotations

import math

from .core import UP, Cam, V, catmull_rom_centripetal, clamp, lerp, ramp, slerp_dir, smoother
from .framer import CUT, FULL, aim_for, frame_for, frame_height, sensor_h


class Frame:
    """A planned framing: shot size, lens, angle round the subject (deg, 0 = in front,
    90 = its left, 180 = behind), height off eye level (m), optional screen position."""

    __slots__ = ("size", "mm", "deg", "rise", "at")

    def __init__(self, size="MS", mm=35.0, deg=None, rise=None, at=None):
        self.size, self.mm, self.deg, self.rise, self.at = size, float(mm), deg, rise, at

    @staticmethod
    def of(d):
        if isinstance(d, Frame):
            return d
        return Frame(d.get("size", "MS"), d.get("mm", 35), d.get("deg"), d.get("rise"), d.get("at"))


def F(size="MS", mm=35.0, deg=None, rise=None, at=None):
    return Frame(size, mm, deg, rise, at)


def around(m, deg: float) -> V:
    """Direction from the subject, `deg` round from its facing (0 front, 90 its left, 180 behind)."""
    base = m.heading or m.facing or V(0, 0, 1)
    return base.flat().normalized().rotated_y(math.radians(deg))


def prog(t, t0, t1, hold):
    return ramp(t, t0 + hold, t1 - hold)


def lag(f, t, w=0.4) -> V:
    """A point averaged over a short window: how an operator follows (a beat behind, never twitching)."""
    o = V(0, 0, 0)
    for i in range(7):
        o = o + f(t - w / 2 + w * i / 6)
    return o * (1 / 7)


def lead_room(pos: V, m, amount=1 / 3):
    if not m.facing:
        return (0.0, 1 / 3)
    to_cam = (pos - m.eye).flat().normalized()
    right = (-to_cam).cross(UP).normalized()
    side = m.facing.flat().normalized().dot(right)
    return (0.0 if abs(side) < 0.3 else -math.copysign(1, side) * amount, 1 / 3)


def framed(m, f: Frame) -> Cam:
    c = frame_for(m, f.size, f.mm, around(m, 30 if f.deg is None else f.deg), f.rise or 0.0, f.at)
    if f.at is None:
        if f.size in FULL:
            c.target = aim_for(c.pos, m.top.lerp(m.sole, 0.5), f.mm, (lead_room(c.pos, m)[0], 0.0))
        else:
            c.target = aim_for(c.pos, m.eye, f.mm, lead_room(c.pos, m))
    return c


def _upper(size):
    return 0.0 if size in ("WS", "EWS") else 1 / 3


# ======================================================================= rigs

def zoom(S, f: Frame, mm1, t0, t1, t, hold=0.3):
    """Camera stays put, only the focal length changes (slow creep or crash zoom)."""
    c = framed(S(t), f)

    def cam(x):
        k = prog(x, t0, t1, hold)
        mm = f.mm * (mm1 / f.mm) ** k
        return Cam(c.pos.copy(), aim_for(c.pos, S(x).eye, mm, (0, 0.05)), mm)
    return cam


def tilt_reveal(pos: V, a: V, b: V, mm, t0, t1, hold=0.5):
    """A tilt (or pan) from a fixed position, the head turning from point a to point b."""
    da, db = (a - pos).normalized(), (b - pos).normalized()

    def cam(t):
        k = prog(t, t0, t1, hold)
        d = slerp_dir(da, db, k)
        return Cam(pos.copy(), pos + d * 10, mm)
    return cam


def truck(a: V, b: V, direction: V, mm, t0, t1, look=None, hold=0.4):
    """Slide sideways along a line a->b, aim held parallel (or on `look(t)`): parallax."""
    def cam(t):
        k = prog(t, t0, t1, hold)
        pos = a.lerp(b, k)
        tgt = aim_for(pos, look(t), mm, (0, 0.1)) if look else pos + direction.normalized() * 10
        return Cam(pos, tgt, mm)
    return cam


def locked(S, f: Frame, t):
    """Locked off: framed once on the subject at time t, then never moves."""
    c = framed(S(t), f)
    return lambda x: c.copy()


def pan_with(S, f: Frame, t, lag_w=0.35):
    pos = framed(S(t), f).pos

    def cam(x):
        e = lag(lambda y: S(y).eye, x, lag_w)
        return Cam(pos.copy(), aim_for(pos, e, f.mm, (0, 1 / 3)), f.mm)
    return cam


def dolly(S, a: Frame, size_b, t0, t1, hold=0.5):
    """Push in (or pull out): travel along one line from size a to size b."""
    m0 = S(t0)
    deg = 30 if a.deg is None else a.deg
    rise = a.rise or 0.0
    A = frame_for(m0, a.size, a.mm, around(m0, deg), rise)
    dA = (A.pos - m0.eye).flat().length()
    B0 = frame_for(m0, size_b, a.mm, around(m0, deg), 0.0)
    dB = (B0.pos - m0.eye).flat().length()
    B = frame_for(m0, size_b, a.mm, around(m0, deg), rise * dB / max(0.01, dA))

    def cam(t):
        k = prog(t, t0, t1, hold)
        m = S(t)
        pos = A.pos.lerp(B.pos, k) + (m.eye - m0.eye)
        return Cam(pos, aim_for(pos, m.eye, a.mm, lead_room(pos, m)), a.mm)
    return cam


def dolly_zoom(S, size, mm0, mm1, deg, t0, t1, hold=0.4):
    """Travel and zoom together: the subject's size holds while the space behind stretches."""
    m0 = S(t0)
    d_dir = around(m0, deg)

    def cam(t):
        k = prog(t, t0, t1, hold)
        m = S(t)
        mm = lerp(mm0, mm1, smoother(k))
        d = frame_height(m, size) * mm / sensor_h()
        pos = m.eye + d_dir * d
        return Cam(pos, aim_for(pos, m.eye, mm, (0, 1 / 3)), mm)
    return cam


def orbit(S, f: Frame, a0, a1, t0, t1, rise1=None, hold=0.4):
    """Orbit round the subject from deg a0 to a1 at a held size, optional rise."""
    m0 = S(t0)

    def cam(t):
        k = prog(t, t0, t1, hold)
        m = S(t)
        deg = lerp(a0, a1, k)
        r0 = f.rise or 0.0
        rise = lerp(r0, r0 if rise1 is None else rise1, k)
        c = frame_for(m, f.size, f.mm, around(m0, deg), rise)
        return Cam(c.pos, aim_for(c.pos, m.eye, f.mm, (0, _upper(f.size))), f.mm)
    return cam


def crane(S, f: Frame, rise0, rise1, t0, t1, dist1=1.0, hold=0.5):
    """The arm rises (or falls) from rise0 to rise1 m off eye level, head keeping the subject framed;
    dist1 (multiple of start distance) swings it out or in."""
    m0 = S(t0)
    base = frame_for(m0, f.size, f.mm, around(m0, 30 if f.deg is None else f.deg), 0.0)
    out0 = (base.pos - m0.eye).flat()

    def cam(t):
        k = prog(t, t0, t1, hold)
        m = S(t)
        pos = m.eye + out0 * lerp(1, dist1, k) + V(0, lerp(rise0, rise1, k), 0)
        return Cam(pos, aim_for(pos, m.eye, f.mm, (0, _upper(f.size))), f.mm)
    return cam


def follow(S, f: Frame, lag_w=0.6):
    """Steadicam follow: behind (deg 180) or leading (deg 0) at a held size, a beat behind."""
    deg = 180 if f.deg is None else f.deg

    def cam(t):
        m = S(t)
        e = lag(lambda y: S(y).eye, t, lag_w)
        d_dir = lag(lambda y: around(S(y), deg), t, lag_w * 1.5).normalized()
        e = e.with_y(lag(lambda y: S(y).eye, t, 1.4).y)
        d = frame_height(m, f.size) * f.mm / sensor_h()
        pos = e + d_dir * d + V(0, 0.15 if f.rise is None else f.rise, 0)
        return Cam(pos, aim_for(pos, e, f.mm, (0, 1 / 3)), f.mm)
    return cam


def track_side(S, f: Frame, side=1, lead=0.6):
    """Tracking alongside: parallel to the subject, side-on, leading slightly."""
    def cam(t):
        m = S(t)
        e = lag(lambda y: S(y).eye, t, 0.5)
        fwd = lag(lambda y: around(S(y), 0), t, 0.8).normalized()
        e = e.with_y(lag(lambda y: S(y).eye, t, 2.0).y)
        d = frame_height(m, f.size) * f.mm / sensor_h()
        pos = e + fwd.rotated_y(side * math.pi / 2) * d + fwd * lead + V(0, f.rise or 0.0, 0)
        return Cam(pos, aim_for(pos, e, f.mm, lead_room(pos, m)), f.mm)
    return cam


def ots(fg, bg, mm, side=1, back=0.9, off=0.45, drift=0.0, t0=0.0, t1=1.0):
    """Over the shoulder of fg onto bg (side +1 = over the right shoulder)."""
    def cam(t):
        a, b = fg(t), bg(t)
        k = ramp(t, t0, t1)
        look = (b.eye - a.eye).flat().normalized()
        right = look.cross(UP).normalized()
        pos = a.eye + look * -(back - drift * k) + right * (side * off) + V(0, 0.08, 0)
        return Cam(pos, aim_for(pos, b.eye, mm, (side * 0.3, 1 / 3)), mm)
    return cam


def whip(a, b, tw, dur=0.35):
    """Hold on shot a, then swing to b's aim in `dur` seconds; position stays a's."""
    def cam(t):
        if t <= tw:
            return a(t)
        A, B = a(tw), b(t)
        k = smoother((t - tw) / dur)
        da = (A.target - A.pos).normalized()
        db = (B.target - A.pos).normalized()
        d = slerp_dir(da, db, k)
        return Cam(A.pos.copy(), A.pos + d * 10, lerp(A.mm, B.mm, k))
    return cam


def chase(S, back, up, mm, side=0.0, lag_w=0.8):
    """Chase drone: behind and above a moving subject, matched to its speed."""
    def cam(t):
        e = lag(lambda y: S(y).eye, t, lag_w)
        fwd = lag(lambda y: around(S(y), 0), t, lag_w * 1.4).normalized()
        right = fwd.cross(UP).normalized()
        pos = e + fwd * -back + V(0, up, 0) + right * side
        return Cam(pos, aim_for(pos, S(t).eye, mm, (0, 0.15)), mm)
    return cam


def fpv(S, back, up, mm, weave=0.8):
    """FPV drone: low and close, quick reactions, weaving; banks into turns."""
    def cam(t):
        e = lag(lambda y: S(y).eye, t, 0.25)
        fwd = lag(lambda y: around(S(y), 0), t, 0.4).normalized()
        right = fwd.cross(UP).normalized()
        pos = e + fwd * -back + V(0, up, 0) + right * (weave * math.sin(t * 0.9))
        # bank: roll with the turn rate
        h0 = around(S(t - 0.15), 0)
        h1 = around(S(t + 0.15), 0)
        turn = math.atan2(h0.cross(h1).y, h0.dot(h1))
        roll = clamp(-turn * 1.2, -0.5, 0.5) + 0.06 * weave * math.cos(t * 0.9)
        return Cam(pos, aim_for(pos, S(t).eye, mm, (0, 0.45)), mm, roll)
    return cam


def chain(segs, blend=0.8):
    """One take made of several moves: [(from_t, cam_fn), ...]; neighbours blend over `blend` s."""
    segs = sorted(segs, key=lambda s: s[0])

    def mix(A: Cam, B: Cam, k):
        pos = A.pos.lerp(B.pos, k)
        da, db = (A.target - A.pos).normalized(), (B.target - B.pos).normalized()
        d = slerp_dir(da, db, k)
        return Cam(pos, pos + d * 10, A.mm * (B.mm / A.mm) ** k, lerp(A.roll, B.roll, k))

    def cam(t):
        i = 0
        while i + 1 < len(segs) and t >= segs[i + 1][0]:
            i += 1
        here = segs[i][1](t)
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        prv = segs[i - 1] if i > 0 else None
        if nxt and t > nxt[0] - blend / 2:
            return mix(here, nxt[1](t), smoother((t - (nxt[0] - blend / 2)) / blend))
        if prv and t < segs[i][0] + blend / 2:
            return mix(prv[1](t), here, smoother((t - (segs[i][0] - blend / 2)) / blend))
        return here
    return cam


def spline(keys):
    """Programmed path: keys [{t, pos: V, look: V or f(t), mm}] on a centripetal Catmull-Rom,
    linear through the keys, eased once over the whole move."""
    pts = [k["pos"] for k in keys]
    n = len(keys) - 1

    def look_of(k, t):
        return k["look"](t) if callable(k["look"]) else k["look"]

    def lin(x):
        j = 0
        while j < n - 1 and x > keys[j + 1]["t"]:
            j += 1
        return (j + ramp(x, keys[j]["t"], keys[j + 1]["t"])) / n

    def cam(t):
        e = smoother(ramp(t, keys[0]["t"], keys[n]["t"]))
        tt = keys[0]["t"] + e * (keys[n]["t"] - keys[0]["t"])
        u = lin(tt)
        i = min(n - 1, int(math.floor(u * n)))
        k = u * n - i
        pos = catmull_rom_centripetal(pts, u)
        tgt = look_of(keys[i], t).lerp(look_of(keys[i + 1], t), k)
        mm = keys[i]["mm"] * (keys[i + 1]["mm"] / keys[i]["mm"]) ** k
        return Cam(pos, tgt, mm)
    return cam


def snorricam(S, off, mm):
    """Body-mounted camera facing back at the subject: subject holds still, world swings."""
    def cam(t):
        m = S(t)
        fwd = (m.heading or m.facing or V(0, 0, 1)).flat().normalized()
        right = fwd.cross(UP).normalized()
        chest = m.ladder["chest"] if m.ladder else m.eye.lerp(m.sole, 0.3)
        pos = chest + right * off[0] + V(0, off[1], 0) + fwd * off[2]
        return Cam(pos, aim_for(pos, m.eye, mm, (0, 0.2)), mm)
    return cam


def shake(cam_fn, amt=1.0, seed=1.0):
    """Operator's hands on any move: slow drift + quicker tremor (deterministic).
    amt 1 calm handheld, 3 run-and-gun, 6 impact."""
    def n(t, f, p):
        return math.sin(t * f + p) * 0.6 + math.sin(t * f * 2.3 + p * 1.7) * 0.3 + math.sin(t * f * 5.1 + p * 0.3) * 0.1

    def cam(t):
        c = cam_fn(t)
        a = 0.0016 * amt
        sh = (n(t, 1.3, seed) * a + n(t, 7.1, seed * 3) * a * 0.25,
              n(t, 1.1, seed * 2) * a + n(t, 6.3, seed * 5) * a * 0.25)
        return c.copy(shake=sh, roll=c.roll + n(t, 0.9, seed * 7) * a * 0.6)
    return cam


def with_roll(cam_fn, roll_fn):
    def cam(t):
        return cam_fn(t).copy(roll=roll_fn(t))
    return cam


def dive(S, a: V, b: V, mm0, mm1, t0, t1):
    """A drop or dive along a line a->b with gravity's ease, aim held on the subject."""
    def cam(t):
        k = ramp(t, t0, t1)
        e = k * k * (1.6 - 0.6 * k)
        pos = a.lerp(b, e)
        mm = mm0 * (mm1 / mm0) ** e
        return Cam(pos, aim_for(pos, S(t).eye, mm, (0, 0.2)), mm)
    return cam


def pov(S, mm=24, bob=0.025, look_down=0.5, turn=None):
    """Point of view at the subject's eyes, a step bob, optional head turn (deg range, t0, t1)."""
    def cam(t):
        m = S(t)
        f = (m.heading or m.facing or V(0, 0, 1)).flat().normalized()
        b = abs(math.sin(t * 3.4)) * bob
        pos = m.eye + f * 0.4 + V(0, b, 0)
        d = f
        if turn:
            d0, d1, ta, tb = turn
            d = f.rotated_y(math.radians(lerp(d0, d1, smoother(ramp(t, ta, tb)))))
        return Cam(pos, pos + d * 8 + V(0, -look_down, 0), mm)
    return cam


RIG_NAMES = {
    "locked": "plan fixe", "pan_with": "panoramique d'accompagnement", "zoom": "zoom",
    "tilt_reveal": "panoramique de révélation", "truck": "travelling latéral (parallaxe)",
    "dolly": "travelling avant/arrière", "dolly_zoom": "dolly zoom", "orbit": "orbite",
    "crane": "grue", "follow": "steadicam", "track_side": "travelling d'accompagnement",
    "ots": "amorce épaule", "whip": "whip pan", "chase": "drone de poursuite", "fpv": "drone FPV",
    "chain": "plan-séquence enchaîné", "spline": "trajectoire programmée", "snorricam": "snorricam",
    "dive": "piqué / chute", "pov": "caméra subjective",
}
