"""Relief d'une piste tracée sur un sol plat : remblai à talus franchissables, avec montées, bosses, marches et virages relevés."""
import math
import random

import numpy as np

import mesh

STEP = 20.0
# Pente d'une montée, et dévers au plus d'un virage relevé.
SLOPE = 0.24
BANK = math.tan(math.radians(13))


def smooth(values, width):
    """Moyenne glissante sur `width` cm, le long d'une boucle."""
    half = max(1, round(width / STEP / 2))
    ring = np.concatenate([values[-half:], values, values[:half]])
    return np.convolve(ring, np.ones(2 * half + 1) / (2 * half + 1), "valid")


def ceiling(c, path, wide, high, floors):
    """Hauteur permise à chaque pas : nulle sur la grille, sur un tronçon déjà en pente, contre un obstacle de la piste ou sous un plafond bas."""
    count, room = len(path), np.full(len(path), float(high))
    z = path[:, 2]
    room[(z > z.min() + 12) & (not floors) | (abs(np.roll(z, -1) - z) > 0.6)] = 0
    room[(np.arange(count) > count - 780 / STEP) | (np.arange(count) < 420 / STEP)] = 0
    for (x, y), hx, hy, yaw, low, top, name, mass in c.boxes():
        # Un montant de porte peut traverser le remblai ; un meuble, une voiture garée ou un tremplin, non.
        if mass or name == "Box" and top - low > 350:
            continue
        dx, dy = path[:, 0] - x, path[:, 1] - y
        u, v = abs(dx * math.cos(yaw) + dy * math.sin(yaw)) - hx, abs(-dx * math.sin(yaw) + dy * math.cos(yaw)) - hy
        near = np.hypot(np.maximum(u, 0), np.maximum(v, 0)) < wide * 0.8
        room[near & (low < z + 20) & (top > z + 6)] = 0
        above = near & (low >= z + 20)
        room[above] = np.minimum(room[above], np.maximum(0, low - z[above] - 130))
    # Tronçons voisins : les talus ne descendent pas sur la chaussée d'à côté.
    for i in range(count):
        gap = np.linalg.norm(path[:, :2] - path[i, :2], axis=1)
        far = np.minimum(abs(np.arange(count) - i), count - abs(np.arange(count) - i)) * STEP > np.maximum(gap * 1.8, 3 * wide)
        if (far & (gap < 1.5 * wide) & (z > z[i] + 130) & (z < z[i] + high + 260)).any():
            room[i] = 0
        same = far & (abs(z - z[i]) < 130)
        if same.any():
            room[i] = min(room[i], max(0, gap[same].min() - 2 * wide) * 0.45)
    return room


def shape(c, path, wide, high, seed, floors):
    """Hauteur de l'axe et dévers (positif : bord gauche haut), pas à pas."""
    pick, count = random.Random(seed), len(path)
    ahead = mesh.unit(np.roll(path, -1, 0) - np.roll(path, 1, 0))
    side = mesh.unit(np.cross(mesh.UP, ahead))
    turn = smooth(np.einsum("ij,ij->i", np.roll(ahead, -4, 0) - np.roll(ahead, 4, 0), side) / (8 * STEP), 160)
    room = ceiling(c, path, wide, high, floors)
    wanted, at, last = np.zeros(count), 0, 0
    while at < count:
        run = round(pick.uniform(700, 1300) / STEP)
        last = pick.choice([v for v in (0.1, 0.5, 0.75, 1.0) if abs(v - last) > 0.2])
        wanted[at:at + run] = last * high
        at += run
    limit = np.minimum(wanted, room)
    reach = round(high / SLOPE / STEP) + 1
    height = np.min([np.roll(limit, k) + abs(k) * STEP * SLOPE for k in range(-reach, reach + 1)], axis=0)
    height = np.minimum(height, smooth(smooth(height, 320), 320))
    free = np.min([np.roll(room, k) for k in range(-12, 13)], axis=0) > high * 0.3
    tilt = smooth(np.where(free & (abs(turn) > 1 / 900), np.clip(turn * 700, -1, 1), 0), 420) * BANK
    # Lignes droites de niveau : trois bosses, ou une montée finie par une marche que l'on saute.
    flat = free & (abs(smooth(turn, 300)) < 1 / 4000) & (abs(np.roll(height, -10) - np.roll(height, 10)) < 30)
    i, kind = 0, pick.randrange(2)
    while i < count - 50:
        if not flat[i:i + 45].all():
            i += 1
            continue
        t = np.arange(45) * STEP
        if kind:
            height[i:i + 45] += np.where(t < 840, 8 * (1 - np.cos(t * math.tau / 280)), 0)
        else:
            height[i:i + 45] += np.interp(t, (0, 100, 500, 620, 700), (0, 5, 48, 5, 0))
        kind, i = 1 - kind, i + 45 + 40
    return height, tilt, side, turn


def build(c, top, side_material, high=170.0, width=None, seed=1, floors=False):
    """floors : aussi les étages et les toits, pas seulement le sol le plus bas. Remblaie la piste de `c`, déjà à sa taille finale, et relève son tracé, ses objets légers et sa trajectoire."""
    wide = width or c.data["halfWidth"] + 12
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], STEP)[:-1]
    height, tilt, side, turn = shape(c, path, wide, high, seed, floors)
    base = path[:, 2] - 6
    lift = height + abs(tilt) * wide
    spread = np.linspace(-1, 1, 7)
    # Côté intérieur d'un virage serré, la section s'arrête avant son centre.
    inner = np.minimum(1e6, 0.85 / np.maximum(abs(turn), 1e-6))
    reach = np.stack([np.where(turn < 0, np.minimum(wide, inner), wide), np.where(turn > 0, np.minimum(wide, inner), wide)], 1)
    rows, over = [], np.empty((len(path), 7))
    for k, s in enumerate(spread):
        u = s * reach[:, int(s > 0)]
        over[:, k] = lift - tilt * u
        rows.append(np.column_stack([path[:, :2] + side[:, :2] * u[:, None], base + over[:, k]]))
    feet = []
    for s, edge in ((0, 0), (1, 6)):
        out = np.where((turn > 0) == bool(s), np.minimum(reach[:, s] + 1.25 * over[:, edge], np.maximum(inner * 1.08, reach[:, s] + 2)), reach[:, s] + 1.25 * over[:, edge])
        feet.append(np.column_stack([path[:, :2] + side[:, :2] * (out * (2 * s - 1))[:, None], base - 4]))
    raised = np.flatnonzero(lift > 0.5)
    if not len(raised):
        raise SystemExit("relief : aucun tronçon libre")
    for n, part in enumerate(np.split(raised, np.flatnonzero(np.diff(raised) > 1) + 1)):
        if len(part) < 8:
            continue
        cut = np.arange(part[0] - 1, part[-1] + 2) % len(path)
        c.surface(f"relief{n}", np.stack([row[cut] for row in rows], 1), top)
        for s, name in ((0, "L"), (1, "R")):
            strip = [feet[0][cut], rows[0][cut]] if s == 0 else [rows[-1][cut], feet[1][cut]]
            c.surface(f"relief{n}_{name}", np.stack(strip, 1), side_material)
    path[:, 2] += lift
    c.data["route"] = [dict(zip("xyz", (round(float(v), 2) for v in p))) for p in path[::6]]
    # Un objet léger pris dans le remblai se pose dessus.
    for piece in c.data["pieces"]:
        if piece.get("mass"):
            at = np.array([piece["at"][k] for k in "xyz"])
            i = int(np.linalg.norm(path[:, :2] - at[:2], axis=1).argmin())
            u = float((at[:2] - path[i, :2]) @ side[i, :2])
            edge = 6 if u > 0 else 0
            level = base[i] + (lift[i] - tilt[i] * u if abs(u) < wide else over[i, edge] - (abs(u) - wide) / 1.25)
            if level > at[2]:
                piece["at"]["z"] = round(float(level) + 1, 2)
    share = 100 * np.mean(lift > 5)
    print(f"   relief : {share:.0f} % du tour, jusqu'à {lift.max():.0f} cm, dévers {math.degrees(math.atan(abs(tilt).max())):.0f}°")
