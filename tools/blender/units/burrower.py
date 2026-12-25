"""Burrower, the Orchard's tunnelling carrier.

A fat grub the size of a bus, plated along the back. The whole of its face is a spiral drill of
bone and thorn, and there is room for eight behind it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard


def girth(x):
    """The grub's radius and middle height at each point along it."""
    keys = kit.curve([(-4.9, 0.3, 0.7), (-4.3, 0.75, 0.95), (-3.0, 1.22, 1.3), (-1.0, 1.66, 1.62), (0.6, 1.72, 1.68), (2.4, 1.5, 1.62), (3.4, 1.2, 1.55)], 8)
    for a, b in zip(keys, keys[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return keys[0][1:] if x < keys[0][0] else keys[-1][1:]


def build():
    o = orchard.paints(size=1.2)
    grub = orchard.skin('Grub', 'b39a72', '7d6343', 1.1, rough=0.45, bump=0.6, depth=0.03, bands=2.0, dust=0.5, grime='2c1a0f')
    hull = kit.part('Hull')
    drill = kit.part('Drill', (3.35, 0, 1.55), hull, kit.spin('X', 0.5))

    # Soft folds of body, each with its plate over the top.
    segments = 9
    for i in range(segments):
        x = -4.15 + i * 0.86
        r, z = girth(x)
        orchard.limb('Fold', [(x - 0.52, 0, z, r * 0.74), (x - 0.28, 0, z, r * 0.99), (x + 0.02, 0, z, r * 1.03), (x + 0.3, 0, z, r * 0.99), (x + 0.52, 0, z, r * 0.74)], grub, around=26, steps=2, lumps=0.07, seed=i, parent=hull)

        def scute(u, v, x=x, r=r, z=z):
            # Hugs the back, flares at the trailing edge and rises to a low ridge.
            a = v * (1.28 - 0.1 * abs(2 * u - 1))
            rise = r + 0.06 + 0.34 * u ** 1.6 + 0.06 * math.cos(a * 7) * math.sin(math.pi * u) + 0.1 * max(0, 1 - abs(v) * 7)
            back = 0.12 * abs(v) ** 2
            return x + 0.55 - 1.18 * u + back, rise * math.sin(a), z + rise * math.cos(a)

        plate = orchard.sheet('Scute', scute, o.shell if i in (1, 3, 5, 7) else o.chitin, 9, 24, lambda u, v: 0.05 + 0.05 * u, parent=hull)
        edge = [max(abs(2 * k / 24 - 1) ** 3, (j / 9) ** 3) for _ in range(2) for j in range(10) for k in range(25)]
        plate.data.attributes.new('rim', 'FLOAT', 'POINT').data.foreach_set('value', edge)
        spots = [orchard.stand(Vector(scute(0.72, v)), (-1, v * 1.6, 1.4 - abs(v)), size=0.5 - 0.16 * abs(v)) for v in (-0.62, -0.3, 0.0, 0.3, 0.62)]
        orchard.thorns('Back thorns', spots, o.thorn, hull)
        # Breathing pores down each side, lit from inside: the passengers' windows.
        for side in (-1, 1):
            if 1 <= i <= 7:
                a = side * 1.5
                at = Vector((x - 0.02, (r * 1.01) * math.sin(a), z + (r * 1.01) * math.cos(a)))
                kit.blob('Pore', (0.3, 0.14, 0.2), at, o.amber, lumps=0.05, detail=2, parent=hull)
                orchard.hoop('Pore lip', at + Vector((0, side * 0.03, 0)), (0, side, 0.05), 0.17, 0.055, o.bone, around=6, count=12, squash=1.3, parent=hull)

    # Many short legs, in two sets.
    legs = []
    for i in range(6):
        x = -3.35 + i * 1.16
        r, z = girth(x)
        for j, side in enumerate((1, -1)):
            l = orchard.leg(i * 2 + j, (x, side * r * 0.72, 0.72), (x, side * (r + 0.22), 0.62), (x + 0.06, side * (r + 0.42), 0), hull, 0.5 * ((i + j) % 2), degrees=24, fold=28, axis='X')
            k, d = l.knee, l.foot
            orchard.limb('Thigh', [(0, -side * 0.15, 0.12, 0.3), (k.x * 0.5, k.y * 0.5, 0.05, 0.28), (k.x, k.y, k.z, 0.2)], o.husk, around=10, steps=3, flutes=3, parent=l.upper)
            orchard.limb('Shin', [(0, 0, 0.04, 0.2), (d.x * 0.5, d.y * 0.7, d.z * 0.45, 0.17), (d.x, d.y, d.z + 0.02, 0.05)], o.bone, around=9, steps=3, flutes=3, parent=l.lower)
            legs += [l.upper, l.lower]

    # A collar of gripping mouthparts round the drill.
    r, z = girth(3.3)
    orchard.hoop('Collar', (3.05, 0, z), (1, 0, 0), 1.26, 0.27, o.flesh, around=12, count=32, swell=0.08, parent=hull)
    orchard.hoop('Collar plate', (2.75, 0, z), (1, 0, 0), 1.45, 0.2, o.chitin, around=9, count=32, swell=0.1, parent=hull)
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Gripper', [(2.7, c * 1.42, z + s * 1.42, 0.2), (3.3, c * 1.66, z + s * 1.66, 0.17), (3.95, c * 1.55, z + s * 1.55, 0.1), (4.4, c * 1.2, z + s * 1.2, 0.012)], o.bone, around=9, steps=4, flutes=3, seed=i, parent=hull)
    for side in (-1, 1):
        for k in range(3):
            kit.blob('Eye', (0.2, 0.17, 0.17), (2.78 - k * 0.1, side * (0.62 + 0.26 * k), z + 1.58 - 0.17 * k), o.sap, lumps=0, detail=2, parent=hull)

    # The drill: a bone cone with two thorned ridges wound round it.
    cone = [(-0.35, 0, 0, 1.1), (0.1, 0, 0, 1.08), (0.7, 0, 0, 0.82), (1.4, 0, 0, 0.46), (2.0, 0, 0, 0.18), (2.35, 0, 0, 0.02)]
    orchard.limb('Drill core', cone, o.flesh, around=26, steps=5, flutes=0, lumps=0.05, parent=drill)
    for k in range(3):
        blade = orchard.winding(cone, 2.1, 0.04, 0.17, k / 3, end=0.045, steps=11)
        orchard.limb('Drill ridge', blade, o.bone, around=8, steps=1, flutes=2, groove=0.25, lumps=0.05, parent=drill)
        teeth = []
        for j in range(4, len(blade) - 6, 4):
            p = Vector(blade[j][:3])
            out = Vector((0, p.y, p.z)).normalized()
            turn = Vector((0, -out.z, out.y))
            teeth.append(orchard.stand(p + out * 0.05, out + turn * 0.7 + Vector((0.5, 0, 0)), size=0.2 + 0.24 * (1 - j / len(blade))))
        orchard.thorns('Drill teeth', teeth, o.thorn, drill, bend=0.3, fat=0.2)

    orchard.limb('Tail', [(-4.7, 0, 0.85, 0.5), (-5.1, 0, 0.95, 0.24), (-5.45, 0, 1.3, 0.02)], o.husk, around=12, flutes=4, parent=hull)
    top = lambda p, n: n.z > 0.75 and p.z > 2.0
    backs = [c for c in hull.children if c.name.startswith('Scute')]
    orchard.stamp('Moss', orchard.tuft(), [m for i, b in enumerate(backs) for m in orchard.scatter(b, 2, i, top, (0.35, 0.75), sink=0.08)], o.moss, hull)
    orchard.stamp('Sprouts', orchard.leaf(width=0.5), [m for i, b in enumerate(backs) for m in orchard.scatter(b, 4, i + 30, top, (0.4, 0.6), ahead=(-1, 0, 0), lift=0.7)], o.leaf, hull)
    return orchard.grown((hull, drill, *legs), 0.95)


if __name__ == '__main__':
    kit.preview(build, 'burrower')
