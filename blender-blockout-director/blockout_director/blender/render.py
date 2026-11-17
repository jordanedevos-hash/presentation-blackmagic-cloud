"""Render the pill clip (the reference video for Seedance), stills and camera data."""

from __future__ import annotations

import json
import math
import os

import bpy

from .build import COLL_SHOTS


class _Saved:
    def __init__(self, scene):
        self.scene = scene

    def __enter__(self):
        r = self.scene.render
        im = r.image_settings
        self.v = dict(filepath=r.filepath, pct=r.resolution_percentage, ext=r.use_file_extension,
                      media=getattr(im, "media_type", None), fmt=im.file_format, frame=self.scene.frame_current,
                      ff=(r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor), cam=self.scene.camera)
        return self

    def __exit__(self, *exc):
        r = self.scene.render
        im = r.image_settings
        r.filepath, r.resolution_percentage, r.use_file_extension = self.v["filepath"], self.v["pct"], self.v["ext"]
        if self.v["media"] is not None:
            im.media_type = self.v["media"]
        im.file_format = self.v["fmt"]
        r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = self.v["ff"]
        self.scene.camera = self.v["cam"]
        self.scene.frame_set(self.v["frame"])
        return False


def _video(scene):
    im = scene.render.image_settings
    if hasattr(im, "media_type"):  # Blender 5.0+
        im.media_type = "VIDEO"
    im.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"  # keeps a 7 s clip well under Tein's ~6 MB upload body


def _png(scene):
    im = scene.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "IMAGE"
    im.file_format = "PNG"


def render_clip(scene, path_mp4: str, percent=100):
    """Render the whole film (the timeline markers cut between shot cameras) to one MP4."""
    os.makedirs(os.path.dirname(os.path.abspath(path_mp4)), exist_ok=True)
    stem = os.path.splitext(path_mp4)[0] + "_"
    with _Saved(scene):
        _video(scene)
        scene.render.resolution_percentage = percent
        scene.render.use_file_extension = True
        scene.render.filepath = stem
        bpy.ops.render.render(animation=True, scene=scene.name)
        folder = os.path.dirname(os.path.abspath(path_mp4))
        base = os.path.basename(stem)
        made = sorted((f for f in os.listdir(folder) if f.startswith(base) and f.endswith(".mp4")),
                      key=lambda f: os.path.getmtime(os.path.join(folder, f)))
        if not made:
            raise RuntimeError("the render produced no video")
        os.replace(os.path.join(folder, made[-1]), path_mp4)
    return path_mp4


def render_still(scene, frame: int, path_png: str, percent=100):
    os.makedirs(os.path.dirname(os.path.abspath(path_png)), exist_ok=True)
    with _Saved(scene):
        _png(scene)
        scene.render.resolution_percentage = percent
        scene.frame_set(frame)
        scene.render.filepath = path_png
        bpy.ops.render.render(write_still=True, scene=scene.name)
    return path_png


def camera_track(scene) -> dict:
    """Per-frame camera of the cut (the camera bound by markers at each frame), Blender world coordinates."""
    cur = scene.frame_current
    out = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        cam = scene.camera
        if cam is None:
            continue
        mw = cam.matrix_world
        q = mw.to_quaternion()
        lens = cam.data.lens
        out.append({"frame": f, "camera": cam.name, "position": [round(v, 4) for v in mw.translation],
                    "rotation_quaternion_wxyz": [round(v, 6) for v in q], "lens_mm": round(lens, 3),
                    "horizontal_fov_deg": round(math.degrees(2 * math.atan(18.0 / lens)), 3)})
    scene.frame_set(cur)
    return {"fps": scene.render.fps, "resolution": [scene.render.resolution_x, scene.render.resolution_y],
            "sensor_width_mm": 36.0, "coordinate_system": "Blender world: Z up, metres", "frames": out}


def shot_cameras(scene):
    col = bpy.data.collections.get(COLL_SHOTS)
    return sorted([o for o in col.objects if o.type == "CAMERA"], key=lambda o: o.name) if col else []


def export_package(scene, folder: str, prompt_text: str | None = None, percent=100, stills=True):
    """Write <folder>/reference.mp4, first/last frames, contact frames per shot, prompt.txt, camera.json."""
    os.makedirs(folder, exist_ok=True)
    files = {"video": render_clip(scene, os.path.join(folder, "reference.mp4"), percent)}
    if stills:
        files["first_frame"] = render_still(scene, scene.frame_start, os.path.join(folder, "first_frame.png"), percent)
        files["last_frame"] = render_still(scene, scene.frame_end, os.path.join(folder, "last_frame.png"), percent)
    if prompt_text:
        p = os.path.join(folder, "prompt.txt")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(prompt_text.strip() + "\n")
        files["prompt"] = p
    p = os.path.join(folder, "camera.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(camera_track(scene), fh, indent=1)
    files["camera"] = p
    return files
