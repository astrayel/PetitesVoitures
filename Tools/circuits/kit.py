"""Vocabulaire commun des circuits : un script par circuit décrit ses pièces en cm et écrit Content/Circuits/<id>.json."""
import json
import math
import random
import sys
from contextlib import contextmanager
from functools import wraps
from pathlib import Path

import numpy as np

import dress
import mesh
import relief
import ride

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "assets"))
from packs import packs  # noqa: E402

OUTPUT = ROOT / "Content" / "Circuits"
SIZES = json.loads((ROOT / "Tools" / "assets" / "sizes.json").read_text(encoding="utf-8"))
FOLIAGE = {name for name, prop in json.loads((ROOT / "Tools" / "assets" / "props.json").read_text(encoding="utf-8")).items() if prop.get("foliage")}
MATERIALS = json.loads((ROOT / "Tools" / "assets" / "materials.json").read_text(encoding="utf-8"))
# Planches des rayonnages : hauteur, place au-dessus, largeur, profondeur, décalage vers la façade ; mesurées sur les maillages.
SHELVES = json.loads((ROOT / "Tools" / "assets" / "shelves.json").read_text(encoding="utf-8"))
TURN = {name: turn for name, (_, turn) in packs().items()}
CLEARANCE = 15.0
# Décors dessinés à taille réelle pour des voitures au 1/10, puis agrandis d'autant : des voitures au 1/18, des pistes plus larges et plus longues à leur échelle.
SCALE = 1.75
# Longueur de la grille de départ (PVCircuit.cpp), de la ligne à la dernière voiture, cm.
GRID = 720


def xyz(x, y, z=0.0):
    return {key: round(float(value), 2) for key, value in zip("xyz", (x, y, z))}


def rounded(corners, radius=90.0, closed=True):
    """Ligne brisée aux angles arrondis : tracé d'allées et de rues. Un coin peut porter son propre rayon en 4e valeur."""
    points, count = [], len(corners)
    for i, corner in enumerate(corners):
        here = np.array(corner[:3], float)
        if not closed and i in (0, count - 1):
            points.append(here)
            continue
        before, after = (np.array(corners[j % count][:3], float) - here for j in (i - 1, i + 1))
        reach = min(corner[3] if len(corner) > 3 else radius, np.linalg.norm(before) * 0.48, np.linalg.norm(after) * 0.48)
        a, b = here + mesh.unit(before) * reach, here + mesh.unit(after) * reach
        points += [a, (a + b) / 4 + here / 2, b]
    # La courbe du jeu déborde quand un court virage suit une longue ligne droite : jalons de plus en plus espacés entre les deux.
    path = []
    for a, b in zip(points, points[1:] + points[:1] if closed else points[1:]):
        length, near = np.linalg.norm(b - a), []
        gap = radius * 0.7
        while gap * 2 < length * 0.8:
            near.append(gap / length)
            gap *= 2
        path += [a] + [a + (b - a) * t for t in near + [1 - t for t in reversed(near)]]
    if not closed:
        path.append(points[-1])
    return [tuple(float(v) for v in point) for point in path]


def stroll(path, start, step, margin):
    """Marche régulière le long d'un chemin : (point, cap en degrés, pente en degrés), de `start` à `margin` de la fin."""
    walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for at in np.arange(start, walked[-1] - margin, step):
        here, ahead = (np.array([np.interp(at + d, walked, path[:, k]) for k in range(3)]) for d in (0, 10))
        dx, dy, dz = ahead - here
        yield here, math.degrees(math.atan2(dy, dx)), math.degrees(math.asin(np.clip(dz / 10, -0.5, 0.5)))


def loop(entry, heading, radius, shift):
    """Points et verticales d'un looping : entre et ressort au sol, décalé de `shift` vers la droite."""
    forward = np.array([math.cos(math.radians(heading)), math.sin(math.radians(heading)), 0])
    side = np.cross(mesh.UP, forward)
    turns = np.linspace(0, math.tau, 13)
    return [tuple(np.array(entry, float) + forward * radius * math.sin(a) + mesh.UP * radius * (1 - math.cos(a)) + side * shift * a / math.tau) for a in turns]


class Circuit:
    def __init__(self, name, laps=3, sun=(-35, 60), sun_lux=60000, max_offset=300, arena=False, ambience="amb_home", night=0.0, fog=0.0, exposure=0.0, scale=None, half=None):
        """scale : agrandissement à l'écriture, SCALE sauf dans une arène ; half : demi-largeur de la chaussée, déduite de max_offset si elle n'est pas dite, nulle pour une piste de jouet déjà bordée."""
        self.scale = scale or (1.0 if arena else SCALE)
        half = half if half is not None else 0 if arena or max_offset <= 150 else min(190, max(130, max_offset * 0.55))
        self.data = {"ambience": ambience, "name": name, "laps": laps, "arena": arena, "maxOffset": max_offset, "halfWidth": half, "sun": {"x": sun[0], "y": sun[1]}, "sunLux": sun_lux,
                     "nightGlow": night, "fog": fog, "exposure": exposure, "route": [], "pieces": [], "lamps": [], "boosts": []}
        self.surfaces, self.hills, self.decor, self.roof, self.family = {}, None, None, None, None

    def route(self, *points):
        self.data["route"] = [xyz(*point) for point in points]

    def add(self, mesh, at, size=0, material=None, yaw=0.0, pitch=0.0, roll=0.0, mass=0.0, breaks=0.0, solid=True, count=None, step=None):
        """at : centre de la base. size : dimensions d'une forme simple, ou hauteur d'un objet de /Game/Props (0 : taille réelle).
        count, step : répétition dans le repère de l'objet."""
        size = size if isinstance(size, tuple) else (0, 0, size)
        piece = {"mesh": mesh, "at": xyz(*at), "rotation": xyz(pitch, yaw + TURN.get(mesh, 0), roll)}
        if any(size):
            piece["size"] = xyz(*size)
        piece.update({key: value for key, value in (("material", material), ("mass", mass), ("break", breaks)) if value})
        if not solid or mesh in FOLIAGE:
            piece["solid"] = False
        if self.family:
            piece["group"] = self.family
        if count:
            piece.update(count=dict(zip("xyz", map(int, (*count, 1, 1)))), step=xyz(*(*step, 0, 0)[:3]))
        self.data["pieces"].append(piece)

    @contextmanager
    def whole(self, **marks):
        """Tout ce qui s'ajoute ici forme un seul objet, que le relief déplacera d'un bloc ; marks : propres à chaque pièce."""
        first = len(self.data["pieces"])
        outer, self.family = self.family, self.family or len(self.data["pieces"]) + 1
        yield
        self.family = outer
        for piece in self.data["pieces"][first:]:
            piece.update(marks)

    @staticmethod
    def together(build):
        """Méthode dont les pièces forment un seul objet."""
        @wraps(build)
        def run(self, *args, **options):
            with self.whole():
                return build(self, *args, **options)
        return run

    @staticmethod
    def panelled(piece):
        """Image étirée sur la pièce, et non matière à l'échelle du monde."""
        return MATERIALS.get(piece.get("material"), {}).get("panel", False)

    @together
    def shelf(self, name, x, y, z=0.0, yaw=0.0, goods=(), seed=0, levels=slice(None), spare=0.0):
        """Meuble tourné vers yaw, garni de rangées alignées de `goods` ; spare : part laissée vide."""
        self.add(name, (x, y, z), yaw=yaw)
        pick, frame = random.Random(seed), math.radians(yaw + TURN.get(name, 0))
        for low, space, width, depth, shift in SHELVES[name][levels] if goods else ():
            cursor, end = -width / 2, width / 2
            while cursor < end:
                item = pick.choice(goods)
                turn = round(TURN.get(item, 0) - TURN.get(name, 0)) % 360
                across, deep, tall = SIZES[item] if turn % 180 == 0 else (SIZES[item][k] for k in (1, 0, 2))
                across, deep = across + 0.8, deep + 0.8
                if across > end - cursor:
                    break
                if tall > space - 1 or deep > depth + 4 or pick.random() < spare:
                    cursor += min(across, 12)
                    continue
                wide, rows = min(pick.randint(2, 5), int((end - cursor) / across)), max(1, min(2, int(depth / deep)))
                layers = max(1, min(3, int((space - 1) / tall))) if tall < 16 else 1
                u, v = cursor + across / 2, shift + depth / 2 - deep / 2
                spot = x + u * math.cos(frame) - v * math.sin(frame), y + u * math.sin(frame) + v * math.cos(frame), z + low
                count, step = {0: ((wide, rows), (across, -deep)), 90: ((rows, wide), (-deep, -across)),
                               180: ((wide, rows), (-across, deep)), 270: ((rows, wide), (deep, across))}[turn]
                self.add(item, spot, yaw=yaw, count=(*count, layers), step=(*step, tall + 0.2), solid=False)
                cursor += wide * across + 1

    def aisle(self, name, x0, y0, x1, y1, yaw, goods, seed=0, **options):
        """Rangée de meubles côte à côte le long de (x0, y0)-(x1, y1), tous tournés vers yaw."""
        length, wide = math.hypot(x1 - x0, y1 - y0), SIZES[name][0 if TURN.get(name) else 1]
        many = max(1, int(length / wide))
        for i in range(many):
            t = (i + 0.5) * wide / length + (1 - many * wide / length) / 2
            self.shelf(name, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, yaw=yaw, goods=goods, seed=seed * 100 + i, **options)

    def box(self, x0, y0, x1, y1, z0, z1, material, **options):
        self.add("Box", ((x0 + x1) / 2, (y0 + y1) / 2, z0), (abs(x1 - x0), abs(y1 - y0), z1 - z0), material, **options)

    def floor(self, x0, y0, x1, y1, material, edge=0.0):
        """Sol ; edge : débord sous les murs. Une dalle mince laisserait Lumen voir le ciel au travers, comme un plafond."""
        self.box(x0 - edge, y0 - edge, x1 + edge, y1 + edge, -60, 0, material)

    def ceiling(self, x0, y0, x1, y1, height, material="Ceiling"):
        self.roof = height
        self.box(x0, y0, x1, y1, height, height + 80, material)

    def wall(self, start, end, material, openings=(), height=260.0, thickness=12.0, skirting="Painted_White"):
        """Mur droit selon X ou Y. openings : (position le long du mur, largeur, bas, haut) pour portes et fenêtres."""
        (x0, y0), (x1, y1) = start, end
        length = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / length, (y1 - y0) / length

        def part(a, b, z0, z1, depth, surface, solid=True):
            if b - a < 0.5 or z1 - z0 < 0.5:
                return
            px, py = abs(uy) * depth / 2, abs(ux) * depth / 2
            self.box(min(x0 + ux * a, x0 + ux * b) - px, min(y0 + uy * a, y0 + uy * b) - py,
                     max(x0 + ux * a, x0 + ux * b) + px, max(y0 + uy * a, y0 + uy * b) + py, z0, z1, surface, solid=solid)

        # Plinthes et encadrements sans collision : une caisse qui monte sur leur arête est projetée.
        cursor = 0.0
        for center, width, low, high in sorted(openings):
            a, b = center - width / 2, center + width / 2
            part(cursor, a, 0, height, thickness, material)
            part(cursor, a, 0, 8, thickness + 2.5, skirting, False)
            part(a, b, 0, low, thickness, material)
            part(a, b, high, height, thickness, material)
            frame = thickness + 4
            part(a - 5, a, low, high + 5, frame, skirting, False)
            part(b, b + 5, low, high + 5, frame, skirting, False)
            part(a, b, high, high + 5, frame, skirting, False)
            cursor = b
        part(cursor, length, 0, height, thickness, material)
        part(cursor, length, 0, 8, thickness + 2.5, skirting, False)

    @together
    def table(self, x, y, width, depth, height, material, yaw=0.0, legs=5.0):
        """Table dont on passe entre les pieds."""
        turn = math.radians(yaw)
        self.add("Box", (x, y, height - 3), (width, depth, 3), material, yaw=yaw)
        for sx in (-1, 1):
            for sy in (-1, 1):
                dx, dy = sx * (width / 2 - legs), sy * (depth / 2 - legs)
                self.add("Box", (x + dx * math.cos(turn) - dy * math.sin(turn), y + dx * math.sin(turn) + dy * math.cos(turn), 0),
                         (legs, legs, height - 3), material, yaw=yaw)

    def ramp(self, x, y, length, width, height, material, yaw=0.0):
        """Plan incliné qui monte dans la direction yaw ; (x, y) est son milieu."""
        self.add("kit__wedge", (x, y, -0.5), (length, width, height + 0.5), material, yaw=yaw)

    def surface(self, name, grid, material, solid=True):
        """Surface propre au circuit, points en cm dans son repère ; voir mesh.triangles."""
        self.shape(name, mesh.triangles(grid), material, solid)

    def shape(self, name, corners, material, solid=True):
        """Maillage quelconque propre au circuit, triangles en cm."""
        self.add(f"@__{name}", (0, 0, 0), 0, material, solid=solid)
        self.reshape(name, corners)

    def reshape(self, name, corners):
        """Remplace les triangles d'une surface ; sa pièce se pose au milieu de leur base."""
        self.surfaces[name] = corners
        low, high = corners.min((0, 1)), corners.max((0, 1))
        next(p for p in reversed(self.data["pieces"]) if p["mesh"] == f"@__{name}")["at"] = xyz((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2])

    def relief(self, **options):
        """Donne à l'écriture un relief à tout le circuit, décor compris ; voir relief.build."""
        self.hills = options

    def dress(self, theme, seed=1):
        """Garnit à l'écriture les abords de la piste ; voir dress.py et themes.py."""
        self.decor = theme, seed

    @staticmethod
    def sizes(name, height=0.0):
        """Encombrement d'un objet ramené à `height` (0 : taille réelle)."""
        real = SIZES[name]
        return [v * height / real[2] if height else v for v in real]

    @staticmethod
    def turn(name):
        return TURN.get(name, 0)

    def ribbon(self, name, path, width, material, thickness=4.0, rim=0.0, rim_width=2.0, bank=None, ups=None, rim_material=None):
        """Piste d'épaisseur donnée le long d'un chemin, avec rebords éventuels."""
        half = width / 2
        parts = [("", material, [(-half, 0), (half, 0), (half, -thickness), (-half, -thickness), (-half, 0)])]
        if rim:
            edge = half + rim_width
            parts += [(f"_{side}", rim_material or material, [(x * side, z) for x, z in shape][::side]) for side in (-1, 1)
                      for shape in [[(half, 0), (half, rim), (edge, rim), (edge, -thickness), (half, -thickness)]]]
        for suffix, surface, profile in parts:
            self.surface(name + suffix, mesh.sweep(path, profile, ups, bank), surface)

    def boost(self, x, y, z, yaw=0.0, pitch=0.0, width=64.0):
        """Plaque d'accélération : trois chevrons lumineux."""
        self.data["boosts"].append(xyz(x, y, z + 6))
        turn, half = math.radians(yaw), width / 4
        for k in range(3):
            for side in (-1, 1):
                u, v = k * 22 - 22, side * half
                self.add("Box", (x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn), z + u * math.sin(math.radians(pitch))),
                         (8, half * 2.2, 0.6), "Neon_Yellow", yaw=yaw + side * 35, pitch=pitch, solid=False)

    def lamp(self, x, y, z, lumens=2500, kelvin=2900, radius=700, color=None):
        """color : nom d'un matériau, dont la lampe prend la teinte."""
        entry = {"at": xyz(x, y, z), "lumens": lumens, "kelvin": kelvin, "radius": radius}
        if color:
            entry["color"] = dict(zip("rgba", (*(round(255 * v ** (1 / 2.2)) for v in MATERIALS[color]["tint"]), 255)))
        self.data["lamps"].append(entry)

    def lights(self, x0, y0, x1, y1, z, nx, ny, lumens=9000, kelvin=4300, tube=(120, 30), radius=1400, every=1):
        """Quadrillage de dalles lumineuses au plafond ; une sur `every` porte une vraie lampe, les autres ne font que briller."""
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
                self.add("Box", (x, y, z - 4), (*tube, 4), "Glow_White" if kelvin > 3500 else "Glow_Warm", solid=False)
                if (i + j) % every == 0:
                    self.lamp(x, y, z - 30, lumens, kelvin, radius)

    @together
    def block(self, x0, y0, x1, y1, height, facade, roof="Roof_Felt", z=0.0, parapet=30.0):
        """Immeuble : une façade étalée sur chaque côté, un toit débordant."""
        self.box(x0, y0, x1, y1, z, z + height, facade)
        self.box(x0 - 8, y0 - 8, x1 + 8, y1 + 8, z + height, z + height + parapet, roof)

    def clad(self, x0, y0, x1, y1, top, floors, middle, crown=None, corner=None):
        """Habille un immeuble de modules de façade ajustés à sa largeur, du haut vers le bas ; `middle` : modules alternés par étage."""
        for yaw, long, x, y in ((-90, x1 - x0, (x0 + x1) / 2, y0), (90, x1 - x0, (x0 + x1) / 2, y1), (180, y1 - y0, x0, (y0 + y1) / 2), (0, y1 - y0, x1, (y0 + y1) / 2)):
            out = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

            def row(name, z, levels, step):
                wide, deep, tall = SIZES[name]
                many = max(1, round(long / wide))
                each = long / many
                # Première cellule à gauche, dans le repère du module (façade vers son +Y).
                shift = (many - 1) * each / 2
                self.add(name, (x + out[0] * deep / 2 - out[1] * shift, y + out[1] * deep / 2 + out[0] * shift, z), (each, deep, tall),
                         yaw=yaw - 90, count=(many, 1, levels), step=(each, 0, step), solid=False)

            high = top
            if crown:
                high -= SIZES[crown][2]
                row(crown, high, 1, 0)
            for i, name in enumerate(middle):
                row(name, high - 300 * (i + 1), -(-(floors - i) // len(middle)), -300 * len(middle))
        if corner:
            for x in (x0, x1):
                for y in (y0, y1):
                    self.add(corner, (x, y, top - 300), count=(1, 1, floors + 1), step=(0, 0, -300), solid=False)

    def room(self, x0, y0, x1, y1, height, wall, floor, ceiling="Ceiling", openings=None, **options):
        """Pièce rectangulaire. openings : murs "S", "N", "O", "E" -> percements, voir wall()."""
        openings = openings or {}
        self.floor(x0, y0, x1, y1, floor, 6)
        if ceiling:
            self.ceiling(x0 - 12, y0 - 12, x1 + 12, y1 + 12, height, ceiling)
        for side, start, end in (("S", (x0, y0), (x1, y0)), ("N", (x0, y1), (x1, y1)), ("O", (x0, y0), (x0, y1)), ("E", (x1, y0), (x1, y1))):
            self.wall(start, end, wall, openings.get(side, ()), height=height, **options)

    @together
    def house(self, x, y, width, depth, yaw=0.0, facade="House_Front", wall="Render_Cream", roof="Roof_Tiles", height=560.0, pitch=0.55, z=0.0, chimney=True):
        """Maison à deux pans, façade tournée vers yaw ; (x, y) est son centre."""
        turn = math.radians(yaw)
        place = lambda u, v: (x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn))
        self.add("Box", (x, y, z), (depth, width, height), wall, yaw=yaw)
        self.panel(*place(depth / 2, 0), z, width, height, facade, yaw=yaw)
        self.panel(*place(-depth / 2, 0), z, width, height, facade, yaw=yaw + 180)
        self.add("kit__prism", (x, y, z + height), (depth + 90, width + 60, depth * pitch), roof, yaw=yaw)
        self.add("Box", (*place(depth / 2 + 40, 0), z), (70, 160, 12), "Sidewalk", yaw=yaw)
        if chimney:
            self.add("Box", (*place(-depth * 0.2, width * 0.3), z + height), (60, 90, depth * pitch + 60), "Brick_Red", yaw=yaw)

    def street(self, name, path, width=520.0, sidewalk=170.0, material="Asphalt", kerb=5.0, closed_line=True, walk="Sidewalk"):
        """Chaussée, trottoirs et ligne axiale le long d'un chemin ; la chaussée reste à la hauteur du chemin."""
        half, edge = width / 2, width / 2 + sidewalk
        self.data["halfWidth"] = round(half - min(12, half * 0.06), 1)
        self.surface(name, mesh.sweep(path, [(-half, 0), (0, 5), (half, 0)]), material)
        if sidewalk:
            for side in (-1, 1):
                # Bordures biseautées : une roue de 4 cm ne monte pas une marche.
                profile = [(half * side, -4), (half * side, 0), ((half + 30) * side, kerb), (edge * side, kerb), ((edge + 60) * side, -6)][::side]
                self.surface(f"{name}_walk{'LR'[side > 0]}", mesh.sweep(path, profile), walk)
        if closed_line:
            for here, heading, _ in stroll(path, 150, 420, 150):
                self.add("Box", (*here[:2], here[2] + 4.6), (160, 10, 0.8), "Road_Line", yaw=heading, solid=False)

    def panel(self, x, y, z, width, height, material, yaw=0.0, frame=None):
        """Image plate au mur, tournée vers yaw ; frame : matériau d'un cadre."""
        if frame:
            self.add("Box", (x, y, z - 5), (3, width + 10, height + 10), frame, yaw=yaw, solid=False)
        turn = math.radians(yaw)
        self.add("Box", (x + 1.5 * math.cos(turn), y + 1.5 * math.sin(turn), z), (3, width, height), material, yaw=yaw, solid=False)

    def hedge(self, x0, y0, x1, y1, height=170.0, depth=70.0, gaps=()):
        """Haie d'enceinte ; gaps : (côté S N O E, position, largeur) laissés ouverts."""
        for side, start, end, fixed in (("S", x0, x1, y0), ("N", x0, x1, y1), ("O", y0, y1, x0), ("E", y0, y1, x1)):
            cursor = start
            for a, b in [(p - w / 2, p + w / 2) for s, p, w in sorted(gaps) if s == side] + [(end, end)]:
                if a - cursor > 1:
                    spot = ((cursor, fixed - depth / 2, a, fixed + depth / 2) if side in "SN" else (fixed - depth / 2, cursor, fixed + depth / 2, a))
                    self.box(*spot, 0, height, "Hedge")
                cursor = b

    def tree(self, kind, x, y, height, yaw=0.0, z=0.0):
        """Feuillage traversé, tronc solide."""
        self.add(kind, (x, y, z), height, yaw=yaw, solid=False)
        self.add("Cylinder", (x, y, z), (height * 0.05, height * 0.05, height * 0.3), "Planks")

    def forest(self, x0, y0, x1, y1, count, seed, kinds=("Tree", "Tree_Big", "Tree_Jacaranda")):
        """Arbres autour du rectangle, pour fermer l'horizon."""
        pick = random.Random(seed)
        for i in range(count):
            t, side = pick.random(), i % 4
            x, y = ((x0 + t * (x1 - x0), y0 - pick.uniform(0, 500)), (x0 + t * (x1 - x0), y1 + pick.uniform(0, 500)),
                    (x0 - pick.uniform(0, 500), y0 + t * (y1 - y0)), (x1 + pick.uniform(0, 500), y0 + t * (y1 - y0)))[side]
            self.tree(kinds[i % len(kinds)], x, y, pick.uniform(450, 800), pick.randrange(360))

    @together
    def pile(self, prop, x, y, size, count=6, mass=0.2, material=None):
        """Pyramide d'objets légers à renverser."""
        width = size[0] if isinstance(size, tuple) else size
        height = size[2] if isinstance(size, tuple) else size
        rows = int((math.sqrt(8 * count + 1) - 1) / 2)
        for level in range(rows):
            for i in range(rows - level):
                self.add(prop, (x + (i - (rows - level - 1) / 2) * (width + 0.5), y, level * height), size, material, mass=mass)

    def boxes(self):
        """(centre, demi-dimensions, lacet, bas, haut, nom) des éléments fixes ou mobiles que la voiture peut heurter."""
        for piece in self.data["pieces"]:
            name = piece["mesh"]
            if piece.get("solid") is False or "__" in name:
                continue
            size, real = piece.get("size"), SIZES.get(name)
            if size and size["x"]:
                extent = [size[k] for k in "xyz"]
            elif real:
                extent = [v * (size["z"] / real[2] if size else 1) for v in real]
            else:
                continue
            yaw, count, step = math.radians(piece["rotation"]["y"]), piece.get("count", {"x": 1, "y": 1, "z": 1}), piece.get("step", {"x": 0, "y": 0, "z": 0})
            for i in range(count["x"]):
                for j in range(count["y"]):
                    dx, dy = i * step["x"], j * step["y"]
                    yield ((piece["at"]["x"] + dx * math.cos(yaw) - dy * math.sin(yaw), piece["at"]["y"] + dx * math.sin(yaw) + dy * math.cos(yaw)),
                           extent[0] / 2, extent[1] / 2, yaw, piece["at"]["z"], piece["at"]["z"] + extent[2], name, piece.get("mass", 0))

    def resize(self):
        """Agrandit le circuit de `scale`, objets, lampes et surfaces compris."""
        data, k = self.data, self.scale
        grow = lambda point, factor=k: {axis: round(value * factor, 2) for axis, value in point.items()}
        data.update(route=[grow(p) for p in data["route"]], boosts=[grow(p) for p in data["boosts"]], maxOffset=round(data["maxOffset"] * k, 1), halfWidth=round(data["halfWidth"] * k, 1), fog=data["fog"] / k)
        for piece in data["pieces"]:
            own = piece["mesh"].startswith("@__")
            size = piece.get("size") or (None if own else xyz(0, 0, SIZES[piece["mesh"]][2]))
            piece.update(at=grow(piece["at"]), **{key: grow(value) for key, value in (("size", size), ("step", piece.get("step"))) if value})
        for lamp in data["lamps"]:
            lamp.update(at=grow(lamp["at"]), radius=round(lamp["radius"] * k), lumens=round(lamp["lumens"] * k * k))
        self.surfaces = {name: corners * k for name, corners in self.surfaces.items()}

    def line_up(self):
        """Fait commencer la boucle là où la grille de 12 voitures tient en ligne droite, à l'écart des objets, et le plus près possible du départ dessiné."""
        points = np.array([list(p.values()) for p in self.data["route"]])
        path = mesh.spline(points, 20.0)[:-1]
        ahead, count = mesh.unit(np.roll(path, -1, 0) - path), len(path)
        blocks = [(np.array(at), max(hx, hy), low, high) for at, hx, hy, _, low, high, _, _ in self.boxes()]
        best = None
        for shift, point in enumerate(points):
            here = int(np.linalg.norm(path - point, axis=1).argmin())
            grid = np.arange(here - GRID // 20, here + 6) % count
            course = mesh.unit(ahead[grid].mean(0))
            bend = math.degrees(math.acos(min(1, (ahead[grid] @ course).min())))
            straight = np.argmax(np.append(ahead[(here + np.arange(50)) % count] @ course < 0.985, True))
            spots = path[grid]
            busy = sum(bool(((np.linalg.norm(spots[:, :2] - at, axis=1) < 25 + reach) & (low < spots[:, 2] + 12) & (high > spots[:, 2] + 3)).any()) for at, reach, low, high in blocks if reach < 60)
            cost = max(0, bend - 1) * 5 + min(busy, 5) * 2 + (50 - straight) * 0.06 + min(here, count - here) * 0.003
            if best is None or cost < best[0]:
                best = cost, shift, bend, busy, here * 0.2
        _, shift, bend, busy, moved = best
        self.data["route"] = self.data["route"][shift:] + self.data["route"][:shift]
        if shift or bend > 1 or busy:
            print(f"   départ avancé de {moved:.0f} m, courbure {bend:.1f}°, {busy} objets sur la grille")

    def check(self):
        """Ce qui empiète sur la trajectoire, à la largeur d'une voiture près."""
        path = mesh.spline([tuple(p.values()) for p in self.data["route"]], 15.0)
        found = {}
        for (x, y), hx, hy, yaw, low, high, name, mass in self.boxes():
            if mass:
                continue
            dx, dy = path[:, 0] - x, path[:, 1] - y
            u, v = dx * math.cos(yaw) + dy * math.sin(yaw), -dx * math.sin(yaw) + dy * math.cos(yaw)
            hit = (abs(u) < hx + CLEARANCE) & (abs(v) < hy + CLEARANCE) & (low < path[:, 2] + 12) & (high > path[:, 2] + 3)
            if hit.any():
                found[f"{name} ({x:.0f}, {y:.0f}, {low:.0f}-{high:.0f})"] = tuple(int(c) for c in path[hit][len(path[hit]) // 2])
        length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        return length, found

    def save(self, name):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        self.resize()
        if self.data["route"] and not self.data["arena"]:
            self.line_up()
        if self.decor:
            dress.build(self, *self.decor)
        length, found = self.check() if self.data["route"] else (0, {})
        # En dernier : tout se pose et se contrôle sur le plan, que le terrain déplace ensuite d'un bloc.
        if self.hills is not None:
            relief.build(self, **self.hills)
        for piece in self.data["pieces"]:
            piece.pop("group", None)
            piece.pop("track", None)
        for surface, corners in self.surfaces.items():
            mesh.write(f"{name}__{surface}", corners)
        for old in mesh.OUTPUT.glob(f"{name}__*.glb"):
            if old.stem.split("__", 1)[1] not in self.surfaces:
                old.unlink()
        text = json.dumps(self.data, ensure_ascii=False, separators=(",", ":")).replace("@__", f"{name}__")
        (OUTPUT / f"{name}.json").write_text(text + "\n", encoding="utf-8")
        if not self.data["route"]:
            return
        print(f"{name} : {self.data['name']}, {length / 100:.0f} m, {len(self.data['pieces'])} pièces, {len(self.surfaces)} surfaces, {len(self.data['lamps'])} lampes")
        for what, where in found.items():
            print(f"   gêne {what} vers {where}")
        rough = [] if self.data["arena"] else ride.check(self)
        for what in ("piste", "retour"):
            places = [f"{m} m ({x}, {y})" for m, kind, x, y in rough if kind == what]
            if places:
                print(f"   cassures {what} : {len(places)}, " + ", ".join(places[:8]))


# Formes unitaires (1 m) communes à tous les circuits, étirées par la taille de l'élément.
def solid(profile):
    """Prisme fermé de profil (x, z) donné, étendu de y = 0 à 100."""
    rows = [[(x, y, z) for x, z in (*profile, profile[0])] for y in (100, 0)]
    middle = np.mean(profile, axis=0)
    return [[(middle[0], 100, middle[1])] * len(rows[0]), *rows, [(middle[0], 0, middle[1])] * len(rows[0])]


mesh.write("kit__wedge", mesh.triangles(solid([(0, 0), (100, 100), (100, 0)])))
mesh.write("kit__prism", mesh.triangles(solid([(0, 0), (50, 100), (100, 0)])))
mesh.write("kit__pipe", mesh.triangles(mesh.sweep([(0, 50, 50), (50, 50, 50), (100, 50, 50)], [(r * math.cos(a), r * math.sin(a)) for r, turn in ((50, -1), (45, 1)) for a in np.linspace(0, turn * math.tau, 25)])))
