"""Seedance prompt builder (six blocks) and a quality gate.

The block order, the locked sentences and the gate's word lists come from Sirio Berati's
camera-control repo (MIT): docs/prompt-anatomy.md, tools/seedance/gallery_v4.py and
tools/seedance/qa_gate_common.py. They were tested on Seedance 2.5 by that author; keep
their wording (the repo's rule: "reuse the exact wording of a prompt that worked").

Pure Python (no Blender): film measurements come from the engine.
"""

from __future__ import annotations

import math
import re

from .engine.framer import SIZE_NAMES_EN
from .engine.actors import TINTS

# ------------------------------------------------------------------ locked sentences
ROLE_SHOT = (
    "@video1 is a coarse-blockout reference: a grey clay set in which {who_are} replaced by {capsules}, as tall as "
    "{they_are}, standing exactly where {they_stand}, with a round white dot on the side {they_face}, at eye height. "
    "Use it for the camera: positions, movements, lens feel, framing, shot size and their timing, and for where "
    "{names} {stand}, how large {they_are_2} in the frame and which way {they_face}. The {capsule_word} {carries} no "
    "body or pose, so every pose, gesture and expression comes from this description. Every other object in it is a "
    "simple grey stand-in that only marks where things stand: take every shape, material and look from this "
    "description. Never show a capsule: {becomes}. Do not adopt its grey clay set or its stand-in shapes.")
ROLE_SHOT_NOBODY = (
    "@video1 is a coarse-blockout reference: a grey clay set with simple stand-in shapes. Use it for the camera: "
    "positions, movements, lens feel, framing, shot size and their timing, and for where each object stands. Every "
    "object in it is a simple stand-in that only marks where things stand: take every shape, material and look from "
    "this description. Do not adopt its grey clay set or its stand-in shapes.")
ROLE_REBUILD = (
    "The set in @video1 is only a layout of crude placeholders: rebuild every wall, window, piece of furniture, "
    "vehicle and prop as a real, fully detailed object of the same size in the same place, with real materials, "
    "textures, wear and dirt. Plain blocks become real stone, brick, wood, tile or metal. No cone, sphere, plain box "
    "or untextured surface appears in the final video.")
ROLE_STRIPES = (
    "The {colours} stripes are only a label for where {each} is: no clothing, skin, prop or surface takes those "
    "colours or stripes, and no striped capsule appears at any moment, even far in the background or through a "
    "doorway.")
ROLE_LABELS = ("The flat colours of the stand-in objects are only labels: {mapping}. No surface in the film takes "
               "those label colours.")
ROLE_FACE = "@image{n} is used only for {name}'s facial features{traits}; ignore {ignore}."
ROLE_MOOD = ("@image{n} is used only for the mood of the place: its colour palette, the quality of its light, haze "
             "and glow, and its film feel. It is not a layout and not a set to copy: do not reproduce its "
             "architecture, objects or composition.")
HUMAN = ("Every action is performed with natural, realistic human motion: real weight and balance, momentum carried "
         "through each movement, and loose, believable arms and shoulders. The written description of the action "
         "decides how it looks. {people} {is_are} a real human being{s} with natural skin, hair and clothing; no "
         "mannequin, clay figure, capsule or doll appears anywhere, at any moment.")
LOOK = ("The final visuals are live-action and photographic: photoreal cinema shot on an ARRI Alexa 35 with "
        "anamorphic lenses, natural film grain, soft diffusion and halation on the lights, shallow depth of field, "
        "motivated light and real atmospheric haze.")
DIRT = ("Nothing is clean, polished or perfect: every surface is weathered, worn and stained, with real dirt in the "
        "corners and joints.")

# what each grey set stands in for, by set name (rewritten by the user's own place description)
SET_STANDINS = {
    "lab": ("The grey stand-in columns and their curved beam, cone-shaped trees, round-topped trees, benches, low "
            "walls, crates, a barrel, lamp posts, rocks, the stair and terrace and the far blocks in @video1"),
    "avenue": "The grey stand-in columns, beams, trees and the tall block at the far end of the avenue in @video1",
    "road": "The grey stand-in road, poles, cone-shaped trees, round-topped trees and rocks in @video1",
    "studio": "The grey stand-in floor and turntable in @video1",
    "city": "The grey stand-in tower blocks in @video1",
    "corridor": "The grey stand-in walls, pillars and ceiling beams of the corridor in @video1",
    "pillars": "The grey stand-in pillars in @video1",
    "stairs": "The grey stand-in staircase, side walls and columns in @video1",
    "arena": "The grey stand-in columns and curved walls of the arena in @video1",
    "rooftop": "The grey stand-in rooftop, parapet and surrounding towers in @video1",
    "canyon": "The grey stand-in cliff walls and boulders of the canyon in @video1",
    "empty": "The grey stand-in ground in @video1",
}

# gate word lists (qa_gate_common.py)
STATUE = ["very still", "motionless", "does not move", "stands still", "completely still", "frozen", "without moving"]
RISK = ["unclothed", "naked", "nude", "blood", "gun", "shoot", "kill", "dead body", "corpse"]
FILLER = ["part most people", "here's the thing", "listen to this", "the important part", "nobody talks about",
          "the secret"]


# ------------------------------------------------------------------ camera measurements

def _side(deg, name):
    s, lr = abs(deg), ("left" if deg >= 0 else "right")
    if s < 15:
        return f"straight in front of {name}"
    if s < 60:
        return f"in front of {name} and to {name}'s {lr}, a three-quarter view"
    if s < 120:
        return f"at {name}'s {lr} side, in profile"
    if s < 165:
        return f"behind {name} and to {name}'s {lr}, a back three-quarter view"
    return f"straight behind {name}"


def _clean(text: str) -> str:
    """Template wording -> prompt-safe wording (no round brackets, no 'tripod', no risk words)."""
    t = re.sub(r"\s*\(([^)]*)\)", r", \1,", text)
    t = re.sub(r"\btripod\b", "locked-off mount", t, flags=re.I)
    t = re.sub(r"\brun and gun\b", "handheld running follow", t, flags=re.I)
    t = re.sub(r",\s*([,.])", r"\1", t)
    return t.replace(",,", ",").strip()


def measure(film, shot, t):
    """Camera relative to the shot's subject at t: distance, height vs eyes, side angle, lens, roll."""
    c = shot.cam(t)
    sid = shot.subject_at(t)
    m = film.P(sid)(t)
    face = (m.facing or m.heading)
    v = (c.pos - m.eye).flat()
    dist = (c.pos - m.eye).length()
    deg = 0.0
    if face is not None and v.length() > 1e-6:
        f = face.flat().normalized()
        vn = v.normalized()
        deg = math.degrees(math.atan2(f.cross(vn).y, f.dot(vn)))
    look = (c.target - c.pos).normalized()
    tilt = math.degrees(math.asin(max(-1, min(1, look.y))))
    return {"subject": sid, "name": film.by_id[sid].name if sid in film.by_id else sid, "dist": dist,
            "height": c.pos.y - m.eye.y, "ground": c.pos.y - m.sole.y, "deg": deg, "mm": c.mm,
            "roll": math.degrees(c.roll), "tilt": tilt}


def _height_words(h):
    if abs(h) < 0.2:
        return "at eye level"
    return f"about {abs(h):.1f} metres {'above' if h > 0 else 'below'} eye level"


def _round_m(d):
    return f"{d:.1f}" if d < 10 else f"{d:.0f}"


def camera_paragraph(film, shot, index, count, they="their"):
    a = measure(film, shot, shot.start + 0.05)
    b = measure(film, shot, shot.end - 0.05)
    mid = measure(film, shot, (shot.start + shot.end) / 2)
    name_a = a["name"]
    rig = _clean((shot.rig or "camera").lower().replace(" · ", " and ").replace(" > ", " then "))
    lens = f"{a['mm']:.0f} mm" if abs(b["mm"] - a["mm"]) < 1 else f"{a['mm']:.0f} to {b['mm']:.0f} mm"
    size_a = SIZE_NAMES_EN.get(shot.size or "", "")
    size_b = SIZE_NAMES_EN.get(shot.size_end or "", "")
    head = "Shot 1, the only shot" if count == 1 else f"Shot {index + 1} of {count}"
    parts = [f"{head}: the camera is on a {rig} with a {lens} lens feel. It starts about {_round_m(a['dist'])} "
             f"metres from {name_a}, {_height_words(a['height'])}, {_side(a['deg'], name_a)}"
             + (f", framing a {size_a}" if size_a else "") + "."]
    moves = []
    turn = b["deg"] - a["deg"]
    turn = (turn + 180) % 360 - 180
    if abs(turn) > 20 and a["name"] == b["name"]:
        moves.append(f"travels in one continuous arc of about {abs(turn):.0f} degrees around {name_a}")
    dd = b["dist"] - a["dist"]
    if abs(dd) > max(0.6, 0.15 * a["dist"]):
        moves.append(("pushes in" if dd < 0 else "pulls back") + f" to about {_round_m(b['dist'])} metres")
    dh = b["height"] - a["height"]
    if abs(dh) > 0.5:
        moves.append(("rises" if dh > 0 else "descends") + f" to {_height_words(b['height'])}")
    if abs(b["mm"] - a["mm"]) >= 1:
        moves.append(("zooms in" if b["mm"] > a["mm"] else "zooms out") + f" from {a['mm']:.0f} to {b['mm']:.0f} mm")
    if max(abs(a["roll"]), abs(b["roll"]), abs(mid["roll"])) > 5:
        moves.append(f"rolls the horizon to about {max(abs(a['roll']), abs(b['roll']), abs(mid['roll'])):.0f} degrees")
    if b["name"] != a["name"]:
        moves.append(f"turns to land on {b['name']}")
    dur = shot.end - shot.start
    if moves:
        parts.append(f"Over about {dur:.0f} seconds it " + ", ".join(moves[:-1]) + (" and " if len(moves) > 1 else "")
                     + moves[-1] + ", eased in and out of the move.")
    else:
        parts.append(f"It holds this frame for about {dur:.0f} seconds with a slow, settling drift.")
    parts.append(f"It ends about {_round_m(b['dist'])} metres from {b['name']}, {_side(b['deg'], b['name'])}"
                 + (f", on a {size_b}" if size_b else "") + ".")
    return " ".join(parts)


# ------------------------------------------------------------------ builder

def _join(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def build_prompt(film, info: dict | None = None) -> str:
    """Six-block prompt. `info` (all optional, English recommended):
    goal, place, mood, performance, sound, look, dialogue [{who, line, shot}], props {ID: what it really is},
    characters {ID: {description, wardrobe, face_image: bool, face_traits, ignore}}, set_real (what the set really is),
    mood_image: bool."""
    info = dict(film.prompt or {}, **(info or {}))
    people = [a for a in film.actors if a.kind == "human"]
    things = [a for a in film.actors if a.kind != "human"]
    chars = info.get("characters", {})
    tpl = film.template
    out = []

    # 1 goal
    goal = info.get("goal")
    if not goal:
        what = _clean(tpl.name_en.lower()) if tpl else "camera move"
        who = _join(a.name for a in people) or _join(a.name for a in things) or "the scene"
        place = info.get("place_short") or "the place described below"
        goal = f"Generate a live-action {what} shot in one take on {who}, in {place}."
        if tpl:
            goal += f" {_clean(tpl.says_en)}"
    out.append("【Generation Goal】\n" + goal.strip())

    # 2 dialogue
    lines = info.get("dialogue") or []
    if lines:
        txt = [f'In shot {d.get("shot", 1)}, {film.by_id[d["who"]].name if d["who"] in film.by_id else d["who"]} '
               f'says exactly, {d.get("delivery", "quietly")}: "{d["line"]}"' for d in lines]
        out.append("【Dialogue, exact words】\n" + "\n".join(txt) + "\nThe film holds exactly these lines and no "
                   "other words.")

    # 3 reference roles
    roles = []
    if people:
        n = len(people)
        caps = ("a tall rounded capsule with loud diagonal stripes" if n == 1 else
                "tall rounded capsules with loud diagonal stripes, one per person")
        names = _join(a.name for a in people)
        roles.append(ROLE_SHOT.format(
            who_are="the person is" if n == 1 else "each person is", capsules=caps,
            they_are="they are" if n > 1 else "the person is", they_stand="they stand",
            they_face="they face", names=names, stand="stands" if n == 1 else "stand",
            they_are_2="they are" if n > 1 else "the person is", capsule_word="capsule" if n == 1 else "capsules",
            carries="carries" if n == 1 else "carry",
            becomes=(f"the capsule becomes {names}" if n == 1 else "every capsule becomes the person it stands for")))
    else:
        roles.append(ROLE_SHOT_NOBODY)
    roles.append(ROLE_REBUILD)
    if people:
        cols = _join(f"{a.tint}-and-black" for a in people)
        roles.append(ROLE_STRIPES.format(colours=f"capsules' {cols}" if len(people) > 1 else f"capsule's {cols}",
                                         each="each person" if len(people) > 1 else people[0].name))
    if things:
        props = info.get("props", {})
        mapping = info.get("props_real") or "; ".join(
            f"the {a.tint} {a.spec.get('model', 'shape')} is {props.get(a.id, a.name.lower())}" for a in things)
        roles.append(ROLE_LABELS.format(mapping=mapping))
    img = 0
    for a in people:
        c = chars.get(a.id, {})
        if c.get("face_image"):
            img += 1
            traits = f", {c['face_traits']}" if c.get("face_traits") else ""
            roles.append(ROLE_FACE.format(n=img, name=a.name, traits=traits,
                                          ignore=c.get("ignore", "the photo's background, lighting and clothing")))
    if info.get("mood_image"):
        img += 1
        roles.append(ROLE_MOOD.format(n=img))
    out.append("【Reference Asset Roles】\n" + "\n".join(roles))

    # 4 subjects and relationships
    subj = []
    for a in people:
        c = chars.get(a.id, {})
        line = f"The {a.tint}-and-black striped capsule in @video1 corresponds to {a.name}"
        if c.get("description"):
            line += f", {c['description'].strip().rstrip('.')}"
        subj.append(line + ".")
        if c.get("wardrobe"):
            subj.append(f"{a.name} wears {c['wardrobe'].strip().rstrip('.')}.")
    real = info.get("set_real")
    stand = SET_STANDINS.get(film.set_name)
    if stand and real:
        subj.append(f"{stand} correspond to {real.strip().rstrip('.')}.")
    elif stand:
        subj.append(f"{stand} correspond to real, fully detailed objects of the place described below, each of the "
                    "same size in the same place.")
    if film.objects:
        subj.append("The plain grey blocks the action uses are real objects of the place, of the same size in the "
                    "same place.")
    place = info.get("place") or ("A real location that fits the story, described in rich, concrete materials, "
                                  "colours and light.")
    subj.append(place.strip())
    out.append("【Subjects and Relationships】\n" + " ".join(subj))

    # 5 camera and event script
    script = []
    they = "their"
    for i, s in enumerate(film.shots):
        script.append(camera_paragraph(film, s, i, len(film.shots), they))
    if tpl and tpl.numbers:
        script.append(f"The move's numbers: {_clean(tpl.numbers)}")
    perf = info.get("performance")
    if perf:
        script.append(perf.strip())
    if people:
        names = _join(a.name for a in people)
        script.append(HUMAN.format(people=names, is_are="is" if len(people) == 1 else "are",
                                   s="" if len(people) == 1 else "s"))
    if not lines:
        script.append("Characters keep their mouths naturally closed; there is no narration, and no subtitles or "
                      "on-screen text appear.")
    sound = info.get("sound") or "The sound includes only the natural ambience of the place."
    script.append(sound.strip().rstrip(".") + ". There is no music of any kind.")
    if info.get("mood"):
        script.append(f"The mood is {info['mood'].strip().rstrip('.')}.")
    script.append(DIRT)
    script.append((info.get("look") or LOOK).strip())
    out.append("【Camera and Event Script】\n" + "\n".join(script))

    # 6 consistency
    keep = []
    if people:
        keep.append(f"Keep {_join(a.name + chr(39) + 's' for a in people)} identity and clothing")
    keep.append("the camera move, the size and position of everyone in frame and the layout of the place "
                "consistent with @video1")
    out.append("【Maintain Consistency】\n" + ", ".join(keep) + ". Keep the lighting and time of day constant from "
               "start to end.")
    return "\n\n".join(out)


# ------------------------------------------------------------------ gate

def check_prompt(text: str, film=None, images=0) -> list[str]:
    """Problems found in a prompt (empty list = passes). Mirrors the original repo's gate where it applies."""
    issues = []
    low = text.lower()
    words = len(text.split())
    for must in ("rebuild every wall", "no cone, sphere, plain box"):
        if must not in low:
            issues.append(f"protective line missing: '{must}'")
    if film is not None and any(a.kind == "human" for a in film.actors):
        for must in ("only a label", "never show a capsule"):
            if must not in low:
                issues.append(f"protective line missing: '{must}'")
    for w in STATUE:
        if w in low:
            issues.append(f"statue wording '{w}': the person turns into a statue; describe breathing and small moves")
    for w in RISK:
        if re.search(rf"\b{re.escape(w)}\b", low):
            issues.append(f"content-filter risk word '{w}'")
    for w in FILLER:
        if w in low:
            issues.append(f"filler phrase '{w}' reads as machine-written")
    if "tripod" in low:
        issues.append("'tripod' gets drawn: say 'locked off'")
    if re.search(r"\([^)]*\)", text):
        issues.append("round brackets are reserved for music in Seedance prompt syntax")
    if re.search(r"\b\d{1,2}:\d{1,2}\b|\baspect ratio\b|\b(480|720|1080)p\b|\b4k\b", low):
        issues.append("aspect ratio / resolution / duration are request settings, not prompt text")
    used = set(re.findall(r"@image(\d+)", text))
    if images and len(used) != images:
        issues.append(f"the prompt names {len(used)} image(s) but {images} will be sent")
    if not images and used:
        issues.append(f"the prompt names @image{','.join(sorted(used))} but no image will be sent")
    if words > 1600:
        issues.append(f"{words} words: long prompts get paraphrased; the liked ones were 500 to 1100 words")
    return issues
