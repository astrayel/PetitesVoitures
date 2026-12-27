"""Ville-jouet du pack Low Poly Town, au 1/6, posée sur un tapis de jeu dans une ludothèque à taille réelle."""
import math
import random

import numpy as np

import mesh
from kit import SIZES, Circuit, rounded, stroll
from miniature import small_street
from toytrack import TOYS, toys

SCALE = 1 / 6
HOUSES = [f"House_{i}" for i in (2, 7, 12, 1, 9, 17, 4, 13, 20, 6, 11, 18, 3, 14, 10, 5, 8, 16, 15, 21)] + ["Garrage_1", "Garrage_2"]
# Mobilier de rue le long du trottoir, puis verdure : (nom, masse). Panneaux et feux sont collés : leur pied ne les tient pas debout.
STREET = [("Street_Light_2", 0.8), ("Hydrant", 0.2), ("Bench", 0.4), ("MailBox", 0.2), ("Street_Light_2", 0.8), ("DustBin_1", 0.2), ("SignBoard_1", 0), ("Traffic_Light_2", 0), ("DustBin_2", 0.4), ("SignBoard_3", 0), ("Road_Barrier", 0.4)]
GREEN = [("Tree_1", 0), ("Bush_4", 0), ("Tree_3", 0), ("Barrel_2A", 0.3), ("Tree_2", 0), ("Bush_3", 0), ("Crate_1", 0.2), ("Tree_4", 0), ("Lumber", 0.4), ("Bush_1", 0), ("Mushrooms_1", 0)]
RISE = 85


def town(x1=4250, y1=2950):
    c, pick = Circuit("La ville en bois", laps=3, sun=(-32, 65), sun_lux=9000, max_offset=200, ambience="amb_play"), random.Random(6)
    margin = 420
    c.room(-margin, -margin, x1 + margin, y1 + margin, 480, "Plaster_Blue", "Oak_Floor", openings={side: [(at, 260, 90, 380) for at in range(400, int(x1), 520)] for side in "SN"})
    c.box(0, 0, x1, y1, 0, 2, "Court_Green")
    for a, b in (((0, 0), (x1, 14)), ((0, y1 - 14), (x1, y1)), ((0, 14), (14, y1 - 14)), ((x1 - 14, 14), (x1, y1 - 14))):
        c.box(*a, *b, 0, 6, "Plywood")
    # Tracé en huit : la rue du retour enjambe l'avenue par un pont.
    z = 3
    corners = [(300, 300, z), (1800, 300, z), (1800, 1700, z), (2700, 1700, z), (2700, 2600, z), (3900, 2600, z), (3900, 300, z), (2700, 300, z), (2700, 1000, z), (2330, 1000, z), (1980, 1000, RISE), (1620, 1000, RISE), (1270, 1000, z), (950, 1000, z), (950, 1700, z), (1400, 1700, z), (1400, 2600, z), (300, 2600, z)]
    path = mesh.spline(rounded(corners, 190), 30.0)
    high = path[:, 2] > z + 0.5
    first, last = np.flatnonzero(high)[[0, -1]] + (-1, 2)
    around = np.concatenate([path[last - 1:-1], path[:first + 1]])
    small_street(c, "road", around, material="Rubber", walk="Plywood")
    bridge = path[first:last]
    small_street(c, "bridge", bridge, sidewalk=0, material="Rubber")
    c.ribbon("deck", bridge - (0, 0, 0.5), 176, "Planks", thickness=5, rim=16, rim_width=5, rim_material="Painted_Red")
    for x in (1980, 1620):
        for y in (930, 1070):
            c.add("Cylinder", (x, y, 0), (22, 22, RISE - 6), "Painted_White")
    c.route(*[(px, py, pz + 6) for px, py, pz in np.roll(path[:-1], -14, axis=0)[::3]])

    taken = []

    def put(name, x, y, yaw=0.0, mass=0.0, gap=8.0, clear=100.0, base=2):
        """Pose un élément de la ville s'il laisse la rue et ses voisins libres ; les rues suivent les axes, un rectangle droit suffit."""
        prop = f"Town_{name}"
        wide, deep, tall = (v * SCALE for v in SIZES[prop])
        # La façade du modèle regarde +Y : au lacet 0 d'un objet du jeu, sa largeur est donc selon Y.
        hx, hy = (deep / 2, wide / 2) if round(yaw / 90) % 2 == 0 else (wide / 2, deep / 2)
        near = (abs(path[:, 0] - x) < hx + clear) & (abs(path[:, 1] - y) < hy + clear)
        if near.any() or not (20 + hx < x < x1 - 20 - hx and 20 + hy < y < y1 - 20 - hy) or any(abs(x - u) < hx + a + gap and abs(y - v) < hy + b + gap for u, v, a, b in taken):
            return False
        taken.append((x, y, hx, hy))
        c.add(prop, (x, y, base), tall, yaw=yaw, mass=mass)
        return True

    put("Gas_Station", 3300, 1200, 0)
    for i, name in enumerate(("Container_1", "Container_2", "Container_1")):
        put(name, 2250, 1330 + i * 62, 90)
    waiting = HOUSES * 3
    for here, turn, slope in stroll(path, 50, 25, 0):
        for side in (-1, 1):
            if abs(slope) < 1 and here[2] < 10:
                yaw = turn - 90 * side
                reach = 118 + SIZES[f"Town_{waiting[0]}"][1] * SCALE / 2
                if put(waiting[0], here[0] + reach * math.cos(math.radians(yaw + 180)), here[1] + reach * math.sin(math.radians(yaw + 180)), yaw, clear=112):
                    waiting.append(waiting.pop(0))
    kinds = list(STREET)
    for here, turn, slope in stroll(path, 90, 95, 0):
        for side in (-1, 1):
            a = math.radians(turn + 90 * side)
            name, mass = kinds[0]
            if put(name, here[0] + 103 * math.cos(a), here[1] + 103 * math.sin(a), turn - 90 * side, mass, gap=10, clear=88, base=5.5):
                kinds.append(kinds.pop(0))
    kinds, left = list(GREEN), 90
    for _ in range(4000):
        name, mass = kinds[0]
        if left and put(name, pick.uniform(30, x1 - 30), pick.uniform(30, y1 - 30), pick.randrange(4) * 90, mass, gap=6, clear=118):
            kinds.append(kinds.pop(0))
            left -= 1

    c.relief("Rubber", "Court_Green", high=75, seed=70)
    # La ludothèque autour, à taille réelle.
    for i in range(4):
        c.shelf("Home_Library03", 500 + i * 160, y1 + margin - 20, yaw=-90, goods=["Craft_Duck_Toy", "Craft_Doll_01", "Craft_Plane_Toy_01", "Home_Toy19", *(f"Home_BookGroup0{k}" for k in range(2, 9))], seed=i, spare=0.2)
    c.add("Play_KidsGame21", (-250, y1 + 200, 0), yaw=-45)
    c.add("Play_KidsGame05", (x1 + 230, y1 + 220, 0), yaw=-135)
    c.add("Play_KidsGame31", (x1 / 2 + 300, y1 + 230, 0), 190, yaw=-90)
    c.add("Furn_Classic_Leather_sofa_2", (900, -340, 0), yaw=90)
    c.add("Toy_Chest", (-340, 900, 0), 55)
    for y, poster in ((600, "Poster_Space"), (1300, "Poster_Race")):
        c.panel(-margin + 8, y, 140, 240, 170, poster, yaw=0, frame="Painted_White")
        c.panel(x1 + margin - 8, y, 140, 240, 170, poster, yaw=180, frame="Painted_White")
    toys(c, np.array([0.0, 0.0]), np.array([x1, y1]), 12, TOYS, 30, margin=380, outside=True)
    c.lights(-margin, -margin, x1 + margin, y1 + margin, 480, 4, 3, lumens=8000, kelvin=3800, tube=(120, 60), radius=1400, every=2)
    c.save("toy_town")


if __name__ == "__main__":
    town()
