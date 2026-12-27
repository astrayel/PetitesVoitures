"""Catalogue des voitures : écrit Content/Cars/<id>.json et Tools/assets/cars.json (sources 3D à générer). Roues : wheels.py.

Une classe fixe le caractère, une voiture s'en écarte par (vitesse, accélération, adhérence, masse), en % ; la somme
vitesse + accélération + adhérence reste proche de zéro pour que les 50 voitures se valent.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIT = Path(__file__).with_name("fit.json")
BODY = ("a 1/10 scale RC {what}, {detail}, all painted panels in solid uniform bright green, {glass}, "
        "four wheels with black tires and plain white rims, no text, no logo, no driver")

# rayon de roue, demi-empattement, demi-voie, débattement, raideur, vitesse, moteur, adhérences, direction, traction avant, largeur de roue, longueur
CLASSES = {
    "Buggy": dict(wheelRadius=4.4, halfWheelBase=14, halfTrack=10.5, suspensionTravel=3.6, springStiffness=340, springDamping=16, topSpeed=1750,
                  engineForce=2300, gripFront=1.45, gripRear=1.42, maxSteer=29, frontDrive=0.4, width=4.6, length=41, wheel="wheel_knobby"),
    "Rallye": dict(wheelRadius=3.7, halfWheelBase=13.5, halfTrack=9.4, suspensionTravel=2.8, springStiffness=420, springDamping=17.5, topSpeed=1800,
                   engineForce=2200, gripFront=1.5, gripRear=1.42, maxSteer=30, frontDrive=0.5, width=3.4, length=42, wheel="wheel_rally"),
    "Piste": dict(wheelRadius=3.3, halfWheelBase=13.5, halfTrack=9.8, suspensionTravel=2.4, springStiffness=520, springDamping=21, rollCompensation=0.8, topSpeed=2000,
                  engineForce=2100, gripFront=1.58, gripRear=1.57, maxSteer=26, frontDrive=0.0, width=3.8, length=44, wheel="wheel_slick"),
    "Monster": dict(wheelRadius=6.2, halfWheelBase=14, halfTrack=11.5, suspensionTravel=5.0, springStiffness=300, springDamping=17, topSpeed=1600,
                    engineForce=2500, gripFront=1.35, gripRear=1.32, maxSteer=30, frontDrive=0.5, width=6.5, length=42, wheel="wheel_monster"),
    "Rétro": dict(wheelRadius=3.6, halfWheelBase=13.5, halfTrack=9.0, suspensionTravel=2.8, springStiffness=380, springDamping=16, topSpeed=1720,
                  engineForce=2250, gripFront=1.45, gripRear=1.36, maxSteer=32, frontDrive=0.1, width=3.0, length=42, wheel="wheel_retro"),
    "Fantaisie": dict(wheelRadius=4.0, halfWheelBase=13, halfTrack=9.6, suspensionTravel=3.2, springStiffness=400, springDamping=17, topSpeed=1750,
                      engineForce=2300, gripFront=1.46, gripRear=1.42, maxSteer=31, frontDrive=0.4, width=3.8, length=39, wheel="wheel_toy"),
}
MASS = {"Buggy": 2.0, "Rallye": 2.0, "Piste": 1.8, "Monster": 2.7, "Rétro": 1.9, "Fantaisie": 1.9}

# Passages de roue, cm et degrés : caisse relevée au repos, montée de la roue au-dessus du moyeu d'origine, braquage. PVCar.cpp borne l'affichage de même.
RIDE, BUMP, LOCK = 0.5, 1.2, 24


def clearance(fit):
    """Jeu d'une voiture : le sien, sinon celui ci-dessus."""
    return fit.get("ride", RIDE), fit.get("bump", BUMP), fit.get("lock", LOCK)


# Tirage à changer quand l'image par défaut ne convient pas.
SEEDS = {"touring_s": 7, "sneaker_gt": 11, "grid_one": 7, "hearse": 43}
# Images sorties de face au premier tirage.
VIEW = {ident: "three-quarter front view, camera at 45 degrees, whole side of the car visible, " for ident in ("stiletto", "grid_one")}
VIEW["hearse"] = "three-quarter front view, windshield, grille and both headlights visible, "
# Voitures dont l'image montre le nez à droite ; les autres l'ont à gauche.
NOSE_RIGHT = set("""stiletto scorpio mudlark ridgeback tarmac_fox moss alpine_goat needle drift_koi clubman boulevard hot_rod estafette roadster lowrider sub_marine""".split())
# Rotation ajoutée, en degrés, quand les côtés ne donnent pas la direction.
TURN = {"saucer": -45}
# Ailes à ouïes noires juste au-dessus du pneu : là, le noir n'est retiré que jusqu'au rayon exact.
LOUVRES = {"stiletto"}

DARK = "black tinted windows"
OPEN = "small black tinted canopy"
# identifiant : (nom, classe, teinte, (vitesse, accélération, adhérence, masse) %, silhouette, détails, vitres)
CARS = {
    "dune_hopper": ("Dune Hopper", "Buggy", "#F28C1A", (0, 0, 0, 0), "off-road buggy", "sleek narrow cab-forward body, exposed suspension arms, high rear wing", OPEN),
    "sand_wasp": ("Sand Wasp", "Buggy", "#F2C71A", (4, -2, -2, -5), "desert buggy", "pointed nose, tubular roll cage, louvred engine cover, low rear wing", OPEN),
    "scorpio": ("Scorpio", "Buggy", "#2B2F36", (-3, 5, -2, 0), "tube frame sand rail buggy", "long rear engine with curved exhausts like a scorpion tail, thin front", "open cockpit"),
    "mudlark": ("Mudlark", "Buggy", "#6E4B2A", (-4, 0, 4, 6), "short course truck", "boxy pickup race body, big fenders and mud flaps, spare tire", DARK),
    "baja_kid": ("Baja Kid", "Buggy", "#2C8FD6", (2, -3, 1, 2), "baja desert race car", "rounded beetle-like cabin, roof light bar, exposed rear engine", DARK),
    "gecko": ("Gecko", "Buggy", "#58B947", (-2, 2, 0, -8), "lightweight buggy", "short wheelbase, smooth rounded body, twin roof scoops", OPEN),
    "thornback": ("Thornback", "Buggy", "#7A2FA0", (3, 1, -4, 0), "truggy", "aggressive angular body with fins along the roof, tall rear wing", DARK),
    "pebble": ("Pebble", "Buggy", "#C9B79C", (-5, 3, 2, -4), "mini off-road buggy", "egg-shaped compact body, round headlights, front bull bar", DARK),
    "ridgeback": ("Ridgeback", "Buggy", "#B3261E", (1, -1, 0, 8), "trophy truck", "long travel race truck body, sloped hood, rear spare wheels", DARK),

    "rally_hatch": ("Colline 16", "Rallye", "#D62828", (0, 0, 0, 0), "rally hatchback", "compact five-door body with wide fenders, roof scoop, large roof spoiler, round fog lights", DARK),
    "gravel_king": ("Gravel King", "Rallye", "#1D5FBF", (3, 0, -3, 4), "rally sedan", "four-door saloon with bonnet scoop, tall trunk wing, mud flaps, light pod", DARK),
    "snowdrift": ("Snowdrift", "Rallye", "#E8EDF2", (-3, 0, 3, 0), "rally coupe", "two-door fastback with flared arches, four round front rally lamps", DARK),
    "tarmac_fox": ("Tarmac Fox", "Rallye", "#F26B1D", (4, -3, -1, -3), "low rally car", "wide aerodynamic hatch, multi-element rear wing, side vents", DARK),
    "group_b": ("Bison B", "Rallye", "#E6C229", (2, 4, -6, 0), "1980s homologation rally car", "square boxy body, huge flared arches, big front spoiler, tall square rear wing", DARK),
    "moss": ("Sous-bois", "Rallye", "#3E6B3A", (-4, 1, 3, 2), "rally raid wagon", "raised estate body, roof rack with spare wheel, bull bar", DARK),
    "alpine_goat": ("Chamois", "Rallye", "#1F4E8C", (0, 2, -2, -8), "small rear-engine rally berlinette", "low curvy two-seater coupe, four headlights, rear louvres", DARK),
    "ember": ("Braise", "Rallye", "#8C1C13", (1, -2, 1, 0), "rallycross supercar", "extremely wide hatchback body, massive double rear wing, deep front splitter", DARK),
    "pinecone": ("Pomme de pin", "Rallye", "#A35B2A", (-2, 3, -1, 6), "classic three-box rally saloon", "upright square lines, round lamps, small ducktail", DARK),

    "stiletto": ("Stiletto", "Piste", "#D7263D", (0, 0, 0, 0), "le mans prototype", "closed cockpit endurance racer, central fin, full-width rear wing, covered wheels tops", DARK),
    "apex": ("Apex", "Piste", "#14A098", (4, -3, -1, 0), "GT race car", "low wide grand tourer, long bonnet, swan neck rear wing, side exhausts", DARK),
    "needle": ("Aiguille", "Piste", "#F4F4F4", (6, -5, -1, -5), "land speed streamliner", "very long low teardrop body, small tail fin", OPEN),
    "grid_one": ("Grille Un", "Piste", "#F2A900", (1, 1, -2, -8), "formula single-seater race car", "open wheels, front and rear wings, sidepods, halo", "open cockpit"),
    "night_owl": ("Hulotte", "Piste", "#23305E", (2, 0, -2, 2), "wedge-shaped 1980s supercar", "sharp angular low body, side strakes, pop-up headlights, tall rear wing", DARK),
    "touring_s": ("Touring S", "Piste", "#4A90D9", (-3, 1, 2, 3), "touring race car", "four-door saloon lowered body, wide splitter, trunk wing", DARK),
    "drift_koi": ("Koï", "Piste", "#F25C54", (-2, 6, -4, 0), "drift coupe", "Japanese style two-door coupe, wide bolt-on fenders, large duckbill and wing", DARK),
    "comet": ("Comète", "Piste", "#8E44AD", (3, -1, -2, -3), "futuristic electric hypercar", "smooth canopy, closed front, light strips, active rear wing", DARK),
    "clubman": ("Clubman", "Piste", "#2E7D32", (-4, 2, 2, -10), "lightweight open roadster race car", "narrow nose, cycle front fenders, roll bar, exposed exhaust", "open cockpit"),

    "mastodon": ("Mastodonte", "Monster", "#C62828", (0, 0, 0, 0), "monster truck", "classic pickup truck body raised high, chrome bull bar, roll bar with lights", DARK),
    "bigfang": ("Croc Géant", "Monster", "#2E8B57", (-2, 4, -2, 3), "monster truck", "crocodile themed body with teeth along the front and scales on the roof", DARK),
    "hearse": ("Corbillard", "Monster", "#2A2A2E", (3, -3, 0, 5), "monster truck", "old hearse wagon body with curtains and chrome grille", DARK),
    "schoolbus": ("Ramassage", "Monster", "#F6B40E", (-4, 1, 3, 12), "monster truck", "short school bus body, round roof, front hood", DARK),
    "bulldog": ("Bouledogue", "Monster", "#7B8794", (-3, 3, 0, 8), "rock crawler truck", "square four-wheel-drive body, exo roll cage, front winch, snorkel", DARK),
    "van_go": ("Van Go", "Monster", "#E07A9B", (2, -1, -1, 2), "monster truck", "1970s panel van body with round side windows and flat nose", DARK),
    "icebreaker": ("Brise-glace", "Monster", "#7FC8E8", (0, -3, 3, 10), "six-window expedition truck", "tall arctic explorer body, roof rack, searchlights", DARK),
    "firehouse": ("Caserne 9", "Monster", "#D1201F", (1, 1, -2, 10), "monster truck", "fire engine body with ladder on the roof and light bar", DARK),

    "boulevard": ("Boulevard", "Rétro", "#3FA7A0", (0, 0, 0, 0), "1950s cruiser convertible", "long body with large tail fins, chrome bumpers, white interior", "wrapped windscreen"),
    "muscle_68": ("Bitume 68", "Rétro", "#1B1B1E", (3, 3, -6, 5), "1960s muscle car", "fastback coupe, long bonnet with blower intake, chrome bumpers", DARK),
    "hot_rod": ("Fournaise", "Rétro", "#E4572E", (2, 5, -7, -3), "hot rod", "1930s chopped coupe, exposed V8 engine with chrome pipes, open front wheels", DARK),
    "bubble": ("Bulle", "Rétro", "#F7E08B", (-5, 2, 3, -10), "1950s microcar", "tiny egg-shaped bubble car, front opening door, round lamps", "large glass bubble with dark tint"),
    "deux_pattes": ("Escargot", "Rétro", "#9DB4C0", (-4, 0, 4, -8), "1950s French economy car", "arched roofline, corrugated bonnet, separate round fenders and lamps", DARK),
    "estafette": ("Tournée", "Rétro", "#D9A441", (-3, 0, 3, 8), "1960s delivery van", "corrugated metal sides, snub nose, sliding door", DARK),
    "roadster": ("Dimanche", "Rétro", "#7A1F2B", (3, -2, -1, -3), "1930s sports roadster", "long louvred bonnet, flowing separate fenders, spare wheel on the back", "small flat windscreen"),
    "lowrider": ("Tapis volant", "Rétro", "#6C3FB4", (1, -3, 2, 4), "1960s lowrider coupe", "very low long body, chrome trims, two-door hardtop", DARK),

    "duck_tub": ("Canard", "Fantaisie", "#F9D423", (-2, 0, 2, 0), "novelty car", "shaped like a rubber duck with a duck head at the front", "no windows"),
    "sneaker_gt": ("Basket GT", "Fantaisie", "#E63946", (2, 1, -3, -4), "novelty car", "body shaped like one single canvas sneaker shoe with white laces and rubber sole", "no windows"),
    "sub_marine": ("Bathyscaphe", "Fantaisie", "#F4A300", (0, -3, 3, 6), "novelty car", "shaped like a small submarine with round portholes and a periscope", "dark round portholes"),
    "saucer": ("Soucoupe", "Fantaisie", "#9AA5B1", (3, 0, -3, -5), "novelty car", "shaped like a retro flying saucer with a glass dome and rivets", "dark glass dome"),
    "cheese": ("Affineur", "Fantaisie", "#F2B134", (-3, 3, 0, 2), "novelty car", "shaped like a wedge of cheese with holes, small windscreen", DARK),
    "shark": ("Aileron", "Fantaisie", "#4F6D8F", (4, -2, -2, 0), "novelty car", "shaped like a shark with a dorsal fin, gills and a toothy grin at the front", "no windows"),
    "teapot": ("Théière", "Fantaisie", "#2A9D8F", (-4, 4, 0, 4), "novelty car", "shaped like a round teapot with a spout at the front and a handle at the back", "no windows"),
    "rocket": ("Fusée 51", "Fantaisie", "#D94F30", (5, 0, -5, -5), "novelty car", "shaped like a 1950s cartoon rocket lying down with three tail fins", "dark round portholes"),
}


def city(number, kind, **options):
    """Véhicule de City Sample : caisse, vitrages et roues y sont déjà séparés."""
    label = f"veh{kind}_vehicle{number:02}"
    folder = f"CitySampleVehicles/vehicle{number:02}_{kind}/Mesh/SM_"
    return dict(meshes=[f"{folder}{label}_No_Wheel", f"{folder}{label}_Trans" if kind == "Bus" else f"{folder}All_Trans_{label}"],
                wheels=[f"{folder}Wheel_{end}_{label}" for end in ("Front_L", "Front_R", "Rear_R")], **options)


def variety(name, **options):
    """Véhicule du Vehicle Variety Pack, d'un seul tenant ; skin : matière dont la texture porte la peinture, de teinte hue (0 à 1)."""
    return dict(meshes=[f"VehicleVarietyPack/Meshes/SM_{name}"], **options)


# Modèle démontable tiré de l'artefact « Buggy de course 4x4 » de Renaud : pièces et leur place, cm ; bras articulés de inner à outer.
BUGGY = dict(folder="buggy", parts={"SK_Buggy_Chassis": (0, 0, 0), "SK_Buggy_Shocks_Front": (0, 0, 0), "SK_Buggy_Shocks_Rear": (0, 0, 0)}, body={"SM_Buggy_Body": (0, 0, 2.6), "SM_Buggy_Wing": (-19, 0, 9.8)},
             wheel="SM_Buggy_Wheel", wheelName="wheel_petal", inner=3.0, outer=10.6, shockTop=12.8, shockLow=4.54, shockReach=0.77,
             wheelRadius=5.8, halfWheelBase=16.5, halfTrack=13.5, wheelWidth=4.4, clearance=dict(ride=0, bump=1.4, lock=25))


def drawn(radius, base, track, width, wheel=None, arches=True):
    """Voiture dessinée autour de ses roues ; arches : passages creusés dans la coque."""
    return dict(drawn=dict(wheelRadius=radius, halfWheelBase=base, halfTrack=track, wheelWidth=width, arches=arches), **({"wheel": wheel} if wheel else {}))


# Voitures bâties sur un modèle des packs Fab de Renaud (bases.py) ; les autres sont générées (shells.py). radius : roue plus grande que l'origine, cm.
BASES = {
    "dune_hopper": dict(kit=BUGGY, scale=0.8),
    # Même châssis, carrosseries de bodies.py ; swap : teintes des pièces du châssis.
    "sand_wasp": dict(kit=BUGGY, scale=0.8, wheel="wheel_rally", swap={"mint": "black", "navy": "black"}),
    "scorpio": dict(kit=BUGGY, scale=0.8, wheel="wheel_paddle", swap={"mint": "orange", "navy": "black"}),
    "baja_kid": dict(kit=BUGGY, scale=0.8, wheel="wheel_toy", swap={"mint": "white", "navy": "black"}),
    "gecko": dict(kit=BUGGY, scale=0.76, swap={"mint": "yellow", "navy": "black"}),
    "thornback": dict(kit=BUGGY, scale=0.82, wheel="wheel_knobby", swap={"mint": "purple", "navy": "black"}),
    "pebble": dict(kit=BUGGY, scale=0.76, wheel="wheel_knobby", swap={"mint": "orange", "navy": "black"}),
    "shark": dict(kit=BUGGY, scale=0.63, wheel="wheel_turbine", swap={"mint": "white", "navy": "black"}),
    "duck_tub": dict(kit=BUGGY, scale=0.7, wheel="wheel_toy", swap={"mint": "orange", "navy": "black"}),
    "sneaker_gt": dict(kit=BUGGY, scale=0.72, wheel="wheel_slick", swap={"mint": "white", "navy": "black"}),
    "sub_marine": dict(kit=BUGGY, scale=0.68, wheel="wheel_retro", swap={"mint": "red", "navy": "black"}),
    "saucer": dict(kit=BUGGY, scale=0.68, wheel="wheel_mesh", swap={"mint": "red", "navy": "black"}),
    "cheese": dict(kit=BUGGY, scale=0.7, wheel="wheel_toy", swap={"mint": "red", "navy": "black"}),
    "teapot": dict(kit=BUGGY, scale=0.72, wheel="wheel_wire", swap={"mint": "white", "navy": "black"}),
    "rocket": dict(kit=BUGGY, scale=0.64, wheel="wheel_retro", swap={"mint": "red", "navy": "black"}),
    "bigfang": dict(kit=BUGGY, scale=0.68, wheel="wheel_monster", wheelRadius=5.9, wheelWidth=4.8, halfTrack=10.2, swap={"mint": "yellow", "navy": "black"}),
    "grid_one": dict(kit=BUGGY, scale=0.78, wheel="wheel_slick", swap={"mint": "white", "navy": "black"}),
    "ridgeback": dict(kit=BUGGY, scale=0.8, wheel="wheel_rally", swap={"mint": "red", "navy": "black"}),
    # Dessinées par roads.py : rayon de roue, demi-empattement, demi-voie, largeur de roue.
    "snowdrift": drawn(3.4, 12.5, 8.1, 3.4),
    "tarmac_fox": drawn(3.3, 12.5, 8.4, 3.6, "wheel_mesh"),
    "group_b": drawn(3.4, 12.0, 8.8, 3.6, "wheel_toy"),
    "alpine_goat": drawn(3.2, 11.6, 7.4, 3.0, "wheel_wire"),
    "ember": drawn(3.5, 12.5, 8.6, 3.8, "wheel_turbine"),
    "stiletto": drawn(3.2, 14.0, 8.5, 3.8),
    "needle": drawn(3.0, 14.0, 7.6, 2.8, "wheel_turbine"),
    "drift_koi": drawn(3.2, 12.5, 8.7, 3.6, "wheel_mesh"),
    "comet": drawn(3.4, 13.0, 8.4, 3.6, "wheel_turbine"),
    "clubman": drawn(3.5, 12.5, 8.6, 3.2, arches=False),
    "boulevard": drawn(3.2, 13.0, 8.0, 2.8),
    "muscle_68": drawn(3.3, 12.6, 8.2, 3.2),
    "hot_rod": drawn(3.8, 13.0, 8.9, 3.4, arches=False),
    "bubble": drawn(2.8, 9.4, 7.4, 2.4),
    "deux_pattes": drawn(3.6, 12.6, 8.4, 2.4, arches=False),
    "roadster": drawn(3.8, 13.0, 8.2, 2.6, "wheel_wire", arches=False),
    "hearse": dict(kit=BUGGY, scale=0.72, wheel="wheel_monster", wheelRadius=6.2, wheelWidth=5.6, halfTrack=11.6, swap={"mint": "purple", "navy": "black"}),
    "apex": city(6, "Car"),
    "gravel_king": city(7, "Car"),
    "lowrider": city(3, "Car"),
    "moss": city(2, "Car", radius=3.7),
    "mastodon": city(4, "Truck", radius=6.2),
    "icebreaker": city(5, "Car", radius=6.0),
    "estafette": city(9, "Van"),
    "touring_s": city(12, "Car"),
    "pinecone": city(13, "Car", radius=3.7),
    "schoolbus": city(10, "Bus", radius=6.0),
    "van_go": city(1, "Van", radius=6.0),
    "firehouse": city(11, "Truck", radius=6.0),
    "night_owl": variety("SportsCar", skin="SportsCar_Body", hue=0.0),
    "rally_hatch": variety("Hatchback", skin="Hatchback_BODY", hue=0.53),
    "mudlark": variety("Pickup", skin="Pickup_Body", hue=0.12, radius=4.4),
    "bulldog": variety("SUV", skin="Main", hue=0.36, radius=6.0),
}


def write():
    sources = {}
    fits = json.loads(FIT.read_text()) if FIT.exists() else {}
    folder = ROOT / "Content" / "Cars"
    folder.mkdir(parents=True, exist_ok=True)
    for ident, (name, kind, paint, (speed, pull, grip, mass), what, detail, glass) in CARS.items():
        base = dict(CLASSES[kind])
        width, _, wheel = (base.pop(key) for key in ("width", "length", "wheel"))
        base.update(mass=round(MASS[kind] * (1 + mass / 100), 3), topSpeed=round(base["topSpeed"] * (1 + speed / 100)),
                    engineForce=round(base["engineForce"] * (1 + pull / 100) * (1 + mass / 100)), brakeForce=round(base["engineForce"] * 1.15 * (1 + pull / 100) * (1 + mass / 100)),
                    springStiffness=round(base["springStiffness"] * (1 + mass / 100), 1), springDamping=round(base["springDamping"] * (1 + mass / 100), 2),
                    gripFront=round(base["gripFront"] * (1 + grip / 100), 3), gripRear=round(base["gripRear"] * (1 + grip / 100), 3))
        # Mesures du modèle, écrites par shells.py : les roues tombent dans leurs passages.
        fit = fits.get(ident, {})
        base.update({key: fit[key] for key in ("wheelRadius", "halfWheelBase", "halfTrack") if key in fit})
        ride, bump, lock = clearance(fit)
        sag = base["mass"] * 980 / (4 * base["springStiffness"])
        rgb = {key: int(paint[i:i + 2], 16) for key, i in (("r", 1), ("g", 3), ("b", 5))}
        own = BASES.get(ident, {})
        kit = own.get("kit")
        wheel = own.get("wheel", kit["wheelName"] if kit else wheel)
        data = {"name": name, "class": kind, "shell": ident, "shellHeight": round(sag - base["suspensionTravel"] + ride, 2), "suspensionShown": round(max(0, base["suspensionTravel"] - sag - ride - bump), 2), "steerShown": lock, **({"arms": True} if kit else {}),
                "wheel": wheel, "wheelWidth": fit.get("wheelWidth", width), "paint": {**rgb, "a": 255}, "chassis": base}
        (folder / f"{ident}.json").write_text(json.dumps(data, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")
        sources[ident] = {"prompt": VIEW.get(ident, "") + BODY.format(what=what, detail=detail, glass=glass), "faces": 16000, "seed": SEEDS.get(ident, 42)}
    (ROOT / "Tools" / "assets" / "cars.json").write_text(json.dumps(sources, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")
    print(len(CARS), "voitures")


if __name__ == "__main__":
    write()
