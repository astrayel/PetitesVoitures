"""Récupère ou génère les sources décrites par props.json, cars.json et materials.json. Reprenable : ce qui existe n'est pas refait.

    python fetch.py polyhaven          objets et textures CC0
    python fetch.py images [Nom ...]   images des objets à générer
    python fetch.py meshes [Nom ...]   objets 3D à partir des images
    python fetch.py sounds [Nom ...]   bruitages et musiques
Variable COMFY_SERVER : autre serveur que celui par défaut, par exemple un second sans carte graphique pour les bruitages.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

import generate_image
import generate_mesh
import generate_sound
from comfy_client import DEFAULT_SERVER, run, upload
from cutouts import cutouts

HERE = Path(__file__).resolve().parent
SERVER = os.environ.get("COMFY_SERVER", DEFAULT_SERVER)
SOURCES = HERE.parents[1] / "Saved" / "Assets"
FLAT = ", flat orthographic front view filling the whole frame edge to edge, even diffuse lighting, no perspective, no shadow, no logo, high detail"
MAPS = {"Diffuse": "color", "nor_dx": "normal", "arm": "arm"}


def manifest(name):
    return json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rc-game-asset-fetcher/1.0"}), timeout=120) as response:
        return response.read()


def download(entry, target):
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        data = get(entry["url"])
        target.write_bytes(data)


def cut_maps(item, stem):
    """Images d'une matière découpée, dans textures/Cut_<base>, reconnues à leur nom de fichier."""
    folder = SOURCES / "textures" / f"Cut_{stem}"
    if any(folder.glob("alpha.*")):
        return
    roles = {f"{stem}_{suffix}_2k": role for suffix, role in (("diff", "color"), ("nor_dx", "normal"), ("arm", "arm"), ("opacity", "alpha"), ("alpha", "alpha"))}
    for sizes in json.loads(get(f"https://api.polyhaven.com/files/{item}")).values():
        kinds = sizes.get("2k", {}) if isinstance(sizes, dict) else {}
        entry = kinds.get("jpg") or kinds.get("png")
        role = roles.get(entry["url"].rsplit("/", 1)[-1].rsplit(".", 1)[0]) if entry else None
        if role:
            download(entry, folder / f"{role}.{entry['url'].rsplit('.', 1)[-1]}")
    print(folder.name, sorted(file.name for file in folder.glob("*")), flush=True)


def polyhaven():
    for name, prop in manifest("props").items():
        folder = SOURCES / "props" / name
        if "polyhaven" in prop and not any(folder.glob("scene.*")):
            files = json.loads(get(f"https://api.polyhaven.com/files/{prop['polyhaven']}"))
            kind = "gltf" if "gltf" in files else "blend"
            model = files[kind]["2k"][kind]
            for path, entry in model["include"].items():
                download(entry, folder / path)
            download(model, folder / f"scene.{kind}")
            print(name, flush=True)
        for stem in set(cutouts(folder / "scene.gltf").values()) if (folder / "scene.gltf").exists() else ():
            cut_maps(prop["polyhaven"], stem)
    for texture in {material["polyhaven"] for material in manifest("materials").values() if "polyhaven" in material}:
        folder = SOURCES / "textures" / texture
        if not all((folder / f"{role}.jpg").exists() for role in MAPS.values()):
            files = json.loads(get(f"https://api.polyhaven.com/files/{texture}"))
            for source, role in MAPS.items():
                download(files[source]["2k"]["jpg"], folder / f"{role}.jpg")
            print(texture, flush=True)


def generated(only):
    return {name: prop for name, prop in {**manifest("props"), **manifest("cars")}.items() if "prompt" in prop and (not only or name in only)}


def images(only):
    for name, prop in generated(only).items():
        target = SOURCES / "images" / f"{name}.png"
        if not target.exists():
            prompt = prop["prompt"] + generate_image.OBJECT_STYLE
            run(SERVER, generate_image.build_graph(prompt, f"images/{name}", 1024, 1024, prop.get("seed", 42)), target)
    for name, material in manifest("materials").items():
        target = SOURCES / "textures" / name / "color.png"
        if "prompt" in material and (not only or name in only) and not target.exists():
            width, height = material.get("pixels", (1024, 1024))
            run(SERVER, generate_image.build_graph(material["prompt"] + material.get("style", FLAT), f"textures/{name}", width, height, material.get("seed", 42)), target)


def meshes(only):
    for name, prop in generated(only).items():
        image, target = SOURCES / "images" / f"{name}.png", SOURCES / "props" / name / "scene.glb"
        if image.exists() and not target.exists():
            graph = generate_mesh.build_graph(upload(SERVER, image), f"3d/{name}", prop.get("faces", 12000), prop.get("texture", 2048),
                                              prop.get("resolution", 1024 if prop.get("faces", 12000) > 8000 else 512), 42)
            run(SERVER, graph, target)


def sounds(only):
    for name, sound in manifest("sounds").items():
        target = SOURCES / "sounds" / f"{name}.wav"
        if (not only or name in only) and not target.exists():
            generate_sound.motor(target) if name == "motor" else generate_sound.generate(SERVER, sound["prompt"], target, sound["seconds"], sound.get("music", False), sound.get("loop", False), sound.get("seed", 42))


if __name__ == "__main__":
    step, *names = sys.argv[1:]
    if step == "polyhaven":
        polyhaven()
    else:
        {"images": images, "meshes": meshes, "sounds": sounds}[step](names)
