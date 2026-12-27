"""Supermarché de 44 x 30 m et sa réserve : quatre tracés."""
import random

import themes
from kit import SIZES, Circuit, rounded

W, D, H, STOCK = 4400, 3000, 420, 1600
GOODS = {kind: [f"Food_{name}" for name in names.split()] for kind, names in {
    "cereal": "CornFlakes Cracker Tea1 Tea2 Sugar Flour Coffee Salt PeanutButter",
    "pasta": "Pasta Rice Noodle Can1 Can2 Can3 Spice SmallJar Jam1 Jam2 Ketchup",
    "drinks": "Soda EnergyDrink Juice Oil Beer Milk2 Soda EnergyDrink",
    "bread": "Baguette Bread1 Bread2 BaguettePackage",
    "wine": "Wine",
    "fresh": "Milk1 Yogurt Butter Cheese1 Cheese2 Eggs Juice Pudding Meat1 Meat3 Icecream",
}.items()}
GOODS["cleaning"] = ["Store_Bleach1", "Store_Bleach3", *(f"Depot_BottlePlastic{name}" for name in ("B_01", "B_02", "C_01", "C_02", "D_01", "D_02", "E_01", "E_02"))]
STOCK_GOODS = ["Depot_CardBoxB_01", "Depot_CardBoxA_01", "Depot_CardBoxC_01", "Depot_CardBoxC_02", "Depot_CratePlastic_A_01", "Depot_CratePlastic_E_01"]


def gondola(c, x0, x1, y, kind, seed=0):
    """Rayonnage double face, tête de gondole à chaque bout."""
    for side in (-1, 1):
        c.aisle("Store_Shelving6", x0 + 52, y + side * 25, x1 - 52, y + side * 25, side * 90, GOODS[kind], seed * 2 + (side > 0), levels=slice(6))
    for x, yaw in ((x0 + 25, 180), (x1 - 25, 0)):
        c.shelf("Store_Shelving6", x, y, yaw=yaw, goods=GOODS[kind][:3], seed=seed)


def store(name, night=False, **options):
    c = Circuit(name, laps=3, sun=(-30, 75), sun_lux=0.01 if night else 9000, max_offset=300, ambience="amb_shop", night=0.6 if night else 0, exposure=-1 if night else 0, **options)
    c.relief("Play_Rubber", "Plywood", high=130, seed=len(name))
    bays = [(at, 420, 5, 330) for at in range(500, W - 300, 560)]
    c.room(0, 0, W, D, H, "Plaster_White", "Vinyl_Floor", openings={"S": bays, "E": [(700, 300, 0, 260), (2500, 300, 0, 260)]})
    c.room(W + 12, 0, W + STOCK, D, H, "Block_Wall", "Hangar_Floor", openings={"O": [(700, 300, 0, 260), (2500, 300, 0, 260)]})
    c.box(-3000, -3000, W + 3000, -12, -14, -4, "Asphalt")
    for i, (y, left, right) in enumerate(((700, "cereal", "pasta"), (1150, "drinks", "cleaning"), (1600, "pasta", "cereal"), (2050, "cleaning", "drinks"))):
        gondola(c, 480, 1860, y, left, i)
        gondola(c, 2420, 3760, y, right, i + 9)
    # Froid le long du mur du fond, boulangerie et vins à gauche, primeurs à droite.
    c.aisle("Store_Freezer_3", 160, D - 42, W - 420, D - 42, -90, GOODS["fresh"], 40, levels=slice(1, 6))
    c.shelf("Store_Freezer4", W - 340, D - 52, yaw=-90, goods=GOODS["drinks"], seed=41, levels=slice(2, 6))
    c.aisle("Store_WoodenShelvings2", 42, 800, 42, 1640, 0, GOODS["bread"], 42, levels=slice(4))
    c.aisle("Store_WoodenShelvings1", 36, 1640, 36, 2280, 0, GOODS["wine"], 43, levels=slice(5))
    for i, fruits in enumerate((("Apple2", "Lime", "Pear"), ("Lemon", "Orange", "Banana1"), ("Tomato1", "Pepper1", "Apple1"), ("Carrot1", "Cucumber1", "Corn1"))):
        x, y = W - 80, 1080 + i * 300
        c.box(x - 60, y - 115, x + 60, y + 115, 0, 55, "Planks")
        for k, fruit in enumerate(fruits):
            c.add("Depot_CratePlastic_D_01", (x, y - 76 + k * 76, 55), yaw=90)
            wide, deep, tall = SIZES[f"Food_{fruit}"]
            across, along = max(2, int(56 / wide)), max(2, int(36 / deep))
            c.add(f"Food_{fruit}", (x + (along - 1) * deep / 2, y - 76 + k * 76 - (across - 1) * wide / 2, 66), yaw=180, count=(across, along), step=(wide, deep), solid=False)
    # Caisses
    for i in range(6):
        x = 700 + i * 560
        c.add("Checkout", (x, 225, 0), yaw=90)
        c.add("Store_CashRegister", (x, 150, 88), 40, yaw=0)
        c.add("Cylinder", (x + 38, 330, 0), (4, 4, 210), "Chrome")
        c.add("Box", (x + 38, 330, 210), (24, 8, 24), "Neon_Green" if i % 2 else "Neon_Red", solid=False)
    for i in range(4):
        c.add("Store_Cart2", (150 + i * 34, 90, 0), yaw=90, mass=9)
    for i in range(3):
        c.add("Store_Basket", (330 + i * 45, 70, 0), 26, yaw=i * 40, mass=0.6)
    for x, y in ((2140, 1130), (2140, 1620)):
        c.add("Wall_PendantLamp", (x, y, H - 60), solid=False)
    # Réserve
    for x in (W + 330, W + 1250):
        for y in (1300, 1520, 1740):
            c.shelf("Depot_Rack_05", x, y, yaw=0, goods=STOCK_GOODS, seed=x + y, levels=slice(2), spare=0.15)
    for i in range(6):
        c.add("Depot_PaletteA_01", (W + 200 + i * 230, D - 110, 0))
        c.add("Depot_CardBoxA_01", (W + 175 + i * 230, D - 110, 21), yaw=90, count=(1, 2, 1 + i % 3), step=(0, 52, 51))
    for i in range(5):
        c.add("Depot_CratePlastic_A_02", (W + 1500, 900 + i * 62, 0), yaw=10 * i, mass=1.2)
    c.add("Ware_ManualForklift", (W + 1400, 300, 0), yaw=200, mass=30)
    c.add("Depot_PushcartA_01", (W + 200, 200, 0), yaw=20, mass=16)
    c.add("Depot_EmergencyBoardFull_01", (W + STOCK - 12, 1500, 90), yaw=180, solid=False)
    if night:
        for x, y in ((600, 420), (2150, 1400), (3900, 2400), (W + 800, 1500), (300, 2200)):
            c.add("Box", (x, y, H - 6), (60, 14, 5), "Neon_Green", solid=False)
            c.lamp(x, y, H - 40, 2500, 5000, 1300)
    else:
        c.lights(0, 0, W, D, H, 8, 6, every=4, lumens=16000)
        c.lights(W, 0, W + STOCK, D, H, 2, 4, every=2, lumens=12000)
    return c


def loose(c, spots, seed):
    """Têtes de gondole et obstacles à bousculer."""
    pick = random.Random(seed)
    for x, y in spots:
        kind = pick.randrange(5)
        if kind == 0:
            c.pile("Food_CornFlakes", x, y, 30, 6, 0.25)
        elif kind == 1:
            c.pile("Food_Can2", x, y, 12, 10, 0.2)
        elif kind == 2:
            c.add("Store_WetFloorSign", (x, y, 0), 62, yaw=pick.randrange(180), mass=0.8)
        elif kind == 3:
            c.pile("Toilet_Roll", x, y, 11, 10, 0.1)
        else:
            c.add("Depot_CardBoxC_02", (x, y, 0), yaw=pick.randrange(90), mass=0.9)


c = store("Le supermarché")
c.route(*rounded([(900, 450, 4), (4050, 450, 4), (4050, 925, 4), (2240, 925, 4), (2240, 1375, 4), (4050, 1375, 4), (4050, 2480, 4),
                  (270, 2480, 4), (270, 1825, 4), (2040, 1825, 4), (2040, 1375, 4), (270, 1375, 4), (270, 450, 4)], 160))
c.ramp(3200, 2480, 90, 80, 12, "Plywood", yaw=180)
loose(c, [(2140, 620), (1950, 700), (2330, 1150), (3830, 1150), (1000, 2380), (1500, 2580), (420, 1150), (3400, 560), (2900, 850), (1200, 1450), (4180, 2300)], 1)
c.dress(themes.SHOP, 91)
c.save("supermarket_day")

c = store("Samedi, promotions")
c.route(*rounded([(1200, 2480, 4), (3300, 2480, 4), (4150, 2500, 4), (W + 700, 2500, 4), (W + 800, 2100, 4), (W + 800, 1000, 4), (W + 700, 700, 4), (4150, 700, 4), (4050, 925, 4),
                  (2140, 925, 4), (2140, 450, 4), (270, 450, 4), (270, 925, 4), (1900, 925, 4, 60), (2000, 1375, 4), (270, 1375, 4), (270, 2480, 4)], 150))
for x in (1700, 2700):
    c.ramp(x, 2480, 100, 90, 14, "Plywood")
    c.add("Pallet", (x + 115, 2480, 0), 14)
c.ramp(W + 800, 1900, 100, 90, 16, "Plywood", yaw=-90)
loose(c, [(900, 560), (1500, 350), (1300, 850), (700, 1290), (3000, 1010), (3500, 840), (W + 600, 1500), (W + 1000, 1100), (3600, 2380), (2100, 2560), (450, 2100), (W + 950, 2500)], 2)
c.dress(themes.SHOP, 92)
c.save("supermarket_sale")

c = store("Supermarché, la nuit", night=True)
c.route(*rounded([(1300, 1375, 4), (270, 1375, 4), (270, 2480, 4), (2140, 2480, 4), (2140, 1825, 4), (4050, 1825, 4), (4050, 2500, 4), (W + 800, 2500, 4), (W + 800, 700, 4), (4050, 700, 4), (4050, 450, 4), *[(x + dx, y, 4, 60) for x in (3220, 2100, 980) for dx, y in ((240, 450), (100, 240), (-100, 240), (-240, 450))],
                  (270, 450, 4), (270, 925, 4), (2140, 925, 4), (2140, 1375, 4)], 150))
loose(c, [(1000, 2380), (1700, 2580), (3000, 1750), (3500, 1900), (4180, 1100), (700, 1000), (1500, 850), (600, 1290), (2700, 350)], 3)
c.dress(themes.SHOP, 93)
c.save("supermarket_night")
