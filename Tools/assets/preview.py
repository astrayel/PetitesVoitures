"""Planche de contrôle des objets prêts, façade vers la caméra : blender -b -P Tools/assets/preview.py -- planche.png [Nom ...]

« cars » pour seul nom : les carrosseries, avec des roues témoins aux cotes de leur fiche."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
target, *names = sys.argv[sys.argv.index("--") + 1:]
CARS = names == ["cars"]
READY = ROOT / "Saved" / "Assets" / ("ready_cars" if CARS else "ready")
COLUMNS = 8

bpy.ops.wm.read_factory_settings(use_empty=True)
files = [READY / f"{name}.glb" for name in names if not CARS] or sorted(f for f in READY.glob("*.glb") if not f.stem.startswith("wheel_"))
for index, file in enumerate(files):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(file))
    if CARS:
        car = json.loads((ROOT / "Content" / "Cars" / f"{file.stem}.json").read_text(encoding="utf-8"))
        chassis = car["chassis"]
        for x, y in ((x, y) for x in (-1, 1) for y in (-1, 1)):
            bpy.ops.mesh.primitive_cylinder_add(radius=chassis["wheelRadius"] / 100, depth=car["wheelWidth"] / 100, rotation=(math.radians(90), 0, 0),
                                                location=(x * chassis["halfWheelBase"] / 100, y * chassis["halfTrack"] / 100, 0))
    column, row = index % COLUMNS, index // COLUMNS
    text = bpy.data.objects.new("Label", bpy.data.curves.new("Label", "FONT"))
    text.data.body, text.data.size, text.data.align_x = file.stem, 0.13, "CENTER"
    text.location, text.rotation_euler = (column * 1.3, -0.6, -row * 1.55 - 0.12), (math.radians(90), 0, 0)
    bpy.context.collection.objects.link(text)
    for item in set(bpy.data.objects) - before - {text}:
        if item.type == "MESH":
            size = 0.42 if CARS else max(item.dimensions)
            # Façade (+X) tournée vers la caméra (-Y), avec un léger trois-quarts.
            item.matrix_world = (Matrix.Translation((column * 1.3, 0, -row * 1.55)) @ Matrix.Rotation(0.3, 4, "X") @ Matrix.Rotation(math.radians(-60), 4, "Z")
                                 @ Matrix.Scale(1 / size, 4) @ item.matrix_world)

scene = bpy.context.scene
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.85, 1)
scene.view_settings.view_transform = "Standard"
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.rotation_euler = 2.5, (0.8, 0.2, 0.6)
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
rows = (len(files) + COLUMNS - 1) // COLUMNS
width, height = COLUMNS * 1.3, rows * 1.55
camera.data.type, camera.data.ortho_scale = "ORTHO", max(width, height)
camera.location, camera.rotation_euler = ((COLUMNS - 1) * 0.65, -50, 0.6 - (rows - 1) * 0.775), (math.radians(90), 0, 0)
for item in (sun, camera):
    scene.collection.objects.link(item)
scene.camera = camera
scene.render.resolution_x, scene.render.resolution_y = 1800, round(1800 * height / width)
scene.render.filepath = str(Path(target).resolve())
bpy.ops.render.render(write_still=True)
