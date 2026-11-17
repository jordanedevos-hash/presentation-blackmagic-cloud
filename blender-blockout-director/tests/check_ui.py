"""Validate the sidebar panels' draw() code without a UI.

A fake layout checks every layout call and keyword against Blender's real
UILayout API, and every operator property set from the panels.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402

import blockout_director as bd  # noqa: E402

errors = []
FUNCS = bpy.types.UILayout.bl_rna.functions
LAYOUT_ATTRS = {p.identifier for p in bpy.types.UILayout.bl_rna.properties}


class FakeOp:
    def __init__(self, idname):
        mod, name = idname.split(".")
        self._props = {p.identifier for p in getattr(getattr(bpy.ops, mod), name).get_rna_type().properties}
        self._id = idname

    def __setattr__(self, k, v):
        if not k.startswith("_") and k not in self._props:
            errors.append(f"{self._id}: unknown property {k}")
        object.__setattr__(self, k, v)


class FakeLayout:
    def __setattr__(self, k, v):
        if k not in LAYOUT_ATTRS:
            errors.append(f"layout.{k} not a UILayout property")

    def __getattr__(self, name):
        if name not in FUNCS:
            errors.append(f"layout.{name}() does not exist")
        params = {p.identifier for p in FUNCS[name].parameters} if name in FUNCS else set()

        def call(*args, **kw):
            for k in kw:
                if k not in params:
                    errors.append(f"layout.{name}(): unknown keyword {k}")
            if name in ("prop", "prop_search") and len(args) >= 2:
                data, prop = args[0], args[1]
                known = getattr(data, "_props", None) or data.bl_rna.properties
                if prop not in known:
                    errors.append(f"prop {prop} not on {data}")
            if name == "operator":
                return FakeOp(args[0])
            return FakeLayout()
        return call


bpy.ops.wm.read_factory_settings(use_empty=True)
bd.register()
ctx = bpy.context
bpy.ops.bd.setup_stage()
bpy.ops.bd.add_mannequin()
bpy.ops.bd.camera_move("EXEC_DEFAULT", move="ORBIT", target_name=ctx.active_object.name)


class Ctx:
    scene = ctx.scene


for cls in bd.ui.CLASSES:
    try:
        cls.draw(type("P", (), {"layout": FakeLayout()})(), Ctx)
        print("  drawn", cls.__name__)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{cls.__name__}: {exc!r}")

# operator dialog / redo panel
op_rna = {p.identifier for p in bpy.ops.bd.camera_move.get_rna_type().properties}
op_props = type("O", (), {"layout": FakeLayout(), "_props": op_rna,
                          **{k: None for k in bd.camera.BD_OT_camera_move.__annotations__}})()
try:
    bd.camera.BD_OT_camera_move.draw(op_props, Ctx)
    print("  drawn BD_OT_camera_move")
except Exception as exc:  # noqa: BLE001
    errors.append(f"camera_move.draw: {exc!r}")

if errors:
    print("\n".join("  FAIL " + e for e in errors))
    sys.exit(1)
print("UI CHECK PASSED")
