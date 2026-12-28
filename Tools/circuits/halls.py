"""Bibliothèque et musée : salles en enfilade dont les portes s'ouvrent là où passe la piste."""
import math
import random

import numpy as np

import mesh
import themes
from kit import Circuit, rounded
from suburb import scatter


def rooms(c, cells, size, route, height, looks, floors, door=190, thickness=20):
    """Grille de salles. Chaque mur traversé par le tracé reçoit une porte ; looks et floors : matériaux par salle."""
    nx, ny = cells
    w, d = size
    c.route(*route)
    path = mesh.spline(route, 10.0)
    for i in range(nx):
        for j in range(ny):
            c.floor(i * w, j * d, (i + 1) * w, (j + 1) * d, floors[(i + j * nx) % len(floors)])

    def crossings(axis, level, low, high):
        before, after = path[:-1, axis] - level, path[1:, axis] - level
        spots = path[:-1][(before * after <= 0) & (before != after)][:, 1 - axis]
        spots = sorted(float(s) for s in spots if low < s < high)
        merged = []
        for s in spots:
            if merged and s - merged[-1][1] < door:
                merged[-1][1] = s
            else:
                merged.append([s, s])
        return [((a + b) / 2 - low, b - a + door, 0, min(300, height - 60)) for a, b in merged]

    for axis, count, span, other in ((0, nx, w, ny), (1, ny, d, nx)):
        depth = d if axis == 0 else w
        for k in range(count + 1):
            for j in range(other):
                low, high = j * depth, (j + 1) * depth
                ends = ((k * span, low), (k * span, high)) if axis == 0 else ((low, k * span), (high, k * span))
                cell = (min(k, nx - 1) + j * nx) if axis == 0 else (j + min(k, ny - 1) * nx)
                c.wall(*ends, looks[cell % len(looks)], crossings(axis, k * span, low, high), height=height, thickness=thickness, skirting="Oak")
    c.ceiling(-20, -20, nx * w + 20, ny * d + 20, height)


BOOKS = [f"Home_BookGroup0{i}" for i in range(2, 9)]
FILES = ["Depot_CardBoxC_01", "Depot_CardBoxC_02", "Junk_Cardboard1", "Junk_Cardboard3", "Home_StorageBox01", "Craft_CardboardBox_03", "Office_Papers1"]
# Meuble, contenu, demi-profondeur, largeur d'une travée.
CASES = {"books": ("Home_Library04", BOOKS, 15, 250), "files": ("Depot_Rack_04", FILES, 52, 216)}


def bookcase(c, x, y, yaw=0.0, kind="books", seed=0, sides=(0, 180)):
    """Travée garnie, tournée vers yaw ; double face sauf si `sides` n'en garde qu'une."""
    name, goods, half, _ = CASES[kind]
    if half > 40:
        c.shelf(name, x, y, yaw=yaw, goods=goods, seed=seed, spare=0.1)
        return
    for side in sides:
        turn = math.radians(yaw + side)
        c.shelf(name, x + half * math.cos(turn), y + half * math.sin(turn), yaw=yaw + side, goods=goods, seed=seed * 2 + side)


# --- Bibliothèque
def library(name, seed, route, cells=(4, 3), night=False, kind="books", floors=("Parquet_Dark", "Carpet_Green"), wall="Plaster_Sage"):
    c = Circuit(name, max_offset=260, ambience="amb_hall", sun=(-30, 60), sun_lux=0.05 if night else 9000, night=0.3 if night else 0, exposure=-0.6 if night else 0)
    size, height = (1500, 1300), 420
    rooms(c, cells, size, route, height, [wall], floors)
    c.relief("Concrete" if kind == "files" else "Plank_Floor", "Block_Wall" if kind == "files" else "Oak", seed=seed)
    pick = random.Random(seed)
    path = mesh.spline(route, 20.0)
    free = lambda x, y, r: np.linalg.norm(path[:, :2] - (x, y), axis=1).min() > r
    for i in range(cells[0]):
        for j in range(cells[1]):
            cx, cy = (i + 0.5) * size[0], (j + 0.5) * size[1]
            for dx in range(-520, 521, 260):
                for dy in (-330, 0, 330):
                    if free(cx + dx, cy + dy, 175) and (dx, dy) != (0, 0):
                        bookcase(c, cx + dx, cy + dy, 0 if (i + j) % 2 else 90, kind, pick.randrange(9999))
            if free(cx, cy, 130):
                c.table(cx, cy, 240, 110, 76, "Oak")
                c.add("Desk_Lamp", (cx - 60, cy, 76), 48, yaw=40)
                c.add("Home_BookGroup03", (cx + 60, cy, 76), yaw=100)
                c.add("Office_Book1", (cx + 5, cy + 20, 76), yaw=25, mass=0.4)
                for k in (-1, 1):
                    if free(cx + k * 60, cy + k * 90, 60):
                        c.add("Library_Chair", (cx + k * 60, cy + k * 90, 0), 92, yaw=-90 * k, mass=4)
            c.add("Chandelier" if not night else "Hanging_Lamp", (cx, cy, height - 130), 130, solid=False)
            c.lamp(cx, cy, height - 150, (2200, 900)[(i + j) % 2] if night else 7000, 2500 if night else 3000, 1100)
            for dx, wy, yaw in ((-450, 14, 90), (450, 14, 90), (-450, -14, -90), (450, -14, -90)):
                y = j * size[1] + wy if wy > 0 else (j + 1) * size[1] + wy
                if free(cx + dx, y, 130):
                    bookcase(c, cx + dx, y, yaw, "books", pick.randrange(9999), (0,))
    scatter(c, pick, (60, 60, cells[0] * size[0] - 60, cells[1] * size[1] - 60),
            [("Globe", 60, 1.5), ("Stool", 46, 2), ("Bust", 60, 0), ("Suitcase", 40, 2), ("Ladder", 200, 0), ("Potted_Plant", 100, 0), ("Binder", 8, 0.4), ("Rocking_Chair", 100, 0)], 22, 80)
    for k in range(14):
        at = path[(k * 53 + seed * 7) % len(path)]
        side = pick.choice((-1, 1)) * pick.randrange(50, 90)
        c.add(("Home_Book01", "Home_Book04", "Craft_Book_06", "Office_Book2")[k % 4], (at[0] + side, at[1] + side * 0.4, 0), yaw=pick.randrange(180), mass=0.6)
    c.dress(themes.READING, seed + 100)
    return c


def libraries():
    library("La bibliothèque", 1, rounded([(500, 300, 4), (5700, 300, 4), (5700, 1000, 4), (4000, 1000, 4), (4000, 1700, 4), (5700, 1700, 4), (5700, 3600, 4), (3700, 3600, 4), (3700, 2300, 4), (2600, 2300, 4), (2600, 3600, 4), (300, 3600, 4), (300, 2300, 4), (1700, 2300, 4), (1700, 1000, 4), (300, 1000, 4), (300, 300, 4)], 170)).save("library_day")
    library("Les archives", 2, rounded([(700, 250, 4), (2600, 250, 4), (2600, 1000, 4), (4100, 1000, 4), (4100, 250, 4), (5700, 250, 4), (5700, 2250, 4), (4800, 2250, 4), (4800, 3600, 4), (3300, 3600, 4), (3300, 1700, 4), (2400, 1700, 4), (2400, 3600, 4), (250, 3600, 4), (250, 2900, 4), (1200, 2900, 4), (1200, 1000, 4), (250, 1000, 4), (250, 250, 4)], 170), night=True, kind="files",
            floors=("Concrete",), wall="Block_Wall").save("library_archives")
    library("La médiathèque", 3, rounded([(3800, 3600, 4), (300, 3600, 4), (300, 2900, 4), (1800, 2900, 4), (1800, 2200, 4), (300, 2200, 4), (300, 250, 4), (1200, 250, 4), (1200, 1600, 4), (2600, 1600, 4), (2600, 250, 4), (5700, 250, 4), (5700, 1000, 4), (3700, 1000, 4), (3700, 2300, 4), (5700, 2300, 4), (5700, 3600, 4)], 170),
            floors=("Carpet_Red", "Vinyl_Floor", "Plank_Floor"), wall="Plaster_White").save("library_media")


# --- Musée
CENTERS = {"dino": [("Dinosaur", 420), ("Mammoth", 330), ("Whale_Statue", 120), ("Shark_Statue", 110)], "antique": [("Museum_Hebe", 230), ("Horse_Statue", 210), ("Museum_Philosopher", 180), ("Gothic_Statue", 200), ("Mummy", 200), ("Lion_Head", 90), ("Bust", 80), ("Elephant", 110)],
           "ship": [("Pinnace", 260), ("Big_Ship", 330), ("Cannon", 110), ("Buoy", 200), ("Astronaut", 200)], "arms": [("Knight", 200), ("Totem", 330), ("Cannon", 110), ("Horse_Head", 100), ("Katanas", 90)]}


def museum(name, seed, theme, route, cells=(4, 3), night=False):
    c = Circuit(name, max_offset=260, ambience="amb_hall", sun=(-30, 60), sun_lux=0.05 if night else 6000, night=0.25 if night else 0, exposure=-0.6 if night else 0)
    size, height = (1300, 1200), 520
    rooms(c, cells, size, route, height, ["Museum_Wall", "Museum_Blue", "Plaster_White", "Plaster_Sage"], ("Marble_Floor", "Parquet_Dark", "Granite_Floor"), door=230)
    c.relief("Carpet_Red", "Sandstone", seed=seed + 10)
    pick = random.Random(seed)
    path = mesh.spline(route, 20.0)
    free = lambda x, y, r: np.linalg.norm(path[:, :2] - (x, y), axis=1).min() > r
    art = ["Painting_Sea", "Painting_Portrait", "Painting_Garden", "Painting_Abstract", "Painting_Battle", "Painting_Fruit", "Map_World"]
    show = 0
    for i in range(cells[0]):
        for j in range(cells[1]):
            cx, cy = (i + 0.5) * size[0], (j + 0.5) * size[1]
            best = max(((dx, dy) for dx in range(-300, 301, 100) for dy in range(-260, 261, 130)), key=lambda o: min(330, np.linalg.norm(path[:, :2] - (cx + o[0], cy + o[1]), axis=1).min()) - 0.1 * math.hypot(*o))
            x, y = cx + best[0], cy + best[1]
            prop, tall = CENTERS[theme][show % len(CENTERS[theme])]
            show += 1
            stand = 70 if tall < 260 else 30
            c.add(("Museum_PillarStand01", "Museum_PillarStand02")[show % 2], (x, y, 0), (240, 240, stand))
            c.add(prop, (x, y, stand), tall, yaw=pick.randrange(4) * 90 + 20)
            # Cordons sur les côtés où la piste laisse la place.
            for dx, dy, yaw in ((0, -165, 0), (0, 165, 0), (-165, 0, 90), (165, 0, 90)):
                if free(x + dx, y + dy, 130):
                    c.add("Museum_Stand03", (x + dx, y + dy, 0), yaw=yaw, mass=8)
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                spot = cx + dx * (size[0] / 2 - 75), cy + dy * (size[1] / 2 - 75)
                if free(*spot, 90):
                    c.add("Museum_Column01", (*spot, 0), height)
            if x - cx > -150 and free(cx - 480, cy, 190):
                c.add("Museum_Bench", (cx - 480, cy, 0), yaw=180)
            for k in range(4):
                wx = i * size[0] + (170 if k % 2 else size[0] - 170)
                wy = j * size[1] + (150 if k < 2 else size[1] - 150)
                if free(wx, wy, 110):
                    c.add("Museum_StairDetail09", (wx, wy, 0), 70)
                    vase = ("Vase", "Antique_Vase", "Brass_Vase", "Vase_Tall")[(k + show) % 4]
                    c.add(vase, (wx, wy, 70), 48, mass=1.2, breaks=130)
            for dx, edge, yaw in ((-320, 14, 90), (320, 14, 90), (-320, -14, -90), (320, -14, -90)):
                wy = j * size[1] + edge if edge > 0 else (j + 1) * size[1] + edge
                if free(cx + dx, wy, 170):
                    look = art[pick.randrange(len(art))]
                    c.panel(cx + dx, wy, 110, 260 if look in ("Painting_Battle", "Map_World", "Painting_Sea") else 180, 180, look, yaw=yaw, frame="Brass")
                    c.lamp(cx + dx, wy + (90 if edge > 0 else -90), 400, 500 if night else 1500, 3200, 420) if (i + j + (edge > 0)) % 2 == 0 else None
            c.lamp(cx, cy, height - 60, 1200 if night else 8000, 3400, 1100)
            c.add("Box", (cx, cy, height - 8), (300, 300, 6), "Glow_White" if not night else "Glass_Dark", solid=False)
    scatter(c, pick, (60, 60, cells[0] * size[0] - 60, cells[1] * size[1] - 60), [("Museum_Stand02_withRope02", 0, 6), ("Extinguisher", 60, 3), ("Museum_BlackBox02", 0, 0), ("Stool", 46, 2), ("Moon_Rock", 40, 0), ("Treasure", 50, 0), ("Megaphone", 24, 0.5)], 16, 80)
    c.dress(themes.MUSEUM, seed + 110)
    return c


def museums():
    museum("Le muséum", 1, "dino", rounded([(600, 250, 4), (4950, 250, 4), (4950, 900, 4), (3500, 900, 4), (3500, 1700, 4), (4950, 1700, 4), (4950, 3350, 4), (3300, 3350, 4), (3300, 2700, 4), (2200, 2700, 4), (2200, 3350, 4), (250, 3350, 4), (250, 2100, 4), (1700, 2100, 4), (1700, 900, 4), (250, 900, 4), (250, 250, 4)], 190)).save("museum_dino")
    museum("Les antiques", 2, "antique", rounded([(4600, 3350, 4), (250, 3350, 4), (250, 2700, 4), (1000, 2700, 4), (1000, 1500, 4), (250, 1500, 4), (250, 250, 4), (1700, 250, 4), (1700, 2050, 4), (2950, 2050, 4), (2950, 250, 4), (4950, 250, 4), (4950, 900, 4), (3600, 900, 4), (3600, 2050, 4), (4950, 2050, 4), (4950, 3350, 4)], 190)).save("museum_antique")
    museum("Le musée de la marine", 3, "ship", rounded([(700, 3350, 4), (4950, 3350, 4), (4950, 2050, 4), (3500, 2050, 4), (3500, 2750, 4), (2300, 2750, 4), (2300, 1500, 4), (4950, 1500, 4), (4950, 250, 4), (1700, 250, 4), (1700, 900, 4), (250, 900, 4), (250, 1700, 4), (1600, 1700, 4), (1600, 2750, 4), (250, 2750, 4), (250, 3350, 4)], 190)).save("museum_ships")
    museum("Une nuit au musée", 4, "arms", rounded([(700, 900, 4), (1700, 900, 4), (1700, 250, 4), (4950, 250, 4), (4950, 1500, 4), (3400, 1500, 4), (3400, 900, 4), (2200, 900, 4), (2200, 2050, 4), (4950, 2050, 4), (4950, 3350, 4), (2900, 3350, 4), (2900, 2700, 4), (1700, 2700, 4), (1700, 3350, 4), (250, 3350, 4), (250, 900, 4)], 190), night=True).save("museum_night")


if __name__ == "__main__":
    libraries()
    museums()
