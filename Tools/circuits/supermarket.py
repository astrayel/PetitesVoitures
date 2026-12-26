"""Supermarché de 44 x 30 m et sa réserve : quatre tracés."""
import random

from kit import Circuit, rounded

W, D, H, STOCK = 4400, 3000, 420, 1600
PRODUCTS = {
    "cereal": ((20, 8, 30), ["Product_Box_A", "Product_Box_B"]),
    "pasta": ((12, 6, 24), ["Product_Box_C", "Product_Box_B"]),
    "powder": ((26, 14, 32), ["Product_Box_D", "Product_Box_A"]),
    "drinks": ((9, 9, 30), ["Plastic_Red", "Plastic_Orange", "Plastic_Green", "Plastic_Yellow"]),
}


def gondola(c, x0, x1, y, kind, seed=0):
    """Rayonnage double face : planches, bandeaux de prix, produits alignés."""
    pick, length, x = random.Random(seed), x1 - x0, (x0 + x1) / 2
    c.box(x0, y - 45, x1, y + 45, 0, 12, "Steel_Dark")
    c.box(x0, y - 2, x1, y + 2, 12, 175, "Plastic_White")
    c.add("Box", (x, y, 50), (length, 84, 2), "Plastic_White", count=(1, 1, 4), step=(0, 0, 38))
    for side in (-1, 1):
        c.add("Box", (x, y + side * 45, 8), (length, 1, 5), "Plastic_Yellow", solid=False)
        c.add("Box", (x, y + side * 42.5, 47), (length, 1, 5), "Plastic_Yellow", count=(1, 1, 4), step=(0, 0, 38), solid=False)
        for level in range(4):
            size, looks = PRODUCTS[kind]
            shape = "Cylinder" if kind == "drinks" else "Box"
            z = 12 if level == 0 else 14 + 38 * level
            for part, look in enumerate(pick.sample(looks, 2)):
                pitch, cells = (size[0] + 1.5) * 2, int(length / (size[0] + 1.5) / 2)
                c.add(shape, (x0 + 8 + size[0] * (0.5 + part * 1.1), y + side * 34, z), (size[0], size[1], min(size[2], 34)), look,
                      count=(cells,), step=(pitch,), solid=False)
    for x, turn in ((x0, 180), (x1, 0)):
        c.panel(x, y, 14, 84, 150, "Poster_Fruit", yaw=turn)


def store(name, night=False, **options):
    c = Circuit(name, laps=3, sun=(-30, 75), sun_lux=0.01 if night else 9000, max_offset=300, ambience="amb_shop", night=0.6 if night else 0, exposure=-1 if night else 0, **options)
    bays = [(at, 420, 5, 330) for at in range(500, W - 300, 560)]
    c.room(0, 0, W, D, H, "Plaster_White", "Vinyl_Floor", openings={"S": bays, "E": [(700, 300, 0, 260), (2500, 300, 0, 260)]})
    c.room(W + 12, 0, W + STOCK, D, H, "Block_Wall", "Hangar_Floor", openings={"O": [(700, 300, 0, 260), (2500, 300, 0, 260)]})
    c.box(-3000, -3000, W + 3000, -12, -14, -4, "Asphalt")
    for i, (y, left, right) in enumerate(((700, "cereal", "pasta"), (1150, "drinks", "powder"), (1600, "pasta", "cereal"), (2050, "powder", "drinks"))):
        gondola(c, 480, 1860, y, left, i)
        gondola(c, 2420, 3760, y, right, i + 9)
    # Froid le long du mur du fond, boulangerie à gauche, primeurs à droite.
    for x in range(300, W - 300, 240):
        c.box(x - 118, D - 80, x + 118, D - 8, 0, 215, "Plastic_White")
        c.panel(x, D - 81, 12, 232, 195, "Shelf_Fridge", yaw=-90)
    for y in range(900, 2300, 260):
        c.box(8, y - 125, 60, y + 125, 0, 200, "Walnut")
        c.panel(61, y, 10, 246, 185, "Shelf_Bakery" if y < 1600 else "Shelf_Wine", yaw=0)
    for i, (fruit, look) in enumerate((("Apple", "Plastic_Green"), ("Lemon", "Plastic_Yellow"), ("Pomegranate", "Plastic_Red"), ("Pear", "Plastic_Orange"))):
        x, y = W - 120, 1080 + i * 300
        c.box(x - 70, y - 110, x + 70, y + 110, 0, 55, "Planks")
        for k in range(4):
            c.add("Crate_Plastic", (x - 30, y - 80 + k * 53, 55), 22, yaw=90)
            c.add(fruit, (x - 30, y - 90 + k * 53, 74), 9, count=(3, 3), step=(11, 10), solid=False)
    # Caisses
    for i in range(6):
        x = 700 + i * 560
        c.box(x - 30, 120, x + 30, 330, 0, 85, "Plastic_White")
        c.box(x - 22, 130, x + 22, 320, 85, 88, "Rubber")
        c.add("Cash_Register", (x, 150, 88), 40, yaw=90)
        c.add("Cylinder", (x + 38, 330, 0), (4, 4, 210), "Chrome")
        c.add("Box", (x + 38, 330, 210), (24, 8, 24), "Neon_Green" if i % 2 else "Neon_Red", solid=False)
    for i in range(4):
        c.add("Shopping_Cart", (150 + i * 34, 90, 0), 100, yaw=90, mass=9)
    # Réserve
    for x in (W + 330, W + 1250):
        for y in (1300, 1720):
            c.box(x - 55, y - 190, x + 55, y + 190, 0, 14, "Steel_Dark")
            c.box(x - 50, y - 190, x + 50, y + 190, 14, 330, "Boxes_Stock")
    for i in range(6):
        c.add("Pallet", (W + 200 + i * 230, D - 150, 0), 15)
        c.add("Cardboard_Box", (W + 200 + i * 230, D - 150, 15), 45, yaw=i * 25)
    for i in range(5):
        c.add("Crate_Plastic_2", (W + 1500, 900 + i * 62, 0), 32, yaw=10 * i, mass=1.2)
    c.add("Hand_Truck", (W + 1480, 300, 0), 120, yaw=200, mass=8)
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
            c.pile("Box", x, y, (20, 8, 30), 6, 0.25, "Product_Box_A")
        elif kind == 1:
            c.pile("Tin_Can", x, y, 11, 10, 0.2)
        elif kind == 2:
            c.add("Wet_Floor", (x, y, 0), 62, yaw=pick.randrange(180), mass=0.8)
        elif kind == 3:
            c.pile("Toilet_Roll", x, y, 11, 10, 0.1)
        else:
            c.add("Cardboard_Box", (x, y, 0), 34, yaw=pick.randrange(90), mass=0.9)


c = store("Le supermarché")
c.route(*rounded([(900, 450, 4), (4050, 450, 4), (4050, 925, 4), (2240, 925, 4), (2240, 1375, 4), (4050, 1375, 4), (4050, 2480, 4),
                  (270, 2480, 4), (270, 1825, 4), (2040, 1825, 4), (2040, 1375, 4), (270, 1375, 4), (270, 450, 4)], 160))
c.ramp(3200, 2480, 90, 80, 12, "Plywood", yaw=180)
loose(c, [(2140, 620), (1950, 700), (2330, 1150), (3830, 1150), (1000, 2380), (1500, 2580), (420, 1150), (3400, 560), (2900, 850), (1200, 1450), (4180, 2300)], 1)
c.save("supermarket_day")

c = store("Samedi, promotions")
c.route(*rounded([(1200, 2480, 4), (3300, 2480, 4), (4150, 2500, 4), (W + 700, 2500, 4), (W + 800, 2100, 4), (W + 800, 1000, 4), (W + 700, 700, 4), (4150, 700, 4), (4050, 925, 4),
                  (2140, 925, 4), (2140, 450, 4), (270, 450, 4), (270, 925, 4), (1900, 925, 4, 60), (2000, 1375, 4), (270, 1375, 4), (270, 2480, 4)], 150))
for x in (1700, 2700):
    c.ramp(x, 2480, 100, 90, 14, "Plywood")
    c.add("Pallet", (x + 115, 2480, 0), 14)
c.ramp(W + 800, 1900, 100, 90, 16, "Plywood", yaw=-90)
loose(c, [(900, 560), (1500, 350), (1300, 850), (700, 1290), (3000, 1010), (3500, 840), (W + 600, 1500), (W + 1000, 1100), (3600, 2380), (2100, 2560), (450, 2100), (W + 950, 2500)], 2)
c.save("supermarket_sale")

c = store("Supermarché, la nuit", night=True)
c.route(*rounded([(1300, 1375, 4), (270, 1375, 4), (270, 2480, 4), (2140, 2480, 4), (2140, 1825, 4), (4050, 1825, 4), (4050, 450, 4), *[(x + dx, y, 4, 60) for x in (3220, 2100, 980) for dx, y in ((240, 450), (100, 240), (-100, 240), (-240, 450))],
                  (270, 450, 4), (270, 925, 4), (2140, 925, 4), (2140, 1375, 4)], 150))
loose(c, [(1000, 2380), (1700, 2580), (3000, 1750), (3500, 1900), (4180, 1100), (700, 1000), (1500, 850), (600, 1290), (2700, 350)], 3)
c.save("supermarket_night")
