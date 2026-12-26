"""Galerie de contrôle, hors du jeu : python gallery.py [préfixe ...] range des objets de /Game/Props le long d'une allée, dans _gallery.json."""
import sys

from kit import SIZES, Circuit

names = [name for name in SIZES if name.startswith(tuple(sys.argv[1:]) or "")]
c = Circuit("Galerie", sun=(-50, 60))
sides, ends = [-1, 1], [0.0, 0.0]
for name in names:
    x, y, z = SIZES[name]
    side = ends[1] < ends[0]
    # Tout est ramené à 2 m : on juge l'aspect ; la taille réelle est dans sizes.json.
    scale = 200 / max(x, y, z)
    c.add(name, (ends[side] + 130, sides[side] * (260 + y * scale / 2), 0), z * scale)
    print(name, sides[side], round(ends[side] + 130), (x, y, z))
    ends[side] += 260
c.box(-400, -900, max(ends) + 400, 900, -20, 0, "Concrete")
c.route(*[(x, 60 * (1 if way else -1), 5) for way in (0, 1) for x in sorted(range(0, int(max(ends)) + 1, 400), reverse=bool(way))])
c.save("_gallery")
