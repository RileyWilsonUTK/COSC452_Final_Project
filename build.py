#!/usr/bin/env python3
"""Build a standalone executable with PyInstaller."""
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")

# Collect all of moderngl_window's data (default programs, scenes, etc.)
import moderngl_window as mw
mw_dir = os.path.dirname(mw.__file__)

import imgui_bundle
imgui_dir = os.path.dirname(imgui_bundle.__file__)

HIDDEN = [
    "--hidden-import", "moderngl_window.context.pyglet",
    "--hidden-import", "moderngl_window.integrations.imgui_bundle",
    "--hidden-import", "imgui_bundle",
    "--hidden-import", "engine.camera",
    "--hidden-import", "engine.tile",
    "--hidden-import", "engine.mesh",
    "--hidden-import", "engine.sky",
    "--hidden-import", "engine.picking",
    "--hidden-import", "engine.economy",
    "--hidden-import", "engine.crops",
    "--hidden-import", "engine.time_of_day",
]

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--onefile",
    "--name", "IsometricFarm",
    "--distpath", DIST,
    *HIDDEN,
    "--add-data", f"engine/shaders{os.pathsep}engine/shaders",
    "--add-data", f"{mw_dir}{os.pathsep}moderngl_window",
    "--add-data", f"{imgui_dir}{os.pathsep}imgui_bundle",
    os.path.join(ROOT, "main.py"),
]

print("Running:", " ".join(cmd))
subprocess.check_call(cmd, cwd=ROOT)
out = os.path.join(DIST, "IsometricFarm")
print(f"\nDone. Executable at: {out}")
