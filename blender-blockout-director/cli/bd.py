#!/usr/bin/env python3
"""Blockout Director command line — how Claude Code (or you) drives the tool.

Commands that only plan (no Blender needed):
  bd templates [--family CAM] [--json]        list the shot library
  bd show CAM06-Orbit                         one template: what it says, its numbers
  bd prompt SPEC_OR_ID [--json]               build the Seedance prompt + run the quality gate
  bd tein-price                               Tein's published Seedance 2.5 prices (spends nothing)

Commands that need Blender (run through scripts/bd, or `blender -b -P cli/bd.py -- ...`, or with `pip install bpy`):
  bd build SPEC_OR_ID --out DIR [--percent 100] [--no-render]
      builds the scene, saves DIR/scene.blend, renders DIR/reference.mp4, first/last frames,
      DIR/contact_sheet.png (3 frames per shot), DIR/prompt.txt, DIR/camera.json, DIR/report.json

Commands that SPEND MONEY (only when the user asked for it; they need --yes and TEIN_API_KEY):
  bd tein-send DIR --yes [--image face.jpg ...] [--final]   upload reference.mp4 (+ images) and queue a job
  bd tein-status DIR                                        job status (writes DIR/tein_job.json)
  bd tein-download DIR                                      download the finished take to DIR/seedance_*.mp4
  bd tein-finalize DIR --yes [--resolution 1080p|4k]        re-render a finished draft at full resolution

SPEC_OR_ID is a template id (e.g. CAM06-Orbit) or a JSON spec file (see docs/SPEC.md).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from blockout_director.engine.film import ASPECTS, Film  # noqa: E402
from blockout_director.engine.templates import FAMILIES, all_templates, get  # noqa: E402
from blockout_director.prompt import build_prompt, check_prompt  # noqa: E402


def _argv():
    if "--" in sys.argv:  # blender -b -P cli/bd.py -- <args>
        return sys.argv[sys.argv.index("--") + 1:]
    return sys.argv[1:]


def load_spec(arg):
    if os.path.isfile(arg):
        with open(arg, encoding="utf-8") as fh:
            spec = json.load(fh)
    else:
        get(arg)  # raises if unknown
        spec = {"template": arg}
    return spec


def film_of(spec):
    return Film.from_spec(spec)


# ------------------------------------------------------------------ planning commands

def cmd_templates(a):
    rows = []
    for t in all_templates():
        if a.family and t.family != a.family.upper():
            continue
        f = Film.from_template(t.id)
        rows.append({"id": t.id, "family": t.family, "name_fr": t.name_fr, "name_en": t.name_en,
                     "says_fr": t.says_fr, "says_en": t.says_en, "duration": round(f.duration, 2),
                     "shots": len(f.shots), "actors": [x.id for x in f.actors], "set": t.set, "numbers": t.numbers})
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    fam = None
    for r in rows:
        if r["family"] != fam:
            fam = r["family"]
            print(f"\n## {fam} — {FAMILIES.get(fam, fam)}")
        print(f"{r['id']:28s} {r['duration']:5.1f}s  {r['name_fr']} — {r['says_fr']}")
    print(f"\n{len(rows)} templates")


def cmd_show(a):
    t = get(a.id)
    f = Film.from_template(t.id)
    print(f"{t.id} — {t.name_fr} / {t.name_en}\nCe que ça raconte : {t.says_fr}\nWhat it says: {t.says_en}\n"
          f"Numbers: {t.numbers}\nSet: {t.set}   Duration: {f.duration:.1f}s   Shots: {len(f.shots)}")
    for i, s in enumerate(f.shots):
        print(f"  shot {i + 1}: {s.start:.2f}-{s.end:.2f}s  {s.label}  [{s.rig}]  size {s.size}->{s.size_end or s.size}")
    for x in f.actors:
        print(f"  actor {x.id} ({x.kind}, {x.tint}){' model ' + x.spec.get('model') if x.spec.get('model') else ''}")


def cmd_prompt(a):
    spec = load_spec(a.spec)
    f = film_of(spec)
    text = build_prompt(f)
    images = sum(1 for c in (f.prompt.get("characters") or {}).values() if c.get("face_image")) + \
        (1 if f.prompt.get("mood_image") else 0)
    issues = check_prompt(text, f, images)
    if a.json:
        print(json.dumps({"prompt": text, "issues": issues, "words": len(text.split())}, ensure_ascii=False, indent=1))
    else:
        print(text)
        print("\n---\nGATE: " + ("OK" if not issues else "\n - " + "\n - ".join(issues)) + f"   ({len(text.split())} words)")


# ------------------------------------------------------------------ blender commands

def cmd_build(a):
    try:
        import bpy  # noqa: F401
    except ImportError:
        sys.exit("build needs Blender: run scripts/bd (it finds Blender) or `pip install bpy`.")
    import bpy
    from blockout_director.blender.build import build_film
    from blockout_director.blender.render import export_package, render_still

    spec = load_spec(a.spec)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "spec.json"), "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=1)
    film = film_of(spec)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = (film.template.id if film.template else film.title)[:60]
    cams = build_film(film, scene, look=spec.get("look", "CLAY"))
    scene["bd_spec"] = json.dumps(spec)
    text = build_prompt(film)
    images = sum(1 for c in (film.prompt.get("characters") or {}).values() if c.get("face_image")) + \
        (1 if film.prompt.get("mood_image") else 0)
    issues = check_prompt(text, film, images)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "scene.blend"))
    report = {"title": film.title, "template": film.template.id if film.template else None,
              "duration_s": round(film.duration, 3), "fps": film.fps, "aspect": film.aspect,
              "frames": scene.frame_end, "shots": [], "prompt_issues": issues, "files": {}}
    for i, s in enumerate(film.shots):
        report["shots"].append({"index": i + 1, "start": s.start, "end": s.end, "label": s.label, "rig": s.rig,
                                "size": s.size, "size_end": s.size_end})
    if not a.no_render:
        files = export_package(scene, out, text, a.percent)
        report["files"].update(files)
        # contact sheet: start / middle / end of every shot
        stills = []
        per = 3 if len(film.shots) > 1 else 6  # a one-take gets two rows
        for i, s in enumerate(film.shots):
            row = []
            for k in range(per):
                t = s.start + 0.05 + (s.end - s.start - 0.1) * k / (per - 1)
                fr = max(1, min(scene.frame_end, int(round(t * film.fps)) + 1))
                p = os.path.join(out, "frames", f"shot{i + 1:02d}_{k + 1}.png")
                render_still(scene, fr, p, a.percent)
                row.append(p)
                if len(row) == 3:
                    stills.append(row)
                    row = []
            if row:
                stills.append(row)
        report["files"]["contact_sheet"] = contact_sheet(stills, os.path.join(out, "contact_sheet.png"))
    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


def contact_sheet(rows, path, gap=6):
    """Assemble PNG rows into one image with Blender's image API (no Pillow needed)."""
    import bpy
    import numpy as np

    loaded = [[bpy.data.images.load(p, check_existing=False) for p in row] for row in rows]
    w, h = loaded[0][0].size
    cols = max(len(r) for r in loaded)
    W, H = cols * w + (cols - 1) * gap, len(loaded) * h + (len(loaded) - 1) * gap
    canvas = np.full((H, W, 4), 0.08, dtype=np.float32)
    canvas[..., 3] = 1
    for ri, row in enumerate(loaded):
        for ci, im in enumerate(row):
            px = np.empty(w * h * 4, dtype=np.float32)
            im.pixels.foreach_get(px)
            px = px.reshape(h, w, 4)
            y0 = H - (ri + 1) * h - ri * gap  # Blender images start at the bottom row
            x0 = ci * (w + gap)
            canvas[y0:y0 + h, x0:x0 + w] = px
    img = bpy.data.images.new("BD_contact", W, H, alpha=True)
    img.pixels.foreach_set(canvas.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return path


# ------------------------------------------------------------------ tein commands

def _tein():
    from blockout_director import tein
    return tein


def _job_file(d):
    return os.path.join(d, "tein_job.json")


def cmd_tein_price(a):
    print(json.dumps(_tein().pricing(), indent=1))


def cmd_tein_send(a):
    T = _tein()
    d = os.path.abspath(a.dir)
    rep = json.load(open(os.path.join(d, "report.json"), encoding="utf-8"))
    prompt = open(os.path.join(d, "prompt.txt"), encoding="utf-8").read()
    if rep.get("prompt_issues") and not a.force:
        sys.exit("the prompt gate found problems (see report.json); fix them or pass --force")
    dur = rep["duration_s"]
    out_s = max(4, min(30, round(dur)))
    ref_s = dur
    if ref_s > 29:
        sys.exit("references must stay under 29 s in total")
    ratio = rep.get("aspect", "16:9")
    print(f"Seedance 2.5 via Tein: {'DRAFT 480p' if not a.final else 'FULL RENDER'}, ratio {ratio}, "
          f"output {out_s} s, reference {ref_s:.1f} s, billed seconds {T.billed_seconds(out_s, ref_s):.1f} "
          f"(price per second: run `bd tein-price` or see tein.ai/pricing)")
    if not a.yes:
        sys.exit("not sent: add --yes to confirm (this spends credits).")
    video_url = T.upload(os.path.join(d, "reference.mp4"))
    images = [T.upload(p) for p in (a.image or [])]
    body = T.build_request(prompt, [video_url], images, out_s, ratio, draft=not a.final,
                           resolution=a.resolution if a.final else None,
                           metadata={"shot": os.path.basename(d)[:60]},
                           idempotency_key=f"bd-{os.path.basename(d)}-{int(os.path.getmtime(os.path.join(d, 'reference.mp4')))}")
    job = T.generate(body)
    rec = {"job": job, "request": {k: v for k, v in body.items() if k != "prompt"}, "images": a.image or []}
    json.dump(rec, open(_job_file(d), "w"), indent=1)
    print(json.dumps(job, indent=1))


def _load_job(d):
    p = _job_file(d)
    if not os.path.isfile(p):
        sys.exit(f"no {p}: nothing was sent from this folder")
    return json.load(open(p))


def cmd_tein_status(a):
    T = _tein()
    d = os.path.abspath(a.dir)
    rec = _load_job(d)
    j = T.wait(rec["job"]["id"]) if a.wait else T.job(rec["job"]["id"])
    rec["job"] = j
    json.dump(rec, open(_job_file(d), "w"), indent=1)
    print(json.dumps(j, indent=1))


def cmd_tein_download(a):
    T = _tein()
    d = os.path.abspath(a.dir)
    rec = _load_job(d)
    j = T.job(rec["job"]["id"])
    if j.get("status") != "succeeded":
        sys.exit(f"job is {j.get('status')}")
    paths = []
    for i, item in enumerate(j.get("data", [])):
        tag = "draft" if j.get("draft") else "final"
        paths.append(T.download(item["url"], os.path.join(d, f"seedance_{tag}_{j['id']}_{i}.mp4")))
    print("\n".join(paths))


def cmd_tein_finalize(a):
    T = _tein()
    d = os.path.abspath(a.dir)
    rec = _load_job(d)
    if not a.yes:
        sys.exit("not sent: add --yes to confirm (a final costs about 5.5x the draft and re-renders the take).")
    j = T.finalize(rec["job"]["id"], a.resolution)
    rec["finalize"] = j
    rec["job"] = j
    json.dump(rec, open(_job_file(d), "w"), indent=1)
    print(json.dumps(j, indent=1))


def main():
    ap = argparse.ArgumentParser(prog="bd", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("templates")
    p.add_argument("--family")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_templates)
    p = sub.add_parser("show")
    p.add_argument("id")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("prompt")
    p.add_argument("spec")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_prompt)
    p = sub.add_parser("build")
    p.add_argument("spec")
    p.add_argument("--out", required=True)
    p.add_argument("--percent", type=int, default=100)
    p.add_argument("--no-render", action="store_true")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("tein-price")
    p.set_defaults(fn=cmd_tein_price)
    p = sub.add_parser("tein-send")
    p.add_argument("dir")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--image", action="append", help="a face or mood image (repeatable), in @image order")
    p.add_argument("--final", action="store_true", help="skip the draft (not recommended)")
    p.add_argument("--resolution", default="1080p")
    p.add_argument("--force", action="store_true", help="send even if the prompt gate found problems")
    p.set_defaults(fn=cmd_tein_send)
    p = sub.add_parser("tein-status")
    p.add_argument("dir")
    p.add_argument("--wait", action="store_true")
    p.set_defaults(fn=cmd_tein_status)
    p = sub.add_parser("tein-download")
    p.add_argument("dir")
    p.set_defaults(fn=cmd_tein_download)
    p = sub.add_parser("tein-finalize")
    p.add_argument("dir")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--resolution", default="1080p", choices=("1080p", "4k"))
    p.set_defaults(fn=cmd_tein_finalize)
    a = ap.parse_args(_argv())
    a.fn(a)


if __name__ == "__main__":
    main()
