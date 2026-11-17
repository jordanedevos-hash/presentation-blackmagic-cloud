"""CAM01-CAM48: one named camera move each, on the camera lab set.

Ported from Sirio Berati's camera-control engine (MIT): templates/cameras.ts and cameras2.ts.
"""

import math

from .. import rigs as R
from ..actors import human, mark
from ..core import V, ramp, smoother
from ..film import shot
from ..framer import aim_for
from ..rigs import F
from . import T

PI = math.pi


def ALEX(path, acts=None, look=None):
    return human("ALEX", "Alex", "red", path, acts, look)


def SAM(path, acts=None, look=None):
    return human("SAM", "Sam", "yellow", path, acts, look)


def stand(x=0.0, z=0.0, yaw=0.0):
    return ALEX([mark(0, x, z, yaw)])


def _side(pos, at):
    d = (at - pos).flat().normalized()
    return V(-d.z, 0, d.x)


T("CAM01-LockedOff", "Plan fixe", "Locked-off",
  "Observation. Le monde bouge, la caméra ne juge pas.",
  "Observation. The world moves, the camera does not judge it.",
  "Tripod, 24 mm, eye level, a wide held while the subject crosses.",
  [ALEX([mark(0.4, -2.6, 1), mark(6.8, 4.6, 1)])],
  lambda P: [shot(0, 7, "24mm LOCKED-OFF WIDE", "TRIPOD", "ALEX", "WS",
                  R.locked(P("ALEX"), F("WS", 24, deg=-90, rise=0.1), 3.6))])

T("CAM02-PanWith", "Panoramique d'accompagnement", "Pan with",
  "On est planté dans le décor et on tourne la tête pour suivre quelqu'un.",
  "We are standing in the world, turning our head to follow someone.",
  "Fixed position, 50 mm, the head turns with the subject a beat behind.",
  [ALEX([mark(0.3, -3.8, -2.0), mark(6.7, 3.6, 2.1)])],
  lambda P: [shot(0, 7, "50mm PAN WITH", "TRIPOD · FLUID HEAD", "ALEX", "FS",
                  (lambda pos, A: (lambda t: R.Cam(pos.copy(), aim_for(pos, R.lag(lambda x: A(x).eye, t, 0.1), 50,
                                                                         R.lead_room(pos, A(t), 0.22)), 50)))
                  (V(7.5, 1.6, 12.5), P("ALEX")))])

T("CAM03-PushIn", "Travelling avant", "Push in",
  "Quelque chose leur apparaît. On se rapproche avec la pensée.",
  "Something is dawning on them. We lean in with the thought.",
  "50 mm, MS to MCU over 7 s, eased, a held frame at each end.",
  [ALEX([mark(0, 0, 0, 0.45)], [{"kind": "lookDown", "t0": 1.2, "t1": 3.4}])],
  lambda P: [shot(0, 7, "50mm PUSH IN · MS TO MCU", "DOLLY", "ALEX", "MS",
                  R.dolly(P("ALEX"), F("MS", 50, deg=28), "MCU", 0, 7, 0.8), size_end="MCU")])

T("CAM04-PullOutReveal", "Travelling arrière (révélation)", "Pull out (reveal)",
  "On découvre où ils sont, et à quel point ils y sont petits.",
  "We discover where they are, and how small they are in it.",
  "60 mm, CU to WS over 8 s, eased; the world enters the frame in layers.",
  [ALEX([mark(0, 0, 0, 2.6)], [{"kind": "lookUp", "t0": 1.0}])],
  lambda P: [shot(0, 8, "60mm PULL OUT · CU TO WS", "DOLLY · TECHNOCRANE", "ALEX", "CU",
                  R.dolly(P("ALEX"), F("CU", 60, deg=25), "WS", 0, 8, 0.7), size_end="WS")])

T("CAM05-DollyZoom", "Dolly zoom (Vertigo)", "Dolly zoom",
  "Le sol se dérobe : l'effroi, le vertige, une prise de conscience qui change tout.",
  "The ground shifts under them: dread, vertigo, a realisation that changes everything.",
  "Hold the subject's size while the lens runs 32 to 90 mm and the camera travels back in proportion.",
  [ALEX([mark(0, 0, 3, 0)])],
  lambda P: [shot(0, 6, "32>90mm DOLLY ZOOM", "DOLLY · ZOOM", "ALEX", "MCU",
                  R.dolly_zoom(P("ALEX"), "MCU", 32, 90, 0, 0, 6, 0.6))])

T("CAM06-Orbit", "Orbite", "Orbit",
  "Tout tourne autour de cette personne : un face-à-face, une décision, un moment héroïque.",
  "Everything turns around this person: a standoff, a decision, a hero moment.",
  "35 mm, MS, 120 degrees over 7 s, eased, no rise.",
  [ALEX([mark(0, 0, 0, 0)])],
  lambda P: [shot(0, 7, "35mm ORBIT 120", "TECHNOCRANE ORBIT", "ALEX", "MS",
                  R.orbit(P("ALEX"), F("MS", 35, rise=0), 20, 140, 0, 7, None, 0.6))])

T("CAM07-CraneUp", "Grue montante", "Crane up",
  "Libération : on s'élève au-dessus d'eux et on voit vers quoi ils vont.",
  "Release: we rise above them and see what they are heading into.",
  "28 mm, WS, rise 0 to 7 m over 7 s, eased; the head tilts down to keep the subject.",
  [ALEX([mark(0.5, -6, 1.4), mark(4.5, -11.4, 1.4)])],
  lambda P: [shot(0, 7, "28mm CRANE UP", "TECHNOCRANE", "ALEX", "WS",
                  R.crane(P("ALEX"), F("WS", 28, deg=160), 0.1, 7, 0, 7, 1.35))])

T("CAM08-CraneDown", "Grue descendante (arrivée)", "Crane down (arrival)",
  "On arrive dans le monde par le haut et on descend rencontrer la personne.",
  "We arrive in the world from above and come down to meet the person in it.",
  "28 mm, from 10 m above to eye level over 7 s, eased in to a held medium wide.",
  [SAM([mark(0, 0, 0, 0.3)])],
  lambda P: [shot(0, 7, "28mm CRANE DOWN", "TECHNOCRANE", "SAM", "WS",
                  R.crane(P("SAM"), F("FS", 28, deg=15), 10, 0.05, 0, 7, 0.62), size_end="MWS")])

T("CAM09-SteadicamFollow", "Steadicam (suivi de dos)", "Steadicam follow",
  "On part avec eux dans leur monde, on partage leur point de vue.",
  "We go with them, into their world, sharing their point of view.",
  "32 mm, MS from behind, 3-4 m back, lagging the subject by about 0.5 s.",
  [ALEX([mark(0.3, 0, 7.5), mark(7, 0, -1.8)])],
  lambda P: [shot(0, 7, "32mm STEADICAM FOLLOW", "STEADICAM", "ALEX", "MS",
                  R.follow(P("ALEX"), F("MS", 32, deg=180, rise=0.2)))])

T("CAM10-SteadicamLead", "Steadicam (précède)", "Steadicam lead",
  "Ils viennent vers nous : la détermination, la confrontation, un walk-and-talk.",
  "They are coming at us: purpose, confrontation, a walk-and-talk.",
  "40 mm, MS from the front, the operator walking backwards at the subject's pace.",
  [ALEX([mark(0.3, 0, -7), mark(7, 0, 2.4)])],
  lambda P: [shot(0, 7, "40mm STEADICAM LEAD", "STEADICAM", "ALEX", "MS",
                  R.follow(P("ALEX"), F("MS", 40, deg=0, rise=0.05)))])

T("CAM11-TrackingSide", "Travelling d'accompagnement", "Tracking alongside",
  "On voyage avec eux d'égal à égal ; le monde défile derrière.",
  "We travel with them as an equal; the world streams past behind.",
  "50 mm, MS side-on, matched speed, leading the subject by half a metre.",
  [ALEX([mark(0.3, -6.5, 4), mark(7, 3, 4)])],
  lambda P: [shot(0, 7, "50mm TRACKING ALONGSIDE", "DOLLY · TRACK", "ALEX", "MS",
                  R.track_side(P("ALEX"), F("MS", 50, rise=0.05), -1, 0.5))])

T("CAM12-OTSPair", "Champ-contrechamp en amorce", "Over the shoulder (pair)",
  "Une conversation : à qui c'est le tour, qui a le pouvoir.",
  "A conversation: whose turn it is, who holds the power.",
  "75 mm both ways from about 3.6 m behind the shoulder, same side of the line.",
  [ALEX([mark(0, -1.1, 0, PI / 2)], None, "SAM"), SAM([mark(0, 1.1, 0, -PI / 2)], None, "ALEX")],
  lambda P: [shot(0, 3.5, "75mm OTS · ALEX ON SAM", "STEADICAM", "SAM", "MCU",
                  R.ots(P("ALEX"), P("SAM"), 75, 1, 3.6, 0.6)),
             shot(3.5, 7, "75mm REVERSE OTS · SAM ON ALEX", "STEADICAM", "ALEX", "MCU",
                  R.ots(P("SAM"), P("ALEX"), 75, -1, 3.6, 0.6))])


def _whip_pan(P):
    pos = V(0, 1.6, 1.7)
    on_a = lambda t: R.Cam(pos.copy(), aim_for(pos, P("ALEX")(t).eye, 50, (0.2, 1 / 3)), 50)  # noqa: E731
    on_b = lambda t: R.Cam(pos.copy(), aim_for(pos, P("SAM")(t).eye, 50, (-0.2, 1 / 3)), 50)  # noqa: E731
    return [shot(0, 6, "50mm WHIP PAN · ALEX TO SAM", "TRIPOD · FLUID HEAD",
                 lambda t: "ALEX" if t < 2.75 else "SAM", "MS", R.whip(on_a, on_b, 2.6, 0.36))]


T("CAM13-WhipPan", "Whip pan", "Whip pan",
  "Attention soudaine : quelque chose attire notre regard, une pensée en chasse une autre.",
  "Sudden attention: something pulls our eyes, or one thought snaps to another.",
  "50 mm, a 0.36 s swing between two held frames; motion blur carries the join.",
  [ALEX([mark(0, -3.2, -1, PI / 2)], None, "SAM"), SAM([mark(0, 3.2, -1, -PI / 2)], None, "ALEX")],
  _whip_pan)

T("CAM14-Handheld", "Caméra épaule", "Handheld",
  "On y est, instables avec eux : l'urgence, la nervosité, la vérité documentaire.",
  "We are there, unsteady with them: urgency, nerves, documentary truth.",
  "40 mm, MCU, small layered rotation shake; breathing, not earthquakes.",
  [ALEX([mark(0, 0, 0, 0.2)], [{"kind": "lookUp", "t0": 2.5, "t1": 4.8}])],
  lambda P: [shot(0, 6, "40mm HANDHELD MCU", "HANDHELD", "ALEX", "MCU",
                  R.shake(R.locked(P("ALEX"), F("MCU", 40, deg=22, rise=0.05), 3), 1.4, 3))])

T("CAM15-ChaseDrone", "Drone de poursuite", "Chase drone",
  "La vitesse et la liberté : on vole avec eux.",
  "Speed and freedom: we fly with them.",
  "28 mm, about 21 m behind and 6 m above, matched speed, banking into turns.",
  [{"id": "GLIDER", "name": "Glider", "kind": "flyer", "tint": "magenta", "size": [12, 1.2, 4],
    "path": [mark(0, -45, 34, y=7), mark(4, -6, 4, y=5.5), mark(8, 36, -26, y=8)]}],
  lambda P: [shot(0, 8, "28mm CHASE DRONE", "CHASE DRONE · GIMBAL", "GLIDER", "WS",
                  R.chase(P("GLIDER"), 21, 6, 28, 2, 0.9))])

T("CAM16-FPV", "Drone FPV", "FPV drone",
  "La vitesse brute, le danger, un corps lancé à toute allure dans l'espace.",
  "Raw speed, danger, a body moving fast through space.",
  "18 mm, about 4 m behind, under a metre above eye level, weaving; the rig banks into turns.",
  [ALEX([mark(0, -13, 6), mark(2.6, -4, -3), mark(5.2, 6, -5), mark(7, 12, 1)])],
  lambda P: [shot(0, 7, "18mm FPV RUN", "FPV DRONE", "ALEX", "WS", R.fpv(P("ALEX"), 4.2, 0.35, 18, 0.7))])

T("CAM17-SlowZoomIn", "Zoom avant lent", "Slow zoom in",
  "Quelque chose se referme sur eux, et ils ne le savent pas.",
  "Something is closing in on them, and they do not know it.",
  "Locked tripod, 35 to 85 mm over 6 s, MS to MCU, eased at both ends.",
  [stand(0, 0, 0.3)],
  lambda P: [shot(0, 7, "35>85mm SLOW ZOOM IN", "TRIPOD · ZOOM", "ALEX", "MS",
                  R.zoom(P("ALEX"), F("MS", 35, deg=25), 85, 0.4, 6.6, 0, 0.6), size_end="MCU")])

T("CAM18-SlowZoomOut", "Zoom arrière lent", "Slow zoom out",
  "On se détache de la pensée et on voit la pièce où elle a lieu.",
  "We pull back from the thought and see the room it happens in.",
  "Locked tripod, 100 down to 35 mm over 6 s, CU to MS, eased at both ends.",
  [stand(0, 0, 0.3)],
  lambda P: [shot(0, 7, "100>35mm SLOW ZOOM OUT", "TRIPOD · ZOOM", "ALEX", "CU",
                  R.zoom(P("ALEX"), F("CU", 100, deg=25), 35, 0.4, 6.6, 0, 0.6), size_end="MS")])


def _tilt_up(P):
    m = P("ALEX")(0)
    pos = R.framed(m, F("MS", 24, deg=0, rise=-0.8)).pos
    return [shot(0, 7, "24mm TILT UP · BOOTS TO FACE", "TRIPOD · FLUID HEAD", "ALEX", "MS",
                 R.tilt_reveal(pos, m.sole + V(0, 0.15, 0), m.eye, 24, 0.3, 4.6, 0.3), size_end="MCU")]


def _tilt_down(P):
    m = P("ALEX")(0)
    pos = R.framed(m, F("MS", 35, deg=0, rise=0.1)).pos
    return [shot(0, 7, "35mm TILT DOWN · FACE TO BOOTS", "TRIPOD · FLUID HEAD", "ALEX", "MS",
                 R.tilt_reveal(pos, m.eye, m.sole + V(0, 0.1, 0), 35, 1, 4.8, 0.3), size_end="FS")]


def _pan_reveal(P):
    pos, m = V(2.5, 1.5, 3.5), P("ALEX")(0)
    return [shot(0, 7, "40mm PAN REVEAL", "TRIPOD · FLUID HEAD", "ALEX", "MS",
                 R.tilt_reveal(pos, V(9, 1.5, -9), aim_for(pos, m.eye, 40, (0.15, 1 / 3)), 40, 0.8, 4.2, 0.4))]


T("CAM19-TiltUp", "Panoramique vertical montant", "Tilt up",
  "On les découvre depuis le sol : les chaussures, le corps, puis le visage.",
  "We meet them from the ground up: boots, body, then the face.",
  "Fixed low position, 24 mm, the head tilts from the boots to the eyes over 4 s, then holds the face.",
  [stand(0, 0, 0.2)], _tilt_up)

T("CAM20-TiltDown", "Panoramique vertical descendant", "Tilt down",
  "On part du visage et on descend vers ce sur quoi ils se tiennent, ou ce qu'ils tiennent.",
  "We start on the face and are taken down to what they are standing on, or holding.",
  "Fixed position, 35 mm, the head tilts from the eyes to the boots over 4 s.",
  [stand(0, 0, 0.2)], _tilt_down)

T("CAM21-PanReveal", "Panoramique de révélation", "Pan reveal",
  "On regarde ailleurs, et le mouvement de caméra fait entrer la personne dans le cadre.",
  "We look away from the person, and the turn of the camera brings them in.",
  "Fixed position about 4 m out, 40 mm, a 40 degree pan over 3.5 s from an empty wall onto the person.",
  [stand(-3, -4, PI * 0.85)], _pan_reveal)

T("CAM22-PedestalUp", "Pied montant (pedestal)", "Pedestal up",
  "On s'élève doucement à hauteur de leurs yeux, ou pour regarder ce qu'ils ont fait.",
  "We rise gently to meet their eyes, or to look down on what they have done.",
  "50 mm, MCU, the camera rises from 0.6 m below to 0.9 m above eye level over 6 s.",
  [stand(0, 0, 0.35)],
  lambda P: [shot(0, 7, "50mm PEDESTAL UP", "PEDESTAL · DOLLY", "ALEX", "MCU",
                  R.crane(P("ALEX"), F("MCU", 50, deg=25), -0.6, 0.9, 0.3, 6.7, 1, 0.5))])

T("CAM23-PedestalDown", "Pied descendant (pedestal)", "Pedestal down",
  "On descend sous leur regard pour les rencontrer, ou subir leur poids.",
  "We drop from above their eyes to meet them, or to sit beneath their weight.",
  "50 mm, MCU, the camera falls from 0.9 m above to 0.6 m below eye level over 6 s.",
  [stand(0, 0, 0.35)],
  lambda P: [shot(0, 7, "50mm PEDESTAL DOWN", "PEDESTAL · DOLLY", "ALEX", "MCU",
                  R.crane(P("ALEX"), F("MCU", 50, deg=25), 0.9, -0.6, 0.3, 6.7, 1, 0.5))])

T("CAM24-ShortArc", "Arc court", "Short arc",
  "On tourne un peu autour d'eux pour voir à qui ils font vraiment face.",
  "We swing a little way round them to see who they really are facing.",
  "35 mm, MS, an arc of 60 degrees over 6 s at a held distance.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 7, "35mm SHORT ARC 60", "DOLLY · CURVED TRACK", "ALEX", "MS",
                  R.orbit(P("ALEX"), F("MS", 35), 15, 75, 0.3, 6.7, 0, 0.6))])

T("CAM25-ArcAndRise", "Arc et élévation", "Arc and rise",
  "On les contourne en s'élevant : un instant qui devient un paysage.",
  "We circle them and lift away at once: a moment growing into a landscape.",
  "28 mm, MWS, a 120 degree arc while the arm rises 3 m over 7 s.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 8, "28mm ARC AND RISE", "TECHNOCRANE", "ALEX", "MWS",
                  R.orbit(P("ALEX"), F("MWS", 28), 20, 140, 0.3, 7.7, 3, 0.6), size_end="WS")])

T("CAM26-DutchAngle", "Plan débullé", "Dutch angle",
  "Le monde est penché, et celui qui s'y trouve aussi.",
  "The world is tilted, and so is whoever is in it.",
  "Locked, 28 mm, MS, the horizon rolled 14 degrees for the whole shot.",
  [stand(0, 0, 0.25)],
  lambda P: [shot(0, 6, "28mm DUTCH ANGLE 14", "TRIPOD · TILTED HEAD", "ALEX", "MS",
                  R.with_roll(R.locked(P("ALEX"), F("MS", 28, deg=25, rise=-0.2), 3), lambda t: math.radians(14)))])

T("CAM27-DutchPush", "Travelling avant débullé", "Dutch push-in",
  "L'inclinaison grandit à mesure qu'on approche : quelque chose déraille dans leur tête.",
  "The tilt grows as we close in: something is going wrong in their head.",
  "35 mm, MS to MCU over 6 s, the roll builds from 0 to 16 degrees.",
  [ALEX([mark(0, 0, 0, 0.4)], [{"kind": "lookDown", "t0": 1.2, "t1": 3.4}])],
  lambda P: [shot(0, 7, "35mm DUTCH PUSH-IN", "DOLLY · TILTED HEAD", "ALEX", "MS",
                  R.with_roll(R.dolly(P("ALEX"), F("MS", 35, deg=28), "MCU", 0.3, 6.7, 0.5),
                              lambda t: math.radians(16) * smoother(ramp(t, 0.3, 6.7))), size_end="MCU")])

T("CAM28-BarrelRoll", "Tonneau (barrel roll)", "Barrel roll",
  "Le monde entier se retourne autour d'eux.",
  "The whole world turns over around them.",
  "28 mm, MS, a full 360 degree roll about the lens axis over 5 s, eased.",
  [stand(0, 0, 0.25)],
  lambda P: [shot(0, 7, "28mm BARREL ROLL 360", "ROLL RIG", "ALEX", "MS",
                  R.with_roll(R.locked(P("ALEX"), F("MS", 28, deg=20), 3),
                              lambda t: 2 * PI * smoother(ramp(t, 0.8, 5.8))))])

T("CAM29-LowAngleHero", "Contre-plongée (plan de puissance)", "Low angle (power shot)",
  "Ils sont plus grands que la pièce : la force, la menace, un héros.",
  "They are bigger than the room: strength, threat, a hero.",
  "Locked 1.15 m below eye level, 24 mm, MS looking up about 25 degrees.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 6, "24mm LOW ANGLE", "TRIPOD · LOW MOUNT", "ALEX", "MS",
                  R.locked(P("ALEX"), F("MS", 24, deg=15, rise=-1.15), 3))])

T("CAM30-HighAngle", "Plongée", "High angle",
  "Ils sont petits, observés, ou sur le point d'être pris.",
  "They are small, watched, or about to be caught.",
  "Locked 3.2 m above eye level, 28 mm, FS looking down about 40 degrees.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 6, "28mm HIGH ANGLE", "TRIPOD · HIGH MOUNT", "ALEX", "FS",
                  R.locked(P("ALEX"), F("FS", 28, deg=20, rise=3.2), 3))])

T("CAM31-OverheadRise", "Élévation zénithale", "Overhead rise",
  "On décolle d'eux et on regarde droit vers le bas, là où ils se tiennent.",
  "We lift off them and look straight down at where they stand.",
  "28 mm, the camera rises from 0.5 to 14 m over 7 s and swings in until it looks straight down.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 8, "28mm OVERHEAD RISE", "TECHNOCRANE · DRONE", "ALEX", "FS",
                  R.crane(P("ALEX"), F("FS", 28, deg=30), 0.5, 14, 0.3, 7.7, 0.15, 0.5), size_end="WS")])

T("CAM32-RunAndGun", "Run and gun", "Run and gun",
  "On court avec eux, et la caméra non plus n'est pas stable.",
  "We are running with them, and the camera is not steady either.",
  "28 mm, MWS from behind at about 3 m, strong handheld shake, following a jog.",
  [ALEX([mark(0.3, 0, 9), mark(6.8, 0, -6)])],
  lambda P: [shot(0, 7, "28mm RUN AND GUN", "HANDHELD", "ALEX", "MWS",
                  R.shake(R.follow(P("ALEX"), F("MWS", 28, deg=180, rise=0.1), 0.35), 3, 4))])

T("CAM33-POVWalk", "Subjective en marche", "POV walk",
  "On est eux : on ne voit que ce qu'ils voient.",
  "We are them: we see only what they see.",
  "24 mm at their eye height, a 2 cm step bob, aim a little below the horizon.",
  [ALEX([mark(0.3, 0, 8), mark(7, 0, -3.5)])],
  lambda P: [shot(0, 7, "24mm POV WALK", "BODY RIG · POV", "ALEX", "WS", R.pov(P("ALEX"), 24, 0.025, 0.5))])

T("CAM34-POVLookAround", "Subjective qui regarde autour", "POV look around",
  "Quelqu'un d'immobile tourne la tête, et on tourne avec.",
  "Someone standing still turns their head, and we turn with it.",
  "24 mm at eye height, a 100 degree head turn over 6 s, a small pause at each end.",
  [stand(0, 0, 0.3)],
  lambda P: [shot(0, 7, "24mm POV LOOK AROUND", "BODY RIG · POV", "ALEX", "WS",
                  R.pov(P("ALEX"), 24, 0.0, 0.3, (-50, 50, 0.8, 6.2)))])

T("CAM35-OTSPushIn", "Amorce épaule qui avance", "Over the shoulder push-in",
  "Celui qui écoute est mis à l'écart, on avance vers celui qui parle.",
  "The listener is shut out, and we move in on the one who speaks.",
  "75 mm over the shoulder from 4.6 m back, closing 1.8 m over 6 s.",
  [ALEX([mark(0, -1.1, 0, PI / 2)], None, "SAM"), SAM([mark(0, 1.1, 0, -PI / 2)], None, "ALEX")],
  lambda P: [shot(0, 7, "75mm OTS PUSH-IN", "DOLLY", "SAM", "MCU",
                  R.ots(P("ALEX"), P("SAM"), 75, 1, 4.6, 0.5, 1.8, 0.5, 6.5))])

T("CAM36-TwoShotTruck", "Travelling latéral à deux", "Two-shot truck",
  "On glisse le long de l'espace entre deux personnes et on voit qui est le plus proche.",
  "We slide along the space between two people and see who is closer.",
  "35 mm, both in profile, the camera trucks 4.4 m sideways at 7.5 m over 6 s, aim held parallel.",
  [ALEX([mark(0, -1.3, 0, PI / 2)], None, "SAM"), SAM([mark(0, 1.3, 0, -PI / 2)], None, "ALEX")],
  lambda P: [shot(0, 7, "35mm TWO-SHOT TRUCK", "DOLLY · TRACK", "ALEX", "MWS",
                  R.truck(V(-2.2, 1.5, 7.5), V(2.2, 1.5, 7.5), V(0, 0, -1), 35, 0.3, 6.7, None, 0.5))])


def _slider(P):
    m = P("ALEX")(0)
    pos0 = R.framed(m, F("MCU", 85, deg=12)).pos
    sd = _side(pos0, m.eye)
    eye0 = m.eye
    return [shot(0, 7, "85mm SLIDER", "SLIDER", "ALEX", "MCU",
                 R.truck(pos0 + sd * -0.45, pos0 + sd * 0.45, V(0, 0, -1), 85, 0.3, 6.7, lambda t: eye0, 0.4))]


T("CAM37-SliderPortrait", "Slider sur le visage", "Slider on the face",
  "Un petit glissement lent sur un visage : la pensée qui bouge derrière les yeux.",
  "A small, slow slide across a face: the thought moving behind the eyes.",
  "85 mm, MCU, a 0.9 m slide over 6 s, aim held on the eyes so the background shifts.",
  [stand(0, 0, 0.3)], _slider)

T("CAM38-PushToCloseUp", "Avancée jusqu'au gros plan", "Push to the close-up",
  "On avance jusqu'à ce qu'il ne reste que le visage.",
  "We go in until nothing is left but the face.",
  "85 mm, MCU to CU over 6 s, a slow dolly, eyes kept on the upper third.",
  [ALEX([mark(0, 0, 0, 0.35)], [{"kind": "lookDown", "t0": 1.5, "t1": 4}])],
  lambda P: [shot(0, 7, "85mm PUSH TO THE CLOSE-UP", "DOLLY", "ALEX", "MCU",
                  R.dolly(P("ALEX"), F("MCU", 85, deg=15), "CU", 0.3, 6.7, 0.6), size_end="CU")])


def _whip_tilt(P):
    pos = R.framed(P("ALEX")(0), F("MS", 35, deg=20)).pos
    a = lambda t: R.Cam(pos.copy(), aim_for(pos, P("ALEX")(t).eye, 35, (0, 1 / 3)), 35)  # noqa: E731
    b = lambda t: R.Cam(pos.copy(), V(pos.x + 2, 60, pos.z - 10), 35)  # noqa: E731
    return [shot(0, 4.5, "35mm WHIP TILT UP", "TRIPOD · FLUID HEAD", "ALEX", "MS", R.whip(a, b, 3.2, 0.35))]


T("CAM39-WhipTilt", "Whip tilt", "Whip tilt",
  "L'œil est arraché vers le haut : une pensée qui file ailleurs.",
  "The eye is dragged up and away: a thought snapping to somewhere else.",
  "35 mm on a locked tripod, a 0.35 s vertical whip from MS up to the sky.",
  [stand(0, 0, 0.25)], _whip_tilt)

T("CAM40-ReverseDollyZoom", "Dolly zoom inversé", "Reverse dolly zoom",
  "La pièce s'ouvre derrière eux alors qu'ils gardent la même taille : le monde s'éloigne.",
  "The room opens up behind them while they stay the same size: the world is leaving.",
  "Hold MCU while the lens goes 90 to 32 mm and the camera moves to match, over 5 s.",
  [stand(0, 3, 0)],
  lambda P: [shot(0, 6, "90>32mm REVERSE DOLLY ZOOM", "DOLLY · ZOOM", "ALEX", "MCU",
                  R.dolly_zoom(P("ALEX"), "MCU", 90, 32, 0, 0, 6, 0.6))])

T("CAM41-DroneOrbitHigh", "Orbite drone en hauteur", "Drone orbit (high)",
  "On tourne au-dessus du lieu, et la personne est là où tout converge.",
  "We circle above the place and the person is where everything meets.",
  "24 mm, WS from 9 m up, a 180 degree orbit over 8 s at a steady radius.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 9, "24mm DRONE ORBIT HIGH", "DRONE · GIMBAL", "ALEX", "WS",
                  R.orbit(P("ALEX"), F("WS", 24, rise=9), 20, 200, 0.4, 8.6, 9, 0.5))])

T("CAM42-DroneDive", "Piqué de drone", "Drone dive",
  "On tombe du ciel sur eux.",
  "We fall out of the sky onto them.",
  "From 25 m up and 14 m out, diving to a 3.4 m MWS over 6 s, lens 24 to 50 mm, gravity-eased.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 7, "24>50mm DRONE DIVE", "DRONE · GIMBAL", "ALEX", "WS",
                  R.dive(P("ALEX"), V(-9, 25, 11), V(-2.2, 1.9, 2.6), 24, 50, 0.4, 6.4), size_end="MWS")])

T("CAM43-DroneReveal", "Révélation drone", "Drone reveal",
  "On s'élève par-dessus un bord et le lieu se révèle.",
  "We rise over the edge of something and the place is revealed.",
  "24 mm, a programmed path from low behind the west terrace up to 14 m over 8 s, eyes kept on the person.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 9, "24mm DRONE REVEAL", "DRONE · PROGRAMMED", "ALEX", "WS",
                  R.spline([{"t": 0.3, "pos": V(-30, 2.2, 0), "look": V(-8, 8, 0), "mm": 24},
                            {"t": 4, "pos": V(-18, 10, 2), "look": V(0, 1.2, 0), "mm": 24},
                            {"t": 8.7, "pos": V(2, 14, 9), "look": V(0, 1.2, 0), "mm": 24}]))])

T("CAM44-DroneRiseUp", "Drone qui monte à la verticale", "Drone rise up",
  "On monte tout droit et on voit à quel point tout est petit.",
  "We lift straight up off the spot and see how small it all is.",
  "24 mm, the camera rises from 1 m to 24 m over 8 s looking down, subject centred.",
  [stand(0, 0, 0.2)],
  lambda P: [shot(0, 9, "24mm DRONE RISE UP", "DRONE · GIMBAL", "ALEX", "WS",
                  R.crane(P("ALEX"), F("WS", 24, deg=30), 1, 24, 0.4, 8.6, 0.4, 0.5))])

T("CAM45-LowFollow", "Suivi au ras du sol", "Low follow",
  "On suit à hauteur de leurs pieds : le poids, l'allure, l'intention.",
  "We follow at the height of their feet: weight, pace, intent.",
  "24 mm, FS from behind at 3 m, 0.85 m below eye level, Steadicam low mode.",
  [ALEX([mark(0.3, 0, 7), mark(7, 0, -2.6)])],
  lambda P: [shot(0, 7, "24mm LOW FOLLOW", "STEADICAM · LOW MODE", "ALEX", "FS",
                  R.follow(P("ALEX"), F("FS", 24, deg=180, rise=-0.85)))])


def _rack(P):
    pos = V(0.2, 1.5, 6.2)
    tgt = aim_for(pos, V(0.1, 1.5, -0.4), 85, (0, 0))
    return [shot(0, 7, "85mm RACK FOCUS · ALEX TO SAM", "TRIPOD", lambda t: "ALEX" if t < 3.2 else "SAM", "MS",
                 lambda t: R.Cam(pos.copy(), tgt.copy(), 85),
                 focus=lambda t: ("ALEX", "SAM", smoother(ramp(t, 2.8, 3.6))))]


T("CAM46-RackBetweenPeople", "Bascule de point (personnes)", "Rack focus (people)",
  "Qui écoute, et qui compte maintenant.",
  "Who is listening, and who is the one who matters now.",
  "85 mm at T1.4, locked two-shot, Alex near and sharp, focus pulls to Sam over 0.8 s at 3.2 s.",
  [ALEX([mark(0, -0.5, 1.6, PI * 0.9)]), SAM([mark(0, 0.7, -2.4, 0.1)])], _rack)

T("CAM47-HandheldPushIn", "Travelling avant à l'épaule", "Handheld push-in",
  "On s'approche le corps tremblant : la peur, un secret, quelque chose qu'on ne devrait pas voir.",
  "We lean in with a shaking body: fear, a secret, something we should not see.",
  "40 mm, MS to MCU over 6 s, handheld shake amount 2, eyes on the upper third.",
  [ALEX([mark(0, 0, 0, 0.4)], [{"kind": "lookDown", "t0": 1.2, "t1": 3.4}])],
  lambda P: [shot(0, 7, "40mm HANDHELD PUSH-IN", "HANDHELD", "ALEX", "MS",
                  R.shake(R.dolly(P("ALEX"), F("MS", 40, deg=28), "MCU", 0.3, 6.7, 0.5), 2, 6), size_end="MCU")])

T("CAM48-OrbitWalk", "Orbite autour d'un marcheur", "Orbit a walker",
  "Ils marchent, et le monde entier pivote autour d'eux.",
  "They walk, and the whole world swings round them as they go.",
  "35 mm, MS, the subject walks 6 m while the camera arcs 130 degrees over 7 s.",
  [ALEX([mark(0.3, -3, 2.5), mark(7.2, 3, -3)])],
  lambda P: [shot(0, 8, "35mm ORBIT A WALKER", "TECHNOCRANE ORBIT", "ALEX", "MS",
                  R.orbit(P("ALEX"), F("MS", 35), 20, 150, 0.3, 7.5, 0, 0.5))])
