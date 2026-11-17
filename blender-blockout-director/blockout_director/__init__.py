"""Blockout Director — cinematic previs for AI video (Seedance 2.5 via Tein) in Blender.

3D Viewport > Sidebar (N) > "Blockout" tab. Also driven from the command line (cli/bd.py),
which is how Claude Code uses it.

The camera engine (engine/) is pure Python: it imports without Blender.
"""

bl_info = {
    "name": "Blockout Director",
    "author": "Blockout Director contributors",
    "version": (0, 2, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Blockout",
    "description": "Cinematic camera-move library, striped-pill blockouts and Seedance reference export",
    "category": "Camera",
}


def register():
    from . import addon
    addon.register()


def unregister():
    from . import addon
    addon.unregister()
