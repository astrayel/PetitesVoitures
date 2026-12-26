"""Normalise les sources en un maillage par objet, prêt pour Unreal : blender -b -P Tools/assets/prepare.py [-- Nom ...]

Résultat dans Saved/Assets/ready/<Nom>.glb : objet fusionné, base au sol, axes alignés, façade vers +X.
"turn" (degrés) corrige la façade ; "keep" (expression régulière) choisit les objets à garder ; "foliage" épargne le feuillage. Les vitres sont retirées.
"""
import json
import math
import re
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parents[1] / "Saved" / "Assets"
MAX_FACES = 60000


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


def merge(source, keep=""):
    """Charge une source et la fond en un seul objet, transformations appliquées."""
    load(source)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.polygons and re.search(keep, o.name)]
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


def export(item, name, folder):
    item.name = item.data.name = name
    for index, slot in enumerate(s for s in item.material_slots if s.material):
        slot.material.name = f"{name}_{index}"
    bpy.ops.object.select_all(action="DESELECT")
    item.select_set(True)
    target = SOURCES / folder / f"{name}.glb"
    target.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(target), use_selection=True, export_image_format="JPEG", export_animations=False)


def prepare(name, prop, source):
    item = merge(source, prop.get("keep", ""))
    limit = 400000 if prop.get("foliage") else MAX_FACES
    if len(item.data.polygons) > limit:
        item.modifiers.new("Decimate", "DECIMATE").ratio = limit / len(item.data.polygons)
        bpy.ops.object.modifier_apply(modifier="Decimate")
    glass = {i for i, slot in enumerate(item.material_slots) if slot.material and slot.material.name.endswith("glass")}
    if glass:
        mesh = bmesh.new()
        mesh.from_mesh(item.data)
        bmesh.ops.delete(mesh, geom=[face for face in mesh.faces if face.material_index in glass], context="FACES")
        mesh.to_mesh(item.data)
        mesh.free()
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
        source = next((SOURCES / "props" / name).glob("scene.*"), None)
        if source and (name in names or not names and not (SOURCES / "ready" / f"{name}.glb").exists()):
            prepare(name, prop, source)
