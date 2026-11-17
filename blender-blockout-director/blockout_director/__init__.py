"""Blockout Director — previs blockout for AI video (Seedance, etc.) in Blender.

Sidebar (N) > "Blockout" tab in the 3D Viewport.
"""

bl_info = {
    "name": "Blockout Director",
    "author": "Blockout Director contributors",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Blockout",
    "description": "Grey-box sets, mannequins, cinematic camera moves and AI-video reference export",
    "category": "Camera",
}

import bpy

from . import camera, export, rig, stage, ui
from . import moves as M


def _on_aspect(self, context):
    w, h = stage.ASPECTS[self.aspect]
    context.scene.render.resolution_x = w
    context.scene.render.resolution_y = h


def _on_duration(self, context):
    sc = context.scene
    sc.render.fps = self.fps
    sc.frame_end = sc.frame_start + max(1, round(self.duration * self.fps)) - 1


class BD_Settings(bpy.types.PropertyGroup):
    aspect: bpy.props.EnumProperty(name="Format", update=_on_aspect, items=[
        ("16_9", "16:9 (paysage)", ""), ("9_16", "9:16 (vertical)", ""), ("1_1", "1:1", ""),
        ("21_9", "21:9 (cinémascope)", ""), ("4_3", "4:3", "")])
    fps: bpy.props.IntProperty(name="Images/s", default=24, min=1, max=120, update=_on_duration)
    duration: bpy.props.FloatProperty(name="Durée (s)", default=5.0, min=0.5, max=60.0,
                                      update=_on_duration)
    look: bpy.props.EnumProperty(name="Rendu", items=[
        ("CLAY", "Argile (gris)", "Tout en gris neutre, ombres et cavités"),
        ("COLOR", "Couleurs par rôle", "Acteurs, décors et accessoires en couleurs distinctes"),
        ("RANDOM", "Couleur par objet", "Chaque objet une couleur unie (type segmentation)")])
    subject: bpy.props.PointerProperty(name="Sujet", type=bpy.types.Object,
                                       description="Objet visé par les mouvements caméra (vide = curseur 3D)")
    scene_description: bpy.props.StringProperty(
        name="Description", description="Ce qui se passe dans le plan (en anglais pour le prompt)",
        default="")
    style: bpy.props.StringProperty(name="Style", default="cinematic, photorealistic, 35mm film look")
    output_dir: bpy.props.StringProperty(name="Dossier", subtype="DIR_PATH", default="//bd_export/")
    resolution_percent: bpy.props.IntProperty(name="Résolution %", default=50, min=10, max=100,
                                              subtype="PERCENTAGE")
    export_video: bpy.props.BoolProperty(name="Vidéo de référence", default=True)
    export_frames: bpy.props.BoolProperty(name="Image début / fin", default=True)
    export_prompt: bpy.props.BoolProperty(name="Prompt", default=True)
    export_camera: bpy.props.BoolProperty(name="Données caméra (JSON)", default=True)


CLASSES = (BD_Settings,) + stage.CLASSES + camera.CLASSES + export.CLASSES + ui.CLASSES


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.bd_settings = bpy.props.PointerProperty(type=BD_Settings)


def unregister():
    del bpy.types.Scene.bd_settings
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
