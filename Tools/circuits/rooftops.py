"""Toits de New York, Hong Kong et Kuala Lumpur : passerelles d'un immeuble à l'autre au-dessus de la rue."""
import math
import random

import numpy as np

import mesh
import themes
from kit import Circuit, rounded
from suburb import scatter

CITIES = {
    "ny": dict(walls=["Facade_NY_Brick", "Facade_NY_Office", "Facade_NY_Brick"], roofs=["Roof_Felt", "Gravel", "Concrete"], far=["Facade_NY_Office", "Facade_Glass", "Facade_NY_Brick"], ledge="Brick_Brown",
               clad=[dict(middle=["B4_Facade_A"], crown="B4_TopFloor_A", corner="B4_Facade_Corner"), dict(middle=["B1_Facade_A", "B1_Facade_C"], corner="B1_Corner_B"), dict(middle=["B3_Facade_C", "B3_Facade_B_Middle"], corner="B3_Facade_B_Corner")],
               props=[("Water_Tower", 560, 0), ("Roof_Fan", 130, 0), ("Roof_Turbine", 90, 0), ("Aircon", 80, 0), ("Satellite_Dish", 150, 0), ("Pigeon", 26, 0.3), ("Deck_Chair", 85, 0), ("Crate_Wood", 50, 3), ("Bbq", 100, 0), ("Trash_Bag", 48, 1), ("Garden_Chair", 82, 2)]),
    "hk": dict(walls=["Facade_HK", "Facade_HK", "Render_Pink", "Render_Green"], roofs=["Concrete", "Roof_Green", "Tiles_Blue", "Concrete"], far=["Facade_HK", "Facade_Glass", "Facade_HK"], ledge="Render_Green",
               clad=[dict(middle=["B2_Balcony_A", "B2_Facade_B"]), dict(middle=["B2_Facade_A", "B2_Balcony_B"]), dict(middle=["B5_Facade_A"])],
               props=[("Aircon", 80, 0), ("Laundry_Rack", 110, 2), ("Bird_Cage", 48, 0.6), ("Satellite_Dish", 140, 0), ("Clay_Pot", 30, 0.8), ("Lucky_Cat", 40, 1), ("Food_Stall", 220, 0), ("Gas_Tank", 60, 0), ("Crate_Plastic", 30, 1), ("Stool", 46, 1.5), ("Cat", 34, 0), ("Potted_Plant", 100, 0), ("Tea_Set", 22, 0.5)]),
    "kl": dict(walls=["Facade_KL", "Facade_KL_Tower", "Facade_KL"], roofs=["Terrazzo", "Pavers", "Concrete"], far=["Facade_KL_Tower", "Facade_Glass", "Facade_KL_Tower"], ledge="Render_Cream",
               clad=[dict(middle=["B5_Facade_A"]), dict(middle=["B2_Facade_C", "B2_Balcony_A"]), dict(middle=["B5_SkyscraperFacade_B"])],
               props=[("Palm", 280, 0), ("Durian", 50, 0), ("Aircon", 80, 0), ("Deck_Chair", 85, 0), ("Potted_Tree", 220, 0), ("Rat", 8, 0.3), ("Roof_Turbine", 90, 0), ("Crate_Plastic_2", 30, 1), ("Food_Stall", 220, 0), ("Watering_Can", 34, 0.6), ("Planter_Long", 45, 0), ("Fern", 90, 0)]),
}
NIGHT_SIGNS = ["Sign_Noodle", "Sign_Dragon", "Sign_Fish", "Sign_Tea"]


def roofs(name, ident, city, plots, route, seed, night=False, bridge="Planks", **options):
    """plots : (x0, y0, x1, y1, hauteur). Le tracé donne x, y ; sa hauteur vient du toit, et chaque vide reçoit une passerelle."""
    style = CITIES[city]
    c, pick = Circuit(name, max_offset=260, ambience="amb_city", sun=options.pop("sun", (-32, 60)), sun_lux=0.06 if night else options.pop("lux", 65000), night=0.7 if night else 0, exposure=-0.8 if night else 0, **options), random.Random(seed)
    c.relief(style["roofs"][-1], style["ledge"], high=95, width=200, seed=seed + 60, floors=True)
    path = mesh.spline(rounded([(x, y, 0, *r) for x, y, *r in route], 200), 20.0)
    top = lambda x, y, m=0: next((h for x0, y0, x1, y1, h in plots if x0 + m <= x <= x1 - m and y0 + m <= y <= y1 - m), None)
    levels = [top(x, y, 25) for x, y, _ in path]
    if levels[0] is None:
        raise SystemExit(f"{ident} : départ dans le vide")
    # Passerelles : du dernier point sur un toit au premier sur le suivant, un peu d'appui de chaque côté.
    heights, i, count = np.zeros(len(path)), 0, 0
    gates = []
    while i < len(path):
        if levels[i] is not None and (i == 0 or levels[i] == levels[i - 1] or levels[i - 1] is None):
            heights[i] = levels[i]
            i += 1
            continue
        if levels[i] is not None:
            i0, j = i, i
        else:
            i0, j = i, i
            while j < len(path) and levels[j] is None:
                j += 1
        a, z0 = max(i0 - 1, 0), levels[max(i0 - 1, 0)]
        b = min(j, len(path) - 1)
        z1 = levels[b] if levels[b] is not None else levels[0]
        # Appui prolongé côté haut selon la pente : jamais plus de 35 %.
        need = int(math.ceil(max(abs(z1 - z0) / 0.33 / 20 - (b - a), 0)))
        a, b = (a - 1, b + need + 1) if z0 > z1 else (a - need - 1, b + 1)
        a, b = max(a, 0), min(b, len(path) - 1)
        span = path[a:b + 1].copy()
        # À niveau avant le bord du toit le plus haut : sinon sa tranche fait une marche.
        flat, along = 3.5 / len(span), np.linspace(0, 1, len(span))
        t = np.clip(along / (1 - flat) if z1 > z0 else (along - flat) / (1 - flat), 0, 1)
        span[:, 2] = z0 + (z1 - z0) * t + 3
        # Entonnoir avant l'entrée : une voiture arrivée trop au large glisse vers la passerelle au lieu de se coincer contre l'acrotère.
        ahead = path[min(a + 1, len(path) - 1), :2] - path[a, :2]
        ahead /= np.linalg.norm(ahead)
        for side in (-1, 1):
            out = side * np.array([-ahead[1], ahead[0]])
            run = out * 85 - ahead * 110
            c.add("Box", (*(path[a, :2] + out * 72 + run / 2), z0), (float(np.linalg.norm(run)), 8, 22), "Oak", yaw=math.degrees(math.atan2(run[1], run[0])))
        c.ribbon(f"bridge{count}", span, 130, bridge, thickness=5, rim=9, rim_width=5, rim_material="Oak")
        heights[a:b + 1] = span[:, 2]
        gates.append((path[a, :2], path[b, :2]))
        count += 1
        i = max(b + 1, j)
        for k in range(j, min(i, len(path))):
            heights[k] = max(heights[k], 0)
    c.route(*[(x, y, z + 5) for (x, y, _), z in zip(path[:-1:6], heights[:-1:6])])

    for k, (x0, y0, x1, y1, h) in enumerate(plots):
        c.box(x0, y0, x1, y1, h - 2600, h - 12, style["walls"][k % len(style["walls"])])
        c.clad(x0, y0, x1, y1, h - 12, 8, **style["clad"][k % len(style["clad"])])
        c.box(x0 - 6, y0 - 6, x1 + 6, y1 + 6, h - 12, h, style["roofs"][k % len(style["roofs"])])
        # Acrotère ouvert au passage de la piste.
        for start, end in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
            along = 0 if start[1] == end[1] else 1
            fixed, low, high = start[1 - along], start[along], end[along]
            near = path[(abs(path[:, 1 - along] - fixed) < 60) & (path[:, along] > low - 90) & (path[:, along] < high + 90)][:, along]
            edges = sorted({round(low), round(high)})
            cursor = low
            cuts = []
            for s in np.sort(near):
                if cuts and s - cuts[-1][1] < 180:
                    cuts[-1][1] = s
                else:
                    cuts.append([s, s])
            for a, b in [(a - 85, b + 85) for a, b in cuts] + [(high, high)]:
                a, b = min(max(a, low), high), min(max(b, low), high)
                if a - cursor > 10:
                    box = (cursor, fixed - 10, a, fixed + 10) if along == 0 else (fixed - 10, cursor, fixed + 10, a)
                    c.box(*box, h, h + 45, style["ledge"])
                    c.box(box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3, h + 45, h + 50, "Sidewalk")
                cursor = max(cursor, b)
        # Objets et édicule d'accès
        placed = []
        for n in range(400):
            if len(placed) > (x1 - x0) * (y1 - y0) / 170000 + 2:
                break
            prop, tall, mass = style["props"][(k * 5 + len(placed)) % len(style["props"])]
            at = np.array([pick.uniform(x0 + 110, x1 - 110), pick.uniform(y0 + 110, y1 - 110)])
            hut = not placed and (x1 - x0) > 900
            reach = 260 if hut else 95 + tall * 0.5 if tall < 300 else 230
            if np.linalg.norm(path[:, :2] - at, axis=1).min() > reach and all(np.linalg.norm(at - o) > (330 if m == 0 and len(placed) < 2 else 190) for m, o in enumerate(placed)):
                placed.append(at)
                if hut:
                    c.block(at[0] - 130, at[1] - 110, at[0] + 130, at[1] + 110, 240, style["ledge"], "Corrugated", z=h, parapet=10)
                    c.panel(at[0] + 131, at[1], h, 90, 205, "Shop_Shutter", yaw=0)
                    if night:
                        c.add("Box", (at[0] + 134, at[1], h + 215), (8, 40, 14), "Glow_Warm", solid=False)
                        c.lamp(at[0] + 190, at[1], h + 215, 5000, 2700, 1100)
                else:
                    c.add(prop, (*at, h), tall, yaw=pick.randrange(360), mass=mass)
                    if night and mass == 0 and len(placed) % 3 == 0:
                        c.add("Paper_Lantern" if city == "hk" else "Lantern", (at[0] + 60, at[1] + 60, h + (120 if city == "hk" else 0)), 40, solid=False)
                        c.lamp(at[0] + 60, at[1] + 60, h + 130, 2200, 2400, 800)
        if night or city == "hk":
            sign = NIGHT_SIGNS[k % 4] if city == "hk" else "Fair_Lights"
            c.panel((x0 + x1) / 2, y0 - 30, h - 420, 220, 380, sign, yaw=-90, frame="Steel_Dark")
            c.panel(x1 + 30, (y0 + y1) / 2, h - 420, 220, 380, NIGHT_SIGNS[(k + 2) % 4] if city == "hk" else sign, yaw=0, frame="Steel_Dark")
    # Rue loin en dessous et ville autour
    low, high = path[:, :2].min(0), path[:, :2].max(0)
    middle, base = (low + high) / 2, min(p[4] for p in plots) - 2600
    c.box(middle[0] - 16000, middle[1] - 16000, middle[0] + 16000, middle[1] + 16000, base - 20, base, "Asphalt")
    looks = ["Night_Flats", "Night_Office"] if night else style["far"]
    reach = max(high - low) / 2 + 1700
    for ring, (radius, size, many) in enumerate(((reach, 1500, 20), (reach + 3200, 2200, 22), (reach + 7500, 3400, 20))):
        for k in range(many):
            a = math.tau * (k + 0.5 * (ring % 2)) / many
            x, y = middle + np.array([math.cos(a) * radius * 1.25, math.sin(a) * radius])
            w, d, tall = pick.uniform(0.6, 1) * size, pick.uniform(0.6, 1) * size, 2600 + pick.uniform(-900, 700 + 2600 * ring) * (1.4 if city != "kl" else 1)
            if any(x0 - w / 2 - 200 < x < x1 + w / 2 + 200 and y0 - d / 2 - 200 < y < y1 + d / 2 + 200 for x0, y0, x1, y1, _ in plots):
                continue
            c.block(x - w / 2, y - d / 2, x + w / 2, y + d / 2, tall, looks[(k + ring) % len(looks)], z=base)
            if ring == 0 and not night:
                c.clad(x - w / 2, y - d / 2, x + w / 2, y + d / 2, base + tall, int(tall / 300) - 1, **style["clad"][k % 3])
    if city == "kl":
        for side in (-1, 1):
            x, y = middle + np.array([side * 900, -9500])
            for n, (wide, z0, z1) in enumerate(((1100, 0, 5200), (900, 5200, 7400), (650, 7400, 8800), (350, 8800, 9600))):
                c.add("Cylinder", (x, y, base + z0), (wide, wide, z1 - z0), "Night_Office" if night else "Facade_Glass")
            c.add("Cylinder", (x, y, base + 9600), (60, 60, 1400), "Chrome")
        c.box(middle[0] - 400, middle[1] - 9600, middle[0] + 400, middle[1] - 9400, base + 4300, base + 4550, "Steel")
    c.dress(themes.ROOF, len(ident) + seed)
    c.save(ident)


if __name__ == "__main__":
    ny = [(0, 0, 1800, 1300, 0), (2150, -100, 3700, 1200, 60), (4000, 100, 5300, 1500, 0), (3900, 1800, 5300, 3200, 80), (2100, 1600, 3600, 3100, 20), (0, 1650, 1750, 3000, 60), (5600, 0, 7000, 1300, 60), (5600, 1600, 7000, 3100, 0), (3900, 3500, 5300, 4800, 20), (2100, 3400, 3600, 4700, 80)]
    roofs("Toits de Brooklyn", "roof_ny_brick", "ny", ny, [(700, 650), (1500, 650), (2700, 500), (4600, 650), (6500, 650, 260), (6500, 2500, 260), (4600, 2500, 260), (4600, 4200, 260), (2800, 4200, 260), (2800, 2400, 250), (400, 2400, 250), (400, 650, 250)], 1)
    roofs("Au-dessus de Broadway", "roof_ny_night", "ny", ny, [(3200, 2100), (3200, 850, 260), (6400, 850, 260), (6400, 2500, 260), (4600, 2500, 260), (4600, 4200, 260), (2800, 4200, 260), (2800, 2750, 260), (900, 2750, 260), (900, 400, 300), (2500, 400, 300), (2500, 2100, 260)], 2, night=True)
    tall = [(0, 0, 1500, 1500, 0), (1800, 200, 3100, 1500, 130), (3400, 0, 5000, 1300, 250), (5300, 200, 6700, 1900, 130), (3500, 1700, 5000, 3000, 60), (1700, 1850, 3200, 3100, 0), (0, 1850, 1400, 3200, 60), (5300, 2200, 6700, 3400, 0), (3500, 3300, 5000, 4500, 130), (1700, 3400, 3200, 4600, 60), (7000, 200, 8300, 1900, 250), (7000, 2200, 8300, 3400, 130)]
    roofs("Les gratte-ciel", "roof_ny_sky", "ny", tall, [(500, 750), (7700, 750, 340), (7700, 2700, 300), (4250, 2650, 300), (4250, 3900, 300), (2450, 3900, 300), (2450, 2450, 300), (400, 2450, 300), (400, 750, 260)], 3, bridge="Grate", sun=(-18, 120), lux=40000)
    hk = [(0, 0, 1300, 1100, 0), (1500, 0, 2700, 1000, 50), (2900, 100, 4100, 1200, 0), (4300, 0, 5400, 1200, 70), (4300, 1400, 5500, 2500, 20), (2900, 1400, 4100, 2600, 60), (1500, 1250, 2700, 2500, 0), (0, 1300, 1300, 2500, 50), (1400, 2700, 2700, 3700, 40), (2900, 2800, 4200, 3700, 0), (5700, 0, 6900, 1200, 0), (5700, 1400, 6900, 2500, 60), (4400, 2800, 5600, 3800, 50), (5800, 2700, 6900, 3800, 0)]
    roofs("Kowloon", "roof_hk_day", "hk", hk, [(600, 500), (3500, 500), (6300, 500, 250), (6300, 3250, 250), (5000, 3250, 250), (5000, 1950, 250), (3500, 1950, 250), (3500, 3250, 250), (2050, 3250, 250), (2050, 1900, 250), (500, 1900, 250), (500, 500, 250)], 4)
    roofs("Néons de Mong Kok", "roof_hk_night", "hk", hk, [(3300, 3250), (2050, 3250, 250), (2050, 450, 260), (600, 450, 250), (600, 1900, 250), (1750, 1700), (3500, 1800, 250), (3500, 700, 250), (6300, 700, 250), (6300, 3300, 250), (5000, 3300, 250), (5000, 2150, 250), (3800, 2250, 200), (3800, 3250, 220)], 5, night=True, fog=0.015)
    roofs("Le marché aux oiseaux", "roof_hk_birds", "hk", hk, [(6300, 900), (6300, 3250, 250), (4950, 3250, 250), (4950, 1950, 250), (2100, 1950, 250), (2100, 3200, 250), (3550, 3200, 250), (3550, 700, 260), (500, 700, 220), (500, 250, 220), (6300, 250, 250)], 6, sun=(-16, 200), lux=30000, fog=0.02)
    kl = [(0, 0, 1700, 1200, 0), (2000, 0, 3500, 1300, 90), (3800, 200, 5400, 1500, 0), (3700, 1900, 5300, 3300, 100), (1900, 1700, 3400, 3200, 0), (0, 1500, 1600, 3100, 90), (5700, 100, 7100, 1500, 90), (5600, 1800, 7100, 3300, 0), (1900, 3500, 3400, 4700, 90), (3700, 3600, 5300, 4800, 0)]
    roofs("Kuala Lumpur, midi", "roof_kl_day", "kl", kl, [(600, 600), (4600, 750), (6400, 750, 280), (6400, 2600, 280), (4500, 2600, 280), (4500, 4200, 280), (2650, 4200, 280), (2650, 2300, 280), (500, 2300, 260), (500, 600, 250)], 7, bridge="Deck", sun=(-60, 20))
    roofs("Nuit tropicale", "roof_kl_night", "kl", kl, [(4500, 4200), (2650, 4200, 280), (2650, 2800, 280), (900, 2800, 280), (900, 700, 280), (2700, 700, 260), (2700, 2100, 260), (4500, 2100, 260), (4500, 750, 260), (6400, 750, 280), (6400, 2800, 280), (4500, 2800, 260)], 8, night=True, fog=0.015, bridge="Deck")
    terraces = [(0, 0, 2200, 1500, 0), (0, 1500, 2200, 3000, 120), (2500, 0, 4300, 1500, 60), (2500, 1800, 4300, 3300, 0), (4600, 300, 6200, 2900, 90), (6500, 0, 8000, 1500, 0), (6500, 1800, 8000, 3300, 60), (2500, 3600, 4300, 4900, 90), (4600, 3300, 6200, 4800, 0)]
    roofs("La piscine suspendue", "roof_kl_pool", "kl", terraces, [(600, 500), (3600, 700), (7300, 700, 280), (7300, 2600, 280), (5400, 2600, 280), (5400, 4100, 280), (3400, 4100, 280), (3400, 2500, 280), (1100, 2300, 280), (400, 2300, 220), (400, 500, 200)], 9, bridge="Deck", sun=(-25, 230), lux=45000)
