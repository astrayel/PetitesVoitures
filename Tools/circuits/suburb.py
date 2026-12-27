"""Banlieue pavillonnaire à l'échelle 1 : la rue, les jardins, le vide-grenier, la nuit, l'automne."""
import math
import random

import numpy as np

import mesh
from kit import SIZES, Circuit, rounded

FACADES = [("House_Front", "Render_Cream", "Roof_Tiles"), ("House_Brick", "Brick_Red", "Roof_Slate"), ("House_Front", "Render_Green", "Roof_Slate"), ("House_Front", "Render_Ochre", "Roof_Tiles"), ("House_Brick", "Brick_Brown", "Roof_Tiles")]
CARS = [("Parked_Hatchback", 0), ("Parked_Suv", 0), ("Parked_Van", 0), ("Parked_Pickup", 0), ("Parked_Car_2", 0), ("Parked_Car_5", 0), ("Covered_Car", 145)]


def district(name, seed, ground="Grass", leaves=("Tree", "Tree_Jacaranda", "Tree_Big"), **options):
    """Îlot de deux rangées dos à dos : rue en anneau de 60 x 40 m, dix maisons au centre et une couronne autour."""
    c, pick = Circuit(name, max_offset=420, ambience="amb_street", **options), random.Random(seed)
    c.box(-9000, -8000, 15000, 12000, -30, -4, ground)
    ring = np.array(rounded([(0, 0, 0), (6000, 0, 0), (6000, 4000, 0), (0, 4000, 0)], 700))
    c.street("ring", mesh.spline(ring, 120))
    c.data["halfWidth"] = 150
    c.relief("Asphalt_Worn", ground, high=200, seed=seed + 50)
    for i in range(5):
        for row, (y, yaw) in enumerate(((1130, -90), (2870, 90))):
            facade, wall, roof = FACADES[(i * 2 + row * 3 + seed) % len(FACADES)]
            x = 1000 + i * 1000
            c.house(x, y, 640, 620, yaw, facade, wall, roof, height=pick.choice((300, 540, 560)))
            side = 1 if yaw > 0 else -1
            c.box(x + 340, y + side * 330 - 5, x + 470, y + side * 860, -4, 0.6, "Pavers")
            c.box(x - 40, y + side * 330, x + 40, y + side * 870, -4, 0.6, "Sidewalk")
            if (i + row) % 2:
                kind, height = CARS[pick.randrange(len(CARS))]
                c.add(kind, (x + 405, y + side * 515, 0.6), height, yaw=side * 90)
    for i in range(6):
        for y, yaw in ((-1250, 90), (5250, -90)):
            c.house(200 + i * 1150, y, 700, 680, yaw, *FACADES[(i + seed + (y > 0)) % len(FACADES)], height=pick.choice((300, 540, 560)))
    for i in range(3):
        for x, yaw in ((-1250, 0), (7250, 180)):
            c.house(x, 700 + i * 1300, 700, 680, yaw, *FACADES[(i * 2 + seed) % len(FACADES)])
    for i in range(16):
        t = i / 16 * 20000
        x, y = (t, -330) if t < 6000 else (6330, t - 6000) if t < 10000 else (16000 - t, 4330) if t < 16000 else (-330, 20000 - t)
        c.add("Street_Lamp" if i % 2 else "Utility_Box", (x + 40, y + 40, 9), 620 if i % 2 else 110, yaw=pick.randrange(4) * 90)
        if i % 2 == 0:
            c.tree(leaves[i % len(leaves)], x * 1.02 + (300 if x > 6000 else -90), y * 1.05 + (150 if y > 4000 else -150), pick.randrange(480, 760), pick.randrange(360))
    for x, y in ((700, 180), (2400, -235), (3900, 190), (5200, -235), (6235, 1500), (5810, 2700), (4400, 4235), (2700, 3810), (1200, 4235), (190, 2900), (-235, 1400)):
        kind, height = CARS[pick.randrange(len(CARS))]
        flat = 0 < x < 6000 and (y < 400 or y > 3600)
        c.add(kind, (x, y, 1), height, yaw=pick.choice((0, 180)) + (0 if flat and abs(x - 3000) < 2700 else 90))
    for x, y in ((1500, 415), (4600, 415), (5420, 2700), (3600, 3570), (430, 2600)):
        c.add("Hydrant", (x, y, 0), 75)
        c.add("Metal_Bin", (x + 90, y, 0), 70, mass=2)
    for i in range(8):
        c.add("Manhole", (400 + i * 760, -60 + 4000 * (i % 2), 4.5), 1.5, solid=False)
    c.forest(-1900, -1900, 7900, 5900, 48, seed, leaves)
    return c, pick


def finish(c, name):
    """Retire les voitures garées qui mordent sur la chaussée balisée, puis écrit le circuit."""
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], 40.0)[:, :2]
    parked, blocking = {kind for kind, _ in CARS}, set()
    for (x, y), hx, hy, yaw, *_, mesh_name, _ in c.boxes():
        if mesh_name in parked:
            along, across = np.array([math.cos(yaw), math.sin(yaw)]), np.array([-math.sin(yaw), math.cos(yaw)])
            away = path - (x, y)
            gap = np.hypot(np.maximum(abs(away @ along) - hx, 0), np.maximum(abs(away @ across) - hy, 0)).min()
            if gap < c.data["halfWidth"]:
                blocking.add((mesh_name, x, y))
    c.data["pieces"] = [p for p in c.data["pieces"] if (p["mesh"], p["at"]["x"], p["at"]["y"]) not in blocking]
    print(f"   {len(blocking)} voitures garées retirées de la chaussée")
    c.save(name)


def scatter(c, pick, region, kinds, count, clear=80):
    x0, y0, x1, y1 = region
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], 40.0)
    spots = []
    for n in range(3000):
        if len(spots) == count:
            break
        prop, height, mass = kinds[(len(spots) + n // 60) % len(kinds)]
        at = np.array([pick.uniform(x0, x1), pick.uniform(y0, y1)])
        inside = any(abs(at[0] - x) < hx * abs(math.cos(a)) + hy * abs(math.sin(a)) + 50 and abs(at[1] - y) < hx * abs(math.sin(a)) + hy * abs(math.cos(a)) + 50 for (x, y), hx, hy, a, low, high, *_ in c.boxes() if high > 6)
        if not inside and np.linalg.norm(path[:, :2] - at, axis=1).min() > clear + (height * 0.4 or max(SIZES[prop][:2]) / 2) and all(np.linalg.norm(at - o) > 130 for o in spots):
            spots.append(at)
            c.add(prop, (*at, 0), height, yaw=pick.randrange(360), mass=mass)


GARDEN = [("Gnome", 38, 1), ("Yard_BackyardChair01", 0, 2), ("Clay_Pot", 28, 0.9), ("Yard_KidsGame49", 0, 0.3), ("Shrub", 90, 0), ("Yard_WateringCan01", 0, 0.7), ("Yard_Barbecue01", 0, 4), ("Beach_Ball", 42, 0.2), ("Yard_BackyardTable11", 0, 0), ("Yard_Composter01", 0, 0),
          ("Slide", 170, 0), ("Yard_BackyardChair07", 0, 2), ("Shrub_2", 80, 0), ("Bicycle_Kid", 62, 3), ("Yard_DeckChair02", 0, 0), ("Yard_Wheelbarrow01", 0, 5), ("Yard_Buoy01", 0, 0.4), ("Yard_BackyardFirewood01WoodlogCorner", 0, 0), ("Yard_BackyardChair14", 0, 3),
          ("Yard_Planter02", 0, 1.5), ("Yard_Lawnmower02", 0, 4), ("Yard_BackyardSofa15", 0, 0), ("Yard_Kennel01", 0, 0), ("Yard_GardenHose02", 0, 1.5)]
# Une grande pièce par jardin : objets (nom, décalage x, y, hauteur, lacet), demi-encombrement.
CORNERS = [([("Yard_Pool02", 0, 0, 0, 0), ("Yard_Pool02Water", 0, 0, 105, 0)], 280), ([("Yard_GardenShed02", 0, 0, 0, 0)], 170), ([("Yard_Sunshade14", 0, 0, 0, 0), ("Yard_BackyardTable03", 0, 0, 0, 0), ("Yard_BackyardChair08", 0, 90, 0, -90), ("Yard_BackyardChair08", 0, -90, 0, 90)], 165),
           ([("Yard_Pool05", 0, 0, 0, 0), ("Yard_Pool05Water", 0, 0, 38, 0), ("Yard_Buoy03", 120, 30, 0, 40)], 130), ([("Yard_Jacuzzi01", 0, 0, 0, 0), ("Yard_Sunshade07", 0, 0, 0, 0)], 240), ([("Yard_BackyardSofa13", 0, 0, 0, 0), ("Yard_BackyardCampfire04", 170, 0, 0, 0)], 230),
           ([("Yard_Pool03", 0, 0, 0, 0), ("Yard_Pool03Water", 0, 0, 105, 0)], 250), ([("Yard_GardenShed01", 0, 0, 0, 0), ("Yard_GardenShed01Roof", 0, 0, 178, 0)], 170)]


def gardens_of(c, pick, count=9):
    """Aménagements de jardin posés entre les deux rangées, là où le tracé laisse la place."""
    path, placed = mesh.spline([tuple(p.values()) for p in c.data["route"]], 40.0), []
    solid = [b for b in c.boxes() if b[5] > 6]
    for n in range(4000):
        if len(placed) == count:
            break
        items, reach = CORNERS[(len(placed) + n // 300) % len(CORNERS)]
        at = np.array([pick.uniform(500 + reach, 5500 - reach), pick.uniform(1450 + reach, 2550 - reach)])
        if (np.linalg.norm(path[:, :2] - at, axis=1).min() < reach + 70 or any(np.linalg.norm(at - o) < reach + r + 40 for o, r in placed)
                or any(abs(at[0] - x) < reach + max(hx, hy) and abs(at[1] - y) < reach + max(hx, hy) - 10 for (x, y), hx, hy, *_ in solid)):
            continue
        placed.append((at, reach))
        for name, x, y, z, yaw in items:
            c.add(name, (at[0] + x, at[1] + y, z), yaw=yaw, solid="Water" not in name)


def street():
    c, pick = district("Rue des Tilleuls", 1, sun=(-38, 35), sun_lux=70000)
    c.route(*rounded([(2000, -60, 6), (6060, -60, 6, 300), (6060, 2010, 6, 250), (330, 2010, 9, 200), (330, 3940, 8, 250), (5570, 3940, 6, 250), (5570, 330, 9, 200), (-60, 330, 6, 190), (-60, -60, 6, 190)], 300))
    gardens_of(c, pick)
    scatter(c, pick, (500, 1500, 5500, 2500), GARDEN, 34, 110)
    finish(c, "suburb_street")


def gardens():
    c, pick = district("Les jardins", 2, sun=(-28, 110), sun_lux=60000)
    # Le long des clôtures percées : on saute de jardin en jardin.
    for i in range(1, 5):
        x = 500 + i * 1000
        for a, b in ((1460, 1660), (1840, 2160), (2340, 2540)):
            c.box(x - 4, a, x + 4, b, -4, 120, "Planks")
    c.box(3150, 1880, 3850, 2120, -4, 14, "Pavers")
    c.box(3180, 1905, 3820, 2095, 14, 16, "Water")
    jumps = [(x + at, 1750, z, 25) for x in (1200, 4200) for at, z in ((-60, 4), (55, 22), (205, 22), (320, 4))]
    c.route(*rounded([(700, 1750, 4), *jumps, (5300, 1750, 4), (5330, 2250, 4), (2700, 2250, 4, 200), (1300, 2250, 4, 200), (-20, 2250, 6, 250), (-20, 4020, 6, 300), (6010, 4020, 6, 300), (6010, -30, 6, 300), (-20, -30, 6, 300), (-20, 1750, 6, 250)], 210))
    for x in (1200, 4200):
        c.ramp(x, 1750, 110, 100, 18, "Plywood")
        c.ramp(x + 260, 1750, 110, 100, 18, "Plywood", yaw=180)
        # Tablier entre les deux : une voiture trop lente resterait prise dans le creux.
        c.add("Box", (x + 130, 1750, 0), (150, 100, 17.5), "Plywood")
    c.ramp(2400, 2250, 100, 100, 16, "Plywood", yaw=180)
    gardens_of(c, pick)
    scatter(c, pick, (540, 1500, 5460, 2500), GARDEN, 46, 80)
    finish(c, "suburb_gardens")


def yard_sale():
    c, pick = district("Le vide-grenier", 3, sun=(-50, 60), sun_lux=75000)
    stock = [("Suitcase", 40, 2), ("Old_Tv", 45, 5), ("Vase", 40, 1), ("Boombox", 28, 1), ("Teddy_Bear", 40, 0.6), ("Globe", 40, 1), ("Cassette", 14, 0.4), ("Camera", 14, 0.4), ("Lantern", 34, 0.8), ("Tin_Bus", 16, 0.4), ("Bird_Cage", 50, 0.8), ("Book_Set", 24, 1)]
    for i in range(14):
        for y, side in ((-170, 1), (170, -1)):
            x = 500 + i * 390
            if i % 7 == 3:
                continue
            c.table(x, y, 190, 70, 74, "Planks")
            c.box(x - 100, y - 38, x + 100, y + 38, 74, 75, ("Fabric_Red", "Tarp_Blue", "Rug_Persian")[i % 3])
            for k in range(3):
                prop, height, _ = stock[(i * 3 + k + (y > 0)) % len(stock)]
                c.add(prop, (x - 60 + k * 60, y, 75), height, yaw=pick.randrange(360))
            prop, height, mass = stock[(i + (y > 0) * 5) % len(stock)]
            c.add(prop, (x + pick.randrange(-60, 60), y + side * 66, 4), height, yaw=pick.randrange(360), mass=mass, breaks=120 if prop == "Vase" else 0)
    for i in range(9):
        c.add("Box", (600 + i * 600, 0, 420), (4, 600, 30), ("Plastic_Red", "Plastic_Yellow", "Plastic_Blue")[i % 3], solid=False)
    c.data["pieces"] = [p for p in c.data["pieces"] if not (p["mesh"].startswith(("Parked_", "Covered")) and abs(p["at"]["y"]) < 250)]
    c.route(*rounded([(1500, 0, 6), (6000, 0, 6), (6010, 1800, 6, 250), (560, 1800, 4, 240), (560, 2300, 4, 240), (6010, 2300, 6, 250), (6010, 4020, 6, 300), (-20, 4020, 6, 300), (-20, 0, 6)], 420))
    gardens_of(c, pick)
    scatter(c, pick, (500, 1500, 5500, 2500), GARDEN, 26, 110)
    finish(c, "suburb_yard_sale")


def night():
    c, pick = district("Lotissement, minuit", 4, sun=(-30, 70), sun_lux=0.05, night=0.9, exposure=-1)
    for piece in [p for p in c.data["pieces"] if p["mesh"] == "Street_Lamp"]:
        c.lamp(piece["at"]["x"], piece["at"]["y"], 560, 9000, 2300, 1500)
    for i in range(5):
        for y, side in ((1130, -1), (2870, 1)):
            c.panel(1000 + i * 1000 + 180, y + side * 312, 110, 110, 120, "Glow_Warm", yaw=side * 90)
    c.route(*rounded([(4000, 330, 9), (330, 330, 9, 200), (330, 2010, 9, 200), (5940, 2010, 6, 250), (5940, 3940, 6, 300), (-60, 3940, 6, 300), (-60, -60, 6, 300), (6000, -60, 6, 190), (6000, 330, 6, 190)], 300))
    gardens_of(c, pick)
    scatter(c, pick, (500, 1500, 5500, 2500), GARDEN, 26, 110)
    finish(c, "suburb_night")


def autumn():
    c, pick = district("Feuilles mortes", 5, ground="Grass_Autumn", sun=(-16, 50), sun_lux=30000, fog=0.02)
    for i in range(26):
        x, y = pick.uniform(100, 5900), pick.choice((pick.uniform(-240, 240), pick.uniform(3760, 4240)))
        c.add("Sphere", (x, y, -8), (pick.randrange(90, 170), pick.randrange(90, 170), pick.randrange(16, 26)), "Dirt", solid=False)
    for i in range(12):
        c.add("Trash_Bag", (400 + i * 470, 330 - 660 * (i % 2), 9), 48, yaw=i * 40, mass=1.2)
        c.add("Stump", (700 + i * 400, 1500 + (i % 3) * 420, -4), 45)
    c.route(*rounded([(3000, 3670, 9), (330, 3670, 9, 200), (330, 2010, 9, 200), (5940, 2010, 6, 250), (5940, 60, 6, 300), (-60, 60, 6, 300), (-60, 4060, 6, 300), (6000, 4060, 6, 190), (6000, 3670, 6, 190)], 300))
    finish(c, "suburb_autumn")


if __name__ == "__main__":
    for scene in (street, gardens, yard_sale, night, autumn):
        scene()
