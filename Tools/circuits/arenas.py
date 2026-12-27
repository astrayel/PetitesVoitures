"""Arènes de destruction et de drapeau, et cours de récréation."""
import math
import random

import numpy as np

import mesh
import themes
from kit import Circuit, rounded
from suburb import GARDEN, scatter


def ring(radius_x, radius_y, count=12, z=5):
    return [(radius_x * math.cos(math.tau * k / count), radius_y * math.sin(math.tau * k / count), z) for k in range(count)]


def bowl():
    c = Circuit("La cuvette", arena=True, sun=(-40, 50), sun_lux=60000, ambience="amb_site")
    turns = np.linspace(0, math.tau, 49)
    profile = [(0, 0), (850, 0), (980, 14), (1090, 55), (1170, 115), (1210, 190), (1330, 190), (1330, 0)]
    # Lignes dans le sens horaire, colonnes du centre vers l'extérieur : l'intérieur de la cuvette est visible.
    c.surface("bowl", [[(r * math.cos(-a), r * math.sin(-a), z) for r, z in profile] for a in turns], "Concrete")
    c.box(-6000, -6000, 6000, 6000, -40, -6, "Gravel")
    for k in range(4):
        a = math.tau * k / 4
        c.ramp(420 * math.cos(a), 420 * math.sin(a), 130, 110, 24, "Plywood", yaw=math.degrees(a))
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        c.add("Tire", (640 * math.cos(a), 640 * math.sin(a), 0), 22, mass=2.5)
        c.add("Metal_Barrel", (240 * math.cos(a), 240 * math.sin(a), 0), 60, mass=5) if k % 2 else None
        c.add("Flood_Lights", (1270 * math.cos(a), 1270 * math.sin(a), 190), 200, yaw=math.degrees(a) + 180) if k % 2 else None
    c.forest(-1500, -1500, 1500, 1500, 16, 2)
    c.route(*ring(700, 700))
    c.save("arena_bowl")


def ringside():
    c = Circuit("Le ring", arena=True, sun=(-30, 70), sun_lux=0.05, night=0.35, exposure=-0.8, ambience="amb_hall")
    c.room(-1500, -1300, 1500, 1300, 620, "Museum_Blue", "Plastic_Black", ceiling="Plastic_Black", skirting="Neon_Red")
    c.box(-820, -620, 820, 620, 0, 40, "Tarp_Blue")
    for side in (-1, 1):
        for x, y, w, d, yaw in ((0, side * 720, 200, 220, -90 * side), (side * 920, 0, 200, 220, 90 + 90 * side)):
            c.add("kit__wedge", (x, y, 0), (w, d, 39.5), "Rubber", yaw=yaw)
        for z in (62, 84, 106):
            for a, b in ((-780, -130), (130, 780)):
                c.box(a, side * 612, b, side * 616, z, z + 3, ("Plastic_Red", "Plastic_White", "Plastic_Blue")[(z - 62) // 22])
                a, b = a * 0.74, b * 0.74
                c.box(side * 812, min(a, b), side * 816, max(a, b), z, z + 3, ("Plastic_Red", "Plastic_White", "Plastic_Blue")[(z - 62) // 22])
        for y in (-1, 1):
            c.add("Cylinder", (side * 800, y * 600, 40), (14, 14, 80), "Chrome")
            c.lamp(side * 420, y * 320, 560, 9000, 5000, 1100)
            c.panel(side * 1490, y * 700, 180, 260, 260, "Fair_Lights", yaw=180 if side > 0 else 0)
    scatter_ring(c, 1150, 1000, [("Garden_Chair", 82, 2), ("Bar_Chair", 78, 3), ("Popcorn", 24, 0.1), ("Garden_Chair", 82, 2)], 26)
    c.route(*ring(560, 400, z=45))
    c.save("arena_ring")


def scatter_ring(c, rx, ry, kinds, count):
    for k in range(count):
        a = math.tau * (k + 0.35) / count
        prop, tall, mass = kinds[k % len(kinds)]
        c.add(prop, (rx * math.cos(a), ry * math.sin(a), 0), tall, yaw=math.degrees(a) + 180, mass=mass)


def skatepark():
    c = Circuit("Le skatepark", arena=True, sun=(-34, 120), sun_lux=60000, ambience="amb_play")
    c.box(-1500, -1000, 1500, 1000, -20, 0, "Concrete")
    c.box(-6000, -6000, 6000, 6000, -40, -8, "Grass")
    curve = [(0, 0), (60, 4), (120, 18), (170, 45), (205, 85), (220, 130), (330, 130), (330, 0)]
    for name, sign in (("left", -1), ("right", 1)):
        rows = [[(sign * (1170 + u), y, z) for u, z in curve] for y in np.linspace(-1000, 1000, 11)]
        c.surface(name, rows[::-1] if sign > 0 else rows, "Concrete_Wall")
    for y, h in ((-980, 60), (980, 60)):
        c.box(-1170, y - 20, 1170, y + 20, 0, h, "Brick_Red")
    c.box(-260, -200, 260, 200, 0, 45, "Concrete_Wall")
    for x, y, l, w, yaw in ((-360, 0, 200, 400, 0), (360, 0, 200, 400, 180), (0, -290, 180, 520, 90), (0, 290, 180, 520, -90)):
        c.add("kit__wedge", (x, y, 0), (l, w, 45), "Concrete_Wall", yaw=yaw)
    for x, y in ((-750, -500), (750, 500), (-750, 500), (750, -500)):
        c.ramp(x - 75, y, 150, 140, 32, "Plywood")
        c.ramp(x + 75, y, 150, 140, 32, "Plywood", yaw=180)
    for i in range(6):
        c.add("Skateboard", (-500 + i * 200, 620 * (-1) ** i, 0), 13, yaw=i * 50, mass=1.2)
    for i in range(5):
        c.add("Bench", (-900 + i * 450, 1120, -8), 80, yaw=-90)
        c.panel(-900 + i * 450, 958, 0, 300, 58, "Shop_Shutter", yaw=-90)
    c.forest(-1700, -1300, 1700, 1300, 16, 7)
    c.route(*ring(900, 640, z=5))
    c.save("arena_skatepark")


def rooftop():
    c = Circuit("Terrain de basket sur le toit", arena=True, sun=(-20, 60), sun_lux=0.06, night=0.7, exposure=-0.8, ambience="amb_city")
    c.box(-1400, -900, 1400, 900, -20, 0, "Court_Blue")
    c.box(-1400, -900, 1400, 900, -2600, -20, "Facade_HK")
    for x in (-1150, 0, 1150):
        c.box(x - 3, -780, x + 3, 780, 0, 0.3, "Road_Line", solid=False)
    for y in (-780, 780):
        c.box(-1150, y - 3, 1150, y + 3, 0, 0.3, "Road_Line", solid=False)
    for side in (-1, 1):
        c.box(-1400, side * 900 - 6, 1400, side * 900 + 6, 0, 300, "Net_Green")
        c.box(side * 1400 - 6, -900, side * 1400 + 6, 900, 0, 300, "Net_Green")
        c.box(side * 1230 - 8, -8, side * 1230 + 8, 8, 0, 300, "Steel_Dark")
        c.box(side * 1200 - 3, -90, side * 1200 + 3, 90, 260, 365, "Plastic_White")
        for y in (-1, 1):
            c.add("Flood_Lights", (side * 1300, y * 820, 0), 260, yaw=side * 90 + 90)
            c.lamp(side * 900, y * 520, 420, 12000, 5200, 1500)
            c.ramp(side * 620, y * 380, 140, 120, 26, "Plywood", yaw=90 if y > 0 else -90)
    for i in range(9):
        c.add(("Football", "Crate_Plastic", "Trash_Bag")[i % 3], (-900 + i * 225, 640 * (-1) ** i, 0), (24, 32, 45)[i % 3], mass=(0.5, 1, 1)[i % 3])
    for k in range(22):
        a = math.tau * k / 22
        x, y, w = 5200 * math.cos(a), 4600 * math.sin(a), 1300 + 300 * (k % 3)
        c.block(x - w / 2, y - w / 2, x + w / 2, y + w / 2, 2700 + 700 * (k * 7 % 5), "Night_Flats" if k % 3 else "Night_Office", z=-2600)
    c.box(-15000, -15000, 15000, 15000, -2620, -2600, "Asphalt")
    c.route(*ring(900, 600))
    c.save("arena_rooftop")


def playground():
    """École imaginaire : préau, marelle, jeux et terrain de sport."""
    c = Circuit("La cour de récréation", laps=3, max_offset=300, sun=(-42, 50), sun_lux=70000, ambience="amb_play")
    c.box(0, 0, 5200, 3600, -20, 0, "Asphalt")
    c.box(-8000, -8000, 13000, 12000, -40, -10, "Grass")
    for i in range(4):
        c.house(700 + i * 1250, -420, 1240, 780, 90, "School_Front", "Render_Cream", "Roof_Tiles", height=720, pitch=0.35, chimney=False)
    c.box(0, 60, 5200, 66, 330, 345, "Corrugated")
    c.box(0, 0, 5200, 420, 330, 342, "Corrugated")
    for x in range(250, 5200, 520):
        c.add("Cylinder", (x, 400, 0), (16, 16, 330), "Plastic_Blue")
    c.box(3500, 1300, 4900, 3000, 0, 1.2, "Play_Rubber")
    for prop, x, y, yaw in (("05", 4500, 2650, 200), ("03", 3900, 1700, -60), ("33", 4500, 1750, 0), ("04", 4150, 2200, 90), ("17", 3750, 2100, 30), ("18", 3750, 2350, 70), ("19", 4550, 2200, 0), ("20", 3800, 2650, 40), ("08", 4100, 2750, 0), ("15", 4250, 1400, 0)):
        c.add(f"Play_KidsGame{prop}", (x, y, 1), yaw=yaw)
    c.box(700, 1500, 2700, 2700, 0, 0.4, "Court_Green", solid=False)
    for x in (700, 1700, 2700):
        c.box(x - 3, 1500, x + 3, 2700, 0, 0.8, "Road_Line", solid=False)
    for y in (1500, 2700):
        c.box(700, y - 3, 2700, y + 3, 0, 0.8, "Road_Line", solid=False)
    for x, yaw in ((740, 0), (2660, 180)):
        c.add("Play_KidsGame07", (x, 2100, 0), yaw=yaw, mass=12)
    c.add("Box", (3100, 900, 0), (150, 420, 0.8), "Hopscotch", solid=False)
    for x, y, tall in ((3080, 2000, 700), (450, 2100, 620), (3100, 3000, 560)):
        c.box(x - 110, y - 110, x + 110, y + 110, 0, 40, "Planks")
        c.tree("Tree", x, y, tall, z=10)
    for side, spot in (("N", (0, 3600, 5200, 3600)), ("O", (0, 420, 0, 3600)), ("E", (5200, 420, 5200, 3600))):
        x0, y0, x1, y1 = spot
        c.box(x0 - 10, y0 - 10, x1 + 10, y1 + 10, 0, 130, "Brick_Red")
        c.box(x0 - 4, y0 - 4, x1 + 4, y1 + 4, 130, 230, "Net_Green")
    c.route(*rounded([(900, 850, 4), (3350, 850, 4), (3350, 1150, 4, 150), (4950, 1150, 4), (4950, 3200, 4), (3350, 3200, 4), (3350, 1500, 4, 250), (2880, 1500, 4, 220), (2880, 3150, 4), (220, 3150, 4), (220, 850, 4)], 240))
    c.ramp(1900, 850, 130, 110, 18, "Plywood")
    c.relief("Court_Blue", "Grass", high=190, seed=41)
    c.ramp(1500, 3150, 130, 110, 18, "Plywood", yaw=180)
    scatter(c, random.Random(9), (150, 450, 5050, 3450), [("School_Bag", 40, 1.2), ("Football", 22, 0.4), ("Scooter", 80, 3), ("Bench", 80, 0), ("Skittle", 28, 0.4), ("Play_KidsGame24", 0, 3), ("Play_Toy26", 0, 3), ("Play_KidsGame29", 0, 4), ("Play_Toy28", 0, 3), ("Play_KidsGame09Table", 0, 0), ("Bicycle_Kid", 62, 4), ("Toy_Ball", 22, 0.2), ("Traffic_Cone", 45, 0.7), ("Metal_Bin", 70, 2)], 44, 90)
    c.forest(-300, -1400, 5500, 3900, 16, 4)
    c.dress(themes.SCHOOL, 81)
    c.save("school_yard")


if __name__ == "__main__":
    for scene in (bowl, ringside, skatepark, rooftop, playground):
        scene()
