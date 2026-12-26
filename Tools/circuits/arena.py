"""Arène grise des essais réseau et de conduite : 20 x 20 m, murs, tremplins, caisses."""
import math

from kit import Circuit

c = Circuit("Arène d'essai", sun=(-50, 30), arena=True)
c.route(*[(380 * math.cos(a * math.tau / 8), 380 * math.sin(a * math.tau / 8), 5) for a in range(8)])
c.box(-1000, -1000, 1000, 1000, -20, 0, "Concrete")
for side in (-1, 1):
    c.box(side * 1000 - 10, -1000, side * 1000 + 10, 1000, 0, 50, "Painted_White")
    c.box(-1000, side * 1000 - 10, 1000, side * 1000 + 10, 0, 50, "Painted_White")
    c.ramp(side * 700, 0, 120, 90, 20, "Oak", yaw=90)
    for i in range(3):
        c.add("Box", (side * 600, 300 + i * 40, 0), (20, 20, 20), "Cardboard", mass=0.3)
c.save("arena")
