"""OBJ: the same named moves with an object as the subject (a case, a car, a statue, a doorway, a ship).

Ported from Sirio Berati's camera-control engine (MIT): templates/objects.ts and oners.ts (OBJ13-16).
Props are flat-colour stand-ins (one label colour each); the prompt says what each really is.
"""

import math

from .. import rigs as R
from ..actors import human, mark
from ..core import V, lerp, ramp, smooth, smoother
from ..film import shot
from ..framer import aim_for
from ..rigs import F, lag
from . import T

PI = math.pi

# stand-in sizes [w, h, d] (m) and where the point of interest sits (share of height)
MODELS = {
    "suitcase": ([0.5, 0.7, 0.24], 0.5), "car": ([1.85, 1.45, 4.5], 0.5), "statue": ([1.1, 3.3, 1.1], 0.82),
    "monolith": ([1.2, 4.2, 0.5], 0.6), "crate": ([1.0, 1.0, 1.0], 0.5), "barrel": ([0.62, 0.9, 0.62], 0.5),
    "doorway": ([2.4, 3.0, 0.4], 0.55), "pine": ([3.2, 12.0, 3.2], 0.5), "ship": ([7.0, 2.2, 14.0], 0.5),
}


def prop(id_, name, model, at, yaw=0.0, tint="orange", path=None, y=None):
    size, eye = MODELS[model]
    p = path or [mark(0, at[0], at[1], yaw, y=y)]
    return {"id": id_, "name": name, "kind": "prop", "model": model, "tint": tint, "size": size, "eye_at": eye,
            "path": p}


def ALEX(at, yaw):
    return human("ALEX", "Alex", "red", [mark(0, at[0], at[1], yaw)])


T("OBJ01-PushInObject", "Travelling avant sur un objet", "Push in on an object",
  "Cet objet compte : l'indice, l'arme, la lettre.",
  "This thing matters: the clue, the weapon, the letter.",
  "50 mm, from a wide that shows where it is to an insert that fills the frame, 7 s, eased, looking slightly down.",
  [prop("CASE", "Suitcase", "suitcase", (0, 0), 0.5)],
  lambda P: [shot(0, 7, "50mm PUSH IN · WIDE TO INSERT", "DOLLY", "CASE", "EWS",
                  R.dolly(P("CASE"), F("EWS", 50, deg=35, rise=1.4), "INSERT", 0, 7, 0.6), size_end="INSERT")])

T("OBJ02-OrbitHero", "Orbite héroïque (objet)", "Hero orbit (object)",
  "Admirez-le : la révélation d'un véhicule, d'un produit, d'un trophée.",
  "Admire it: the reveal of a hero vehicle, a product, a prize.",
  "35 mm, full view, 180 degrees over 8 s, eased, camera slightly above the roofline.",
  [prop("CAR", "Car", "car", (0, 0), 0, "blue")],
  lambda P: [shot(0, 8, "35mm HERO ORBIT 180", "TECHNOCRANE ORBIT", "CAR", "WS",
                  R.orbit(P("CAR"), F("WS", 35, rise=1.1), 30, 210, 0, 8, 1.4, 0.5))])

T("OBJ03-CraneUpStatue", "Grue montante sur un monument", "Crane up a monument",
  "L'échelle et le vertige : on s'élève avec lui pour voir sa taille, et ce qu'il surplombe.",
  "Scale and awe: we rise with it to see how big it is, and what it watches over.",
  "28 mm, starting low at the base (a low angle adds weight), rising about 6 m over 7 s.",
  [prop("STATUE", "Statue", "statue", (0, -2), 0, "orange")],
  lambda P: [shot(0, 7, "28mm CRANE UP · LOW TO HIGH", "TECHNOCRANE", "STATUE", "FS",
                  R.crane(P("STATUE"), F("FS", 28, deg=20), -1.3, 5, 0, 7, 1.5), size_end="WS")])

T("OBJ04-TruckPastParallax", "Travelling latéral (parallaxe)", "Truck past (parallax)",
  "La profondeur et le voyage : le monde est en couches, et on le traverse.",
  "Depth and travel: the world is layered, and we are moving through it.",
  "35 mm, a sideways slide of 11 m over 7 s, aim held parallel; foreground props 3-4 m away, subject 15 m.",
  [prop("MONO", "Monolith", "monolith", (0.5, -7), 0, "magenta"), prop("C1", "Crate", "crate", (-4, 4.5), 0.4, "green"),
   prop("C2", "Barrel", "barrel", (-0.6, 4.2), 0, "green"), prop("C3", "Crate", "crate", (3.2, 4.8), 1.1, "green"),
   prop("C4", "Barrel", "barrel", (6, 4.4), 0, "green")],
  lambda P: [shot(0, 7, "35mm TRUCK RIGHT · PARALLAX", "DOLLY · TRACK", "MONO", "WS",
                  R.truck(V(-5.5, 1.3, 8), V(5.5, 1.3, 8), V(0.04, -0.05, -1), 35, 0, 7))])

T("OBJ05-TrackingCarLow", "Travelling bas sur un véhicule", "Low tracking (vehicle)",
  "La vitesse et la puissance : au ras du sol, à sa vitesse, la route qui défile.",
  "Speed and power: low to the ground, matched to it, the road streaming past.",
  "35 mm, about 0.4 m off the ground, matched speed, side-on and a little ahead.",
  [prop("CAR", "Car", "car", None, tint="blue", path=[mark(0, -9, 2), mark(7, 27, 2)])],
  lambda P: [shot(0, 7, "35mm LOW TRACKING · CAR", "CAMERA CAR · LOW MOUNT", "CAR", "WS",
                  R.track_side(P("CAR"), F("WS", 35, rise=-0.45), 1, 1.2))])


def _top_down(P):
    def cam(t):
        a = 0.55 * smoother(t / 6)
        return R.Cam(V(math.sin(a) * 0.2, 14, math.cos(a) * 0.2), V(0, 0, 0), 35, -a)
    return [shot(0, 6, "35mm TOP-DOWN · SLOW ROTATE", "TECHNOCRANE · REMOTE HEAD", "CAR", "WS", cam)]


T("OBJ06-TopDown", "Plongée verticale (œil de Dieu)", "Top-down (god's eye)",
  "Le motif et le destin : on regarde d'en haut comme une carte ; les gens en bas sont des pions.",
  "Pattern and fate: we look down like a map; the people below are pieces.",
  "35 mm straight down from 14 m, a slow rotation of about 30 degrees over 6 s.",
  [prop("CAR", "Car", "car", (0, 0), 0.6, "blue"), ALEX((2.6, 1.2), -1.8)], _top_down)


def _rack(P):
    pos, mid = V(0.2, 0.55, 7.3), V(-0.1, 0.95, -1)
    tgt = aim_for(pos, mid, 50, (0, 0))
    return [shot(0, 6, "50mm RACK FOCUS · CASE TO ALEX", "TRIPOD", lambda t: "CASE" if t < 3.2 else "ALEX", "WS",
                 lambda t: R.Cam(pos.copy(), tgt.copy(), 50), focus=lambda t: ("CASE", "ALEX", smoother(ramp(t, 2.8, 3.6))))]


T("OBJ07-RackFocus", "Bascule de point (objet)", "Rack focus",
  "Regarde ici, puis là : l'objectif déplace notre attention sans bouger la caméra.",
  "Look here, now there: the lens moves our attention without the camera moving.",
  "50 mm at T1.4, the camera low between a near object and a far person; hold, then pull focus over about 0.8 s.",
  [prop("CASE", "Suitcase", "suitcase", (0.45, 4.6), 0.3), ALEX((-0.8, -4), 0.15)], _rack)

T("OBJ08-WipeReveal", "Révélation par volet", "Wipe reveal",
  "Un rideau s'ouvre : quelque chose passe près de l'objectif et le sujet est là.",
  "A curtain opens: something near the lens passes and the subject is there.",
  "35 mm, a lateral move behind a near object (about 2 m from the lens) that fills the frame for a moment.",
  [prop("MONO", "Monolith", "monolith", (0, 5.6), 0, "magenta"), prop("STATUE", "Statue", "statue", (0.4, -4), 0, "orange")],
  lambda P: [shot(0, 6, "35mm WIPE REVEAL", "DOLLY · TRACK", "STATUE", "FS",
                  R.truck(V(-3.4, 1.6, 7.4), V(3.4, 1.6, 7.4), V(0, 0, -1), 35, 0, 6, lambda t: P("STATUE")(t).eye))])


def _doorway(P):
    a, b = V(0.1, 1.55, 10), V(0.15, 1.55, -0.6)

    def cam(t):
        k = smoother(ramp(t, 0.4, 6.6))
        pos = a.lerp(b, k)
        return R.Cam(pos, aim_for(pos, P("ALEX")(t).eye, 28, (0, 1 / 3)), 28)
    return [shot(0, 7, "28mm DOLLY THROUGH DOORWAY", "STEADICAM", "ALEX", "WS", cam, size_end="MS")]


T("OBJ09-ThroughDoorway", "Passage d'une porte", "Through a doorway",
  "Franchir un seuil : on entre dans leur monde, leur pièce, leur histoire.",
  "Crossing a threshold: we enter their world, their room, their story.",
  "28 mm, a dolly through the frame of a door over 6 s; the frame wipes past the edges.",
  [prop("DOOR", "Doorway", "doorway", (0, 2), 0, "orange"), ALEX((0.3, -4.5), 0)], _doorway)

T("OBJ10-CrashZoom", "Crash zoom", "Crash zoom",
  "Le choc ou la chute d'une blague : l'objectif fonce sur ce qui compte.",
  "Shock or punchline: the lens slams in on the thing that matters.",
  "Fixed camera, 24 to 150 mm in 0.4 s, a held frame on both sides.",
  [prop("STATUE", "Statue", "statue", (0, -10), 0, "orange")],
  lambda P: [shot(0, 5, "24>150mm CRASH ZOOM", "TRIPOD · ZOOM", "STATUE", "WS",
                  R.zoom(P("STATUE"), F("WS", 24, deg=15), 150, 2.2, 2.6, 2.5, 0))])

T("OBJ11-TiltUpTall", "Panoramique vertical (hauteur)", "Tilt up (height reveal)",
  "Sa hauteur : depuis la base, on lève les yeux, encore et encore.",
  "How tall it is: from the base, we look up and up.",
  "18 mm from low near the base, tilting up about 45 degrees over 9 s, eased.",
  [prop("TREE", "Pine", "pine", (0, 0), 0, "green")],
  lambda P: [shot(0, 9, "18mm TILT UP · BASE TO TOP", "TRIPOD · FLUID HEAD", "TREE", "CU",
                  R.tilt_reveal(V(0.5, 0.5, 11), V(0, 3.2, 0), V(0, 11, 0), 18, 0, 9))])


def _flyby(P):
    pos = V(0, 1.8, 14)

    def cam(t):
        e = lag(lambda x: P("SHIP")(x).eye, t, 0.12)
        return R.Cam(pos.copy(), aim_for(pos, e, 35, (0, 0)), 35)
    return [shot(0, 6, "35mm FLYBY PAN", "TRIPOD · FLUID HEAD", "SHIP", "WS", cam)]


T("OBJ12-FlybyPan", "Passage rapide (flyby)", "Flyby pan",
  "Ça nous frôle en rugissant : la vitesse, l'échelle, le quasi-accident.",
  "It roars past us: speed, scale, a near miss.",
  "35 mm on a fixed head, panning with a subject at over 20 m/s that passes within about 15 m.",
  [prop("SHIP", "Spacecraft", "ship", None, tint="magenta",
        path=[mark(0, -70, -18, y=7), mark(6, 70, 6, y=9)])], _flyby)

T("OBJ13-MacroSlider", "Slider macro", "Macro slider",
  "Regardez de près : un petit objet rendu précieux par le temps qu'on lui consacre.",
  "Look closely: a small thing, made precious by the time we take over it.",
  "100 mm at T2, the lens just above the case top about 4 m away, a 0.72 m creep over 7 s with the aim held "
  "parallel; near objects pass through the bottom of the frame as soft shapes.",
  [prop("CASE", "Suitcase", "suitcase", (0.02, 0.0), 0.55, y=0.68)],
  lambda P: [shot(0, 7, "100mm MACRO SLIDER", "SLIDER", "CASE", "INSERT",
                  R.truck(V(-0.36, 1.25, 4.2), V(0.36, 1.25, 4.2), V(0.0, -0.045, -1), 100, 0, 7, None, 0.7))],
  objects=[{"type": "box", "at": [0, 0, 0], "size": [0.62, 0.68, 0.62], "label": "crate"},
           {"type": "box", "at": [0.05, 0, 1.55], "size": [0.62, 0.68, 0.62], "label": "crate"}])


def _spiral(P):
    M = P("MONO")

    def cam(t):
        k = smooth((t - 0.6) / 6.8)
        m = M(t)
        a = PI * 0.95 - lerp(1.5 * PI, 0, k)
        r = lerp(0.25, 4.6, k ** 1.4)
        h = lerp(16, 0.32, k ** 0.75)
        pos = V(math.sin(a) * r, h, math.cos(a) * r)
        mm = lerp(24, 20, k)
        return R.Cam(pos, aim_for(pos, m.top.lerp(m.eye, k), mm, (0, 0)), mm)
    return [shot(0, 8, "24>20mm TOP-DOWN SPIRAL", "TECHNOCRANE · REMOTE HEAD", "MONO", "WS", cam, size_end="FS")]


T("OBJ15-TopDownSpiral", "Spirale depuis le zénith", "Top-down spiral",
  "D'une carte à un monument : on descend du ciel en tournant, et il se dresse.",
  "From a map to a monument: we come down out of the sky and around, and it rises.",
  "24 to 20 mm. From straight down at 16 m, a 270 degree spiral that descends to 0.3 m and widens to 4.6 m over "
  "6.8 s; ends low under the stone, base to top, against open sky.",
  [prop("MONO", "Monolith", "monolith", (0, 0), 0.4, "magenta")], _spiral)

_SPIN_T, _SPIN_A, _SPIN_END = 4.7, PI * 2 * 1.35, -0.25


def _spin_keys():
    keys = []
    for i in range(0, 61):
        t = i * 0.125
        a = _SPIN_END - _SPIN_A * (1 - min(1, max(0, t / _SPIN_T))) ** 3
        keys.append(mark(t, 0, 0, a))
    return keys


def _product_spin(P):
    a, b, aim = V(5.5, 0.95, 9.0), V(4.85, 0.85, 7.95), V(0, 0.78, 0)

    def cam(t):
        k = smoother(ramp(t, 0, 5.2))
        pos = a.lerp(b, k)
        return R.Cam(pos, aim_for(pos, aim, 40, (0, -0.12)), 40)
    return [shot(0, 7, "40mm TURNTABLE SPIN > BEAUTY", "DOLLY · LOW HAT", "CAR", "WS", cam)]


_car = prop("CAR", "Car", "car", None, tint="blue", path=_spin_keys())
_car["yaw_exact"] = True
T("OBJ16-ProductSpin", "Rotation produit (plateau tournant)", "Product spin",
  "Regardez-le sous tous les angles, vite, puis laissez-le se poser : c'est celui-là.",
  "Look at it from every side, fast, then let it settle: this is the one.",
  "40 mm low (just under the roofline), the turntable arriving at 0.9 rev/s and braking to a dead stop at 4.7 s "
  "while the camera creeps 1.2 m in; held on the three-quarter front.",
  [_car], _product_spin, set="studio",
  objects=[{"type": "cylinder", "at": [0, 0, 0], "size": [6.8, 0.14, 6.8], "label": "turntable"}])
