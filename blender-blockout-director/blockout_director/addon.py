"""Blender UI: sidebar panels and operators (3D Viewport > N > Blockout)."""

from __future__ import annotations

import json
import os
import tempfile

import bpy

from .engine.film import Film
from .engine.templates import FAMILIES, all_templates, get
from .prompt import build_prompt, check_prompt
from .blender.build import COLL_SHOTS, Placement, build_film
from .blender.sets import KITS

_ENUM_CACHE = {}


def _template_items(self, context):
    fam = self.family
    items = [(t.id, f"{t.id.split('-')[0]} · {t.name_fr}", t.says_fr) for t in all_templates() if t.family == fam]
    _ENUM_CACHE[fam] = items or [("NONE", "—", "")]
    return _ENUM_CACHE[fam]


def _set_items(self, context):
    items = [("TEMPLATE", "Décor du modèle", "Le décor prévu par le modèle")]
    items += [(k, v[0], "") for k, v in KITS.items()]
    _ENUM_CACHE["sets"] = items
    return items


class BD_Settings(bpy.types.PropertyGroup):
    family: bpy.props.EnumProperty(name="Famille", items=[(k, v, "") for k, v in FAMILIES.items()])
    template: bpy.props.EnumProperty(name="Modèle", items=_template_items)
    aspect: bpy.props.EnumProperty(name="Format", items=[
        ("16:9", "16:9", ""), ("21:9", "21:9 cinémascope", ""), ("9:16", "9:16 vertical", ""),
        ("1:1", "1:1", ""), ("4:3", "4:3", "")], default="16:9")
    fps: bpy.props.IntProperty(name="Images/s", default=24, min=12, max=60)
    set_override: bpy.props.EnumProperty(name="Décor", items=_set_items)
    seed: bpy.props.IntProperty(name="Graine du décor", default=7)
    at_cursor: bpy.props.BoolProperty(name="Au curseur 3D", default=False,
                                      description="Place le plan au curseur 3D, orienté comme lui")
    # prompt (English recommended: it goes to Seedance)
    person1: bpy.props.StringProperty(name="Perso 1", description="Who the red capsule is (English)")
    wardrobe1: bpy.props.StringProperty(name="Tenue 1")
    person2: bpy.props.StringProperty(name="Perso 2", description="Who the yellow capsule is (English)")
    wardrobe2: bpy.props.StringProperty(name="Tenue 2")
    props_real: bpy.props.StringProperty(name="Objets", description="What the coloured props really are")
    place: bpy.props.StringProperty(name="Lieu", description="The real place, in materials, colours and light")
    set_real: bpy.props.StringProperty(name="Décor réel", description="What the grey set pieces really are")
    performance: bpy.props.StringProperty(name="Jeu", description="What the person does and feels (no timestamps)")
    sound: bpy.props.StringProperty(name="Son")
    mood: bpy.props.StringProperty(name="Ambiance")
    face_image: bpy.props.StringProperty(name="Photo visage", subtype="FILE_PATH")
    # export / Tein
    output_dir: bpy.props.StringProperty(name="Dossier", subtype="DIR_PATH", default="//bd_shots/")
    percent: bpy.props.IntProperty(name="Résolution %", default=100, min=25, max=100, subtype="PERCENTAGE")
    job_id: bpy.props.StringProperty(name="Job Tein")
    job_status: bpy.props.StringProperty(name="Statut")


def _spec_of(scene) -> dict:
    try:
        return json.loads(scene.get("bd_spec", "{}"))
    except ValueError:
        return {}


def _prompt_info(s) -> dict:
    chars = {}
    for cid, who, wear in (("ALEX", s.person1, s.wardrobe1), ("SAM", s.person2, s.wardrobe2)):
        if who or wear:
            chars[cid] = {"description": who, "wardrobe": wear}
    if s.face_image and "ALEX" in chars:
        chars["ALEX"]["face_image"] = True
    info = {"characters": chars, "place": s.place, "set_real": s.set_real, "performance": s.performance,
            "sound": s.sound, "mood": s.mood}
    if s.props_real:
        info["props_real"] = s.props_real
    return {k: v for k, v in info.items() if v}


def _film_from_scene(scene):
    spec = _spec_of(scene)
    if not spec:
        return None
    return Film.from_spec(spec)


def _out_dir(scene):
    s = scene.bd_settings
    raw = s.output_dir or "//bd_shots/"
    path = bpy.path.abspath(raw)
    if raw.startswith("//") and not bpy.data.filepath:
        path = os.path.join(tempfile.gettempdir(), "bd_shots")
    name = bpy.path.clean_name(scene.name)
    path = os.path.join(path, name)
    os.makedirs(path, exist_ok=True)
    return path


# ------------------------------------------------------------------ operators

def _build(context, spec, report):
    scene = context.scene
    s = scene.bd_settings
    film = Film.from_spec(spec)
    place = None
    if s.at_cursor:
        cur = scene.cursor
        place = Placement(cur.location.copy(), cur.rotation_euler.z)
    build_film(film, scene, place, seed=s.seed)
    scene["bd_spec"] = json.dumps(spec)
    report({"INFO"}, f"{film.title}: {len(film.shots)} plan(s), {film.duration:.1f} s")
    return film


class BD_OT_build_template(bpy.types.Operator):
    bl_idname = "bd.build_template"
    bl_label = "Créer ce plan"
    bl_description = "Construit le décor, les capsules et les caméras du modèle choisi dans la scène active"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.bd_settings
        if s.template == "NONE":
            return {"CANCELLED"}
        spec = {"template": s.template, "aspect": s.aspect, "fps": s.fps}
        if s.set_override != "TEMPLATE":
            spec["set"] = {"kit": s.set_override, "seed": s.seed}
        _build(context, spec, self.report)
        _look_through(context)
        return {"FINISHED"}


class BD_OT_build_spec(bpy.types.Operator):
    bl_idname = "bd.build_spec"
    bl_label = "Ouvrir un projet JSON"
    bl_description = "Construit un plan décrit en JSON (le format qu'écrit Claude Code, voir docs/SPEC.md)"
    bl_options = {"REGISTER", "UNDO"}

    filepath: bpy.props.StringProperty(subtype="FILE_PATH")
    filter_glob: bpy.props.StringProperty(default="*.json", options={"HIDDEN"})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        with open(self.filepath, encoding="utf-8") as fh:
            spec = json.load(fh)
        try:
            _build(context, spec, self.report)
        except (KeyError, ValueError) as e:
            self.report({"ERROR"}, f"Spec invalide : {e}")
            return {"CANCELLED"}
        _look_through(context)
        return {"FINISHED"}


def _look_through(context):
    area = context.area
    if area and area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"


class BD_OT_goto_shot(bpy.types.Operator):
    bl_idname = "bd.goto_shot"
    bl_label = "Voir le plan"
    bl_options = {"INTERNAL"}

    camera: bpy.props.StringProperty()

    def execute(self, context):
        cam = bpy.data.objects.get(self.camera)
        if cam is None:
            return {"CANCELLED"}
        info = json.loads(cam.get("bd_shot", "{}"))
        sc = context.scene
        sc.frame_set(int(round(info.get("start", 0) * sc.render.fps)) + 1)
        sc.camera = cam
        _look_through(context)
        return {"FINISHED"}


class BD_OT_prompt(bpy.types.Operator):
    bl_idname = "bd.prompt"
    bl_label = "Générer le prompt"
    bl_description = "Écrit le prompt Seedance (6 blocs) dans le texte 'BD_prompt' et le copie"

    def execute(self, context):
        scene = context.scene
        spec = _spec_of(scene)
        if not spec:
            self.report({"ERROR"}, "Crée d'abord un plan")
            return {"CANCELLED"}
        spec["prompt"] = dict(spec.get("prompt", {}), **_prompt_info(scene.bd_settings))
        film = Film.from_spec(spec)
        text = build_prompt(film)
        issues = check_prompt(text, film, 1 if scene.bd_settings.face_image else 0)
        tb = bpy.data.texts.get("BD_prompt") or bpy.data.texts.new("BD_prompt")
        tb.from_string(text)
        context.window_manager.clipboard = text
        scene["bd_prompt_issues"] = json.dumps(issues)
        if issues:
            self.report({"WARNING"}, "Prompt copié, à corriger : " + " | ".join(issues))
        else:
            self.report({"INFO"}, f"Prompt copié ({len(text.split())} mots), contrôle OK")
        return {"FINISHED"}


class BD_OT_export(bpy.types.Operator):
    bl_idname = "bd.export"
    bl_label = "Exporter la référence"
    bl_description = "Rend reference.mp4 (capsules), les images de début/fin, prompt.txt et camera.json"

    def execute(self, context):
        from .blender.render import export_package
        scene = context.scene
        bpy.ops.bd.prompt()
        tb = bpy.data.texts.get("BD_prompt")
        folder = _out_dir(scene)
        files = export_package(scene, folder, tb.as_string() if tb else None, scene.bd_settings.percent)
        spec = _spec_of(scene)
        film = _film_from_scene(scene)
        rep = {"title": film.title if film else scene.name, "duration_s": film.duration if film else None,
               "aspect": film.aspect if film else "16:9", "fps": scene.render.fps,
               "prompt_issues": json.loads(scene.get("bd_prompt_issues", "[]")), "files": files}
        with open(os.path.join(folder, "report.json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
        with open(os.path.join(folder, "spec.json"), "w", encoding="utf-8") as fh:
            json.dump(spec, fh, ensure_ascii=False, indent=1)
        self.report({"INFO"}, f"Exporté dans {folder}")
        return {"FINISHED"}


class BD_OT_open_folder(bpy.types.Operator):
    bl_idname = "bd.open_folder"
    bl_label = "Ouvrir le dossier"

    def execute(self, context):
        bpy.ops.wm.path_open(filepath=_out_dir(context.scene))
        return {"FINISHED"}


class BD_OT_tein_send(bpy.types.Operator):
    bl_idname = "bd.tein_send"
    bl_label = "Envoyer à Seedance (brouillon)"
    bl_description = ("Envoie reference.mp4 et le prompt à Seedance 2.5 via Tein, en brouillon 480p. "
                      "Coûte des crédits. Nécessite la variable d'environnement TEIN_API_KEY")

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self, event, title="Envoyer à Seedance ?",
            message="Brouillon 480p via Tein : cela consomme des crédits.", confirm_text="Envoyer")

    def execute(self, context):
        from . import tein
        if not getattr(bpy.app, "online_access", True):
            self.report({"ERROR"}, "Accès en ligne désactivé : Préférences > Système > Allow Online Access")
            return {"CANCELLED"}
        scene = context.scene
        s = scene.bd_settings
        folder = _out_dir(scene)
        rep_p = os.path.join(folder, "report.json")
        if not os.path.isfile(rep_p):
            self.report({"ERROR"}, "Exporte d'abord la référence")
            return {"CANCELLED"}
        rep = json.load(open(rep_p, encoding="utf-8"))
        if rep.get("prompt_issues"):
            self.report({"ERROR"}, "Le contrôle du prompt a trouvé des problèmes : corrige-les d'abord")
            return {"CANCELLED"}
        try:
            prompt = open(os.path.join(folder, "prompt.txt"), encoding="utf-8").read()
            vid = tein.upload(os.path.join(folder, "reference.mp4"))
            imgs = [tein.upload(bpy.path.abspath(s.face_image))] if s.face_image else []
            dur = max(4, min(30, round(rep.get("duration_s") or 5)))
            body = tein.build_request(prompt, [vid], imgs, dur, rep.get("aspect", "16:9"), draft=True)
            job = tein.generate(body)
        except tein.TeinError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        s.job_id, s.job_status = job.get("id", ""), job.get("status", "")
        json.dump({"job": job, "request": {k: v for k, v in body.items() if k != "prompt"}},
                  open(os.path.join(folder, "tein_job.json"), "w"), indent=1)
        self.report({"INFO"}, f"Job {s.job_id} : {s.job_status}")
        return {"FINISHED"}


class BD_OT_tein_check(bpy.types.Operator):
    bl_idname = "bd.tein_check"
    bl_label = "Vérifier / télécharger"
    bl_description = "Vérifie le job Tein ; s'il est terminé, télécharge la vidéo dans le dossier du plan"

    def execute(self, context):
        from . import tein
        s = context.scene.bd_settings
        if not s.job_id:
            return {"CANCELLED"}
        try:
            j = tein.job(s.job_id)
            s.job_status = j.get("status", "?")
            if j.get("status") == "succeeded":
                folder = _out_dir(context.scene)
                for i, item in enumerate(j.get("data", [])):
                    p = tein.download(item["url"], os.path.join(folder, f"seedance_{s.job_id}_{i}.mp4"))
                    self.report({"INFO"}, f"Téléchargé : {p}")
            else:
                self.report({"INFO"}, f"Statut : {s.job_status}")
        except tein.TeinError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


# ------------------------------------------------------------------ panels

class _Base:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Blockout"


class BD_PT_library(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_library"
    bl_label = "1 · Modèles de plans"

    def draw(self, context):
        s = context.scene.bd_settings
        lay = self.layout
        lay.prop(s, "family", text="")
        lay.prop(s, "template", text="")
        if s.template and s.template != "NONE":
            try:
                t = get(s.template)
                box = lay.box()
                col = box.column(align=True)
                for line in _wrap(t.says_fr, 42):
                    col.label(text=line)
                col.separator()
                for line in _wrap(t.numbers, 46):
                    col.label(text=line, icon="BLANK1")
            except KeyError:
                pass
        row = lay.row(align=True)
        row.prop(s, "aspect", text="")
        row.prop(s, "fps")
        lay.prop(s, "set_override")
        lay.prop(s, "at_cursor")
        r = lay.row()
        r.scale_y = 1.4
        r.operator("bd.build_template", icon="CAMERA_DATA")
        lay.operator("bd.build_spec", icon="FILE_SCRIPT")


class BD_PT_shots(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_shots"
    bl_label = "2 · Plans"

    def draw(self, context):
        lay = self.layout
        col = bpy.data.collections.get(COLL_SHOTS)
        cams = sorted([o for o in col.objects if o.type == "CAMERA"], key=lambda o: o.name) if col else []
        if not cams:
            lay.label(text="Aucun plan : crée-en un ci-dessus.")
            return
        for c in cams:
            active = context.scene.camera == c
            op = lay.operator("bd.goto_shot", text=c.name, icon="RADIOBUT_ON" if active else "RADIOBUT_OFF",
                              depress=active)
            op.camera = c.name


class BD_PT_prompt(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_prompt"
    bl_label = "3 · Prompt Seedance"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        s = context.scene.bd_settings
        lay = self.layout
        lay.label(text="En anglais : le texte part tel quel à Seedance.", icon="INFO")
        for p in ("person1", "wardrobe1", "person2", "wardrobe2", "props_real", "place", "set_real",
                  "performance", "sound", "mood", "face_image"):
            lay.prop(s, p)
        lay.operator("bd.prompt", icon="COPYDOWN")
        issues = json.loads(context.scene.get("bd_prompt_issues", "[]"))
        for i in issues:
            lay.label(text=i[:70], icon="ERROR")


class BD_PT_export(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_export"
    bl_label = "4 · Export & Seedance"

    def draw(self, context):
        s = context.scene.bd_settings
        lay = self.layout
        lay.prop(s, "output_dir", text="")
        lay.prop(s, "percent")
        r = lay.row()
        r.scale_y = 1.3
        r.operator("bd.export", icon="RENDER_ANIMATION")
        lay.operator("bd.open_folder", icon="FILE_FOLDER")
        lay.separator()
        box = lay.box()
        box.label(text="Seedance 2.5 via Tein (payant)", icon="FUND")
        box.label(text="Clé : variable TEIN_API_KEY")
        box.operator("bd.tein_send", icon="EXPORT")
        if s.job_id:
            box.label(text=f"Job {s.job_id} : {s.job_status}")
            box.operator("bd.tein_check", icon="FILE_REFRESH")


def _wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines


CLASSES = (BD_Settings, BD_OT_build_template, BD_OT_build_spec, BD_OT_goto_shot, BD_OT_prompt, BD_OT_export,
           BD_OT_open_folder, BD_OT_tein_send, BD_OT_tein_check, BD_PT_library, BD_PT_shots, BD_PT_prompt,
           BD_PT_export)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.bd_settings = bpy.props.PointerProperty(type=BD_Settings)


def unregister():
    del bpy.types.Scene.bd_settings
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
