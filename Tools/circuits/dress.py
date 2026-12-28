"""Garnit les abords d'une piste déjà posée : scènes de part et d'autre, repères derrière, passages couverts et obstacles à renverser."""
import math
import random

import numpy as np

import mesh

STEP = 20.0
# Hauteur libre sous un passage couvert, et écart gardé avec la chaussée, cm.
HEAD, EDGE = 330.0, 18.0
LOOSE = 160


class Ground:
    """Sol et encombrement d'un circuit, tenus à jour au fil des poses."""

    def __init__(self, c, path, light=True):
        """light : compte aussi les objets mobiles."""
        self.path, self.solids = path, []
        for box in c.boxes():
            if light or not box[7]:
                self.take(*box[:6])
        for piece in c.data["pieces"]:
            if piece["mesh"].startswith("kit__") and piece.get("solid") is not False:
                (x, y, z), size = piece["at"].values(), piece["size"]
                self.solids.append((x, y, size["x"] / 2, size["y"] / 2, math.radians(piece["rotation"]["y"]), z, z + size["z"]))
        kept = [corners for name, corners in c.surfaces.items() if len(corners)]
        self.triangles = np.concatenate(kept) if kept else np.empty((0, 3, 3))
        self.low, self.high = self.triangles[:, :, :2].min(1), self.triangles[:, :, :2].max(1)
        self.look(path[0], 1e9)

    def look(self, at, radius=2200.0):
        """Restreint les recherches aux environs d'un point."""
        s = np.array(self.solids)
        self.near_solids = s[np.linalg.norm(s[:, :2] - at[:2], axis=1) < radius + np.hypot(s[:, 2], s[:, 3])]
        near = ((self.low < at[:2] + radius) & (self.high > at[:2] - radius)).all(1)
        self.near = self.triangles[near], self.low[near], self.high[near]
        self.near_path = self.path[np.linalg.norm(self.path[:, :2] - at[:2], axis=1) < radius + 900][::2]

    def take(self, at, hx, hy, yaw, low, high):
        self.solids.append((*at, hx, hy, yaw, low, high))

    def inside(self, points, margin):
        """Pour chaque solide et chaque point, vrai si le point est dedans, à `margin` près."""
        s = self.near_solids
        dx, dy = points[:, 0] - s[:, 0:1], points[:, 1] - s[:, 1:2]
        cos, sin = np.cos(s[:, 4:5]), np.sin(s[:, 4:5])
        return s, (abs(dx * cos + dy * sin) < s[:, 2:3] + margin) & (abs(-dx * sin + dy * cos) < s[:, 3:4] + margin)

    def level(self, points, z, drop=300.0):
        """Hauteur du sol sous chaque point, cherchée de z + 25 à z - drop ; NaN au-dessus du vide."""
        s, within = self.inside(points, 0)
        tops = np.where(within & (s[:, 6:7] < z + 25) & (s[:, 6:7] > z - drop), s[:, 6:7], -np.inf).max(0)
        triangles, lows, highs = self.near
        near = triangles[((lows <= points.max(0)) & (highs >= points.min(0))).all(1)][:, None]
        if len(near):
            a, b, d = near[:, :, 0], near[:, :, 1] - near[:, :, 0], near[:, :, 2] - near[:, :, 0]
            area = b[..., 0] * d[..., 1] - b[..., 1] * d[..., 0]
            area = np.where(abs(area) < 1e-6, np.inf, area)
            x, y = points[:, 0] - a[..., 0], points[:, 1] - a[..., 1]
            u, v = (x * d[..., 1] - y * d[..., 0]) / area, (b[..., 0] * y - b[..., 1] * x) / area
            heights = a[..., 2] + u * b[..., 2] + v * d[..., 2]
            held = np.isfinite(area) & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (heights < z + 25) & (heights > z - drop)
            tops = np.maximum(tops, np.where(held, heights, -np.inf).max(0))
        return np.where(np.isfinite(tops), tops, np.nan)

    def fits(self, points, z, tall, clear, margin=8.0, slack=6.0):
        """Le volume posé en `points` est libre, et à plus de `clear` de l'axe de toute piste au même niveau."""
        gap = np.linalg.norm(self.near_path[:, None, :2] - points[None], axis=2)
        if ((gap < clear) & (abs(self.near_path[:, 2:3] - z) < tall + 120)).any():
            return False
        s, within = self.inside(points, margin)
        return not (within.any(1) & (s[:, 5] < z + tall) & (s[:, 6] > z + slack)).any()


def spread(at, along, out, long, deep, pitch=60, most=99):
    """Grille de points couvrant un rectangle `long` x `deep`, un tous les `pitch` cm, `most` au plus par côté."""
    u, v = (np.linspace(-0.5, 0.5, min(most, max(3, int(side / pitch) + 2))) for side in (long, deep))
    u, v = np.meshgrid(u, v)
    return at + u.reshape(-1, 1) * long * along + v.reshape(-1, 1) * deep * out


class Dresser:
    def __init__(self, c, theme, seed):
        self.c, self.theme, self.pick, self.scale = c, theme, random.Random(seed), c.scale
        self.path = mesh.spline([tuple(p.values()) for p in c.data["route"]], STEP)[:-1]
        self.ahead = mesh.unit((np.roll(self.path, -2, 0) - np.roll(self.path, 2, 0)) * (1, 1, 0))[:, :2]
        self.left = np.stack([-self.ahead[:, 1], self.ahead[:, 0]], 1)
        self.wide = c.data["halfWidth"] or theme.get("wide", 60)
        self.ground = Ground(c, self.path)
        self.count = {"scènes": 0, "repères": 0, "passages": 0, "obstacles": 0, "détails": 0}

    def scene(self, entry):
        """Une scène ramenée à (objets, longueur, profondeur, hauteur). Objet : (nom, u, v, z, hauteur, lacet, masse), u le long de la piste, v vers l'extérieur."""
        parts = [(entry[0], 0, 0, 0, entry[1], 0, entry[2])] if isinstance(entry, tuple) else entry
        u, v, tall = [], [], 0
        for name, x, y, z, high, yaw, _ in parts:
            size = np.array(self.c.sizes(name, high))
            turn = math.radians(yaw + self.c.turn(name))
            deep, long = abs(size[0] * math.cos(turn)) + abs(size[1] * math.sin(turn)), abs(size[0] * math.sin(turn)) + abs(size[1] * math.cos(turn))
            u += [x - long / 2, x + long / 2]
            v += [y - deep / 2, y + deep / 2]
            tall = max(tall, z + size[2])
        middle = (min(u) + max(u)) / 2, (min(v) + max(v)) / 2
        k = self.scale
        return [(n, (x - middle[0]) * k, (y - middle[1]) * k, z * k, h * k or size_z(self.c, n) * k, yaw, m) for n, x, y, z, h, yaw, m in parts], (max(u) - min(u)) * k, (max(v) - min(v)) * k, tall * k

    def put(self, parts, at, z, along, out):
        for name, u, v, up, high, yaw, mass in parts:
            x, y = at + along * u + out * v
            face = math.degrees(math.atan2(-out[1], -out[0])) + yaw
            self.c.add(name, (x, y, z + up), high, yaw=face, mass=mass)

    def try_scene(self, entry, i, side, first, last, step=45.0, clear=None):
        """Pose la scène au pas i, au plus près de `first` cm de l'axe ; rend sa longueur, ou None."""
        parts, long, deep, tall = self.scene(entry)
        out, along = self.left[i] * side, self.ahead[i]
        self.ground.look(self.path[i])
        heavy, piled = not all(p[6] for p in parts), any(p[3] for p in parts)
        for reach in np.arange(first, last, step):
            at = self.path[i, :2] + out * (reach + deep / 2)
            points = spread(at, along, out, long, deep)
            if not self.ground.fits(at[None], self.path[i, 2], 60, 0, 0, slack=40):
                continue
            floor = self.ground.level(spread(at, along, out, long, deep, most=5), self.path[i, 2])
            if np.isnan(floor).any() or np.ptp(floor) > (5 if piled and not heavy else 6 + 0.14 * max(long, deep)):
                continue
            z = float(floor.min() if heavy else floor.max() + 0.5)
            # Sur un sol en pente, chaque objet posé à terre l'est à sa propre hauteur.
            if np.ptp(floor) > 2 and not piled:
                feet = self.ground.level(np.array([at + along * p[1] + out * p[2] for p in parts]), self.path[i, 2])
                parts = [(n, u, v, float(foot) - z - (0 if m else 2), h, yaw, m) for (n, u, v, _, h, yaw, m), foot in zip(parts, feet)]
            if self.ground.fits(points, z, tall, self.wide + EDGE if clear is None else clear, slack=6 + np.ptp(floor)):
                self.put(parts, at, z, along, out)
                self.ground.take(tuple(at), long / 2, deep / 2, math.atan2(along[1], along[0]), z, z + max(tall, 12))
                return long
        return None

    def row(self, entries, label, first, last, gap, low=None):
        """Garnit les deux côtés du tour d'une rangée de scènes, sans répéter une scène avant d'avoir passé les autres. low : hauteur au plus à la corde d'un virage."""
        turn = np.einsum("ij,ij->i", np.roll(self.ahead, -20, 0) - np.roll(self.ahead, 20, 0), self.left)
        # Objets mobiles : assez pour en croiser partout, pas plus que la physique et le réseau n'en suivent sans peine.
        rate = min(0.004, LOOSE / 2 / (len(self.path) * STEP))
        for side in (1, -1):
            loose = 0
            bag, at = [], self.pick.uniform(0, gap[1])
            while at < len(self.path) * STEP - 100:
                i = int(at / STEP)
                if len(bag) < 5:
                    bag += self.pick.sample(entries, len(entries))
                for n, entry in enumerate(bag[:5]):
                    if low and turn[i] * side > 0.35 and self.scene(entry)[3] > low:
                        continue
                    light = sum(bool(p[6]) for p in self.scene(entry)[0])
                    if light and loose + light > rate * at + 6:
                        continue
                    long = self.try_scene(entry, i, side, first + self.pick.uniform(0, 40), last)
                    if long:
                        loose += light
                        bag.pop(n)
                        self.count[label] += 1
                        at += long + self.pick.uniform(*gap)
                        break
                else:
                    at += 120

    def straights(self, long, apart, start):
        """Pas du tour au milieu d'une ligne droite et plane d'au moins `long` cm, espacés d'au moins `apart`."""
        half, count, last = int(long / 2 / STEP), len(self.path), -1e9
        for i in range(int(start / STEP), count - int(900 / STEP)):
            run = np.arange(i - half, i + half + 1) % count
            if (i * STEP - last > apart and (self.ahead[run] @ self.ahead[i] > 0.985).all() and np.ptp(self.path[run, 2]) < 60):
                if (yield i) is not False:
                    last = i * STEP

    def cover(self, i, kind):
        """Passage couvert à cheval sur la piste : deux flancs, un toit, un couronnement et des lampes."""
        long, side_material, roof, post = (kind[k] for k in ("long", "side", "roof", "post"))
        half, thick, out, along = self.wide + 35, 24, self.left[i], self.ahead[i]
        yaw, at = math.degrees(math.atan2(along[1], along[0])), self.path[i, :2]
        base, head = self.path[i, 2] + 20, kind.get("head", HEAD)
        self.ground.look(self.path[i])
        whole = spread(at, along, out, long, 2 * half + 2 * thick)
        feet = [spread(at + out * s * (half + thick / 2), along, out, long, thick) for s in (1, -1)]
        floors = [self.ground.level(points, base) for points in feet]
        if any(np.isnan(f).any() for f in floors):
            return False
        s, within = self.ground.inside(whole, 10)
        if (within.any(1) & (s[:, 5] < base + head + 160) & (s[:, 6] > base + 15)).any():
            return False
        # Une autre piste ne doit pas passer sous les flancs.
        reach, away = self.wide + half + long / 2, abs(np.arange(len(self.path)) - i)
        around = np.minimum(away, len(self.path) - away) * STEP > reach * 1.3
        if (np.linalg.norm(self.path[around] - self.path[i], axis=1) < reach).any():
            return False
        for s, floor in zip((1, -1), floors):
            foot = at + out * s * (half + thick / 2)
            low = float(floor.min()) - 4
            if side_material:
                self.c.add("Box", (*foot, low), (long, thick, base + head - low), side_material, yaw=yaw)
            else:
                for u in np.linspace(-0.5, 0.5, max(2, round(long / 420) + 1)):
                    self.c.add("Box", (*(foot + along * u * (long - thick)), low), (thick, thick, base + head - low), post, yaw=yaw)
        top = base + head
        if roof:
            self.c.add("Box", (*at, top), (long, 2 * half + 2 * thick, 14), roof, yaw=yaw)
        else:
            for u in np.linspace(-0.5, 0.5, max(3, round(long / 90))):
                self.c.add("Box", (*(at + along * u * long), top), (12, 2 * half + 160, 18), post, yaw=yaw)
        for name, u, v, high, turn in kind.get("crown", ()):
            self.c.add(name, (*(at + along * u * long + out * v * half), top + (14 if roof else 18)), high * self.scale or size_z(self.c, name) * self.scale, yaw=yaw + turn)
        for u in np.linspace(-0.5, 0.5, 2 + 2 * round(long / 900)) if kind.get("glow") else ():
            self.c.add("Box", (*(at + along * u * (long + 6)), top - 26), (8, 2 * half, 22), kind["glow"], yaw=yaw, solid=False)
        if kind.get("lamp") or side_material:
            self.c.lamp(*at, top - 45, 2200 if self.c.data["nightGlow"] else 9000, 3400, 900, kind.get("lamp"))
        self.ground.take(tuple(at), long / 2, half + thick, math.radians(yaw), base - 5, top + 150)
        return True

    def covers(self, kinds):
        course, n = self.straights(900, 3600, 1700), 0
        i = next(course, None)
        while i is not None:
            with self.c.whole(track=True):
                done = self.cover(i, kinds[n % len(kinds)])
            n += done
            i = next_or_none(course, done)
        self.count["passages"] = n

    def hurdles(self, entries, apart):
        """Tas légers posés sur la chaussée, d'un côté puis de l'autre : à contourner, ou à renverser."""
        side, course, n = 1, self.straights(500, apart, 2400), 0
        i = next(course, None)
        while i is not None:
            parts, _, deep, _ = self.scene(entries[n % len(entries)])
            done = bool(self.try_scene(entries[n % len(entries)], i, side, max(0.0, self.wide * 0.62 - deep / 2), self.wide * 0.63, clear=-1))
            n, side = n + done, -side if done else side
            i = next_or_none(course, done)
        self.count["obstacles"] = n


    def litter(self, names, every=450.0):
        """Papiers, plaques et herbes à plat, sans collision, là où le sol est de niveau."""
        for at in np.arange(0, len(self.path) * STEP, every):
            i, name = int(at / STEP), self.pick.choice(names)
            long, deep, _ = (v * self.scale for v in self.c.sizes(name))
            x = self.path[i, :2] + self.left[i] * self.pick.uniform(-1.4, 1.4) * self.wide
            self.ground.look(self.path[i])
            floor = self.ground.level(spread(x, self.ahead[i], self.left[i], long, deep, most=3), self.path[i, 2])
            if np.ptp(floor) < 1.5:
                self.c.add(name, (*x, float(floor.max()) + 0.3), size_z(self.c, name) * self.scale, yaw=self.pick.randrange(360), solid=False)
                self.count["détails"] += 1


def next_or_none(course, answer):
    try:
        return course.send(answer)
    except StopIteration:
        return None


def size_z(c, name):
    return c.sizes(name, 0)[2]


def build(c, theme, seed=1):
    d = Dresser(c, theme, seed)
    d.covers(theme["covers"]) if theme.get("covers") else None
    d.hurdles(theme["hurdles"], theme.get("apart", 1700)) if theme.get("hurdles") else None
    d.row(theme["marks"], "repères", d.wide + 260, d.wide + theme.get("depth", 1100), (250, 900), low=260)
    d.row(theme["scenes"], "scènes", d.wide + EDGE + 6, d.wide + 620, theme.get("gap", (30, 260)), low=190)
    d.litter(theme["litter"].split()) if theme.get("litter") else None
    print("   décor : " + ", ".join(f"{n} {what}" for what, n in d.count.items()))
