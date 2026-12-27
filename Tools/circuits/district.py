"""Quartier réel d'après l'IGN (BD TOPO, MNT et MNS LiDAR HD, licence ouverte) : relief, rues, bâtiments et toits à leur place.

Lit Private/districts.json et Private/source/ ; ni eux ni leurs circuits private_* n'entrent dans le dépôt.
Repère : est = x, nord = -y, origine au milieu de l'emprise. Façades génériques : ni enseigne, ni plaque, ni visage réels.
"""
import heapq
import json
import math
import random

import numpy as np

import mesh
import themes
from kit import MATERIALS, ROOT, Circuit, rounded

PRIVATE = ROOT / "Private"
FACADES = ("Facade_Lorraine_1", "Facade_Lorraine_3", "Facade_Lorraine_2", "Facade_Lorraine_1", "Facade_Lorraine_3")
WALLS = ("Render_Cream", "Render_Ochre", "Render_Grey", "Render_Pink", "Render_Cream")
SHOPS = ("Shop_Bakery", "Shop_Cafe", "Shop_Books", "Shop_Flowers", "Shop_Shutter")
TILE = 120.0


def read(source, layer):
    return json.loads((PRIVATE / "source" / f"{source}_{layer}.json").read_text(encoding="utf-8"))["features"]


class Raster:
    """Altitudes au pas de 50 cm."""
    def __init__(self, source, name, box):
        self.data, self.box = np.load(PRIVATE / "source" / f"{source}_{name}.npy"), box

    def __call__(self, points):
        points = np.atleast_2d(points)
        rows, columns = self.data.shape
        u = np.clip((points[:, 0] - self.box[0]) * 2 - 0.5, 0, columns - 1.001)
        v = np.clip((self.box[3] - points[:, 1]) * 2 - 0.5, 0, rows - 1.001)
        i, j = v.astype(int), u.astype(int)
        a, b = v - i, u - j
        d = self.data
        return (1 - a) * ((1 - b) * d[i, j] + b * d[i, j + 1]) + a * ((1 - b) * d[i + 1, j] + b * d[i + 1, j + 1])


class Roads:
    def __init__(self, source):
        self.lines, self.links = [], {}
        for feature in read(source, "troncon_de_route"):
            line = np.array(feature["geometry"]["coordinates"])[:, :2]
            self.lines.append((line, feature["properties"].get("largeur_de_chaussee") or 2.0))
            keys = [tuple(np.round(p, 1)) for p in line]
            for a, b in zip(keys, keys[1:]):
                self.links.setdefault(a, set()).add(b)
                self.links.setdefault(b, set()).add(a)
        self.nodes = np.array(list(self.links))

    def between(self, start, end):
        """Plus court chemin par les rues, ou ligne droite si un des points n'en est pas une."""
        ends = []
        for point in (start, end):
            gap = np.linalg.norm(self.nodes - point, axis=1)
            if gap.min() > 2.5:
                return [start, end]
            ends.append(tuple(self.nodes[gap.argmin()]))
        best, queue, back = {ends[0]: 0.0}, [(0.0, ends[0])], {}
        while queue:
            far, here = heapq.heappop(queue)
            if here == ends[1]:
                path = [here]
                while path[-1] != ends[0]:
                    path.append(back[path[-1]])
                return path[::-1]
            for other in self.links[here]:
                reach = far + math.dist(here, other)
                if reach < best.get(other, math.inf):
                    best[other], back[other] = reach, here
                    heapq.heappush(queue, (reach, other))
        return [start, end]


def patch(polygon, step, border):
    """Triangles couvrant un polygone, sommets tous les `step` mètres ; les `border` premiers points rendus sont le contour."""
    from scipy.spatial import Delaunay
    from shapely import contains_xy
    rings = [np.array(ring.coords)[:-1] for ring in (polygon.exterior, *polygon.interiors)]
    edge = np.concatenate([a + (b - a) * np.linspace(0, 1, max(1, round(math.dist(a, b) / border)), endpoint=False)[:, None]
                           for ring in rings for a, b in zip(ring, np.roll(ring, -1, 0))])
    x0, y0, x1, y1 = polygon.bounds
    grid = np.stack(np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)), -1).reshape(-1, 2)
    inner = polygon.buffer(-step * 0.45)
    points = np.concatenate([edge, grid[contains_xy(inner, *grid.T)] if not inner.is_empty else grid[:0]])
    faces = Delaunay(points).simplices
    middle = points[faces].mean(1)
    return points, faces[contains_xy(polygon, *middle.T)]


class District:
    def __init__(self, name, title, source, box, via, scale=1.0, width=5.6, sidewalk=1.6, reach=90.0, laps=2, landmark=None, bridge=(), facades=FACADES, **options):
        from scipy.ndimage import gaussian_filter, median_filter
        from scipy.spatial import cKDTree
        from shapely.geometry import LineString, Polygon
        self.name, self.scale, self.box, self.reach, self.landmark = name, scale, box, reach, landmark
        self.origin = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
        self.pick, self.facades = random.Random(name), facades
        self.circuit = Circuit(title, laps=laps, max_offset=900 * scale + 100, ambience="amb_street", scale=1.75 if scale < 1 else 1.0, **options)
        ground, self.top = Raster(source, "mnt", box), Raster(source, "mns", box)
        ground.data = gaussian_filter(ground.data, 2)
        self.top.data = median_filter(self.top.data, 3)
        self.bare = ground
        roads = Roads(source)

        line = []
        for a, b in zip(via, via[1:] + via[:1]):
            line += roads.between(a, b)[:-1]
        line = np.array(LineString([*line, line[0]]).simplify(0.7).coords)[:-1]
        near = LineString([*line, line[0]])
        self.buildings = []
        for feature in read(source, "batiment"):
            for rings in feature["geometry"]["coordinates"]:
                shape = Polygon([p[:2] for p in rings[0]], [[p[:2] for p in hole] for hole in rings[1:]]).buffer(0)
                if shape.geom_type == "Polygon" and shape.area > 6 and self.inside(shape.bounds) and near.distance(shape.centroid) < reach + 40:
                    self.buildings.append((shape, feature["properties"]))
        path = self.clear(mesh.spline(rounded([(*p, 0) for p in line], 7.0), 1.0), width / 2 + sidewalk * 0.6)
        z = ground(path[:-1, :2])
        # En miniature la gravité ne suit pas l'échelle : profil lissé d'autant plus, sinon chaque crête est un tremplin.
        for _ in range(round(25 / scale)):
            z = (np.roll(z, 1) + z + np.roll(z, -1)) / 3
        path[:, 2] = np.append(z, z[0])
        self.path, self.tree = path, cKDTree(path[:, :2])
        # Toutes les chaussées aplanissent le sol ; celle du circuit l'emporte.
        self.streets = []
        for street, wide in roads.lines:
            points = mesh.spline([(*p, 0) for p in street], 1.5, closed=False)
            points[:, 2] = gaussian_filter(ground(points[:, :2]), 3, mode="nearest") + 0.02
            if self.tree.query(points[:, :2])[0].min() < 45:
                self.streets.append((points, wide))
        self.flat = np.concatenate([np.column_stack([path, np.full(len(path), width / 2 + sidewalk + 0.4)])] +
                                   [np.column_stack([p, np.full(len(p), w / 2 + 0.2)]) for p, w in self.streets])
        self.flat_tree = cKDTree(self.flat[:, :2])
        self.terrain()
        self.roads(width, sidewalk)
        self.houses(LineString(path[:, :2]), width / 2)
        self.water(read(source, "surface_hydrographique"))
        self.trees(read(source, "zone_de_vegetation"))
        self.furniture(width, sidewalk, bridge)
        self.circuit.route(*[self.place((x, y, h + 0.05 / scale)) for x, y, h in path[:-1:6]])

    def clear(self, path, room):
        """Écarte la chaussée des façades : l'axe des rues de la BD TOPO n'est pas toujours au milieu."""
        from shapely import STRtree
        from shapely.geometry import Point
        from shapely.ops import nearest_points
        walls = STRtree([shape for shape, _ in self.buildings])
        path = path[:-1].copy()
        for _ in range(60):
            push = np.zeros((len(path), 2))
            for k, spot in enumerate(path[:, :2]):
                here = Point(spot)
                for i in walls.query(here.buffer(room)):
                    wall = self.buildings[i][0]
                    foot = np.array(nearest_points(wall.exterior, here)[0].coords[0])
                    gap = math.dist(foot, spot) * (-1 if wall.contains(here) else 1)
                    if 1e-3 < abs(gap) and gap < room:
                        push[k] += (spot - foot) / gap * (room - gap) * 0.5
            for _ in range(4):
                push = (np.roll(push, 1, 0) + 2 * push + np.roll(push, -1, 0)) / 4
            path[:, :2] += push
            path = (np.roll(path, 1, 0) + 6 * path + np.roll(path, -1, 0)) / 8
        return mesh.spline(path[::3], 1.0)

    def inside(self, bounds):
        return bounds[0] > self.box[0] + 2 and bounds[1] > self.box[1] + 2 and bounds[2] < self.box[2] - 2 and bounds[3] < self.box[3] - 2

    def place(self, points):
        """Lambert 93 en mètres -> cm du jeu ; l'altitude part du point bas du circuit."""
        points = np.asarray(points, float)
        return (points - [*self.origin, self.path[:, 2].min()]) * [100, -100, 100] * self.scale

    def look(self, material):
        """Les matériaux ont une taille réelle : une maquette prend leur version réduite."""
        return f"{material}_Mini" if self.scale < 1 and f"{material}_Mini" in MATERIALS else material

    def height(self, points):
        """Sol : relief, abaissé sous les chaussées."""
        points = np.atleast_2d(points)
        gap, near = self.flat_tree.query(points)
        base, road = self.bare(points), self.flat[near]
        first, own = self.tree.query(points)
        main = first < self.flat[0, 3] + 3
        gap, target, half = np.where(main, first, gap), np.where(main, self.path[own, 2], road[:, 2]), np.where(main, self.flat[0, 3], road[:, 3])
        blend = np.clip((gap - half) / 3, 0, 1)
        return base * blend + (target - 0.12) * (1 - blend)

    def shape(self, name, parts, material, solid=True, up=True):
        """Assemble des triangles en mètres, tournés vers le haut si up, sinon déjà orientés."""
        if not parts:
            return
        corners = self.place(np.concatenate(parts))
        if up:
            wrong = mesh.facing(corners)[:, 2] < 0
            corners[wrong] = corners[wrong][:, ::-1]
        self.circuit.shape(name, corners, self.look(material), solid)

    def terrain(self):
        from shapely.geometry import LineString, box
        line = LineString(self.path[:, :2])
        near, far = line.buffer(22).simplify(1), box(*self.box)
        for name, area, step in (("ground", near, 1.0), ("around", far.difference(near), 7.0)):
            parts = []
            for piece in getattr(area, "geoms", [area]):
                points, faces = patch(piece, step, 2.0)
                parts.append(np.column_stack([points, self.height(points)])[faces])
            self.shape(name, parts, "Pavers" if name == "ground" else "Grass_Sparse")

    def roads(self, width, sidewalk):
        c, path = self.circuit, self.place(self.path)
        # Le nord inversé retourne aussi le sens de parcours, pas celui du profil : `street` n'a rien à savoir.
        c.street("road", path, width * 100 * self.scale, sidewalk * 100 * self.scale, self.look("Asphalt"), kerb=5 if self.scale == 1 else 1.5, closed_line=self.scale == 1)
        for i, (points, wide) in enumerate(self.streets):
            kept = np.flatnonzero(self.tree.query(points[:, :2])[0] > width / 2 + sidewalk)
            for run in np.split(kept, np.flatnonzero(np.diff(kept) > 1) + 1):
                if len(run) > 2:
                    half = wide * 50 * self.scale
                    lane = self.place(points[run])
                    # Bords et extrémités plongent sous le sol : pas de tranche visible.
                    lane[[0, -1], 2] -= 18 * self.scale
                    c.surface(f"side{i}_{run[0]}", mesh.sweep(lane, [(-half - 30 * self.scale, -16 * self.scale), (-half, 0), (0, 4 * self.scale), (half, 0), (half + 30 * self.scale, -16 * self.scale)]),
                              self.look("Asphalt_Worn"))

    def houses(self, line, half):
        """Murs et toits par carreaux de 120 m ; les façades en vue de la rue reçoivent fenêtres et vitrines."""
        from shapely import STRtree, points as dots
        from shapely.geometry import Point
        whole = STRtree([shape for shape, _ in self.buildings])
        walls, roofs, clash = {}, {}, 0.0
        for index, (shape, facts) in enumerate(self.buildings):
            middle = shape.centroid
            gap, great = line.distance(shape), self.landmark and shape.distance(Point(self.landmark)) < 6
            clash = max(clash, half - gap)
            points, faces = patch(shape, 0.7 if great or gap < 25 else 1.6, 0.7 if great else 1.5)
            floor = float(self.bare([(middle.x, middle.y)])[0])
            crown = self.crown(shape, points, floor, great)
            tops = crown(points)
            kind = facts["cleabs"]
            chance = random.Random(kind)
            style = chance.randrange(len(WALLS))
            wall = "Sandstone" if great else WALLS[style]
            tile = f"{int((middle.x - self.box[0]) // TILE)}{int((middle.y - self.box[1]) // TILE)}"
            slate = great or chance.random() < 0.12
            roofs.setdefault(("Roof_Slate" if slate else "Roof_Tiles", tile), []).append(np.column_stack([points, tops])[faces])

            for ring in (shape.exterior, *shape.interiors):
                corners = np.array(ring.coords)
                for a, b in zip(corners, corners[1:]):
                    length = math.dist(a, b)
                    if length < 0.3:
                        continue
                    along = (b - a) / length
                    out = np.array([along[1], -along[0]])
                    if shape.covers(Point((a + b) / 2 + out * 0.05)):
                        out = -out
                    steps = a + (b - a) * np.linspace(0, 1, max(2, round(length / (0.7 if great else 1.5)) + 1))[:, None]
                    crest = crown(steps)
                    foot = np.minimum(self.height(steps), floor) - 0.6
                    low, high = np.column_stack([steps, foot]), np.column_stack([steps, crest])
                    quads = np.concatenate([np.stack([low[:-1], high[:-1], high[1:]], 1), np.stack([low[:-1], high[1:], low[1:]], 1)])
                    # Vu de l'extérieur après inversion du nord.
                    if np.dot(mesh.facing(self.place(quads[:1]))[0][:2], out * [1, -1]) < 0:
                        quads = quads[:, ::-1]
                    walls.setdefault((wall, tile), []).append(quads)
                    front = (a + b) / 2 + out * 1.2
                    if length > 3.2 and self.tree.query(front)[0] < 26 and not len(whole.query(Point(front), predicate="within")):
                        base = float(self.height(np.stack([a, b]) + out * 0.3).min()) - 0.05
                        self.facade(a, b, out, base, float(np.percentile(crest, 30)) - base, "Gothic_Window" if great else self.facades[style % len(self.facades)], chance, great)
        for table, name in ((walls, "walls"), (roofs, "roofs")):
            for (material, tile), parts in table.items():
                self.shape(f"{name}_{material.lower()}_{tile}", parts, material, up=name == "roofs")
        print(f"   {len(self.buildings)} bâtiments ; empiètement maximal sur la chaussée {max(clash, 0):.1f} m")

    def crown(self, shape, points, floor, great):
        """Hauteur du toit : la mesure à plus d'un mètre du bord, prolongée jusqu'aux façades ; au bord, le laser voit aussi la rue."""
        from shapely import contains_xy
        from shapely.geometry import Point
        inner = max(getattr(shape.buffer(-1.1), "geoms", [shape.buffer(-1.1)]), key=lambda part: part.area)
        if inner.area < 4:
            level = max(floor + 2.2, float(np.median(self.top(np.vstack([points, shape.centroid.coords[0]])))))
            return lambda spots: np.full(len(spots), level)
        inside = self.top(points[contains_xy(inner, *points.T)] if contains_xy(inner, *points.T).sum() > 3 else np.array(inner.exterior.coords))
        low, high = (inside.min(), inside.max()) if great else np.percentile(inside, (6, 92)) + (-0.3, 0.8)

        def height(spots):
            within = contains_xy(inner, *spots.T)
            near = [spot if ok else inner.exterior.interpolate(inner.exterior.project(Point(spot))).coords[0] for spot, ok in zip(spots, within)]
            return np.clip(self.top(near), max(low, floor + 2.2), max(high, floor + 2.3))
        return height

    def facade(self, a, b, out, base, height, material, chance, great):
        length = math.dist(a, b)
        if height < 2.6:
            return
        bays = max(1, round(length / (5 if great else max(6.0, height * 0.9))))
        yaw = math.degrees(math.atan2(-out[1], out[0]))
        shop = not great and self.facades is FACADES and height > 5 and chance.random() < 0.3
        size = 100 * self.scale
        for k in range(bays):
            middle = a + (b - a) * (k + 0.5) / bays + out * 0.03
            x, y, z = self.place((*middle, base))
            self.circuit.panel(x, y, z, length / bays * size * (0.7 if great else 1), height * size * (0.75 if great else 1), material, yaw=yaw)
            if shop:
                x, y, z = self.place((*(middle + out * 0.06), base))
                self.circuit.panel(x, y, z, min(length / bays * 0.94, 6) * size, 3.1 * size, SHOPS[chance.randrange(len(SHOPS))], yaw=yaw)

    def water(self, features):
        from shapely.geometry import Polygon, box
        parts = []
        for feature in features:
            for rings in feature["geometry"]["coordinates"]:
                area = Polygon([p[:2] for p in rings[0]]).buffer(0).intersection(box(*self.box))
                for piece in getattr(area, "geoms", [area]):
                    if piece.area > 20:
                        points, faces = patch(piece, 12, 6)
                        parts.append(np.column_stack([points, np.full(len(points), np.median(self.bare(points)) + 0.15)])[faces])
        self.shape("water", parts, "Water", solid=False)

    def trees(self, zones):
        """Un arbre par sommet de la canopée mesurée."""
        from scipy.ndimage import maximum_filter
        from shapely import contains_xy, union_all
        from shapely.geometry import Polygon
        canopy = self.top.data - self.bare.data
        rows, columns = np.nonzero((canopy == maximum_filter(canopy, 13)) & (canopy > 4) & (canopy < 30))
        spots = np.column_stack([self.box[0] + columns / 2 + 0.25, self.box[3] - rows / 2 - 0.25])
        tall = canopy[rows, columns]
        built = union_all([shape for shape, _ in self.buildings]).buffer(2.5)
        green = union_all([Polygon([p[:2] for p in rings[0]]).buffer(1) for f in zones for rings in f["geometry"]["coordinates"]])
        gap = self.tree.query(spots)[0]
        kept = contains_xy(green, *spots.T) & ~contains_xy(built, *spots.T) & (gap > 4.5) & (gap < self.reach)
        for spot, high in zip(spots[kept], tall[kept]):
            x, y, z = self.place((*spot, float(self.height([spot])[0])))
            self.circuit.tree(self.pick.choice(("Tree", "Tree_Big", "Tree_Jacaranda")), x, y, float(high) * 100 * self.scale, self.pick.randrange(360), z)

    def furniture(self, width, sidewalk, bridge):
        """Lampadaires, potelets, voitures garées et obstacles mobiles le long du parcours."""
        c, path = self.circuit, self.path
        ahead = mesh.unit(np.gradient(path[:, :2], axis=0))
        side = np.column_stack([-ahead[:, 1], ahead[:, 0]])
        size = 100 * self.scale
        from shapely import STRtree
        from shapely.geometry import Point
        built = STRtree([shape for shape, _ in self.buildings])

        def put(k, offset, prop, tall, yaw=0.0, lift=0.0, **options):
            spot = path[k, :2] + side[k] * offset
            others = np.abs(np.arange(len(path)) - k)
            others = np.minimum(others, len(path) - others) > 15
            if len(built.query(Point(spot).buffer(0.3), predicate="intersects")) or np.linalg.norm(path[others, :2] - spot, axis=1).min() < width / 2 + 1:
                return
            x, y, z = self.place((*spot, path[k, 2]))
            c.add(prop, (x, y, z + lift), tall if isinstance(tall, tuple) else tall * size, yaw=math.degrees(math.atan2(-ahead[k, 1], ahead[k, 0])) + yaw, **options)

        kerb = 5.0 if self.scale == 1 else 1.5
        for k in range(12, len(path) - 12, 28):
            put(k, (-1) ** (k // 28) * (width / 2 + 0.45), "Street_Lamp_Old", 4.2, lift=kerb)
        for k in range(20, len(path) - 12, 9):
            if (k // 90) % 2:
                put(k, width / 2 + 0.3, "Cylinder", (9 * self.scale, 9 * self.scale, 90 * self.scale), lift=kerb, material="Steel_Dark")
        for k in range(26, len(path) - 12, 7):
            if (k // 70) % 2 == 0 and self.pick.random() < 0.7:
                put(k, -(width / 2 + 0.55), self.pick.choice(("Car_Hatch", "Car_Wagon", "Car_Hatch", "Car_Van", "Covered_Car")), 1.5, lift=kerb)
        for k in range(40, len(path) - 20, 23):
            if self.scale == 1:
                put(k, self.pick.uniform(-2, 2), *self.pick.choice((("Trash_Bag", 0.4), ("Cardboard_Box", 0.3), ("Traffic_Cone", 0.5), ("Football", 0.22))), lift=2, mass=0.5)
            else:
                put(k, self.pick.uniform(-2, 2), "Traffic_Cone", 0.9, lift=1, mass=0.05)
        # Ponts : garde-corps fleuris.
        for x, y in bridge:
            k = int(self.tree.query((x, y))[1])
            for offset in (-1, 1):
                put(k, offset * (width / 2 + sidewalk), "Planter_Long", 0.6, lift=kerb)

    def save(self):
        if self.scale == 1:
            self.circuit.dress(themes.STREET, 121)
        self.circuit.save(self.name)


if __name__ == "__main__" and (PRIVATE / "districts.json").exists():
    for entry in json.loads((PRIVATE / "districts.json").read_text(encoding="utf-8")):
        District(**entry).save()
