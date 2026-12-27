"""Carrosseries tirées des packs Fab : textures ramenées à notre vert de peinture, passages de roue ouverts ; mesures des voitures dans fit.json, que cars.py reprend."""
import json
import math

import bpy
import bmesh
import numpy as np

import cars
import prepare

FIT = cars.FIT


def painted(colors):
    """Le vert des panneaux, que M_Car remplace par la peinture du joueur ; pas son reflet sur les pneus."""
    return (colors[..., 1] > 1.3 * np.maximum(colors[..., 0], colors[..., 2])) & (colors[..., 1] > 0.2)


def cover(pixels):
    """Part de peinture de chaque pixel : 0 à 1, franche au cœur des panneaux, fondue sur leurs bords."""
    return np.clip((pixels[:, 1] / np.maximum(pixels[:, [0, 2]].max(1), 0.01) - 1.3) / 0.5, 0, 1) * (pixels[:, 1] > 0.1)


def greened(pixels, hue):
    """La teinte hue, saturée, devient le vert des panneaux ; sa clarté reste."""
    high, low = pixels[:, :3].max(1), pixels[:, :3].min(1)
    red, green, blue = pixels[:, 0], pixels[:, 1], pixels[:, 2]
    spread = np.maximum(high - low, 1e-4)
    turn = np.where(high == red, (green - blue) / spread % 6, np.where(high == green, (blue - red) / spread + 2, (red - green) / spread + 4)) / 6
    near = (np.abs((turn - hue + 0.5) % 1 - 0.5) < 0.06) & (spread > 0.45 * high) & (high > 0.08)
    pixels[near, 0], pixels[near, 1], pixels[near, 2] = low[near] * 0.2, high[near], low[near] * 0.2


def islands(mesh):
    """Morceaux d'un seul tenant, sommets confondus aux coutures de texture."""
    left, place = set(mesh.verts), {}
    for v in mesh.verts:
        place.setdefault(tuple(round(c, 5) for c in v.co), []).append(v)
    while left:
        part, stack = [], [left.pop()]
        while stack:
            v = stack.pop()
            part.append(v)
            for other in [e.other_vert(v) for e in v.link_edges] + place[tuple(round(c, 5) for c in v.co)]:
                if other in left:
                    left.remove(other)
                    stack.append(other)
        yield part


def picture_of(material, pin):
    """Image branchée sur une entrée du matériau, au travers des nœuds intermédiaires."""
    pin = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[pin]
    while pin.links:
        node = pin.links[0].from_node
        if node.type == "TEX_IMAGE":
            return node.image
        pin = next((i for i in node.inputs if i.is_linked), node.inputs[0])


def textures(name, files, hue):
    """Images d'un pack vers textures/<id>, où import_unreal.py les prend ; la peinture de teinte hue (0 à 1) devient notre vert."""
    folder = prepare.SOURCES / "textures" / name
    folder.mkdir(parents=True, exist_ok=True)
    for role, file in files.items():
        if not file.exists():
            print("SANS TEXTURE", name, role, flush=True)
            continue
        picture = bpy.data.images.load(str(file))
        if max(picture.size) > 2048:
            picture.scale(2048, 2048)
        if role == "color":
            pixels = np.empty(len(picture.pixels), np.float32)
            picture.pixels.foreach_get(pixels)
            pixels = pixels.reshape(-1, 4)
            greened(pixels, hue)
            # Même clarté de vert pour toutes, celle que M_Car prend pour la teinte exacte de la peinture.
            panels = painted(pixels[:, :3])
            gain = 0.665 / np.median(pixels[panels, 1]) if panels.any() else 1
            pixels[:, :3] = np.clip(pixels[:, :3] * (1 + cover(pixels) * (gain - 1))[:, None], 0, 1)
            picture.pixels.foreach_set(pixels.ravel())
        picture.file_format = "PNG"
        picture.save(filepath=str(folder / f"{role}.png"))


def open_arches(item, fit, panel):
    """Repousse la caisse hors du volume balayé par les roues, braquées et suspension comprimée : autour du pneu, ou vers l'intérieur si c'est plus court. En cm.

    Les restes d'essieu et de triangles que ce déplacement étirerait en échardes sont retirés, sauf les panneaux : panel(coin, couche d'UV).
    """
    places = np.empty(len(item.data.vertices) * 3)
    item.data.vertices.foreach_get("co", places)
    places = places.reshape(-1, 3) * 100
    before = places.copy()
    radius, gap, soft = fit["wheelRadius"], 0.3, 1.0
    ride, bump, lock = cars.clearance(fit)
    for front in (1, -1):
        for side in (1, -1):
            x, y = places[:, 0] - front * fit["halfWheelBase"], places[:, 1] * side - fit["halfTrack"]
            low = np.clip(places[:, 2], -ride, bump)
            z = places[:, 2] - low
            reach = np.hypot(x, z)
            half = fit["wheelWidth"] / 2 + gap + (np.minimum(np.abs(x), radius) * math.tan(math.radians(lock)) if front > 0 else 0)
            wall = radius + gap
            into = (reach < wall) & (np.abs(y) < half)
            inward = into & (y < 0) & (y + half < wall - reach)
            places[inward, 1] = side * (fit["halfTrack"] - half - 0.1 * (y + half))[inward]
            # Tout l'anneau se resserre vers l'extérieur : l'aile garde son épaisseur et se raccorde sans pli.
            weight = np.clip((half + soft - np.abs(y)) / soft, 0, 1) * ~inward * (reach < wall + soft)
            grown = 1 + weight * ((wall + soft * (reach / (wall + soft)) ** 3) / np.maximum(reach, 0.05) - 1)
            places[:, 0] = front * fit["halfWheelBase"] + x * grown
            places[:, 2] = low + z * grown
    item.data.vertices.foreach_set("co", (places / 100).ravel())
    mesh = bmesh.new()
    mesh.from_mesh(item.data)
    layer = mesh.loops.layers.uv.active
    far = np.linalg.norm((places - before)[:, [0, 2]], axis=1) > 1.2
    bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if any(far[loop.vert.index] and not panel(loop, layer) for loop in f.loops)], context="FACES")
    mesh.to_mesh(item.data)
    mesh.free()


def save(fits):
    FIT.write_text(json.dumps(dict(sorted(fits.items())), indent="\t") + "\n")
    cars.write()
