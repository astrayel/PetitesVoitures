"""Carrosseries générées -> /Saved/Assets/ready_cars : blender -b -P Tools/cars/shells.py [-- id ...]

Oriente la voiture vers +X, repère ses quatre roues, les retire et mesure son châssis dans Tools/cars/fit.json, que cars.py reprend.
Origine du maillage : milieu des essieux, à la hauteur des moyeux ; échelle : la longueur de la classe.
"""
import json
import math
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

FIT = HERE / "fit.json"


def samples(item, count=60000):
    """Points de surface et normales, tirés au prorata des aires."""
    mesh = item.data
    mesh.calc_loop_triangles()
    vertices, corners = np.empty(len(mesh.vertices) * 3), np.empty(len(mesh.loop_triangles) * 3, int)
    mesh.vertices.foreach_get("co", vertices)
    mesh.loop_triangles.foreach_get("vertices", corners)
    faces = vertices.reshape(-1, 3)[corners.reshape(-1, 3)]
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    areas = np.linalg.norm(normals, axis=1)
    random = np.random.default_rng(1)
    pick = random.choice(len(faces), count, p=areas / areas.sum())
    u, v = random.random((2, count, 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    return faces[pick, 0] + u * (faces[pick, 1] - faces[pick, 0]) + v * (faces[pick, 2] - faces[pick, 0]), normals[pick] / areas[pick, None]


def axle(points, normals, front, side=0):
    """Vote de Hough : une bande de roulement a ses normales vers le moyeu, et touche le sol. Rend (x, rayon, votes, points) de l'essieu, ou de la roue d'un côté."""
    x, z, nx, nz = points[:, 0], points[:, 2], normals[:, 0], normals[:, 2]
    use = (np.abs(normals[:, 1]) < 0.45) & ((x > 0.08) if front else (x < -0.08)) & (nz > -0.985) & (np.abs(points[:, 1]) > 0.35 * np.abs(points[:, 1]).max()) & (points[:, 1] * side >= 0)
    radius = z[use] / (1 + nz[use])
    center = x[use] - radius * nx[use]
    good = (radius > 0.045) & (radius < 0.2) & (np.abs(center) < 0.5)
    votes, xs, rs = np.histogram2d(center[good], radius[good], bins=(125, 40), range=((-0.5, 0.5), (0.045, 0.2)))
    votes = sum(np.roll(votes, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1))
    i, j = np.unravel_index(votes.argmax(), votes.shape)
    near = good & (np.abs(center - (xs[i] + xs[i + 1]) / 2) < 0.014) & (np.abs(radius - (rs[j] + rs[j + 1]) / 2) < 0.009)
    return float(np.median(center[near])), float(np.median(radius[near])), int(near.sum()), points[use][near]


def hub(points, normals, wheel, front, side):
    """Une roue seule : (x, rayon, bord intérieur, côté). La reconstruction décale un peu la gauche de la droite."""
    x, r, votes, tread = axle(points, normals, front, side)
    if votes < 120 or abs(x - wheel[0]) > 0.08 or not 0.75 < r / wheel[1] < 1.33:
        x, r = wheel[:2]
    # Le flanc intérieur : on avance vers la caisse tant que des points font le tour du pneu.
    dx, dz, y = points[:, 0] - x, points[:, 2] - r, points[:, 1] * side
    reach = np.hypot(dx, dz)
    ring = (reach > r * 0.72) & (reach < r * 1.12)
    around = lambda low: len(np.unique((np.arctan2(dz, dx)[ring & (y > low) & (y < low + 0.016)] * 12 / np.pi).astype(int))) / 23
    steps = np.arange(np.percentile(y[ring], 99) - 0.016, 0.05, -0.004)
    full = [low for low in steps if around(low) > 0.7]
    return x, r, float(min(full, default=np.percentile(wheel[3][:, 1] * side, 60))), side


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


def textures(name, material):
    """Images de la carrosserie vers textures/<id>, où import_unreal.py les prend ; relief converti au sens d'Unreal (vert inversé)."""
    folder = prepare.SOURCES / "textures" / name
    folder.mkdir(parents=True, exist_ok=True)
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    def image(pin):
        while pin.links:
            node = pin.links[0].from_node
            if node.type == "TEX_IMAGE":
                return node.image
            pin = next((i for i in node.inputs if i.is_linked), node.inputs[0])

    for role, pin in (("color", "Base Color"), ("arm", "Roughness"), ("normal", "Normal")):
        picture = image(shader.inputs[pin])
        if not picture:
            print("SANS TEXTURE", name, role, flush=True)
            continue
        if role == "normal":
            pixels = np.empty(len(picture.pixels), np.float32)
            picture.pixels.foreach_get(pixels)
            pixels[1::4] = 1 - pixels[1::4]
            picture.pixels.foreach_set(pixels)
        picture.file_format = "PNG"
        picture.save(filepath=str(folder / f"{role}.png"))


def shell(name, length, source, nose_right):
    item = prepare.merge(source)
    prepare.level(item)
    points = [v.co for v in item.data.vertices]
    yaw = prepare.square_up(points[::max(1, len(points) // 2000)])
    item.data.transform(Matrix.Rotation(yaw, 4, "Z"))
    points, _ = samples(item, 20000)
    span = points.max(0) - points.min(0)
    # La longueur sur X, le nez vers +X : dans l'image il est tourné vers l'observateur, -Y de Blender.
    item.data.transform(Matrix.Rotation(math.radians(90 if span[1] > span[0] else 0 if nose_right else 180), 4, "Z"))
    points, normals = samples(item)
    low, high = points.min(0), points.max(0)
    scale = 1 / (high[0] - low[0])
    move = Matrix.Scale(scale, 4) @ Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -np.percentile(points[:, 2], 0.2)))
    item.data.transform(move)
    points = (points - [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, np.percentile(points[:, 2], 0.2)]) * scale

    wheels = [axle(points, normals, front) for front in (True, False)]
    fit = {"votes": [w[2] for w in wheels]}
    found = min(fit["votes"]) > 250 and 0.35 < wheels[0][0] - wheels[1][0] < 0.85 and 0.6 < wheels[0][1] / wheels[1][1] < 1.6
    radius = float(np.mean([w[1] for w in wheels])) if found else 0.1
    middle = (wheels[0][0] + wheels[1][0]) / 2 if found else 0.0
    if found:
        mesh = bmesh.new()
        mesh.from_mesh(item.data)
        hubs = [hub(points, normals, wheel, front, side) for wheel, front in zip(wheels, (True, False)) for side in (-1, 1)]
        inner, outer = float(np.mean([h[2] for h in hubs])), float(np.percentile(np.abs(np.concatenate([w[3][:, 1] for w in wheels])), 97))

        def inside(vertex, margin):
            x, y, z = vertex.co
            return any(y * side > near - 0.012 and math.hypot(x - at, z - r) < r * margin for at, r, near, side in hubs)

        gone = {v for v in mesh.verts if inside(v, 1.1)}
        bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if all(v in gone for v in f.verts)], context="FACES")
        # Lambeaux de pneu détachés de la caisse.
        bmesh.ops.delete(mesh, geom=[v for part in list(islands(mesh)) if all(inside(v, 1.4) for v in part) for v in part], context="VERTS")
        mesh.to_mesh(item.data)
        mesh.free()
        fit.update(wheelRadius=round(radius * length, 2), halfWheelBase=round((wheels[0][0] - wheels[1][0]) / 2 * length, 2),
                   halfTrack=round((inner + outer) / 2 * length, 2), wheelWidth=round((outer - inner) * length, 2))
    item.data.transform(Matrix.Scale(length / 100, 4) @ Matrix.Translation((-middle, 0, -radius)))
    textures(name, item.data.materials[0])
    prepare.export(item, name, "ready_cars")
    print("PRET" if found else "SANS ROUES", name, fit, flush=True)
    return fit


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fits = json.loads(FIT.read_text()) if FIT.exists() else {}
    for ident, (_, kind, *_) in cars.CARS.items():
        origin = prepare.SOURCES / "props" / ident / "scene.glb"
        if origin.exists() and (ident in names or not names and not (prepare.SOURCES / "ready_cars" / f"{ident}.glb").exists()):
            fits[ident] = shell(ident, cars.CLASSES[kind]["length"], origin, ident in cars.NOSE_RIGHT)
    FIT.write_text(json.dumps(dict(sorted(fits.items())), indent="\t") + "\n")
    cars.write()
