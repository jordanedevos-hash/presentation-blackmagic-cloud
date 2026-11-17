"""ANG: camera angles, shot sizes and lens looks (mostly locked frames, kept as camera studies).

Note from the original author's tests: static drafts came back stiffer than moving ones;
prefer a moving template for a final, and use these to pick an angle or a lens.
Fisheye looks are rendered with a plain wide lens in the blockout (Workbench has no fisheye);
the prompt carries the fisheye wording.

Ported from Sirio Berati's camera-control engine (MIT): templates/angles.ts.
"""

import math

from .. import rigs as R
from ..actors import mark
from ..core import V
from ..film import shot
from ..rigs import F
from . import T
from .cameras import ALEX

PI = math.pi


def stand(x=0.0, z=0.0, yaw=0.25):
    return ALEX([mark(0, x, z, yaw)])


def hold(label, rig, size, cam, end=6):
    return lambda P: [shot(0, end, label, rig, "ALEX", size, cam(P))]


def locked(size, mm, deg, rise=None):
    return lambda P: R.locked(P("ALEX"), F(size, mm, deg=deg, rise=rise), 3)


def fixed(pos, target, mm):
    return lambda t: R.Cam(pos.copy(), target.copy(), mm)


A = [
    ("ANG01-ExtremeWide", "Plan très large", "Extreme wide shot", "Le lieu est le sujet, et la personne y est minuscule.",
     "The place is the subject, and the person is small inside it.",
     "24 mm, EWS from about 40 m, locked off.", [stand()], hold("24mm EXTREME WIDE", "TRIPOD", "EWS", locked("EWS", 24, 25, 1.5))),
    ("ANG02-Wide", "Plan large", "Wide shot", "Qui ils sont, et où ils sont.", "Who they are, and where they are.",
     "28 mm, WS, the whole body with the set around it, eye height.", [stand()], hold("28mm WIDE SHOT", "TRIPOD", "WS", locked("WS", 28, 25))),
    ("ANG03-Full", "Plan en pied", "Full shot", "Le corps entier : comment ils se tiennent, comment ils se portent.",
     "The whole body, head to toe: how they stand, how they carry themselves.",
     "35 mm, FS, the feet just inside the bottom edge.", [stand()], hold("35mm FULL SHOT", "TRIPOD", "FS", locked("FS", 35, 25))),
    ("ANG04-Cowboy", "Plan américain", "Cowboy shot (medium wide)", "À mi-cuisse : les mains et le visage sont en jeu.",
     "From the thigh up: the hands and the face are both in play.",
     "40 mm, MWS, the frame edge at mid-thigh.", [stand()], hold("40mm COWBOY SHOT", "TRIPOD", "MWS", locked("MWS", 40, 25))),
    ("ANG05-Medium", "Plan taille", "Medium shot", "Le plan par défaut : la personne et son environnement en équilibre.",
     "The default: person and surroundings in balance.",
     "50 mm, MS from the waist up, eyes on the upper third.", [stand()], hold("50mm MEDIUM SHOT", "TRIPOD", "MS", locked("MS", 50, 25))),
    ("ANG06-MediumCloseUp", "Plan rapproché poitrine", "Medium close-up",
     "Assez près pour lire le visage, assez loin pour garder le langage du corps.",
     "Close enough to read the face, far enough to keep the body language.",
     "65 mm, MCU from the chest up.", [stand()], hold("65mm MEDIUM CLOSE-UP", "TRIPOD", "MCU", locked("MCU", 65, 22))),
    ("ANG07-CloseUp", "Gros plan", "Close-up", "Rien que le visage : voilà ce qu'ils ressentent.",
     "Nothing but the face: this is what they feel.",
     "85 mm, CU, shallow focus, eyes on the upper third.", [stand()], hold("85mm CLOSE-UP", "TRIPOD", "CU", locked("CU", 85, 18))),
    ("ANG08-ExtremeCloseUp", "Très gros plan", "Extreme close-up",
     "Un détail si proche qu'il devient toute l'histoire : les yeux, une lèvre, un tic.",
     "A detail so near it becomes the whole story: the eyes, a lip, a twitch.",
     "100 mm, ECU on both eyes, razor-thin focus.", [stand()], hold("100mm EXTREME CLOSE-UP", "TRIPOD", "ECU", locked("ECU", 100, 12))),
    ("ANG10-EyeLevel", "Hauteur des yeux", "Eye level", "Neutre : on se tient là où ils se tiennent, sans juger.",
     "Neutral: we stand where they stand and judge nothing.",
     "40 mm, MS, the lens at eye height, level.", [stand()], hold("40mm EYE LEVEL", "TRIPOD", "MS", locked("MS", 40, 15, 0))),
    ("ANG11-BirdsEye", "Plongée totale (vue d'oiseau)", "Bird's-eye (straight down)",
     "On est au-dessus de tout, on regarde quelqu'un traverser le sol.",
     "We are above it all, looking straight down at someone crossing the ground.",
     "24 mm from 14 m directly above, locked, a person walking across about 6 m.",
     [ALEX([mark(0.3, -3.5, 0.5), mark(6.3, 3.5, -0.5)])],
     hold("24mm BIRD'S-EYE", "DRONE · DOWN", "WS", lambda P: fixed(V(0, 14, 0.4), V(0, 0, 0), 24), 7)),
    ("ANG13-Profile", "Profil", "Profile", "Vu de côté : une personne pensive, alignée avec autre chose.",
     "Seen from the side: a person in thought, in line with something else.",
     "70 mm, MCU at 90 degrees to the face, level.", [stand(0, 0, 0)], hold("70mm PROFILE", "TRIPOD", "MCU", locked("MCU", 70, 90))),
    ("ANG14-ThreeQuarter", "Trois-quarts", "Three-quarter",
     "L'angle le plus flatteur d'un visage : du relief, et il nous regarde encore.",
     "The most flattering view of a face: it has depth and still looks at us.",
     "70 mm, MCU at 40 degrees to the face, slightly above eye level.", [stand(0, 0, 0)],
     hold("70mm THREE-QUARTER", "TRIPOD", "MCU", locked("MCU", 70, 40, 0.1))),
    ("ANG15-FromBehind", "De dos", "From behind", "On reste derrière eux, face à ce qu'ils affrontent.",
     "We stay behind them, facing what they face.",
     "40 mm, MS from behind at about 3 m, level.", [stand(0, 0, 0)], hold("40mm FROM BEHIND", "TRIPOD", "MS", locked("MS", 40, 180))),
    ("ANG16-DutchLow", "Débullé et contre-plongée", "Dutch and low",
     "La pièce est de travers et ils dominent : une menace elle-même déséquilibrée.",
     "The room is crooked and they loom: a threat who is off balance too.",
     "20 mm, MS from 1.1 m below eye level, rolled 14 degrees.", [stand()],
     hold("20mm DUTCH LOW", "TRIPOD · TILTED HEAD", "MS",
          lambda P: R.with_roll(locked("MS", 20, 15, -1.1)(P), lambda t: math.radians(14)))),
    ("ANG17-UpsideDown", "À l'envers", "Upside-down", "Le monde a basculé, et la personne avec.",
     "The world has flipped, and so has the person in it.",
     "28 mm, MS, the camera rolled 180 degrees and held.", [stand()],
     hold("28mm UPSIDE-DOWN", "TRIPOD · ROLLED", "MS", lambda P: R.with_roll(locked("MS", 28, 20)(P), lambda t: PI))),
    ("ANG18-TwoThirdsHigh", "Plongée marquée", "High angle (looking down)",
     "On les regarde d'en haut : petits, observés, pris au piège.", "We look down on them: small, watched, caught.",
     "28 mm from 3.5 m above eye level, FS looking down about 40 degrees.", [stand()],
     hold("28mm HIGH ANGLE", "TRIPOD · HIGH", "FS", locked("FS", 28, 20, 3.5))),
    ("ANG20-SuperWide", "Très grand angle (14 mm)", "Super wide (14 mm)",
     "L'objectif repousse l'espace et rend énormes les choses proches.",
     "The lens pushes the space away from the centre and makes near things huge.",
     "14 mm, MS from about 1.4 m: big face, stretched background.", [stand()],
     hold("14mm SUPER WIDE", "TRIPOD", "MS", locked("MS", 14, 12))),
    ("ANG21-UltraWideCloseUp", "Gros plan ultra grand angle (10 mm)", "Ultra wide close-up (10 mm)",
     "Un visage beaucoup trop proche : grotesque, drôle, effrayant.", "A face that is too close: grotesque, funny, frightening.",
     "10 mm, CU from about 0.5 m.", [stand()], hold("10mm ULTRA WIDE CLOSE-UP", "TRIPOD", "CU", locked("CU", 10, 10))),
    ("ANG22-Fisheye", "Fisheye (8 mm)", "Fisheye (8 mm)", "Le monde entier se courbe autour de la personne au centre.",
     "The whole world bends round the person at the centre.",
     "8 mm fisheye, MS from about 1 m: straight lines curve toward the edges.", [stand()],
     hold("8mm FISHEYE", "TRIPOD", "MS", locked("MS", 8, 12))),
    ("ANG26-LongLens", "Longue focale (135 mm)", "Long lens (135 mm)",
     "Loin, et aplati : la personne et l'arrière-plan collés l'un à l'autre.",
     "Far away, and flattened: the person and the background are glued together.",
     "135 mm, MS from about 14 m: compressed depth.", [stand()], hold("135mm LONG LENS", "TRIPOD", "MS", locked("MS", 135, 18))),
    ("ANG27-TelephotoCloseUp", "Gros plan au téléobjectif (200 mm)", "Telephoto close-up (200 mm)",
     "Observé de très loin : un inconnu qui ne sait pas qu'on le regarde.",
     "Watched from a long way off: a stranger who does not know.",
     "200 mm, CU from about 30 m, the background a smear of colour.", [stand()],
     hold("200mm TELEPHOTO CLOSE-UP", "TRIPOD", "CU", locked("CU", 200, 14))),
    ("ANG30-HipLevel", "Hauteur de hanche", "Hip level", "La caméra est à hauteur des mains : quelque chose va être dégainé.",
     "The camera sits where the hands are: something is about to be drawn.",
     "35 mm, MS, 0.65 m below eye level, level.", [stand()], hold("35mm HIP LEVEL", "TRIPOD · LOW", "MS", locked("MS", 35, 15, -0.65))),
    ("ANG31-KneeLevel", "Hauteur de genou", "Knee level", "Bas et près du sol : un point de vue rampant, aux aguets ou comique.",
     "Low and close to the floor: a creeping, watchful or comic point of view.",
     "28 mm, FS, 1.15 m below eye level.", [stand()], hold("28mm KNEE LEVEL", "TRIPOD · LOW", "FS", locked("FS", 28, 15, -1.15))),
    ("ANG33-ShoulderLevel", "Hauteur d'épaule", "Shoulder level",
     "Une hauteur naturelle de reportage, un peu sous les yeux.",
     "A natural, reportage height: slightly below the eyes.",
     "40 mm, MS with the lens 0.3 m below eye level.", [stand()], hold("40mm SHOULDER LEVEL", "TRIPOD", "MS", locked("MS", 40, 15, -0.3))),
    ("ANG34-HighThreeQuarter", "Trois-quarts plongeant", "High three-quarter",
     "On les regarde d'en haut et de côté : petits, mais encore eux-mêmes.",
     "We look down on them from above and to one side: small, but still themselves.",
     "28 mm, FS from 3 m above eye level and 45 degrees round.", [stand()],
     hold("28mm HIGH 3/4", "TRIPOD · HIGH", "FS", locked("FS", 28, 45, 3))),
    ("ANG35-LowThreeQuarter", "Trois-quarts contre-plongée", "Low three-quarter",
     "Ils s'élèvent au-dessus de nous, de biais, le ciel derrière eux.",
     "They rise above us at an angle, and the sky is behind them.",
     "24 mm, MS from 1 m below eye level and 45 degrees round.", [stand()],
     hold("24mm LOW 3/4", "TRIPOD · LOW", "MS", locked("MS", 24, 45, -1))),
    ("ANG36-OverTheHead", "Par-dessus la tête", "Over the head",
     "Derrière et au-dessus d'eux, on regarde par-dessus leur tête ce qui leur fait face.",
     "We are behind and above them, looking down past their head at what they face.",
     "28 mm from 2.4 m above eye level, directly behind, looking down about 45 degrees.", [stand(0, 0, 0)],
     hold("28mm OVER THE HEAD", "TRIPOD · HIGH", "MS", locked("MS", 28, 180, 2.4))),
    ("ANG39-LeadingLines", "Lignes de fuite", "Leading lines", "Toutes les lignes du sol mènent à une seule personne.",
     "Every line in the ground runs to one person.",
     "24 mm at 0.7 m height on a paving joint, the person 16 m away where the lines meet.",
     [ALEX([mark(0, 0, -9, 0)])], hold("24mm LEADING LINES", "GROUND MOUNT", "WS", lambda P: fixed(V(0, 0.7, 7), V(0, 0.9, -9), 24))),
    ("ANG40-SlightLowCloseUp", "Gros plan légère contre-plongée", "Slight low-angle close-up",
     "On lève un peu les yeux vers un visage : sûr de lui, ou qui regarde au loin.",
     "We look up at a face a little: sure of itself, or looking away.",
     "70 mm, CU from 0.35 m below eye level, looking up about 10 degrees.", [stand(0, 0, 0.1)],
     hold("70mm SLIGHT LOW CU", "TRIPOD", "CU", locked("CU", 70, 15, -0.35))),
]

for (id_, fr, en, says_fr, says_en, numbers, actors, shots) in A:
    T(id_, fr, en, says_fr, says_en, numbers, actors, shots)


def _worms_eye(P):
    m = P("ALEX")(0)
    c = R.framed(m, F("FS", 18, deg=8))
    pos = c.pos.with_y(0.12)
    return [shot(0, 6, "18mm WORM'S-EYE", "GROUND MOUNT", "ALEX", "MS", fixed(pos, m.eye + V(0, 0.15, 0), 18))]


T("ANG12-WormsEye", "Vue de fourmi (au ras du sol)", "Worm's-eye (ground level)",
  "La caméra est posée au sol et la personne la domine de toute sa hauteur.",
  "The camera lies on the ground and the person towers over it.",
  "18 mm at 0.12 m off the ground, about 2 m from the feet, aiming up at the face.", [stand()], _worms_eye)

T("ANG23-FisheyeLow", "Fisheye bas (skate-cam)", "Fisheye low (skate-cam)",
  "Le sol défile et la personne marche au-dessus.", "The ground rushes past and the person walks above it.",
  "8 mm fisheye 0.9 m below eye level, following a walk from behind with a little hand shake.",
  [ALEX([mark(0.3, 0, 7), mark(7, 0, -2.6)])],
  lambda P: [shot(0, 7, "8mm FISHEYE LOW FOLLOW", "HANDHELD · LOW", "ALEX", "FS",
                  R.shake(R.follow(P("ALEX"), F("FS", 8, deg=180, rise=-0.9)), 1.5, 5))])

T("ANG24-Peephole", "Judas de porte", "Peephole",
  "On est de l'autre côté de la porte et on regarde quelqu'un arriver.",
  "We are on the other side of the door, watching someone arrive.",
  "Extreme fisheye at 1.55 m height looking out, the visitor walking in from 9 m to 2 m over 6 s.",
  [ALEX([mark(0.3, 0, -9, PI), mark(6.6, 0, -2.2, PI)])],
  lambda P: [shot(0, 7, "5mm PEEPHOLE", "DOOR MOUNT", "ALEX", "WS", fixed(V(0, 1.55, 3.2), V(0, 1.4, -6), 10))])

T("ANG25-SecurityCam", "Caméra de surveillance", "Security camera",
  "Personne n'est censé voir ça : une caméra dans un coin, quelqu'un qui se croit seul.",
  "Nobody is meant to see this: a camera in a corner, a person who thinks they are alone.",
  "12 mm half-fisheye from a corner 3.6 m up, looking down 30 degrees, a person crossing.",
  [ALEX([mark(0.3, -5, 1), mark(6.7, 4.5, -3)])],
  lambda P: [shot(0, 7, "12mm SECURITY CAMERA", "WALL MOUNT", "ALEX", "WS", fixed(V(7, 3.6, 8), V(-0.5, 0.6, -1), 12))])

T("ANG32-GroundLevelWalk", "Marche au ras du sol", "Ground level walk",
  "On voit où ils vont par leurs pieds, et rien de leur visage.",
  "We see where they are going by their feet, and nothing of their face.",
  "24 mm, 0.2 m off the ground, following a walk from behind at 2.5 m, shoes and legs only.",
  [ALEX([mark(0.3, 0, 7), mark(7, 0, -2.6)])],
  lambda P: [shot(0, 7, "24mm GROUND LEVEL WALK", "GROUND MOUNT · DOLLY", "ALEX", "FS",
                  R.follow(P("ALEX"), F("MWS", 24, deg=180, rise=-1.45)))])
