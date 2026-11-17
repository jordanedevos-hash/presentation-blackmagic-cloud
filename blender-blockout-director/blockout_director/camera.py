"""Operators that create / edit / manage shot cameras."""

import math

import bpy
from mathutils import Vector

from . import moves as M
from . import rig

EASE_ITEMS = [
    ("IN_OUT", "Douce (in/out)", "Accélère puis ralentit"),
    ("LINEAR", "Linéaire", "Vitesse constante"),
    ("IN", "Accélération", "Démarre lentement, finit vite"),
    ("OUT", "Décélération", "Démarre vite, finit lentement"),
    ("SNAP", "Snap", "Très lent, rapide au milieu, très lent"),
]


def target_point(scene, obj):
    """Ground position + aim height of the subject (object or 3D cursor)."""
    if obj is None:
        return scene.cursor.location.copy(), 1.5
    if "bd_aim_height" in obj:
        return obj.matrix_world.translation.copy(), float(obj["bd_aim_height"])
    # Generic object: aim at 80% of its bounding-box height.
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    zmin = min(c.z for c in corners)
    zmax = max(c.z for c in corners)
    base = obj.matrix_world.translation.copy()
    base.z = zmin
    return base, max(0.2, (zmax - zmin) * 0.8)


class BD_OT_camera_move(bpy.types.Operator):
    bl_idname = "bd.camera_move"
    bl_label = "Mouvement caméra"
    bl_description = ("Crée un plan (caméra animée) visant l'objet actif ou le curseur 3D. "
                      "Ajuste ensuite les réglages dans le panneau « Ajuster la dernière opération » (F9)")
    bl_options = {"REGISTER", "UNDO"}

    move: bpy.props.EnumProperty(name="Mouvement",
                                 items=[(m.id, m.label, m.prompt, m.icon, i) for i, m in enumerate(M.MOVES)])
    target_name: bpy.props.StringProperty(name="Sujet", description="Vide = curseur 3D")
    replace_camera: bpy.props.StringProperty(name="Caméra à remplacer", options={"HIDDEN"})
    use_preset: bpy.props.BoolProperty(name="Réglages du preset", default=True,
                                       description="Utiliser distance/hauteur/focale/angle recommandés")
    distance: bpy.props.FloatProperty(name="Distance", default=6.0, min=0.2, unit="LENGTH")
    height: bpy.props.FloatProperty(name="Hauteur caméra", default=1.6, unit="LENGTH")
    lens: bpy.props.FloatProperty(name="Focale (mm)", default=35.0, min=4.0, max=600.0)
    sweep: bpy.props.FloatProperty(name="Amplitude (°)", default=90.0, min=-1080, max=1080)
    azimuth: bpy.props.FloatProperty(name="Angle de départ (°)", default=0.0, min=-360, max=360,
                                     description="0 = face au sujet, 90 = côté droit, 180 = dos")
    intensity: bpy.props.FloatProperty(name="Intensité", default=1.0, min=0.1, max=4.0)
    ease: bpy.props.EnumProperty(name="Courbe de vitesse", items=EASE_ITEMS)
    shake: bpy.props.FloatProperty(name="Caméra épaule", default=0.0, min=0.0, max=3.0,
                                   description="Tremblement façon caméra à la main")

    def invoke(self, context, event):
        obj = context.active_object
        if not self.replace_camera:
            s = context.scene.bd_settings
            if obj and obj.type != "CAMERA" and obj.select_get() and not obj.name.startswith("BD_Set"):
                s.subject = obj  # remember the subject for the next shots
            self.target_name = s.subject.name if s.subject else ""
            return self.execute(context)
        return context.window_manager.invoke_props_dialog(self, width=360)

    def draw(self, context):
        lay = self.layout
        lay.use_property_split = True
        lay.prop(self, "move")
        lay.prop_search(self, "target_name", context.scene, "objects")
        lay.prop(self, "use_preset")
        col = lay.column()
        col.enabled = not self.use_preset
        col.prop(self, "distance")
        col.prop(self, "height")
        col.prop(self, "lens")
        col.prop(self, "sweep")
        lay.prop(self, "azimuth")
        lay.prop(self, "intensity")
        lay.prop(self, "ease")
        lay.prop(self, "shake")

    def execute(self, context):
        scene = context.scene
        move = M.BY_ID[self.move]
        if self.use_preset:
            # Show the preset values in the redo panel so they can be tweaked.
            self.distance, self.height, self.lens, self.sweep = (
                move.distance, move.height, move.lens, move.sweep_deg)

        subject = scene.objects.get(self.target_name) if self.target_name else None
        base, aim_h = target_point(scene, subject)
        fs, fe = scene.frame_start, scene.frame_end
        sampler = rig.subject_sampler(scene, subject, fs, fe)
        if sampler is not None:
            # Offset between the object's origin and its ground point, measured
            # at the current frame; the trajectory itself comes from the sampler.
            offset = base - subject.matrix_world.translation

            def subject_at(t, _s=sampler, _o=offset):
                return _s(t) + _o

            base = subject_at(0.0)
        else:
            subject_at = None

        ctx = M.MoveContext(
            target=base, aim_height=aim_h, distance=self.distance, height=self.height,
            lens=self.lens, azimuth=math.radians(self.azimuth), sweep=math.radians(self.sweep),
            intensity=self.intensity, subject_at=subject_at)

        cam_obj = bpy.data.objects.get(self.replace_camera) if self.replace_camera else None
        if cam_obj is None or cam_obj.type != "CAMERA":
            cam_data = bpy.data.cameras.new(move.label)
            cam_obj = bpy.data.objects.new(rig.next_shot_name(scene, move.id.title()), cam_data)
            rig.shots_collection(scene).objects.link(cam_obj)
        cam = cam_obj.data
        cam.sensor_width = 36.0
        cam.clip_start = 0.05
        cam.clip_end = 2000.0
        cam.dof.focus_object = subject
        cam.show_passepartout = True
        cam.passepartout_alpha = 0.85

        lmin, lmax, l0, l1 = rig.bake(scene, cam_obj, move, ctx, self.ease, self.shake, fs, fe)
        rig.store_params(cam_obj, {
            "move": self.move, "target_name": self.target_name, "use_preset": False,
            "distance": self.distance, "height": self.height, "lens": self.lens,
            "sweep": self.sweep, "azimuth": self.azimuth, "intensity": self.intensity,
            "ease": self.ease, "shake": self.shake,
        })
        cam_obj["bd_move"] = move.id
        cam_obj["bd_lens"] = f"{l0:.0f}mm" if abs(l1 - l0) < 0.5 else f"{l0:.0f}mm → {l1:.0f}mm"
        cam_obj["bd_shake"] = self.shake

        scene.camera = cam_obj
        for o in context.selected_objects:
            o.select_set(False)
        cam_obj.select_set(True)
        context.view_layer.objects.active = cam_obj
        scene.frame_set(scene.frame_current)
        return {"FINISHED"}


class BD_OT_edit_shot(bpy.types.Operator):
    bl_idname = "bd.edit_shot"
    bl_label = "Modifier le plan"
    bl_description = "Rouvre les réglages du mouvement de ce plan"
    bl_options = {"INTERNAL"}

    camera: bpy.props.StringProperty()

    def invoke(self, context, event):
        cam = bpy.data.objects.get(self.camera)
        if cam is None:
            return {"CANCELLED"}
        params = rig.load_params(cam)
        kwargs = {k: v for k, v in params.items()
                  if k in BD_OT_camera_move.__annotations__}
        kwargs["replace_camera"] = cam.name
        return bpy.ops.bd.camera_move("INVOKE_DEFAULT", **kwargs)


class BD_OT_set_active_shot(bpy.types.Operator):
    bl_idname = "bd.set_active_shot"
    bl_label = "Activer le plan"
    bl_description = "Définit cette caméra comme caméra active de la scène"
    bl_options = {"UNDO", "INTERNAL"}

    camera: bpy.props.StringProperty()
    look_through: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        cam = bpy.data.objects.get(self.camera)
        if cam is None:
            return {"CANCELLED"}
        context.scene.camera = cam
        if self.look_through and context.area and context.area.type == "VIEW_3D":
            context.space_data.region_3d.view_perspective = "CAMERA"
        return {"FINISHED"}


class BD_OT_delete_shot(bpy.types.Operator):
    bl_idname = "bd.delete_shot"
    bl_label = "Supprimer le plan"
    bl_options = {"UNDO", "INTERNAL"}

    camera: bpy.props.StringProperty()

    def execute(self, context):
        cam = bpy.data.objects.get(self.camera)
        if cam is None:
            return {"CANCELLED"}
        data = cam.data
        bpy.data.objects.remove(cam)
        if data and data.users == 0:
            bpy.data.cameras.remove(data)
        return {"FINISHED"}


class BD_OT_show_paths(bpy.types.Operator):
    bl_idname = "bd.show_paths"
    bl_label = "Afficher les trajectoires"
    bl_description = "Calcule la trajectoire (motion path) de toutes les caméras de plans"
    bl_options = {"UNDO"}

    def execute(self, context):
        scene = context.scene
        cams = rig.shot_cameras(scene)
        if not cams:
            return {"CANCELLED"}
        for o in context.selected_objects:
            o.select_set(False)
        for c in cams:
            c.select_set(True)
            c.animation_visualization.motion_path.type = "RANGE"
            c.animation_visualization.motion_path.frame_start = scene.frame_start
            c.animation_visualization.motion_path.frame_end = scene.frame_end
        context.view_layer.objects.active = cams[0]
        bpy.ops.object.paths_calculate(start_frame=scene.frame_start, end_frame=scene.frame_end)
        return {"FINISHED"}


CLASSES = (
    BD_OT_camera_move,
    BD_OT_edit_shot,
    BD_OT_set_active_shot,
    BD_OT_delete_shot,
    BD_OT_show_paths,
)
