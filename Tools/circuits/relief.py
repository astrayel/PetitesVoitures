"""Relief d'un circuit entier : une seule forme de terrain déplace d'un bloc le sol, la chaussée, les bâtiments, les objets et la trajectoire."""
import math
import random

import numpy as np

import mesh

STEP = 20.0
# Maille du sol déformé près de la piste et au loin, cm : fine, une voiture n'en sent pas les facettes.
FINE, COARSE = 100.0, 500.0
# Au-delà de cette longueur, un bloc rigide se verrait décollé du terrain.
LONG = 250.0


def axes(pitch, yaw, roll):
    """Repère d'un objet, en lignes, selon les angles d'Unreal."""
    (cp, sp), (cy, sy), (cr, sr) = ((math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (pitch, yaw, roll))
    return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-cr * sp * cy - sr * sy, cy * sr - cr * sp * sy, cr * cp]])


def angles(frame):
    x, y, z = frame
    yaw = math.atan2(x[1], x[0])
    level = np.array([-math.sin(yaw), math.cos(yaw), 0])
    return dict(zip("xyz", (round(math.degrees(a), 2) for a in (math.atan2(x[2], math.hypot(x[0], x[1])), yaw, math.atan2(z @ level, y @ level)))))


def leaning(gradient):
    """Rotation qui couche un objet droit sur une pente (dz/dx, dz/dy), à appliquer à droite d'un vecteur ligne."""
    normal = mesh.unit(np.array([-gradient[0], -gradient[1], 1.0]))
    axis, cos = np.cross(mesh.UP, normal), normal[2]
    cross = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return (np.eye(3) + cross + cross @ cross / (1 + cos)).T


def split(corners, most):
    """Coupe les triangles au milieu de leurs côtés trop longs, vus de dessus ; deux voisins coupent leur côté commun au même point."""
    done = []
    while len(corners):
        after = np.roll(corners, -1, 1)
        long = np.linalg.norm((after - corners)[..., :2], axis=2) > most
        middle, many = (corners + after) / 2, long.sum(1)
        done.append(corners[many == 0])
        todo = []
        if (three := many == 3).any():
            c, m = corners[three], middle[three]
            todo += [m] + [np.stack([c[:, k], m[:, k], m[:, k - 1]], 1) for k in range(3)]
        for k in range(3):
            # Un seul côté long : k ; un seul côté court : k.
            if (one := (many == 1) & long[:, k]).any():
                c, m = corners[one], middle[one, k]
                todo += [np.stack([c[:, k], m, c[:, k - 1]], 1), np.stack([m, c[:, k - 2], c[:, k - 1]], 1)]
            if (two := (many == 2) & ~long[:, k]).any():
                c, m, n = corners[two], middle[two, k - 2], middle[two, k - 1]
                todo += [np.stack([m, c[:, k - 1], n], 1), np.stack([c[:, k], c[:, k - 2], m], 1), np.stack([c[:, k], m, n], 1)]
        corners = np.concatenate(todo) if todo else np.empty((0, 3, 3))
    return np.concatenate(done) if done else corners


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Terrain:
    """Hauteur ajoutée en tout point ; elle s'annule au plafond `roof`, et au bord des toits `plots` (x0, y0, x1, y1, hauteur)."""

    def __init__(self, path, slope, high, wave, seed, roof=None, plots=(), above=False):
        """above : ne descend jamais sous le sol d'origine ; les murs s'enfoncent alors dans le terrain, ils ne s'en décollent pas."""
        self.roof, self.plots, self.above, self.scale, self.deep = roof, plots, above, 1.0, 0.0
        along = np.arange(len(path))
        self.start = path[(along < 400 / STEP) | (along > len(path) - 780 / STEP), :2][::4]
        self.low, self.high = path[:, :2].min(0) - 2500, path[:, :2].max(0) + 2500
        spots, best = path[:, :3], None
        rise = lambda z: (np.roll(z, -5) - np.roll(z, 5)) / (10 * STEP)
        drawn = rise(path[:, 2])
        for n in range(60):
            pick = random.Random(seed * 1000 + n)
            waves = [(wave * pick.uniform(0.7, 1.7), pick.uniform(0, math.tau), pick.uniform(0, math.tau)) for _ in range(9)]
            self.waves = [(math.tau / long * math.cos(turn), math.tau / long * math.sin(turn), phase, long) for long, turn, phase in waves]
            self.scale, self.deep = 1.0, 0.0
            self.level = self.raw(self.start).mean()
            if above:
                self.deep = -self.rolling(path).min()
            here = self.lift(spots)
            climb = abs(rise(here))
            scale = min(slope / np.percentile(climb, 97), high / np.ptp(here))
            total = drawn + rise(here) * scale
            # Le plus de tour possible en pente franche, sans raidir les rampes dessinées.
            score = np.mean(abs(total) > slope * 0.3) - 4 * max(0, abs(total).max() - max(slope * 1.35, abs(drawn).max() * 1.12))
            if best is None or score > best[0]:
                best = score, self.waves, self.level, self.deep, scale
        _, self.waves, self.level, self.deep, self.scale = best

    def raw(self, at):
        x, y = at[..., 0], at[..., 1]
        return sum(long * np.sin(a * x + b * y + phase) for a, b, phase, long in self.waves)

    def rolling(self, points):
        """Vallonnement brut ; la grille de départ reste presque plane."""
        away = np.min([np.hypot(points[..., 0] - x, points[..., 1] - y) for x, y in self.start], axis=0)
        return (self.raw(points) - self.level) * (0.12 + 0.88 * ease(away / 1600))

    def lift(self, points):
        """Déplacement vertical de points [..., 3]."""
        points = np.asarray(points, float)
        rise = (self.rolling(points) + self.deep) * self.scale
        if self.above:
            rise = np.maximum(rise, 0)
        if self.plots:
            edge = np.zeros(points.shape[:-1])
            for x0, y0, x1, y1, z in self.plots:
                room = np.min([points[..., 0] - x0, x1 - points[..., 0], points[..., 1] - y0, y1 - points[..., 1]], axis=0)
                edge = np.maximum(edge, np.where(points[..., 2] > z - 25, ease(room / 500), 0))
            return rise * edge
        if self.roof:
            rise = rise * np.clip(1 - points[..., 2] / self.roof, 0, 1)
        return rise

    def gradient(self, point):
        (x, y, z), d = point, 40.0
        east, west, north, south = self.lift(np.array([(x + d, y, z), (x - d, y, z), (x, y + d, z), (x, y - d, z)]))
        return (east - west) / (2 * d), (north - south) / (2 * d)

    def lines(self, low, high, world):
        """Coupes d'un bloc entre deux abscisses ; world : l'axe du monde qu'elles suivent, dont les coupes tombent alors aux mêmes endroits d'un bloc à l'autre."""
        a, b = (self.low[world], self.high[world]) if world is not None else (low, high)
        grid = np.concatenate([np.arange(math.floor(low / COARSE) * COARSE, a, COARSE), np.arange(math.floor(a / COARSE) * COARSE, b, FINE), np.arange(math.ceil(b / COARSE) * COARSE, high, COARSE)])
        return np.concatenate([[low], np.unique(grid[(grid > low + 1) & (grid < high - 1)]), [high]])

    def block(self, piece):
        """Triangles d'un bloc ou d'une rampe, déformés."""
        at, size = (np.array([piece[key][k] for k in "xyz"]) for key in ("at", "size"))
        frame = axes(*piece["rotation"].values())
        wedge = piece["mesh"] == "kit__wedge"
        quarter = abs(frame[0, 2]) < 1e-3 and min(abs(frame[0, :2])) < 1e-3
        cuts = []
        for k in (0, 1):
            if quarter:
                world = int(abs(frame[k, 1]) > 0.5)
                sign, middle = np.sign(frame[k, world]), at[world]
                cuts.append(np.sort((self.lines(middle - size[k] / 2, middle + size[k] / 2, world) - middle) * sign))
            else:
                cuts.append(self.lines(-size[k] / 2, size[k] / 2, None))
        u, v = cuts
        top = lambda x: size[2] * (x / size[0] + 0.5 if wedge else np.ones_like(x))
        x, y = np.meshgrid(u, v, indexing="ij")
        # Les hauts murs sont coupés en hauteur là où le plafond arrête le terrain.
        tall = np.linspace(0, 1, 2 if not self.roof else max(2, int(size[2] / 150)))[:, None]
        faces = [np.stack([x, y, top(x)], 2), np.stack([x, y, 0 * x], 2)]
        faces += [np.stack([np.broadcast_to(u, (len(tall), len(u))), np.full((len(tall), len(u)), side), tall * top(u)], 2) for side in (v[0], v[-1])]
        faces += [np.stack([np.full((len(tall), len(v)), side), np.broadcast_to(v, (len(tall), len(v))), tall * top(np.full(len(v), side))], 2) for side in (u[0], u[-1])]
        out = [(-size[2] if wedge else 0, 0, size[0]) if wedge else (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)]
        kept = []
        for grid, normal in zip(faces, out):
            corners = mesh.triangles(grid)
            facing = mesh.facing(corners)
            solid = np.linalg.norm(facing, axis=1) > 1e-3
            corners = corners[solid]
            if len(corners):
                corners = corners @ frame + at
                wrong = mesh.facing(corners) @ (np.array(normal, float) @ frame) < 0
                corners[wrong] = corners[wrong][:, ::-1]
                kept.append(corners)
        return self.bend(np.concatenate(kept))

    def bend(self, corners):
        corners = corners.copy()
        corners[..., 2] += self.lift(corners)
        return corners


def cells(c, piece):
    """Encombrement au sol d'un objet : dimensions, et centre de l'ensemble s'il se répète."""
    size, name = piece.get("size"), piece["mesh"]
    if not (size and size["x"]):
        size = dict(zip("xyz", c.sizes(name, size["z"] if size else 0)))
    size = np.array([size[k] for k in "xyz"])
    at, frame = np.array([piece["at"][k] for k in "xyz"]), axes(*piece["rotation"].values())
    if piece.get("count"):
        reach = np.array([(piece["count"][k] - 1) * piece["step"][k] for k in "xyz"])
        return size + abs(reach), at + reach * (0.5, 0.5, 0) @ frame, frame
    return size, at, frame


def families(c, rigid):
    """Pièces rigides à déplacer ensemble : meuble et contenu, maison et façade, objet posé sur un autre."""
    boxes = [cells(c, piece) for piece in rigid]
    owner = list(range(len(rigid)))
    named = {}
    for i, piece in enumerate(rigid):
        if "group" in piece:
            owner[i] = named.setdefault(piece["group"], i)
    middles = np.array([middle for _, middle, _ in boxes]).reshape(-1, 3)
    sizes = np.array([size for size, _, _ in boxes]).reshape(-1, 3)
    for i, (size, middle, _) in enumerate(boxes):
        if owner[i] != i or "group" in rigid[i]:
            continue
        near = np.flatnonzero((np.linalg.norm(middles[:, :2] - middle[:2], axis=1) < np.linalg.norm(sizes[:, :2], axis=1) / 2 + 10) & (middles[:, 2] < middle[2] - 3) & (middles[:, 2] + sizes[:, 2] > middle[2] - 4))
        near = [j for j in near if (abs(boxes[j][2][:2, :2] @ (middle - middles[j])[:2]) < sizes[j, :2] / 2 + 8).all()]
        if near:
            owner[i] = min(near, key=lambda j: sizes[j, 0] * sizes[j, 1])
    root = lambda i: i if owner[i] == i else root(owner[i])
    groups = {}
    for i in range(len(rigid)):
        groups.setdefault(root(i), []).append(i)
    return [(head, members, boxes) for head, members in groups.items()]


def settle(c, land, rigid):
    """Pose chaque famille sur le terrain : couchée sur la pente si elle est basse, d'aplomb sinon, blocs prolongés jusqu'au sol."""
    for head, members, boxes in families(c, rigid):
        size, anchor, _ = boxes[head]
        corners = np.concatenate([boxes[i][1] + np.array([(u * s[0] / 2, v * s[1] / 2, 0) for u in (-1, 1) for v in (-1, 1)]) @ boxes[i][2] for i in members for s in (boxes[i][0],)])
        ground = min(boxes[i][1][2] for i in members)
        wide = np.ptp(corners[:, :2], axis=0).max()
        tall = max(boxes[i][1][2] + boxes[i][0][2] for i in members) - ground
        corners = corners * (1, 1, 0) + (0, 0, ground)
        built = any(rigid[i]["mesh"] in ("Box", "Cylinder") and boxes[i][1][2] < ground + 5 and rigid[i].get("solid") is not False for i in members)
        spin, middle = np.eye(3), np.append(anchor[:2], ground)
        around = land.lift(corners)
        if tall < 1.1 * wide and not (built and (tall > 350 or wide > 900)):
            spin, rise = leaning(land.gradient(middle)), float(land.lift(middle))
        elif built:
            rise = float(max(around.max(), land.lift(middle)))
        else:
            rise = float(land.lift(middle) if wide > 500 else min(around.min(), land.lift(middle)))
        upright = np.allclose(spin, np.eye(3))
        for i in members:
            piece = rigid[i]
            at = np.array([piece["at"][k] for k in "xyz"])
            moved = middle + (at - middle) @ spin + (0, 0, rise)
            if upright and piece["mesh"] in ("Box", "Cylinder") and at[2] < ground + 5 and piece.get("size") and not piece.get("mass"):
                drop = max(0.0, rise - float(around.min())) + 2
                moved[2] -= drop
                piece["size"]["z"] = round(piece["size"]["z"] + drop, 2)
            piece["at"] = dict(zip("xyz", (round(float(v), 2) for v in moved)))
            if not upright:
                piece["rotation"] = angles(axes(*piece["rotation"].values()) @ spin)


def track(c, land):
    """Piste de jouet : seuls le ruban, ses piliers et sa trajectoire prennent le relief ; la pièce reste plane."""
    for name in [n for n in c.surfaces if n.startswith("track")]:
        c.reshape(name, land.bend(split(c.surfaces[name], 60)))
    centre = lambda lamp: np.array(list(lamp["at"].values()))
    path = np.array([list(p.values()) for p in c.data["route"]])
    for lamp in c.data["lamps"]:
        if np.linalg.norm(path[:, :2] - centre(lamp)[:2], axis=1).min() < 120:
            lamp["at"]["z"] = round(lamp["at"]["z"] + float(land.lift(centre(lamp))), 2)
    covers = {}
    for piece in c.data["pieces"]:
        if piece.get("track") and piece.get("group"):
            covers.setdefault(piece["group"], []).append(piece)
            del piece["track"]
    for parts in covers.values():
        # Tunnel : hissé avec la piste, ses flancs prolongés jusqu'au sol.
        rise = float(land.lift(np.mean([centre(piece) for piece in parts], axis=0)))
        ground = min(piece["at"]["z"] for piece in parts)
        for piece in parts:
            part = "size" if piece["at"]["z"] < ground + 10 else "at"
            piece[part]["z"] = round(piece[part]["z"] + rise, 2)
    bare = []
    for piece in c.data["pieces"]:
        if piece.pop("track", None) and not piece["mesh"].startswith("@__"):
            at = np.array([piece["at"][k] for k in "xyz"])
            rise = float(land.lift(at))
            if piece["mesh"] == "Cylinder":
                # Pilier, puis son pied : inutiles là où le ruban touche encore le sol.
                if piece["size"]["x"] < 20:
                    piece["size"]["z"] = round(piece["size"]["z"] + rise, 2)
                    low = piece["size"]["z"] < 20
                if low:
                    bare.append(id(piece))
            else:
                piece["at"]["z"] = round(piece["at"]["z"] + rise, 2)
                piece["rotation"] = angles(axes(*piece["rotation"].values()) @ leaning(land.gradient(at)))
    c.data["pieces"] = [piece for piece in c.data["pieces"] if id(piece) not in bare]


def build(c, slope=0.16, high=900.0, wave=4500.0, seed=1, plots=(), only_track=False):
    """slope : pente que 97 % du tour ne dépasse pas ; high : dénivelé au plus ; wave : distance moyenne entre deux bosses, cm. Cotes après agrandissement."""
    data = c.data
    path = mesh.spline([tuple(p.values()) for p in data["route"]], STEP)[:-1]
    k = c.scale
    plots = [tuple(v * k for v in plot) for plot in plots]
    land = Terrain(path, slope, high, wave, seed, c.roof * k if c.roof and not only_track else None, plots, bool(c.roof or plots or only_track))
    # Jalons serrés : en ligne droite, le tracé doit suivre le terrain comme la chaussée.
    jalons = path[::6] + mesh.UP * land.lift(path[::6])[:, None]
    data["route"] = [dict(zip("xyz", (round(float(v), 2) for v in p))) for p in jalons]
    for p in data["boosts"]:
        p["z"] = round(p["z"] + float(land.lift(tuple(p.values()))), 2)
    if only_track:
        track(c, land)
    else:
        for name in list(c.surfaces):
            c.reshape(name, land.bend(split(c.surfaces[name], 150)))
        for lamp in data["lamps"]:
            lamp["at"]["z"] = round(lamp["at"]["z"] + float(land.lift(tuple(lamp["at"].values()))), 2)
        kept, rigid, sheets = [], [], {}
        for piece in data["pieces"]:
            if piece["mesh"].startswith("@__"):
                kept.append(piece)
                continue
            size, shaped = piece.get("size"), piece["mesh"] in ("Box", "kit__wedge")
            if shaped and not piece.get("mass") and not piece.get("count") and "group" not in piece and not c.panelled(piece) and max(size["x"], size["y"]) > LONG and (
                    land.roof or piece["mesh"] == "kit__wedge" or size["z"] < 120 or not land.plots and min(size["x"], size["y"]) < 130):
                # Un maillage par matériau pour ce qui est plat, par plan pour les murs.
                thin = 0 if size["x"] < size["y"] else 1
                plane = 0 if size["z"] < 120 else (thin, round(piece["at"]["xy"[thin]] / 60), piece["rotation"]["y"])
                sheets.setdefault((piece.get("material"), piece.get("solid", True), plane), []).append(land.block(piece))
            else:
                rigid.append(piece)
        settle(c, land, rigid)
        data["pieces"] = kept + rigid
        for n, ((material, solid, _), parts) in enumerate(sheets.items()):
            c.shape(f"sol{n}", np.concatenate(parts), material, solid)
    path = mesh.spline([tuple(p.values()) for p in data["route"]], STEP)[:-1]
    climb = abs(np.roll(path[:, 2], -5) - np.roll(path[:, 2], 5)) / (10 * STEP)
    print(f"   relief : dénivelé {np.ptp(path[:, 2]) / 100:.1f} m, {100 * np.mean(climb > 0.03):.0f} % du tour en pente, {100 * np.percentile(climb, 97):.0f} % au plus fort")
