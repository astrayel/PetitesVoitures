"""Plans vus de dessus, pour relire les circuits sans le moteur : python preview.py plan.png <id> ..."""
import json
import math
import sys

from PIL import Image, ImageDraw

import kit
import mesh

CELL = 640


def plan(name):
    c = kit.Circuit("")
    c.data = json.loads((kit.OUTPUT / f"{name}.json").read_text(encoding="utf-8"))
    path = mesh.spline([tuple(p.values()) for p in c.data["route"]], 15.0)
    boxes = sorted(c.boxes(), key=lambda b: b[5])
    low, high = path[:, :2].min(0) - 500, path[:, :2].max(0) + 500
    scale = CELL / max(high - low)
    image = Image.new("RGB", (CELL, CELL), "white")
    draw = ImageDraw.Draw(image)
    place = lambda x, y: ((x - low[0]) * scale, (y - low[1]) * scale)
    for (x, y), hx, hy, yaw, bottom, top, _, mass in boxes:
        corners = [place(x + u * hx * math.cos(yaw) - v * hy * math.sin(yaw), y + u * hx * math.sin(yaw) + v * hy * math.cos(yaw)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if top <= 4 + path[:, 2].min():
            draw.polygon(corners, fill=(235, 232, 225))
        elif bottom < path[:, 2].max() + 14:
            draw.polygon(corners, fill=(240, 150, 60) if mass else (120, 130, 145), outline=(60, 60, 70))
    heights = path[:, 2]
    span = max(1.0, heights.max() - heights.min())
    for a, b in zip(path[:-1], path[1:]):
        h = (a[2] - heights.min()) / span
        draw.line([place(*a[:2]), place(*b[:2])], fill=(int(40 + 200 * h), 60, int(220 - 200 * h)), width=4)
    draw.ellipse([v - 7 for v in place(*path[0, :2])] + [v + 7 for v in place(*path[0, :2])], fill=(0, 160, 60))
    draw.text((6, 6), name, fill="black")
    return image


if __name__ == "__main__":
    target, names = sys.argv[1], sys.argv[2:]
    columns = min(3, len(names))
    sheet = Image.new("RGB", (columns * CELL, -(-len(names) // columns) * CELL), "white")
    for i, name in enumerate(names):
        sheet.paste(plan(name), (i % columns * CELL, i // columns * CELL))
    sheet.save(target)
