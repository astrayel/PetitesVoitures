"""Centre commercial de 70 x 36 m sur deux niveaux : escaliers mécaniques, galeries, passerelles."""
import random

import themes
from kit import Circuit, rounded
from suburb import scatter

W, D, UP = 7000, 3600, 500
WEST, EAST = 1850, 5750
STEP, OPENING, DEEP = W / 12, 490, 390
BOOKS = [f"Home_BookGroup0{i}" for i in range(2, 9)]
TOYS = "Craft_Duck_Toy Craft_HotAirBalloon_01 Craft_Plane_Toy_01 Craft_Plane_Toy_02 Craft_SmallShip Craft_Train_01 Craft_Doll_01 Home_Toy19 Home_Toy21 Home_Toy25".split()
DECO = "Home_Vase02 Home_Vase03 Home_AppleSculpture01 Home_CactusSculpture01 Home_CactusSculpture02 Home_PineappleSculpture01 Home_CandleStick01 Home_DecoSphere01 Home_CandleCage01 Home_StorageBox01 Home_NewtonCradle01".split()
SHOES = [f"Shop_Boot_{i:02}" for i in range(1, 11)] + ["Shop_Shoe_Box_01", "Shop_Shoe_Box_02"]
BREAD = ["Food_Baguette", "Food_Bread1", "Food_Bread2", "Food_BaguettePackage"]
GREEN = [f"Green_{name}" for name in "Planter3 Planter5 Planter6 Planter7 Planter9 Pot14 Pot15 Pot8 Pot7".split()]


# Aménagements : `put(objet, u, v)` et `shelf(meuble, u, v)`, u le long de la vitrine, v vers le fond, 0 au seuil ; façade vers l'allée.
def fashion(put, shelf, pick):
    for u in (-200, 0, 200):
        put(f"Shop_Merged_Clothes{pick.choice((10, 13, 14))}", u, DEEP - 45)
    for u in (-105, 105):
        put(f"Shop_Merged_Clothes{pick.choice(('01', '04', '05', '06', '07', '19', '20', '21', '22'))}", u, 200)
    for u in (-205, -145, 205):
        put(f"Shop_Mannequin_0{pick.randint(1, 5)}", u, 55)
    put("Shop_Mirror_01", 235, 230, 90)


def shoes(put, shelf, pick):
    for u in (-175, 0, 175):
        shelf("Store_WoodenShelvings1" if u else "Store_WoodenShelvings2", u, DEEP - 40, SHOES)
    for u in (-150, 150):
        put(f"Shop_Merged_RackBoot0{pick.randint(1, 4)}", u, 90)
    put("Shop_Ottoman_01", 0, 190)
    put("Shop_Ottoman_02", 0, 100)


def books(put, shelf, pick):
    for u in (-128, 128):
        shelf("Home_Library04", u, DEEP - 25, BOOKS)
    for u in (-230, 230):
        shelf("Home_Library03", u, 170, BOOKS, -90 if u > 0 else 90)
    shelf("Home_Library07", 0, 170, BOOKS)
    put("Shop_Armchair_03", -110, 80, 30)


def toys(put, shelf, pick):
    for u in (-190, 0, 190):
        shelf("Store_WoodenShelvings2", u, DEEP - 45, TOYS)
    put("Craft_Horse", -150, 90, 20)
    put("Craft_DollHouse", 140, 90, -15)
    put("Plastic_Dino", 40, 110, 10, 60)
    put("Craft_ChildsDrawer", 190, 190)


def flowers(put, shelf, pick):
    for u in (-190, 0, 190):
        shelf("Store_WoodenShelvings2", u, DEEP - 45, GREEN)
    for i in range(6):
        put(f"Green_{pick.choice(('Planter1', 'Planter10', 'Pot10', 'Pot9', 'Pot12', 'Pot6'))}", -210 + i % 3 * 80 + i // 3 * 200, 60 + i % 3 * 55)
    put("Green_Tree1", 0, 190)


def bakery(put, shelf, pick):
    for u in (-190, 0, 190):
        shelf("Store_WoodenShelvings1", u, DEEP - 35, BREAD)
    for u in (-115, 115):
        shelf("Store_CounterFreezer", u, 190, BREAD)


def cafe(put, shelf, pick):
    for u in (-190, 190):
        shelf("Store_Cupboard_1", u, DEEP - 35, ["Food_Coffee", "Food_Tea1", "Food_Tea2", "Office_Cup1", "Office_Cup2", "Food_Sugar"])
    for u in (-160, 0, 160):
        put("Office_Table1", u, 130)
        put("Office_Stool1", u - 70, 130)
        put("Office_Stool1", u + 70, 130)
    put("Office_BenchChair", 0, DEEP - 50, 0)


def deco(put, shelf, pick):
    for u in (-180, -60, 60, 180):
        shelf("Home_Library08", u, DEEP - 30, DECO)
    shelf("Home_Storage39Base", -140, 100, DECO)
    shelf("Home_Storage39Base", 140, 100, DECO)
    put("Shop_Armchair_03", 0, 150)


SHOPS = [fashion, shoes, toys, books, flowers, bakery, deco, cafe]


def mall(name, seed, night=False, shut=False):
    c = Circuit(name, max_offset=300, ambience="amb_hall", sun=(-48, 25), sun_lux=0.03 if night else 14000, night=0.5 if night else 0, exposure=-0.8 if night else 0)
    pick = random.Random(seed)
    c.floor(0, 0, W, D, "Marble_Floor", 12)
    c.relief(slope=0.13, high=320, wave=3800, seed=seed + 20)
    for x in (-6, W + 6):
        c.wall((x, -DEEP - 12), (x, D + DEEP + 12), "Plaster_White", height=1080)
    # Verrière au centre, plafond plein sur les côtés.
    c.ceiling(-12, -12, W + 12, 900, 1080)
    c.ceiling(-12, D - 900, W + 12, D + 12, 1080)
    for x in range(0, W + 1, 500):
        c.box(x - 8, 900, x + 8, D - 900, 1080, 1100, "Steel_Dark")
    for side in (1, -1):
        front = 0 if side > 0 else D
        band = lambda v0, v1, z0, z1, material, u0=0, u1=W: c.box(u0, min(front - side * v0, front - side * v1), u1, max(front - side * v0, front - side * v1), z0, z1, material)
        band(DEEP, DEEP + 60, -60, 1160, "Plaster_White")
        for z, top in ((0, UP - 20), (UP, 1160)):
            band(12, DEEP, z - 60 if z == 0 else z - 20, z, "Oak_Floor")
            band(0, DEEP, z + 330, top, "Plaster_White")
            for i in range(13):
                half = (STEP - OPENING) / 2
                band(0, 14, z, z + 330, "Marble", max(0, i * STEP - half), min(W, i * STEP + half))
                band(14, DEEP, z, z + 330, "Plaster_White", max(0, i * STEP - 6), min(W, i * STEP + 6))
            for i in range(12):
                x, look = (i + 0.5) * STEP, i * 3 + (side < 0) + (z > 0) * 5 + seed
                c.add("Box", (x, front + side * 8, z + 345), (300, 16, 40), ("Neon_Pink", "Neon_Cyan", "Neon_Yellow", "Neon_Green", "Plastic_White")[(i + seed + z) % 5], solid=False)
                if shut and pick.random() < 0.7:
                    c.box(x - OPENING / 2, front - side * 5 - 3, x + OPENING / 2, front - side * 5 + 3, z, z + 330, "Shop_Shutter")
                    continue
                band(60, DEEP - 60, z + 326, z + 330, "Glow_Warm" if night else "Glow_White", x - 60, x + 60)
                if (i + (z > 0)) % 2 == 0:
                    c.lamp(x, front - side * 190, z + 290, 5000, 3000 if night else 4000, 620)
                place = lambda u, v: (x + u * side, front - side * v)
                put = lambda name, u, v, turn=0, size=0: c.add(name, (*place(u, v), z), size, yaw=side * 90 + turn)
                shelf = lambda name, u, v, goods, turn=0: c.shelf(name, *place(u, v), z, side * 90 + turn, goods, look * 10 + int(u))
                SHOPS[look % len(SHOPS)](put, shelf, random.Random(look))
    for y0, y1 in ((0, 700), (D - 700, D)):
        c.box(0, y0, W, y1, UP - 20, UP, "Terrazzo")
    for x in (WEST, EAST):
        c.box(x - 160, 700, x + 160, D - 700, UP - 20, UP, "Terrazzo")
    rail = lambda x0, y0, x1, y1: (c.box(x0, y0, x1, y1, UP, UP + 90, "Glass_Dark"), c.box(x0 - 2, y0 - 2, x1 + 2, y1 + 2, UP + 90, UP + 96, "Chrome"))
    for y in (697, D - 703):
        for x0, x1 in ((0, WEST - 160), (WEST + 160, EAST - 160), (EAST + 160, W)):
            rail(x0, y, x1, y + 6)
    for x, side in ((WEST, 1), (EAST, -1)):
        rail(x - side * 160 - 3, 700, x - side * 160 + 3, D - 700)
        for y0, y1 in ((700, 1640), (1960, D - 700)):
            rail(x + side * 160 - 3, y0, x + side * 160 + 3, y1)
        c.add("kit__wedge", (x + side * 760, 1800, 0), (1200, 320, UP), "Steel_Dark", yaw=180 if side > 0 else 0)
        for y in (1632, 1968):
            c.add("Box", (x + side * 760, y, UP / 2 - 10), (1300, 8, 100), "Glass_Dark", pitch=-side * 22.6)
    for x in (700, 1450, 2600, 3500, 4600, 6300):
        for y in (690, D - 690):
            c.add("Cylinder", (x, y, 0), (60, 60, UP - 20), "Marble")
            c.add("Cylinder", (x, y, UP), (50, 50, 580), "Marble")
    c.add("Mall_Fountain_01", (3040, 2250, 0), yaw=90)
    c.add("Mall_Kiosk", (3750, 1250, 0), 270)
    c.add("Mall_Elevator", (30, 1800, 0))
    c.add("Coffee_Cart", (4800, 2500, 0), 190, yaw=30)
    for i, (x, y) in enumerate(((950, 1450), (950, 2150), (6350, 1450), (6350, 2150), (2900, 2500), (4700, 1250), (2700, 1250))):
        c.add("Mall_Potted_Plant", (x, y, 0), yaw=i * 50)
        c.add("Mall_Merged_Bench_03" if i % 2 else "Mall_Bench_01", (x + (170 if x < 5000 else -170), y, 0))
        c.add("Mall_Trash_Can_01", (x + 90, y + 110, 0), mass=6)
    if night:
        for x in range(900, W, 1700):
            for y in (400, D - 400):
                c.lamp(x, y, 420, 2600, 6500, 1100, "Neon_Cyan" if x % 3400 < 1700 else "Neon_Pink")
                c.lamp(x, y, 960, 2200, 6500, 1100, "Neon_Pink" if x % 3400 < 1700 else "Neon_Cyan")
        c.lamp(3800, 1800, 900, 9000, 5000, 2200)
    else:
        for y0, y1 in ((60, 640), (D - 640, D - 60)):
            c.lights(0, y0, W, y1, UP - 20, 10, 1, lumens=9000, kelvin=4000, radius=1100, every=2)
            c.lights(0, y0, W, y1, 1080, 10, 1, lumens=9000, kelvin=4000, radius=1200, every=2)
    return c, pick


BOTH = [(1200, 330, 4), (6600, 330, 4, 300), (6600, 3270, 4, 300), (3560, 3270, 4), (3560, 1800, 4, 250), (3330, 1800, 4, 60), (2010, 1800, UP + 10, 60), (WEST, 1800, UP + 4, 100), (WEST, 3250, UP + 4, 250), (EAST, 3250, UP + 4, 250),
        (EAST, 1800, UP + 4, 130), (5590, 1800, UP + 10, 60), (4270, 1800, 4, 60), (4120, 1800, 4, 100), (4120, 950, 4, 250), (420, 950, 4, 280), (420, 330, 4, 280)]
LOOSE = [("Wet_Floor", 62, 0.8), ("Gumball", 110, 0), ("Metal_Bin", 70, 2), ("Popcorn", 24, 0.1), ("Bar_Chair", 80, 3), ("Suitcase", 45, 2), ("Mannequin", 175, 0), ("Kiddie_Ride", 130, 0), ("Planter", 50, 0)]


def day():
    c, pick = mall("Le centre commercial", 1)
    c.route(*rounded(BOTH, 260))
    scatter(c, pick, (300, 120, 6700, 3480), LOOSE, 40, 110)
    c.dress(themes.MALL, 63)
    c.save("mall_day")


def christmas():
    c, pick = mall("Les fêtes", 2)
    c.route(*rounded(BOTH[::-1], 260))
    c.add("Fir", (3780, 1800, 0), 700, solid=False)
    c.add("Cylinder", (3780, 1800, 0), (60, 60, 60), "Fabric_Red")
    for i in range(16):
        c.add("Gift_Box", (3780 + pick.randrange(-170, 170), 1800 + pick.choice((-1, 1)) * pick.randrange(150, 260), 0), pick.randrange(16, 40), yaw=pick.randrange(90), mass=0.4)
    for x in range(400, W, 420):
        for y in (703, D - 703):
            c.add("Sphere", (x, y, UP - 70), 0 or (34, 34, 34), ("Plastic_Red", "Brass", "Plastic_Green")[x // 420 % 3], solid=False)
    scatter(c, pick, (300, 120, 6700, 3480), [("Gift_Box", 32, 0.4), ("Gift_Box", 44, 0.7), ("Plastic_Dino", 48, 0.7), ("Fir", 160, 0), ("Toy_Robot", 40, 0.6), ("Wet_Floor", 62, 0.8)], 46, 110)
    c.dress(themes.MALL, 69)
    c.save("mall_christmas")


def galleries():
    c, pick = mall("Les galeries", 3)
    c.route(*rounded([(2600, 330, UP + 4), (EAST, 330, UP + 4, 250), (EAST, 1800, UP + 4, 130), (5590, 1800, UP + 10, 60), (4270, 1800, 4, 60), (4120, 1800, 4, 100), (4120, 3270, 4, 250), (6600, 3270, 4, 300), (6600, 330, 4, 300), (3570, 330, 4, 250), (3570, 1800, 4, 100), (3330, 1800, 4, 60), (2010, 1800, UP + 10, 60), (WEST, 1800, UP + 4, 100), (WEST, 330, UP + 4, 250)], 260))
    for x in (3100, 4300):
        c.add("kit__wedge", (x, 330, UP), (100, 120, 14), "Plywood")
    for i in range(7):
        c.pile("Box", 2300 + i * 480, 150 + 380 * (i % 2), (24, 14, 24), 6, 0.3, "Product_Box_B")
    c.pile("Popcorn", 3800, 1960, 24, 10, 0.1)
    scatter(c, pick, (300, 900, 6700, 2700), LOOSE, 24, 120)
    c.dress(themes.MALL, 69)
    c.save("mall_galleries")


def closing():
    c, pick = mall("Après la fermeture", 4, night=True, shut=True)
    c.route(*rounded([(3000, 3270, 4), (420, 3270, 4, 300), (420, 330, 4, 300), (2300, 330, 4, 250), (2300, 950, 4, 250), (3000, 950, 4, 250), (3000, 330, 4, 250), (6600, 330, 4, 300), (6600, 1180, 4, 280), (6010, 1180, 4, 280), (6010, 2420, 4, 280), (6600, 2420, 4, 280), (6600, 3270, 4, 280)], 260))
    scatter(c, pick, (300, 120, 6700, 3480), LOOSE, 40, 110)
    c.dress(themes.MALL, 65)
    c.save("mall_night")


if __name__ == "__main__":
    for scene in (day, christmas, galleries, closing):
        scene()
