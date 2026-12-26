"""Vignettes du garage : blender -b -P Tools/cars/thumbs.py -> Content/Thumbs/<id>.png, pour les voitures, les roues et les finitions."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "assets")]
import cars
import shells
import wheels

TARGET = cars.ROOT / "Content" / "Thumbs"
# EPVFinish -> (rugosité, métal), comme dans APVCar::Dress.
FINISHES = {"Gloss": (0.25, 0), "Matte": (0.8, 0), "Metal": (0.35, 1), "Pearl": (0.2, 0.45), "Chrome": (0.04, 1)}


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("Ciel")
    scene.world.use_nodes = True
    sky, nodes = scene.world.node_tree.nodes["Background"], scene.world.node_tree
    # Un dégradé plutôt qu'un gris uni : les chromes ont quelque chose à refléter.
    ramp, split, place = nodes.nodes.new("ShaderNodeValToRGB"), nodes.nodes.new("ShaderNodeSeparateXYZ"), nodes.nodes.new("ShaderNodeTexCoord")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.05, 0.05, 0.06, 1), (1, 1, 1, 1)
    nodes.links.new(place.outputs["Generated"], split.inputs[0])
    nodes.links.new(split.outputs["Z"], ramp.inputs[0])
    nodes.links.new(ramp.outputs[0], sky.inputs[0])
    sky.inputs[1].default_value = 1.1
    sun = bpy.data.objects.new("Soleil", bpy.data.lights.new("Soleil", "SUN"))
    sun.data.energy, sun.rotation_euler = 3.5, (0.7, 0.2, 0.6)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type = "ORTHO"
    for item in (sun, camera):
        scene.collection.objects.link(item)
    scene.camera = camera
    return scene


def material(colour, roughness, metallic):
    out = bpy.data.materials.new("Matiere")
    out.use_nodes = True
    shader = out.node_tree.nodes["Principled BSDF"].inputs
    shader["Base Color"].default_value = (*colour, 1)
    shader["Roughness"].default_value, shader["Metallic"].default_value = roughness, metallic
    return out


def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(wheels.TARGET / f"{name}.glb"))
    bpy.context.view_layer.update()
    return [item for item in bpy.data.objects if item not in before and item.type == "MESH"]


def trimmed(label, paint):
    trim = wheels.MATERIALS[label]
    return material(paint if trim["cover"] else trim["tint"], trim["rough"], trim["metal"])


def wheel(name, place):
    for item in load(name):
        item.matrix_world = place @ item.matrix_world
        for slot in item.material_slots:
            slot.material = trimmed(slot.material.name.split(".")[0], (0.83, 0.83, 0.79))


def repaint(item, paint):
    """Le vert des panneaux prend la peinture d'origine, comme dans M_Car."""
    for slot in item.material_slots:
        label = slot.material.name.split(".")[0]
        if label in wheels.MATERIALS:
            slot.material = trimmed(label, paint)
        else:
            repicture(slot.material, paint)


def repicture(skin, paint):
    picture = shells.picture_of(skin, "Base Color")
    picture.scale(1024, 1024)
    pixels = np.empty(len(picture.pixels), np.float32)
    picture.pixels.foreach_get(pixels)
    pixels = pixels.reshape(-1, 4)
    panels = shells.painted(pixels[:, :3])
    pixels[panels, :3] = np.clip(pixels[panels, 1:2] / 0.665 * paint, 0, 1)
    picture.pixels.foreach_set(pixels.ravel())


def shoot(scene, name, size, view):
    """Cadre la scène au plus juste, vue selon `view`, et l'enregistre."""
    camera = scene.camera
    camera.rotation_euler = (-Vector(view)).to_track_quat("-Z", "Y").to_euler()
    turn = camera.rotation_euler.to_matrix().transposed()
    corners = np.array([turn @ (item.matrix_world @ Vector(corner)) for item in scene.objects if item.type == "MESH" for corner in item.bound_box])
    low, high = corners.min(0), corners.max(0)
    camera.location = turn.transposed() @ Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, high[2] + 1))
    camera.data.ortho_scale = 1.02 * max(high[0] - low[0], (high[1] - low[1]) * size[0] / size[1])
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(TARGET / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PRET", name, flush=True)


if __name__ == "__main__":
    fits = json.loads(shells.FIT.read_text())
    sources = {name: wheels.TARGET / f"{name}.glb" for name in [*cars.CARS, *wheels.WHEELS]}
    for name, source in sources.items():
        target = TARGET / f"{name}.png"
        if not source.exists() or target.exists() and target.stat().st_mtime > source.stat().st_mtime:
            continue
        scene = studio()
        if name in wheels.WHEELS:
            wheel(name, Matrix.Rotation(math.pi, 4, "Z"))
            shoot(scene, name, (192, 192), (0.55, -1, 0.25))
            continue
        data = json.loads((cars.ROOT / "Content" / "Cars" / f"{name}.json").read_text(encoding="utf-8"))
        chassis, paint = data["chassis"], data["paint"]
        for item in load(name):
            repaint(item, np.array([paint[key] / 255 for key in "rgb"]))
        radius, _, _, _, _ = (wheels.WHEELS[data["wheel"]])
        scale = Matrix.Diagonal((chassis["wheelRadius"] / radius, data["wheelWidth"] / wheels.WHEELS[data["wheel"]][1], chassis["wheelRadius"] / radius, 1))
        for x in (1, -1):
            for y in (1, -1):
                spot = Vector((x * chassis["halfWheelBase"], y * chassis["halfTrack"], -cars.clearance(fits.get(name, {}))[0])) / 100
                wheel(data["wheel"], Matrix.Translation(spot) @ Matrix.Rotation(0 if y > 0 else math.pi, 4, "Z") @ scale)
        shoot(scene, name, (288, 192), (0.8, -1, 0.55))
    for name, (roughness, metallic) in FINISHES.items():
        if not (TARGET / f"{name}.png").exists():
            scene = studio()
            bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32)
            bpy.ops.object.shade_smooth()
            bpy.context.object.data.materials.append(material((0.75, 0.05, 0.02) if name != "Chrome" else (0.85, 0.85, 0.85), roughness, metallic))
            shoot(scene, name, (192, 192), (0.3, -1, 0.35))
