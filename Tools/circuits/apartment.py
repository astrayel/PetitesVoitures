"""Appartement de 22 x 16 m : séjour, cuisine, bureau, couloir, salle de bains, chambre d'enfant, chambre."""
from kit import Circuit

W, D, H = 2200, 1600, 260
c = Circuit("L'appartement", laps=5, sun=(-28, 62), sun_lux=9000, max_offset=260, half=55)

# Ligne de départ dans le séjour, plein est ; retour par les chambres.
c.route((300, 325, 4), (450, 325, 4), (610, 325, 4), (770, 325, 4), (930, 320, 4), (1060, 280, 4), (1200, 230, 4), (1420, 330, 4), (1600, 300, 4), (1820, 200, 4),
        (2060, 330, 4), (2060, 600, 4), (2040, 780, 4), (2030, 1010, 4), (1860, 1250, 4), (1550, 1300, 4), (1340, 1130, 4),
        (1190, 1300, 4), (1000, 1300, 4), (780, 1200, 4), (640, 1420, 4), (320, 1440, 4), (170, 1220, 4), (250, 900, 4),
        (170, 690, 4), (180, 430, 4), (225, 345, 4))

c.relief("Play_Rubber", "Plywood", high=50, seed=3)

# --- Gros œuvre
c.floor(0, 0, 1000, 900, "Oak_Floor")
c.floor(1000, 0, 1600, 600, "Tiles_Checker")
c.floor(1600, 0, W, 600, "Oak_Floor")
c.floor(1000, 600, W, 780, "Oak_Floor")
c.floor(1550, 780, W, D, "Tiles_Blue")
c.floor(1000, 780, 1550, D, "Carpet_Grey")
c.floor(0, 900, 1000, D, "Carpet_Beige")
c.ceiling(-12, -12, W + 12, D + 12, H)

DOOR = lambda at, width=100: (at, width, 0, 210)
WINDOW = lambda at, width=180: (at, width, 85, 225)
BAY = lambda at, width=260: (at, width, 5, 230)
c.wall((0, 0), (W, 0), "Plaster_White", [BAY(260), BAY(640), WINDOW(1300), WINDOW(1900)])
c.wall((0, D), (W, D), "Plaster_White", [WINDOW(500), WINDOW(1270), WINDOW(1880, 90)])
c.wall((0, 0), (0, D), "Plaster_White", [WINDOW(450), WINDOW(1250)])
c.wall((W, 0), (W, D), "Plaster_White")
c.wall((1000, 0), (1000, 900), "Plaster_Sage", [DOOR(300, 180)])
c.wall((1600, 0), (1600, 600), "Plaster_White", [DOOR(300)])
c.wall((1000, 600), (W, 600), "Plaster_White", [DOOR(1060)])
c.wall((1000, 780), (W, 780), "Plaster_White", [DOOR(1040)])
c.wall((1550, 780), (1550, D), "Tiles_White", [DOOR(520)])
c.wall((1000, 900), (1000, D), "Plaster_Blue", [DOOR(400)])
c.wall((0, 900), (1000, 900), "Plaster_White", [DOOR(250)])

# --- Séjour : on slalome entre le canapé, la table basse et le fauteuil
c.box(520, 420, 880, 760, 0, 0.8, "Rug_Persian")
c.add("Furn_Classic_Leather_sofa_2", (700, 825, 0), yaw=-90)
c.add("Seat_TableLow16", (700, 600, 0), yaw=90)
c.add("Chess_Set", (725, 600, 40), 8)
c.add("Deco_Newspaper01", (665, 600, 40), yaw=70)
c.add("Furn_Classic_Leather_Armchair", (455, 590, 0), yaw=0)
c.add("Tv_Cabinet", (700, 50, 0), yaw=90)
c.add("Tech_TV02", (700, 50, 68), yaw=90)
for x in (555, 845):
    c.add("Tech_Speaker01Woofer", (x, 45, 0), yaw=90)
c.add("Bookcase", (960, 720, 0), yaw=180)
for shelf, level in enumerate((12, 45, 78, 111)):
    c.add("Book_Set", (960, 690 + 30 * (shelf % 3), level), yaw=180)
c.add("Floor_Lamp", (930, 840, 0), 160)
c.add("Potted_Tree", (70, 70, 0))
c.add("Vase", (60, 830, 0), 60, mass=1.2, breaks=120)
c.add("Side_Table", (440, 860, 0), yaw=-90)
c.add("Vase_Tall", (440, 860, 55))
c.add("Grandfather_Clock", (40, 640, 0), yaw=0)
c.add("Picture_2", (700, 880, 145), yaw=-90)
c.add("Picture_3", (560, 880, 150), yaw=-90)
c.ramp(300, 330, 70, 60, 9, "Oak")
for i in range(6):
    c.add(f"Play_Toy18Cube0{i % 6 + 1}", (560 + i * 11, 250, 0), 9, yaw=i * 17, mass=0.12)
for level in range(3):
    for i in range(3 - level):
        c.add(f"Play_Toy18Cube0{i % 6 + 1}", (600 + (i + level / 2) * 10, 262, 9 * level), 9, mass=0.12)

# --- Cuisine : meubles bas le long du mur sud, table à contourner
c.add("Stove", (1240, 42, 0), 90, yaw=90)
for x0, x1 in ((1110, 1213), (1267, 1500)):
    c.box(x0, 8, x1, 66, 8, 87, "Painted_White")
    c.box(x0, 14, x1, 60, 0, 8, "Walnut")
    c.box(x0 - 1, 6, x1 + 1, 69, 87, 90, "Marble")
c.add("Fridge", (1065, 48, 0), 175, yaw=90)
c.add("Microwave", (1435, 36, 90), 32, yaw=90)
c.add("Kettle", (1300, 36, 90), 24, yaw=60)
c.add("Pot", (1230, 36, 90), yaw=90)
c.add("Bananas", (1160, 40, 90))
c.add("Seat_TableDining02", (1300, 455, 0), yaw=90)
c.add("Deco_PlateBowl01", (1300, 455, 75))
for x, y, yaw in ((1245, 385, 90), (1355, 385, 90), (1245, 530, -90), (1355, 530, -90)):
    c.add("Seat_Chair31", (x, y, 0), yaw=yaw, mass=4.5)
    c.add("Deco_Plate02", (x, 455 + (25 if yaw < 0 else -25), 75))
    c.add("Deco_GlassRedWine01", (x + 20, 455 + (12 if yaw < 0 else -12), 75))
c.add("Trash_Can", (1560, 60, 0), 55, mass=2)
c.add("Broom", (1580, 180, 0), yaw=180)
c.add("Wall_Clock", (1300, 592, 180), yaw=-90)
for i in range(4):
    c.add("Tin_Can", (1130 + i * 9, 150 + (i % 2) * 9, 0), 11, mass=0.2)
    c.add("Food_CornFlakes", (1480, 190 + i * 22, 0), 30, yaw=90 + i * 8, mass=0.25)

# --- Bureau
c.add("Desk", (1900, 60, 0), yaw=90)
c.add("Tech_Screen04", (1890, 45, 79), yaw=90)
c.add("Tech_PCKeyboard01", (1890, 82, 79), yaw=90)
c.add("Tech_PCMouse01", (1925, 82, 79), yaw=90)
c.add("Tech_Computer02", (1825, 55, 79), yaw=90)
c.add("Desk_Lamp", (1975, 45, 79), 60, yaw=120)
c.add("Furn_Modern_Office_chair", (1930, 135, 0), yaw=-80, mass=9)
c.add("Tech_Printer01", (1660, 555, 66), yaw=-90)
c.add("Drawer_Cabinet", (1660, 560, 0), yaw=-90)
c.add("Cardboard_Box", (1730, 440, 0), 38, yaw=15, mass=1)
c.add("Cardboard_Box", (1795, 485, 0), 32, yaw=-20, mass=0.8)
c.add("Cardboard_Box", (1740, 445, 38), 28, yaw=40, mass=0.7)
c.add("Basket", (2160, 60, 0), 26, mass=0.7)
c.add("Ladder", (2140, 200, 0), 150, yaw=180)

# --- Couloir, fermé côté séjour
c.add("Shoe_Shelf", (1500, 758, 0), 120, yaw=0)
c.add("Mirror", (1300, 772, 60), 120, yaw=-90)
c.add("Potted_Plant", (1040, 690, 0), 110)
for i in range(3):
    c.add("Sneaker", (1880 + i * 32, 690 + (i % 2) * 14, 0), 11, yaw=i * 70, mass=0.35)

# --- Salle de bains
c.add("Furn_Bathtub", (1720, 1545, 0), yaw=-90)
c.add("Washbasin", (2165, 1300, 0), 85, yaw=180)
c.add("Furn_Toilet", (2160, 1100, 0), yaw=180)
c.add("Plunger", (2175, 1165, 0))
c.add("Laundry_Basket", (2150, 1540, 0), 50, mass=1.5)
c.add("Cleaner", (2080, 1575, 0), mass=0.8)
c.add("Bleach", (2055, 1575, 0), mass=0.6)
c.box(1660, 1410, 1780, 1460, 0, 1.2, "Towel_Teal")
for i in range(3):
    c.add("Rubber_Duck", (1900 + i * 26, 1130 + i * 34, 0), 12, yaw=i * 50, mass=0.08)
c.add("Toilet_Roll", (2090, 1130, 0), 11, mass=0.1)

# --- Chambre d'enfant : la plus encombrée
c.add("Kids_Bed", (1270, 1540, 0), 75, yaw=-90)
c.add("Toy_Chest", (1060, 830, 0), 50, yaw=90)
c.add("Toy_Ship", (1510, 1000, 0), 55, yaw=180)
c.add("Play_KidsGame21", (1420, 870, 0), yaw=90)
c.add("Plastic_Dino", (1310, 860, 0), 38, yaw=60, mass=0.6)
c.add("Play_Toy11", (1120, 960, 0), yaw=20)
c.add("Play_Toy27", (1100, 1490, 0), yaw=-40, mass=4)
c.add("Play_Toy09", (1200, 870, 0), yaw=100, mass=0.5)
c.add("Play_Toy21", (1040, 900, 0), yaw=30, mass=0.4)
c.add("Gamepad", (1230, 1030, 0.6), solid=False)
c.box(1180, 980, 1470, 1080, 0, 0.6, "Rug_Roads")
c.ramp(1420, 1235, 70, 60, 10, "Painted_Red", yaw=160)
for i in range(8):
    c.add(f"Play_Toy18Cube0{i % 6 + 1}", (1200 + (i % 4) * 10, 1010, 9 * (i // 4)), 9, mass=0.12)
c.add("Toy_Ball", (1100, 1130, 0), 22, mass=0.15)
c.add("Toy_Robot", (1480, 1120, 0), 28, yaw=200, mass=0.5)

# --- Chambre
c.add("Furn_Modern_Bed_2", (525, 1030, 0), yaw=90)
c.add("Night_Table", (375, 935, 0), 50, yaw=90)
c.add("Alarm_Clock", (375, 935, 50), yaw=70)
c.add("Furn_Commode", (760, 940, 0), yaw=90)
c.add("Furn_Table_Lamp", (720, 935, 88))
c.add("Wardrobe", (880, 1555, 0), yaw=-90)
c.add("Potted_Plant", (60, 1540, 0), 95)
c.add("Vase", (930, 1010, 0), 50, mass=1, breaks=120)
c.add("Vase", (318, 1408, 0), 40, mass=1, breaks=120)
c.add("Slipper", (560, 1330, 0), 9, yaw=30, mass=0.2)
c.add("Slipper", (590, 1350, 0), 9, yaw=70, mass=0.2)
c.add("Picture_1", (15, 1100, 130), yaw=0)

for x, y in ((350, 450), (720, 450), (1300, 300), (1900, 300), (1300, 690), (1850, 690), (1870, 1200), (1280, 1180), (500, 1250)):
    c.add("Ceiling_Lamp", (x, y, H - 70), 70, solid=False)
    c.lamp(x, y, H - 78)
c.save("apartment")
