"""Entrepôt de 50 x 34 m : rayonnages à palettes, quais, passerelle."""
import random

from kit import Circuit, rounded

W, D, H = 5000, 3400, 900
c = Circuit("L'entrepôt", laps=3, sun=(-32, 100), sun_lux=9000, max_offset=300, ambience="amb_site")
c.room(0, 0, W, D, H, "Corrugated", "Hangar_Floor", ceiling="Steel_Dark", openings={"S": [(at, 380, 0, 400) for at in (900, 1900, 2900, 3900)]}, skirting="Steel_Dark")
c.box(-2000, -3000, W + 2000, -14, -14, -4, "Asphalt")
pick = random.Random(4)
for y in (900, 1500, 2100, 2700):
    for x0 in (800, 2750):
        length = 1450
        for z in (0, 190, 380, 570):
            for side in (-48, 48):
                c.box(x0, y + side - 3, x0 + length, y + side + 3, z + 10, z + 22, "Plastic_Orange")
            for i in range(5):
                x = x0 + 145 + i * 290
                c.add("Box", (x, y, z), (110, 95, 14), "Planks") if z == 0 else c.add("Pallet", (x, y, z + 22), 14)
                stuff = pick.choice(("Boxes_Stock", "Cardboard", "Tarp_Blue", "Plastic_White", "Cardboard"))
                c.add("Box", (x, y, z + (14 if z == 0 else 36)), (pick.randrange(85, 118), 88, pick.randrange(70, 135)), stuff)
        for i in range(6):
            for side in (-48, 48):
                c.box(x0 + i * 290 - 5, y + side - 5, x0 + i * 290 + 5, y + side + 5, 0, 720, "Plastic_Blue")
for x in range(400, W, 1000):
    c.box(x - 15, D - 60, x + 15, D - 30, 0, H, "Steel_Dark")
# Passerelle : montée le long du mur, plateau, descente.
c.add("kit__wedge", (900, 3130, 0), (700, 180, 120), "Grate", yaw=0)
c.box(1250, 3040, 3600, 3220, 108, 120, "Grate")
c.add("kit__wedge", (3950, 3130, 0), (700, 180, 120), "Grate", yaw=180)
for x in range(1400, 3600, 300):
    c.box(x - 8, 3045, x + 8, 3215, 0, 108, "Plastic_Yellow")
for z in (150, 180):
    c.box(1250, 3036, 3600, 3040, z, z + 4, "Plastic_Yellow")
for i, (x, y) in enumerate(((1500, 420), (2100, 560), (2700, 400), (3300, 560))):
    c.add("Pallet", (x, y, 0), 15, yaw=i * 20)
    c.add("Cardboard_Box", (x, y, 15), 40, yaw=i * 33, mass=1)
for x, y in ((650, 1200), (650, 1800), (4400, 1190), (4400, 1790), (2470, 700)):
    c.add("Metal_Barrel", (x + 90, y, 0), 88, mass=12)
for i in range(6):
    c.add("Traffic_Cone", (1200 + i * 480, 640 - (i % 2) * 330, 0), 45, mass=0.7)
for i in range(3):
    c.block(700 + i * 1000 + 40, -900, 1050 + i * 1000, -40, 270, ("Container_Blue", "Container_Red")[i % 2], "Steel_Dark", parapet=4)
c.add("Hand_Truck", (300, 2950, 0), 120, mass=8)
c.add("Storage_Cart", (4750, 500, 0), 100, yaw=30, mass=14)
c.ramp(3400, 1200, 110, 90, 18, "Plywood", yaw=180)
c.lights(0, 0, W, D, H, 5, 4, lumens=30000, kelvin=5000, tube=(160, 40), radius=2000, every=2)
c.route(*rounded([(1200, 480, 4), (4600, 480, 4), (4600, 1200, 4), (2600, 1200, 4), (2600, 1800, 4), (4600, 1800, 4), (4600, 3130, 4), (4300, 3130, 4, 40), (3600, 3130, 122, 60),
                  (1250, 3130, 122, 60), (550, 3130, 4, 40), (330, 3130, 4), (330, 2400, 4), (2380, 2400, 4), (2380, 1200, 4), (330, 1200, 4), (330, 480, 4)], 200))
c.save("warehouse")
