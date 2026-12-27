"""Ville miniature : maquettes au 1/25, chemin de fer, port, village de montagne, fête foraine."""
import math
import random

import numpy as np

import mesh
from kit import Circuit, rounded, stroll
from suburb import scatter
from worksite import height, on_ground, terrain

HOUSES = [("House_1", 95), ("House_2", 90), ("House_7", 80), ("House_5", 85), ("House_1", 110), ("House_2", 100)]
PEBBLES = [("Model_Tree", 55, 0), ("Tin_Bus", 14, 0.4), ("Model_Tree", 75, 0), ("Gnome", 34, 1), ("Model_Tree", 45, 0), ("Skittle", 22, 0.3)]


def small_street(c, name, path, sidewalk=26, **looks):
    """Rue de maquette : chaussée de 1,70 m et tirets axiaux."""
    c.street(name, path, width=170, sidewalk=sidewalk, kerb=2.0, closed_line=False, **looks)
    for here, heading, slope in stroll(path, 40, 110, 40):
        c.add("Box", (*here[:2], here[2] + 4.4), (45, 4, 0.8), "Road_Line", yaw=heading, pitch=slope, solid=False)


def town(name, seed, size, hills, corners, radius=220, ground_look="Grass", road="Asphalt", grass="Grass", relief=230, water=None, **options):
    """Terrain, route posée dessus, voie ferrée en boucle, maisons le long de la route."""
    c, pick = Circuit(name, max_offset=260, ambience="amb_play", **options), random.Random(seed)
    ground = terrain(size, hills, step=50, noise=0.6, seed=seed)
    # Ondulation d'ensemble : la route monte et descend partout, sauf au bord de la maquette et de l'eau.
    x, y = ground[..., 0], ground[..., 1]
    shore = np.min([x, size[0] - x, y, size[1] - y, *([np.hypot(np.maximum(water[0] - x, 0), np.maximum(water[1] - y, 0))] if water else [])], axis=0)
    ground[..., 2] += relief * np.clip(shore / 700, 0, 1) * (1 + np.sin(x / 330 + seed) * np.cos(y / 370 + seed * 2)) / 2
    # Le relief s'aplanit sous la route : la chaussée épouse un profil lissé.
    path = mesh.spline(rounded([(x, y, 0, *r) for x, y, *r in corners], radius), 40.0)
    z = np.array([height(ground, x, y) for x, y, _ in path[:-1]])
    for _ in range(12):
        z = (np.roll(z, 1) + z + np.roll(z, -1)) / 3
    path[:, 2] = np.append(z, z[0]) + 3
    grid = ground.reshape(-1, 3)
    for point in grid:
        gap = np.linalg.norm(path[:, :2] - point[:2], axis=1)
        k = int(gap.argmin())
        if gap[k] < 330:
            blend = np.clip((gap[k] - 200) / 130, 0, 1)
            point[2] = point[2] * blend + (path[k, 2] - 7) * (1 - blend)
    c.surface("ground", ground, ground_look)
    c.box(-7000, -7000, size[0] + 7000, size[1] + 7000, -60, -8, grass)
    small_street(c, "road", path, material=road)
    # Départ 5 m après le premier virage : la grille tient derrière la ligne.
    c.route(*[(x, y, h + 9) for x, y, h in np.roll(path[:-1], -14, axis=0)[::4]])
    placed = []

    def put(prop, x, y, tall, yaw=0.0, room=90, mass=0.0):
        """Pose l'objet s'il reste de la place hors de la route."""
        spot = np.array([x, y])
        if not (60 < x < size[0] - 60 and 60 < y < size[1] - 60) or np.linalg.norm(path[:, :2] - spot, axis=1).min() < room + 100 or any(np.linalg.norm(spot - o) < room + r for o, r in placed):
            return False
        placed.append((spot, room))
        c.add(prop, (x, y, height(ground, x, y) - (0 if mass else 8)), tall, yaw=yaw, mass=mass)
        return True

    for here, turn, _ in stroll(path, 60, 150, 0):
        for side in (-1, 1):
            a = math.radians(turn + 90 * side)
            prop, tall = HOUSES[pick.randrange(len(HOUSES))]
            put(prop, here[0] + 195 * math.cos(a), here[1] + 195 * math.sin(a), tall * pick.uniform(0.9, 1.15), turn - 90 * side, 70)
    return c, pick, ground, put


def finish(c, pick, ground, put, size, trees=60):
    for _ in range(900):
        if trees == 0:
            break
        x, y = pick.uniform(80, size[0] - 80), pick.uniform(80, size[1] - 80)
        prop, tall, mass = PEBBLES[trees % len(PEBBLES)]
        trees -= put(prop, x, y, tall, pick.randrange(360), 32, mass)
    c.hedge(-60, -60, size[0] + 60, size[1] + 60, 120, 60)
    c.forest(-300, -300, size[0] + 300, size[1] + 300, 20, 5)


def railway(c, ground, corners, radius=260):
    """Voie en boucle : ballast, rails, train à l'arrêt."""
    path = mesh.spline(rounded([(x, y, 0) for x, y in corners], radius), 30.0)
    path[:, 2] = [height(ground, x, y) + 1 for x, y, _ in path]
    for _ in range(8):
        path[1:-1, 2] = (path[:-2, 2] + path[1:-1, 2] + path[2:, 2]) / 3
    c.surface("ballast", mesh.sweep(path, [(-26, -6), (-16, 3), (16, 3), (26, -6)]), "Gravel")
    for side in (-9, 9):
        c.surface(f"rail{'LR'[side > 0]}", mesh.sweep(path, [(side - 1, 2), (side - 1, 5), (side + 1, 5), (side + 1, 2)]), "Steel")
    for k, prop in enumerate(("Locomotive", "Wagon", "Wagon", "Wagon")):
        a, b = path[40 - k * 3], path[41 - k * 3]
        c.add(prop, (*a[:2], a[2] + 5), 32, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), mass=2.5)


def village():
    size = (5600, 4200)
    corners = [(900, 400), (5150, 400), (5150, 1300), (3900, 1300), (3900, 2050), (5150, 2050), (5150, 3750), (4000, 3750), (4000, 2900), (2900, 2900), (2900, 1250), (1900, 1250), (1900, 3750), (450, 3750), (450, 400)]
    c, *rest = town("La ville miniature", 1, size, [(3150, 850, 260, 40), (1150, 2300, 480, 110), (2100, 830, 380, 60), (3400, 2150, 320, 60), (2950, 3500, 350, 80)], corners, sun=(-40, 40), sun_lux=70000)
    put, ground = rest[2], rest[1]
    put("House_3", 2100, 830, 190, 200, 110)
    put("House_6", 2400, 2100, 170, 0, 110)
    put("Windmill", 1150, 2300, 200, 40, 90)
    put("House_4", 1000, 950, 100, 90, 110)
    railway(c, ground, [(700, 700), (1250, 700), (1250, 1230), (700, 1230)], 200)
    finish(c, *rest, size)
    c.save("mini_village")


def harbour():
    size = (5800, 4000)
    corners = [(2500, 350), (500, 350), (350, 1300), (1300, 1500), (1300, 2100), (400, 2200), (400, 3600), (1350, 3600), (1400, 2850), (2400, 2850), (2450, 3600), (3700, 3600), (3700, 2350), (2350, 2050), (2400, 1200), (3900, 1150), (4100, 1950), (5350, 1950), (5350, 350)]
    c, *rest = town("Le petit port", 2, size, [(850, 2900, 250, 30), (4650, 1150, 360, 60), (1900, 900, 300, 45), (3050, 2950, 300, 50)], corners, road="Cobbles", ground_look="Sand", water=(4000, 2300), sun=(-22, 140), sun_lux=45000)
    put, ground = rest[2], rest[1]
    c.box(4000, 2300, size[0] + 5000, size[1] + 5000, -30, 8, "Water")
    for i, (prop, x, y, tall) in enumerate((("Pinnace", 4450, 2850, 150), ("Buoy", 4200, 2500, 60), ("Big_Ship", 5000, 3000, 210), ("Buoy", 4750, 3500, 60))):
        c.add(prop, (x, y, 4), tall, yaw=i * 70 + 20)
    put("Lighthouse", 4250, 2230, 230, 0, 80)
    put("House_3", 1900, 900, 190, 100, 110)
    put("House_4", 800, 900, 110, 0, 110)
    for i in range(5):
        put("Crate_Wood", 2800 + i * 60, 3350, 24, i * 30, 20, 0.8)
    finish(c, *rest, size, 46)
    c.save("mini_harbour")


def mountain():
    size = (5600, 4400)
    corners = [(600, 500), (4900, 500), (5150, 1400), (4000, 1700), (4100, 2500), (5150, 2600), (5000, 3900), (3700, 3900), (3400, 2900), (2900, 2100), (2000, 2300), (2400, 3300), (1500, 3900), (500, 3600), (1200, 2900), (500, 2300), (1100, 1700), (450, 1200)]
    c, *rest = town("La vallée des sapins", 3, size, [(2150, 1200, 620, 210), (3500, 2100, 350, 130), (1750, 3050, 350, 150), (4500, 3200, 420, 150)], corners, radius=280, sun=(-30, 30), sun_lux=60000)
    put, ground = rest[2], rest[1]
    put("House_3", 2150, 1250, 170, 20, 90)
    put("Windmill", 3500, 2100, 190, 300, 80)
    for _ in range(60):
        put("Fir", rest[0].uniform(100, 5500), rest[0].uniform(100, 4300), rest[0].uniform(70, 150), rest[0].randrange(360), 40)
    railway(c, ground, [(1500, 750), (2900, 750), (2900, 1560), (1500, 1560)], 330)
    finish(c, *rest, size, 40)
    c.save("mini_mountain")


def fair():
    size = (5400, 4000)
    corners = [(1800, 3600), (450, 3600), (450, 2600), (1350, 2600), (1350, 1500), (450, 1500), (450, 380), (4900, 380), (4900, 1200), (3700, 1200), (3700, 1900), (4900, 1900), (4900, 3600), (3900, 3600), (3900, 2700), (2800, 2700), (2800, 3600)]
    c, *rest = town("La fête foraine", 4, size, [(2050, 1500, 300, 25)], corners, radius=200, road="Pavers", sun=(-30, 70), sun_lux=0.06, night=0.5, exposure=-0.8)
    pick, ground, put = rest
    rides = [("Kiddie_Ride", 120), ("Mall_Kiosk", 150), ("Gumball", 110), ("Fountain", 110), ("Mall_Kiosk", 130), ("Kiddie_Ride", 140)]
    for i, (x, y) in enumerate(((900, 950), (900, 2050), (900, 3100), (2100, 900), (2100, 2100), (2100, 3000), (3000, 1300), (4300, 790), (4400, 3150), (4300, 2350), (3350, 3150))):
        prop, tall = rides[i % len(rides)]
        put(prop, x, y, tall, i * 45, 90)
        color = ("Neon_Pink", "Neon_Cyan", "Neon_Yellow", "Neon_Green")[i % 4]
        for k in range(8):
            a = math.tau * k / 8
            c.add("Sphere", (x + 110 * math.cos(a), y + 110 * math.sin(a), 150), (9, 9, 9), color, solid=False)
        c.lamp(x, y, 210, 4200, 3000, 900, color)
    # Grande roue
    wheel = np.array([2050, 1480, 330])
    for k in range(16):
        a = math.tau * k / 16
        c.add("Box", (wheel[0] + 260 * math.cos(a) / 2, wheel[1] + 60, wheel[2] + 260 * math.sin(a) / 2 - 2), (260, 4, 4), "Steel", pitch=math.degrees(a), solid=False)
        c.add("Sphere", (wheel[0] + 260 * math.cos(a), wheel[1] + 60, wheel[2] + 260 * math.sin(a) - 12), (24, 24, 24), ("Neon_Red", "Neon_Yellow", "Neon_Cyan")[k % 3], solid=False)
    for i in range(13):
        c.panel(300 + i * 400, 3925, 0, 340, 110, "Fair_Lights", yaw=-90)
    finish(c, *rest, size, 40)
    c.save("mini_fair")


if __name__ == "__main__":
    for scene in (village, harbour, mountain, fair):
        scene()
