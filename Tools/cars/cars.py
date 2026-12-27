"""Catalogue des voitures : écrit Content/Cars/<id>.json. Modèles : bases.py ; roues : wheels.py.

Une classe fixe le caractère, une voiture s'en écarte franchement, et le garage dit comment. Ce qui fait gagner du temps se compense
(`budget`) : aucune ne domine partout.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIT = Path(__file__).with_name("fit.json")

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


# identifiant : (nom, classe, teinte, (vitesse, accélération, adhérence, masse, maniabilité, glisse %, part de couple à l'avant), caractère)
CARS = {
    "dune_hopper": ("Dune Hopper", "Buggy", "#F28C1A", (0, 0, 0, 0, 0, 0, 0.4), "Équilibré : pardonne tout, partout"),
    "sand_wasp": ("Sand Wasp", "Buggy", "#F2C71A", (7, -6, -6, -14, 6, 10, 0.2), "Légère et nerveuse, l'arrière danse"),
    "scorpio": ("Scorpio", "Buggy", "#2B2F36", (-7, 22, -4, 0, 4, 8, 0), "Propulsion : jaillit des virages lents"),
    "mudlark": ("Mudlark", "Buggy", "#6E4B2A", (-8, 10, 8, 28, -6, -10, 0.5), "Lourd et collé au sol, quatre roues motrices"),
    "baja_kid": ("Baja Kid", "Buggy", "#2C8FD6", (5, -10, 2, 6, -4, -6, 0.5), "Stable à pleine vitesse, départs tranquilles"),
    "gecko": ("Gecko", "Buggy", "#58B947", (-6, 6, 5, -20, 6, -14, 0.5), "Colle à tout, craint les chocs"),
    "thornback": ("Thornback", "Buggy", "#7A2FA0", (9, 8, -10, 4, -4, 18, 0), "Rapide et glissant : pour pilotes patients"),
    "pebble": ("Pebble", "Buggy", "#C9B79C", (-10, 14, 2, -24, 16, 0, 0.6), "Minuscule et vif, se faufile"),
    "ridgeback": ("Ridgeback", "Buggy", "#B3261E", (4, -6, -2, 32, -4, -8, 0.4), "Un bloc : pousse les autres"),

    "rally_hatch": ("Colline 16", "Rallye", "#D62828", (0, 0, 0, 0, 0, 0, 0.6), "Traction rassurante, idéale pour débuter"),
    "gravel_king": ("Gravel King", "Rallye", "#1D5FBF", (6, 4, -9, 10, 0, 16, 0.4), "Longues dérives contrôlées"),
    "snowdrift": ("Snowdrift", "Rallye", "#E8EDF2", (-6, 0, 10, 0, 0, -12, 0.5), "Adhérence tranquille, jamais en travers"),
    "tarmac_fox": ("Tarmac Fox", "Rallye", "#F26B1D", (8, -14, -1, -10, 4, -4, 0.3), "Rapide sur le lisse, lente à relancer"),
    "group_b": ("Bison B", "Rallye", "#E6C229", (7, 28, -14, 0, -4, 22, 0.35), "Puissance brute, à doser"),
    "moss": ("Sous-bois", "Rallye", "#3E6B3A", (-8, 4, 8, 8, 4, -6, 0.5), "Suspension souple, avale les bosses"),
    "alpine_goat": ("Chamois", "Rallye", "#1F4E8C", (-5, 10, 0, -24, 12, 12, 0), "Poids plume, tourne sur place"),
    "ember": ("Braise", "Rallye", "#8C1C13", (3, -6, 3, 2, 0, -6, 0.4), "Précise, sans caprice"),
    "pinecone": ("Pomme de pin", "Rallye", "#A35B2A", (-5, 16, -3, 18, 0, 6, 0.5), "Démarre fort, encaisse bien"),

    "stiletto": ("Stiletto", "Piste", "#D7263D", (2, 0, 2, 0, 0, 0, 0), "La référence sur piste"),
    "apex": ("Apex", "Piste", "#14A098", (5, -14, 2, -4, 4, -8, 0), "Vitesse de passage en courbe"),
    "needle": ("Aiguille", "Piste", "#F4F4F4", (14, -20, 0, -14, -8, -4, 0), "La plus rapide, il faut la lancer"),
    "grid_one": ("Grille Un", "Piste", "#F2A900", (2, 2, 3, -20, -2, -14, 0), "Monoplace : colle et file, ne supporte aucun choc"),
    "night_owl": ("Hulotte", "Piste", "#23305E", (8, 2, -6, 6, -4, 8, 0), "Grande routière, glisse au lever de pied"),
    "touring_s": ("Touring S", "Piste", "#4A90D9", (-4, 6, 6, 12, 0, -14, 0.9), "Traction franche, très stable"),
    "drift_koi": ("Koï", "Piste", "#F25C54", (-2, 14, -12, 0, 14, 40, 0), "Faite pour le travers"),
    "comet": ("Comète", "Piste", "#8E44AD", (10, 14, -8, 10, -8, -6, 0.5), "Couple électrique, courbes prudentes"),
    "clubman": ("Clubman", "Piste", "#2E7D32", (-10, 2, 6, -26, 18, 8, 0), "Légère et agile, peu de pointe"),

    "mastodon": ("Mastodonte", "Monster", "#C62828", (0, 0, 0, 0, 0, 0, 0.5), "Écrase tout, vire large"),
    "bigfang": ("Croc Géant", "Monster", "#2E8B57", (-6, 18, -4, 14, 0, 12, 0.5), "Du couple à revendre"),
    "hearse": ("Corbillard", "Monster", "#2A2A2E", (10, -12, -2, 12, -8, 4, 0), "Imperturbable une fois lancé"),
    "schoolbus": ("Ramassage", "Monster", "#F6B40E", (-6, 2, 8, 50, -10, -16, 0.5), "Le plus lourd : rien ne le dévie"),
    "bulldog": ("Bouledogue", "Monster", "#7B8794", (-6, 12, 4, 24, 0, -8, 0.5), "Bélier trapu"),
    "van_go": ("Van Go", "Monster", "#E07A9B", (4, -2, -4, -18, 10, 10, 0.3), "Le plus agile des gros"),
    "icebreaker": ("Brise-glace", "Monster", "#7FC8E8", (-2, -6, 10, 28, -4, -14, 0.5), "Accroche partout, sans hâte"),
    "firehouse": ("Caserne 9", "Monster", "#D1201F", (4, 10, -6, 38, -10, 0, 0.4), "Puissant et massif, freine tôt"),

    "boulevard": ("Boulevard", "Rétro", "#3FA7A0", (0, 0, 0, 0, 0, 0, 0), "Souple, l'arrière suit gentiment"),
    "muscle_68": ("Bitume 68", "Rétro", "#1B1B1E", (10, 24, -14, 20, -8, 24, 0), "Moteur énorme, pneus dépassés"),
    "hot_rod": ("Fournaise", "Rétro", "#E4572E", (2, 34, -14, -10, 0, 20, 0), "Accélération furieuse, arrière volage"),
    "bubble": ("Bulle", "Rétro", "#F7E08B", (-14, 6, 6, -34, 24, -6, 0), "Une puce : tourne dans un mouchoir"),
    "deux_pattes": ("Escargot", "Rétro", "#9DB4C0", (-12, 2, 12, -24, 8, -10, 1), "Roule sur l'eau, ne lâche jamais"),
    "estafette": ("Tournée", "Rétro", "#D9A441", (-6, -2, 8, 26, -4, -10, 1), "Utilitaire chargé, sûr"),
    "roadster": ("Dimanche", "Rétro", "#7A1F2B", (4, -6, 0, -16, 6, 8, 0), "Élégant, joueur en sortie"),
    "lowrider": ("Tapis volant", "Rétro", "#6C3FB4", (6, -10, 4, 16, -8, -12, 0), "Bas et large, imperturbable"),

    "duck_tub": ("Canard", "Fantaisie", "#F9D423", (-6, 2, 8, -6, 0, -10, 0.5), "Flotte sur les bosses"),
    "sneaker_gt": ("Basket GT", "Fantaisie", "#E63946", (5, 8, -6, -12, 6, 6, 0.3), "Rebondit, repart"),
    "sub_marine": ("Bathyscaphe", "Fantaisie", "#F4A300", (2, -14, 8, 26, -6, -16, 0.4), "Lourd, calme, inexorable"),
    "saucer": ("Soucoupe", "Fantaisie", "#9AA5B1", (10, 0, -14, -14, 14, 26, 0.4), "Glisse comme sur un coussin d'air"),
    "cheese": ("Affineur", "Fantaisie", "#F2B134", (-8, 14, 0, 10, 6, 4, 0.3), "Trapu, relances franches"),
    "shark": ("Aileron", "Fantaisie", "#4F6D8F", (10, -8, -2, 2, -2, -2, 0.2), "Chasseur des lignes droites"),
    "teapot": ("Théière", "Fantaisie", "#2A9D8F", (-10, 24, 0, 6, 8, 8, 0), "Sous pression : bondit à chaque relance"),
    "rocket": ("Fusée 51", "Fantaisie", "#D94F30", (14, 10, -18, -8, -6, 14, 0), "Pointe folle, virages héroïques"),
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


def monster(springs):
    """Monster truck : carrosserie de roads.py sur le châssis démontable, grandes roues."""
    return dict(kit=BUGGY, scale=0.72, wheel="wheel_monster", wheelRadius=6.2, wheelWidth=5.6, halfTrack=11.6, swap={"mint": springs, "navy": "black"})


# Origine de chaque modèle (bases.py) : packs Fab de Renaud, son châssis démontable, ou dessin de roads.py. radius : roue plus grande que l'origine, cm.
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
    "touring_s": drawn(3.2, 12.6, 8.2, 3.5, "wheel_mesh"),
    "pinecone": drawn(3.4, 12.0, 7.9, 3.2, "wheel_toy"),
    "schoolbus": monster("black"),
    "van_go": monster("white"),
    "firehouse": monster("red"),
    "hearse": monster("purple"),
    "apex": city(6, "Car"),
    "gravel_king": city(7, "Car"),
    "lowrider": city(3, "Car"),
    "moss": city(2, "Car", radius=3.7),
    "mastodon": city(4, "Truck", radius=6.2),
    "icebreaker": city(5, "Car", radius=6.0),
    "estafette": city(9, "Van"),
    "night_owl": variety("SportsCar", skin="SportsCar_Body", hue=0.0),
    "rally_hatch": variety("Hatchback", skin="Hatchback_BODY", hue=0.53),
    "mudlark": variety("Pickup", skin="Pickup_Body", hue=0.12, radius=4.4),
    "bulldog": variety("SUV", skin="Main", hue=0.36, radius=6.0),
}


def write():
    fits = json.loads(FIT.read_text()) if FIT.exists() else {}
    folder = ROOT / "Content" / "Cars"
    folder.mkdir(parents=True, exist_ok=True)
    for ident, (name, kind, paint, (speed, pull, grip, mass, turn, slide, drive), trait) in CARS.items():
        budget = speed + 0.35 * pull + 0.9 * grip + 0.35 * turn
        if abs(budget) > 5:
            print(f"   {ident} : budget {budget:+.1f}")
        base = dict(CLASSES[kind])
        width, _, wheel = (base.pop(key) for key in ("width", "length", "wheel"))
        base.update(mass=round(MASS[kind] * (1 + mass / 100), 3), topSpeed=round(base["topSpeed"] * (1 + speed / 100)),
                    engineForce=round(base["engineForce"] * (1 + pull / 100) * (1 + mass / 100)), brakeForce=round(base["engineForce"] * 1.15 * (1 + pull / 100) * (1 + mass / 100)),
                    springStiffness=round(base["springStiffness"] * (1 + mass / 100), 1), springDamping=round(base["springDamping"] * (1 + mass / 100), 2),
                    gripFront=round(base["gripFront"] * (1 + grip / 100), 3), gripRear=round(base["gripRear"] * (1 + grip / 100 - slide / 700), 3),
                    maxSteer=round(base["maxSteer"] * (1 + turn / 200), 1), turnRate=round(3.1 * (1 + turn / 100), 2), turnGrip=round(0.9 * (1 + turn / 300), 3), steerRate=round(8 * (1 + turn / 60), 1),
                    slideGrip=round(0.75 + slide / 400, 3), stability=round(12 * (1 - slide / 80), 1), frontDrive=drive)
        # Mesures du modèle, écrites par bases.py : les roues tombent dans leurs passages.
        fit = fits.get(ident, {})
        base.update({key: fit[key] for key in ("wheelRadius", "halfWheelBase", "halfTrack") if key in fit})
        ride, bump, lock = clearance(fit)
        sag = base["mass"] * 980 / (4 * base["springStiffness"])
        rgb = {key: int(paint[i:i + 2], 16) for key, i in (("r", 1), ("g", 3), ("b", 5))}
        own = BASES.get(ident, {})
        kit = own.get("kit")
        wheel = own.get("wheel", kit["wheelName"] if kit else wheel)
        data = {"name": name, "class": kind, "trait": trait, "shell": ident, "shellHeight": round(sag - base["suspensionTravel"] + ride, 2), "suspensionShown": round(max(0, base["suspensionTravel"] - sag - ride - bump), 2), "steerShown": lock, **({"arms": True} if kit else {}),
                "wheel": wheel, "wheelWidth": fit.get("wheelWidth", width), "paint": {**rgb, "a": 255}, "chassis": base}
        (folder / f"{ident}.json").write_text(json.dumps(data, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")
    print(len(CARS), "voitures")


if __name__ == "__main__":
    write()
