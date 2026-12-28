"""Contrôle du roulement : cassures de pente que la caisse prendrait de face, sur la chaussée et en y revenant."""
import numpy as np

import dress
import mesh

STEP = 20.0
# Pente gagnée d'un coup, et pente d'un talus, au-delà desquelles une voiture lancée est arrêtée.
BREAK, WALL = 0.36, 0.85


def breaks(rise):
    """Pas où la pente (dernier axe, un pas par STEP) augmente de plus de BREAK en 40 cm."""
    slope = np.diff(rise, axis=-1) / STEP
    slope = (slope[..., 1:] + slope[..., :-1]) / 2
    return slope[..., 2:] - slope[..., :-2] > BREAK


def check(c):
    """Rend les lieux [(m depuis le départ, quoi, x, y)] où une voiture bute, un par tronçon de 3 m."""
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], STEP)[:-1]
    ground, wide, found = dress.Ground(c, path, light=False), c.data["halfWidth"] or 25, {}
    ahead = mesh.unit((np.roll(path, -1, 0) - np.roll(path, 1, 0)) * (1, 1, 0))[:, :2]
    left = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
    lanes = np.linspace(-0.75, 0.75, 7) * wide
    out = np.arange(300, -1, -STEP) + wide * 0.5
    along, across = np.full((len(lanes), len(path)), np.nan), np.full((2, len(path), len(out)), np.nan)
    for i in range(len(path)):
        if i % 10 == 0:
            ground.look(path[i], 1100)
        along[:, i] = ground.level(path[i, :2] + left[i] * lanes[:, None], path[i, 2] + 60, 160)
        if c.data["halfWidth"] and i % 3 == 0:
            for k, side in enumerate((1, -1)):
                across[k, i] = ground.level(path[i, :2] + left[i] * side * out[:, None], path[i, 2] + 60, 360)
    for lane, i in np.argwhere(breaks(along)):
        found.setdefault(("piste", int(i * STEP / 300)), (i, lanes[lane]))
    slope = np.diff(across, axis=2) / STEP
    for k, i, n in np.argwhere((slope[..., 1:] + slope[..., :-1]) / 2 > WALL):
        found.setdefault(("retour", int(i * STEP / 300)), (i, out[n] * (1 - 2 * k)))
    return [(round(i * STEP / 100), what, *(path[i, :2] + left[i] * u).round().astype(int)) for (what, _), (i, u) in sorted(found.items())]
