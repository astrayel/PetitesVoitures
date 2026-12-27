"""Voitures de route dessinées avec forms.py : coque, pavillon, passages de roue, accessoires. Cotes en cm, sol à z = 0, roues données par cars.BASES (`drawn`)."""
import math

import numpy as np
from mathutils import Vector

import bodies
from bodies import CABIN, EGG, LOW, ROUND, ball
from forms import Body, Livery, curve

# Jeu entre le pneu et son passage, cm.
ARCH = 0.6
BOXY, SOFT = (0.12, 0.18, 0.16, 0.12), (0.2, 0.4, 0.34, 0.3)
DIGITS = {"0": ((0, 0), (1, 0), (1, 2), (0, 2), (0, 0)), "1": ((0.2, 1.6), (0.6, 2), (0.6, 0)), "2": ((0, 2), (1, 2), (1, 1), (0, 1), (0, 0), (1, 0)), "3": ((0, 2), (1, 2), (0.4, 1.1), (1, 0.9), (1, 0), (0, 0)), "4": ((0.8, 0), (0.8, 2), (0, 0.7), (1.1, 0.7)),
          "5": ((1, 2), (0, 2), (0, 1.1), (1, 1.1), (1, 0), (0, 0)), "6": ((1, 2), (0, 1.6), (0, 0), (1, 0), (1, 1.1), (0, 1.1)), "7": ((0, 2), (1, 2), (0.3, 0)), "8": ((0, 1), (0, 0), (1, 0), (1, 2), (0, 2), (0, 1), (1, 1)), "9": ((1, 1), (0, 1), (0, 2), (1, 2), (1, 0.4), (0, 0))}


def hull(car, half, rows, soft=SOFT, bulge=(0.8, 0.6), low=0.88):
    """Bas de caisse : (x, largeur, dessous, épaule, dessus[, largeur du dessus]) par section ; les ailes montent au moins jusqu'au-dessus des passages de roue."""
    if car.fit and car.fit["arches"]:
        crest = lambda x: 2 * car.fit["wheelRadius"] + ARCH + 0.5 if abs(abs(x) - car.fit["halfWheelBase"]) < 2 else 0
        rows = [(x, w, z0, max(z1, crest(x)), max(z2, crest(x) + 0.75), *top) for x, w, z0, z1, z2, *top in rows]
    car.loft([(x, half * w * low, z0, half * w, z0 + 0.45 * (z1 - z0), half * w * 0.97, z1, half * w * (top[0] if top else 0.78), z2) for x, w, z0, z1, z2, *top in rows], soft, bulge, 200)


def cabin(car, look, at, belt, roof, wide, pillars=(), soft=(0.1, 0.12, 0.35, 0.35), crown=0.3, glass="glass", rear=True, bulge=(0.1, 0.1)):
    """Pavillon et ses vitres. at : pied et haut du pare-brise, haut et pied de la lunette ; wide : demi-largeurs à la ceinture et au toit."""
    a, b, c, d = at
    index = len(car.skins)
    heights = [(a, belt + 0.15, 0.93), ((a + b) / 2, (belt + roof) / 2 + 0.15, 0.97), (b, roof, 1), ((b + c) / 2, roof + crown, 1), (c, roof, 1), ((c + d) / 2, (belt + roof) / 2 + 0.25, 0.98), (d, belt + 0.15, 0.94)]
    wall = lambda z: wide[0] + (wide[1] - wide[0]) * (z - belt) / (roof - belt)
    car.loft([(x, wide[0] * w, belt - 1.2, wide[0] * w, belt, wall(z * 0.94 + belt * 0.06) * w, z * 0.94 + belt * 0.06, wall(z) * w * 0.8, z) for x, z, w in heights], soft, bulge)
    side = lambda x, y, z: abs(y) > 0.87 * wall(z)
    front, back = (lambda t: a - 1.7 + (b - a + 1.2) * t), (lambda t: d + 1.7 + (c - d - 1.2) * t)
    low, high = belt + 0.45, roof - 0.75
    stops = [None, *pillars, None]
    for one, two in zip(stops, stops[1:]):
        look.fill("side", [(front(0) if one is None else one - 0.35, low), (front(1) if one is None else one - 0.35, high), (back(1) if two is None else two + 0.35, high), (back(0) if two is None else two + 0.35, low)], glass, side, [index])
    inner = lambda x, y, z: (abs(y) < 0.84 * wall(z)) & (z > belt + 0.4)
    look.fill("top", [(a + 3, 0), (a + 3, 20), (b + 0.5, 20), (b + 0.5, 0)], glass, inner, [index])
    if rear:
        look.fill("top", [(d - 3, 0), (d - 3, 20), (c - 0.5, 20), (c - 0.5, 0)], glass, inner, [index])


def number(look, text, x, z, size=2.0, skin=LOW, disc="white"):
    """Numéro de course sur les deux flancs, lisible de chaque côté."""
    if disc:
        look.fill("side", [(x + size * 1.5 * math.cos(k * math.pi / 16), z + size * 1.5 * math.sin(k * math.pi / 16)) for k in range(32)], disc, lambda x, y, z: abs(y) > 5, [skin])
    for way in (1, -1):
        for k, digit in enumerate(text):
            left = (k - len(text) / 2) * 0.95 + 0.17
            look.line("side", [(x - way * (left + u * 0.6) * size, z + (v - 1) * 0.75 * size) for u, v in DIGITS[digit]], lambda x, y, z, way=way: y * way > 5, [skin], width=size * 0.3)


def doors(look, at, low, belt, skin=LOW, top=True, **options):
    """Joints : portes entre deux abscisses, capot et malle devant et derrière."""
    front, *others = at
    look.line("side", [(front, belt), (front + 0.2, low), (others[-1], low), (others[-1], belt)], lambda x, y, z: abs(y) > 5, [skin], **options)
    for x in others[:-1]:
        look.line("side", [(x, belt), (x, low)], lambda x, y, z: abs(y) > 5, [skin], **options)


def lids(look, front, rear, half):
    """Joints du capot et de la malle, vus de dessus : (x avant, x arrière)."""
    for x0, x1 in filter(None, (front, rear)):
        look.line("top", [(x0, 0), (x0, half * 0.9), (x1, half), (x1, 0)], lambda x, y, z: z > 6, [LOW])


def mirrors(car, x, y, z, trim="paint"):
    car.tube([(x, y - 1.0, z - 0.7), (x + 0.1, y, z)], 0.18, "black", mirror=True)
    car.turned([(0.05, -0.75), (0.55, -0.5), (0.8, 0.1), (0.75, 0.45), (0.1, 0.45)], (x + 0.1, y + 0.55, z + 0.1), (-1, 0, 0), trim, True, 24)


def bumper(car, x, y, z, trim="chrome", radius=0.5, wrap=3.0):
    """Pare-chocs tubulaire ; x < 0 : à l'arrière."""
    way = 1 if x > 0 else -1
    half = [(x - way * wrap, y, z), (x - way * 0.8, y * 0.93, z), (x, y * 0.6, z)]
    car.tube([*half, (x + way * 0.3, 0, z), *[(a, -b, c) for a, b, c in half[::-1]]], radius, trim)


def fender(car, path, y, width, trim="paint", crown=0.55, thick=0.18):
    """Aile séparée : bande bombée qui suit `path` (x, z), à |y|, des deux côtés."""
    path = np.array(path, float)
    knots = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    line = curve(knots, path, np.linspace(0, knots[-1], 40))
    along = np.gradient(line, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    up = np.stack([-along[:, 1], along[:, 0]], 1)
    up *= np.sign(np.sum(up * (line - line.mean(0) + [0, 4]), axis=1).mean())
    across = np.linspace(-1, 1, 13)
    drop = -crown * np.abs(across) ** 2.6
    ring = [(t * width / 2, h) for t, h in zip(across, drop)] + [(t * width / 2 * 0.95, h - thick) for t, h in zip(across[::-1], drop[::-1])]
    points = [(p[0] + n[0] * h, y + s, p[1] + n[1] * h) for p, n in zip(line, up) for s, h in ring]
    count = len(ring)
    faces = [(i * count + k, i * count + (k + 1) % count, (i + 1) * count + (k + 1) % count, (i + 1) * count + k) for i in range(len(line) - 1) for k in range(count)]
    faces += [tuple(range(count)), tuple(range((len(line) - 1) * count, len(line) * count))]
    car.solid(points, faces, trim, mirror=True)


def arc(x, z, radius, start, end, count=9):
    return [(x + radius * math.cos(math.radians(a)), z + radius * math.sin(math.radians(a))) for a in np.linspace(start, end, count)]


def face(look, side, finish, *outlines, skin=LOW, x=14):
    """Formes peintes sur la face avant (side = 1) ou arrière (-1)."""
    for outline in outlines:
        look.fill("face", outline, finish, lambda px, py, pz: px * side > x, [skin])


def box(y0, z0, y1, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


# Rallye

def snowdrift(car):
    """Coupé de rallye à coffre fuyant, quatre longue-portée."""
    look = Livery()
    hull(car, 9.9, [(20.4, 0.80, 2.6, 5.6, 6.4), (18.6, 0.93, 2.0, 6.3, 7.4), (12.5, 1.0, 1.8, 7.4, 8.4), (6, 0.96, 1.8, 7.5, 9.0), (-6, 0.96, 1.8, 7.8, 9.2), (-12.5, 1.0, 1.9, 8.0, 9.1), (-18.6, 0.93, 2.4, 7.8, 8.7), (-20.2, 0.84, 3.0, 7.2, 8.0)])
    cabin(car, look, (8.2, 2.4, -5.0, -17.0), 8.6, 13.4, (8.0, 6.1), (-3.4,))
    for y in (1.9, 4.9):
        car.lamp((21.4, y, 6.0), (1, 0, 0), 1.35)
    bumper(car, 21.0, 8.0, 3.6, "black", 0.4)
    car.wing(-17.4, 10.2, 15, 3.6, "paint", "paint", tilt=12, plate=(-1.6, 0.8))
    mirrors(car, 5.4, 8.6, 9.8)
    face(look, 1, "black", box(0, 4.6, 7.0, 6.8))
    face(look, -1, "tail", box(4.4, 5.6, 7.6, 7.0))
    face(look, -1, "black", box(0, 5.6, 4.2, 7.0), box(0, 2.6, 8, 3.8))
    for y0, y1, finish in ((0.6, 1.5, "blue"), (1.8, 2.7, "red")):
        look.fill("top", [(24, y0), (24, y1), (-24, y1), (-24, y0)], finish, lambda x, y, z: (z > 6.6) & ((x > 8.4) | (z > 13.3) | (x < -16.8)))
        look.fill("side", [(24, 3.4 + y0), (24, 3.4 + y1), (-24, 3.4 + y1), (-24, 3.4 + y0)], finish, lambda x, y, z: abs(y) > 6, [LOW])
    number(look, "32", -0.6, 5.6)
    doors(look, (4.8, -3.8), 2.8, 9.2)
    lids(look, (18.0, 8.6), None, 7.0)
    return look


def tarmac_fox(car):
    """Voiture de rallye basse et large, aileron à deux étages."""
    look = Livery()
    hull(car, 10.4, [(21, 0.80, 1.6, 4.2, 5.0), (19, 0.94, 1.4, 5.4, 6.4), (12.5, 1.0, 1.4, 7.6, 8.3, 0.84), (6, 0.9, 1.5, 7.2, 8.6), (-5, 0.9, 1.5, 7.6, 9.0), (-12.5, 1.0, 1.5, 8.8, 9.6, 0.84), (-17.4, 0.97, 2.0, 8.4, 9.4), (-19, 0.9, 2.8, 7.8, 8.8)], SOFT)
    cabin(car, look, (9.6, 3.0, -8.6, -17.4), 8.4, 13.4, (8.2, 6.0), (-0.6, -8.0))
    car.loft([(4.4, 1.2, 12.8, 1.8, 13.2, 1.7, 14.4, 1.1, 14.9), (1, 1.3, 12.8, 1.9, 13.2, 1.7, 14.3, 1.1, 14.8), (-4, 0.7, 12.8, 1.1, 13.2, 0.9, 13.7, 0.5, 14.0)], ROUND, (-0.6, 0.3), 40)
    car.wing(-16.0, 15.6, 17, 4.4, "black", "paint", "paint", 8, (-3.4, 1.2))
    car.wing(-17.0, 12.8, 16, 3.2, "black", "black", tilt=6, plate=(-0.4, 0.4))
    car.plate([(-14.4, 9.4), (-16.2, 9.4), (-19.0, 15.6), (-17.0, 15.6)], 4.6, 5.0, "black", mirror=True)
    car.plate([(22.2, 9.4), (22.2, 0), (22.2, -9.4), (17, -10.2), (17, 10.2)], 1.2, 1.55, "black", "z")
    mirrors(car, 6.6, 8.9, 9.6, "black")
    look.fill("face", [(4.0, 4.9), (8.2, 5.8), (8.6, 6.9), (4.4, 5.9)], "lamp", lambda x, y, z: x > 15, [LOW])
    face(look, 1, "black", [(0, 2.0), (7.4, 2.0), (6.2, 4.2), (0, 4.2)])
    face(look, -1, "tail", [(5.0, 7.0), (9.0, 7.2), (9.0, 8.4), (6.0, 8.0)])
    face(look, -1, "black", box(0, 2.6, 7.6, 5.2))
    look.fill("side", [(9.0, 6.6), (7.2, 4.0), (6.0, 4.0), (7.6, 6.6)], "black", lambda x, y, z: abs(y) > 6, [LOW])
    look.fill("side", [(-5.4, 7.6), (-7.0, 4.4), (-8.0, 4.4), (-7.0, 7.6)], "black", lambda x, y, z: abs(y) > 6, [LOW])
    look.fill("side", [(24, 0), (24, 3.0), (2, 3.0), (-8, 8), (-24, 12), (-24, 9.0), (-10, 5), (-2, 0)], "white", lambda x, y, z: abs(y) > 6, [LOW])
    look.fill("top", [(24, 0), (24, 2.0), (9, 4.4), (9, 0)], "white", lambda x, y, z: z > 5, [LOW])
    look.fill("top", [(24, 0), (24, 1.2), (9, 3.0), (9, 0)], "black", lambda x, y, z: z > 5, [LOW])
    number(look, "7", 1.6, 5.6)
    doors(look, (5.6, -0.8, -7.4), 2.4, 8.8)
    return look


def group_b(car):
    """Groupe B carrée : ailes élargies, bavette, aileron haut."""
    look = Livery()
    hull(car, 10.0, [(19.6, 0.90, 2.4, 6.2, 7.0, 0.86), (18.4, 0.92, 1.8, 7.0, 7.6, 0.86), (12, 0.92, 1.7, 7.4, 8.2, 0.86), (6, 0.88, 1.7, 7.8, 8.8, 0.86), (-6, 0.88, 1.7, 8.0, 9.0, 0.86), (-12, 0.92, 1.8, 8.2, 9.2, 0.86), (-17.6, 0.92, 2.2, 8.2, 9.2, 0.86), (-18.6, 0.9, 2.8, 7.8, 8.8, 0.86)], BOXY, (0.3, 0.3))
    cabin(car, look, (7.8, 3.8, -9.4, -14.4), 8.6, 13.8, (8.0, 6.8), (-2.6,), BOXY)
    for x, back in ((car.fit["halfWheelBase"], 15.6), (-car.fit["halfWheelBase"], 0)):
        car.loft([(x + 6.6, 8.6, 4.4, 9.4, 5.2, 9.2, 6.0, 8.4, 6.4), (x + 4.6, 8.6, 2.4, 10.8, 3.4, 10.6, 7.8, 8.6, 8.7), (x, 8.6, 2.0, 11.0, 3.0, 10.8, 8.8, 8.6, 9.6), (x - 4.6, 8.6, 2.4, 10.8, 3.4, 10.6, 7.8, 8.6, 8.7), (x - 6.6, 8.6, 4.4, 9.4, 5.2, 9.2, 6.0, 8.4, 6.4)], BOXY, (0.1, 0.1), 60)
    car.wing(-13.8, 17.2, 17, 4.2, "black", "black", tilt=8, plate=(-3.6, 1.0))
    car.plate([(-13.6, 9.0), (-16.2, 9.0), (-17.4, 17.0), (-15.0, 17.2)], 5.6, 6.1, "black", mirror=True)
    car.plate([(19.0, 3.2), (21.4, 1.0), (21.8, 1.0), (20.0, 3.6)], -9.2, 9.2, "black")
    car.plate([(16.6, 8.0), (11.0, 8.4), (11.0, 9.2), (15.8, 8.8)], -3.6, 3.6, "paint", bevel=0.25)
    for y in (2.0, 4.8):
        car.turned([(1.2, -0.9), (1.35, 0), (1.3, 0.35), (1.0, 0.45), (0.1, 0.6)], (20.4, y, 7.3), (1, 0, 0), "lamp", True, 28)
    mirrors(car, 5.6, 8.5, 9.8, "black")
    face(look, 1, "black", box(0, 4.8, 8.0, 6.6))
    face(look, 1, "lamp", box(4.6, 5.0, 7.6, 6.4))
    face(look, -1, "tail", box(4.8, 6.0, 8.2, 7.4))
    face(look, -1, "black", box(0, 6.0, 4.6, 7.4), box(0, 2.6, 8, 4.4))
    for z, finish in ((2.0, "red"), (3.1, "orange"), (4.2, "white")):
        look.fill("side", [(24, z), (24, z + 1.0), (-24, z + 1.0), (-24, z)], finish, lambda x, y, z: abs(y) > 6, [LOW, 2, 3])
    look.fill("top", [(24, 0), (24, 3.4), (8, 3.4), (8, 0)], "white", lambda x, y, z: z > 7, [LOW])
    number(look, "5", -0.6, 6.0)
    doors(look, (5.0, -2.8), 2.2, 9.0)
    lids(look, (17.8, 8.2), None, 7.4)
    return look


def alpine_goat(car):
    """Berlinette à moteur arrière : basse, galbée, quatre phares, ouïes."""
    look = Livery()
    hull(car, 9.2, [(19.6, 0.62, 2.8, 4.8, 5.4), (17.8, 0.84, 1.8, 5.8, 6.7), (12, 1.0, 1.6, 7.0, 7.9, 0.72), (5, 0.93, 1.6, 6.6, 7.8), (-5, 0.94, 1.6, 7.0, 8.2), (-11.6, 1.02, 1.7, 7.9, 8.9, 0.72), (-17, 0.92, 2.2, 7.0, 8.2), (-19, 0.78, 3.0, 6.2, 7.2)], EGG, (1.0, 0.8))
    cabin(car, look, (7.4, 1.8, -3.4, -14.8), 7.7, 12.0, (7.3, 5.2), (-3.4,), SOFT)
    car.lamp((18.2, 6.2, 5.6), (1, 0.1, 0.1), 1.3)
    car.lamp((19.5, 3.2, 5.0), (1, 0.05, 0.1), 1.15, "yellow")
    bumper(car, 20.4, 5.4, 3.4, "chrome", 0.3, 2.4)
    bumper(car, -20.0, 6.6, 3.8, "chrome", 0.3, 2.4)
    for y in (1.0, 2.4):
        car.turned([(0.6, 0), (0.62, 1.6), (0.45, 1.6), (0.42, 0.4)], (-18.8, y, 2.6), (-1, 0, 0), "chrome", False, 20)
    mirrors(car, 5.0, 7.9, 8.8, "chrome")
    for k in range(6):
        look.fill("top", [(-13.2 - k * 0.75, 0), (-13.2 - k * 0.75, 4.2), (-13.6 - k * 0.75, 4.2), (-13.6 - k * 0.75, 0)], "black", lambda x, y, z: z > 7)
    look.fill("top", [(24, 0), (24, 1.2), (-24, 1.2), (-24, 0)], "white", lambda x, y, z: (z > 5.6) & ((x > 6) | (z > 11.9)))
    look.fill("side", [(-5.0, 7.0), (-7.4, 7.2), (-7.6, 5.4), (-5.6, 5.2)], "black", lambda x, y, z: abs(y) > 5, [LOW])
    face(look, -1, "tail", [(5.0 + 0.75 * math.cos(k * 0.4), 5.6 + 0.75 * math.sin(k * 0.4)) for k in range(16)])
    number(look, "18", 0.6, 4.6, 1.6)
    doors(look, (4.6, -3.6), 2.4, 8.0)
    lids(look, (17.4, 7.6), None, 5.6)
    return look


def ember(car):
    """Voiture de rallycross : très large, lame profonde, double aileron."""
    look = Livery()
    hull(car, 10.8, [(19.8, 0.80, 1.8, 5.4, 6.2), (18.2, 0.94, 1.5, 6.6, 7.4), (12.5, 1.0, 1.4, 8.2, 8.8, 0.86), (6.5, 0.87, 1.5, 7.8, 9.0), (-5, 0.87, 1.5, 8.2, 9.4), (-12.5, 1.0, 1.5, 9.0, 9.8, 0.86), (-17.6, 0.96, 2.0, 8.8, 9.8), (-19, 0.9, 2.8, 8.2, 9.2)], (0.12, 0.25, 0.22, 0.25))
    cabin(car, look, (8.8, 3.2, -9.4, -16.4), 8.8, 14.4, (8.3, 6.6), (-1.2, -8.6))
    car.wing(-15.6, 17.4, 19, 4.6, "black", "black", "paint", 10, (-4.4, 1.4))
    car.wing(-16.6, 14.4, 17, 3.4, "paint", "black", tilt=8, plate=(-0.4, 0.4))
    car.plate([(-14.0, 9.8), (-16.2, 9.6), (-19.0, 17.4), (-16.6, 17.4)], 5.0, 5.4, "black", mirror=True)
    car.plate([(22.4, 9.6), (22.8, 0), (22.4, -9.6), (16.6, -10.6), (16.6, 10.6)], 1.0, 1.4, "black", "z")
    car.plate([(22.0, 1.2), (19.0, 1.2), (19.6, 4.6), (20.6, 4.6)], 9.0, 9.3, "black", mirror=True)
    car.loft([(3.6, 1.4, 13.8, 2.0, 14.2, 1.9, 15.6, 1.2, 16.0), (0, 1.5, 13.8, 2.1, 14.2, 1.9, 15.4, 1.2, 15.8), (-5, 0.8, 13.8, 1.2, 14.2, 1.0, 14.7, 0.6, 15.0)], ROUND, (-0.6, 0.3), 40)
    mirrors(car, 6.0, 9.0, 10.0, "black")
    for y in (3.0, 4.6):
        car.turned([(0.85, 0), (0.88, 1.4), (0.65, 1.4), (0.6, 0.4)], (-18.8, y, 3.0), (-1, 0, 0), "chrome", False, 24)
    look.fill("face", [(4.6, 6.0), (8.4, 6.6), (8.6, 7.6), (5.0, 7.0)], "lamp", lambda x, y, z: x > 15, [LOW])
    face(look, 1, "black", [(0, 1.8), (7.6, 1.8), (7.0, 4.8), (0, 4.8)], [(0, 5.5), (3.8, 5.6), (4.2, 6.4), (0, 6.3)])
    face(look, -1, "tail", [(5.4, 7.6), (9.4, 7.6), (9.4, 8.8), (5.8, 8.8)])
    face(look, -1, "black", box(0, 2.4, 8.4, 5.4))
    look.fill("side", [(20, 1), (10, 6.4), (12, 6.4), (2, 11), (-2, 11), (7, 7.0), (5, 7.0), (12, 1)], "orange", lambda x, y, z: abs(y) > 5, [LOW])
    look.fill("side", [(12, 1), (3, 6.4), (5, 6.4), (-3, 11), (-5, 11), (1, 7.0), (-1, 7.0), (7, 1)], "yellow", lambda x, y, z: abs(y) > 5, [LOW])
    look.fill("top", [(14.6, 1.2), (14.6, 4.0), (12.0, 4.4), (12.0, 1.2)], "black", lambda x, y, z: z > 7, [LOW])
    number(look, "9", -3.4, 5.8)
    doors(look, (5.2, -1.4, -7.4), 2.4, 9.2)
    return look


# Piste

def stiletto(car):
    """Prototype d'endurance fermé : bulle, dérive centrale, aileron pleine largeur."""
    look = Livery()
    hull(car, 10.6, [(23, 0.62, 1.2, 2.4, 3.0), (20.5, 0.9, 1.1, 3.8, 4.6), (14, 1.0, 1.1, 6.6, 7.4, 0.84), (8, 0.96, 1.2, 5.0, 6.0, 0.8), (0, 0.94, 1.2, 4.8, 6.0, 0.8), (-7, 0.98, 1.2, 5.6, 6.8, 0.82), (-14, 1.0, 1.2, 6.8, 7.6, 0.84), (-20, 0.96, 2.0, 6.0, 6.8, 0.84), (-22, 0.92, 3.0, 5.4, 6.2, 0.84)], SOFT, (0.5, 0.4))
    car.loft([(12, 1.6, 4.6, 3.0, 5.4, 2.4, 6.0, 1.2, 6.3), (7, 3.6, 4.6, 5.2, 6.4, 4.0, 9.2, 2.0, 10.2), (1, 4.2, 4.6, 5.8, 6.8, 4.4, 10.8, 2.4, 11.9), (-5, 3.8, 4.6, 5.2, 6.8, 3.8, 10.4, 1.9, 11.4), (-14, 2.0, 4.6, 3.0, 6.4, 2.0, 8.4, 0.9, 9.0), (-21, 0.8, 4.6, 1.4, 5.8, 0.9, 6.8, 0.4, 7.2)], EGG, (0.4, 0.3))
    car.plate([(-3, 11.0), (-14.6, 12.2), (-21.6, 12.2), (-21.0, 6.0), (-12, 7.0)], -0.16, 0.16, "paint")
    car.wing(-18.8, 11.4, 20.4, 4.6, "black", "paint", "black", 6, (-4.6, 1.0))
    for y in (6.0,):
        car.tube([(-17.0, y, 6.4), (-18.6, y, 12.6), (-20.4, y, 12.4)], 0.3, "black", mirror=True)
    car.plate([(24.0, 7.0), (24.8, 0), (24.0, -7.0), (18, -10.2), (18, 10.2)], 0.85, 1.15, "black", "z")
    mirrors(car, 9.4, 8.6, 8.4)
    look.fill("side", [(8.8, 6.6), (4.6, 10.0), (-1.0, 10.8), (-2.2, 6.8)], "glass", lambda x, y, z: abs(y) > 2.6, [CABIN])
    look.fill("top", [(10.6, 0), (9.6, 3.0), (3.6, 4.4), (3.0, 0)], "glass", lambda x, y, z: z > 6.0, [CABIN])
    look.fill("top", [(19.6, 5.6), (18.8, 8.6), (16.4, 9.0), (18.0, 5.8)], "lamp", lambda x, y, z: z > 4, [LOW])
    face(look, -1, "tail", box(6.8, 5.0, 9.4, 5.8))
    face(look, -1, "black", box(0, 2.6, 9.4, 4.8))
    look.fill("top", [(26, 0), (26, 2.0), (11, 2.6), (11, 0)], "white", lambda x, y, z: z > 2.4, [LOW])
    look.fill("side", [(12, 0), (9, 6), (6, 6), (9, 0)], "black", lambda x, y, z: abs(y) > 6, [LOW])
    look.fill("side", [(6, 0), (4, 6), (-24, 6), (-24, 3.4), (-6, 3.4), (-4, 0)], "white", lambda x, y, z: abs(y) > 6, [LOW])
    for k in range(5):
        look.fill("top", [(15.6 - k * 0.8, 6.8), (15.6 - k * 0.8, 9.0), (15.2 - k * 0.8, 9.0), (15.2 - k * 0.8, 6.8)], "black", lambda x, y, z: z > 6.4, [LOW])
    number(look, "8", 0.4, 3.6, 1.5)
    return look


def needle(car):
    """Fuselage de record : goutte d'eau basse, petite dérive."""
    look = Livery()
    hull(car, 9.6, [(28, 0.14, 2.2, 2.9, 3.2), (24, 0.52, 1.2, 4.0, 4.8), (17, 0.88, 1.0, 5.6, 6.8), (10, 1.0, 1.0, 6.6, 8.0, 0.72), (0, 1.0, 1.0, 6.8, 8.4, 0.72), (-10, 0.98, 1.0, 6.6, 8.0, 0.72), (-20, 0.72, 1.4, 5.6, 6.8), (-27, 0.36, 2.4, 4.8, 5.6), (-30, 0.14, 3.2, 4.4, 4.8)], EGG, (0.5, 0.3))
    car.loft([(9, 0.8, 7.0, 1.6, 7.8, 1.3, 8.3, 0.6, 8.6), (4, 2.2, 7.0, 3.4, 8.4, 2.6, 10.2, 1.3, 11.0), (0, 2.4, 7.0, 3.6, 8.6, 2.8, 10.8, 1.4, 11.7), (-8, 1.8, 7.0, 2.6, 8.4, 1.9, 9.8, 0.9, 10.5), (-20, 0.4, 5.6, 0.8, 6.8, 0.6, 7.6, 0.3, 8.0)], EGG, (0.3, 0.3))
    car.plate([(-14, 8.0), (-22.6, 14.6), (-28.6, 15.2), (-27.4, 5.0), (-20, 6.0)], -0.2, 0.2, "paint", bevel=0.12)
    look.fill("side", [(7.6, 8.2), (3.0, 10.6), (-1.2, 10.8), (-2.8, 8.6)], "glass", lambda x, y, z: abs(y) > 0.9, [CABIN])
    look.fill("top", [(8.2, 0), (7.4, 1.2), (2.6, 2.6), (1.8, 0)], "glass", lambda x, y, z: z > 8.0, [CABIN])
    look.fill("top", [(30, 0), (30, 1.1), (-32, 1.1), (-32, 0)], "red", lambda x, y, z: z > 3, [LOW])
    look.fill("side", [(32, 2.7), (32, 3.3), (-32, 3.9), (-32, 3.3)], "red", skins=[LOW])
    look.fill("side", [(32, 0), (32, 1.8), (-32, 2.4), (-32, 0)], "black", skins=[LOW])
    look.fill("face", [(0, 2.4), (1.2, 2.4), (1.0, 3.2), (0, 3.4)], "black", lambda x, y, z: x > 26, [LOW])
    number(look, "51", 0, 5.4, 1.6, disc="yellow")
    for x in (18, 6, -6, -19):
        look.line("side", [(x, 0), (x, 12)], skins=[LOW])
    return look


def drift_koi(car):
    """Coupé de drift : ailes boulonnées, becquet, grand aileron."""
    look = Livery()
    hull(car, 10.2, [(21, 0.80, 1.5, 4.6, 5.4), (19, 0.94, 1.3, 5.6, 6.6), (12.5, 0.98, 1.3, 6.8, 7.8, 0.84), (6, 0.9, 1.4, 7.0, 8.3), (-6, 0.9, 1.4, 7.4, 8.7), (-12.5, 0.99, 1.4, 7.8, 8.9, 0.84), (-18.6, 0.93, 1.8, 7.8, 8.8), (-20.4, 0.86, 2.6, 7.4, 8.5)])
    cabin(car, look, (8.4, 2.0, -5.4, -13.6), 8.1, 12.6, (8.2, 5.9), (-4.2,))
    for x in (car.fit["halfWheelBase"], -car.fit["halfWheelBase"]):
        fender(car, arc(x, car.fit["wheelRadius"], car.fit["wheelRadius"] + 1.2, 4, 176), 9.7, 2.0, "paint", 0.35)
        for a in (25, 60, 95, 130, 160):
            r = car.fit["wheelRadius"] + 1.5
            car.turned([(0.24, -0.1), (0.24, 0.12), (0.1, 0.18)], (x + r * math.cos(math.radians(a)), 9.5, car.fit["wheelRadius"] + r * math.sin(math.radians(a)) - 0.35), (math.cos(math.radians(a)), 0.3, math.sin(math.radians(a))), "alloy", True, 12)
    car.plate([(-18.2, 8.6), (-21.6, 10.2), (-21.8, 9.9), (-19.8, 8.2)], -8.0, 8.0, "paint", bevel=0.12)
    car.wing(-17.4, 13.8, 18.4, 4.4, "black", "black", tilt=10, plate=(-1.0, 1.0))
    car.plate([(-16.4, 8.6), (-18.0, 8.6), (-20.0, 13.8), (-18.4, 14.0)], 5.0, 5.4, "alloy", mirror=True)
    car.plate([(22.4, 8.6), (22.8, 0), (22.4, -8.6), (17.4, -10.0), (17.4, 10.0)], 0.9, 1.25, "black", "z")
    car.turned([(1.0, 0), (1.05, 2.0), (0.8, 2.0), (0.75, 0.4)], (-19.6, 5.4, 2.6), (-1, 0, 0.08), "chrome", True, 24)
    mirrors(car, 5.4, 8.9, 9.2)
    look.fill("face", [(4.8, 4.8), (8.2, 5.2), (8.4, 6.2), (4.6, 5.9)], "lamp", lambda x, y, z: x > 15, [LOW])
    face(look, 1, "black", [(0, 1.8), (6.6, 1.8), (6.0, 4.0), (0, 4.0)], box(0, 4.8, 4.2, 5.5))
    face(look, -1, "tail", [(5.6 + 0.9 * math.cos(k * 0.4), 6.6 + 0.9 * math.sin(k * 0.4)) for k in range(16)], [(7.8 + 0.7 * math.cos(k * 0.4), 6.6 + 0.7 * math.sin(k * 0.4)) for k in range(16)])
    # Taches de carpe koï.
    rng = np.random.default_rng(4)
    for x, y, r in ((15, 2.4, 3.2), (8.6, 6.0, 2.4), (-15.6, 4.6, 2.8), (0.4, 1.6, 2.8), (-9.6, 7.4, 2.0)):
        turn = rng.uniform(0, math.tau, 3)
        spots = [(math.cos(a) * r * s, math.sin(a) * r * s) for a in np.linspace(0, math.tau, 48, endpoint=False) for s in [1 + 0.18 * math.sin(2 * a + turn[0]) + 0.12 * math.sin(3 * a + turn[1]) + 0.05 * math.sin(5 * a + turn[2])]]
        painted = lambda x, y, z: (z > 12.5) | (z > 6) & ((x > 8.6) | (x < -13.8))
        look.fill("top", [(x + u * 1.3, y + v) for u, v in spots], "white", painted, twin=False)
        look.fill("top", [(x - 2 - u, -y * 0.8 + v * 0.8) for u, v in spots], "white", painted, twin=False)
    look.fill("side", [(24, 0), (24, 2.6), (6, 3.0), (-4, 5.4), (-24, 6.2), (-24, 0)], "white", lambda x, y, z: abs(y) > 6, [LOW])
    doors(look, (5.0, -4.6), 2.2, 8.6)
    lids(look, (18.4, 8.6), (-14.0, -20.0), 7.0)
    return look


def comet(car):
    """Hypercar électrique lisse : bulle, rampes lumineuses, aileron actif."""
    look = Livery()
    hull(car, 10.4, [(21.6, 0.70, 1.4, 3.2, 4.0), (19.4, 0.92, 1.1, 4.6, 5.6), (13, 1.0, 1.1, 6.6, 7.4, 0.82), (6, 0.88, 1.2, 6.0, 7.2), (-3, 0.88, 1.2, 6.4, 7.8), (-13, 1.02, 1.2, 7.8, 8.8, 0.82), (-19, 0.94, 1.8, 7.4, 8.4), (-21.4, 0.86, 3.2, 6.8, 7.8)], EGG, (0.9, 0.5))
    car.loft([(13.6, 2.2, 5.4, 4.4, 6.2, 3.4, 6.8, 1.6, 7.1), (7, 4.8, 5.4, 6.8, 7.0, 5.2, 9.8, 2.8, 10.7), (0, 5.4, 5.6, 7.4, 7.6, 5.6, 11.0, 3.0, 12.0), (-7, 5.0, 5.8, 6.8, 8.0, 5.0, 10.6, 2.6, 11.5), (-18, 3.0, 6.0, 4.4, 7.6, 3.0, 8.8, 1.4, 9.4)], EGG, (0.5, 0.4))
    car.wing(-18.6, 11.0, 17, 3.8, "paint", "black", tilt=10, plate=(-0.4, 0.5))
    car.tube([(-17.0, 4.4, 8.0), (-18.6, 4.4, 9.6), (-20.4, 4.4, 11.2)], 0.4, "alloy", mirror=True)
    mirrors(car, 7.6, 8.0, 8.2, "black")
    look.fill("top", [(12.4, 0), (11.0, 3.6), (5.6, 5.0), (-4.6, 4.6), (-5.6, 0)], "glass", lambda x, y, z: z > 6.8, [CABIN])
    look.fill("side", [(9.0, 7.6), (4.6, 9.8), (-3.4, 10.8), (-9.0, 9.4), (-5.6, 8.0)], "glass", lambda x, y, z: abs(y) > 3.6, [CABIN])
    face(look, 1, "lamp", [(0, 4.05), (8.6, 4.7), (8.6, 5.05), (0, 4.4)], x=12)
    face(look, -1, "tail", [(0, 7.0), (9.4, 6.8), (9.4, 7.3), (0, 7.5)])
    face(look, -1, "black", [(0, 2.4), (7.4, 2.4), (8.4, 5.4), (0, 6.0)])
    face(look, 1, "black", [(3.4, 1.9), (8.0, 1.9), (8.2, 3.4), (4.6, 3.0)])
    look.fill("side", [(8, 1.0), (8, 2.6), (-5, 3.2), (-8.4, 7.6), (-10, 7.0), (-8.4, 1.0)], "black", lambda x, y, z: abs(y) > 5, [LOW])
    look.fill("side", [(8, 2.6), (8, 2.95), (-4.8, 3.6), (-7.6, 7.4), (-8.1, 7.5), (-5, 3.2)], "white", lambda x, y, z: abs(y) > 5, [LOW])
    look.fill("top", [(20, 5.2), (13, 6.6), (13, 7.4), (20, 5.8)], "black", lambda x, y, z: z > 4.6, [LOW])
    doors(look, (6.4, -4.4), 3.4, 7.0)
    return look


def clubman(car):
    """Barquette de club : capot long, ailes de moto, arceau, échappement latéral."""
    look = Livery()
    r, base, track = (car.fit[key] for key in ("wheelRadius", "halfWheelBase", "halfTrack"))
    hull(car, 5.6, [(19.4, 0.56, 2.4, 4.4, 5.0), (17, 0.76, 1.6, 5.6, 6.4), (8, 0.98, 1.4, 6.8, 7.9), (3, 1.04, 1.4, 7.2, 8.4), (-6, 1.08, 1.4, 6.6, 7.6), (-14, 1.0, 1.6, 7.0, 8.2), (-17.4, 0.84, 2.4, 6.4, 7.4)], SOFT, (1.0, 0.8))
    fender(car, arc(base, r, r + 0.9, 25, 165), track, 4.0)
    fender(car, [*arc(-base, r, r + 1.0, 195, 40), (-base + 4.6, 4.6), (-base + 5.2, 3.2)], track - 0.4, 5.2, crown=0.8)
    for z in (r + 0.6, r - 0.9):
        car.tube([(base - 2.6, 3.6, z), (base, track - 1.2, z)], 0.24, "chrome", mirror=True)
        car.tube([(base + 2.0, 3.0, z), (base, track - 1.2, z)], 0.24, "chrome", mirror=True)
    for x in (-0.8,):
        car.plate([(x + 3.2, 5.6), (x - 3.4, 5.6), (x - 4.6, 10.6), (x - 3.4, 11.0), (x - 1.8, 7.4), (x + 3.2, 6.8)], 0.7, 4.4, "gum", mirror=True, bevel=0.5)
    car.tube([(-6.4, 4.8, 6.4), (-6.8, 4.4, 12.4), (-6.8, 3.0, 13.6), (-6.8, 0, 13.8), (-6.8, -3.0, 13.6), (-6.8, -4.4, 12.4), (-6.4, -4.8, 6.4)], 0.42, "chrome")
    car.tube([(-6.8, 3.4, 13.2), (-13.0, 3.4, 8.0)], 0.32, "chrome", mirror=True)
    car.plate([(4.6, 8.0), (4.2, 8.0), (3.4, 10.4), (3.8, 10.4)], -4.8, 4.8, "glass", bevel=0.05)
    car.turned([(1.55, -0.18), (1.75, 0), (1.55, 0.18), (1.38, 0)], (2.0, 2.4, 9.0), (-0.9, 0, 0.45), "black", sides=36)
    for k in range(4):
        car.tube([(11.6 - k * 1.5, -4.9, 6.0), (11.0 - k * 1.5, -6.2, 5.4), (9.6 - k * 1.5, -6.7, 4.0), (6.6 - k * 0.6, -6.8, 3.6)], 0.34, "chrome")
    car.tube([(8, -6.8, 3.6), (-9.4, -6.8, 3.4)], 0.72, "chrome")
    car.lamp((15.4, 6.0, 7.6), (1, 0, 0), 1.5)
    car.tube([(14.6, 3.4, 6.4), (14.8, 6.0, 6.4)], 0.28, "chrome", mirror=True)
    look.fill("top", [(3.0, 0), (2.8, 4.4), (-5.6, 4.6), (-6.0, 0)], "black", lambda x, y, z: z > 5.6, [LOW])
    face(look, 1, "black", [(0, 3.0), (2.6, 3.2), (2.8, 5.0), (0, 5.4)])
    look.fill("top", [(22, 0), (22, 1.2), (3.2, 1.8), (3.2, 0)], "yellow", lambda x, y, z: z > 5.2, [LOW])
    for k in range(7):
        look.fill("top", [(14.4 - k * 1.3, 2.6), (14.4 - k * 1.3, 3.9), (13.9 - k * 1.3, 3.9), (13.9 - k * 1.3, 2.6)], "black", lambda x, y, z: z > 5.8, [LOW])
    face(look, -1, "tail", box(3.2, 4.6, 4.6, 5.8))
    look.fill("side", [(-8.5, 8.0), (-8.5, 5.0), (-14.0, 5.0), (-14.0, 8.0)], "white", lambda x, y, z: abs(y) > 4, [LOW])
    return look


# Rétro

def boulevard(car):
    """Cabriolet des années 50 : ailerons, chromes, sellerie blanche."""
    look = Livery()
    hull(car, 9.8, [(22, 0.90, 3.4, 7.0, 7.8, 0.84), (19, 0.96, 2.6, 7.4, 8.4, 0.82), (12, 1.0, 2.2, 7.6, 8.8, 0.8), (6, 1.0, 2.2, 7.8, 8.8, 0.8), (-6, 1.0, 2.2, 7.8, 8.6, 0.8), (-14, 1.0, 2.4, 7.8, 8.6, 0.8), (-21, 0.94, 3.4, 7.4, 8.0, 0.8), (-23, 0.88, 4.2, 7.0, 7.6, 0.8)], (0.2, 0.3, 0.25, 0.25), (0.6, 0.5))
    car.loft([(-4, 0.1, 7.2, 0.5, 7.6, 0.5, 8.2, 0.1, 8.5), (-12, 0.2, 7.0, 0.8, 7.6, 0.7, 9.8, 0.2, 10.4), (-20, 0.2, 6.4, 0.9, 7.2, 0.7, 11.8, 0.1, 12.8), (-23.4, 0.2, 6.2, 0.9, 7.0, 0.7, 12.0, 0.1, 13.2)], ROUND, (0.3, 0.8), 70, (0, 8.6, 0))
    for z in (7.6, 9.0):
        car.turned([(0.8, -0.3), (0.8, 0.4), (0.5, 1.2), (0.05, 1.7)], (-24.0, 8.6, z), (-1, 0, 0), "tail", True, 24)
    car.plate([(6.4, 8.4), (5.9, 8.4), (3.6, 12.2), (4.0, 12.4)], -7.6, 7.6, "glass", bevel=0.05)
    car.tube([(6.0, 7.9, 8.2), (3.8, 7.7, 12.5), (3.8, 0, 12.8), (3.8, -7.7, 12.5), (6.0, -7.9, 8.2)], 0.26, "chrome", smooth=False)
    for x, y0, y1 in ((0.4, 0.5, 6.8), (-7.0, 0.0, 6.8)):
        car.plate([(x + 3.0, 7.0), (x - 2.4, 7.0), (x - 3.8, 11.2), (x - 2.4, 11.6), (x - 0.8, 8.8), (x + 3.0, 8.6)], y0, y1, "ivory", mirror=True, bevel=0.5)
    car.turned([(1.75, -0.16), (1.95, 0), (1.75, 0.16), (1.6, 0)], (3.4, 3.6, 10.0), (-0.85, 0, 0.5), "ivory", sides=36)
    for x, z in ((22.8, 4.6), (22.6, 3.4)):
        bumper(car, x, 9.0, z, "chrome", 0.5)
    for x, z in ((-24.0, 4.8), (-23.8, 3.6)):
        bumper(car, x, 8.8, z, "chrome", 0.5)
    for y in (6.0, 8.0):
        car.lamp((22.0, y, 6.9), (1, 0, 0), 0.95)
    car.tube([(20, 9.82, 6.4), (6, 10.0, 6.2), (-8, 10.0, 5.4), (-21.6, 9.4, 5.2)], 0.17, "chrome", mirror=True)
    car.tube([(20, 0, 8.75), (22.2, 0, 8.7), (23.2, 0, 9.4)], 0.22, "chrome")
    look.fill("top", [(4.6, 0), (4.6, 7.2), (-10.4, 7.2), (-11.2, 0)], "white", lambda x, y, z: z > 8.0, [LOW])
    look.fill("top", [(4.0, 0), (4.0, 6.7), (-9.8, 6.7), (-10.4, 0)], "gum", lambda x, y, z: z > 8.0, [LOW])
    look.fill("side", [(5, 6.2), (-8, 5.4), (-22, 5.2), (-22, 3.4), (-6, 3.8)], "white", lambda x, y, z: abs(y) > 6, [LOW])
    face(look, 1, "black", box(0, 5.4, 4.6, 7.0))
    for k in range(9):
        car.tube([(22.5, k * 0.55, 5.4), (22.5, k * 0.55, 7.0)], 0.1, "chrome", mirror=k > 0, smooth=False)
    doors(look, (5.4, -4.0), 3.2, 8.4)
    lids(look, (21.0, 7.0), (-12.4, -21.6), 7.2)
    return look


def muscle_68(car):
    """Coupé fastback américain : capot long, compresseur, chromes."""
    look = Livery()
    hull(car, 9.9, [(21.6, 0.92, 3.2, 6.6, 7.4, 0.86), (19.6, 0.96, 2.2, 7.0, 7.9, 0.84), (12, 0.98, 2.0, 7.2, 8.2, 0.84), (4, 0.95, 2.0, 7.4, 8.6, 0.84), (-5, 0.96, 2.0, 7.8, 9.0, 0.84), (-12, 1.02, 2.0, 8.6, 9.4, 0.84), (-19, 0.97, 2.4, 8.0, 9.0, 0.84), (-21, 0.93, 3.2, 7.4, 8.4, 0.84)], (0.15, 0.22, 0.2, 0.22), (0.4, 0.4))
    cabin(car, look, (5.4, 0.0, -5.6, -19.0), 8.5, 13.0, (8.1, 5.9), (-5.0,), (0.1, 0.12, 0.3, 0.3))
    car.solid([(12.6 + a * 2.0, b * 2.0, 9.4 + c * 1.4) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], "chrome", bevel=0.3)
    car.plate([(15.4, 10.8), (10.6, 10.8), (10.6, 12.2), (14.6, 12.6)], -2.4, 2.4, "alloy", bevel=0.4)
    for y in (-1.4, 0, 1.4):
        car.turned([(0.6, -0.2), (0.62, 0.1), (0.5, 0.12), (0.4, -0.05), (0.05, -0.05)], (15.1, y, 11.7), (1, 0, 0.2), "red", sides=20)
    bumper(car, 22.0, 9.2, 4.2)
    bumper(car, -21.8, 9.2, 4.4)
    for y in (6.9,):
        car.lamp((21.5, y, 6.0), (1, 0, 0), 1.0)
    car.turned([(0.7, 0), (0.75, 1.4), (0.55, 1.4), (0.5, 0.4)], (-20.6, 5.4, 2.6), (-1, 0, 0), "chrome", True, 20)
    mirrors(car, 3.0, 8.9, 9.6, "chrome")
    face(look, 1, "black", box(0, 5.0, 8.6, 7.0))
    face(look, -1, "tail", *(box(3.6 + k * 1.7, 5.8, 5.0 + k * 1.7, 7.4) for k in range(3)))
    face(look, -1, "black", box(0, 5.6, 3.2, 7.6))
    look.fill("top", [(24, 2.6), (24, 4.6), (-24, 4.6), (-24, 2.6)], "white", lambda x, y, z: (z > 7.0) & ((x > 5) | (z > 12.6) | (x < -18.6)))
    look.fill("side", [(-8.6, 2.0), (-6.4, 9.6), (-4.8, 9.6), (-7.0, 2.0)], "white", lambda x, y, z: abs(y) > 6, [LOW])
    doors(look, (3.4, -4.6), 2.8, 8.8)
    lids(look, (20.6, 5.8), None, 7.6)
    return look


def hot_rod(car):
    """Coupé des années 30 rabaissé : V8 à nu, échappements chromés, roues avant dégagées."""
    look = Livery()
    r, base, track = (car.fit[key] for key in ("wheelRadius", "halfWheelBase", "halfTrack"))
    hull(car, 6.6, [(4.6, 0.72, 2.6, 7.4, 8.4), (2, 0.86, 2.2, 8.2, 9.2), (-4, 1.0, 2.0, 8.4, 9.4), (-10, 1.0, 2.2, 8.4, 9.4), (-16, 0.84, 3.2, 7.6, 8.6), (-19.6, 0.6, 4.4, 6.4, 7.0)], ROUND, (0.2, 1.2))
    cabin(car, look, (2.0, 0.6, -9.0, -13.0), 9.0, 13.2, (6.0, 5.2), (-4.6,), ROUND, 0.4)
    for y in (2.2,):
        car.tube([(18.8, y, 3.6), (4, y + 0.6, 3.4)], 0.5, "paint", mirror=True)
    # Calandre haute, bloc et tubulures.
    car.loft([(16.6, 1.6, 3.4, 2.6, 5.0, 2.3, 9.2, 1.0, 10.4), (15.0, 1.9, 3.2, 3.0, 5.0, 2.7, 9.6, 1.2, 10.9), (14.2, 1.8, 3.4, 2.8, 5.0, 2.5, 9.4, 1.1, 10.6)], EGG, (0.5, 0.2), 30)
    car.solid([(9.4 + a * 3.8, b * 2.0, 5.6 + c * 1.8) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], "gunmetal", bevel=0.4)
    car.plate([(13.0, 6.6), (5.8, 6.6), (6.0, 8.6), (12.8, 8.6)], 1.3, 3.0, "chrome", mirror=True, bevel=0.6)
    car.plate([(12.0, 8.0), (6.8, 8.0), (7.4, 10.0), (11.4, 10.0)], -1.2, 1.2, "alloy", bevel=0.4)
    for x in (10.6, 8.0):
        car.turned([(1.5, 0), (1.7, 0.3), (1.7, 1.2), (1.4, 1.5), (0.2, 1.6)], (x, 0, 10.0), (0, 0, 1), "chrome", sides=32)
    for k in range(4):
        x = 12.2 - k * 1.8
        car.tube([(x, 2.8, 6.4), (x - 0.4, 4.2, 6.2), (x - 1.6, 5.2, 5.0), (x - 3.0, 5.6, 3.6)], 0.42, "chrome", mirror=True)
    car.tube([(10, 5.6, 3.5), (2, 6.4, 3.0), (-8.0, 7.0, 2.4)], 0.66, "chrome", mirror=True)
    car.turned([(1.9, -0.2), (2.0, 0.1), (0.3, 0.15)], (13.8, 0, 6.4), (1, 0, 0), "alloy", sides=32)
    car.tube([(base, -track + 1.2, r - 0.2), (base + 0.6, 0, r - 1.0), (base, track - 1.2, r - 0.2)], 0.45, "chrome")
    car.tube([(base - 6.0, 2.8, 3.4), (base, track - 1.6, r - 0.3)], 0.32, "chrome", mirror=True)
    car.lamp((15.6, 4.4, 8.0), (1, 0, 0), 1.25)
    car.tube([(15.2, 2.2, 7.0), (15.0, 4.4, 6.8)], 0.26, "chrome", mirror=True)
    fender(car, arc(-base, car.fit["wheelRadius"], r + 1.0, 200, 30), track, 4.4, crown=0.8)
    for y in (2.4,):
        car.turned([(0.7, -0.2), (0.7, 0.3), (0.05, 0.7)], (-19.6, y, 6.2), (-1, 0, 0.1), "tail", True, 24)
    look.fill("face", [(0, 3.8), (2.0, 4.6), (1.9, 9.0), (0, 10.0)], "chrome", lambda x, y, z: x > 14, [2])
    for k in range(4):
        look.fill("face", [(0.25 + k * 0.5, 4.2 + k * 0.2), (0.5 + k * 0.5, 4.2 + k * 0.2), (0.5 + k * 0.5, 9.5 - k * 0.25), (0.25 + k * 0.5, 9.5 - k * 0.25)], "black", lambda x, y, z: x > 16.2, [2])
    # Flammes sur la caisse.
    look.fill("side", [(6, 3.4), (2, 3.6), (-2, 4.6), (-7, 4.0), (-3, 5.4), (-10, 6.0), (-3, 6.8), (-8, 8.0), (-1, 7.8), (6, 8.6)], "yellow", lambda x, y, z: abs(y) > 3, [LOW])
    look.fill("side", [(6, 4.2), (2, 4.4), (-1, 5.2), (-4, 5.0), (-1, 5.9), (-6, 6.2), (-1, 6.6), (-4, 7.4), (1, 7.2), (6, 7.8)], "red", lambda x, y, z: abs(y) > 3, [LOW])
    doors(look, (0.4, -5.6), 3.4, 9.2)
    return look


def bubble(car):
    """Microcar des années 50 : œuf vitré, porte à l'avant."""
    look = Livery()
    hull(car, 9.0, [(15.6, 0.62, 3.4, 6.6, 7.8), (12.6, 0.86, 2.2, 8.0, 9.6), (6, 1.0, 1.8, 8.6, 10.6), (-4, 1.0, 1.8, 8.6, 10.6), (-10, 0.88, 2.0, 7.8, 9.6), (-15, 0.62, 3.2, 6.6, 8.2)], EGG, (1.6, 1.4))
    cabin(car, look, (12.4, 5.6, -5.4, -11.2), 9.6, 17.4, (8.0, 5.2), (1.0,), EGG, 0.7, bulge=(0.6, 0.6))
    car.lamp((13.4, 6.6, 8.0), (1, 0.2, 0.05), 1.5)
    bumper(car, 17.4, 6.0, 3.6, "chrome", 0.36, 2.6)
    bumper(car, -16.6, 6.0, 3.8, "chrome", 0.36, 2.6)
    car.tube([(16.6, 2.4, 8.4), (17.0, 2.6, 7.4), (16.9, 3.4, 7.2)], 0.2, "chrome")
    for x in (3.4, 0, -3.4):
        car.tube([(x, 4.6, 18.3), (x, -4.6, 18.3)], 0.22, "chrome")
    car.tube([(4.6, 4.4, 18.3), (-4.6, 4.4, 18.3)], 0.24, "chrome", mirror=True)
    car.solid([(a * 3.2, b * 2.7, 20.0 + c * 1.5) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], "leather", bevel=0.5)
    for x in (-1.8, 1.8):
        car.plate([(x - 0.3, 18.4), (x + 0.3, 18.4), (x + 0.3, 21.65), (x - 0.3, 21.65)], -2.8, 2.8, "ivory", bevel=0.1)
    car.turned([(0.6, -0.2), (0.62, 0.4), (0.05, 0.7)], (-15.2, 4.0, 6.0), (-1, 0.3, 0), "tail", True, 20)
    mirrors(car, 8.6, 8.6, 10.6, "chrome")
    look.fill("side", [(20, 0), (20, 6.0), (8, 5.4), (-6, 5.4), (-20, 6.2), (-20, 0)], "white", skins=[LOW])
    look.fill("side", [(20, 6.0), (20, 6.35), (8, 5.75), (-6, 5.75), (-20, 6.55), (-20, 6.2), (-6, 5.4), (8, 5.4)], "chrome", skins=[LOW])
    look.line("face", [(5.6, 12), (5.6, 4.0), (0, 3.4)], lambda x, y, z: x > 6, [LOW])
    for k in range(5):
        look.fill("face", [(0, 5.2 + k * 0.6), (2.6, 5.2 + k * 0.6), (2.6, 5.5 + k * 0.6), (0, 5.5 + k * 0.6)], "black", lambda x, y, z: x < -10, [LOW])
    return look


def deux_pattes(car):
    """Économique à toit arrondi : capot ondulé, ailes et phares séparés."""
    look = Livery()
    r, base, track = (car.fit[key] for key in ("wheelRadius", "halfWheelBase", "halfTrack"))
    hull(car, 6.8, [(18.6, 0.56, 3.4, 6.2, 7.4), (15.6, 0.66, 2.6, 7.4, 9.0), (8.4, 0.92, 2.2, 8.4, 9.9), (4, 1.0, 2.0, 8.6, 10.0), (-8, 1.0, 2.0, 8.6, 10.0), (-14, 0.94, 2.4, 8.0, 9.4), (-18, 0.82, 3.4, 6.8, 8.0)], SOFT, (0.8, 1.0))
    cabin(car, look, (8.0, 4.4, -7.4, -16.8), 9.6, 16.0, (6.6, 5.6), (-1.2, -7.6), (0.1, 0.12, 0.4, 0.42), 0.8)
    fender(car, [(base + 5.2, 4.0), *arc(base, r, r + 1.2, 35, 120), (base - 5.2, 5.6), (base - 8.2, 2.6)], track - 0.2, 4.6, crown=1.0)
    fender(car, [(-base + 6.4, 2.6), *arc(-base, r, r + 1.2, 50, 150), (-base - 5.6, 3.8)], track - 0.6, 4.4, crown=1.0)
    car.plate([(base - 8.0, 2.7), (-base + 6.4, 2.7), (-base + 6.4, 2.2), (base - 8.0, 2.2)], 6.0, 9.0, "black", mirror=True)
    car.lamp((15.0, 5.4, 9.6), (1, 0, 0), 1.6)
    car.tube([(14.2, 3.2, 8.6), (14.4, 5.4, 8.4)], 0.28, "paint", mirror=True)
    bumper(car, 20.4, 7.2, 4.0, "chrome", 0.4)
    bumper(car, -19.8, 7.4, 4.0, "chrome", 0.4)
    for k in range(9):
        y = (k - 4) * 0.95
        drop = 0.05 * y * y
        car.tube([(18.2, y * 0.62, 7.6 - drop), (15.4, y * 0.78, 9.05 - drop), (12, y * 0.95, 9.65 - drop), (8.6, y * 1.12, 9.95 - drop)], 0.26, "paint")
    face(look, 1, "chrome", [(0, 4.2), (2.2, 4.6), (2.4, 6.6), (0, 7.2)])
    for k in range(6):
        face(look, 1, "black", box(0, 4.6 + k * 0.42, 2.1, 4.8 + k * 0.42))
    look.fill("top", [(3.6, 0), (3.6, 4.4), (-13.6, 4.4), (-13.6, 0)], "grey", lambda x, y, z: z > 14.4, [CABIN])
    for k in range(4):
        look.line("top", [(3.0 - k * 3.6, 0), (3.0 - k * 3.6, 4.4)], lambda x, y, z: z > 14.4, [CABIN], width=0.2)
    car.turned([(0.6, -0.2), (0.62, 0.3), (0.05, 0.6)], (-18.2, 4.0, 6.4), (-1, 0.1, 0), "tail", True, 20)
    mirrors(car, 6.6, 7.4, 11.0, "chrome")
    doors(look, (4.0, -1.4, -7.8), 3.0, 9.8)
    return look


def roadster(car):
    """Roadster des années 30 : capot à persiennes, ailes fuyantes, roue de secours."""
    look = Livery()
    r, base, track = (car.fit[key] for key in ("wheelRadius", "halfWheelBase", "halfTrack"))
    hull(car, 5.8, [(16.6, 0.52, 3.4, 7.6, 9.2), (12, 0.68, 2.8, 7.8, 9.4), (4, 0.92, 2.4, 8.2, 9.8), (-2, 1.0, 2.4, 7.4, 8.6), (-8, 1.02, 2.4, 7.4, 8.8), (-14, 0.86, 3.0, 7.0, 8.6), (-18.6, 0.56, 4.4, 6.0, 7.2)], ROUND, (0.1, 1.2))
    fender(car, [(base + 5.0, 3.6), *arc(base, r, r + 1.2, 35, 115), (base - 5.4, 5.8), (base - 9.4, 3.0), (0, 2.5)], track, 4.0, crown=0.8)
    fender(car, [(0, 2.5), (-base + 7.4, 3.0), *arc(-base, r, r + 1.2, 55, 150), (-base - 5.6, 4.0)], track, 4.0, crown=0.8)
    # Calandre chromée, phares sur leur barre.
    car.plate([(2.4, 3.8), (3.0, 6.8), (2.4, 9.4), (0, 10.4), (-2.4, 9.4), (-3.0, 6.8), (-2.4, 3.8), (0, 3.2)], 16.4, 17.3, "chrome", "x", bevel=0.4)
    for k in range(-4, 5):
        car.tube([(17.45, k * 0.52, 4.2 + abs(k) * 0.12), (17.45, k * 0.52, 9.4 - abs(k) * 0.3)], 0.12, "alloy", smooth=False)
    car.turned(ball(0.5), (17.0, 0, 10.8), (0, 0, 1), "chrome")
    car.lamp((16.4, 5.0, 7.6), (1, 0, 0), 1.7)
    car.tube([(15.8, 6.4, 6.0), (15.8, 0, 6.0), (15.8, -6.4, 6.0)], 0.28, "chrome")
    bumper(car, 20.8, 7.8, 3.6, "chrome", 0.36, 2.0)
    car.plate([(2.6, 9.4), (2.2, 9.4), (0.8, 12.8), (1.2, 12.8)], -4.6, 4.6, "glass", bevel=0.05)
    car.tube([(2.4, 4.8, 9.2), (1.0, 4.8, 12.9), (1.0, -4.8, 12.9), (2.4, -4.8, 9.2)], 0.22, "chrome", smooth=False)
    car.plate([(-0.6, 7.2), (-6.4, 7.2), (-7.8, 11.0), (-6.6, 11.4), (-4.8, 8.8), (-0.6, 8.6)], 0.3, 4.6, "leather", mirror=True, bevel=0.5)
    car.turned([(1.7, -0.15), (1.88, 0), (1.7, 0.15), (1.56, 0)], (0.2, 2.4, 10.0), (-0.9, 0, 0.42), "black", sides=36)
    place, axis = (-17.4, 0, 8.0), (-1, 0, 0.5)
    car.turned([(2.4, 0), (3.3, 0.1), (3.6, 0.7), (3.6, 1.7), (3.3, 2.3), (2.4, 2.4)], place, axis, "rubber")
    car.turned([(2.45, 0.6), (2.45, 2.0), (2.0, 1.8), (0.9, 1.9), (0.7, 2.5), (0.1, 2.6)], place, axis, "chrome")
    for k in range(9):
        look.fill("side", [(13.0 - k * 1.1, 4.6), (12.7 - k * 1.1, 7.6), (12.3 - k * 1.1, 7.6), (12.6 - k * 1.1, 4.6)], "black", lambda x, y, z: abs(y) > 2.4, [LOW])
    look.fill("top", [(0.8, 0), (0.6, 4.4), (-7.6, 4.5), (-8.0, 0)], "black", lambda x, y, z: z > 7.2, [LOW])
    look.line("top", [(16.4, 0), (3.6, 0)], lambda x, y, z: z > 8, [LOW], width=0.2)
    look.line("side", [(3.6, 3.0), (3.6, 12)], skins=[LOW])
    doors(look, (0.4, -6.4), 3.4, 8.2)
    car.turned([(0.55, -0.2), (0.58, 0.3), (0.05, 0.5)], (-base - 5.4, track, 4.4), (-1, 0, 0), "tail", True, 20)
    return look


# Sur le châssis démontable, dans ses cotes (moyeux à z = 5,8)

def hearse(car):
    """Corbillard de monster truck : break ancien, rideaux, calandre chromée."""
    look = Livery()
    hull(car, 10.2, [(27, 0.86, 12.4, 16.2, 17.2, 0.84), (24, 0.95, 11.2, 17.0, 18.2, 0.82), (16.5, 1.0, 12.6, 17.4, 18.6, 0.82), (8, 0.98, 9.6, 17.6, 18.8, 0.84), (-8, 0.98, 9.6, 17.6, 18.8, 0.84), (-16.5, 1.0, 12.6, 17.6, 18.8, 0.84), (-25, 0.96, 11.2, 17.4, 18.6, 0.84), (-27, 0.92, 12.4, 16.8, 18.0, 0.84)], (0.2, 0.3, 0.28, 0.25), (0.8, 0.4))
    cabin(car, look, (10.6, 6.6, -23.6, -26.4), 18.4, 26.6, (8.6, 7.4), (0.6, -12.6), (0.1, 0.12, 0.35, 0.35), 0.5)
    for one, two in ((0.0, -12.0), (-13.2, -24.0)):
        # Rideaux tirés de part et d'autre de la vitre.
        look.fill("side", [(one - 0.4, 19.4), (one - 0.4, 25.4), (one - 5.4, 25.4), (one - 2.4, 22.4), (one - 1.8, 19.4)], "gum", lambda x, y, z: abs(y) > 5, [CABIN])
        look.fill("side", [(two + 0.6, 19.4), (two + 0.6, 25.4), (two + 5.6, 25.4), (two + 2.6, 22.4), (two + 2.0, 19.4)], "gum", lambda x, y, z: abs(y) > 5, [CABIN])
    for x0, x1 in ((-0.6, -11.8), (-13.4, -23.4)):
        car.tube([(x0, 8.75, 18.9), (x1, 8.75, 18.9)], 0.22, "chrome", mirror=True)
    car.tube([(9.4, 7.0, 27.0), (-8, 7.6, 27.4), (-23, 7.0, 27.0)], 0.28, "chrome", mirror=True)
    for x in (4.0, -8.0, -20.0):
        car.tube([(x, 7.4, 27.3), (x, 7.0, 26.0)], 0.28, "chrome", mirror=True)
    car.plate([(4.0, 11.8), (4.6, 14.6), (4.0, 17.4), (0, 18.2), (-4.0, 17.4), (-4.6, 14.6), (-4.0, 11.8), (0, 11.2)], 27.2, 28.4, "chrome", "x", bevel=0.4)
    for k in range(-6, 7):
        car.tube([(28.5, k * 0.62, 12.4), (28.5, k * 0.62, 16.8 - abs(k) * 0.1)], 0.16, "black", smooth=False)
    car.lamp((27.0, 7.0, 15.2), (1, 0.05, 0), 1.7)
    bumper(car, 29.4, 9.6, 11.4, "chrome", 0.7)
    bumper(car, -28.8, 9.6, 11.6, "chrome", 0.7)
    car.tube([(20, 10.25, 15.6), (0, 10.3, 15.4), (-22, 10.1, 15.4)], 0.2, "chrome", mirror=True)
    car.turned([(0.9, -0.2), (0.9, 0.4), (0.05, 1.0)], (-27.4, 7.8, 15.2), (-1, 0, 0), "tail", True, 24)
    mirrors(car, 8.4, 9.4, 19.8, "chrome")
    for x in (16.5, -16.5):
        fender(car, arc(x, 8.4, 9.0, 20, 160), 10.0, 3.0, "chrome", 0.4)
    doors(look, (7.4, 0.4), 11.4, 18.6)
    lids(look, (26.0, 11.4), None, 7.6)
    return look


def schoolbus(car):
    """Car de ramassage court : capot, toit rond, bandes noires, panneau d'arrêt."""
    look = Livery()
    hull(car, 10.6, [(27.4, 0.74, 12.2, 15.8, 16.8, 0.86), (25, 0.84, 11.0, 17.4, 18.6, 0.86), (15.4, 0.92, 12.6, 18.4, 19.8, 0.86), (12.2, 1.0, 10.0, 19.0, 20.4, 0.9), (-24, 1.0, 10.0, 19.0, 20.4, 0.9), (-26.4, 0.98, 11.0, 18.6, 20.0, 0.9)], BOXY, (0.6, 0.3))
    cabin(car, look, (12.6, 10.8, -24.8, -26.6), 19.6, 29.6, (10.0, 9.0), (6.4, 0.2, -6.0, -12.2, -18.4), (0.1, 0.12, 0.42, 0.44), 0.4)
    for z in (13.0, 15.4, 17.8):
        look.fill("side", [(30 if z < 17 else 12, z), (30 if z < 17 else 12, z + 0.55), (-30, z + 0.55), (-30, z)], "black", lambda x, y, z: abs(y) > 6, [LOW])
    face(look, 1, "chrome", box(0, 12.8, 4.2, 16.6), x=24)
    for k in range(5):
        face(look, 1, "black", box(0, 13.2 + k * 0.7, 3.9, 13.5 + k * 0.7), x=24)
    car.lamp((26.6, 6.2, 14.8), (1, 0, 0), 1.35)
    for x, way in ((9.6, 1), (-26.2, -1)):
        for y, trim in ((5.0, "tail"), (7.0, "yellow")):
            car.turned([(0.95, -0.6), (1.0, 0.2), (0.75, 0.5), (0.1, 0.7)], (x + way * 0.6, y, 28.2), (way, 0, 0.1), trim, True, 24)
    bumper(car, 28.6, 9.0, 11.2, "black", 0.7)
    bumper(car, -27.4, 10.0, 11.4, "black", 0.7)
    car.plate([(8.2 + 1.7 * math.cos(math.radians(22.5 + 45 * k)), 17.2 + 1.7 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)], 10.7, 11.0, "red")
    car.tube([(20, 8.4, 19.0), (20.6, 10.2, 20.2), (20.4, 10.8, 21.2)], 0.2, "black", mirror=True)
    car.turned([(0.05, -0.4), (0.9, 0), (0.1, 0.35)], (20.4, 10.8, 22.0), (1, 0, 0), "chrome", True, 24)
    face(look, -1, "tail", box(7.4, 13.6, 9.0, 15.2), x=24)
    look.line("face", [(0, 10.6), (0, 27.4)], lambda x, y, z: x < -24.6, width=0.18)
    look.line("face", [(4.4, 11.6), (4.4, 28)], lambda x, y, z: x < -24.6, width=0.18)
    lids(look, (26.0, 13.4), None, 7.8)
    look.line("side", [(12.0, 10), (12.0, 22)], skins=[LOW])
    return look


def van_go(car):
    """Fourgon des années 70 : nez plat, hublots, vagues peintes, galerie."""
    look = Livery()
    hull(car, 10.4, [(23.4, 0.86, 11.6, 17.4, 19.0, 0.9), (21.6, 0.96, 10.2, 18.0, 19.8, 0.9), (16, 1.0, 11.6, 18.4, 20.2, 0.9), (-22, 1.0, 11.0, 18.4, 20.2, 0.9), (-24, 0.95, 12.0, 18.0, 19.8, 0.9)], (0.2, 0.3, 0.25, 0.2), (1.0, 0.5))
    cabin(car, look, (22.2, 16.6, -21.4, -23.6), 19.2, 29.2, (9.8, 8.4), (9.4, -40), (0.1, 0.12, 0.4, 0.4), 0.5)
    # Flancs pleins derrière la porte, avec deux hublots ronds.
    look.fill("side", [(9.0, 19.2), (9.0, 29.4), (-26, 29.4), (-26, 19.2)], "paint", lambda x, y, z: abs(y) > 7.4, [CABIN])
    for x in (0.4, -13.6):
        bodies.porthole(car, CABIN, x, 24.2, 2.3)
    for k, finish in enumerate(("white", "orange", "purple")):
        wave = [(x, 14.4 + k * 1.5 + 1.7 * math.sin(x / 6.2) + (0.055 * max(0, 6 - x)) ** 2 * 3) for x in np.linspace(26, -26, 40)]
        look.fill("side", [*wave, *[(x, z + 1.1) for x, z in wave[::-1]]], finish, lambda x, y, z: abs(y) > 6)
    face(look, 1, "white", box(0, 13.0, 12, 15.8), x=20)
    car.lamp((23.6, 6.6, 15.2), (1, 0.05, 0), 1.6)
    car.turned([(2.0, -0.3), (2.0, 0.25), (1.6, 0.35), (1.6, 0.1), (0.05, 0.1)], (24.2, 0, 16.6), (1, 0, 0), "chrome", sides=40)
    bumper(car, 25.2, 9.4, 11.2, "chrome", 0.65)
    bumper(car, -25.4, 9.4, 11.4, "chrome", 0.65)
    mirrors(car, 19.0, 10.2, 21.4, "chrome")
    for x in (10, 0, -10, -18):
        car.tube([(x, 7.0, 28.6), (x, 7.0, 30.4), (x, -7.0, 30.4), (x, -7.0, 28.6)], 0.24, "chrome", smooth=False)
    car.tube([(12, 7.0, 30.6), (-19, 7.0, 30.6)], 0.28, "chrome", mirror=True)
    # Planche de surf sur la galerie.
    car.loft([(15.4, 0.3, 31.6, 0.6, 31.8, 0.6, 32.0, 0.3, 32.2), (9, 1.8, 30.9, 2.3, 31.2, 2.3, 31.6, 1.8, 31.8), (-4, 2.2, 30.8, 2.8, 31.1, 2.8, 31.5, 2.2, 31.7), (-16, 1.4, 30.9, 1.9, 31.1, 1.9, 31.5, 1.4, 31.7), (-20, 0.4, 31.0, 0.7, 31.2, 0.7, 31.5, 0.4, 31.6)], EGG, (0.2, 0.2), 80, (0, 0, 0.1))
    look.fill("side", [(40, 0), (40, 50), (-40, 50), (-40, 0)], "cream", skins=[2])
    look.fill("top", [(40, 0), (40, 0.5), (-40, 0.5), (-40, 0)], "red", skins=[2])
    look.fill("top", [(5, 0.9), (5, 3.4), (2, 3.4), (2, 0.9)], "blue", skins=[2])
    face(look, -1, "tail", box(7.6, 13.4, 9.2, 16.4), x=20)
    look.line("face", [(0, 11), (0, 28)], lambda x, y, z: x < -20, width=0.18)
    doors(look, (15.6, 9.2, 1.6), 12.4, 19.4)
    return look


def firehouse(car):
    """Camion de pompiers : cabine avancée, coffres à rideaux, échelle, gyrophares."""
    look = Livery()
    hull(car, 10.4, [(26.6, 0.92, 11.4, 18.0, 19.4, 0.92), (25, 0.98, 10.2, 18.4, 20.0, 0.92), (10.4, 1.0, 11.0, 18.4, 20.0, 0.92), (9.4, 1.0, 11.0, 23.0, 24.4, 0.92), (-25, 1.0, 11.0, 23.0, 24.4, 0.92), (-26.4, 0.97, 11.6, 22.6, 24.0, 0.92)], BOXY, (0.7, 0.3))
    cabin(car, look, (25.8, 23.0, 11.0, 9.6), 19.4, 27.4, (9.8, 9.0), (17.4,), (0.1, 0.12, 0.25, 0.25), 0.3, rear=False)
    # Bandes, rideaux d'aluminium des coffres.
    look.fill("side", [(40, 12.6), (40, 14.0), (-40, 14.0), (-40, 12.6)], "white", skins=[LOW])
    look.fill("side", [(40, 14.3), (40, 14.7), (-40, 14.7), (-40, 14.3)], "yellow", skins=[LOW])
    for x0, x1 in ((7.6, 0.6), (-0.4, -7.4), (-8.4, -15.4), (-16.4, -23.4)):
        look.fill("side", [(x0, 15.6), (x0, 22.4), (x1, 22.4), (x1, 15.6)], "chrome", lambda x, y, z: abs(y) > 6, [LOW])
        for k in range(8):
            look.line("side", [(x0, 16.4 + k * 0.75), (x1, 16.4 + k * 0.75)], lambda x, y, z: abs(y) > 6, [LOW], width=0.1)
        car.tube([((x0 + x1) / 2 - 1, 10.35, 16.0), ((x0 + x1) / 2 + 1, 10.35, 16.0)], 0.16, "black", mirror=True)
    face(look, 1, "white", box(0, 13.4, 12, 17.8), x=22)
    face(look, 1, "black", box(0, 13.8, 4.0, 17.2), x=22)
    for k in range(5):
        car.tube([(27.3, -3.8, 14.2 + k * 0.65), (27.4, 0, 14.2 + k * 0.65), (27.3, 3.8, 14.2 + k * 0.65)], 0.16, "chrome")
    car.lamp((26.8, 6.6, 15.4), (1, 0, 0), 1.35)
    bumper(car, 28.6, 9.8, 11.6, "chrome", 0.9)
    bumper(car, -27.6, 9.8, 11.8, "chrome", 0.7)
    # Échelle à deux plans sur son berceau.
    for y, z, x0, x1 in ((2.6, 28.4, 24.0, -26.0), (1.9, 29.6, 19.0, -24.0)):
        for rise in (0, 1.5):
            car.tube([(x0, y, z + rise), (x1, y, z + rise)], 0.24, "alloy", mirror=True)
        for k in range(int((x0 - x1) / 2.2)):
            x = x0 - 1 - k * 2.2
            car.tube([(x, -y, z), (x, y, z)], 0.17, "alloy")
            car.tube([(x, y, z), (x - 1.1, y, z + 1.5), (x - 2.2, y, z)], 0.1, "alloy", mirror=True, smooth=False)
    car.turned([(3.6, 0), (3.6, 1.0), (2.6, 1.4), (2.4, 3.6)], (-16, 0, 24.0), (0, 0, 1), "black")
    car.plate([(20.4, 27.4), (18.8, 27.4), (18.8, 28.4), (20.4, 28.4)], -8.2, 8.2, "black", bevel=0.2)
    for y in (4.4, 7.0):
        car.turned([(1.15, 0), (1.15, 1.0), (0.9, 1.5), (0.1, 1.7)], (19.6, y, 28.2), (0, 0, 1), "blue", True, 28)
    for y in (6.4,):
        # Tuyau enroulé à l'arrière.
        car.turned([(1.2, 0), (2.2, 0.05), (2.35, 0.45), (2.2, 0.9), (1.2, 0.95), (1.1, 0.5), (0.1, 0.5)], (-26.8, y, 18.0), (-1, 0, 0), "ivory", True)
    face(look, -1, "tail", box(7.8, 13.0, 9.4, 14.8), x=22)
    mirrors(car, 23.6, 10.4, 21.6, "black")
    number(look, "9", 13.8, 16.6, 1.3)
    doors(look, (23.4, 17.4, 10.6), 12.0, 19.4)
    return look


def touring_s(car):
    """Berline de tourisme : caisse basse, lame large, aileron de malle."""
    look = Livery()
    hull(car, 10.0, [(21, 0.82, 1.5, 5.0, 5.9), (19, 0.94, 1.3, 6.0, 7.0), (12.6, 1.0, 1.2, 7.2, 8.0, 0.84), (6, 0.94, 1.3, 7.3, 8.6), (-6, 0.94, 1.3, 7.7, 9.0), (-12.6, 1.0, 1.3, 8.0, 9.2, 0.84), (-19, 0.95, 1.8, 7.9, 9.0), (-21, 0.88, 2.6, 7.4, 8.6)])
    cabin(car, look, (8.8, 2.6, -7.6, -14.0), 8.4, 13.2, (8.3, 6.3), (-1.8, -9.0))
    car.wing(-17.4, 13.6, 17.6, 4.2, "black", "black", tilt=8, plate=(-1.2, 1.0))
    car.plate([(-16.0, 8.8), (-17.8, 8.8), (-19.8, 13.6), (-18.0, 13.8)], 4.6, 5.0, "black", mirror=True)
    car.plate([(22.6, 9.0), (23.0, 0), (22.6, -9.0), (17.4, -10.0), (17.4, 10.0)], 0.85, 1.2, "black", "z")
    car.plate([(6.8, 8.0), (6.8, 9.7), (-6.8, 9.7), (-6.8, 8.0)], 1.0, 1.3, "black", "z", True)
    mirrors(car, 5.8, 9.0, 9.4)
    look.fill("face", [(4.4, 5.1), (8.2, 5.5), (8.4, 6.7), (4.8, 6.3)], "lamp", lambda x, y, z: x > 15, [LOW])
    face(look, 1, "black", box(0, 5.2, 3.8, 6.1), [(0, 1.8), (7.4, 1.8), (6.6, 4.2), (0, 4.2)])
    face(look, -1, "tail", [(4.6, 6.4), (8.8, 6.4), (8.8, 7.8), (5.2, 7.8)])
    face(look, -1, "black", box(0, 2.0, 7.6, 3.8))
    look.fill("side", [(24, 0), (24, 3.0), (10, 3.6), (-2, 7.0), (-10, 14), (-24, 14), (-24, 0)], "navy", lambda x, y, z: (abs(y) > 5) & (x > -20.6), [LOW])
    look.fill("side", [(24, 3.0), (24, 3.7), (10.4, 4.3), (-1.2, 7.7), (-8, 14), (-10, 14), (-2, 7.0), (10, 3.6)], "yellow", lambda x, y, z: abs(y) > 5, [LOW])
    look.fill("top", [(24, 1.0), (24, 2.2), (8.8, 3.2), (8.8, 1.6)], "yellow", lambda x, y, z: z > 6, [LOW])
    number(look, "24", 1.2, 5.6)
    doors(look, (5.6, -2.0, -8.8), 2.0, 8.8)
    lids(look, (19.0, 9.0), (-14.4, -20.4), 7.4)
    return look


def pinecone(car):
    """Berline de rallye à trois volumes : lignes droites, phares ronds, roue de secours sur le toit."""
    look = Livery()
    hull(car, 9.4, [(20.6, 0.94, 2.8, 7.0, 7.8, 0.88), (19.4, 0.97, 2.2, 7.4, 8.2, 0.88), (12, 1.0, 2.0, 7.8, 8.6, 0.88), (6, 0.98, 2.0, 8.0, 8.9, 0.88), (-7, 0.98, 2.0, 8.2, 9.1, 0.88), (-12, 1.0, 2.0, 8.2, 9.1, 0.88), (-19, 0.97, 2.4, 8.0, 8.9, 0.88), (-20.6, 0.94, 3.0, 7.6, 8.6, 0.88)], BOXY, (0.3, 0.3))
    cabin(car, look, (8.0, 4.8, -8.0, -12.4), 8.7, 14.0, (8.1, 7.0), (-1.6,), (0.1, 0.12, 0.2, 0.2))
    for y, r in ((7.0, 1.15), (4.5, 1.0)):
        car.lamp((20.8, y, 6.0), (1, 0, 0), r)
    for y in (1.7, 4.6):
        car.lamp((22.4, y, 7.8), (1, 0, 0), 1.35, "yellow")
    car.tube([(22.0, 6.0, 5.0), (22.0, 6.0, 6.4), (22.0, -6.0, 6.4), (22.0, -6.0, 5.0)], 0.28, "black", smooth=False)
    bumper(car, 21.8, 9.0, 4.0, "chrome", 0.55, 2.0)
    bumper(car, -21.8, 9.0, 4.2, "chrome", 0.55, 2.0)
    car.plate([(-18.6, 8.8), (-21.0, 9.8), (-21.2, 9.4), (-20.0, 8.4)], -8.0, 8.0, "paint", bevel=0.12)
    for x in (2.4, -5.8):
        car.tube([(x, 6.4, 13.6), (x, 6.4, 15.0), (x, -6.4, 15.0), (x, -6.4, 13.6)], 0.22, "black", smooth=False)
    car.tube([(3.0, 6.4, 15.0), (-7.0, 6.4, 15.0)], 0.24, "black", mirror=True)
    place, axis = (-2.0, 0, 15.2), (0, 0, 1)
    car.turned([(2.2, 0), (3.2, 0), (3.5, 0.5), (3.5, 1.9), (3.2, 2.4), (2.2, 2.4)], place, axis, "rubber")
    car.turned([(2.25, 0.6), (2.25, 2.0), (1.8, 1.8), (0.6, 1.9), (0.5, 2.3), (0.1, 2.3)], place, axis, "rim")
    mirrors(car, 6.0, 8.6, 9.8, "chrome")
    for x in (7.6, -16.6):
        car.plate([(x, 3.4), (x - 0.25, 3.4), (x - 0.9, 0.5), (x - 0.6, 0.5)], 6.4, 9.6, "red", mirror=True, bevel=0.05)
    face(look, 1, "black", box(0, 4.8, 8.6, 7.1), x=18)
    face(look, -1, "tail", box(5.4, 5.8, 8.4, 7.4), x=18)
    face(look, -1, "black", box(0, 5.4, 3.0, 7.0), x=18)
    for k, finish in enumerate(("cream", "red", "cream")):
        look.fill("side", [(24, 3.2 + k * 0.8), (24, 3.95 + k * 0.8), (-24, 3.95 + k * 0.8), (-24, 3.2 + k * 0.8)], finish, lambda x, y, z: abs(y) > 5, [LOW])
    look.fill("top", [(24, 0), (24, 6.6), (8.2, 6.6), (8.2, 0)], "black", lambda x, y, z: z > 7.6, [LOW])
    number(look, "14", 1.8, 5.6)
    doors(look, (5.0, -1.8, -8.2), 2.6, 9.0)
    lids(look, None, (-13.0, -20.0), 7.4)
    return look


def maker(ident):
    return globals().get(ident) or getattr(bodies, ident, None)


def build(ident, fit=None):
    """Pièces de cette carrosserie ; fit : cotes des roues d'une voiture sans châssis démontable, dont les passages sont creusés."""
    car = Body(ident)
    car.fit = fit
    look = maker(ident)(car)
    if fit and fit.get("arches", True):
        inside = fit["halfTrack"] - fit["wheelWidth"] / 2 - 1.5
        for x in (fit["halfWheelBase"], -fit["halfWheelBase"]):
            car.drill("black", (x, inside, fit["wheelRadius"]), (0, 1, 0), fit["wheelRadius"] + ARCH, 9)
    if car.skins:
        car.weave(look)
    return car.items
