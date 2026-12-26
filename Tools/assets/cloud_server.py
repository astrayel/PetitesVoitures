"""Installe et démarre ComfyUI, avec les poids des étapes demandées, dans le dossier courant d'une machine louée. Relançable. Appelé par Scripts/cloud-meshes.sh.

    python cloud_server.py v0.50.0 meshes [images]
"""
import json
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from comfy_client import DEFAULT_SERVER

ROOT = Path.cwd() / "ComfyUI"
LOG = Path.cwd() / "comfy.log"
# Extension chargée par ComfyUI. Mesuré sur T4, torch 2.14.1+cu130 : les systèmes linéaires par lots de MAGMA (dépliage UV) y plantent.
CUSOLVER = """import torch

NODE_CLASS_MAPPINGS = {}
torch.backends.cuda.preferred_linalg_library("cusolver")
"""


def ready():
    try:
        return urllib.request.urlopen(f"{DEFAULT_SERVER}/api/system_stats", timeout=5).status == 200
    except OSError:
        return False


def fetch(model):
    repo, path = model.split("/", 1)
    target = ROOT / "models" / path.removeprefix("split_files/")
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        part = f"{target}.part"
        subprocess.run(["curl", "-sSfL", "--retry", "5", "-o", part, f"https://huggingface.co/Comfy-Org/{repo}/resolve/main/{path}"], check=True)
        Path(part).rename(target)


def main():
    if not ROOT.exists():
        subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "-q", "--depth", "1", "--branch", sys.argv[1], "https://github.com/Comfy-Org/ComfyUI.git", ROOT], check=True)
        # Le torch CUDA de la machine satisfait déjà les dépendances : il n'est pas remplacé.
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "-r", ROOT / "requirements.txt"], check=True)
    (ROOT / "custom_nodes" / "cusolver.py").write_text(CUSOLVER)
    weights = json.loads(Path(__file__).with_name("models.json").read_text(encoding="utf-8"))
    with ThreadPoolExecutor() as pool:
        list(pool.map(fetch, [model for step in sys.argv[2:] for model in weights[step]]))
    if not ready():
        with LOG.open("w") as log:
            server = subprocess.Popen([sys.executable, "main.py", "--listen", "127.0.0.1", "--port", DEFAULT_SERVER.rsplit(":", 1)[1],
                                       "--disable-auto-launch", "--disable-api-nodes"], cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
        while not ready():
            if server.poll() is not None:
                raise SystemExit(LOG.read_text()[-4000:])
            time.sleep(2)


if __name__ == "__main__":
    main()
