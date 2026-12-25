"""Aperçu d'un GLB sur trois angles : blender -b -P Tools/preview_mesh.py -- objet.glb apercu.png"""
import math
import sys

import bpy
from mathutils import Matrix, Vector

source, target = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low, high = (Vector(f(c[i] for c in corners) for i in range(3)) for f in (min, max))
size = max(high - low)
print("MESH", sum(len(o.data.polygons) for o in meshes), "faces, dimensions", tuple(round(v, 3) for v in high - low))

for i, yaw in enumerate((-0.6, 0.9, 2.9)):
    place = Matrix.Translation((i * size * 1.35, 0, 0)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Translation(-(low + high) / 2)
    for o in meshes:
        clone = o.copy()
        bpy.context.collection.objects.link(clone)
        clone.parent = None
        clone.matrix_world = place @ o.matrix_world
for o in meshes:
    o.hide_render = True

scene = bpy.context.scene
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.85, 0.9, 1)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.rotation_euler = 3, (0.8, 0.2, 0.6)
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
camera.data.type, camera.data.ortho_scale = "ORTHO", size * 4.2
camera.location, camera.rotation_euler = (size * 1.35, -size * 6, size * 2.4), (math.radians(68), 0, 0)
for o in (sun, camera):
    scene.collection.objects.link(o)
scene.camera = camera
scene.render.resolution_x, scene.render.resolution_y = 1500, 560
scene.render.filepath = target
bpy.ops.render.render(write_still=True)
