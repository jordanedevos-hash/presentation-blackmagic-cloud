"""Small math kit for the camera engine: a 3D vector, easing and path helpers.

Pure Python on purpose: the engine runs inside Blender, under the `bpy` module, or
with a plain interpreter (CLI, tests), so it cannot depend on mathutils.

Convention inside the engine (same as the three.js engine it is ported from):
metres, **Y is up**, the ground is the X/Z plane, an actor with yaw 0 faces +Z.
`blender/build.py` converts to Blender's Z-up world.
"""

from __future__ import annotations

import math


class V:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    # construction / conversion
    @staticmethod
    def of(seq) -> "V":
        if isinstance(seq, V):
            return seq.copy()
        if len(seq) == 2:  # ground point [x, z]
            return V(seq[0], 0.0, seq[1])
        return V(seq[0], seq[1], seq[2])

    def copy(self) -> "V":
        return V(self.x, self.y, self.z)

    def tuple(self):
        return (self.x, self.y, self.z)

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def __repr__(self):
        return f"V({self.x:.3f}, {self.y:.3f}, {self.z:.3f})"

    # arithmetic (always returns a new vector)
    def __add__(self, o):
        return V(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o):
        return V(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, k: float):
        return V(self.x * k, self.y * k, self.z * k)

    __rmul__ = __mul__

    def __truediv__(self, k: float):
        return V(self.x / k, self.y / k, self.z / k)

    def __neg__(self):
        return V(-self.x, -self.y, -self.z)

    def dot(self, o) -> float:
        return self.x * o.x + self.y * o.y + self.z * o.z

    def cross(self, o) -> "V":
        return V(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x)

    def length(self) -> float:
        return math.sqrt(self.dot(self))

    def normalized(self) -> "V":
        n = self.length()
        return self / n if n > 1e-12 else V(0, 0, 0)

    def flat(self) -> "V":
        """Projection on the ground (y = 0)."""
        return V(self.x, 0.0, self.z)

    def with_y(self, y: float) -> "V":
        return V(self.x, y, self.z)

    def lerp(self, o, k: float) -> "V":
        return V(self.x + (o.x - self.x) * k, self.y + (o.y - self.y) * k, self.z + (o.z - self.z) * k)

    def rotated_y(self, ang: float) -> "V":
        """Rotate around the up axis (right-handed, like THREE.Vector3.applyAxisAngle(UP, ang))."""
        c, s = math.cos(ang), math.sin(ang)
        return V(self.x * c + self.z * s, self.y, -self.x * s + self.z * c)

    def distance(self, o) -> float:
        return (self - o).length()


UP = V(0, 1, 0)


def slerp_dir(a: V, b: V, k: float) -> V:
    """Spherical interpolation between two directions (unit result)."""
    a, b = a.normalized(), b.normalized()
    d = max(-1.0, min(1.0, a.dot(b)))
    om = math.acos(d)
    if om < 1e-6:
        return a.lerp(b, k).normalized()
    if math.pi - om < 1e-4:  # opposite: turn around the up axis
        return a.rotated_y(math.pi * k).normalized()
    s = math.sin(om)
    return (a * (math.sin((1 - k) * om) / s) + b * (math.sin(k * om) / s)).normalized()


# --------------------------------------------------------------------- easing

def clamp(x, a=0.0, b=1.0):
    return min(b, max(a, x))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(x):
    t = clamp(x)
    return t * t * (3 - 2 * t)


def smoother(x):
    t = clamp(x)
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_in_out_cubic(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ramp(t, a, b):
    """0 before a, 1 after b, cubic in-out between (the kit's standard move curve)."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return ease_in_out_cubic((t - a) / (b - a))


def ease_out_cubic(x):
    return 1 - (1 - clamp(x)) ** 3


def yaw_lerp(a, b, k):
    d = ((b - a + math.pi) % (2 * math.pi)) - math.pi
    return a + d * k


def hermite(p0, m0, p1, m1, s):
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * m0 + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * m1


def track(keys, start_free=False, end_free=False):
    """Timed keys [(t, [values...])] -> f(t) with Catmull-Rom style tangents, zero velocity at the ends.

    Holds the first/last value outside the key range (a mark is a place to stand).
    """
    n = len(keys)
    dim = len(keys[0][1])
    tang = []
    for i, (t, v) in enumerate(keys):
        out = []
        for d in range(dim):
            if n == 1:
                out.append(0.0)
            elif i == 0:
                out.append((keys[1][1][d] - v[d]) / (keys[1][0] - t) if start_free else 0.0)
            elif i == n - 1:
                out.append((v[d] - keys[i - 1][1][d]) / (t - keys[i - 1][0]) if end_free else 0.0)
            else:
                out.append((keys[i + 1][1][d] - keys[i - 1][1][d]) / (keys[i + 1][0] - keys[i - 1][0]))
        tang.append(out)

    def f(t):
        if t <= keys[0][0]:
            return list(keys[0][1])
        if t >= keys[-1][0]:
            return list(keys[-1][1])
        i = 0
        while t > keys[i + 1][0]:
            i += 1
        (ta, va), (tb, vb) = keys[i], keys[i + 1]
        h = tb - ta
        s = (t - ta) / h
        return [hermite(va[d], tang[i][d] * h, vb[d], tang[i + 1][d] * h, s) for d in range(dim)]

    return f


def catmull_rom_centripetal(points, u):
    """Point on a centripetal Catmull-Rom curve through `points` at u in [0, 1] (uniform in segments)."""
    n = len(points)
    if n == 1:
        return points[0].copy()
    u = clamp(u)
    seg = min(n - 2, int(u * (n - 1)))
    k = u * (n - 1) - seg
    p1, p2 = points[seg], points[seg + 1]
    p0 = points[seg - 1] if seg > 0 else p1 + (p1 - p2)
    p3 = points[seg + 2] if seg + 2 < n else p2 + (p2 - p1)

    def tj(ti, a, b):
        return ti + max(1e-4, (b - a).length() ** 0.5)

    t0 = 0.0
    t1 = tj(t0, p0, p1)
    t2 = tj(t1, p1, p2)
    t3 = tj(t2, p2, p3)
    t = t1 + (t2 - t1) * k

    def mix(a, b, ta, tb):
        return a * ((tb - t) / (tb - ta)) + b * ((t - ta) / (tb - ta))

    a1 = mix(p0, p1, t0, t1)
    a2 = mix(p1, p2, t1, t2)
    a3 = mix(p2, p3, t2, t3)
    b1 = mix(a1, a2, t0, t2)
    b2 = mix(a2, a3, t1, t3)
    return mix(b1, b2, t1, t2)


def speed_ramp(marks):
    """A world clock from [(film time, playback rate)] marks (1 real time, 0.02 nearly frozen), rates eased
    between marks and integrated, so the world's clock never jumps (bullet time, slow-motion beats)."""
    step = 1 / 240
    end = marks[-1][0] + 60

    def rate(t):
        if t <= marks[0][0]:
            return marks[0][1]
        for i in range(1, len(marks)):
            if t < marks[i][0]:
                (a, ra), (b, rb) = marks[i - 1], marks[i]
                k = (t - a) / (b - a)
                return ra + (rb - ra) * k * k * (3 - 2 * k)
        return marks[-1][1]

    table = [0.0]
    t = step
    while t <= end:
        table.append(table[-1] + rate(t - step / 2) * step)
        t += step

    def clock(t):
        if t <= 0:
            return t * marks[0][1]
        x = t / step
        i = min(int(x), len(table) - 2)
        return table[i] + (table[i + 1] - table[i]) * (x - i)
    return clock


def run_path(points, speeds, dt=0.1):
    """Path keys along a smooth curve through ground points [(x, z)...] at a speed profile [(t, m/s)...]."""
    pts = [V(p[0], 0, p[1]) for p in points]
    dense = [catmull_rom_centripetal(pts, i / 400) for i in range(401)]
    acc = [0.0]
    for a, b in zip(dense, dense[1:]):
        acc.append(acc[-1] + (b - a).length())
    L = acc[-1]

    def at(s):
        s = clamp(s, 0, L)
        j = 0
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        k = (s - acc[j]) / max(1e-9, acc[j + 1] - acc[j])
        return dense[j].lerp(dense[j + 1], k)

    def v(t):
        for i in range(1, len(speeds)):
            if t <= speeds[i][0]:
                (ta, va), (tb, vb) = speeds[i - 1], speeds[i]
                return va + (vb - va) * (t - ta) / (tb - ta)
        return speeds[-1][1]

    keys, s, t = [], 0.0, speeds[0][0]
    while t <= speeds[-1][0] + 1e-6:
        p = at(s)
        keys.append({"t": round(t, 3), "at": [p.x, p.z]})
        for i in range(10):
            s += v(t + dt * (i + 0.5) / 10) * dt / 10
        t += dt
    return keys


class Cam:
    """A camera at one instant: position, look-at target, focal length (mm), roll (rad), screen shake (rad)."""

    __slots__ = ("pos", "target", "mm", "roll", "shake", "focus")

    def __init__(self, pos: V, target: V, mm: float, roll: float = 0.0, shake=(0.0, 0.0), focus=None):
        self.pos, self.target, self.mm, self.roll, self.shake, self.focus = pos, target, mm, roll, shake, focus

    def copy(self, **kw):
        c = Cam(self.pos.copy(), self.target.copy(), self.mm, self.roll, self.shake, self.focus)
        for k, v in kw.items():
            setattr(c, k, v)
        return c
