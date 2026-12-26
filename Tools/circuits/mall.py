"""Centre commercial de 70 x 36 m sur deux niveaux : escaliers mécaniques, galeries, passerelles."""
import random

from kit import Circuit, rounded
from suburb import scatter

W, D, UP = 7000, 3600, 500
SHOPS = ["Shop_Clothes", "Shop_Shoes", "Shop_Games", "Shop_Candy", "Shop_Flowers", "Shop_Bakery", "Shop_Books", "Shop_Cafe"]
WEST, EAST = 1850, 5750


def mall(name, seed, night=False, shut=False):
    c = Circuit(name, max_offset=300, ambience="amb_hall", sun=(-48, 25), sun_lux=0.03 if night else 40000, night=0.5 if night else 0, exposure=-0.8 if night else 0)
    pick = random.Random(seed)
    c.room(0, 0, W, D, 1080, "Plaster_White", "Marble_Floor", ceiling=None)
    # Verrière au centre, plafond plein sur les côtés.
    c.box(-12, -12, W + 12, 900, 1080, 1095, "Ceiling")
    c.box(-12, D - 900, W + 12, D + 12, 1080, 1095, "Ceiling")
    for x in range(0, W + 1, 500):
        c.box(x - 8, 900, x + 8, D - 900, 1080, 1100, "Steel_Dark")
    for z in (0, UP):
        for i in range(12):
            x = 290 + i * 584
            for y, yaw in ((9, 90), (D - 9, -90)):
                look = "Shop_Shutter" if shut and pick.random() < 0.7 else SHOPS[(i * 3 + (y > 9) + (z > 0) * 5 + seed) % len(SHOPS)]
                c.panel(x, y, z, 500, 330, look, yaw=yaw, frame="Steel_Dark")
                c.add("Box", (x, y + (14 if yaw > 0 else -14), z + 345), (300, 18, 40), ("Neon_Pink", "Neon_Cyan", "Neon_Yellow", "Neon_Green", "Plastic_White")[(i + seed + z) % 5], solid=False)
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
    c.add("Fountain", (3800, 2350, 0), 190)
    c.add("Mall_Kiosk", (3750, 1250, 0), 270)
    c.add("Coffee_Cart", (4800, 2500, 0), 190, yaw=30)
    for i, (x, y) in enumerate(((950, 1450), (950, 2150), (6350, 1450), (6350, 2150), (2900, 2500), (4700, 1250), (2700, 1250))):
        c.add("Palm", (x, y, 0), 300, yaw=i * 50)
        c.add("Street_Seat" if i % 2 else "Bench", (x + 170, y, 0), 85, yaw=0 if i % 2 else 90)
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
    scatter(c, pick, (300, 120, 6700, 3480), [("Gift_Box", 32, 0.4), ("Gift_Box", 44, 0.7), ("Teddy_Bear", 48, 0.7), ("Fir", 160, 0), ("Toy_Robot", 40, 0.6), ("Wet_Floor", 62, 0.8)], 46, 110)
    c.save("mall_christmas")


def galleries():
    c, pick = mall("Les galeries", 3)
    c.route(*rounded([(2600, 330, UP + 4), (EAST, 330, UP + 4, 250), (EAST, 1800, UP + 4, 130), (5590, 1800, UP + 10, 60), (4270, 1800, 4, 60), (3330, 1800, 4, 60), (2010, 1800, UP + 10, 60), (WEST, 1800, UP + 4, 100), (WEST, 330, UP + 4, 250)], 260))
    for x in (3100, 4300):
        c.add("kit__wedge", (x, 330, UP), (100, 120, 14), "Plywood")
    for i in range(7):
        c.pile("Box", 2300 + i * 480, 150 + 380 * (i % 2), (24, 14, 24), 6, 0.3, "Product_Box_B")
    c.pile("Popcorn", 3800, 1960, 24, 10, 0.1)
    scatter(c, pick, (300, 900, 6700, 2700), LOOSE, 24, 120)
    c.save("mall_galleries")


def closing():
    c, pick = mall("Après la fermeture", 4, night=True, shut=True)
    c.route(*rounded([(3000, 3270, 4), (420, 3270, 4, 300), (420, 330, 4, 300), (2300, 330, 4, 250), (2300, 950, 4, 250), (3000, 950, 4, 250), (3000, 330, 4, 250), (6600, 330, 4, 300), (6600, 1180, 4, 280), (5150, 1180, 4, 280), (5150, 2420, 4, 280), (6600, 2420, 4, 280), (6600, 3270, 4, 280)], 260))
    scatter(c, pick, (300, 120, 6700, 3480), LOOSE, 40, 110)
    c.save("mall_night")


if __name__ == "__main__":
    for scene in (day, christmas, galleries, closing):
        scene()
