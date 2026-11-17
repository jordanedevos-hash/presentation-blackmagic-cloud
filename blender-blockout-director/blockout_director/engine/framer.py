"""The shot-size framer: place a camera from the subject, the lens and the shot size.

distance = frame height the size needs x focal length / sensor height. Close sizes
put the eyes on the upper third; full-figure sizes centre the figure.

Ported from Sirio Berati's camera-control engine (MIT), engine/cinematic/src/framer.ts.
Sensor: 36 mm wide (full frame, horizontal fit), height = 36 / aspect.
"""

from __future__ import annotations

import math

from .core import V

SIZES = ("ECU", "CU", "MCU", "MS", "MWS", "FS", "WS", "EWS", "INSERT")
SIZE_NAMES_FR = {
    "ECU": "très gros plan", "CU": "gros plan", "MCU": "plan rapproché poitrine", "MS": "plan taille",
    "MWS": "plan américain", "FS": "plan en pied", "WS": "plan large", "EWS": "plan très large",
    "INSERT": "insert",
}
SIZE_NAMES_EN = {
    "ECU": "extreme close-up", "CU": "close-up", "MCU": "medium close-up", "MS": "medium shot",
    "MWS": "medium wide shot", "FS": "full shot", "WS": "wide shot", "EWS": "extreme wide shot",
    "INSERT": "insert",
}

_state = {"aspect": 16 / 9}


def set_aspect(aspect: float):
    _state["aspect"] = float(aspect)


def aspect() -> float:
    return _state["aspect"]


def sensor_h() -> float:
    return 36.0 / _state["aspect"]


# where the frame's bottom edge sits on the body (share of height from the head top)
CUT = {"ECU": 0.1, "CU": 0.2, "MCU": 0.3, "MS": 0.48, "MWS": 0.66}
# full-figure sizes: the figure's share of frame height
SHARE = {"FS": 0.82, "WS": 0.5, "EWS": 0.07, "INSERT": 0.75}
# [upper mark, lower mark, how far down between them]
BAND = {"ECU": ("eye", "chin", 0.5), "CU": ("chin", "chest", 0.5), "MCU": ("chin", "chest", 0.75),
        "MS": ("chest", "waist", 0.6), "MWS": ("thigh", "ankle", 0.06)}

FULL = {"WS", "FS", "EWS"}


def frame_height(m, size: str) -> float:
    """Frame height (m) at the subject that gives this shot size."""
    if size in CUT:
        if m.ladder:
            a, b, k = BAND[size]
            ya = m.eye.y if a == "eye" else m.ladder[a].y
            edge = ya + (m.ladder[b].y - ya) * k
        else:
            edge = m.top.y - CUT[size] * m.height
        return 1.5 * max(0.05, m.eye.y - edge)
    return m.height / SHARE[size]


def distance_for(m, size: str, mm: float) -> float:
    return frame_height(m, size) * mm / sensor_h()


def aim_for(pos: V, p: V, mm: float, ndc=(0.0, 0.0)) -> V:
    """A look-at target that puts world point p at screen position ndc (-1..1, no roll)."""
    tan_v = sensor_h() / 2 / mm
    tan_h = tan_v * _state["aspect"]
    d = p - pos
    yaw = math.atan2(d.x, d.z)
    pitch = math.atan2(d.y, math.hypot(d.x, d.z))
    a = math.atan(ndc[0] * tan_h)
    b = math.atan((ndc[1] * tan_v) / math.sqrt(1 + (ndc[0] * tan_h) ** 2))
    y2, p2 = yaw + a, pitch - b
    L = d.length()
    return pos + V(math.sin(y2) * math.cos(p2), math.sin(p2), math.cos(y2) * math.cos(p2)) * L


def frame_for(m, size: str, mm: float, from_dir: V, rise: float = 0.0, at=None):
    """Camera (pos, target) framing marks m at `size` on `mm`, from horizontal direction `from_dir`."""
    from .core import Cam

    F = frame_height(m, size)
    d = F * mm / sensor_h()
    fr = from_dir.flat().normalized()
    full = size not in CUT
    aim = m.top.lerp(m.sole, 0.5) if full else m.eye
    pos = aim + fr * d + V(0, rise, 0)
    ndc = at if at is not None else ((0.0, 0.0) if full else (0.0, 1 / 3))
    return Cam(pos, aim_for(pos, aim, mm, ndc), mm)


def fov_deg(mm: float) -> float:
    """Horizontal field of view for a 36 mm wide sensor."""
    return math.degrees(2 * math.atan(18.0 / mm))
