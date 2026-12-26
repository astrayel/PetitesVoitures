"""Voitures tirées des packs Fab (cars.BASES) -> Saved/Assets/ready_cars : blender -b -P Tools/cars/bases.py [-- id ...], après extract.py.

La caisse garde ses panneaux, vitres, chromes et feux, ramenés aux matières de trim.json ; habitacle, moteur et roues d'origine partent :
comme sur une vraie carrosserie RC, les vitres sont opaques et les roues sont les nôtres.
"""
import json
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "assets")]
import cars
import prepare
import shells

SOURCE = prepare.SOURCES / "fabcars"
# Mot trouvé dans le nom de l'emplacement -> matière ; None : retiré. Le premier qui convient l'emporte.
KINDS = (("_inner", None), ("interior", None), ("engine", None), ("license", None), ("branding", None), ("carpaint", "paint"), ("veh_paint", "paint"), ("window", "glass"), ("windshield", "glass"),
         ("glasssmoked", "glass"), ("lightbar", "amber"), ("amber", "amber"), ("red", "tail"), ("chrome", "chrome"), ("steel", "chrome"), ("mirror", "chrome"), ("veh_glass", None), ("light", "lamp"), ("glass", "glass"))


def kind(label, skin):
    if skin and skin in label:
        return "skin"
    return next((value for key, value in KINDS if key in label.lower()), "black")


def load(names):
    before = set(bpy.data.objects)
    for name in names:
        bpy.ops.import_scene.fbx(filepath=str(SOURCE / f"{name.rsplit('/', 1)[-1]}.fbx"))
    return prepare.fuse([item for item in bpy.data.objects if item not in before and item.type == "MESH"])


def rounds(mesh):
    """Pneus d'une voiture d'un seul tenant : dans chaque coin, le plus gros morceau rond vu de côté et posé au sol."""
    span = [max(v.co[i] for v in mesh.verts) - min(v.co[i] for v in mesh.verts) for i in range(3)]
    corners = {}
    for part in shells.islands(mesh):
        points = np.array([v.co for v in part])
        low, high = points.min(0), points.max(0)
        size, middle = high - low, (low + high) / 2
        if abs(size[0] - size[2]) < 0.04 * size[0] and 0.09 < size[0] / span[0] < 0.3 and low[2] < 0.04 * span[0] and size[1] < 0.9 * size[0] and len(part) > 60:
            corner = middle[0] > 0, middle[1] > 0
            if corner not in corners or size[0] > corners[corner][1] - corners[corner][0]:
                corners[corner] = low[0], high[0], low[1], high[1]
    return corners


def convert(ident, base):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    slots, skin = json.loads((SOURCE / "slots.json").read_text()), base.get("skin")
    item = load(base["meshes"])
    turn = Matrix.Rotation(np.radians(base.get("turn", 0)), 4, "Z")
    item.data.transform(turn)
    name = lambda material: material.name.rsplit(".", 1)[0] if material.name[-4:-3] == "." else material.name
    kinds = [kind(name(m) if skin and skin in name(m) else slots.get(name(m), name(m)), skin) for m in item.data.materials]
    skins = [m for m, k in zip(item.data.materials, kinds) if k == "skin"]

    mesh = bmesh.new()
    mesh.from_mesh(item.data)
    if "wheels" in base:
        tyres = {}
        for path in base["wheels"]:
            wheel = load([path])
            points = np.array([turn @ v.co for v in wheel.data.vertices])
            low, high = points.min(0), points.max(0)
            tyres[low[0] > 0, low[1] + high[1] > 0] = low[0], high[0], low[1], high[1]
            bpy.data.objects.remove(wheel)
    else:
        tyres = rounds(mesh)
        for x0, x1, y0, y1 in tyres.values():
            radius, side = (x1 - x0) / 2, 1 if y0 + y1 > 0 else -1
            near = min(y0 * side, y1 * side) - 0.1 * radius
            inside = lambda v: v.co.y * side > near and np.hypot(v.co.x - (x0 + x1) / 2, v.co.z - radius) < radius * 1.03
            bmesh.ops.delete(mesh, geom=[v for part in list(shells.islands(mesh)) if all(inside(v) for v in part) for v in part], context="VERTS")
    if not {front for front, _ in tyres} == {True, False}:
        print("SANS ROUES", ident, tyres, flush=True)
        return
    bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if kinds[f.material_index] is None], context="FACES")

    # Une matière par genre, dans l'ordre où elles apparaissent.
    order = list(dict.fromkeys(k for k in kinds if k))
    places = [order.index(kinds[face.material_index]) for face in mesh.faces]
    mesh.to_mesh(item.data)
    mesh.free()
    item.data.materials.clear()
    for key in order:
        item.data.materials.append(bpy.data.materials.new(key))
    item.data.polygons.foreach_set("material_index", places)

    points = np.array([v.co for v in item.data.vertices])
    low, high = points.min(0), points.max(0)
    form = cars.CLASSES[cars.CARS[ident][1]]
    length = form["length"] * (0.48 / max((high[1] - low[1]) / (high[0] - low[0]), 0.8 * (high[2] - low[2]) / (high[0] - low[0]))) ** (1 / 3)
    scale = length / (high[0] - low[0])
    middle = {front: np.mean([(x0 + x1) / 2 for (f, _), (x0, x1, _, _) in tyres.items() if f == front]) for front in (True, False)}
    stock = np.mean([x1 - x0 for x0, x1, _, _ in tyres.values()]) / 2 * scale
    outer = np.mean([max(abs(y0), abs(y1)) for _, _, y0, y1 in tyres.values()]) * scale
    # Roues de la classe : plus grandes que l'origine, elles soulèvent la caisse et débordent.
    radius = max(stock, base.get("radius", 0))
    width = form["width"] * radius / form["wheelRadius"]
    fit = {"length": round(float(length), 1), "wheelRadius": round(float(radius), 2), "halfWheelBase": round(float((middle[True] - middle[False]) / 2 * scale), 2),
           "halfTrack": round(float(outer - width / 2 + 1.1 * (radius - stock)), 2), "wheelWidth": round(float(width), 2)}
    if radius == stock:
        # Les passages d'origine conviennent : caisse basse, débattement et braquage montrés plus courts.
        fit.update(ride=0.15, bump=0.5, lock=18)
    lift = 1.3 * (radius - stock)
    item.data.transform(Matrix.Translation((0, 0, (lift - stock) / 100)) @ Matrix.Scale(scale / 100, 4) @ Matrix.Translation((-(middle[True] + middle[False]) / 2, 0, -min(0, low[2]))))
    keep = [i for i, key in enumerate(order) if key in ("paint", "skin")]
    shells.open_arches(item, fit, lambda loop, _: loop.face.material_index in keep)
    if skins:
        shells.textures(ident, skins[0], {role: SOURCE / name(skins[0]) / f"{role}.png" for role in ("color", "arm", "normal")}, base["hue"])
        # L'image accompagne le maillage, pour les vignettes.
        look = item.data.materials[order.index("skin")]
        look.use_nodes = True
        picture = look.node_tree.nodes.new("ShaderNodeTexImage")
        picture.image = bpy.data.images.load(str(prepare.SOURCES / "textures" / ident / "color.png"))
        look.node_tree.links.new(picture.outputs["Color"], look.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    prepare.export(item, ident, "ready_cars", keep=[key for key in order if key != "skin"])
    print("PRET", ident, fit, flush=True)
    return fit


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fits = json.loads(shells.FIT.read_text()) if shells.FIT.exists() else {}
    for ident, base in cars.BASES.items():
        if ident in names or not names and not (prepare.SOURCES / "ready_cars" / f"{ident}.glb").exists():
            fits[ident] = convert(ident, base) or fits.get(ident)
    shells.save(fits)
