"""Sidebar panels: 3D Viewport > N panel > Blockout."""

import bpy

from . import moves as M
from . import rig
from .stage import KITS, PROPS


class _Base:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Blockout"


class BD_PT_stage(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_stage"
    bl_label = "1 · Scène"

    def draw(self, context):
        s = context.scene.bd_settings
        lay = self.layout
        lay.use_property_split = True
        lay.use_property_decorate = False
        lay.prop(s, "aspect")
        row = lay.row(align=True)
        row.prop(s, "duration")
        row.prop(s, "fps", text="")
        lay.prop(s, "look")
        row = lay.row(align=True)
        row.operator("bd.setup_stage", icon="SCENE_DATA")
        row.operator("bd.viewport_look", text="", icon="SHADING_SOLID")


class BD_PT_set(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_set"
    bl_label = "2 · Décor & acteurs"

    def draw(self, context):
        lay = self.layout
        lay.label(text="Décors (au curseur 3D)", icon="MOD_BUILD")
        grid = lay.grid_flow(columns=2, align=True, even_columns=True)
        for key, (label, _fn) in KITS.items():
            grid.operator("bd.add_set", text=label).kind = key
        lay.separator()
        lay.label(text="Acteurs & accessoires", icon="OUTLINER_OB_ARMATURE")
        row = lay.row(align=True)
        row.operator("bd.add_mannequin", text="Mannequin", icon="USER")
        op = row.operator("bd.add_mannequin", text="Bras levés")
        op.pose = "ARMS_UP"
        grid = lay.grid_flow(columns=3, align=True, even_columns=True)
        for key, label, _d in PROPS:
            grid.operator("bd.add_prop", text=label).kind = key
        lay.operator("bd.animate_subject", icon="ANIM")


class BD_PT_camera(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_camera"
    bl_label = "3 · Mouvements caméra"

    def draw(self, context):
        s = context.scene.bd_settings
        lay = self.layout
        lay.prop(s, "subject", icon="PIVOT_CURSOR")
        lay.label(text="Sélectionne un sujet puis choisis un mouvement :")
        grid = lay.grid_flow(columns=2, align=True, even_columns=True)
        for m in M.MOVES:
            op = grid.operator("bd.camera_move", text=m.label, icon=m.icon)
            op.move = m.id
            op.replace_camera = ""
            op.use_preset = True
            op.azimuth = 0.0
            op.intensity = 1.0
            op.shake = 0.0
            op.ease = "IN_OUT"
        box = lay.box()
        box.label(text="Réglages fins : panneau en bas à gauche", icon="INFO")
        box.label(text="(ou F9) juste après la création du plan.")


class BD_PT_shots(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_shots"
    bl_label = "4 · Plans"

    def draw(self, context):
        scene = context.scene
        lay = self.layout
        cams = rig.shot_cameras(scene)
        if not cams:
            lay.label(text="Aucun plan pour l'instant.")
            return
        col = lay.column(align=True)
        for cam in cams:
            row = col.row(align=True)
            active = scene.camera == cam
            op = row.operator("bd.set_active_shot", text=cam.name,
                              icon="RADIOBUT_ON" if active else "RADIOBUT_OFF", depress=active)
            op.camera = cam.name
            op.look_through = False
            op = row.operator("bd.set_active_shot", text="", icon="HIDE_OFF")
            op.camera = cam.name
            op.look_through = True
            row.operator("bd.edit_shot", text="", icon="PREFERENCES").camera = cam.name
            row.operator("bd.delete_shot", text="", icon="X").camera = cam.name
        if scene.camera is not None and "bd_lens" in scene.camera:
            lay.label(text=f"Focale : {scene.camera['bd_lens']}", icon="CAMERA_DATA")
        lay.operator("bd.show_paths", icon="CURVE_PATH")


class BD_PT_export(_Base, bpy.types.Panel):
    bl_idname = "BD_PT_export"
    bl_label = "5 · Export vers l'IA vidéo"

    def draw(self, context):
        s = context.scene.bd_settings
        lay = self.layout
        lay.label(text="Description du plan (anglais conseillé) :")
        lay.prop(s, "scene_description", text="")
        lay.prop(s, "style")
        lay.operator("bd.copy_prompt", icon="COPYDOWN")
        lay.separator()
        col = lay.column(heading="Inclure")
        col.prop(s, "export_video")
        col.prop(s, "export_frames")
        col.prop(s, "export_prompt")
        col.prop(s, "export_camera")
        lay.prop(s, "resolution_percent")
        lay.prop(s, "output_dir", text="")
        row = lay.row(align=True)
        row.scale_y = 1.4
        row.operator("bd.export_shots", text="Plan actif", icon="RENDER_ANIMATION").which = "ACTIVE"
        row.operator("bd.export_shots", text="Tous les plans", icon="SEQUENCE").which = "ALL"
        lay.operator("bd.open_export", icon="FILE_FOLDER")


CLASSES = (BD_PT_stage, BD_PT_set, BD_PT_camera, BD_PT_shots, BD_PT_export)
