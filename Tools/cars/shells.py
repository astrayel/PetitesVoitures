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


def base_color(item):
    """Couleur de la carrosserie en tout (u, v), réduite à une image de 512 points de côté environ."""
    picture = picture_of(item.data.materials[0], "Base Color")
    pixels = np.empty(len(picture.pixels), np.float32)
    picture.pixels.foreach_get(pixels)
    step = max(1, picture.size[0] // 512)
    pixels = pixels.reshape(picture.size[1], picture.size[0], -1)[::step, ::step, :3]
    height, width = pixels.shape[:2]
    return lambda uv: pixels[(uv[..., 1] % 1 * height).astype(int) % height, (uv[..., 0] % 1 * width).astype(int) % width]


def coordinates(item):
    uvs = np.empty(len(item.data.loops) * 2, np.float32)
    item.data.uv_layers.active.uv.foreach_get("vector", uvs)
    return uvs.reshape(-1, 2)


def samples(item, count=60000):
    """Points de surface, normales et (u, v), tirés au prorata des aires."""
    mesh = item.data
    mesh.calc_loop_triangles()
    vertices, corners = np.empty(len(mesh.vertices) * 3), np.empty(len(mesh.loop_triangles) * 3, int)
    mesh.vertices.foreach_get("co", vertices)
    mesh.loop_triangles.foreach_get("vertices", corners)
    faces = vertices.reshape(-1, 3)[corners.reshape(-1, 3)]
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    areas = np.linalg.norm(normals, axis=1)
    loops = np.empty(len(mesh.loop_triangles) * 3, int)
    mesh.loop_triangles.foreach_get("loops", loops)
    uvs = coordinates(item)[loops.reshape(-1, 3)]
    random = np.random.default_rng(1)
    pick = random.choice(len(faces), count, p=areas / areas.sum())
    u, v = random.random((2, count, 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    at = lambda corners: corners[pick, 0] + u * (corners[pick, 1] - corners[pick, 0]) + v * (corners[pick, 2] - corners[pick, 0])
    return at(faces), normals[pick] / areas[pick, None], at(uvs)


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
    # Le flanc intérieur : on avance vers la caisse tant que des points font le demi-tour du bas du pneu, que rien d'autre n'occupe.
    dx, dz, y = points[:, 0] - x, points[:, 2] - r, points[:, 1] * side
    reach = np.hypot(dx, dz)
    ring = (dz < 0) & (reach > r * 0.72) & (reach < r * 1.12)
    around = lambda low: len(np.unique((np.arctan2(dz, dx)[ring & (y > low) & (y < low + 0.016)] * 12 / np.pi).astype(int))) / 12
    edge = np.percentile(y[ring], 99)
    steps = np.arange(edge - 0.016, 0.55 * edge, -0.004)
    full = [low for low in steps if around(low) > 0.7]
    return x, r, float(min(full, default=0.7 * edge)), side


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


def textures(name, material, files=None, hue=None):
    """Images de la carrosserie vers textures/<id>, où import_unreal.py les prend ; relief converti au sens d'Unreal (vert inversé).

    files : images d'un pack, déjà au sens d'Unreal, dont la peinture de teinte hue (0 à 1) devient notre vert.
    """
    folder = prepare.SOURCES / "textures" / name
    folder.mkdir(parents=True, exist_ok=True)
    for role, pin in (("color", "Base Color"), ("arm", "Roughness"), ("normal", "Normal")):
        picture = bpy.data.images.load(str(files[role])) if files and files[role].exists() else None if files else picture_of(material, pin)
        if not picture:
            print("SANS TEXTURE", name, role, flush=True)
            continue
        if files and max(picture.size) > 2048:
            picture.scale(2048, 2048)
        if role != "arm" and not (files and role == "normal"):
            pixels = np.empty(len(picture.pixels), np.float32)
            picture.pixels.foreach_get(pixels)
            pixels = pixels.reshape(-1, 4)
            if role == "normal":
                pixels[:, 1] = 1 - pixels[:, 1]
            else:
                if files:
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


def shell(name, length, source, nose_right, turn=0):
    item = prepare.merge(source)
    prepare.level(item)
    points = [v.co for v in item.data.vertices]
    yaw = prepare.square_up(points[::max(1, len(points) // 2000)])
    item.data.transform(Matrix.Rotation(yaw, 4, "Z"))
    points = samples(item, 20000)[0]
    span = points.max(0) - points.min(0)
    # La longueur sur X, le nez vers +X : dans l'image il est tourné vers l'observateur, -Y de Blender.
    item.data.transform(Matrix.Rotation(math.radians(90 if span[1] > span[0] else 0 if nose_right else 180) + math.radians(turn), 4, "Z"))
    points, normals, uvs = samples(item)
    color = base_color(item)
    low, high = points.min(0), points.max(0)
    scale = 1 / (high[0] - low[0])
    move = Matrix.Scale(scale, 4) @ Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -np.percentile(points[:, 2], 0.2)))
    item.data.transform(move)
    points = (points - [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, np.percentile(points[:, 2], 0.2)]) * scale

    # Seul le noir des pneus vote : un pare-chocs arrondi ne passe plus pour une roue.
    tint = color(uvs)
    black = (tint.max(1) < 0.3) & ~painted(tint)
    points, normals = points[black], normals[black]
    wheels = [axle(points, normals, front) for front in (True, False)]
    fit = {"votes": [w[2] for w in wheels]}
    # Gabarit voisin d'une voiture à l'autre : une bulle aussi large que longue est réduite, une étroite allongée.
    width, height = (high[1] - low[1]) * scale, (high[2] - low[2]) * scale
    length = fit["length"] = round(float(length * (0.48 / max(width, height * 0.8)) ** (1 / 3)), 1)
    found = min(fit["votes"]) > 160 and 0.35 < wheels[0][0] - wheels[1][0] < 0.85 and 0.6 < wheels[0][1] / wheels[1][1] < 1.6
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

        layer = mesh.loops.layers.uv.active
        margin = lambda tint, z: 0.8 if painted(tint) else 1.1 if tint.max() >= 0.3 else 1.02 if name in cars.LOUVRES and z > 1.7 * radius else 1.2
        gone = {v for v in mesh.verts if v.link_loops and inside(v, margin(color(np.array(v.link_loops[0][layer].uv)), v.co.z))}
        bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if all(v in gone for v in f.verts)], context="FACES")
        # Lambeaux de pneu détachés de la caisse.
        bmesh.ops.delete(mesh, geom=[v for part in list(islands(mesh)) if all(inside(v, 1.4) for v in part) for v in part], context="VERTS")
        mesh.to_mesh(item.data)
        mesh.free()
        fit.update(wheelRadius=round(radius * length, 2), halfWheelBase=round((wheels[0][0] - wheels[1][0]) / 2 * length, 2),
                   halfTrack=round((inner + outer) / 2 * length, 2), wheelWidth=round((outer - inner) * length, 2))
    item.data.transform(Matrix.Scale(length / 100, 4) @ Matrix.Translation((-middle, 0, -radius)))
    if found:
        open_arches(item, fit, lambda loop, layer: painted(color(np.array(loop[layer].uv))))
    textures(name, item.data.materials[0])
    prepare.export(item, name, "ready_cars")
    print("PRET" if found else "SANS ROUES", name, fit, flush=True)
    return fit


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fits = json.loads(FIT.read_text()) if FIT.exists() else {}
    for ident, (_, kind, *_) in cars.CARS.items():
        origin = prepare.SOURCES / "props" / ident / "scene.glb"
        if ident not in cars.BASES and origin.exists() and (ident in names or not names and not (prepare.SOURCES / "ready_cars" / f"{ident}.glb").exists()):
            fits[ident] = shell(ident, cars.CLASSES[kind]["length"], origin, ident in cars.NOSE_RIGHT, cars.TURN.get(ident, 0))
    save(fits)
