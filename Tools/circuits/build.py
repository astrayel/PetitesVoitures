"""Écrit tous les circuits : python build.py [module ...]"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).parent
for name in sys.argv[1:] or sorted(p.stem for p in HERE.glob("*.py") if p.stem not in ("build", "gallery", "kit", "mesh", "preview", "relief")):
    runpy.run_path(str(HERE / f"{name}.py"), run_name="__main__")
