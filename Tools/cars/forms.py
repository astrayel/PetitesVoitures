"""Carrosseries modélisées par sections : coques lissées, livrée peinte dans une texture, arceaux et accessoires. Unités : cm ; X avant, Y gauche, Z haut."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import prepare

SIZE = 2048
# Finitions peignables : couleur sRGB, rugosité, métal. « paint » est le vert que M_Car remplace par la peinture du joueur.
FINISHES = {"paint": ((0, 0.665, 0), 0.25, 0), "glass": ((0.09, 0.095, 0.11), 0.05, 0), "black": ((0.10, 0.10, 0.11), 0.5, 0), "white": ((0.93, 0.92, 0.89), 0.25, 0), "red": ((0.80, 0.07, 0.05), 0.25, 0),
            "blue": ((0.06, 0.22, 0.62), 0.25, 0), "yellow": ((0.98, 0.76, 0.08), 0.25, 0), "orange": ((0.97, 0.42, 0.05), 0.25, 0), "mint": ((0.21, 0.88, 0.74), 0.25, 0),
            "cream": ((0.90, 0.84, 0.66), 0.35, 0), "navy": ((0.07, 0.10, 0.29), 0.25, 0), "purple": ((0.42, 0.16, 0.62), 0.25, 0), "pink": ((0.95, 0.40, 0.55), 0.3, 0), "chrome": ((0.90, 0.90, 0.90), 0.12, 1), "grey": ((0.42, 0.44, 0.47), 0.4, 0),
            "lamp": ((0.95, 0.94, 0.88), 0.08, 0), "gum": ((0.42, 0.06, 0.08), 0.35, 0), "tail": ((0.70, 0.03, 0.03), 0.1, 0)}


def curve(knots, values, at):
    """Interpolation cubique sans dépassement (pentes de Fritsch-Carlson) des lignes de `values`."""
    knots, values = np.asarray(knots, float), np.asarray(values, float)
    step = np.diff(knots)
    slope = np.diff(values, axis=0) / step.reshape(-1, *[1] * (values.ndim - 1))
    tangent = np.concatenate([slope[:1], np.where(slope[:-1] * slope[1:] > 0, 2 * slope[:-1] * slope[1:] / np.where(slope[:-1] + slope[1:] == 0, 1, slope[:-1] + slope[1:]), 0), slope[-1:]])
    i = np.clip(np.searchsorted(knots, at, "right") - 1, 0, len(step) - 1)
    shape = (-1, *[1] * (values.ndim - 1))
    h, t = step[i].reshape(shape), ((at - knots[i]) / step[i]).reshape(shape)
    return (values[i] * (1 + 2 * t) + h * t * tangent[i]) * (1 - t) ** 2 + (values[i + 1] * (3 - 2 * t) - h * (1 - t) * tangent[i + 1]) * t ** 2


def ring(half, soft, arc=7, edge=5):
    """Section fermée et symétrique : demi-contour (y, z) du dessous au dessus, chaque angle arrondi sur la part `soft` de ses côtés (bornée à 0,46 : au-delà, les points se confondent et marquent un pli)."""
    corners = np.concatenate([half, half[::-1] * [-1, 1]])
    soft = np.minimum(np.concatenate([soft, soft[::-1]]), 0.46)
    count, points = len(corners), []
    for i in range(count):
        here, before, after = corners[i], corners[i - 1], corners[(i + 1) % count]
        start, end = here + (before - here) * soft[i], here + (after - here) * soft[i]
        t = np.linspace(0, 1, arc)[:, None]
        points.append(start * (1 - t) ** 2 + 2 * here * t * (1 - t) + end * t ** 2)
        target = after + (here - after) * soft[(i + 1) % count]
        points.append(end + (target - end) * np.linspace(0, 1, edge + 2)[1:-1, None])
    return np.concatenate(points)


class Body:
    """Assemblage d'une carrosserie : les coques partagent une texture, le reste prend les matières de trim.json."""

    def __init__(self, name):
        self.name, self.skins, self.items, self.cuts = name, [], [], []

    # Coques

    def loft(self, rows, soft, bulge=(1.0, 1.0), steps=140, shift=None):
        """rows : (x, y, z, y, z…) par section, d'avant en arrière ; bulge : bombé des deux bouts, cm. shift : (dx, dy, dz), avec copie symétrique si dy."""
        rows = sorted((np.asarray(row, float) for row in rows), key=lambda row: row[0])
        xs = np.array([row[0] for row in rows])
        rings = np.array([ring(row[1:].reshape(-1, 2), np.asarray(soft, float)) for row in rows])
        at = np.linspace(xs[0], xs[-1], steps)
        body = np.concatenate([np.repeat(at[:, None, None], rings.shape[1], 1), curve(xs, rings, at)], 2)
        caps = []
        for end, sign, depth in ((body[0], -1, bulge[1]), (body[-1], 1, bulge[0])):
            middle = np.array([end[0, 0], 0, (end[:, 2].min() + end[:, 2].max()) / 2])
            caps.append([middle + (end - middle) * [1, math.cos(a), math.cos(a)] + [sign * depth * math.sin(a), 0, 0] for a in np.linspace(0, math.pi / 2 - 0.05, 9)[1:]])
        grid = np.array([*caps[0][::-1], *body, *caps[1]])
        for side in (1, -1) if shift and shift[1] else (1,):
            self.skins.append(grid + (np.array(shift) * [1, side, 1] if shift else 0))

    def egg(self, x, z, sizes, tip=1.0, steps=90, shift=None):
        """Coque ovoïde de centre (x, 0, z) et de demi-axes `sizes` ; tip < 1 : avant plus fin."""
        front, wide, tall = sizes
        rows = []
        for a in np.linspace(0.06, math.pi - 0.06, 21):
            along, size = math.cos(a), math.sin(a) ** 0.95 * (1 - (1 - tip) * (math.cos(a) + 1) / 2)
            rows.append((x + front * along, *[value for k in range(8) for value in (wide * size * math.sin((k + 0.5) * math.pi / 8) * 1.02, z - tall * size * math.cos((k + 0.5) * math.pi / 8) * 1.02)]))
        self.loft(rows, (0.5,) * 8, (0.1, 0.1), steps, shift)

    def carve(self, trim, *balls):
        """Creux ronds dans les coques : (centre, rayon) ; trim : matière du fond."""
        for centre, radius in balls:
            self.cuts.append((trim, lambda mesh, centre=centre, radius=radius: bmesh.ops.create_uvsphere(mesh, u_segments=36, v_segments=20, radius=radius / 100, matrix=Matrix.Translation(Vector(centre) / 100))))

    def drill(self, trim, place, axis, radius, depth):
        """Logement cylindrique depuis `place`, des deux côtés de la voiture."""
        for side in (1, -1):
            turn = Matrix.Diagonal((1, side, 1, 1)) @ Matrix.Translation(Vector(place) / 100) @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Translation((0, 0, depth / 200))
            self.cuts.append((trim, lambda mesh, turn=turn: bmesh.ops.create_cone(mesh, cap_ends=True, segments=72, radius1=radius / 100, radius2=radius / 100, depth=depth / 100, matrix=turn)))

    def cut(self, item):
        for trim in dict.fromkeys(trim for trim, _ in self.cuts):
            mesh = bmesh.new()
            for other, shape in self.cuts:
                if other == trim:
                    shape(mesh)
            bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
            tool = bpy.data.objects.new("Creux", bpy.data.meshes.new("Creux"))
            mesh.to_mesh(tool.data)
            mesh.free()
            tool.data.materials.append(bpy.data.materials.get(trim) or bpy.data.materials.new(trim))
            tool.data.shade_smooth()
            bpy.context.collection.objects.link(tool)
            change = item.modifiers.new("Creux", "BOOLEAN")
            change.object, change.operation, change.solver, change.material_mode, change.use_self = tool, "DIFFERENCE", "EXACT", "TRANSFER", True
            bpy.context.view_layer.objects.active = item
            bpy.ops.object.modifier_apply(modifier=change.name)
            bpy.data.objects.remove(tool)
        item.data.set_sharp_from_angle(angle=math.radians(40))

    def spot(self, skin, x, z):
        """Point du flanc gauche d'une coque le plus proche de (x, z), et sa normale."""
        grid = self.skins[skin]
        far = np.hypot(grid[..., 0] - x, grid[..., 2] - z) + np.where(grid[..., 1] > 0, 0, 1e3) - 1e-3 * grid[..., 1]
        i, j = np.unravel_index(np.argmin(far), far.shape)
        i = min(max(i, 1), len(grid) - 2)
        normal = np.cross(grid[i + 1, j] - grid[i - 1, j], grid[i, (j + 1) % grid.shape[1]] - grid[i, j - 1])
        return Vector(grid[i, j]), Vector(normal * (1 if normal[1] > 0 else -1)).normalized()

    def weave(self, livery):
        """Place chaque coque dans l'image, peint la livrée et rend l'objet."""
        areas = [np.linalg.norm(np.diff(g, axis=0), axis=2).sum(0).max() * np.linalg.norm(np.diff(g, axis=1), axis=2).sum(1).max() for g in self.skins]
        colour, rough, metal, relief = np.zeros((SIZE, SIZE, 3), np.float32), np.full((SIZE, SIZE), 0.5, np.float32), np.zeros((SIZE, SIZE), np.float32), np.zeros((SIZE, SIZE, 2), np.float32)
        points, faces, uvs, lids, low = [], [], [], [], 0
        for index, (grid, area) in enumerate(zip(self.skins, areas)):
            high = SIZE if index == len(areas) - 1 else low + int(SIZE * area / sum(areas))
            pixels = slice(low, high)
            rows, columns = high - low, SIZE
            # Point de l'espace sous chaque pixel ; le tour de la coque est en largeur, sa longueur en hauteur.
            closed = np.concatenate([grid, grid[:, :1]], 1)
            # Hauteur de chaque anneau selon la distance parcourue : les deux bouts, courts mais hauts, gardent leur netteté.
            reach = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2).max(1) + 1e-4)])
            reach /= reach[-1]
            v, u = np.interp(np.clip((np.arange(rows) + 0.5 - 4) / (rows - 8), 0, 1), reach, np.arange(len(grid))), (np.arange(columns) + 0.5) / columns * (closed.shape[1] - 1)
            i, j = np.minimum(v.astype(int), len(closed) - 2), np.minimum(u.astype(int), closed.shape[1] - 2)
            a, b = (v - i)[:, None, None], (u - j)[None, :, None]
            place = (closed[i][:, j] * (1 - b) + closed[i][:, j + 1] * b) * (1 - a) + (closed[i + 1][:, j] * (1 - b) + closed[i + 1][:, j + 1] * b) * a
            c, r, m, height = livery(place.astype(np.float32), index)
            colour[pixels], rough[pixels], metal[pixels] = c, r, m
            for axis, sign in ((1, -1), (0, 1)):
                span = np.linalg.norm(np.gradient(place, axis=axis), axis=2)
                relief[pixels, :, 0 if axis else 1] = sign * np.gradient(height, axis=axis) / np.maximum(span, 0.012) * (span > 0.012)
            base = sum(map(len, points))
            across = grid.shape[1]
            points.append(grid.reshape(-1, 3))
            n, k = np.meshgrid(np.arange(len(grid) - 1), np.arange(across), indexing="ij")
            n, k = n.ravel(), k.ravel()
            faces.append(base + np.stack([n * across + k, n * across + (k + 1) % across, (n + 1) * across + (k + 1) % across, (n + 1) * across + k], 1))
            lids += [(range(base, base + across), (low + 5) / SIZE), (range(base + len(grid) * across - across, base + len(grid) * across), (low + rows - 5) / SIZE)]
            along = lambda n: (low + 4 + reach[n] * (rows - 8)) / SIZE
            uvs.append(np.stack([np.stack([k / across, along(n)], 1), np.stack([(k + 1) / across, along(n)], 1), np.stack([(k + 1) / across, along(n + 1)], 1), np.stack([k / across, along(n + 1)], 1)], 1))
            low = high
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(np.concatenate(points) / 100, [], [*np.concatenate(faces).tolist(), *(tuple(ring) for ring, _ in lids)])
        flat = [np.stack([np.arange(len(ring)) / len(ring), np.full(len(ring), v)], 1) for ring, v in lids]
        mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.concatenate([np.concatenate(uvs).reshape(-1, 2), *flat]).astype(np.float32).ravel())
        mesh.shade_smooth()
        item = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(item)
        outward(item)
        normal = np.concatenate([relief, np.ones((SIZE, SIZE, 1), np.float32)], 2)
        normal = normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5
        folder = prepare.SOURCES / "textures" / self.name
        folder.mkdir(parents=True, exist_ok=True)
        for role, image in (("color", colour), ("arm", np.stack([np.ones_like(rough), rough, metal], 2)), ("normal", normal)):
            picture = bpy.data.images.new(f"{self.name}_{role}", SIZE, SIZE)
            picture.pixels.foreach_set(np.concatenate([image, np.ones((SIZE, SIZE, 1), np.float32)], 2).astype(np.float32).ravel())
            picture.filepath_raw, picture.file_format = str(folder / f"{role}.png"), "PNG"
            picture.save()
        skin = bpy.data.materials.new("skin")
        skin.use_nodes = True
        node = skin.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(folder / "color.png"))
        skin.node_tree.links.new(node.outputs["Color"], skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        mesh.materials.append(skin)
        if self.cuts:
            self.cut(item)
        self.items.append(item)

    # Accessoires

    def add(self, item, trim, smooth=True, mirror=False, bevel=0.0):
        """Objet en cm vers la voiture ; mirror : copie de l'autre côté."""
        item.data.materials.clear()
        item.data.materials.append(bpy.data.materials.get(trim) or bpy.data.materials.new(trim))
        bpy.context.view_layer.objects.active = item
        if bevel:
            change = item.modifiers.new("Biseau", "BEVEL")
            change.width, change.segments, change.limit_method = bevel, 3, "ANGLE"
            bpy.ops.object.modifier_apply(modifier=change.name)
        item.data.transform(Matrix.Scale(0.01, 4) @ item.matrix_world)
        item.matrix_world = Matrix.Identity(4)
        if smooth:
            item.data.shade_smooth()
            item.data.set_sharp_from_angle(angle=math.radians(35))
        if not item.data.uv_layers:
            item.data.uv_layers.new(name="UVMap")
        item.data.uv_layers.active.name = "UVMap"
        outward(item)
        self.items.append(item)
        if mirror:
            twin = item.copy()
            twin.data = item.data.copy()
            twin.data.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
            bpy.context.collection.objects.link(twin)
            outward(twin)
            self.items.append(twin)

    def tube(self, points, radius, trim, mirror=False, closed=False, smooth=True, taper=None):
        """Tube par ces points, courbé ; taper : part du rayon à chaque point."""
        line = bpy.data.curves.new("Tube", "CURVE")
        line.dimensions, line.bevel_depth, line.bevel_resolution, line.resolution_u, line.use_fill_caps = "3D", radius, 5, 10, True
        path = line.splines.new("BEZIER" if smooth else "POLY")
        knots = path.bezier_points if smooth else path.points
        knots.add(len(points) - 1)
        for knot, point in zip(knots, points):
            knot.co = point if smooth else (*point, 1)
            if smooth:
                knot.handle_left_type = knot.handle_right_type = "AUTO"
        for knot, part in zip(knots, taper or ()):
            knot.radius = part
        path.use_cyclic_u = closed
        item = bpy.data.objects.new("Tube", line)
        bpy.context.collection.objects.link(item)
        mesh = bpy.data.objects.new("Tube", bpy.data.meshes.new_from_object(item.evaluated_get(bpy.context.evaluated_depsgraph_get())))
        bpy.data.objects.remove(item)
        bpy.context.collection.objects.link(mesh)
        self.add(mesh, trim, mirror=mirror)

    def turned(self, profile, place, axis, trim, mirror=False, sides=48):
        """Pièce de révolution : (rayon, avancée) le long de `axis`, depuis `place`."""
        rings = [[(r * math.cos(math.tau * k / sides), r * math.sin(math.tau * k / sides), h) for k in range(sides)] for r, h in profile]
        faces = [(n * sides + k, n * sides + (k + 1) % sides, (n + 1) * sides + (k + 1) % sides, (n + 1) * sides + k) for n in range(len(profile) - 1) for k in range(sides)]
        faces += [tuple(range(sides))[::-1], tuple(range((len(profile) - 1) * sides, len(profile) * sides))]
        self.solid([p for ring in rings for p in ring], faces, trim, Matrix.Translation(place) @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4(), mirror)

    def solid(self, points, faces, trim, place=Matrix.Identity(4), mirror=False, bevel=0.0):
        mesh = bpy.data.meshes.new("Forme")
        mesh.from_pydata(points, [], faces)
        item = bpy.data.objects.new("Forme", mesh)
        bpy.context.collection.objects.link(item)
        item.matrix_world = place
        bpy.context.view_layer.update()
        self.add(item, trim, mirror=mirror, bevel=bevel)

    def plate(self, outline, low, high, trim, axis="y", mirror=False, bevel=0.08):
        """Contour extrudé selon un axe : (x, z) pour y, (x, y) pour z, (y, z) pour x."""
        spot = {"y": lambda a, b, h: (a, h, b), "z": lambda a, b, h: (a, b, h), "x": lambda a, b, h: (h, a, b)}[axis]
        count = len(outline)
        faces = [tuple(range(count))[::-1], tuple(range(count, 2 * count))] + [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
        self.solid([spot(*p, h) for h in (low, high) for p in outline], faces, trim, mirror=mirror, bevel=bevel)

    def lamp(self, place, axis, radius, trim="lamp", mirror=True):
        """Phare rond : cuvelage chromé et glace bombée."""
        self.turned([(radius * 0.9, -radius * 0.9), (radius * 1.12, -radius * 0.1), (radius * 1.15, radius * 0.2), (radius, radius * 0.25)], place, axis, "chrome", mirror)
        self.turned([(radius, radius * 0.12), (radius * 0.8, radius * 0.34), (radius * 0.45, radius * 0.46), (radius * 0.05, radius * 0.5)], place, axis, trim, mirror)

    def wing(self, x, z, span, chord, trim, ends, flap=None, tilt=8, plate=(-0.6, 1.9)):
        """Aileron : lame creuse, dérives et volet ; x, z : bord d'attaque."""
        lean = math.radians(tilt)

        def blade(x0, z0, size, angle, colour):
            top = [(t, 0.02 + 0.16 * t * (t - 1) * 1.2 + 0.09 * math.sqrt(t) * (1 - t)) for t in np.linspace(0, 1, 14)]
            under = [(t, 0.16 * t * (t - 1) * 1.2 - 0.05 * math.sqrt(t) * (1 - t) - 0.02 * t) for t in np.linspace(1, 0.02, 13)]
            turn = lambda t, h: (x0 - size * (t * math.cos(angle) - h * math.sin(angle)), z0 + size * (h * math.cos(angle) + t * math.sin(angle)))
            self.plate([turn(*p) for p in top + under], -span / 2, span / 2, colour, bevel=0)

        blade(x, z, chord, lean, trim)
        if flap:
            blade(x - chord * 0.86, z + chord * 0.3, chord * 0.45, lean + 0.35, flap)
        below, above = plate
        side = [(x + 0.6, z + below * 0.3), (x - chord * 0.3, z + below), (x - chord * 1.1, z + below * 0.6), (x - chord * 1.35, z + above * 0.7), (x - chord * 1.28, z + above), (x - chord * 0.7, z + above * 0.85), (x, z + 0.7)]
        self.plate(side, span / 2, span / 2 + 0.3, ends, mirror=True)


def outward(item):
    """Faces tournées vers l'extérieur."""
    mesh = bmesh.new()
    mesh.from_mesh(item.data)
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
    mesh.to_mesh(item.data)
    mesh.free()


class Livery:
    """Couches peintes par projection : dessus (x, |y|), côté (x, z), avant ou arrière (y, z). La dernière couche l'emporte."""
    AXES = {"top": (0, 1), "side": (0, 2), "face": (1, 2)}

    def __init__(self, base="paint"):
        self.base, self.layers = base, []

    def fill(self, view, outline, finish, where=None, skins=None, twin=True):
        """where : condition (x, y, z) -> booléens ; skins : numéros des coques concernées ; twin : les deux côtés."""
        self.layers.append((view, [tuple(p) for p in outline], finish, where, skins, twin, 0))

    def line(self, view, points, where=None, skins=None, width=0.12, twin=True, closed=False):
        """Joint de panneau, creusé et sombre."""
        self.layers.append((view, [tuple(p) for p in points] + ([tuple(points[0])] if closed else []), None, where, skins, twin, width))

    @staticmethod
    def distance(p, q, outline, closed):
        """Distance signée au contour, positive dedans ; à la ligne, si elle n'est pas fermée."""
        near, inside = np.full(p.shape, 1e9, np.float32), np.zeros(p.shape, bool)
        for (a, b), (c, d) in zip(outline, outline[1:] + outline[:1] if closed else outline[1:]):
            dx, dy = c - a, d - b
            t = np.clip(((p - a) * dx + (q - b) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            near = np.minimum(near, np.hypot(p - a - t * dx, q - b - t * dy))
            if closed and b != d:
                inside ^= ((b > q) != (d > q)) & (p < (q - b) * dx / dy + a)
        return np.where(inside, near, -near) if closed else -near

    def __call__(self, place, index):
        shape = place.shape[:2]
        tint, rough, metal = FINISHES[self.base]
        colour = np.broadcast_to(np.array(tint, np.float32), (*shape, 3)).copy()
        rough, metal, height = np.full(shape, rough, np.float32), np.full(shape, metal, np.float32), np.zeros(shape, np.float32)
        for view, outline, finish, where, skins, twin, width in self.layers:
            if skins is not None and index not in skins:
                continue
            p, q = (place[..., axis] for axis in self.AXES[view])
            p, q = (np.abs(p) if twin and view == "face" else p), (np.abs(q) if twin and view == "top" else q)
            far = self.distance(p, q, outline, finish is not None)
            allowed = 1 if where is None else where(place[..., 0], place[..., 1], place[..., 2]).astype(np.float32)
            if finish:
                part = np.clip(far / 0.03 + 0.5, 0, 1) * allowed
                other, r, m = FINISHES[finish]
                colour += (np.array(other, np.float32) - colour) * part[..., None]
                rough += (r - rough) * part
                metal += (m - metal) * part
                if finish == "glass":
                    # Joint noir autour des vitres, légèrement en creux.
                    rim = np.clip(1 - np.abs(far) / 0.12, 0, 1) * allowed
                    colour += (np.array(FINISHES["black"][0], np.float32) - colour) * rim[..., None]
                    height -= 0.03 * part
            else:
                part = np.clip(1.5 * (1 + far / width * 2), 0, 1) * allowed
                colour *= (1 - 0.75 * part)[..., None]
                height -= 0.05 * part
        return colour, rough, metal, height
