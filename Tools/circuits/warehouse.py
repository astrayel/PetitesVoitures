"""Entrepôt de 50 x 34 m : rayonnages à palettes, quais, passerelle."""
import random

import themes
from kit import Circuit, rounded

W, D, H = 5000, 3400, 900
c = Circuit("L'entrepôt", laps=3, sun=(-32, 100), sun_lux=9000, max_offset=420, ambience="amb_site")
c.room(0, 0, W, D, H, "Corrugated", "Hangar_Floor", ceiling="Steel_Dark", openings={"S": [(at, 380, 0, 400) for at in (900, 1900, 2900, 3900)]}, skirting="Rubber")
c.box(-2000, -3000, W + 2000, -14, -14, -4, "Asphalt")
pick = random.Random(4)
c.relief(slope=0.14, high=320, wave=3600, seed=31)
GOODS = ["Depot_CardBoxA_01", "Depot_CardBoxB_01", "Depot_CardBoxC_01", "Depot_CardBoxC_02", "Depot_BarelPlastic_B_01", "Depot_CratePlastic_A_01", "Depot_CratePlastic_E_02", "Depot_BarelPlastic_C_01", "Depot_CartonBox01"]
BIG = ["Depot_BarelPlastic_A_01", "Depot_BarelPlastic_A_02", "Depot_CardBoxA_01", "Depot_CartonBox03", "Depot_CardBoxB_02"]
for y in (900, 1500, 2100, 2700):
    for x0 in (800, 2750):
        for i in range(6):
            x = x0 + 120 + i * 214
            c.shelf("Depot_Rack_05", x, y, yaw=90, goods=GOODS, seed=y + i, levels=slice(2), spare=0.1)
            c.shelf("Depot_Rack_05", x, y, 303, yaw=90, goods=GOODS, seed=y + i + 7, spare=0.25)
            # Au sol, sous le premier niveau : une palette sur deux travées.
            c.add("Depot_PaletteA_01" if i % 2 else "Depot_PaletteA_02", (x, y, 0))
        for x in (x0 - 5, x0 + 1300):
            c.add("Depot_Rackshield_02", (x, y, 0), yaw=180 if x > x0 else 0)
for x in range(400, W, 1000):
    c.box(x - 15, D - 60, x + 15, D - 30, 0, H, "Steel_Dark")
# Passerelle : montée le long du mur, plateau, descente.
c.add("kit__wedge", (1200, 3130, 0), (700, 180, 120), "Grate", yaw=0)
c.box(1550, 3040, 3600, 3220, 108, 120, "Grate")
c.add("kit__wedge", (3950, 3130, 0), (700, 180, 120), "Grate", yaw=180)
for x in range(1700, 3600, 300):
    c.box(x - 8, 3045, x + 8, 3215, 0, 108, "Plastic_Yellow")
for z in (150, 180):
    c.box(1550, 3036, 3600, 3040, z, z + 4, "Plastic_Yellow")
for i, (x, y) in enumerate(((1500, 300), (2100, 690), (2700, 290), (3300, 690))):
    c.add("Depot_PaletteA_01", (x, y, 0), yaw=i * 20)
    c.add(BIG[i], (x, y, 21), yaw=i * 33, mass=3)
# Fûts en bord d'allée, hors trajectoire.
for x, y in ((650, 1360), (650, 1800), (4400, 1350), (4400, 1650), (2470, 700)):
    c.add(BIG[int(x + y) // 10 % 2], (x + 90, y, 0), mass=8)
for i in range(6):
    c.add("Traffic_Cone", (1200 + i * 480, 640 - (i % 2) * 330, 0), 45, mass=0.7)
    c.add("Depot_TrafficBarrel01", (300 + i * 860, 3330, 0), mass=4)
for i in range(3):
    c.add(f"Container_{i + 1}", (900 + i * 1000, -350, 0), 270, yaw=90)
c.add("Ware_Forklift", (4880, 1500, 0), yaw=5)
c.add("Ware_ManualForklift", (110, 2820, 0), yaw=70, mass=30)
c.add("Depot_PushcartA_01", (4800, 760, 0), yaw=30, mass=14)
c.add("Depot_WaterTank01", (4850, 300, 0))
for i, (x, y) in enumerate(((2470, 1040), (2470, 1960), (2470, 2560))):
    c.add("Depot_Fence_A_01", (x, y, 0), mass=0)
for i in range(4):
    c.add(f"Depot_SignB_0{3 + i}", (12, 700 + i * 640, 170), 110, solid=False)
    c.add("Depot_FireExtinguisher_01", (24, 820 + i * 640, 60), solid=False)
c.ramp(3400, 1200, 110, 90, 18, "Plywood", yaw=180)
c.lights(0, 0, W, D, H, 5, 4, lumens=30000, kelvin=5000, tube=(160, 40), radius=2000, every=2)
c.route(*rounded([(1200, 480, 4), (4600, 480, 4), (4600, 1200, 4), (2600, 1200, 4), (2600, 1800, 4), (4600, 1800, 4), (4600, 3130, 4), (4300, 3130, 4, 40), (3600, 3130, 122, 60),
                  (1550, 3130, 122, 60), (850, 3130, 4, 40), (330, 3130, 4), (330, 2400, 4), (2380, 2400, 4), (2380, 1200, 4), (330, 1200, 4), (330, 480, 4)], 200))
c.dress(themes.DEPOT, 95)
c.save("warehouse")
