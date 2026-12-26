"""Vocabulaire commun des circuits : un script par circuit décrit ses pièces en cm et écrit Content/Circuits/<id>.json."""
import json
import math
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "Content" / "Circuits"


def xyz(x, y, z=0.0):
    return {"x": round(x, 2), "y": round(y, 2), "z": round(z, 2)}


class Circuit:
    def __init__(self, name, laps=3, sun=(-35, 60), sun_lux=60000, max_offset=300, arena=False, ambience="amb_home"):
        self.data = {"ambience": ambience, "name": name, "laps": laps, "arena": arena, "maxOffset": max_offset, "sun": {"x": sun[0], "y": sun[1]}, "sunLux": sun_lux,
                     "route": [], "pieces": [], "lamps": []}

    def route(self, *points):
        self.data["route"] = [xyz(*point) for point in points]

    def add(self, mesh, at, size=0, material=None, yaw=0.0, pitch=0.0, roll=0.0, mass=0.0, breaks=0.0, solid=True):
        """at : centre de la base. size : dimensions d'une forme simple, ou hauteur d'un objet de /Game/Props (0 : taille réelle)."""
        size = size if isinstance(size, tuple) else (0, 0, size)
        piece = {"mesh": mesh, "at": xyz(*at), "rotation": xyz(pitch, yaw, roll)}
        if any(size):
            piece["size"] = xyz(*size)
        piece.update({key: value for key, value in (("material", material), ("mass", mass), ("break", breaks)) if value})
        if not solid:
            piece["solid"] = False
        self.data["pieces"].append(piece)

    def box(self, x0, y0, x1, y1, z0, z1, material, **options):
        self.add("Box", ((x0 + x1) / 2, (y0 + y1) / 2, z0), (abs(x1 - x0), abs(y1 - y0), z1 - z0), material, **options)

    def wall(self, start, end, material, openings=(), height=260.0, thickness=12.0, skirting="Painted_White"):
        """Mur droit selon X ou Y. openings : (position le long du mur, largeur, bas, haut) pour portes et fenêtres."""
        (x0, y0), (x1, y1) = start, end
        length = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / length, (y1 - y0) / length

        def part(a, b, z0, z1, depth, surface):
            if b - a < 0.5 or z1 - z0 < 0.5:
                return
            px, py = abs(uy) * depth / 2, abs(ux) * depth / 2
            self.box(min(x0 + ux * a, x0 + ux * b) - px, min(y0 + uy * a, y0 + uy * b) - py,
                     max(x0 + ux * a, x0 + ux * b) + px, max(y0 + uy * a, y0 + uy * b) + py, z0, z1, surface)

        cursor = 0.0
        for center, width, low, high in sorted(openings):
            a, b = center - width / 2, center + width / 2
            part(cursor, a, 0, height, thickness, material)
            part(cursor, a, 0, 8, thickness + 2.5, skirting)
            part(a, b, 0, low, thickness, material)
            part(a, b, high, height, thickness, material)
            frame = thickness + 4
            part(a - 5, a, low, high + 5, frame, skirting)
            part(b, b + 5, low, high + 5, frame, skirting)
            part(a, b, high, high + 5, frame, skirting)
            cursor = b
        part(cursor, length, 0, height, thickness, material)
        part(cursor, length, 0, 8, thickness + 2.5, skirting)

    def table(self, x, y, width, depth, height, material, yaw=0.0, legs=5.0):
        """Table dont on passe entre les pieds."""
        turn = math.radians(yaw)
        self.add("Box", (x, y, height - 3), (width, depth, 3), material, yaw=yaw)
        for sx in (-1, 1):
            for sy in (-1, 1):
                dx, dy = sx * (width / 2 - legs), sy * (depth / 2 - legs)
                self.add("Box", (x + dx * math.cos(turn) - dy * math.sin(turn), y + dx * math.sin(turn) + dy * math.cos(turn), 0),
                         (legs, legs, height - 3), material, yaw=yaw)

    def ramp(self, x, y, length, width, height, material, yaw=0.0):
        """Plan incliné qui monte dans la direction yaw ; (x, y) est son milieu."""
        angle = math.degrees(math.asin(height / length))
        self.add("Box", (x, y, height / 2 - 2), (length, width, 2), material, yaw=yaw, pitch=angle)
        # Rempli dessous : une voiture ne doit pas se coincer sous le plan.
        turn, steps = math.radians(yaw), 5
        for i in range(1, steps):
            along = length * ((i + 0.5) / steps - 0.5)
            self.add("Box", (x + along * math.cos(turn), y + along * math.sin(turn), 0),
                     (length / steps, width - 1, max(0.5, height * i / steps - 2)), material, yaw=yaw)

    def lamp(self, x, y, z, lumens=2500, kelvin=2900, radius=700):
        self.data["lamps"].append({"at": xyz(x, y, z), "lumens": lumens, "kelvin": kelvin, "radius": radius})

    def save(self, name):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        (OUTPUT / f"{name}.json").write_text(json.dumps(self.data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"{name} : {len(self.data['pieces'])} pièces, {len(self.data['lamps'])} lampes")
