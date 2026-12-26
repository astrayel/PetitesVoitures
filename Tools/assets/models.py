"""Objets trop ajourés pour être reconstruits depuis une image, modélisés ici : cotes en mètres, façade vers -Y, base au sol.

"model" dans props.json nomme la fonction ; prepare.py l'appelle.
"""
import math
import random

import bpy
from mathutils import Euler, Vector

COLORS = {  # couleur linéaire, rugosité, métal
    "bamboo": ((0.42, 0.22, 0.07), 0.55, 0), "brass": ((0.6, 0.38, 0.12), 0.3, 1), "paper_red": ((0.55, 0.02, 0.02), 0.6, 0),
    "paper_white": ((0.8, 0.77, 0.7), 0.6, 0), "corn": ((0.85, 0.7, 0.38), 0.8, 0), "corn_dark": ((0.6, 0.33, 0.08), 0.7, 0),
    "stone": ((0.46, 0.38, 0.26), 0.85, 0), "trim": ((0.62, 0.55, 0.42), 0.8, 0), "slate": ((0.06, 0.07, 0.09), 0.6, 0),
    "window": ((0.03, 0.05, 0.08), 0.15, 0), "door": ((0.12, 0.05, 0.02), 0.6, 0), "dial": ((0.8, 0.8, 0.75), 0.4, 0),
}


def paint(item, *names):
    for name in names:
        material = bpy.data.materials.get(name)
        if not material:
            material = bpy.data.materials.new(name)
            material.use_nodes = True
            color, rough, metal = COLORS[name]
            inputs = material.node_tree.nodes["Principled BSDF"].inputs
            inputs["Base Color"].default_value, inputs["Roughness"].default_value, inputs["Metallic"].default_value = (*color, 1), rough, metal
        item.data.materials.append(material)
    return item


def shape(kind, name, smooth=False, **options):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**options)
    item = paint(bpy.context.object, name)
    if smooth:
        bpy.ops.object.shade_smooth()
    return item


def box(name, x, y, z, sx, sy, sz):
    """Pavé centré en x, y et posé à la hauteur z."""
    return shape("cube", name, size=1, location=(x, y, z + sz / 2), scale=(sx, sy, sz))


def lathe(name, z, low, high, height, sides=32, **options):
    return shape("cone", name, vertices=sides, radius1=low, radius2=high, depth=height, location=(0, 0, z + height / 2), **options)


def ring(name, z, radius, thick):
    return shape("torus", name, True, major_radius=radius, minor_radius=thick, major_segments=48, minor_segments=8, location=(0, 0, z))


def rod(name, points, thick):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", thick, 1
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for point, place in zip(line.points, points):
        point.co = (*place, 1)
    item = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(item)
    return paint(item, name)


def bird_cage():
    radius, wall, dome = 0.15, 0.24, 0.13
    lathe("bamboo", 0, radius + 0.012, radius + 0.012, 0.022, 48)
    for z in (0.03, 0.11, 0.19, wall + 0.02):
        ring("bamboo", z, radius, 0.0035)
    arch = [(radius * math.cos(a), wall + 0.02 + dome * math.sin(a)) for a in (math.pi / 2 * k / 8 for k in range(9))]
    for k in range(32):
        c, s = math.cos(math.tau * k / 32), math.sin(math.tau * k / 32)
        rod("bamboo", [(r * c, r * s, z) for r, z in [(radius, 0.02), *arch]], 0.002)
    lathe("bamboo", wall + dome + 0.012, 0.024, 0.012, 0.02)
    rod("brass", [(0.026 * math.sin(a), 0, wall + dome + 0.056 - 0.026 * math.cos(a)) for a in (math.radians(20 * k) for k in range(15))], 0.0025)
    rod("bamboo", [(-radius, 0.02, 0.13), (radius, 0.02, 0.13)], 0.005)
    box("bamboo", 0, -radius - 0.003, 0.03, 0.09, 0.006, 0.006)
    box("bamboo", 0, -radius - 0.003, 0.13, 0.09, 0.006, 0.006)
    for x in (-0.042, 0.042):
        box("bamboo", x, -radius - 0.003, 0.03, 0.006, 0.006, 0.106)


def popcorn():
    height, low, high, sides = 0.17, 0.055, 0.08, 48
    bucket = lathe("paper_white", 0, low, high, height, sides, end_fill_type="NOTHING")
    paint(bucket, "paper_red")
    for face in bucket.data.polygons:
        face.material_index = int((math.atan2(face.center.y, face.center.x) % math.tau) / math.tau * 16) % 2
    bpy.ops.object.modifier_add(type="SOLIDIFY")
    bucket.modifiers[-1].thickness = 0.002
    lathe("paper_white", 0.001, low, low, 0.002, sides)
    ring("paper_white", height, high, 0.0025)
    lathe("corn_dark", height - 0.03, high * 0.9, high * 0.93, 0.02, sides)
    draw = random.Random(3)
    for k in range(120):
        far, angle = math.sqrt((k + 0.5) / 120), k * 2.39996
        place = Vector((far * 0.068 * math.cos(angle), far * 0.068 * math.sin(angle), height - 0.006 + 0.04 * (1 - far * far)))
        for _ in range(4):
            puff = Vector(draw.uniform(-0.0055, 0.0055) for _ in range(3))
            shape("ico_sphere", "corn" if draw.random() < 0.88 else "corn_dark", True, subdivisions=2, radius=draw.uniform(0.0055, 0.008),
                  location=place + puff, rotation=Euler(draw.uniform(0, 3) for _ in range(3)))


def roof(x, y, z, sx, sy, height, ridge):
    """Toit à croupes : faîte de longueur `ridge` selon x."""
    data = bpy.data.meshes.new("roof")
    corners = [(x + a * sx / 2, y + b * sy / 2, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    data.from_pydata([*corners, (x - ridge / 2, y, z + height), (x + ridge / 2, y, z + height)], [], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)])
    item = bpy.data.objects.new("roof", data)
    bpy.context.collection.objects.link(item)
    return paint(item, "slate")


def windows(x, y, z, count, gap, front, w=1.1, h=2.0):
    """Rangée de fenêtres encadrées, sur une façade tournée vers `front` = (0, ±1) ou (±1, 0)."""
    for k in range(count):
        shift = (k - (count - 1) / 2) * gap
        cx, cy = (x + shift, y) if front[1] else (x, y + shift)
        for name, grow, out in (("trim", 0.35, 0.12), ("window", 0, 0.2)):
            size = (w + grow, out) if front[1] else (out, w + grow)
            box(name, cx, cy, z - grow / 2, *size, h + grow)
        size = (0.08, 0.26) if front[1] else (0.26, 0.08)
        box("trim", cx, cy, z, *size, h)
        size = (w, 0.26) if front[1] else (0.26, w)
        box("trim", cx, cy, z + h * 0.62, *size, 0.08)


def town_hall():
    """Mairie : corps à deux étages, avant-corps à beffroi et horloge ; cotes d'un vrai bâtiment, réduites par le circuit."""
    box("trim", 0, 0, 0, 24.6, 12.6, 0.8)
    box("stone", 0, 0, 0.8, 24, 12, 8.6)
    for z in (5, 9.2):
        box("trim", 0, 0, z, 24.4, 12.4, 0.3)
    roof(0, 0, 9.5, 25, 13, 4.6, 14)
    for side in (-1, 1):
        for z in (1.9, 6.2):
            windows(side * 7.6, -6, z, 4, 2.1, (0, -1))
            windows(side * 12, 0, z, 4, 2.6, (side, 0))
        for x in (3.6, 11.9):
            box("trim", side * x, -6, 0.8, 0.5, 0.4, 8.6)
        box("stone", side * 6.5, 2.5, 11, 1, 1.4, 4)
        box("trim", side * 6.5, 2.5, 15, 1.2, 1.6, 0.25)
    for z in (1.9, 6.2):
        windows(0, 6, z, 9, 2.4, (0, 1))
    box("stone", 0, -5.2, 0.8, 6, 3.6, 10.2)
    box("trim", 0, -5.2, 11, 6.5, 4.1, 0.35)
    windows(0, -7, 6.2, 3, 1.7, (0, -1), 1.0, 2.6)
    for k in range(4):
        box("trim", 0, -7.4 - 0.35 * (3 - k), 0, 4.4, 1.2, 0.2 * (k + 1))
    box("trim", 0, -7, 0.8, 2.6, 0.3, 3.4)
    box("door", 0, -7, 0.8, 1.9, 0.45, 2.9)
    box("stone", 0, -5, 11.3, 4, 3.6, 6.2)
    box("trim", 0, -5, 17.5, 4.5, 4.1, 0.35)
    for front in ((0, -1), (0, 1), (1, 0), (-1, 0)):
        x, y = front[0] * 2, -5 + front[1] * 1.8
        turn = (math.pi / 2, 0, 0) if front[1] else (0, math.pi / 2, 0)
        for name, radius, deep in (("trim", 1.25, 0.2), ("dial", 1.05, 0.3)):
            shape("cylinder", name, vertices=32, radius=radius, depth=deep, location=(x, y, 15.4), rotation=turn)
        for w, h, dx, dz in ((0.1, 0.8, 0, 0.35), (0.55, 0.1, 0.22, 0)):
            size = (w, 0.36, h) if front[1] else (0.36, w, h)
            box("slate", x + (dx if front[1] else 0), y + (0 if front[1] else dx), 15.4 + dz - h / 2, *size)
        windows(x, y, 11.9, 1, 1, front, 0.9, 1.5)
    for a in (-1, 1):
        for b in (-1, 1):
            box("trim", a * 1.3, -5 + b * 1.2, 17.85, 0.4, 0.4, 2)
    box("trim", 0, -5, 19.85, 3.4, 3.2, 0.3)
    roof(0, -5, 20.15, 3.6, 3.4, 4.4, 0.02)
    lathe("brass", 24.3, 0.08, 0.03, 1.6, 8).location.y = -5


def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    globals()[name]()
