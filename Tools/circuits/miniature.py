"""Ville miniature : maquettes au 1/25, chemin de fer, port, village de montagne, fête foraine."""
import math
import random

import numpy as np

import mesh
from kit import Circuit, rounded
from suburb import scatter
from worksite import height, on_ground, terrain

HOUSES = [("House_1", 95), ("House_2", 90), ("House_7", 80), ("House_5", 85), ("House_1", 110), ("House_2", 100)]
PEBBLES = [("Model_Tree", 55, 0), ("Tin_Bus", 14, 0.4), ("Model_Tree", 75, 0), ("Gnome", 34, 1), ("Model_Tree", 45, 0), ("Skittle", 22, 0.3)]


def town(name, seed, size, hills, corners, radius=220, ground_look="Grass", road="Asphalt", grass="Grass", **options):
    """Terrain, route posée dessus, voie ferrée en boucle, maisons le long de la route."""
    c, pick = Circuit(name, max_offset=260, ambience="amb_play", **options), random.Random(seed)
    ground = terrain(size, hills, step=50, noise=0.6, seed=seed)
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
    c.street("road", path, width=170, sidewalk=26, kerb=2.0, material=road, closed_line=False)
    walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for at in np.arange(40, walked[-1] - 40, 110):
        here, ahead = (np.array([np.interp(at + d, walked, path[:, k]) for k in range(3)]) for d in (0, 10))
        slope = math.degrees(math.asin(np.clip((ahead[2] - here[2]) / 10, -0.5, 0.5)))
        c.add("Box", (*here[:2], here[2] + 4.4), (45, 4, 0.8), "Road_Line", yaw=math.degrees(math.atan2(ahead[1] - here[1], ahead[0] - here[0])), pitch=slope, solid=False)
    # Départ 5 m après le premier virage : la grille tient derrière la ligne.
    c.route(*[(x, y, h + 9) for x, y, h in np.roll(path[:-1], -14, axis=0)[::4]])
    placed = []

    def put(prop, x, y, tall, yaw=0.0, room=90, mass=0.0):
        """Pose l'objet s'il reste de la place hors de la route."""
        spot = np.array([x, y])
        if not (60 < x < size[0] - 60 and 60 < y < size[1] - 60) or np.linalg.norm(path[:, :2] - spot, axis=1).min() < room + 100 or any(np.linalg.norm(spot - o) < room + r for o, r in placed):
            return False
        placed.append((spot, room))
        c.add(prop, (x, y, height(ground, x, y) - 3), tall, yaw=yaw, mass=mass)
        return True

    for at in np.arange(60, walked[-1], 150):
        here, ahead = (np.array([np.interp(at + d, walked, path[:, k]) for k in range(3)]) for d in (0, 10))
        turn = math.degrees(math.atan2(ahead[1] - here[1], ahead[0] - here[0]))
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
    size = (4200, 3000)
    corners = [(900, 400), (3700, 400), (3700, 1300), (2700, 1300), (2700, 2000), (3700, 2000), (3700, 2650), (1500, 2650), (1500, 1500), (450, 1500), (450, 400)]
    c, *rest = town("La ville miniature", 1, size, [(3150, 850, 260, 40), (900, 2300, 480, 110), (2100, 900, 380, 60)], corners, sun=(-40, 40), sun_lux=70000)
    put, ground = rest[2], rest[1]
    put("House_3", 2100, 900, 190, 200, 110)
    put("House_6", 2100, 1700, 170, 0, 110)
    put("Windmill", 900, 2300, 200, 40, 90)
    put("House_4", 1000, 950, 100, 90, 110)
    railway(c, ground, [(700, 700), (1250, 700), (1250, 1230), (700, 1230)], 200)
    finish(c, *rest, size)
    c.save("mini_village")


def harbour():
    size = (4400, 3000)
    corners = [(2500, 350), (500, 350), (350, 1300), (1300, 1500), (1300, 2100), (450, 2100), (450, 2650), (2600, 2650, 180), (2850, 1700), (3900, 1500), (3950, 350)]
    c, *rest = town("Le petit port", 2, size, [(850, 2380, 200, 30), (3400, 900, 360, 60), (2050, 900, 300, 45)], corners, road="Cobbles", ground_look="Sand", sun=(-22, 140), sun_lux=45000)
    put, ground = rest[2], rest[1]
    c.box(3050, 2000, size[0] + 5000, size[1] + 5000, -30, 8, "Water")
    for i, (prop, x, y, tall) in enumerate((("Pinnace", 3500, 2450, 150), ("Buoy", 3250, 2200, 60), ("Big_Ship", 4000, 2300, 210), ("Buoy", 3800, 2750, 60))):
        c.add(prop, (x, y, 4), tall, yaw=i * 70 + 20)
    put("Lighthouse", 3100, 1980, 230, 0, 80)
    put("House_3", 2050, 950, 190, 100, 110)
    put("House_4", 800, 900, 110, 0, 110)
    for i in range(5):
        put("Crate_Wood", 2350 + i * 60, 2350, 24, i * 30, 20, 0.8)
    finish(c, *rest, size, 46)
    c.save("mini_harbour")


def mountain():
    size = (4200, 3400)
    corners = [(600, 500), (3500, 500), (3700, 1500), (2800, 1900), (3600, 2700), (2700, 3000), (2000, 2100), (1300, 3000), (500, 2700), (1100, 1600), (450, 1200)]
    c, *rest = town("La vallée des sapins", 3, size, [(2150, 1200, 620, 210), (3350, 2150, 420, 130), (1300, 2250, 380, 150), (600, 1900, 330, 90)], corners, radius=280, sun=(-30, 30), sun_lux=60000)
    put, ground = rest[2], rest[1]
    put("House_3", 2150, 1250, 170, 20, 90)
    put("Windmill", 3300, 2200, 190, 300, 80)
    for _ in range(60):
        put("Fir", rest[0].uniform(100, 4100), rest[0].uniform(100, 3300), rest[0].uniform(70, 150), rest[0].randrange(360), 40)
    railway(c, ground, [(1500, 750), (2900, 750), (2900, 1560), (1500, 1560)], 330)
    finish(c, *rest, size, 40)
    c.save("mini_mountain")


def fair():
    size = (4000, 3000)
    corners = [(1800, 2600), (450, 2600), (450, 1700), (1250, 1700), (1250, 900), (450, 900), (450, 380), (3500, 380), (3500, 1100), (2350, 1100), (2350, 1800), (3500, 1800), (3500, 2600)]
    c, *rest = town("La fête foraine", 4, size, [(1900, 1500, 300, 25)], corners, radius=200, road="Pavers", sun=(-30, 70), sun_lux=0.06, night=0.5, exposure=-0.8)
    pick, ground, put = rest
    rides = [("Kiddie_Ride", 120), ("Mall_Kiosk", 150), ("Gumball", 110), ("Fountain", 110), ("Mall_Kiosk", 130), ("Kiddie_Ride", 140)]
    for i, (x, y) in enumerate(((850, 1300), (850, 2150), (1900, 700), (1850, 1450), (2900, 1450), (2900, 2200), (2900, 750), (1850, 2200))):
        prop, tall = rides[i % len(rides)]
        put(prop, x, y, tall, i * 45, 90)
        color = ("Neon_Pink", "Neon_Cyan", "Neon_Yellow", "Neon_Green")[i % 4]
        for k in range(8):
            a = math.tau * k / 8
            c.add("Sphere", (x + 110 * math.cos(a), y + 110 * math.sin(a), 150), (9, 9, 9), color, solid=False)
        c.lamp(x, y, 210, 4200, 3000, 900, color)
    # Grande roue
    wheel = np.array([1880, 1480, 330])
    for k in range(16):
        a = math.tau * k / 16
        c.add("Box", (wheel[0] + 260 * math.cos(a) / 2, wheel[1] + 60, wheel[2] + 260 * math.sin(a) / 2 - 2), (260, 4, 4), "Steel", pitch=math.degrees(a), solid=False)
        c.add("Sphere", (wheel[0] + 260 * math.cos(a), wheel[1] + 60, wheel[2] + 260 * math.sin(a) - 12), (24, 24, 24), ("Neon_Red", "Neon_Yellow", "Neon_Cyan")[k % 3], solid=False)
    for i in range(10):
        c.panel(300 + i * 380, 2925, 0, 340, 110, "Fair_Lights", yaw=-90)
    finish(c, *rest, size, 40)
    c.save("mini_fair")


if __name__ == "__main__":
    for scene in (village, harbour, mountain, fair):
        scene()
