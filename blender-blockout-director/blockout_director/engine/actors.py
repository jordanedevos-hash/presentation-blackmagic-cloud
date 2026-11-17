"""Actors as data: a path of timed marks plus acts (kneel, crouch, sit...).

Each actor answers `marks(t)`: the points a camera frames (eyes, head top, soles, a
ladder of body heights for shot sizes) and which way it faces. Heading follows the
velocity, sampled once, so a body never snaps round.

Ported from Sirio Berati's camera-control engine (MIT), engine/cinematic/src/kit/actors.ts.
"""

from __future__ import annotations

import math

from .core import V, clamp, lerp, ramp, track, yaw_lerp

# body heights (m) for a 1.78 m figure, per pose (from the engine's captured rig)
LADDERS = {
    "stand": dict(eye=1.64, top=1.78, chin=1.5, chest=1.2, waist=1.01, thigh=0.7, ankle=0.1),
    "sit": dict(eye=1.3, top=1.43, chin=1.16, chest=0.87, waist=0.68, thigh=0.53, ankle=0.1),
    "kneel": dict(eye=0.96, top=1.01, chin=0.82, chest=0.68, waist=0.54, thigh=0.43, ankle=0.1),
    "crouch": dict(eye=0.95, top=1.06, chin=0.81, chest=0.7, waist=0.58, thigh=0.5, ankle=0.1),
    # lying on the floor after a fall (the pill tips over; eye = head height on the ground)
    "fall": dict(eye=0.25, top=0.42, chin=0.24, chest=0.25, waist=0.22, thigh=0.2, ankle=0.1),
}
POSE_ACTS = ("kneel", "crouch", "sit", "fall")

# stand-in label colours (stripe colour paired with black); one per character, fixed order
TINTS = {
    "red": (0.80, 0.12, 0.10), "yellow": (0.95, 0.80, 0.10), "green": (0.15, 0.70, 0.25),
    "blue": (0.12, 0.35, 0.90), "magenta": (0.85, 0.15, 0.70), "orange": (0.95, 0.45, 0.08),
    "cyan": (0.10, 0.80, 0.85),
}
TINT_ORDER = list(TINTS)


class Marks:
    __slots__ = ("name", "eye", "top", "sole", "height", "facing", "heading", "ladder", "box")

    def __init__(self, name, eye, top, sole, height, facing=None, heading=None, ladder=None, box=None):
        self.name, self.eye, self.top, self.sole, self.height = name, eye, top, sole, height
        self.facing, self.heading, self.ladder, self.box = facing, heading, ladder, box


class Actor:
    DT = 1.0 / 60.0

    def __init__(self, spec: dict):
        self.spec = spec
        self.id = spec["id"]
        self.name = spec.get("name", self.id.title())
        self.kind = spec.get("kind", "human")  # human | prop | vehicle | flyer
        self.height = float(spec.get("height", 1.78 if self.kind == "human" else 1.0))
        self.size = spec.get("size")  # [w, h, d] for props / vehicles / flyers
        if self.size and self.kind != "human":
            self.height = float(self.size[1])
        self.tint = spec.get("tint", "red")
        self.acts = spec.get("acts", [])
        self.look = spec.get("look")  # another actor id the head turns to
        keys = []
        for k in spec["path"]:
            at = k["at"]
            v = [at[0], 0.0, at[1]] if len(at) == 2 else list(at)
            keys.append((float(k["t"]), v))
        keys.sort(key=lambda kv: kv[0])
        self._keys = keys
        self._pos = track(keys)
        self._yaw_keys = [(float(k["t"]), float(k["yaw"])) for k in spec["path"] if k.get("yaw") is not None]
        self.t0 = keys[0][0] - 1.0
        self.t1 = keys[-1][0] + 1.0
        self.others: dict[str, Actor] = {}
        self._build_table()

    # ------------------------------------------------------------- path
    def pos(self, t: float) -> V:
        x, y, z = self._pos(t)
        return V(x, y, z)

    def _key_yaw(self, t):
        best, bd = None, 1e9
        for kt, ky in self._yaw_keys:
            if t >= kt - 0.2:
                d = abs(t - kt)
                if d < bd:
                    bd, best = d, ky
        return best

    def _first_move_yaw(self):
        t = self.t0
        while t < self.t1:
            v = self.pos(t + 0.05) - self.pos(t)
            if math.hypot(v.x, v.z) > 0.01:
                return math.atan2(v.x, v.z)
            t += 0.05
        return None

    def _build_table(self):
        yaw = self._yaw_keys[0][1] if self._yaw_keys else 0.0
        first = min(self.spec["path"], key=lambda k: k["t"])
        if first.get("yaw") is None:
            fm = self._first_move_yaw()
            if fm is not None:
                yaw = fm
        self._tab = []
        n = int(round((self.t1 - self.t0) / self.DT)) + 1
        for i in range(n):
            t = self.t0 + i * self.DT
            p, q = self.pos(t), self.pos(t + self.DT)
            v = q - p
            flat = math.hypot(v.x, v.z) / self.DT
            speed = v.length() / self.DT
            if flat > 0.15:
                yaw = yaw_lerp(yaw, math.atan2(v.x, v.z), clamp(flat / 1.5) * 0.12)
            ky = self._key_yaw(t)
            if ky is not None:
                yaw = yaw_lerp(yaw, ky, clamp(1 - flat / 0.8) * 0.08)
            self._tab.append((yaw, speed))

    def _exact_yaw(self, t):
        ks = self._yaw_keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (ta, ya), (tb, yb) in zip(ks, ks[1:]):
            if t <= tb:
                return ya + (yb - ya) * (t - ta) / (tb - ta)
        return ks[-1][1]

    def _at(self, t):
        if self.spec.get("yaw_exact") and self._yaw_keys:  # a turntable: yaw keyed directly, no smoothing
            return self._exact_yaw(t), 0.0
        x = clamp((t - self.t0) / self.DT, 0, len(self._tab) - 1)
        i = int(math.floor(x))
        j = min(i + 1, len(self._tab) - 1)
        f = x - i
        (ya, sa), (yb, sb) = self._tab[i], self._tab[j]
        return yaw_lerp(ya, yb, f), lerp(sa, sb, f)

    def yaw(self, t):
        return self._at(t)[0]

    def speed(self, t):
        return self._at(t)[1]

    def heading(self, t) -> V:
        y = self.yaw(t)
        return V(math.sin(y), 0.0, math.cos(y))

    def facing(self, t) -> V:
        body = self.heading(t)
        if self.look and self.look in self.others:
            to = (self.others[self.look].pos(t) - self.pos(t)).flat().normalized()
            if to.length() > 0:
                return body.lerp(to, 0.7).normalized()
        return body

    # ------------------------------------------------------------- acts
    def act(self, kind, t):
        w = 0.0
        for a in self.acts:
            if a["kind"] == kind:
                e = a.get("ease", 0.6)
                on = ramp(t, a["t0"], a["t0"] + e)
                off = 1.0 if a.get("t1") is None else 1 - ramp(t, a["t1"] - e, a["t1"])
                w = max(w, on * off)
        return w

    def ladder(self, t, skip=()):
        """Body heights at t (blending standing into kneel/crouch/sit acts), scaled to this actor."""
        lad = dict(LADDERS["stand"])
        for k in POSE_ACTS:
            if k in skip:
                continue
            w = self.act(k, t)
            if w > 0:
                for key in lad:
                    lad[key] = lerp(lad[key], LADDERS[k][key], w)
        s = self.height / 1.78
        return {k: v * s for k, v in lad.items()}

    # ------------------------------------------------------------- marks
    def marks(self, t) -> Marks:
        p = self.pos(t)
        if self.kind == "human":
            L = self.ladder(t)
            up = lambda h: V(p.x, p.y + h, p.z)  # noqa: E731
            ladder = {k: up(L[k]) for k in ("chin", "chest", "waist", "thigh", "ankle")}
            eye, top = up(L["eye"]), up(L["top"])
            fw = self.act("fall", t)
            if fw > 0:  # the body tips backwards: the head lands about a body length behind the feet
                back = self.heading(t) * (-1.45 * fw * self.height / 1.78)
                eye, top = eye + back, top + back
                ladder = {k: v + back * 0.5 for k, v in ladder.items()}
            return Marks(self.name, eye, top, p.copy(), L["top"], self.facing(t), self.heading(t), ladder)
        h = self.height
        eye_at = float(self.spec.get("eye_at", 0.5))
        return Marks(self.name, V(p.x, p.y + h * eye_at, p.z), V(p.x, p.y + h, p.z), p.copy(), h,
                     self.heading(t), self.heading(t), None, self.size)


def human(id_, name, tint, path, acts=None, look=None, height=1.78):
    return {"id": id_, "name": name, "kind": "human", "tint": tint, "path": path, "acts": acts or [],
            "look": look, "height": height}


def mark(t, x, z, yaw=None, y=None):
    """A path key: at (x, z) on the ground (or x, y, z), optional facing yaw in radians."""
    k = {"t": t, "at": [x, z] if y is None else [x, y, z]}
    if yaw is not None:
        k["yaw"] = yaw
    return k


def link(actors: list[Actor]):
    by = {a.id: a for a in actors}
    for a in actors:
        a.others = by
    return by
