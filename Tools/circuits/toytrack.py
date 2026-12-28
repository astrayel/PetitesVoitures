"""Pistes de jouets : ruban de plastique à rebords, loopings, virages relevés, sauts. Posées dans des lieux différents."""
import math
import random

import numpy as np

import mesh
import themes
from kit import SIZES, Circuit

WIDTH = 84.0


def layout(*moves):
    """Tracé tortue : ("s", longueur[, montée]) droite, ("t", angle, rayon[, montée]) virage (+ : droite), ("o", rayon, décalage) looping, ("j", longueur, creux) saut. Une plaque d'accélération précède looping et saut."""
    here, heading = np.zeros(3), 0.0
    pieces, points, ups, bank, boosts = [], [here.copy()], [mesh.UP], [0.0], []

    def put(point, up=mesh.UP, tilt=0.0):
        points.append(np.array(point, float))
        ups.append(up)
        bank.append(tilt)

    def flush():
        nonlocal points, ups, bank
        if len(points) > 1:
            pieces.append((np.array(points), np.array(ups), np.array(bank)))
        points, ups, bank = [here.copy()], [mesh.UP], [0.0]

    for kind, *args in moves:
        ahead = np.array([math.cos(math.radians(heading)), math.sin(math.radians(heading)), 0])
        if kind in "oj":
            boosts.append((here - ahead * 140, heading))
        if kind == "s":
            length, rise = args[0], args[1] if len(args) > 1 else 0
            start, steps = here.copy(), max(2, round(length / 20))
            for i in range(1, steps + 1):
                t = i / steps
                put(start + ahead * length * t + mesh.UP * rise * t * t * (3 - 2 * t))
            here = points[-1].copy()
        elif kind == "t":
            angle, radius, rise = args[0], args[1], args[2] if len(args) > 2 else 0
            side = np.cross(mesh.UP, ahead) * math.copysign(1, angle)
            start, steps = here.copy(), max(3, round(abs(angle) / 3))
            tilt = min(24.0, 2400 / radius) * math.copysign(1, angle)
            for i in range(1, steps + 1):
                t = i / steps
                a = math.radians(abs(angle)) * t
                # Dévers étalé sur tout le virage : pris trop vite, le bord extérieur devient un mur.
                ease = math.sin(math.pi * t)
                put(start + ahead * radius * math.sin(a) + side * radius * (1 - math.cos(a)) + mesh.UP * (rise * t + abs(math.sin(math.radians(tilt * ease))) * WIDTH / 2), tilt=tilt * ease)
            here, heading = points[-1].copy(), heading + angle
        elif kind == "o":
            radius, shift = args
            side = np.cross(mesh.UP, ahead)
            # En goutte : rayon double en bas, où l'on arrive vite. Un cercle y écrase la suspension et arrête la voiture.
            turns = np.linspace(0, math.tau, 97)
            middle = (turns[1:] + turns[:-1]) / 2
            arcs = radius * (1.2 + 1.2 * np.cos(middle / 2) ** 6) * math.tau / 96
            for a, x, z in zip(turns[1:], np.cumsum(arcs * np.cos(middle)), np.cumsum(arcs * np.sin(middle))):
                put(here + ahead * x + mesh.UP * z + side * shift * (a - math.sin(a)) / math.tau, mesh.UP * math.cos(a) - ahead * math.sin(a))
            here = points[-1].copy()
        elif kind == "j":
            length, drop = args
            flush()
            here = here + ahead * length - mesh.UP * drop
            points = [here.copy()]
    flush()
    return pieces, here, heading % 360, boosts


def finger(depth, width=60, radius=180):
    """Épingle vers l'extérieur d'une boucle qui tourne à droite : avance de 4 rayons + width, allonge de deux fois depth."""
    return [("t", -90, radius), ("s", depth), ("t", 90, radius), ("s", width), ("t", 90, radius), ("s", depth), ("t", -90, radius)]


def solve(moves):
    """Règle les deux droites de longueur None, et la montée de la dernière, pour que la piste se referme."""
    free = [i for i, move in enumerate(moves) if move[0] == "s" and move[1] is None]
    fill = lambda x, y, rise=0: [("s", {free[0]: x, free[1]: y}[i], *(move[2:] if i == free[0] else (rise,))) if i in free else move for i, move in enumerate(moves)]
    end = lambda x, y, rise=0: layout(*fill(x, y, rise))[1]
    base = end(100, 100)
    slope = np.stack([(end(200, 100) - base)[:2], (end(100, 200) - base)[:2]], 1) / 100
    x, y = 100 - np.linalg.solve(slope, base[:2])
    if min(x, y) < 60:
        print(f"   droites trop courtes : {x:.0f}, {y:.0f}")
    return fill(x, y, -end(x, y)[2])


def build(c, moves, origin=(0, 0, 3), yaw=0.0, colors=("Plastic_Orange",), rim="Plastic_Orange", floor=0.0, posts="Plastic_Blue", every=160.0):
    """Pose la piste : ruban, rebords, piliers, et trajectoire en son milieu."""
    turn = math.radians(yaw)
    spin = np.array([[math.cos(turn), math.sin(turn), 0], [-math.sin(turn), math.cos(turn), 0], [0, 0, 1]])
    moves = solve(moves)
    pieces, here, heading, boosts = layout(*moves)
    gap = np.linalg.norm(here[:2])
    if gap > 30 or min(heading, 360 - heading) > 1:
        print("   piste non refermée :", [round(float(v)) for v in here], heading)
    for at, course in boosts:
        x, y, z = at @ spin + np.array(origin, float)
        c.boost(x, y, z + 0.2, course + yaw)
    path = []
    for i, (points, ups, bank) in enumerate(pieces):
        points, ups = points @ spin + np.array(origin, float), ups @ spin
        c.ribbon(f"track{i}", points, WIDTH, colors[i % len(colors)], thickness=2.4, rim=8.0, rim_width=1.6, bank=bank, ups=ups, rim_material=rim)
        path += [tuple(p + u * 4) for p, u in zip(points[::3], ups[::3])]
        walked = 0.0
        for a, b, up, tilt in zip(points, points[1:], ups, bank):
            walked += np.linalg.norm(b - a)
            if walked > every and up[2] > 0.95:
                walked = 0.0
                drop = abs(math.sin(math.radians(tilt))) * WIDTH / 2
                c.add("Cylinder", (a[0], a[1], floor), (6, 6, max(0.5, a[2] - floor - 2 - drop)), posts)
                c.add("Cylinder", (a[0], a[1], floor), (26, 26, 1.5), posts)
    if np.linalg.norm(np.array(path[0]) - path[-1]) < 45:
        path.pop()
    # Ligne de départ au milieu de la première droite : la grille tient derrière, l'élan devant.
    lead = next(i for i, p in enumerate(path) if np.linalg.norm(np.array(p) - path[0]) > moves[0][1] * 0.45)
    path = path[lead:] + path[:lead]
    c.route(*path)
    # Le ruban prend le relief sur ses piliers ; la pièce, meublée ensuite, reste plane.
    c.relief(slope=0.14, high=170, wave=2400, seed=len(path), only_track=True)
    for piece in c.data["pieces"]:
        piece["track"] = True
    path = np.array(path)
    return path[:, :2].min(0), path[:, :2].max(0)


def toys(c, low, high, seed, kinds, count=26, margin=170, outside=False):
    """Jouets semés à l'écart de la piste ; les légers se renversent. outside : seulement autour du rectangle."""
    pick = random.Random(seed)
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], 30.0)
    placed = [(np.array(at), max(hx, hy)) for at, hx, hy, _, _, high, *_ in c.boxes() if high > 6 and max(hx, hy) < 300]
    count += len(placed)
    for n in range(6000):
        if len(placed) == count:
            break
        prop, height, mass = kinds[(len(placed) + n // 100) % len(kinds)]
        wide, deep, tall = SIZES[prop]
        reach = math.hypot(wide, deep) / 2 * (height / tall if height else 1)
        at = np.array([pick.uniform(low[0] - margin, high[0] + margin), pick.uniform(low[1] - margin, high[1] + margin)])
        if outside and (at + reach > low).all() and (at - reach < high).all():
            continue
        if np.linalg.norm(path[:, :2] - at, axis=1).min() > 62 + reach and all(np.linalg.norm(at - other) > 30 + reach + size for other, size in placed):
            placed.append((at, reach))
            c.add(prop, (*at, 0), height, yaw=pick.randrange(360), mass=mass)


TOYS = [("Toy_Castle", 60, 0), ("Plastic_Dino", 45, 0.7), ("Toy_Robot", 34, 0.6), ("Wooden_Block", 14, 0.2), ("Beach_Ball", 40, 0.2), ("Plastic_Dino", 26, 0.4), ("Toy_Crane", 70, 0),
        ("Rubber_Duck", 16, 0.1), ("Skittle", 26, 0.4), ("Game_Dice", 15, 0.2), ("Toy_Ball", 22, 0.15), ("Tin_Bus", 18, 0.5),
        ("Craft_Horse", 0, 0), ("Craft_Train_01", 0, 0.4), ("Craft_DollHouse", 0, 2), ("Craft_Plane_Toy_02", 0, 0.2), ("Craft_SmallShip", 0, 0.3), ("Craft_Duck_Toy", 0, 0.3), ("Play_KidsGame21", 0, 0), ("Play_Toy11", 0, 0.8), ("Play_Toy27", 0, 4), ("Play_KidsGame22Cube", 0, 0),
        ("Play_Toy09", 0, 0.5), ("Play_Toy06", 0, 0), ("Play_Toy19", 0, 0.3), ("Play_Toy22", 0, 0.4), ("Play_KidsGame23", 0, 0)]


def bedroom():
    c = Circuit("Loopings au salon de jeux", laps=3, sun=(-30, 70), sun_lux=9000, max_offset=120)
    low, high = build(c, [("s", None), ("o", 60, 98), ("s", 240), ("t", 90, 210), ("s", None), ("t", 90, 200), ("s", 260, 45), ("t", -90, 170, 20), ("t", 90, 170, -20), ("s", 380, -45), ("t", 90, 230), ("s", 200), *finger(620), ("s", 200), *finger(620), ("s", 200), ("t", 90, 210)],
                      colors=("Plastic_Orange",), posts="Plastic_Blue")
    x0, y0, x1, y1 = low[0] - 260, low[1] - 260, high[0] + 260, high[1] + 260
    bays = [(at, 200, 80, 225) for at in np.arange(300, x1 - x0 - 150, 420)]
    c.room(x0, y0, x1, y1, 270, "Plaster_Blue", "Plank_Floor", openings={"S": bays, "N": bays[:2]})
    c.panel(x1 - 8, (y0 + y1) / 2, 90, 200, 130, "Poster_Race", yaw=180, frame="Painted_White")
    c.panel(x0 + 8, (y0 + y1) / 2, 90, 200, 130, "Poster_Space", yaw=0, frame="Painted_White")
    middle = (low + high) / 2
    c.add("Box", (*middle, 0), (420, 300, 0.8), "Rug_City", solid=False)
    c.add("Kids_Bed", (x1 - 120, y1 - 70, 0), 75, yaw=-90)
    c.add("Doll_House", (x0 + 70, y1 - 60, 0), 110, yaw=-60)
    c.add("Toy_Chest", (x0 + 60, y0 + 160, 0), 55)
    for i in range(3):
        c.shelf("Home_Library03", x0 + 400 + i * 160, y1 - 20, yaw=-90, goods=["Craft_Duck_Toy", "Craft_Doll_01", "Craft_Plane_Toy_01", "Home_Toy19", *(f"Home_BookGroup0{k}" for k in range(2, 9))], seed=i, spare=0.2)
    toys(c, low, high, 5, TOYS, 34)
    c.lights(x0, y0, x1, y1, 270, 3, 2, lumens=5000, kelvin=3000, tube=(50, 50), radius=900)
    c.dress(themes.TOYROOM, 71)
    c.save("toy_bedroom")


def attic():
    c = Circuit("Le grenier", laps=3, sun=(-22, 80), sun_lux=9000, max_offset=120, fog=0.03)
    low, high = build(c, [("s", None), ("t", 90, 220), ("s", 220, 60), ("t", 90, 200, 30), ("s", 800, -40), ("t", -180, 170, -20), ("s", 800, -20), ("o", 58, -98), ("s", 260), ("t", 90, 220), ("s", None),
                          ("t", 90, 220), ("s", 860), ("t", 90, 220), ("s", 200), *finger(900), ("s", 200), *finger(600), ("s", 200), ("t", 90, 220)], colors=("Plastic_Red",), rim="Plastic_Yellow", posts="Planks")
    x0, y0, x1, y1 = low[0] - 240, low[1] - 240, high[0] + 240, high[1] + 240
    eave = 130  # la piste monte jusqu'à l'aplomb des rampants
    c.floor(x0, y0, x1, y1, "Planks", 6)
    for x in (x0, x1):
        c.wall((x, y0), (x, y1), "Brick_Red", [((y1 - y0) / 2, 170, 90, 230)], height=eave + 480, skirting="Planks")
    slope, rise = (y1 - y0) / 2, 480
    angle = math.degrees(math.atan2(rise, slope))
    long = math.hypot(rise, slope) + 60
    for side, y in ((1, y0), (-1, y1)):
        c.box(x0, min(y, y + side * 8), x1, max(y, y + side * 8), 0, eave, "Planks")
        c.add("Box", ((x0 + x1) / 2, y + side * slope / 2, eave + rise / 2 - 6), (x1 - x0 + 40, long, 10), "Planks", roll=-side * angle)
        for x in np.arange(x0 + 60, x1, 240):
            c.add("Box", (x, y + side * slope / 2, eave + rise / 2 - 24), (14, long, 16), "Oak", roll=-side * angle)
    for x in np.arange(x0 + 180, x1, 480):
        c.box(x - 8, y0 + 60, x + 8, y1 - 60, eave + 260, eave + 278, "Oak")
    old = [("Suitcase", 38, 3), ("Trunk", 45, 0), ("Cardboard_Box", 42, 1), ("Old_Tv", 48, 6), ("Rocking_Chair", 100, 0), ("Lantern", 34, 0.8), ("Plastic_Dino", 40, 0.6), ("Globe", 42, 1), ("Spinning_Wheel", 100, 0),
           ("Cardboard_Box", 34, 0.8), ("Mannequin", 170, 0), ("Doll_House", 90, 0), ("Cassette", 14, 0.5), ("Treasure", 50, 0)]
    toys(c, low, high, 8, old, 30, margin=150)
    for x in np.linspace(x0 + 250, x1 - 250, 3):
        c.add("Hanging_Lamp", (x, (y0 + y1) / 2, eave + 290), 60, solid=False)
        c.lamp(x, (y0 + y1) / 2, eave + 280, 4500, 2600, 1000)
    c.dress(themes.LUMBER, 72)
    c.save("toy_attic")


def workshop():
    c = Circuit("Le garage", laps=3, sun=(-25, 85), sun_lux=9000, max_offset=120, ambience="amb_site")
    low, high = build(c, [("s", 500), *finger(600), ("s", 200), *finger(600), ("s", 500), ("t", 180, 210), ("s", 250), ("t", -90, 160), ("s", 200, 50), ("t", 90, 160, 20), ("s", 160, 10), ("j", 110, 34), ("s", None, -46), ("t", 90, 220), ("s", None), ("t", 90, 220)],
                      colors=("Plastic_Blue",), rim="Plastic_Yellow", posts="Steel_Dark")
    x0, y0, x1, y1 = low[0] - 280, low[1] - 330, high[0] + 280, high[1] + 280
    c.room(x0, y0, x1, y1, 330, "Block_Wall", "Hangar_Floor", ceiling="Corrugated", openings={"E": [((y1 - y0) / 2, 500, 0, 270)], "S": [(300, 160, 110, 220), (900, 160, 110, 220)]}, skirting="Steel_Dark")
    c.box(x1 + 12, y0, x1 + 1500, y1, -10, 0, "Pavers")
    c.add("Covered_Car", (x0 + 900, y0 + 130, 0), 150, yaw=0)
    c.add("Car_Hatch", (x1 + 700, (y0 + y1) / 2 + 100, 0), 148, yaw=20)
    c.box(x0 + 20, y1 - 80, x0 + 720, y1 - 14, 84, 90, "Oak")
    for x in (x0 + 30, x0 + 360, x0 + 710):
        c.box(x - 5, y1 - 78, x + 5, y1 - 16, 0, 84, "Steel_Dark")
    for i, (prop, size) in enumerate((("Vice", 26), ("Drill", 24), ("Toolbox", 26), ("Oil_Can", 20), ("Drill_Press", 80), ("Spray_Cans", 20))):
        c.add(prop, (x0 + 90 + i * 110, y1 - 48, 90), size, yaw=-90 + i * 17)
    for i in range(3):
        c.shelf("Home_Shelves02", x1 - 400 - i * 130, y1 - 45, yaw=-90, goods=["Craft_PaintCan_01", "Craft_PaintCan_02", "Craft_PaintCan_03", "Craft_CardboardBox_01", "Depot_BucketPlastic_B", "Store_Bleach1"], seed=i, spare=0.25)
    c.add("Craft_ToolBoard", (x0 + 560, y1 - 10, 120), yaw=-90, solid=False)
    c.panel(x0 + 400, y1 - 8, 130, 160, 110, "Poster_Race", yaw=-90, frame="Steel_Dark")
    parts = [("Tire", 22, 2.5), ("Tool_Chest", 90, 0), ("Metal_Barrel", 88, 0), ("Jerrycan", 40, 1.5), ("Cardboard_Box", 40, 1), ("Traffic_Cone", 45, 0.7), ("Generator", 60, 0), ("Oil_Can", 20, 0.4), ("Bicycle_Kid", 60, 3),
             ("Gas_Tank", 45, 0), ("Craft_Drill", 0, 0), ("Craft_Ladder", 0, 4), ("Skateboard", 13, 1.2), ("Welding_Cart", 110, 0), ("Wheel_Rim", 20, 2)]
    toys(c, low, high, 13, parts, 28)
    c.lights(x0, y0, x1, y1, 330, 3, 2, lumens=8000, kelvin=5000, tube=(130, 16), radius=1100)
    c.dress(themes.WORKSHOP, 73)
    c.save("toy_garage")


def garden():
    c = Circuit("Pique-nique", laps=3, sun=(-42, 40), sun_lux=70000, max_offset=120, ambience="amb_play")
    low, high = build(c, [("s", None), ("o", 62, 100), ("s", 300), ("t", 90, 260), ("s", 1400, 80), ("t", 90, 230, 20), ("s", 260), ("j", 130, 26), ("s", 260, -34), ("t", -90, 200), ("t", 180, 200, -20), ("s", 300, -10),
                          ("t", -90, 200), ("s", 260), ("t", 90, 230), ("s", 200), *finger(700, 200), ("s", None), ("t", 90, 230)], colors=("Plastic_Green",), rim="Plastic_Yellow", posts="Plastic_Red")
    x0, y0, x1, y1 = low[0] - 420, low[1] - 420, high[0] + 420, high[1] + 420
    c.box(x0 - 3000, y0 - 3000, x1 + 3000, y1 + 3000, -20, 0, "Grass")
    c.hedge(x0, y0, x1, y1)
    c.add("Picnic_Table", ((x0 + x1) / 2, (y0 + y1) / 2, 0), 78, yaw=20)
    c.add("Playhouse", (x1 - 200, y1 - 200, 0), 190, yaw=200)
    c.add("Slide", (x0 + 220, y1 - 220, 0), 170, yaw=-40)
    things = [("Play_KidsGame08", 0, 0), ("Play_KidsGame03", 312, 0), ("Play_KidsGame24", 0, 3), ("Play_KidsGame27", 0, 2), ("Football", 22, 0.4), ("Deck_Chair", 85, 0), ("Watering_Can", 34, 0.7), ("Gnome", 36, 1.2), ("Bbq", 100, 0), ("Beach_Ball", 42, 0.2), ("Clay_Pot", 26, 0.9), ("Garden_Chair", 82, 2), ("Bicycle_Kid", 62, 3), ("Shrub", 70, 0),
              ("Pizza_Box", 5, 0.2), ("Rubber_Boots", 32, 0.5), ("Skittle", 26, 0.4), ("Popcorn", 22, 0.1)]
    toys(c, low, high, 21, things, 34, margin=280)
    c.forest(x0 - 250, y0 - 250, x1 + 250, y1 + 250, 18, 3)
    c.dress(themes.PICNIC, 74)
    c.save("toy_garden")


def neon():
    c = Circuit("Nuit fluo", laps=3, sun=(-30, 70), sun_lux=0.01, max_offset=120, night=0.25, exposure=-1.2)
    low, high = build(c, [("s", 900), ("s", None), ("t", 90, 230), ("s", 1560, 90), ("t", 90, 210, 40), ("s", 900, -20), ("o", 58, 98), ("s", 320), ("t", 90, 200, -30), ("t", -90, 200, -30), ("s", 320, -40),
                          ("t", 90, 200), ("s", 200), *finger(700), ("s", None), ("t", 90, 230)], colors=("Plastic_Black",), rim="Neon_Cyan", posts="Neon_Pink")
    x0, y0, x1, y1 = low[0] - 260, low[1] - 260, high[0] + 260, high[1] + 260
    c.room(x0, y0, x1, y1, 420, "Museum_Blue", "Plastic_Black", ceiling="Plastic_Black", skirting="Neon_Pink")
    for i, sign in enumerate(("Sign_Race", "Sign_Dragon", "Sign_Fish", "Sign_Noodle", "Sign_Tea")):
        x = x0 + (x1 - x0) * (i + 0.5) / 5
        c.panel(x, y1 - 8, 130, 200, 200, sign, yaw=-90)
        c.panel(x, y0 + 8, 130, 200, 200, sign, yaw=90)
        c.lamp(x, y1 - 90, 230, 1800, 4000, 700, ("Neon_Pink", "Neon_Cyan")[i % 2])
        c.lamp(x, y0 + 90, 230, 1800, 4000, 700, ("Neon_Cyan", "Neon_Pink")[i % 2])
    for i, (x, y) in enumerate(((x0 + 130, y0 + 130), (x1 - 130, y0 + 130), (x0 + 130, y1 - 130), (x1 - 130, y1 - 130))):
        c.add("Arcade", (x, y, 0), 170, yaw=45 + 90 * (0, 1, 3, 2)[i])
        c.panel(x0 + 8 if i % 2 else x1 - 8, y0 + (y1 - y0) * (i + 1) / 5, 100, 160, 160, "Fair_Lights", yaw=0 if i % 2 else 180)
    toys(c, low, high, 34, [("Play_ArcadeGame01", 180, 0), ("Play_Jukebox01", 140, 0), ("Play_AirHockey01", 74, 0), ("Gumball", 110, 0), ("Bowling_Ball", 22, 3), ("Play_PoolTable02", 80, 0), ("Skittle", 38, 0.7), ("Popcorn", 24, 0.1), ("Kiddie_Ride", 130, 0), ("Beach_Ball", 40, 0.2), ("Game_Dice", 22, 0.2)], 24)
    c.dress(themes.FLUO, 75)
    c.save("toy_neon")


def gym():
    c = Circuit("Le gymnase", laps=3, sun=(-32, 70), sun_lux=9000, max_offset=120, ambience="amb_hall")
    low, high = build(c, [("s", 1000), ("o", 66, 100), ("s", None), ("t", 90, 320), ("s", 1900, 160), ("t", 90, 300, 40), ("s", 420), ("j", 150, 40), ("s", 800, -60),
                          ("t", -90, 340, -40), ("t", 180, 240, -40), ("s", 460), ("o", 66, 100), ("s", 300), ("t", -90, 260), ("s", 300), ("t", 90, 300), ("s", 200), *finger(700, 200), ("s", None), ("t", 90, 300)], colors=("Plastic_Yellow", "Plastic_Orange"), rim="Plastic_Purple", posts="Plastic_White")
    x0, y0, x1, y1 = low[0] - 420, low[1] - 420, high[0] + 420, high[1] + 420
    c.room(x0, y0, x1, y1, 900, "Block_Wall", "Oak_Floor", ceiling="Corrugated", openings={"S": [(at, 340, 380, 720) for at in np.arange(300, x1 - x0 - 200, 460)]})
    for x in (x0 + 90, x1 - 90):
        yaw, y = (0 if x < 0 else 180), (y0 + y1) / 2
        c.box(x - 10, y - 10, x + 10, y + 10, 0, 330, "Steel_Dark")
        c.add("Box", (x + (14 if x < 0 else -14), y, 290), (4, 180, 105), "Plastic_White")
    for x in np.arange(x0 + 200, x1 - 200, 300):
        c.box(x, y1 - 160, x + 240, y1 - 110, 40, 44, "Oak")
        c.box(x, y1 - 100, x + 240, y1 - 50, 80, 84, "Oak")
        for dx in (10, 230):
            c.box(x + dx - 4, y1 - 160, x + dx + 4, y1 - 50, 0, 40, "Steel_Dark")
    c.box((x0 + x1) / 2 - 5, y0 + 40, (x0 + x1) / 2 + 5, y1 - 180, 0, 0.3, "Road_Line")
    toys(c, low, high, 55, [("Football", 22, 0.4), ("Skittle", 38, 0.8), ("Beach_Ball", 60, 0.3), ("Traffic_Cone", 45, 0.7), ("Gym_WoodenBench01", 44, 0), ("Gym_PlyoBox01", 60, 0), ("Gym_ExerciseBall01", 64, 0.8), ("Gym_Trampoline01", 105, 0), ("Gym_DumbbellRack01", 82, 0), ("Gym_MedicineBall01", 30, 3), ("Gym_PunchingBag01", 233, 0), ("Gym_FitnessballStorage01", 195, 0),
                              ("Gym_Treadmill01", 162, 0), ("Gym_KettleBell01", 28, 6), ("Gym_SportsBagMen01", 34, 2), ("Gym_FoamBox01", 62, 0), ("Baseball_Bat", 7, 0.8), ("Toy_Ball", 24, 0.3)], 42, margin=300)
    c.lights(x0, y0, x1, y1, 900, 4, 3, lumens=30000, kelvin=5000, tube=(120, 120), radius=1900, every=2)
    c.dress(themes.SPORT, 76)
    c.save("toy_gym")


if __name__ == "__main__":
    for scene in (bedroom, attic, workshop, garden, neon, gym):
        scene()
