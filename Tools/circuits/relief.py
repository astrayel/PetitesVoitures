"""Relief d'une piste tracée sur un sol plat : remblai à talus franchissables, avec montées, bosses, marches et virages relevés."""
import math
import random

import numpy as np

import dress
import mesh

STEP = 20.0
# Pente d'une montée, dévers compris, et dévers au plus d'un virage relevé.
SLOPE = 0.24
BANK = math.tan(math.radians(13))


# Talus : longueur pour 1 cm de haut, au mieux et au moins (contre un mur, au bord d'un toit), et profil adouci en haut comme au pied.
GENTLE, STEEP = 2.2, 1.5
BANKED = np.array([(0, 1), (0.12, 0.94), (0.5, 0.49), (0.85, 0.07), (1, 0)])


def smooth(values, width):
    """Moyenne glissante sur `width` cm, le long d'une boucle."""
    half = max(1, round(width / STEP / 2))
    ring = np.concatenate([values[-half:], values, values[:half]])
    return np.convolve(ring, np.ones(2 * half + 1) / (2 * half + 1), "valid")


def gentle(limit, climb):
    """Plus haut profil sous `limit` qui ne monte pas de plus de `climb` à chaque pas, cassures arrondies."""
    at, whole = np.cumsum(climb), climb.sum()
    apart = abs(at[:, None] - at)
    height = (limit + np.minimum(apart, whole - apart)).min(1)
    return np.minimum(height, smooth(smooth(height, 320), 320))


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
    # À la corde d'un virage serré, la même montée tient sur bien moins de chemin.
    climb = SLOPE * STEP * np.clip(1 - 0.8 * wide * smooth(abs(turn), 200), 0.12, 1)
    height = gentle(limit, climb)
    free = np.min([np.roll(room, k) for k in range(-12, 13)], axis=0) > high * 0.3
    tilt = smooth(smooth(np.where(free & (abs(turn) > 1 / 900), np.clip(turn * 700, -1, 1), 0), 420), 420) * BANK
    # Le bord extérieur d'un virage monte déjà de lui-même : l'axe lui laisse sa part de pente.
    outer = 2 * abs(tilt) * wide
    height = np.maximum(0, gentle(height + outer, climb) - outer)
    # Lignes droites de niveau : deux bosses, ou une montée finie par une marche que l'on saute.
    flat = free & (abs(smooth(turn, 300)) < 1 / 4000) & (abs(np.roll(height, -10) - np.roll(height, 10)) < 30)
    i, kind = 0, pick.randrange(2)
    while i < count - 50:
        if not flat[i:i + 45].all():
            i += 1
            continue
        t = np.arange(45) * STEP
        if kind:
            height[i:i + 45] += np.where(t < 840, 7 * (1 - np.cos(t * math.tau / 420)), 0)
        else:
            height[i:i + 45] += np.interp(t, (0, 100, 500, 680, 800), (0, 5, 45, 5, 0))
        kind, i = 1 - kind, i + 45 + 40
    return height, tilt, side, turn


def floor_under(ground, path, side, reach):
    """Hauteur du sol sous 7 points en travers de la piste, pas à pas ; un vide ou un petit objet prend la hauteur d'à côté."""
    level = np.empty((len(path), 7))
    for i in range(len(path)):
        if i % 8 == 0:
            ground.look(path[i], 900)
        across = np.linspace(-1, 1, 7) * np.repeat(reach[i], (3, 4))
        level[i] = ground.level(path[i, :2] + side[i, :2] * across[:, None], path[i, 2], 60)
    level = np.where(np.isnan(level), path[:, 2:] - 6, level)
    near = np.stack([np.roll(level, k, 0) for k in range(-6, 7)])
    level = np.median(near, 0)
    return np.stack([smooth(column, 100) for column in level.T], 1)


def slope_side(ground, path, out, near, edge, base, cant):
    """Talus d'un côté de la piste, points [pas][colonne] du bord vers le pied. out : vers l'extérieur ; near, edge : bord de la chaussée et sa hauteur ; base : sol ; cant : pente de la chaussée vers l'autre bord."""
    count, tall = len(path), np.maximum(edge - base, 0)
    ratio, foot = np.full(count, GENTLE), base.copy()
    tries = np.array([GENTLE, 1.95, 1.7, STEEP])
    for i in range(count):
        if i % 8 == 0:
            ground.look(path[i], 1100)
        at = path[i, :2] + out[i] * (near[i] + tries * tall[i] + 15)[:, None]
        level = ground.level(at, base[i], 60)
        solids, within = ground.inside(at, 5)
        held = ~np.isnan(level) & ~(within & (solids[:, 5:6] < edge[i]) & (solids[:, 6:7] > base[i] + 15)).any(0)
        if held.any():
            ratio[i], foot[i] = tries[held.argmax()], level[held.argmax()]
        else:
            ratio[i] = STEEP
    ratio = smooth(np.min([np.roll(ratio, k) for k in range(-12, 13)], axis=0), 300)
    ahead, long = np.column_stack([out[:, 1], -out[:, 0]]), np.maximum(ratio * tall, 1)
    strip = np.empty((count, len(BANKED), 3))
    for i in range(count):
        points = path[i, :2] + out[i] * (near[i] + BANKED[:, :1] * long[i])
        j = np.arange(i - 60, i + 61) % count
        j = j[abs(base[j] - base[i]) < 60]
        away = points[:, None] - path[j, :2]
        u, v = np.einsum("pjk,jk->pj", away, out[j]), np.einsum("pjk,jk->pj", away, ahead[j])
        # Dans un virage, le talus suit le plus haut des talus voisins, et passe sous la chaussée des autres pas.
        fall = np.interp((u - near[j]) / long[j], BANKED[:, 0], BANKED[:, 1])
        level = np.where((abs(v) <= STEP) & (u >= near[j] - 1), foot[j] + (edge[j] - foot[j]) * fall, -np.inf).max(1)
        level = np.maximum(level, foot[i] + (edge[i] - foot[i]) * BANKED[:, 1])
        under = np.where((abs(v) <= STEP) & (abs(u) < near[j] - 2), edge[j] + (near[j] - u) * cant[j] - 2, np.inf).min(1)
        strip[i] = np.column_stack([points, np.minimum(level, under)])
    strip[:, 0, 2] = edge
    strip[:, -1, 2] -= 4
    return strip


def build(c, top, side_material, high=170.0, width=None, seed=1, floors=False):
    """floors : aussi les étages et les toits, pas seulement le sol le plus bas. Remblaie la piste de `c`, déjà à sa taille finale, et relève son tracé, ses objets légers et sa trajectoire."""
    wide = width or c.data["halfWidth"] + 12
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], STEP)[:-1]
    height, tilt, side, turn = shape(c, path, wide, high, seed, floors)
    lift = height + abs(tilt) * wide
    # Côté intérieur d'un virage serré, la section s'arrête avant son centre.
    inner = np.minimum(1e6, 0.85 / np.maximum(abs(turn), 1e-6))
    reach = np.stack([np.where(turn < 0, np.minimum(wide, inner), wide), np.where(turn > 0, np.minimum(wide, inner), wide)], 1)
    across = np.concatenate([np.linspace(-1, 0, 4)[:3] * reach[:, :1], np.linspace(0, 1, 4) * reach[:, 1:]], 1)
    ground = dress.Ground(c, path, light=False)
    under = floor_under(ground, path, side, reach)
    base = under.mean(1)
    # Une nappe naît 1 cm sous le sol réel, trottoirs compris, puis devient plane : pas de marche à ses deux bouts.
    plane = np.clip(lift / 30, 0, 1)[:, None]
    over = under * (1 - plane) + base[:, None] * plane - 1 + lift[:, None] - tilt[:, None] * across
    rows = path[:, None, :2] + side[:, None, :2] * across[..., None]
    rows = np.concatenate([rows, over[..., None]], 2)
    banks = [slope_side(ground, path, side[:, :2] * sign, reach[:, k], over[:, 6 * k], base, (over[:, 6 - 6 * k] - over[:, 6 * k]) / reach.sum(1)) for k, sign in ((0, -1), (1, 1))]
    raised = np.flatnonzero(lift > 0.5)
    if not len(raised):
        raise SystemExit("relief : aucun tronçon libre")
    for n, part in enumerate(np.split(raised, np.flatnonzero(np.diff(raised) > 1) + 1)):
        if len(part) < 8:
            continue
        cut = np.arange(part[0] - 2, part[-1] + 3) % len(path)
        c.surface(f"relief{n}", rows[cut], top)
        for s, name in ((0, "L"), (1, "R")):
            faces = mesh.triangles(banks[s][cut][:, ::2 * s - 1])
            # À l'intérieur d'un virage serré la nappe se replie : ses faces retournées arrêteraient les voitures.
            c.shape(f"relief{n}_{name}", faces[mesh.facing(faces)[:, 2] > 0], side_material)
    path[:, 2] += lift
    c.data["route"] = [dict(zip("xyz", (round(float(v), 2) for v in p))) for p in path[::6]]
    # Un objet léger pris dans le remblai se pose dessus.
    for piece in c.data["pieces"]:
        if piece.get("mass"):
            at = np.array([piece["at"][k] for k in "xyz"])
            i = int(np.linalg.norm(path[:, :2] - at[:2], axis=1).argmin())
            u = float((at[:2] - path[i, :2]) @ side[i, :2])
            bank = banks[int(u > 0)][i]
            line = np.concatenate([rows[i], bank[1:]]) if u > 0 else np.concatenate([bank[:0:-1], rows[i]])
            level = np.interp(u, (line[:, :2] - path[i, :2]) @ side[i, :2], line[:, 2], -np.inf, -np.inf)
            if level > at[2]:
                piece["at"]["z"] = round(float(level) + 1, 2)
    share = 100 * np.mean(lift > 5)
    print(f"   relief : {share:.0f} % du tour, jusqu'à {lift.max():.0f} cm, dévers {math.degrees(math.atan(abs(tilt).max())):.0f}°")
