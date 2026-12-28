"""Écrit tous les circuits, quatre scripts à la fois : python build.py [module ...]"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
TOOLS = ("build", "dress", "gallery", "kit", "mesh", "preview", "relief", "ride", "themes")


def run(name):
    done = subprocess.run([sys.executable, "-X", "utf8", HERE / f"{name}.py"], capture_output=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


with ThreadPoolExecutor(4) as pool:
    codes = []
    for code, text in pool.map(run, sys.argv[1:] or sorted(p.stem for p in HERE.glob("*.py") if p.stem not in TOOLS)):
        codes.append(code)
        print(text, end="", flush=True)
sys.exit(max(codes))
