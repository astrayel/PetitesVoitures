"""Normalise les sources en un maillage par objet, prêt pour Unreal : blender -b -P Tools/assets/prepare.py [-- Nom ...]

Résultat dans Saved/Assets/ready/<Nom>.glb : objet fusionné, base au sol, axes alignés, façade vers +X.
"turn" (degrés) corrige la façade ; "keep" (expression régulière) choisit les objets à garder ; "model" est modélisé par models.py ; "foliage" éclaircit les feuilles au lieu de les fondre. Vitres et flammes sont retirées.
Une matière découpée (cutouts.py) devient Cut_<images>, qu'import_unreal.py remplace.
"""
import json
import math
import re
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import models  # noqa: E402
from cutouts import CLEAR, cutouts  # noqa: E402

SOURCES = HERE.parents[1] / "Saved" / "Assets"
MAX_FACES, MAX_WOOD, MAX_LEAVES = 60000, 150000, 600000


def load(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if source.suffix == ".blend":
        with bpy.data.libraries.load(str(source)) as (available, wanted):
            wanted.objects = available.objects
        for item in wanted.objects:
            bpy.context.collection.objects.link(item)
        bpy.context.view_layer.update()
    else:
        bpy.ops.import_scene.gltf(filepath=str(source))


def square_up(points):
    """Lacet qui minimise l'aire du rectangle englobant : les objets reconstruits gardent l'angle de leur photo."""
    def area(angle):
        c, s = math.cos(angle), math.sin(angle)
        xs, ys = [p.x * c - p.y * s for p in points], [p.x * s + p.y * c for p in points]
        return (max(xs) - min(xs)) * (max(ys) - min(ys))
    return min((math.radians(a / 2) for a in range(-90, 90)), key=lambda a: area(a) * (1 + 0.02 * abs(a)))


def level(item):
    """Repose sur le sol un objet reconstruit penché : la plus large face d'appui de son enveloppe convexe, à moins de 45° de l'horizontale."""
    hull = bmesh.new()
    hull.from_mesh(item.data)
    bmesh.ops.convex_hull(hull, input=hull.verts, use_existing_faces=False)
    hull.verts.index_update()
    flat = [(face.normal.copy(), face.calc_area()) for face in hull.faces if face.normal.z < -0.7]
    hull.free()
    flat = [(normal, area) for normal, area in flat if area > 0]
    if flat:
        normals, areas = np.array([n for n, _ in flat]), np.array([a for _, a in flat])
        close = normals @ normals.T > math.cos(math.radians(5))
        best = (close @ areas).argmax()
        down = Vector((normals[close[best]] * areas[close[best], None]).sum(0)).normalized()
        item.data.transform(down.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4())


def merge(source, keep=""):
    """Charge une source et la fond en un seul objet, transformations appliquées."""
    load(source)
    return fuse([o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.polygons and re.search(keep, o.name)])


def fuse(meshes):
    bpy.ops.object.select_all(action="DESELECT")
    for item in meshes:
        world = item.matrix_world.copy()
        item.parent = None
        item.matrix_world = world
        item.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.convert(target="MESH")
    if len(meshes) > 1:
        bpy.ops.object.join()
    item = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return item


def export(item, name, folder, keep=()):
    """keep : matières qui gardent leur nom."""
    item.name = item.data.name = name
    for index, slot in enumerate(s for s in item.material_slots if s.material):
        if not slot.material.name.startswith("Cut_") and slot.material.name not in keep:
            slot.material.name = f"{name}_{index}"
    bpy.ops.object.select_all(action="DESELECT")
    item.select_set(True)
    target = SOURCES / folder / f"{name}.glb"
    target.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(target), use_selection=True, export_image_format="JPEG", export_animations=False)


def prune(item, slots):
    """Enlève les faces de ces matières."""
    mesh = bmesh.new()
    mesh.from_mesh(item.data)
    bmesh.ops.delete(mesh, geom=[face for face in mesh.faces if face.material_index in slots], context="FACES")
    mesh.to_mesh(item.data)
    mesh.free()


def decimate(item, limit):
    if len(item.data.polygons) > limit:
        item.modifiers.new("Decimate", "DECIMATE").ratio = limit / len(item.data.polygons)
        bpy.context.view_layer.objects.active = item
        bpy.ops.object.modifier_apply(modifier="Decimate")


def groups(count, a, b):
    """Numéro du morceau de chacun des `count` éléments, que relient les paires (a, b)."""
    piece = np.arange(count)
    while True:
        low = np.minimum(piece[a], piece[b])
        spread = piece.copy()
        np.minimum.at(spread, a, low)
        np.minimum.at(spread, b, low)
        if (spread == piece).all():
            return np.unique(piece, return_inverse=True)[1]
        piece = spread[spread]


def graph(data):
    """Sommets et arêtes d'un maillage, en tableaux."""
    points, edges = np.empty(3 * len(data.vertices), np.float32), np.empty(2 * len(data.edges), np.int64)
    data.vertices.foreach_get("co", points)
    data.edges.foreach_get("vertices", edges)
    return points.reshape(-1, 3), edges.reshape(-1, 2).T


def discard(data, vertices):
    mesh = bmesh.new()
    mesh.from_mesh(data)
    mesh.verts.ensure_lookup_table()
    bmesh.ops.delete(mesh, geom=[mesh.verts[i] for i in np.flatnonzero(vertices)], context="VERTS")
    mesh.to_mesh(data)
    mesh.free()


def tidy(item):
    """Retire d'un objet reconstruit les débris qui flottent à plus de 3 % de sa taille du morceau principal."""
    points, (a, b) = graph(item.data)
    cells = np.floor((points - points.min(0)) / (0.03 * np.ptp(points, 0).max())).astype(np.int64) + 1
    keys, cell = np.unique(cells @ (1, 100, 10000), return_inverse=True)
    links = [(cell[a], cell[b])]
    for step in (x + 100 * y + 10000 * z for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (0, 1)):
        near = np.minimum(np.searchsorted(keys, keys + step), len(keys) - 1)
        touch = np.flatnonzero(keys[near] == keys + step)
        links.append((touch, near[touch]))
    piece = groups(len(keys), *map(np.concatenate, zip(*links)))[cell]
    stray = piece != np.bincount(piece).argmax()
    if stray.any():
        print("DEBRIS", item.name, stray.sum(), "sommets sur", len(points), flush=True)
        discard(item.data, stray)


def thin(item, limit):
    """Ne garde qu'une part des feuilles, agrandies d'autant : une décimation les réduirait en miettes."""
    data = item.data
    if len(data.polygons) <= limit:
        return
    points, (a, b) = graph(data)
    leaf = groups(len(points), a, b)
    ratio = limit / len(data.polygons)
    kept = np.random.default_rng(1).random(leaf.max() + 1) < ratio
    centre = np.stack([np.bincount(leaf, points[:, k]) for k in range(3)], 1) / np.bincount(leaf)[:, None]
    points = centre[leaf] + (points - centre[leaf]) * min(1.6, ratio ** -0.5)
    data.vertices.foreach_set("co", points.astype(np.float32).ravel())
    discard(data, ~kept[leaf])


def split(item, slots):
    """Détache les faces de ces matières dans un second objet."""
    other = item.copy()
    other.data = item.data.copy()
    bpy.context.collection.objects.link(other)
    prune(item, slots)
    prune(other, set(range(len(item.material_slots))) - slots)
    return other


def prepare(name, prop, source):
    if source:
        item = merge(source, prop.get("keep", ""))
    else:
        models.build(prop["model"])
        item = fuse(list(bpy.context.scene.objects))
    cut = cutouts(source) if source else {}
    labels = {i: slot.material.name for i, slot in enumerate(item.material_slots) if slot.material}
    clear = {i for i, label in labels.items() if CLEAR.search(label)}
    if clear:
        prune(item, clear)
    leaves = {i for i, label in labels.items() if label in cut}
    if prop.get("foliage") and leaves:
        crown = split(item, leaves)
        thin(crown, MAX_LEAVES)
        decimate(item, MAX_WOOD)
        bpy.ops.object.select_all(action="DESELECT")
        crown.select_set(True)
        item.select_set(True)
        bpy.context.view_layer.objects.active = item
        bpy.ops.object.join()
    else:
        decimate(item, MAX_FACES)
    for slot in item.material_slots:
        if slot.material and slot.material.name in cut:
            slot.material.name = f"Cut_{cut[slot.material.name]}"
    if "prompt" in prop:
        tidy(item)
        level(item)
    vertices = item.data.vertices
    turn = math.radians(90 + prop.get("turn", 0))
    if "prompt" in prop:
        turn += square_up([v.co for v in list(vertices)[::max(1, len(vertices) // 2000)]])
    item.data.transform(Matrix.Rotation(turn, 4, "Z"))
    low, high = (Vector(f(v.co[i] for v in vertices) for i in range(3)) for f in (min, max))
    item.data.transform(Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z)))
    export(item, name, "ready")
    print("PRET", name, len(item.data.polygons), "faces", [round(100 * v) for v in high - low], "cm", flush=True)


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name, prop in json.loads((HERE / "props.json").read_text(encoding="utf-8")).items():
        source = None if "model" in prop else next((SOURCES / "props" / name).glob("scene.*"), None)
        ready = SOURCES / "ready" / f"{name}.glb"
        inputs = [source, *(file for stem in cutouts(source).values() for file in (SOURCES / "textures" / f"Cut_{stem}").glob("*"))] if source else [HERE / "models.py"]
        if (source or "model" in prop) and (name in names or not names and not (ready.exists() and ready.stat().st_mtime > max(file.stat().st_mtime for file in inputs))):
            prepare(name, prop, source)
