"""Thornback, the Orchard's armour hunter.

A low, bad-tempered beast that carries a fan of quills across its shoulders. The fan swivels on its
own, folds of coloured skin stretch between the quills, and the whole row is thrown at once.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard


def build():
    o = orchard.paints()
    hull = kit.part('Hull')
    fan = kit.part('Turret', (-0.1, 0, 1.62), move=kit.aim())
    quills = kit.part('Quills', (0, 0, 0.3), fan, kit.recoil(0.45))

    # A low-slung body, wide at the shoulder, ending in a thick tail.
    body = orchard.limb('Body', [(-3.0, 0, 0.75, 0.06), (-2.5, 0, 0.8, 0.24), (-1.8, 0, 0.98, 0.52), (-0.9, 0, 1.12, 0.86), (0.2, 0, 1.18, 0.98), (1.1, 0, 1.12, 0.78), (1.7, 0, 1.0, 0.5)], o.hide, around=28, lumps=0.1, flat=0.82, parent=hull)
    for i in range(6):
        x = -2.35 + i * 0.42
        w = 0.55 + 0.27 * i if i < 5 else 1.7
        orchard.plate('Back scute', (x, 0, 1.12 + 0.17 * i - 0.012 * i * i), 0.8, w, 0.24, o.shell if i in (1, 3) else o.chitin, rot=(0, -12 + i, 0), ridges=3, ridge=0.03, seed=i, parent=hull)
    for side in (-1, 1):
        for i in range(6):
            x = -1.9 + i * 0.52
            r = (0.5, 0.72, 0.88, 0.97, 0.98, 0.9)[i]
            orchard.plate('Flank scale', (x, side * (r + 0.02), 1.2), 0.72, 0.85, 0.16, o.chitin, rot=(side * -72, 0, side * (14 - 5 * i)), ridges=1, seed=i, along=10, across=8, parent=hull)
        orchard.thorns('Flank thorns', [orchard.stand((-2.2 + i * 0.42, side * (0.42 + 0.62 * math.sin(math.pi * (0.1 + i * 0.09))), 1.32), (-0.7, side, 0.45), size=0.42) for i in range(9)], o.thorn, hull)
    orchard.thorns('Tail thorns', [orchard.stand((-2.95 + i * 0.2, side * 0.14, 0.9 + i * 0.06), (-0.8, side * 0.7, 0.8), size=0.42 - 0.03 * i) for i in range(5) for side in (-1, 1)], o.thorn, hull)

    # A blunt wedge of a head carried close to the ground.
    orchard.limb('Head', [(1.5, 0, 1.05, 0.52), (2.0, 0, 0.98, 0.55), (2.6, 0, 0.8, 0.36), (3.0, 0, 0.66, 0.17)], o.hide, around=20, lumps=0.08, flat=0.85, parent=hull)
    orchard.plate('Skull', (2.2, 0, 1.18), 1.55, 1.0, 0.36, o.bone, rot=(0, 17, 0), keel=0.35, ridges=3, ridge=0.04, thick=0.07, parent=hull)
    orchard.limb('Beak', [(2.6, 0, 0.84, 0.28), (3.0, 0, 0.72, 0.19), (3.28, 0, 0.5, 0.03)], o.bone, around=12, flutes=3, parent=hull)
    for side in (-1, 1):
        kit.blob('Eye', (0.18, 0.12, 0.13), (2.45, side * 0.42, 1.02), o.amber, lumps=0, detail=3, parent=hull)
        orchard.limb('Cheek horn', [(1.95, side * 0.5, 0.95, 0.17), (1.9, side * 0.9, 1.0, 0.12), (2.25, side * 1.22, 1.12, 0.01)], o.bone, around=9, flutes=3, parent=hull)
        orchard.limb('Lower jaw', [(1.9, side * 0.3, 0.62, 0.16), (2.5, side * 0.2, 0.5, 0.12), (2.95, side * 0.05, 0.5, 0.04)], o.hide, around=9, parent=hull)

    # Sprawling legs with heavy claws.
    legs = []
    for i, (x, y, phase, reach) in enumerate(((1.0, 0.75, 0, 0.35), (1.0, -0.75, 0.5, 0.35), (-1.25, 0.6, 0.5, -0.3), (-1.25, -0.6, 0, -0.3))):
        s = math.copysign(1, y)
        l = orchard.leg(i, (x, y, 1.0), (x + reach * 0.7, y + s * 0.78, 0.82), (x + reach * 1.3, y + s * 1.0, 0), hull, phase, degrees=24, fold=26, axis='X')
        k, d = l.knee, l.foot
        orchard.limb('Thigh', [(0, 0, 0, 0.42), (k.x * 0.5, k.y * 0.5, 0.05, 0.42), (k.x, k.y, k.z, 0.27)], o.hide, around=16, lumps=0.12, seed=i, parent=l.upper)
        orchard.plate('Thigh plate', (k.x * 0.5, k.y * 0.6, 0.3), 0.8, 0.8, 0.2, o.chitin, rot=(s * -26, 0, 0), ridges=3, seed=i, along=10, across=10, parent=l.upper)
        orchard.limb('Shin', [(0, 0, 0.05, 0.27), (d.x * 0.4, d.y * 0.6, -0.35, 0.23), (d.x, d.y, d.z + 0.1, 0.22)], o.hide, around=14, lumps=0.12, seed=i + 4, parent=l.lower)
        orchard.thorns('Elbow thorn', [orchard.stand((0, s * 0.18, 0.02), (-0.6, s, 0.5), size=0.38)], o.thorn, l.lower)
        for a in (-55, -18, 18, 55):
            c = math.atan2(s * 0.45, 1) + math.radians(a)
            orchard.limb('Claw', [(d.x, d.y, d.z + 0.14, 0.13), (d.x + 0.25 * math.cos(c), d.y + 0.25 * math.sin(c), d.z + 0.15, 0.09), (d.x + 0.48 * math.cos(c), d.y + 0.48 * math.sin(c), d.z + 0.01, 0.01)], o.bone, around=7, steps=3, parent=l.lower)
        legs += [l.upper, l.lower]

    # The fan: a hump of muscle, two rows of quills and a coloured web along the front row.
    orchard.limb('Fan root', [(0, -0.85, -0.12, 0.2), (0.02, -0.45, 0.16, 0.36), (0.02, 0, 0.26, 0.42), (0.02, 0.45, 0.16, 0.36), (0, 0.85, -0.12, 0.2)], o.flesh, around=18, flutes=7, groove=0.07, parent=fan)
    kit.lathe('Fan collar', [(-0.3, 0.98), (-0.1, 0.95), (0.05, 0.75)], o.chitin, axis='Z', segments=32, parent=fan)

    def ray(t, lean, long):
        # A quill's base and tip. T runs from -1 at the right edge to 1 at the left.
        a = t * 1.28
        way = Vector((math.sin(lean), math.sin(a) * math.cos(lean), math.cos(a) * math.cos(lean))).normalized()
        base = Vector((0.05, 0.72 * math.sin(a), -0.32 + 0.42 * math.cos(a)))
        return base, way, long * (1 - 0.24 * t * t)

    for count, lean, long, fat in ((11, 0.9, 3.1, 0.066), (12, 0.42, 2.7, 0.055), (9, -0.1, 1.9, 0.05)):
        spots = []
        for i in range(count):
            base, way, size = ray(2 * i / (count - 1) - 1, lean, long)
            spots.append(orchard.stand(base, way, 0, (fat / 0.06 * 0.9, fat / 0.06 * 0.9, size)))
        orchard.thorns('Quill row', spots, o.thorn, quills, bend=0.12, fat=0.075)

    def web(u, v):
        base, way, size = ray(v, 0.9, 3.1)
        scallop = 0.84 - 0.16 * abs(math.sin(math.pi * 5 * v)) ** 0.7
        fold = 0.05 * math.cos(math.pi * 10 * v)
        return base + way * size * scallop * (0.08 + 0.92 * u) + Vector((-0.05 - fold * u, 0, fold * u))

    orchard.sheet('Web', web, o.sail, 8, 60, 0.02, parent=quills)
    orchard.stamp('Moss', orchard.tuft(), orchard.scatter(body, 9, 3, lambda p, n: n.z > 0.8 and p.x < 0.9, (0.25, 0.5), sink=0.02), o.moss, hull)
    return orchard.grown((hull, fan, quills, *legs), 0.97)


if __name__ == '__main__':
    kit.preview(build, 'thornback', turn=-14)
