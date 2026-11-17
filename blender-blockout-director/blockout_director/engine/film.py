"""A film = a set, actors with paths, and timed shots (each with a camera function).

Two ways to make one:
* `Film.from_template(id)` — a ready-made shot from the template library;
* `Film.from_spec(dict)`   — a project described in JSON (what Claude Code writes).

The JSON spec format is documented in `docs/SPEC.md`.
"""

from __future__ import annotations

import math

from . import framer
from . import rigs as R
from .actors import TINT_ORDER, Actor, link
from .core import V

ASPECTS = {"21:9": 2.39, "16:9": 16 / 9, "4:3": 4 / 3, "1:1": 1.0, "3:4": 3 / 4, "9:16": 9 / 16}


class Shot:
    def __init__(self, start, end, cam, subject, size=None, size_end=None, label="", rig="", focus=None,
                 note=""):
        self.start, self.end, self.cam = float(start), float(end), cam
        self.subject, self.size, self.size_end = subject, size, size_end
        self.label, self.rig, self.focus, self.note = label, rig, focus, note

    def subject_at(self, t):
        return self.subject(t) if callable(self.subject) else self.subject


def shot(start, end, label, rig, subject, size, cam, size_end=None, focus=None):
    return Shot(start, end, cam, subject, size, size_end, label, rig, focus)


class Film:
    def __init__(self, title, actors: list[Actor], shots: list[Shot], set_name="lab", aspect="16:9", fps=24,
                 template=None, prompt=None, set_options=None, objects=None, clock=None):
        self.clock = clock or (lambda t: t)
        self.title, self.actors, self.shots = title, actors, shots
        self.by_id = link(actors)
        self.set_name, self.aspect, self.fps = set_name, aspect, fps
        self.template, self.prompt = template, prompt or {}
        self.set_options = set_options or {}
        self.objects = objects or []
        self.duration = max(s.end for s in shots) if shots else 5.0

    def P(self, actor_id):
        a, W = self.by_id[actor_id], self.clock
        return lambda t: a.marks(W(t))

    def shot_at(self, t) -> Shot:
        for s in self.shots:
            if t < s.end:
                return s
        return self.shots[-1]

    def camera_at(self, t):
        return self.shot_at(t).cam(t)

    # ---------------------------------------------------------------- builders
    @staticmethod
    def from_template(template_id, aspect="16:9", fps=24, actor_overrides=None):
        from .templates import get

        tpl = get(template_id)
        framer.set_aspect(ASPECTS.get(aspect, 16 / 9))
        specs = [dict(a) for a in tpl.actors]
        for a in specs:
            if actor_overrides and a["id"] in actor_overrides:
                a.update(actor_overrides[a["id"]])
        actors = [Actor(s) for s in specs]
        by = link(actors)
        W = tpl.clock or (lambda t: t)

        def P(i):
            a = by[i]
            return lambda t: a.marks(W(t))
        shots = tpl.shots(P)
        return Film(tpl.name_fr, actors, shots, tpl.set, aspect, fps, template=tpl, objects=list(tpl.objects),
                    clock=tpl.clock)

    @staticmethod
    def from_spec(spec: dict):
        if spec.get("template"):
            f = Film.from_template(spec["template"], spec.get("aspect", "16:9"), spec.get("fps", 24),
                                   spec.get("actors_override"))
            f.prompt = spec.get("prompt", {})
            if spec.get("set"):
                f.set_name = spec["set"].get("kit", f.set_name)
                f.set_options = spec["set"]
            f.objects = spec.get("objects", [])
            if spec.get("title"):
                f.title = spec["title"]
            return f
        aspect = spec.get("aspect", "16:9")
        framer.set_aspect(ASPECTS.get(aspect, 16 / 9))
        specs = []
        for i, a in enumerate(spec["actors"]):
            a = dict(a)
            a.setdefault("tint", TINT_ORDER[i % len(TINT_ORDER)])
            a["path"] = [_path_key(k) for k in a["path"]]
            specs.append(a)
        actors = [Actor(s) for s in specs]
        by = link(actors)

        def P(i):
            if i not in by:
                raise ValueError(f"unknown actor '{i}' (known: {', '.join(by)})")
            return by[i].marks
        shots = []
        for i, s in enumerate(spec["shots"]):
            subj = s.get("subject", specs[0]["id"])
            cam = cam_from_spec(s["camera"], P, subj, s)
            fr = s["camera"].get("frame", {}) if isinstance(s["camera"], dict) else {}
            shots.append(Shot(s["start"], s["end"], cam, subj, fr.get("size"), s.get("size_end"),
                              s.get("label", f"Shot {i + 1}"), s["camera"].get("rig", ""), note=s.get("note", "")))
        st = spec.get("set", {"kit": "lab"})
        return Film(spec.get("title", "Plan"), actors, shots, st.get("kit", "lab"), aspect, spec.get("fps", 24),
                    prompt=spec.get("prompt", {}), set_options=st, objects=spec.get("objects", []))


# ===================================================================== spec

def _path_key(k):
    """Spec path keys use degrees for yaw; the engine uses radians."""
    out = {"t": k["t"], "at": k["at"]}
    if k.get("yaw") is not None:
        out["yaw"] = math.radians(k["yaw"])
    return out


def _pt(v, P=None):
    """A point: [x, y, z], [x, z] (ground, y=0) or {"actor": id, "mark": "eye"|"sole"|"top", "t": 0, "offset": [..]}."""
    if isinstance(v, dict):
        m = P(v["actor"])(v.get("t", 0.0))
        p = getattr(m, v.get("mark", "eye")).copy()
        if v.get("offset"):
            p = p + V.of(v["offset"])
        return p
    return V.of(v)


def _look_fn(v, P):
    """A look target as a function of time: an actor id (eyes), a point, or an actor mark dict."""
    if isinstance(v, str):
        return lambda t: P(v)(t).eye
    if isinstance(v, dict) and "t" not in v:
        return lambda t: _pt(dict(v, t=t), P)
    p = _pt(v, P)
    return lambda t: p


def cam_from_spec(c: dict, P, subject: str, shot_spec: dict):
    """Build a camera function from a JSON camera description (see docs/SPEC.md)."""
    rig = c["rig"]
    S = P(c.get("subject", subject))
    t0 = c.get("t0", shot_spec["start"])
    t1 = c.get("t1", shot_spec["end"])
    hold = c.get("hold")
    fr = R.Frame.of(c.get("frame", {}))

    def H(default):
        return default if hold is None else hold

    if rig == "locked":
        fn = R.locked(S, fr, c.get("t", (t0 + t1) / 2))
    elif rig == "pan_with":
        fn = R.pan_with(S, fr, c.get("t", t0), c.get("lag", 0.35))
    elif rig == "zoom":
        fn = R.zoom(S, fr, c["mm_end"], t0, t1, c.get("t", t0), H(0.3))
    elif rig == "tilt_reveal":
        fn = R.tilt_reveal(_pt(c["pos"], P), _pt(c["from"], P), _pt(c["to"], P), c.get("mm", fr.mm), t0, t1, H(0.5))
    elif rig == "truck":
        look = _look_fn(c["look"], P) if c.get("look") is not None else None
        fn = R.truck(_pt(c["a"], P), _pt(c["b"], P), V.of(c.get("dir", [0, 0, -1])), c.get("mm", fr.mm), t0, t1,
                     look, H(0.4))
    elif rig == "dolly":
        fn = R.dolly(S, fr, c["size_end"], t0, t1, H(0.5))
    elif rig == "dolly_zoom":
        fn = R.dolly_zoom(S, fr.size, c.get("mm0", fr.mm), c["mm1"], fr.deg or 0, t0, t1, H(0.4))
    elif rig == "orbit":
        fn = R.orbit(S, fr, c["a0"], c["a1"], t0, t1, c.get("rise1"), H(0.4))
    elif rig == "crane":
        fn = R.crane(S, fr, c["rise0"], c["rise1"], t0, t1, c.get("dist1", 1.0), H(0.5))
    elif rig == "follow":
        fn = R.follow(S, fr, c.get("lag", 0.6))
    elif rig == "track_side":
        fn = R.track_side(S, fr, c.get("side", 1), c.get("lead", 0.6))
    elif rig == "ots":
        fn = R.ots(P(c["over"]), P(c.get("onto", subject)), c.get("mm", fr.mm), c.get("side", 1), c.get("back", 0.9),
                   c.get("off", 0.45), c.get("drift", 0.0), t0, t1)
    elif rig == "whip":
        a = cam_from_spec(c["a"], P, subject, shot_spec)
        b = cam_from_spec(c["b"], P, subject, shot_spec)
        fn = R.whip(a, b, c["at"], c.get("dur", 0.35))
    elif rig == "chase":
        fn = R.chase(S, c.get("back", 18), c.get("up", 6), c.get("mm", fr.mm), c.get("side", 0), c.get("lag", 0.8))
    elif rig == "fpv":
        fn = R.fpv(S, c.get("back", 3), c.get("up", 0.4), c.get("mm", 18), c.get("weave", 0.8))
    elif rig == "chain":
        segs = [(seg["from"], cam_from_spec(seg["camera"], P, subject, dict(shot_spec, start=seg["from"],
                                                                             end=seg.get("to", shot_spec["end"]))))
                for seg in c["segments"]]
        fn = R.chain(segs, c.get("blend", 0.8))
    elif rig == "spline":
        keys = [{"t": k["t"], "pos": _pt(k["pos"], P), "look": _look_fn(k["look"], P), "mm": k.get("mm", fr.mm)}
                for k in c["keys"]]
        fn = R.spline(keys)
    elif rig == "snorricam":
        fn = R.snorricam(S, c.get("off", [0, 0.1, 0.9]), c.get("mm", 18))
    elif rig == "dive":
        fn = R.dive(S, _pt(c["a"], P), _pt(c["b"], P), c.get("mm0", 24), c.get("mm1", 50), t0, t1)
    elif rig == "pov":
        turn = c.get("turn")
        fn = R.pov(S, c.get("mm", 24), c.get("bob", 0.025), c.get("look_down", 0.5),
                   (turn["from"], turn["to"], turn["t0"], turn["t1"]) if turn else None)
    else:
        raise ValueError(f"unknown rig '{rig}'. Known: {', '.join(sorted(RIGS))}")

    if c.get("roll") is not None:
        r = c["roll"]
        if isinstance(r, (int, float)):
            fn = R.with_roll(fn, lambda t, r=r: math.radians(r))
        else:  # {"from": deg, "to": deg, "t0": s, "t1": s}
            from .core import lerp, ramp, smoother
            fn = R.with_roll(fn, lambda t, r=r: math.radians(lerp(r["from"], r["to"], smoother(ramp(t, r["t0"], r["t1"])))))
    if c.get("shake"):
        fn = R.shake(fn, c["shake"], c.get("seed", 1))
    return fn


RIGS = ("locked", "pan_with", "zoom", "tilt_reveal", "truck", "dolly", "dolly_zoom", "orbit", "crane", "follow",
        "track_side", "ots", "whip", "chase", "fpv", "chain", "spline", "snorricam", "dive", "pov")
