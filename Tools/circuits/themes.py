"""Scènes, repères, passages et obstacles propres à chaque lieu ; voir dress.py. Seul : (objet, hauteur, masse) ; à plusieurs : [(objet, u, v, z, hauteur, lacet, masse), …], cotes avant agrandissement."""


def stack(name, size, mass, rows=3, gap=2):
    """Pyramide d'objets identiques : `size` = (largeur, hauteur) de l'un d'eux."""
    wide, high = size
    return [(name, (i - (rows - level - 1) / 2) * (wide + gap), 0, level * high, high, 0, mass) for level in range(rows) for i in range(rows - level)]


def line(name, count, apart, high=0, mass=0.0, yaw=0):
    return [(name, (i - (count - 1) / 2) * apart, 0, 0, high, yaw, mass) for i in range(count)]


# Détails à plat, traversés : sur la chaussée comme à côté.
PAPERS = "Litter_1 Litter_2 Litter_3 Litter_4"
CONES, DRUMS = line("Traffic_Cone", 4, 60, 48, 0.7), line("Metal_Barrel", 3, 62, 88, 4)
BOXES = stack("Cardboard_Box", (52, 34), 0.5)

SITE = {
    "litter": PAPERS + " Depot_CartonGarbage04 Concrete_Plates Weeds",
    "scenes": [
        CONES, DRUMS, stack("Metal_Barrel", (58, 88), 3, 2),
        [("Brick_Pallet", 0, 0, 0, 0, 0, 0), ("Brick_Pallet", 85, 4, 0, 0, 8, 0), ("Brick_Pallet", 40, 0, 41, 0, 4, 0), ("Spade", 135, 0, 0, 0, 0, 1)],
        [("Pallet_1", 0, 0, 0, 0, 0, 0), ("Cement_Bag", -28, 0, 15, 0, 0, 4), ("Cement_Bag", 28, 0, 15, 0, 0, 4), ("Cement_Bag", 0, 0, 33, 0, 6, 4), ("Wheelbarrow", 130, 0, 0, 0, 40, 3)],
        [("Cement_Mixer", 0, 0, 0, 110, 20, 0), ("Cement_Bag", 85, 20, 0, 0, 30, 4), ("Hard_Hat", 90, -25, 0, 18, 0, 0.3)],
        [("Cable_Drum_1", 0, 0, 0, 120, 0, 0), ("Wood_Spool", 150, 10, 0, 70, 0, 0)],
        line("Road_Barrier_2", 3, 165), line("Barricade", 3, 155, 0, 2, 0), [("Generator", 0, 0, 0, 0, 0, 0), ("Jerrycan", 70, 0, 0, 0, 0, 1.4), ("Jerrycan", 95, 10, 0, 0, 40, 1.4), ("Work_Light", 60, -30, 0, 0, 0, 0.6)],
        [("Tool_StepLadder", 0, 0, 0, 0, 0, 0), ("Toolbox", 80, 0, 0, 0, 20, 2), ("Paint", 0, 0, 0, 0, 0, 0)][:2],
        [("Tyres_2", 0, 0, 0, 0, 0, 0), ("Tyres_2", 100, 0, 0, 0, 0, 0), ("Tire", 170, -10, 0, 0, 0, 1.5)],
        ("Site_Rubble02", 60, 0), ("Compressor", 0, 0), ("Portable_Toilet", 220, 0), ("Pipes_Industrial", 0, 0), ("Welding_Cart", 0, 0), ("Utility_Box_2", 0, 0),
        [("Wood_Crate_2", 0, 0, 0, 0, 0, 0), ("Pallet_1", 90, 0, 0, 0, 0, 0), ("Pallet_1", 92, 2, 15, 0, 5, 0), ("Pallet_1", 89, 0, 30, 0, -4, 0), ("Gas_Cylinder", 160, 0, 0, 0, 0, 2)],
    ],
    "marks": [(f"Site_{name}", 0, 0) for name in ("ExcavatorTracks", "WheelLoader", "EuropeanTruck", "SteamRoller", "Backhoe", "TrackLoader", "Bobcat", "Telehandler", "Forklift", "MotorGrader", "TandemVibratoryRoller", "AmericanMixerTruck", "Rubble01")]
    + [("Flood_Lights", 0, 0), ("Trash_Skip", 0, 0), ("Rubble_Skip", 0, 0), ("Diesel_Generator", 0, 0), ("Water_Tank", 220, 0),
       [("Container_1", 0, 0, 0, 0, 90, 0), ("Container_2", 20, 0, 250, 0, 92, 0)], [("Container_3", 0, 0, 0, 0, 90, 0), ("Generator", -120, 0, 250, 0, 0, 0)]],
    "covers": [
        {"long": 1000, "side": "Container_Blue", "roof": "Container_Blue", "post": None, "glow": "Road_Yellow", "crown": [("Container_1", 0.1, 0.1, 0, 90)]},
        {"long": 900, "side": None, "roof": "Planks", "post": "Steel", "crown": [("Brick_Pallet", -0.3, 0.4, 0, 0), ("Cement_Mixer", 0.2, -0.4, 110, 0), ("Metal_Barrel", 0.35, 0.5, 0, 0), ("Tool_StepLadder", 0, 0.1, 0, 0), ("Pallet_1", -0.1, -0.6, 0, 0)]},
        {"long": 1000, "side": "Container_Red", "roof": "Container_Red", "post": None, "glow": "Road_Yellow", "crown": [("Container_3", -0.1, -0.1, 0, 90)]},
    ],
    "hurdles": [CONES, stack("Metal_Barrel", (58, 88), 1.5, 2), BOXES, line("Barricade", 1, 1, 0, 1.5)],
}

STREET = {
    "litter": PAPERS + " Manhole Weeds Dandelions",
    "scenes": [
        [("Trash_Can", 0, 0, 0, 0, 0, 4), ("Trash_Can", 70, 5, 0, 0, 30, 4), ("Junk_Trashbag1", 140, 0, 0, 0, 0, 1), ("Junk_Trashbag3", 200, 10, 0, 0, 60, 1)],
        [("Bench", 0, 0, 0, 0, 0, 0), ("City_Bin_1", 95, 0, 0, 0, 0, 3), ("City_Lamp_4", -95, 0, 0, 0, 0, 0)],
        BOXES, CONES, [("Junk_Cardboard1", 0, 0, 0, 0, 0, 0.4), ("Junk_Cardboard4", 70, 0, 0, 0, 20, 0.4), ("Junk_Cardboard5", 5, 0, 36, 0, 15, 0.3), ("Junk_Box1", 130, 0, 0, 0, 0, 0.4), ("Sofa_Old", 260, 0, 0, 0, 0, 0)],
        [("City_Bench_3", 0, 0, 0, 0, 0, 0), ("Green_Pot11", 150, 0, 0, 0, 0, 0), ("Green_Pot12", -150, 0, 0, 0, 0, 0)],
        [("Town_MailBox", 0, 0, 0, 0, 0, 0), ("Utility_Box_2", 80, 0, 0, 0, 0, 0), ("Hydrant", 160, 0, 0, 74, 0, 0)],
        [("Bicycle_Kid", 0, 0, 0, 62, 90, 2), ("Skateboard", 70, 0, 0, 0, 60, 0.8), ("Beach_Ball", 110, 10, 0, 40, 0, 0.2), ("Scooter", 160, 0, 0, 0, 80, 2)],
        [("Town_Bench", 0, 0, 0, 0, 0, 0), ("Town_DustBin_1", 130, 0, 0, 0, 0, 2)],
        line("Green_Pot10", 3, 100), line("Hedge_1", 3, 128, 100), [("Shrub", 0, 0, 0, 80, 0, 0), ("Wild_Plant_1", 90, 0, 0, 0, 0, 0), ("Wild_Plant_2", 150, 10, 0, 0, 0, 0)],
        [("Cafe_Table_3", 0, 0, 0, 75, 0, 1.5), ("Garden_Chair", 62, 0, 0, 0, 90, 1.5), ("Garden_Chair", -62, 0, 0, 0, -90, 1.5), ("Cafe_Table_3", 210, 0, 0, 75, 0, 1.5), ("Garden_Chair", 272, 0, 0, 0, 90, 1.5), ("Garden_Chair", 148, 0, 0, 0, -90, 1.5)],
        [("Crate_Wood_2", 0, 0, 0, 0, 90, 1.5), ("Crate_Plastic_2", 0, 0, 46, 0, 0, 0.8), ("Crate_Plastic", 65, 0, 0, 0, 0, 0.8), ("Crate_Blue", 110, 0, 0, 0, 0, 0.8)],
        ("Picnic_Table", 0, 0), ("Phone_Box_1", 0, 0), ("Payphone", 130, 0), ("Stump", 0, 0), ("Coffee_Cart", 0, 0), ("Compost", 0, 0), ("Potted_Tree", 0, 0), ("Bbq", 0, 3), ("Shopping_Cart", 0, 3),
    ],
    "marks": [("Town_Bus_Stop", 0, 0), ("Kiosk", 0, 0), ("Trash_Skip", 0, 0), ("Rubble_Skip", 0, 0), ("Covered_Car", 0, 0), ("Yard_GardenShed02", 0, 0), ("Yard_Sunshade15", 0, 0), ("Craft_Hornbeam_Tree_01", 0, 0), ("Craft_Hornbeam_Tree_05", 0, 0),
              ("Yard_Carport02", 0, 0), ("Town_Electric_Pole_1", 800, 0), ("Parked_Hatchback", 0, 0), ("Town_SignBoard_1", 0, 0), ("Tree", 520, 0), ("Tree_Big", 620, 0),
              [("Yard_Sunshade14", 0, 0, 0, 0, 0, 0), ("Yard_BackyardTable03", 0, 0, 0, 0, 0, 0), ("Yard_BackyardChair08", 0, 110, 0, 0, 180, 0), ("Yard_BackyardChair08", 0, -110, 0, 0, 0, 0)],
              [("Yard_Pool05", 0, 0, 0, 0, 0, 0), ("Yard_DeckChair02", 210, 0, 0, 0, 0, 0), ("Yard_Sunshade01", 340, 0, 0, 0, 0, 0)]],
    "covers": [
        {"long": 1000, "side": None, "roof": None, "post": "Planks", "crown": [("Ivy", -0.3, 0.8, 0, 0), ("Ivy", 0.3, -0.8, 0, 180)]},
        {"long": 1100, "side": "Planks", "roof": "Corrugated", "post": None, "crown": [("Satellite_Dish", 0.2, 0.4, 0, 0), ("Tire", -0.2, -0.3, 0, 0)]},
        {"long": 700, "side": None, "roof": "Tarp_Blue", "post": "Steel"},
    ],
    "hurdles": [BOXES, CONES, [("Trash_Can", 0, 0, 0, 0, 0, 2), ("Junk_Trashbag1", 70, 0, 0, 0, 0, 0.8), ("Junk_Trashbag2", 145, 0, 0, 0, 0, 0.8)], stack("Crate_Plastic", (41, 26), 0.6)],
}

GIFTS = [("Gift_Box", 0, 0, 0, 0, 0, 0.6), ("Gift_Box", 75, 0, 0, 0, 20, 0.6), ("Gift_Box", 38, 0, 70, 50, 10, 0.4)]
MALL = {
    "litter": PAPERS + " Mall_Carpet",
    "scenes": [
        [("Mall_Bench_04", 0, 0, 0, 0, 0, 0), ("Mall_Trash_Can_01", 115, 0, 0, 0, 0, 1.5)], [("Mall_Bench_01", 0, 0, 0, 0, 0, 0), ("Green_Pot10", 150, 0, 0, 0, 0, 0), ("Green_Pot10", -150, 0, 0, 0, 0, 0)],
        ("Mall_Flowerpot_08", 0, 0), ("Mall_Flowerpot_09", 0, 0), ("Mall_Plant_01", 0, 0), ("Mall_Potted_Plant", 0, 0), GIFTS, BOXES, line("Rope_Post", 5, 90, 0, 1),
        line("Queue_Barrier", 3, 118, 0, 1.5), [("Arcade", 0, 0, 0, 170, 0, 0), ("Gumball", 130, 0, 0, 110, 0, 0), ("Kiddie_Ride", 220, 0, 0, 120, 0, 0)],
        [("Shop_Mannequin_01", 0, 0, 0, 0, 0, 0), ("Shop_Mannequin_03", 90, 10, 0, 0, 20, 0), ("Shop_Mannequin_05", 175, 0, 0, 0, -15, 0)],
        [("Shopping_Cart", 0, 0, 0, 0, 0, 3), ("Shopping_Cart", 0, 60, 0, 0, 0, 3), ("Shopping_Cart", 90, 10, 0, 0, 40, 3)],
        [("Shop_Merged_RackBoot01", 0, 0, 0, 0, 0, 0), ("Shop_Ottoman_01", 170, 0, 0, 0, 0, 0)], [("Shop_Merged_Clothes04", 0, 0, 0, 0, 0, 0), ("Shop_Merged_Clothes05", 170, 0, 0, 0, 0, 0)],
        [("Office_Table1", 0, 0, 0, 0, 0, 0), ("Office_Stool1", 75, 0, 0, 0, 0, 1.5), ("Office_Stool1", -75, 0, 0, 0, 0, 1.5), ("Drink_Cup", 0, 0, 78, 0, 0, 0.1)],
        [("Rubber_Duck", 0, 0, 0, 60, 0, 0.8), ("Toy_Ball", 60, 0, 0, 0, 0, 0.2), ("Beach_Ball", 120, 10, 0, 60, 25, 0.5)], [("Wet_Floor", 0, 0, 0, 0, 0, 0.6), ("Big_Cleaner", 60, 0, 0, 0, 0, 0.8)],
        ("Trolley_Cart", 0, 0), ("Coffee_Cart", 0, 0), ("Waiting_Chairs", 0, 0), ("Popcorn", 60, 0.4), ("Info_Desk_1", 0, 0), [("Lounge_Chair", 0, 0, 0, 0, 0, 0), ("Round_Table", 150, 0, 0, 50, 0, 0), ("Lounge_Chair", 300, 0, 0, 0, 0, 0)],
    ],
    "marks": [("Mall_Fountain_01", 0, 0), ("Potted_Tree", 330, 0), ("Green_Tree4", 320, 0), ("Info_Desk_2", 0, 0), ("Cafe_Table_2", 0, 0), ("Mall_Kiosk", 250, 0), ("Museum_Banner01", 260, 0), ("Cash_Dispenser", 0, 0), ("Ticket_Machine", 0, 0), ("Whale_Statue", 240, 0),
              [("Parked_Sports", 0, 0, 14, 0, 60, 0), ("Rope_Post", 250, -60, 0, 0, 0, 0), ("Rope_Post", -250, -60, 0, 0, 0, 0)], [("Toy_Castle", 0, 0, 0, 260, 0, 0), ("Craft_Horse", 230, 0, 0, 170, 0, 0)],
              [("Mall_Kiosk", 0, 0, 0, 220, 0, 0), ("Bar_Chair", 150, 0, 0, 0, 0, 2), ("Bar_Chair", -150, 0, 0, 0, 0, 2)]],
    "covers": [
        {"long": 700, "side": None, "roof": "Plastic_White", "post": "Chrome", "glow": "Neon_Pink", "lamp": "Neon_Pink", "crown": [("Toy_Castle", 0, 0, 170, 90), ("Gift_Box", 0.1, 0.5, 120, 20), ("Gift_Box", -0.1, -0.5, 140, 0)]},
        {"long": 900, "side": "Shop_Clothes", "roof": "Walnut", "post": None, "glow": "Glow_Warm", "crown": [("Green_Planter10", 0.3, 0.6, 0, 0), ("Green_Planter10", -0.3, -0.6, 0, 0)]},
        {"long": 600, "side": None, "roof": "Glass_Dark", "post": "Brass", "glow": "Neon_Cyan", "lamp": "Neon_Cyan", "crown": [("Dinosaur", 0, 0, 200, 90)]},
    ],
    "hurdles": [BOXES, GIFTS, line("Rope_Post", 3, 70, 0, 0.8), [("Wet_Floor", 0, 0, 0, 0, 0, 0.6), ("Wet_Floor", 60, 0, 0, 0, 0, 0.6)]],
}


def each(names, mass=0.0, high=0):
    """Objets isolés, tous de même masse."""
    return [(name, high, mass) for name in names.split()]


def lot(*items):
    """Objets côte à côte, espacés de leur propre place : (objet, largeur prise, hauteur, masse)."""
    at, parts = 0, []
    for name, wide, high, mass in items:
        parts.append((name, at + wide / 2, 0, 0, high, 0, mass))
        at += wide
    return parts


# Jouets : la piste fait un mètre et demi de large, le décor se lit au ras du sol.
SKITTLES = [("Skittle", (i - row / 2) * 32, row * 28, 0, 38, 0, 0.5) for row in range(3) for i in range(row + 1)]
CUBES = stack("Wooden_Block", (24, 24), 0.25)
BOOKS = [("Office_Book5", 0, 0, 0, 14, 0, 0), ("Office_Book1", 4, 2, 14, 10, 15, 0), ("Pencil_Cup", 90, 0, 0, 40, 0, 0.4)]
TUNNEL = {"long": 260, "side": "Cardboard", "roof": "Cardboard", "post": None, "head": 130}
RAMPART = {"long": 160, "side": "Plastic_Blue", "roof": "Plastic_Red", "post": None, "head": 130, "crown": [("Toy_Castle", 0, 0, 70, 90), ("Toy_Robot", 0.1, 0.6, 34, 90)]}
LEDGE = {"wide": 84, "depth": 520, "gap": (15, 130)}

TOYROOM = LEDGE | {
    "litter": "Litter_4",
    "scenes": [SKITTLES, CUBES, BOOKS, stack("Tin_Can", (15, 14), 0.1), lot(("Toy_Robot", 40, 40, 0.5), ("Plastic_Dino", 50, 40, 0.4), ("Toy_Robot", 40, 34, 0.5)), lot(("Craft_Train_01", 45, 0, 0.4), ("Craft_Train_01", 45, 0, 0.4), ("Craft_Train_01", 45, 0, 0.4)),
               lot(("Plastic_Dino", 60, 60, 0.6), ("Plastic_Dino", 45, 42, 0.5), ("Toy_Ball", 30, 0, 0.15)), lot(("Dominoes", 34, 50, 0.4), ("Game_Dice", 26, 22, 0.2), ("Game_Dice", 30, 22, 0.2)), lot(("Rubber_Duck", 30, 24, 0.1), ("Rubber_Duck", 30, 24, 0.1), ("Rubber_Duck", 30, 24, 0.1)),
               lot(("Car_Taxi", 60, 28, 0), ("Car_Van", 60, 34, 0), ("Tin_Bus", 60, 30, 0.6)), *each("Play_Toy15 Play_Toy14 Play_Toy27 Craft_DollHouse Play_KidsGame09Table Wagon"), *each("Play_Toy09 Play_Toy19 Play_Toy23 Craft_Horse Play_KidsGame24 Beach_Ball", 0.4, 42)],
    "marks": each("Play_KidsGame21 Play_KidsGame13 Play_KidsGame02 Play_KidsGame14 Play_KidsGame19 Play_KidsGame38 Craft_ChildsDrawer Craft_Horse") + [("Toy_Castle", 120, 0), ("Rubber_Duck", 120, 0), ("Windmill", 130, 0), ("Toy_Crane", 140, 0), ("Locomotive", 80, 0), ("Doll_House", 130, 0), ("Kiddie_Ride", 120, 0)],
    "covers": [TUNNEL, RAMPART],
}
LUMBER = TOYROOM | {
    "scenes": [BOXES, SKITTLES, BOOKS, stack("Suitcase", (130, 34), 2, 2), lot(("Trunk", 130, 0, 0), ("Lantern", 40, 45, 0.6), ("Globe", 50, 50, 0.8)), lot(("Old_Tv", 60, 60, 4), ("Boombox", 70, 45, 1.5)), lot(("Cardboard_Box", 60, 0, 0.5), ("Junk_Cardboard3", 55, 0, 0.3), ("Plastic_Dino", 50, 50, 0.5)),
               lot(("Junk_Bottle1", 14, 0, 0.2), ("Junk_Bottle3", 14, 0, 0.2), ("Wine_Bottles", 70, 0, 0.8), ("Junk_Bottle2", 14, 0, 0.2)), *each("Rocking_Chair Trunk Side_Table Drawer_Cabinet Crate_Wood Wine_Barrel Spinning_Wheel Night_Table"), *each("Bird_Cage Typewriter Antique_Vase Suitcase".replace("Typewriter ", ""), 1)],
    "marks": each("Grandfather_Clock Gothic_Cabinet Wardrobe Dresser Bookcase Sofa_Old Old_Bed Armchair Chinese_Screen Music_DrumKit03 Bathtub Knight Mannequin".replace("Knight Mannequin", "Barrel_Stove")) + [("Mannequin", 170, 0), ("Craft_Horse", 0, 0)],
}
WORKSHOP = TOYROOM | {
    "scenes": [CONES, BOXES, stack("Tin_Can", (15, 14), 0.1), stack("Craft_PaintCan_01", (20, 20), 0.6), lot(("Tyres_2", 98, 0, 0), ("Tire", 66, 0, 1.5), ("Wheel_Rim", 46, 0, 1.5)), lot(("Jerrycan", 24, 0, 1.2), ("Jerrycan", 24, 0, 1.2), ("Oil_Can", 34, 0, 0.4), ("Gas_Cylinder", 45, 0, 2)),
               lot(("Toolbox", 46, 0, 1.5), ("Tool_Toolbox", 75, 0, 1.5), ("Work_Light", 35, 0, 0.5)), *each("Tool_Chest Compressor Generator Welding_Cart Gas_Tank Craft_Bin Vice Metal_Bin"), *each("Metal_Barrel Depot_CratePlastic_A_01 Depot_BucketPlastic_C", 2)],
    "marks": each("Drill_Press Craft_MetalTable Craft_Lathe Steel_Shelves Ware_WarehouseShelfSingle Depot_RackSmall_01 Depot_RackTable_01 Tool_StepLadder Metal_Lathe Trolley_Cart Bicycle_Kid Hand_Truck Depot_Barrel04"),
}
PICNIC = TOYROOM | {
    "scenes": [SKITTLES, lot(("Pizza_Box", 80, 5, 0.2), ("Drink_Cup", 14, 0, 0.1), ("Drink_Cup", 14, 0, 0.1)), stack("Junk_Can1", (13, 13), 0.1), lot(("Gnome", 32, 0, 0.8), ("Gnome", 32, 45, 0.8), ("Yard_Planter03", 60, 0, 0)), lot(("Basket", 40, 24, 0.5), ("Apple", 12, 0, 0.1), ("Pear", 14, 0, 0.1), ("Bananas", 26, 0, 0.1)),
               lot(("Yard_WateringCan01", 40, 0, 0.6), ("Rubber_Boots", 90, 40, 0.4), ("Clay_Pot", 34, 0, 0.8), ("Clay_Pot", 34, 0, 0.8)), *each("Hedge_1 Stump Yard_Composter01 Yard_BackyardFirewood01WoodlogCorner Yard_BackyardCampfire03 Shrub Wild_Plant_2 Garden_Chair Yard_Pool04"), *each("Football Beach_Ball Yard_Buoy03 Play_KidsGame28Bucket", 0.3, 40)],
    "marks": each("Yard_Pool05 Yard_GardenShed01 Yard_Sunshade14 Yard_Barbecue01 Yard_DeckChair02 Play_KidsGame08 Play_KidsGame03 Play_KidsGame04 Yard_BackyardTable03 Yard_Jacuzzi01 Yard_Kennel01 Craft_Hornbeam_Tree_05") + [("Slide", 170, 0), ("Playhouse", 190, 0), ("Tree", 420, 0)],
}
FLUO = TOYROOM | {
    "scenes": [SKITTLES, CUBES, lot(("Bowling_Ball", 30, 24, 3), ("Bowling_Ball", 30, 24, 3), ("Skittle", 34, 38, 0.5), ("Skittle", 34, 38, 0.5)), lot(("Popcorn", 24, 30, 0.1), ("Drink_Cup", 14, 0, 0.1), ("Drink_Cup", 14, 0, 0.1), ("Popcorn", 24, 30, 0.1)), stack("Game_Dice", (26, 25), 0.25),
               lot(("Gumball", 50, 110, 0), ("Gumball", 50, 110, 0)), *each("Bar_Chair Office_Stool2 Boombox Tech_Speaker01Woofer Cash_Register", 2), *each("Play_Jukebox01 Play_FoosballTable01 Payphone Music_Cajon01")],
    "marks": each("Play_ArcadeGame01 Play_AirHockey01 Play_PoolTable02 Play_PingPongTable01 Play_ArcadeGame01 Play_Jukebox01 Booth_Seat Gym_EnergyDrinkVendingMachine01 Music_DrumKit07 Cash_Dispenser") + [("Arcade", 180, 0), ("Kiddie_Ride", 140, 0)],
    "covers": [RAMPART | {"side": "Plastic_Black", "roof": "Plastic_Black", "glow": "Neon_Pink", "lamp": "Neon_Pink", "crown": [("Bowling_Ball", 0, 0, 60, 0)]}, RAMPART | {"side": "Plastic_Black", "roof": "Plastic_Black", "glow": "Neon_Green", "lamp": "Neon_Green", "crown": [("Game_Dice", 0, 0.2, 60, 20)]}],
}
SPORT = TOYROOM | {
    "scenes": [SKITTLES, CONES, stack("Gym_MedicineBall01", (31, 31), 1.5), lot(("Gym_KettleBell01", 28, 0, 5), ("Gym_KettleBell01", 28, 0, 5), ("Gym_SportsBagWomen01", 40, 0, 1)), lot(("Gym_ExerciseBall01", 70, 0, 0.5), ("Gym_ExerciseBall01", 70, 0, 0.5)), lot(("Football", 40, 22, 0.4), ("Toy_Ball", 30, 0, 0.2), ("American_Football", 50, 0, 0.3)),
               *each("Gym_WoodenBench01 Gym_PlyoBox01 Gym_PlyoBox02 Gym_FoamBox01 Gym_WoodenBalanceBeamTrail01 Gym_AdjustableBench01 Gym_DumbbellRack01 Gym_Trampoline01 Gym_Rower01"), *each("Gym_BagGym01 Gym_SportsBagMen01 Traffic_Cone", 0.8)],
    "marks": each("Gym_PowerRack01 Gym_Treadmill01 Gym_EllipticalTrainer01 Gym_WoodenMonkeyBars01 Gym_PunchingBag01 Gym_FitnessballStorage01 Gym_BarbellRack01 Gym_MedicineBallsRack01 Play_PingPongTable01 Office_Locker Skate_Wheelchair".replace(" Skate_Wheelchair", "")),
}

SCHOOL = STREET | {
    "scenes": STREET["scenes"][:4] + [SKITTLES, CONES, lot(("School_Desk", 95, 0, 2), ("School_Chair", 65, 0, 1.5), ("School_Bag", 60, 45, 0.6)), lot(("School_Bag", 60, 45, 0.6), ("School_Bag", 60, 42, 0.6), ("Football", 40, 22, 0.4)), lot(("Scooter", 60, 0, 1.5), ("Bicycle_Kid", 100, 62, 2), ("Skateboard", 100, 0, 0.8)),
               line("Yard_Planter03", 4, 70), line("Barricade", 3, 155, 0, 2), *each("Play_KidsGame19 Play_KidsGame08 Bench Picnic_Table Play_KidsGame15 Potted_Tree Chalkboard Hedge_1")],
    "marks": each("Play_KidsGame03 Play_KidsGame04 Play_KidsGame05 Play_KidsGame11 Play_KidsGame33 Play_KidsGame38 Play_KidsGame35 Craft_Hornbeam_Tree_01 Yard_Sunshade14 Yard_PoolGoal01 Craft_Hornbeam_Tree_05") + [("Slide", 190, 0), ("Playhouse", 200, 0), ("Tree", 480, 0)],
}

ROOF = {
    "litter": PAPERS + " Depot_CartonGarbage04 Depot_CartonGarbage03",
    "depth": 700,
    "scenes": [BOXES, lot(("Deck_Chair", 85, 0, 1.5), ("Side_Table", 60, 0, 1.5), ("Deck_Chair", 85, 0, 1.5)), line("Green_Pot10", 3, 100), lot(("Laundry_Rack", 110, 0, 1.5), ("Laundry_Basket", 50, 30, 0.5)), lot(("Bbq", 75, 0, 3), ("Gas_Cylinder", 45, 0, 2), ("Garden_Chair", 70, 0, 1.5)),
               lot(("Junk_Trashbag1", 70, 0, 0.8), ("Junk_Trashbag2", 78, 0, 0.8), ("Junk_Box1", 60, 0, 0.4)), lot(("Crate_Wood_2", 60, 0, 1.5), ("Crate_Plastic_2", 60, 0, 0.8), ("Crate_Blue", 45, 0, 0.8)), stack("Crate_Plastic", (41, 26), 0.6), lot(("Craft_PaintCan_01", 28, 0, 0.5), ("Craft_PaintCan_02", 28, 0, 0.5), ("Craft_PaintCan_03", 28, 0, 0.5)),
               line("Yard_Planter03", 4, 70), lot(("Skateboard", 100, 0, 0.8), ("Boombox", 80, 47, 1)), *each("Aircon_1 Aircon_2 Aircon_4 Roof_Vent_2 Roof_Fan Roof_Turbine Air_Duct_1 Electric_Box Utility_Box_2 Satellite_Dish Sofa_Old Pallet_1 Brick_Pallet Cable_Drum_1 Potted_Tree"), *each("Beach_Ball Metal_Barrel", 1.5, 60)],
    "marks": each("Airduct Pump_Skid Aircon_4 Yard_Sunshade14 Yard_GardenShed02 Yard_Pool05 Yard_Jacuzzi01 Cafe_Table_2 Yard_BackyardSofa13 Generator Airduct_Rect Tool_StepLadder") + [("Water_Tank", 260, 0), ("Water_Tower", 420, 0), ("Satellite_Dish", 200, 0)],
    "covers": [{"long": 700, "side": None, "roof": "Corrugated", "post": "Steel_Dark", "glow": "Neon_Pink", "lamp": "Neon_Pink", "crown": [("Satellite_Dish", 0.2, 0.5, 120, 0), ("Roof_Fan", -0.2, -0.4, 0, 0)]},
               {"long": 800, "side": None, "roof": None, "post": "Planks", "glow": "Glow_Warm", "crown": [("Laundry_Rack", 0.2, 0.3, 0, 0), ("Green_Pot10", -0.3, -0.5, 0, 0)]},
               {"long": 700, "side": "Corrugated_Rust", "roof": "Corrugated_Rust", "post": None, "glow": "Neon_Cyan", "lamp": "Neon_Cyan", "crown": [("Aircon_1", 0, 0.4, 0, 0), ("Roof_Vent_2", 0.2, -0.4, 0, 0)]}],
    "hurdles": [BOXES, stack("Crate_Plastic", (41, 26), 0.6), lot(("Junk_Trashbag1", 70, 0, 0.8), ("Junk_Trashbag2", 78, 0, 0.8))],
}

MUSEUM = {
    "litter": "Litter_3 Mall_Carpet", "apart": 1000,
    "scenes": [line("Rope_Post", 5, 90, 0, 1), BOXES, line("Queue_Barrier", 3, 118, 0, 1.5), lot(("Bust", 40, 0, 1.5), ("Bust", 40, 0, 1.5)), stack("Crate_Wood_2", (56, 46), 1.5, 2), lot(("Wet_Floor", 40, 0, 0.5), ("Big_Cleaner", 30, 0, 0.5)), lot(("Info_Desk_1", 215, 0, 0), ("Office_Chair1", 80, 0, 2)),
               *each("Museum_Bench Museum_BlackBox01 Museum_BlackBox02 Museum_Stand_square Museum_Stand03 Museum_Stand_front Waiting_Chairs Mall_Flowerpot_05 Green_Pot5 Ray_Statue Lion_Head Museum_StairDetail08 Potted_Plant"), *each("Antique_Vase Brass_Vase Clay_Pot Globe", 1.2, 70)],
    "marks": each("Museum_PillarStand01 Museum_Column01 Gothic_Statue Obelisk_2 Museum_Hebe Museum_Philosopher Chinese_Cabinet Info_Desk_2 Whale_Statue Green_Tree4 Gothic_Cabinet") + [("Museum_Banner01", 260, 0), ("Horse_Head", 170, 0), ("Astronaut", 200, 0), ("Moon_Rock", 90, 0), ("Totem", 280, 0), ("Mammoth", 260, 0)],
    "covers": [{"long": 700, "side": "Museum_Blue", "roof": "Museum_Blue", "post": None, "glow": "Glow_Warm", "crown": [("Museum_StairDetail08", 0, 0.6, 0, 0), ("Museum_StairDetail08", 0, -0.6, 0, 0)]},
               {"long": 600, "side": None, "roof": "Sandstone", "post": "Sandstone", "crown": [("Gothic_Statue", 0, 0, 0, 90)]}],
    "hurdles": [stack("Crate_Wood_2", (56, 46), 1, 2), line("Rope_Post", 3, 70, 0, 0.8), BOXES],
}
READING = {
    "apart": 1000,
    "scenes": [stack("Cardboard_Box", (52, 34), 0.8), line("Rope_Post", 4, 90, 0, 1), lot(("Library_Chair", 80, 110, 2), ("Side_Table", 60, 0, 1.5), ("Globe", 60, 60, 0.8)), lot(("Craft_CardboardBox_01", 55, 0, 0.6), ("Craft_CardboardBox_02", 45, 0, 0.6)), *each("Green_Pot5 Waiting_Chairs Trolley_Cart Lab_CopierMFP Potted_Plant Drinks_Fountain Office_Table1"), *each("Office_Stool1 Lab_PaperBox Globe", 1.2, 45)],
    "marks": each("Info_Desk_2 Grandfather_Clock Green_Tree4 Ticket_Machine Museum_Philosopher") + [("Globe", 190, 0)],
    "covers": [{"long": 700, "side": "Books_Old", "roof": "Oak", "post": None, "glow": "Glow_Warm", "crown": [("Globe", 0, 0.3, 110, 0), ("Museum_Philosopher", 0, -0.5, 0, 0)]}, {"long": 600, "side": "Books_New", "roof": "Walnut", "post": None, "glow": "Glow_White", "crown": [("Green_Pot10", 0, 0, 0, 0)]}],
    "hurdles": [stack("Cardboard_Box", (52, 34), 0.5), stack("Lab_PaperBox", (48, 23), 0.6)],
}
SHOP = {
    "litter": PAPERS + " Mall_Carpet",
    "scenes": MALL["scenes"][6:8] + [stack("Junk_Can1", (13, 13), 0.1, 5), stack("Cereal_Box", (12, 60), 0.2, 2), stack("Depot_CratePlastic_A_01", (64, 45), 0.8, 2), *each("Wet_Floor Shopping_Cart Popcorn", 0.8), *each("Trolley_Cart Till Mall_Showcase_01".replace(" Mall_Showcase_01", ""))],
    "marks": each("Cash_Dispenser Ticket_Machine Mall_Kiosk Coffee_Cart Green_Tree4"),
    "covers": [{"long": 700, "side": "Shelf_Cereal", "roof": "Plastic_Yellow", "post": None, "glow": "Glow_White", "crown": [("Bananas", 0, 0, 120, 0)]}, {"long": 700, "side": "Shelf_Drinks", "roof": "Plastic_Red", "post": None, "glow": "Glow_White", "crown": [("Drink_Cup", 0, 0.3, 160, 0), ("Burger", 0, -0.4, 110, 0)]}],
    "hurdles": [stack("Junk_Milk", (11, 28), 0.2, 4), BOXES, stack("Toilet_Roll", (24, 32), 0.15, 4)],
}
DEPOT = {
    "litter": PAPERS + " Depot_CartonGarbage04 Depot_CartonGarbage02 Depot_Newspaper01",
    "scenes": SITE["scenes"][:3] + [BOXES, stack("Depot_CardBoxB_01", (52, 50), 0.6), stack("Depot_CratePlastic_A_01", (64, 45), 0.8, 2), stack("Pallet_1", (122, 15), 0, 2), *each("Depot_Box01 Depot_Box02 Depot_Box03 Depot_RackTable_01 Depot_Pallet01 Depot_PushcartA_01 Hand_Truck Depot_ElectricBox Depot_RackPile_05 Storage_Cart Cable_Drum_2"), *each("Depot_BarelPlastic_A_01 Depot_BarelPlastic_C_01 Depot_Barrel01", 2)],
    "marks": each("Forklift Depot_Rack_01 Depot_Rack_02 Ware_WarehouseShelfSingle Rack_1 Depot_Rackshield_01 Ware_ManualForklift Depot_Box03 Hydraulic_Press"),
    "covers": SITE["covers"], "hurdles": SITE["hurdles"],
}
