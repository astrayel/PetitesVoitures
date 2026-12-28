"""Chantier : terrassement, dalle et étages en construction, tunnel de buses, grue, la nuit sous les projecteurs."""
import math
import random

import numpy as np

import mesh
import themes
from kit import Circuit, rounded
from suburb import scatter

LOOSE = [("Traffic_Cone", 48, 0.7), ("Cement_Bag", 14, 6), ("Jerrycan", 42, 1.4), ("Metal_Barrel", 88, 0), ("Hard_Hat", 16, 0.3), ("Brick_Pallet", 75, 0), ("Wheelbarrow", 62, 5), ("Spade", 12, 1), ("Metal_Barrel_2", 88, 0), ("Toolbox", 24, 2), ("Cement_Mixer", 140, 0), ("Pallet", 14, 0)]


def terrain(size, hills, step=60.0, noise=2.0, seed=1):
    """Relief : buttes (x, y, rayon, hauteur) sur une plateforme de terre."""
    xs, ys = np.arange(0, size[0] + 1, step), np.arange(0, size[1] + 1, step)
    x, y = np.meshgrid(xs, ys)
    z = np.random.default_rng(seed).normal(0, noise, x.shape)
    for hx, hy, radius, height in hills:
        z += height * np.exp(-(((x - hx) ** 2 + (y - hy) ** 2) / radius ** 2) ** 2)
    # Lignes vers +Y, colonnes vers -X : la face visible est au-dessus.
    return np.stack([x, y, z], 2)[:, ::-1].copy()


def height(grid, x, y):
    columns, rows = grid[0, ::-1, 0], grid[:, 0, 1]
    i, j = np.clip(np.searchsorted(rows, y) - 1, 0, len(rows) - 2), np.clip(np.searchsorted(columns, x) - 1, 0, len(columns) - 2)
    u, v = (x - columns[j]) / (columns[j + 1] - columns[j]), (y - rows[i]) / (rows[i + 1] - rows[i])
    z = grid[:, ::-1, 2]
    return float(z[i, j] * (1 - u) * (1 - v) + z[i, j + 1] * u * (1 - v) + z[i + 1, j] * (1 - u) * v + z[i + 1, j + 1] * u * v)


def frame(c, x0, y0, bays, levels, bay=520, level=300, holes=()):
    """Ossature béton : poteaux et dalles ; holes : (travée x, travée y, niveau) laissées ouvertes."""
    nx, ny = bays
    for k in range(levels):
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = x0 + i * bay, y0 + j * bay
                c.box(x - 18, y - 18, x + 18, y + 18, k * level, (k + 1) * level - 20, "Concrete_Raw")
        for i in range(nx):
            for j in range(ny):
                if (i, j, k) not in holes:
                    c.box(x0 + i * bay, y0 + j * bay, x0 + (i + 1) * bay, y0 + (j + 1) * bay, (k + 1) * level - 20, (k + 1) * level, "Concrete")


def yard(name, hills, seed, **options):
    c = Circuit(name, max_offset=350, ambience="amb_site", **options)
    size = (6600, 4500)
    c.relief(seed=seed)
    ground = terrain(size, hills, seed=seed)
    c.surface("ground", ground, "Dirt")
    c.box(-6000, -6000, 12600, 10500, -60, -14, "Gravel")
    # Palissade par panneaux de 2,50 m : sur un terrain en pente, elle monte en escalier.
    for along, across, turned in ((size[0], size[1], False), (size[1], size[0], True)):
        for x in np.arange(125, along, 250):
            for y in (0, across):
                c.add("Box", (y, x, -10) if turned else (x, y, -10), (10, 250, 220) if turned else (250, 10, 220), "Site_Fence")
    for i in range(7):
        c.block(-600 + i * 1200, -1700, 400 + i * 1200, -700, 900 + 250 * (i * 7 % 4), ("Facade_Reconstruction", "Facade_Glass", "Facade_NY_Office")[i % 3])
        c.block(-600 + i * 1200, 5200, 400 + i * 1200, 6200, 900 + 250 * (i * 5 % 4), ("Facade_Glass", "Facade_Reconstruction", "Facade_NY_Office")[i % 3])
    # Grues au-delà de la palissade ; feuillage de poutrelles sans collision.
    c.add("Site_Crane", (4300, 5900, -14), yaw=165, solid=False)
    c.add("Site_LuffingBoomCrane", (900, -2300, -14), yaw=20, solid=False)
    c.add("Site_MobileCrane", (7300, 2600, -14), yaw=95)
    c.add("Portable_Toilet", (300, 300, 0), 220, yaw=45)
    c.add("Container_1", (850, 4230, 0))
    c.add("Container_3", (1550, 4230, 0))
    c.add("Container_2", (1200, 4230, 250), yaw=3)
    return c, ground, random.Random(seed)


def on_ground(ground, points, lift=5):
    """Pose le tracé sur le relief, avec assez de jalons pour en suivre les bosses."""
    return [(x, y, height(ground, x, y) + lift) for x, y, _ in mesh.spline(points, 110)[:-1]]


def pipe(c, x, y, length, bore, yaw=0.0, z=0.0, material="Concrete"):
    """Buse que l'on traverse ; z : dessous du radier."""
    c.add("kit__pipe", (x, y, z), (length, bore, bore), material, yaw=yaw)


def dirt():
    c, ground, pick = yard("Terrassement", [(1500, 650, 500, 120), (2900, 650, 420, 90), (4300, 700, 560, 150), (3150, 2800, 500, 110), (1900, 2700, 600, 140), (5000, 2800, 520, 100), (700, 2300, 420, 70)], 3, sun=(-34, 60), sun_lux=70000)
    c.route(*on_ground(ground, rounded([(700, 650, 0), (5900, 650, 0), (5900, 1900, 0), (4300, 1700, 0), (4100, 2700, 0), (5900, 2900, 0), (5800, 3900, 0), (3300, 3800, 0), (3000, 1700, 0), (1900, 1700, 0), (1900, 3700, 0), (700, 3700, 0)], 420)))
    for name, x, y, yaw in (("ExcavatorTracks", 2450, 2700, 100), ("EuropeanDumpTruck_Loaded", 5200, 2350, 10), ("WheelLoader", 1300, 2700, -60), ("MotorGrader", 2600, 1180, 5), ("SteamRoller", 1300, 1250, 0), ("Rubble01", 3600, 2500, 30), ("AmericanDumpTruck", 4700, 3330, 0)):
        c.add(f"Site_{name}", (x, y, height(ground, x, y) - 4), yaw=yaw)
    scatter(c, pick, (300, 300, 6300, 4000), LOOSE, 40, 130)
    c.dress(themes.SITE, 31)
    c.save("site_dirt")


def building(name, ident, night):
    c, ground, pick = yard(name, [(5300, 900, 420, 80), (5500, 3300, 460, 90)], 7, sun=(-30, 60), sun_lux=0.05 if night else 65000, night=0.8 if night else 0, exposure=-0.7 if night else 0)
    frame(c, 1000, 1000, (6, 4), 2, holes={(2, 1, 0), (3, 1, 0), (2, 1, 1), (3, 1, 1), (0, 0, 1), (5, 3, 1), (1, 3, 1)})
    # Rampe extérieure vers le premier niveau (300), traversée, descente par une rampe à l'est.
    c.add("kit__wedge", (1520, 760, 0), (1040, 220, 298), "Plywood", yaw=0)
    c.box(2040, 650, 2300, 1010, 278, 300, "Plywood")
    c.add("kit__wedge", (4640, 1780, 0), (1040, 220, 298), "Plywood", yaw=180)
    for y in (2700, 2950):
        c.box(1000, y - 4, 4120, y + 4, 300, 330, "Planks") if y > 2900 else None
    route = [(700, 760, 5), (980, 760, 5, 60), (2030, 760, 303, 60), (2200, 760, 303, 130), (2200, 1180, 303, 150), (1240, 1180, 303, 200), (1240, 2200, 303, 200), (3900, 2200, 303, 200), (3900, 1780, 303, 150), (4150, 1780, 303, 60), (5170, 1780, 5, 60),
             (5700, 1780, 5, 220), (5700, 3500, 5, 300), (4120, 3500, 5, 300), (3900, 2840, 5, 200), (1800, 2840, 5, 200), (700, 2840, 5, 250)]
    c.route(*rounded(route, 200))
    for x in (4300, 4700):
        pipe(c, x + 240, 3500, 380, 150, 0, -8)
    c.add("Site_ExcavatorWheels", (5900, 900, 40), yaw=160)
    c.add("Site_EuropeanMixerTruck", (5100, 4150, 0), yaw=180)
    c.add("Site_Telehandler", (400, 1700, 0), yaw=80)
    c.add("Site_ConcretePump_Folded", (2600, 370, 0), yaw=0)
    c.add("Site_Rubble02", (4900, 2700, 0), yaw=20)
    c.add("Cement_Mixer", (800, 3500, 0), 140, yaw=30)
    c.add("Generator", (520, 2400, 0), 70)
    for i, (x, y, z) in enumerate(((1700, 1500, 300), (2600, 2480, 300), (3300, 2480, 300), (1300, 2500, 0), (2900, 3060, 0), (3600, 1300, 0), (2300, 1300, 300))):
        c.add(("Brick_Pallet", "Pallet", "Cement_Bag", "Toolbox")[i % 4], (x, y, z), (75, 14, 14, 26)[i % 4], yaw=i * 40, mass=0 if i % 4 < 2 else 5)
        c.add("Traffic_Cone", (x + 110, y + 60, z), 48, mass=0.7)
    for i in range(8):
        c.add("Box", (2100 + i * 24, 2060, 300), (20, 10, 7), "Brick_Red", mass=0.5)
        c.add("Box", (2112 + i * 24, 2060, 307), (20, 10, 7), "Brick_Red", mass=0.5)
    scatter(c, pick, (300, 3100, 6300, 4000), LOOSE, 24, 130)
    if night:
        for x, y, z in ((900, 330, 0), (2300, 1700, 300), (3700, 2600, 300), (5300, 2300, 0), (4200, 3900, 0), (1500, 3300, 0), (3150, 3150, 0)):
            c.add("Flood_Lights", (x, y, z), 190, yaw=pick.randrange(360))
            c.lamp(x, y, z + 185, 14000, 4800, 1500)
    c.dress(themes.SITE, 41 + night)
    c.save(ident)


def pipes():
    c, ground, pick = yard("La station de pompage", [(1300, 3000, 700, 130), (3300, 3100, 500, 100), (5200, 1100, 600, 130), (2250, 2000, 380, 90), (5700, 3150, 420, 110), (650, 1900, 420, 90), (3900, 3400, 380, 80)], 11, sun=(-24, 130), sun_lux=50000, fog=0.02)
    # Graine propre : avec la 11, le virage de sortie penchait de 32 % vers l'extérieur.
    c.relief(seed=13)
    points = on_ground(ground, rounded([(1600, 800, 0), (3400, 800, 0, 200), (5300, 1100, 0), (5700, 2400, 0, 150), (5700, 3800, 0), (4400, 3800, 0), (4200, 3000, 0), (3300, 3000, 0), (3100, 3800, 0), (1900, 3800, 0), (2200, 2600, 0), (2300, 1500, 0), (1500, 1500, 0), (1400, 3000, 0), (550, 3000, 0), (600, 900, 0)], 400))
    c.route(*points)
    pipe(c, 2500, 800, 1000, 170, 0, -10)
    pipe(c, 5546, 1900, 700, 180, 72.9, -10, "Rust")
    for i in range(5):
        for j in range(5 - i):
            pipe(c, 3000, 1900 + (j + i / 2) * 105, 520, 100, 0, i * 88, "Concrete")
    for i in range(4):
        c.add("Pipes_Industrial", (5050, 2750 + i * 230, 0), 160, yaw=90)
    c.box(3900, 1700, 4900, 2500, -5, 6, "Concrete")
    c.box(3950, 1750, 4850, 2450, 6, 8, "Water")
    c.add("Site_Backhoe", (4350, 1350, 0), yaw=-20)
    c.add("Site_TrackLoader", (2650, 3300, 0), yaw=30)
    c.add("Site_Bobcat", (1900, 2100, 0), yaw=70)
    c.add("Site_AsphaltPaver", (5350, 4080, 0), yaw=175)
    c.add("Compressor", (1100, 1200, 0), 120, yaw=80)
    scatter(c, pick, (300, 300, 6300, 4000), LOOSE, 36, 140)
    c.dress(themes.SITE, 51)
    c.save("site_pipes")


if __name__ == "__main__":
    dirt()
    building("L'immeuble en construction", "site_building", False)
    building("Le chantier, de nuit", "site_night", True)
    pipes()
