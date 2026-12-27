"""Roues modélisées : blender -b -P Tools/cars/wheels.py. Un pneu (profil + sculpture) et une jante par modèle.

Résultat dans Saved/Assets/ready_cars/<id>.glb : axe selon Y, jante visible vers +Y, matériaux « rubber », « rim » (peinte par le joueur) et « chrome ».
"""
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

TARGET = Path(__file__).resolve().parents[2] / "Saved" / "Assets" / "ready_cars"
# identifiant : (rayon, largeur, rayon de jante, sculpture, jante) en cm, aux proportions de sa classe
WHEELS = {
    "wheel_knobby": (4.4, 4.6, 2.6, "knobs", "dish"),
    "wheel_rally": (3.7, 3.4, 2.5, "gravel", "ten"),
    "wheel_slick": (3.3, 3.8, 2.45, "slick", "double"),
    "wheel_monster": (6.2, 6.5, 3.3, "chevrons", "beadlock"),
    "wheel_retro": (3.6, 3.0, 2.3, "ribs", "hubcap"),
    "wheel_toy": (4.0, 3.8, 2.6, "gravel", "star"),
    "wheel_turbine": (3.6, 3.7, 2.6, "slick", "turbine"),
    "wheel_mesh": (3.6, 3.6, 2.6, "ribs", "mesh"),
    "wheel_paddle": (4.6, 5.0, 2.5, "paddles", "holes"),
    "wheel_wire": (3.7, 2.8, 2.75, "ribs", "wire"),
    # Tirée d'un modèle démontable par bases.py.
    "wheel_petal": (5.8, 4.4, 0, None, None),
}
# Partagé avec import_unreal.py ; "cover" : part peinte par le joueur.
MATERIALS = json.loads((Path(__file__).with_name("trim.json")).read_text())
TURNS = 72


class Wheel:
    def __init__(self):
        self.mesh = bmesh.new()

    def revolve(self, profile, slot, turns=TURNS):
        """profile : (rayon, y) parcouru du flanc intérieur au flanc extérieur."""
        rings = [[self.mesh.verts.new((r * math.cos(a), y, r * math.sin(a))) for r, y in profile] for a in (math.tau * k / turns for k in range(turns))]
        for one, two in zip(rings, rings[1:] + rings[:1]):
            for i in range(len(profile) - 1):
                if profile[i][0] > 1e-4 or profile[i + 1][0] > 1e-4:
                    corners = [one[i], one[i + 1], two[i + 1], two[i]]
                    self.face(corners, slot)

    def face(self, corners, slot):
        try:
            self.mesh.faces.new(corners).material_index = slot
        except ValueError:
            pass

    def prism(self, outline, low, high, slot, place, inset=0.0):
        """Contour convexe (u, v) extrudé de low à high selon la normale du repère `place`, sommet rétréci de `inset`."""
        middle = sum((Vector((*p, 0)) for p in outline), Vector()) / len(outline)
        bottom = [self.mesh.verts.new(place @ Vector((u, v, low))) for u, v in outline]
        top = [self.mesh.verts.new(place @ (Vector((u, v, high)) + (middle - Vector((u, v, 0))).normalized() * inset)) for u, v in outline]
        self.face(top, slot)
        self.face(bottom[::-1], slot)
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            self.face([bottom[i], bottom[j], top[j], top[i]], slot)

    def tread(self, angle, y, radius, along, across, height, twist=0.0, tilt=0.0):
        """Pavé posé sur la bande de roulement."""
        place = Matrix.Rotation(-angle, 4, "Y") @ Matrix.Translation((radius, y, 0)) @ Matrix.Rotation(tilt, 4, "Z") @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Rotation(twist, 4, "Z")
        a, b = along / 2, across / 2
        self.prism([(-a, -b), (a, -b), (a, b), (-a, b)], -0.2, height, 0, place, 0.08)

    def spoke(self, angle, points, front, back, slot=1, inset=0.06):
        """Rayon de contour (rayon, latéral), entre les plans y = back et y = front."""
        place = Matrix.Rotation(-angle, 4, "Y") @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
        self.prism(points, back, front, slot, place, inset)

    def save(self, name):
        bmesh.ops.remove_doubles(self.mesh, verts=self.mesh.verts, dist=1e-4)
        bmesh.ops.recalc_face_normals(self.mesh, faces=self.mesh.faces)
        data = bpy.data.meshes.new(name)
        self.mesh.to_mesh(data)
        self.mesh.free()
        for key in MATERIALS:
            data.materials.append(bpy.data.materials[key])
        item = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(item)
        item.data.transform(Matrix.Scale(0.01, 4))
        bpy.ops.object.select_all(action="DESELECT")
        item.select_set(True)
        bpy.context.view_layer.objects.active = item
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
        TARGET.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(TARGET / f"{name}.glb"), use_selection=True, export_apply=True, export_animations=False)
        print("PRET", name, len(item.data.polygons), "faces", flush=True)
        return item


def tyre(w, radius, width, inner, kind):
    half, depth = width / 2, {"knobs": 0.5, "chevrons": 0.75, "paddles": 0.9, "gravel": 0.28}.get(kind, 0.0)
    crown = radius - depth
    shoulder = min(0.9, (radius - inner) * 0.5) * (0.35 if kind == "slick" else 0.8)
    side = [(inner - 0.12, half * 0.8), (inner + 0.05, half * 0.93), (inner + (crown - inner) * 0.45, half)]
    arc = [(crown - shoulder + shoulder * math.sin(a), half - shoulder + shoulder * math.cos(a)) for a in (math.pi / 2 * k / 5 for k in range(6))]
    flank = side + arc
    grooves = []
    if kind == "ribs":
        for y in (0.45, 0.15):
            grooves += [(crown, half * (y + 0.09)), (crown - 0.14, half * (y + 0.05)), (crown - 0.14, half * (y - 0.05)), (crown, half * (y - 0.09))]
    outer = flank + grooves
    w.revolve([(r, -y) for r, y in outer] + [(r, y) for r, y in reversed(outer)], 0)
    if kind == "knobs":
        for k in range(20):
            a = math.tau * k / 20
            for j, y in enumerate((-0.72, -0.25, 0.25, 0.72)):
                w.tread(a + (j % 2) * math.pi / 20, y * half, crown, 0.72, width * 0.17, depth, tilt=0.35 * y if abs(y) > 0.5 else 0)
    elif kind == "gravel":
        for k in range(26):
            a = math.tau * k / 26
            for y, twist in ((-0.62, 0.5), (0, 0), (0.62, -0.5)):
                w.tread(a + (math.pi / 26 if y == 0 else 0), y * half, crown, 0.5, width * 0.24, depth, twist)
    elif kind == "chevrons":
        for k in range(16):
            for side_, shift in ((-1, 0), (1, 0.5)):
                w.tread(math.tau * (k + shift) / 16, side_ * half * 0.46, crown, 0.85, width * 0.52, depth, side_ * 0.62)
    elif kind == "paddles":
        for k in range(18):
            w.tread(math.tau * k / 18, 0, crown, 0.42, width * 0.86, depth)


def rim(w, inner, width, kind):
    half = width / 2
    face = half * (0.55 if kind in ("dish", "beadlock") else 0.72)
    lip = half * 0.9
    w.revolve([(inner - 0.1, -lip), (inner + 0.08, -lip * 0.97), (inner - 0.25, -lip * 0.8), (inner - 0.3, lip * 0.75), (inner + 0.08, lip * 0.92), (inner + 0.05, lip), (inner - 0.12, lip * 0.99), (inner - 0.4, lip * 0.72), (inner - 0.42, -lip * 0.8), (inner - 0.1, -lip)], 1)
    edge, hub = inner - 0.32, inner * 0.2
    plate = lambda holes=0: w.revolve([(0, face - 0.35), (edge, face - 0.35), (edge, face - 0.1), (inner * 0.75, face - 0.15), (inner * 0.45, face + 0.1), (hub, face + 0.15), (0, face + 0.15)], 1)

    def around(count, points, front=face, back=face - 0.4, shift=0.0, **options):
        for k in range(count):
            w.spoke(math.tau * (k + shift) / count, points, front, back, **options)

    if kind == "ten":
        around(10, [(hub * 0.8, -0.16), (edge + 0.05, -0.2), (edge + 0.05, 0.2), (hub * 0.8, 0.16)])
    elif kind == "double":
        for shift in (-0.17, 0.17):
            around(5, [(hub * 0.7, -0.1), (edge + 0.05, -0.13), (edge + 0.05, 0.13), (hub * 0.7, 0.1)], shift=shift * 0.8)
    elif kind == "star":
        around(5, [(hub * 0.5, -inner * 0.24), (edge * 0.6, -inner * 0.2), (edge + 0.05, -inner * 0.34), (edge + 0.05, inner * 0.34), (edge * 0.6, inner * 0.2), (hub * 0.5, inner * 0.24)], inset=0.12)
    elif kind == "turbine":
        around(16, [(hub, -0.05), (edge + 0.05, 0.25), (edge + 0.05, 0.5), (hub, 0.13)], inset=0.03)
    elif kind == "mesh":
        for lean in (-0.55, 0.55):
            around(14, [(hub, -0.06), (edge + 0.05, lean - 0.07), (edge + 0.05, lean + 0.07), (hub, 0.06)], inset=0.02)
    elif kind == "wire":
        for front, lean in ((face, 0.35), (face - 0.12, -0.35), (-face, 0.35)):
            around(20, [(hub, -0.025), (edge + 0.05, lean - 0.025), (edge + 0.05, lean + 0.025), (hub, 0.025)], front, front - 0.06, slot=2, inset=0.0)
    else:
        plate()
    if kind == "beadlock":
        w.revolve([(edge, lip * 0.9), (inner + 0.3, lip * 0.95), (inner + 0.32, lip + 0.12), (edge, lip + 0.12), (edge, lip * 0.9)], 1)
        for k in range(16):
            a = math.tau * k / 16
            bolt(w, inner * math.cos(a), inner * math.sin(a), lip + 0.12, 0.13)
        around(6, [(hub, -0.3), (edge, -0.42), (edge, 0.42), (hub, 0.3)], face + 0.35, face - 0.2, inset=0.12)
    elif kind == "holes":
        for k in range(8):
            a = math.tau * k / 8
            disc(w, inner * 0.62 * math.cos(a), inner * 0.62 * math.sin(a), face - 0.08, inner * 0.13, 0.05, 0)
    elif kind == "hubcap":
        w.revolve([(inner * 0.62, face - 0.1), (inner * 0.58, face + 0.12), (inner * 0.35, face + 0.34), (inner * 0.12, face + 0.4), (0, face + 0.41)], 2, 48)
    if kind not in ("hubcap",):
        w.revolve([(0, -face), (hub, -face), (hub, face + 0.18), (hub * 0.8, face + 0.26), (0, face + 0.26)], 1, 32)
        bolt(w, 0, 0, face + 0.26, hub * 0.55)
        if kind not in ("wire", "turbine"):
            for k in range(5):
                a = math.tau * (k + 0.5) / 5
                bolt(w, hub * 1.35 * math.cos(a), hub * 1.35 * math.sin(a), face + 0.02, 0.09)
        w.revolve([(0, face * 0.2), (inner * 0.55, face * 0.2), (inner * 0.55, face * 0.05), (0, face * 0.05)], 2, 40)


def disc(w, x, z, y, radius, height, slot, sides=20):
    place = Matrix.Translation((x, y, z)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    w.prism([(radius * math.cos(math.tau * k / sides), radius * math.sin(math.tau * k / sides)) for k in range(sides)], -0.1, height, slot, place, radius * 0.15)


def bolt(w, x, z, y, radius):
    disc(w, x, z, y, radius, radius * 1.1, 2, 6)


bpy.ops.wm.read_factory_settings(use_empty=True)
for key, trim in MATERIALS.items():
    material = bpy.data.materials.new(key)
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    for pin, value in (("Base Color", (*trim["tint"], 1)), ("Roughness", trim["rough"]), ("Metallic", trim["metal"])):
        shader.inputs[pin].default_value = value
for ident, (radius, width, inner, tread, style) in WHEELS.items():
    if not style:
        continue
    wheel = Wheel()
    tyre(wheel, radius, width, inner, tread)
    rim(wheel, inner, width, style)
    wheel.save(ident)
