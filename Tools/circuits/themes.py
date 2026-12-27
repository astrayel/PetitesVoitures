"""Scènes, repères, passages et obstacles propres à chaque lieu ; voir dress.py. Seul : (objet, hauteur, masse) ; à plusieurs : [(objet, u, v, z, hauteur, lacet, masse), …], cotes avant agrandissement."""


def stack(name, size, mass, rows=3, gap=2):
    """Pyramide d'objets identiques : `size` = (largeur, hauteur) de l'un d'eux."""
    wide, high = size
    return [(name, (i - (rows - level - 1) / 2) * (wide + gap), 0, level * high, high, 0, mass) for level in range(rows) for i in range(rows - level)]


def line(name, count, apart, high=0, mass=0.0, yaw=0):
    return [(name, (i - (count - 1) / 2) * apart, 0, 0, high, yaw, mass) for i in range(count)]


CONES, DRUMS = line("Traffic_Cone", 4, 60, 48, 0.7), line("Metal_Barrel", 3, 62, 88, 4)
BOXES = stack("Cardboard_Box", (52, 34), 0.5)

SITE = {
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
    "marks": [("Town_Bus_Stop", 0, 0), ("Town_Hoarding_07", 0, 0), ("Kiosk", 0, 0), ("Trash_Skip", 0, 0), ("Rubble_Skip", 0, 0), ("Covered_Car", 0, 0), ("Yard_GardenShed02", 0, 0), ("Yard_Sunshade15", 0, 0), ("Town_Tree_1", 0, 0), ("Town_Tree_3", 0, 0), ("Town_Tree_4", 0, 0),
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
    "scenes": [
        [("Mall_Bench_04", 0, 0, 0, 0, 0, 0), ("Mall_Trash_Can_01", 115, 0, 0, 0, 0, 1.5)], [("Mall_Bench_01", 0, 0, 0, 0, 0, 0), ("Green_Pot10", 150, 0, 0, 0, 0, 0), ("Green_Pot10", -150, 0, 0, 0, 0, 0)],
        ("Mall_Flowerpot_08", 0, 0), ("Mall_Flowerpot_09", 0, 0), ("Mall_Plant_01", 0, 0), ("Mall_Potted_Plant", 0, 0), GIFTS, BOXES, line("Rope_Post", 5, 90, 0, 1),
        line("Queue_Barrier", 3, 118, 0, 1.5), [("Arcade", 0, 0, 0, 170, 0, 0), ("Gumball", 130, 0, 0, 110, 0, 0), ("Kiddie_Ride", 220, 0, 0, 120, 0, 0)],
        [("Shop_Mannequin_01", 0, 0, 0, 0, 0, 0), ("Shop_Mannequin_03", 90, 10, 0, 0, 20, 0), ("Shop_Mannequin_05", 175, 0, 0, 0, -15, 0)],
        [("Shopping_Cart", 0, 0, 0, 0, 0, 3), ("Shopping_Cart", 0, 60, 0, 0, 0, 3), ("Shopping_Cart", 90, 10, 0, 0, 40, 3)],
        [("Shop_Merged_RackBoot01", 0, 0, 0, 0, 0, 0), ("Shop_Ottoman_01", 170, 0, 0, 0, 0, 0)], [("Shop_Merged_Clothes04", 0, 0, 0, 0, 0, 0), ("Shop_Merged_Clothes05", 170, 0, 0, 0, 0, 0)],
        [("Office_Table1", 0, 0, 0, 0, 0, 0), ("Office_Stool1", 75, 0, 0, 0, 0, 1.5), ("Office_Stool1", -75, 0, 0, 0, 0, 1.5), ("Drink_Cup", 0, 0, 78, 0, 0, 0.1)],
        [("Teddy_Bear", 0, 0, 0, 90, 0, 0.8), ("Toy_Ball", 60, 0, 0, 0, 0, 0.2), ("Teddy_Bear", 120, 10, 0, 60, 25, 0.5)], [("Wet_Floor", 0, 0, 0, 0, 0, 0.6), ("Big_Cleaner", 60, 0, 0, 0, 0, 0.8)],
        ("Trolley_Cart", 0, 0), ("Coffee_Cart", 0, 0), ("Waiting_Chairs", 0, 0), ("Popcorn", 60, 0.4), ("Info_Desk_1", 0, 0), [("Lounge_Chair", 0, 0, 0, 0, 0, 0), ("Round_Table", 150, 0, 0, 50, 0, 0), ("Lounge_Chair", 300, 0, 0, 0, 0, 0)],
    ],
    "marks": [("Mall_Fountain_01", 0, 0), ("Potted_Tree", 330, 0), ("Green_Tree4", 320, 0), ("Info_Desk_2", 0, 0), ("Cafe_Table_2", 0, 0), ("Mall_Kiosk", 250, 0), ("Museum_Banner01", 260, 0), ("Cash_Dispenser", 0, 0), ("Ticket_Machine", 0, 0), ("Whale_Statue", 240, 0),
              [("Parked_Sports", 0, 0, 14, 0, 60, 0), ("Rope_Post", 250, -60, 0, 0, 0, 0), ("Rope_Post", -250, -60, 0, 0, 0, 0)], [("Toy_Castle", 0, 0, 0, 260, 0, 0), ("Teddy_Bear", 190, 0, 0, 200, 0, 0)],
              [("Mall_Kiosk", 0, 0, 0, 220, 0, 0), ("Bar_Chair", 150, 0, 0, 0, 0, 2), ("Bar_Chair", -150, 0, 0, 0, 0, 2)]],
    "covers": [
        {"long": 700, "side": None, "roof": "Plastic_White", "post": "Chrome", "glow": "Neon_Pink", "lamp": "Neon_Pink", "crown": [("Teddy_Bear", 0, 0, 220, 0), ("Gift_Box", 0.1, 0.5, 120, 20), ("Gift_Box", -0.1, -0.5, 140, 0)]},
        {"long": 900, "side": "Shop_Clothes", "roof": "Walnut", "post": None, "glow": "Glow_Warm", "crown": [("Green_Planter10", 0.3, 0.6, 0, 0), ("Green_Planter10", -0.3, -0.6, 0, 0)]},
        {"long": 600, "side": None, "roof": "Glass_Dark", "post": "Brass", "glow": "Neon_Cyan", "lamp": "Neon_Cyan", "crown": [("Dinosaur", 0, 0, 200, 90)]},
    ],
    "hurdles": [BOXES, GIFTS, line("Rope_Post", 3, 70, 0, 0.8), [("Wet_Floor", 0, 0, 0, 0, 0, 0.6), ("Wet_Floor", 60, 0, 0, 0, 0, 0.6)]],
}
