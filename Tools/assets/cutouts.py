"""Matières découpées par une image d'opacité (feuillages, voiles, grillages), que les glTF de Poly Haven livrent sans leur découpe."""
import json
import re

CLEAR = re.compile(r"(glass|lense|flame)(\.\d+)?$", re.I)


def cutouts(source):
    """{matière du glTF: base du nom de ses images} ; les vitres et les flammes (CLEAR) sont à retirer, pas à découper."""
    if source.suffix != ".gltf":
        return {}
    scene = json.loads(source.read_text(encoding="utf-8"))
    found = {}
    for material in scene.get("materials", []):
        image = material.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if material.get("alphaMode", "OPAQUE") != "OPAQUE" and image and not CLEAR.search(material["name"]):
            uri = scene["images"][scene["textures"][image["index"]]["source"]]["uri"]
            found[material["name"]] = re.sub(r"_(diff|opacity)_\dk\.\w+$", "", uri.rsplit("/", 1)[-1])
    return found
