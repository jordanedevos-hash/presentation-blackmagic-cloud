"""Stage setup, grey-box set kits, mannequins and simple subject animation."""

import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

STAGE_COLLECTION = "BD_Stage"

ASPECTS = {
    "16_9": (1920, 1080),
    "9_16": (1080, 1920),
    "1_1": (1080, 1080),
    "21_9": (2560, 1080),
    "4_3": (1440, 1080),
}

COLORS = {
    "floor": (0.55, 0.55, 0.55, 1.0),
    "set": (0.78, 0.78, 0.76, 1.0),
    "set_alt": (0.62, 0.66, 0.72, 1.0),
    "actor": (0.95, 0.45, 0.12, 1.0),
    "actor2": (0.20, 0.65, 0.95, 1.0),
    "prop": (0.35, 0.75, 0.40, 1.0),
    "car": (0.85, 0.20, 0.25, 1.0),
}


# --------------------------------------------------------------------------
# helpers


def stage_collection(scene):
    col = bpy.data.collections.get(STAGE_COLLECTION)
    if col is None:
        col = bpy.data.collections.new(STAGE_COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def add_box(bm, center, size, rot_z=0.0):
    m = Matrix.LocRotScale(Vector(center), Euler((0, 0, rot_z)), Vector(size))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_cyl(bm, center, radius, depth, segments=12, rot=(0, 0, 0)):
    m = Matrix.LocRotScale(Vector(center), Euler(rot), Vector((1, 1, 1)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                          radius2=radius, depth=depth, matrix=m)


def add_sphere(bm, center, radius):
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=radius,
                              matrix=Matrix.Translation(Vector(center)))


def mesh_object(context, name, bm, color, location=(0, 0, 0), collection=None):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = location
    obj.color = color
    (collection or stage_collection(context.scene)).objects.link(obj)
    return obj


def select_only(context, obj):
    for o in context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj


def apply_look(scene, look="CLAY"):
    """Workbench settings used both in render and as a viewport preset."""
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.show_shadows = True
    sh.shadow_intensity = 0.6
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_object_outline = look != "CLAY"
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.06, 0.06, 0.07)
    if look == "CLAY":
        sh.color_type = "SINGLE"
        sh.single_color = (0.8, 0.8, 0.8)
    elif look == "COLOR":
        sh.color_type = "OBJECT"
    else:  # RANDOM: every object a different flat color (segmentation-like)
        sh.color_type = "RANDOM"
    scene.display.render_aa = "8"


# --------------------------------------------------------------------------
# operators


class BD_OT_setup_stage(bpy.types.Operator):
    bl_idname = "bd.setup_stage"
    bl_label = "Préparer la scène"
    bl_description = "Format, cadence, durée, sol et rendu Workbench pour le blockout"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        s = scene.bd_settings
        w, h = ASPECTS[s.aspect]
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.resolution_percentage = 100
        scene.render.fps = s.fps
        scene.render.fps_base = 1.0
        scene.frame_start = 1
        scene.frame_end = max(2, round(s.duration * s.fps))
        scene.unit_settings.system = "METRIC"
        apply_look(scene, s.look)

        col = stage_collection(scene)
        if "BD_Floor" not in bpy.data.objects:
            bm = bmesh.new()
            bmesh.ops.create_grid(bm, x_segments=40, y_segments=40, size=200.0)
            floor = mesh_object(context, "BD_Floor", bm, COLORS["floor"], collection=col)
            floor.hide_select = True
        self.report({"INFO"}, f"Scène prête : {w}x{h}, {s.fps} i/s, {scene.frame_end} images")
        return {"FINISHED"}


def build_mannequin(bm, h=1.8, arms_up=False):
    s = h / 1.8
    for x in (-0.1, 0.1):
        add_cyl(bm, (x * s, 0, 0.45 * s), 0.07 * s, 0.86 * s)  # legs
        add_box(bm, (x * s, -0.05 * s, 0.03 * s), (0.1 * s, 0.24 * s, 0.06 * s))  # feet
    add_box(bm, (0, 0, 1.15 * s), (0.38 * s, 0.22 * s, 0.6 * s))  # torso
    add_cyl(bm, (0, 0, 1.5 * s), 0.05 * s, 0.12 * s)  # neck
    add_sphere(bm, (0, 0, 1.63 * s), 0.12 * s)  # head
    add_box(bm, (0, -0.12 * s, 1.63 * s), (0.05 * s, 0.06 * s, 0.05 * s))  # nose = facing
    for sgn in (-1, 1):
        if arms_up:
            add_cyl(bm, (sgn * 0.3 * s, 0, 1.68 * s), 0.05 * s, 0.6 * s, rot=(0, sgn * -0.35, 0))
        else:
            add_cyl(bm, (sgn * 0.26 * s, 0, 1.12 * s), 0.05 * s, 0.64 * s, rot=(0, sgn * 0.14, 0))


class BD_OT_add_mannequin(bpy.types.Operator):
    bl_idname = "bd.add_mannequin"
    bl_label = "Ajouter un mannequin"
    bl_description = "Silhouette humaine low-poly au curseur 3D (le nez indique la face avant, -Y)"
    bl_options = {"REGISTER", "UNDO"}

    height: bpy.props.FloatProperty(name="Taille", default=1.8, min=0.3, max=20.0, unit="LENGTH")
    pose: bpy.props.EnumProperty(name="Pose", items=[
        ("IDLE", "Debout", ""), ("ARMS_UP", "Bras levés", "")])
    secondary: bpy.props.BoolProperty(name="Couleur secondaire", default=False)

    def execute(self, context):
        bm = bmesh.new()
        build_mannequin(bm, self.height, self.pose == "ARMS_UP")
        color = COLORS["actor2"] if self.secondary else COLORS["actor"]
        obj = mesh_object(context, "BD_Actor", bm, color, context.scene.cursor.location.copy())
        obj["bd_aim_height"] = self.height * 0.88
        select_only(context, obj)
        return {"FINISHED"}


def build_car(bm):
    add_box(bm, (0, 0, 0.55), (1.8, 4.4, 0.6))
    add_box(bm, (0, 0.25, 1.05), (1.6, 2.2, 0.5))
    for x in (-0.85, 0.85):
        for y in (-1.4, 1.4):
            add_cyl(bm, (x, y, 0.34), 0.34, 0.25, 16, rot=(0, math.pi / 2, 0))


PROPS = [
    ("CAR", "Voiture", ""),
    ("CRATE", "Caisse", ""),
    ("WALL", "Mur", ""),
    ("COLUMN", "Colonne", ""),
    ("PLATFORM", "Plateforme", ""),
]


class BD_OT_add_prop(bpy.types.Operator):
    bl_idname = "bd.add_prop"
    bl_label = "Ajouter un accessoire"
    bl_options = {"REGISTER", "UNDO"}

    kind: bpy.props.EnumProperty(name="Type", items=PROPS)

    def execute(self, context):
        bm = bmesh.new()
        color = COLORS["prop"]
        if self.kind == "CAR":
            build_car(bm)
            color = COLORS["car"]
        elif self.kind == "CRATE":
            add_box(bm, (0, 0, 0.5), (1, 1, 1))
        elif self.kind == "WALL":
            add_box(bm, (0, 0, 1.5), (6, 0.3, 3))
            color = COLORS["set"]
        elif self.kind == "COLUMN":
            add_cyl(bm, (0, 0, 4), 0.45, 8, 24)
            color = COLORS["set"]
        else:
            add_box(bm, (0, 0, 0.5), (4, 4, 1))
            color = COLORS["set_alt"]
        obj = mesh_object(context, f"BD_{self.kind.title()}", bm, color,
                          context.scene.cursor.location.copy())
        select_only(context, obj)
        return {"FINISHED"}


# ---------------- set kits ------------------------------------------------

def kit_city(bm, rng, k):
    block, street = 22.0, 12.0
    n = 4
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if abs(i) <= 0 and abs(j) <= 0:
                continue  # central plaza for the subject
            cx, cy = i * (block + street), j * (block + street)
            for a in (-1, 1):
                for b in (-1, 1):
                    w = rng.uniform(7, 10)
                    d = rng.uniform(7, 10)
                    hgt = rng.uniform(10, 45) * (1.0 + 1.5 * k * rng.random() ** 3)
                    if rng.random() < 0.08:
                        hgt *= 2.5  # a few towers
                    add_box(bm, (cx + a * block / 4, cy + b * block / 4, hgt / 2), (w, d, hgt))


def kit_corridor(bm, rng, k):
    length, width, height = 60.0, 5.0, 5.0 * k
    for sgn in (-1, 1):
        y = -length / 2
        while y < length / 2:
            seg = rng.uniform(3, 6)
            if rng.random() > 0.2:  # leave some openings
                add_box(bm, (sgn * width / 2, y + seg / 2, height / 2), (0.4, seg, height))
            y += seg
    for y in range(int(-length / 2), int(length / 2), 5):
        for sgn in (-1, 1):
            add_box(bm, (sgn * (width / 2 - 0.5), y, height / 2), (0.6, 0.6, height))
        if y % 10:
            add_box(bm, (0, y, height + 0.2), (width + 0.4, 3.0, 0.4))  # ceiling w/ skylights


def kit_pillars(bm, rng, k):
    for x in range(-40, 41, 5):
        for y in range(-40, 41, 5):
            if math.hypot(x, y) < 4:
                continue
            px, py = x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5)
            hgt = rng.uniform(5, 25) * k
            add_cyl(bm, (px, py, hgt / 2), rng.uniform(0.3, 0.8), hgt)


def kit_stairs(bm, rng, k):
    steps, rise, run, width = int(30 * k), 0.18, 0.4, 14.0
    for i in range(steps):
        z = rise * (i + 1)
        add_box(bm, (0, 4 + i * run + run / 2, z / 2), (width, run, z))
    top_y = 4 + steps * run
    top_z = rise * steps
    add_box(bm, (0, top_y + 5, top_z / 2), (width, 10, top_z))
    for sgn in (-1, 1):
        add_box(bm, (sgn * (width / 2 + 0.6), 4 + steps * run / 2 + 2, top_z / 2 + 0.6),
                (1.2, steps * run + 4, top_z + 1.2))
        for i in range(4):
            add_cyl(bm, (sgn * (width / 2 - 1), top_y + 2 + i * 2.5, top_z + 4), 0.5, 8)


def kit_arena(bm, rng, k):
    r = 16.0
    for i in range(24):
        a = i / 24 * 2 * math.pi
        add_cyl(bm, (math.cos(a) * r, math.sin(a) * r, 6 * k), 0.7, 12 * k)
    for i in range(48):
        a = i / 48 * 2 * math.pi
        add_box(bm, (math.cos(a) * (r + 6), math.sin(a) * (r + 6), 4 * k),
                (2.8, 1.0, 8 * k), rot_z=a + math.pi / 2)
    add_cyl(bm, (0, 0, 0.15), 6.0, 0.3, 48)  # center dais


def kit_rooftop(bm, rng, k):
    drop = 60.0 * k
    add_box(bm, (0, 0, -drop / 2), (24, 24, drop))  # our building, roof at z=0
    add_box(bm, (0, -12.2, 0.6), (24, 0.4, 1.2))  # parapet front edge
    add_box(bm, (5, 5, 1.5), (4, 4, 3))  # roof access
    for _ in range(40):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(35, 140)
        hgt = rng.uniform(20, 140) * k
        add_box(bm, (math.cos(a) * d, math.sin(a) * d, -drop + hgt / 2),
                (rng.uniform(12, 25), rng.uniform(12, 25), hgt), rot_z=rng.uniform(-0.2, 0.2))
    return -drop  # new floor height


def kit_canyon(bm, rng, k):
    for sgn in (-1, 1):
        y = -120.0
        while y < 120.0:
            seg = rng.uniform(4, 10)
            x = sgn * rng.uniform(6, 11)
            hgt = rng.uniform(18, 45) * k
            add_box(bm, (x + sgn * 4, y, hgt / 2), (8 + rng.uniform(0, 6), seg, hgt),
                    rot_z=rng.uniform(-0.25, 0.25))
            y += seg * 0.8
    for _ in range(12):  # boulders on the canyon floor
        add_box(bm, (rng.uniform(-4, 4), rng.uniform(-100, 100), 0.8),
                (rng.uniform(1, 2.5),) * 3, rot_z=rng.uniform(0, 3))


KITS = {
    "CITY": ("Ville (gratte-ciel)", kit_city),
    "CORRIDOR": ("Couloir monumental", kit_corridor),
    "PILLARS": ("Forêt de piliers", kit_pillars),
    "STAIRS": ("Escalier monumental", kit_stairs),
    "ARENA": ("Arène", kit_arena),
    "ROOFTOP": ("Toit d'immeuble", kit_rooftop),
    "CANYON": ("Canyon", kit_canyon),
}


class BD_OT_add_set(bpy.types.Operator):
    bl_idname = "bd.add_set"
    bl_label = "Ajouter un décor"
    bl_description = "Décor grey-box généré autour du curseur 3D (le centre reste libre pour le sujet)"
    bl_options = {"REGISTER", "UNDO"}

    kind: bpy.props.EnumProperty(name="Décor", items=[(k, v[0], "") for k, v in KITS.items()])
    seed: bpy.props.IntProperty(name="Graine", default=7)
    scale: bpy.props.FloatProperty(name="Démesure", default=1.0, min=0.3, max=4.0,
                                   description="Amplifie les hauteurs et dimensions")

    def execute(self, context):
        rng = random.Random(self.seed)
        bm = bmesh.new()
        label, fn = KITS[self.kind]
        floor_z = fn(bm, rng, self.scale)
        color = COLORS["set_alt"] if self.kind in {"CITY", "ROOFTOP"} else COLORS["set"]
        obj = mesh_object(context, f"BD_Set_{self.kind.title()}", bm, color,
                          context.scene.cursor.location.copy())
        if floor_z is not None and "BD_Floor" in bpy.data.objects:
            bpy.data.objects["BD_Floor"].location.z = context.scene.cursor.location.z + floor_z
        select_only(context, obj)
        return {"FINISHED"}


class BD_OT_animate_subject(bpy.types.Operator):
    bl_idname = "bd.animate_subject"
    bl_label = "Animer le déplacement"
    bl_description = "Fait avancer l'objet actif tout droit (vers sa face avant) pendant la durée de la scène"
    bl_options = {"REGISTER", "UNDO"}

    distance: bpy.props.FloatProperty(name="Distance", default=6.0, unit="LENGTH")
    bob: bpy.props.BoolProperty(name="Rebond de marche", default=True)

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type != "CAMERA"

    def execute(self, context):
        obj = context.active_object
        scene = context.scene
        fs, fe = scene.frame_start, scene.frame_end
        obj.animation_data_clear()
        start = obj.location.copy()
        fwd = obj.matrix_world.to_3x3() @ Vector((0, -1, 0))
        fwd.z = 0
        if fwd.length > 0:
            fwd.normalize()
        prefs = context.preferences.edit
        old = prefs.keyframe_new_interpolation_type
        prefs.keyframe_new_interpolation_type = "LINEAR"
        try:
            step = max(1, round(scene.render.fps / 4)) if self.bob else (fe - fs)
            f = fs
            while True:
                t = (f - fs) / max(1, fe - fs)
                obj.location = start + fwd * self.distance * t
                if self.bob:
                    obj.location.z = start.z + 0.04 * abs(math.sin(t * math.pi * self.distance / 0.75))
                obj.keyframe_insert("location", frame=f)
                if f >= fe:
                    break
                f = min(fe, f + step)
        finally:
            prefs.keyframe_new_interpolation_type = old
        obj.location = start
        scene.frame_set(scene.frame_current)
        return {"FINISHED"}


class BD_OT_viewport_look(bpy.types.Operator):
    bl_idname = "bd.viewport_look"
    bl_label = "Aperçu blockout dans la vue"
    bl_description = "Applique le rendu blockout (Workbench) à la vue 3D"

    def execute(self, context):
        s = context.scene.bd_settings
        apply_look(context.scene, s.look)
        space = context.space_data
        if space and space.type == "VIEW_3D":
            space.shading.type = "SOLID"
            src = context.scene.display.shading
            sh = space.shading
            sh.light = src.light
            sh.color_type = src.color_type
            sh.single_color = src.single_color
            sh.show_shadows = src.show_shadows
            sh.show_cavity = src.show_cavity
            sh.show_object_outline = src.show_object_outline
        return {"FINISHED"}


CLASSES = (
    BD_OT_setup_stage,
    BD_OT_add_mannequin,
    BD_OT_add_prop,
    BD_OT_add_set,
    BD_OT_animate_subject,
    BD_OT_viewport_look,
)
