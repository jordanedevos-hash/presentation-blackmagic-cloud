"""Export a shot as an AI-video reference package.

For each shot camera: a grey-box reference video (MP4), first/last frame PNGs,
a prompt text file describing the camera move, and per-frame camera data JSON.
"""

import json
import math
import os
import tempfile

import bpy

from . import moves as M
from . import rig
from .stage import apply_look

ASPECT_NAMES = {"16_9": "16:9", "9_16": "9:16", "1_1": "1:1", "21_9": "21:9", "4_3": "4:3"}


def output_dir(scene) -> str:
    raw = scene.bd_settings.output_dir or "//bd_export/"
    path = bpy.path.abspath(raw)
    if raw.startswith("//") and not bpy.data.filepath:
        path = os.path.join(tempfile.gettempdir(), "bd_export")
    os.makedirs(path, exist_ok=True)
    return path


def shot_duration(scene) -> float:
    return (scene.frame_end - scene.frame_start + 1) / (scene.render.fps / scene.render.fps_base)


def build_prompt(scene, cam) -> str:
    s = scene.bd_settings
    move = M.BY_ID.get(cam.get("bd_move", ""), None)
    parts = []
    if s.scene_description.strip():
        parts.append(s.scene_description.strip().rstrip(".") + ".")
    if move is not None:
        parts.append("Camera: " + move.prompt + ".")
    if cam.get("bd_shake", 0) and float(cam["bd_shake"]) > 0.05:
        parts.append("Handheld camera feel.")
    parts.append(f"Lens {cam.get('bd_lens', f'{cam.data.lens:.0f}mm')}.")
    parts.append(f"{shot_duration(scene):.0f} seconds, {ASPECT_NAMES.get(s.aspect, '')} aspect ratio, "
                 "single continuous shot.")
    if s.style.strip():
        parts.append(s.style.strip().rstrip(".") + ".")
    parts.append("Follow the camera motion and the spatial layout of the reference video exactly.")
    return " ".join(parts)


def camera_track(scene, cam):
    cur = scene.frame_current
    frames = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        mw = cam.matrix_world
        loc = mw.translation
        q = mw.to_quaternion()
        fov = 2 * math.atan(cam.data.sensor_width / (2 * cam.data.lens))
        frames.append({
            "frame": f,
            "position": [round(v, 5) for v in loc],
            "rotation_quaternion_wxyz": [round(v, 6) for v in q],
            "lens_mm": round(cam.data.lens, 3),
            "horizontal_fov_deg": round(math.degrees(fov), 4),
        })
    scene.frame_set(cur)
    return {
        "shot": cam.name,
        "move": cam.get("bd_move", ""),
        "fps": scene.render.fps / scene.render.fps_base,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "sensor_width_mm": cam.data.sensor_width,
        "coordinate_system": "Blender: Z up, -Y forward, meters",
        "frames": frames,
    }


class _RenderState:
    """Save / restore the render settings we touch."""

    KEYS = ("engine", "filepath", "resolution_percentage", "use_file_extension")

    def __init__(self, scene):
        self.scene = scene

    def __enter__(self):
        r = self.scene.render
        im = r.image_settings
        self.saved = {k: getattr(r, k) for k in self.KEYS}
        self.media = getattr(im, "media_type", None)
        self.fmt = im.file_format
        self.ffmt = (r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor)
        self.camera = self.scene.camera
        self.frame = self.scene.frame_current
        sh = self.scene.display.shading
        self.shading = (sh.light, sh.color_type, tuple(sh.single_color), sh.show_object_outline,
                        sh.show_cavity, sh.show_shadows)
        return self

    def __exit__(self, *exc):
        r = self.scene.render
        im = r.image_settings
        for k, v in self.saved.items():
            setattr(r, k, v)
        if self.media is not None:
            im.media_type = self.media
        im.file_format = self.fmt
        r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = self.ffmt
        self.scene.camera = self.camera
        self.scene.frame_set(self.frame)
        sh = self.scene.display.shading
        (sh.light, sh.color_type, sh.single_color, sh.show_object_outline,
         sh.show_cavity, sh.show_shadows) = self.shading
        return False


def set_video(scene):
    im = scene.render.image_settings
    if hasattr(im, "media_type"):  # Blender 5.0+
        im.media_type = "VIDEO"
    im.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"


def set_png(scene):
    im = scene.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "IMAGE"
    im.file_format = "PNG"


def export_shot(scene, cam, folder, video=True, frames=True, prompt=True, track=True, look=None):
    """Render and write the package for one shot. Returns written file paths."""
    s = scene.bd_settings
    written = []
    shot_dir = os.path.join(folder, cam.name)
    os.makedirs(shot_dir, exist_ok=True)
    with _RenderState(scene):
        scene.camera = cam
        apply_look(scene, look or s.look)
        scene.render.resolution_percentage = s.resolution_percent
        scene.render.use_file_extension = True
        if video:
            set_video(scene)
            scene.render.filepath = os.path.join(shot_dir, f"{cam.name}_reference_")
            bpy.ops.render.render(animation=True, scene=scene.name)
            for fn in os.listdir(shot_dir):
                if fn.startswith(f"{cam.name}_reference_") and fn.endswith(".mp4"):
                    final = os.path.join(shot_dir, f"{cam.name}_reference.mp4")
                    os.replace(os.path.join(shot_dir, fn), final)
                    written.append(final)
        if frames:
            set_png(scene)
            for label, f in (("first", scene.frame_start), ("last", scene.frame_end)):
                scene.frame_set(f)
                path = os.path.join(shot_dir, f"{cam.name}_{label}_frame.png")
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True, scene=scene.name)
                written.append(path)
    if prompt:
        path = os.path.join(shot_dir, f"{cam.name}_prompt.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(build_prompt(scene, cam) + "\n")
        written.append(path)
    if track:
        path = os.path.join(shot_dir, f"{cam.name}_camera.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(camera_track(scene, cam), fh, indent=1)
        written.append(path)
    return written


class BD_OT_export_shots(bpy.types.Operator):
    bl_idname = "bd.export_shots"
    bl_label = "Exporter pour l'IA"
    bl_description = ("Rend la vidéo de référence grey-box, les images de début/fin, le prompt et "
                      "les données caméra de chaque plan")

    which: bpy.props.EnumProperty(items=[("ACTIVE", "Plan actif", ""), ("ALL", "Tous les plans", "")])

    def execute(self, context):
        scene = context.scene
        s = scene.bd_settings
        cams = rig.shot_cameras(scene) if self.which == "ALL" else (
            [scene.camera] if scene.camera else [])
        if not cams:
            self.report({"ERROR"}, "Aucun plan à exporter : crée d'abord un mouvement caméra")
            return {"CANCELLED"}
        folder = output_dir(scene)
        total = []
        for cam in cams:
            total += export_shot(scene, cam, folder, s.export_video, s.export_frames,
                                 s.export_prompt, s.export_camera)
        self.report({"INFO"}, f"{len(cams)} plan(s) exporté(s) dans {folder} ({len(total)} fichiers)")
        return {"FINISHED"}


class BD_OT_copy_prompt(bpy.types.Operator):
    bl_idname = "bd.copy_prompt"
    bl_label = "Copier le prompt"
    bl_description = "Copie le prompt du plan actif dans le presse-papier"

    def execute(self, context):
        cam = context.scene.camera
        if cam is None:
            return {"CANCELLED"}
        text = build_prompt(context.scene, cam)
        context.window_manager.clipboard = text
        self.report({"INFO"}, "Prompt copié")
        return {"FINISHED"}


class BD_OT_open_export(bpy.types.Operator):
    bl_idname = "bd.open_export"
    bl_label = "Ouvrir le dossier d'export"

    def execute(self, context):
        bpy.ops.wm.path_open(filepath=output_dir(context.scene))
        return {"FINISHED"}


CLASSES = (BD_OT_export_shots, BD_OT_copy_prompt, BD_OT_open_export)
