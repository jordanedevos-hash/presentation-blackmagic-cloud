"""Build an installable Blender extension zip: dist/blockout_director-<version>.zip

Usage: python build.py
"""

import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "blockout_director")

manifest = open(os.path.join(PKG, "blender_manifest.toml"), encoding="utf-8").read()
version = re.search(r'^version\s*=\s*"([^"]+)"', manifest, re.M).group(1)
os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
out = os.path.join(HERE, "dist", f"blockout_director-{version}.zip")

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
    for folder, dirs, files in os.walk(PKG):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if name.endswith(".py") or name.endswith(".toml"):
                path = os.path.join(folder, name)
                zf.write(path, os.path.relpath(path, PKG))  # manifest at the zip root, as Blender expects
print(out)
