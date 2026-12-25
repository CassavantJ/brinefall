"""Gatherer, the Orchard's harvester.

A six-legged beetle bred to carry. Its back is a cup of amber resin heaped with pale crystal, its
wing cases stand open on either side, and its jaws are a pair of shovels.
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

    # The resin cup, ribbed with chitin, and what it holds.
    def cup(u, v):
        a = math.pi * v
        deep = math.sin(u * math.pi / 2)
        return -1.5 + 2.05 * math.cos(a) * deep, 1.5 * math.sin(a) * deep, 0.85 + 1.35 * (1 - math.cos(u * math.pi / 2)) ** 0.9

    orchard.sheet('Resin cup', cup, o.resin, 14, 40, 0.09, parent=hull)
    orchard.heap((-1.5, 0, 1.95), (3.5, 2.5, 1.7), 46, o, hull, seed=2, big=(0.6, 1.25))
    rim = [(-1.5 + 2.1 * math.cos(a), 1.56 * math.sin(a), 2.22 + 0.06 * math.sin(3 * a), 0.12 + 0.03 * math.sin(5 * a)) for a in (math.tau * i / 28 for i in range(29))]
    orchard.limb('Rim', rim, o.husk, around=9, steps=2, flutes=3, parent=hull)
    for i in range(4):
        x = -3.0 + i * 0.95
        w = 1.54 * math.sqrt(max(0.05, 1 - ((x + 1.5) / 2.1) ** 2))
        deep = 1.36 * math.sqrt(max(0.05, 1 - ((x + 1.5) / 2.1) ** 2))
        orchard.limb('Cup rib', [(x, w * math.cos(a), 2.2 + deep * -math.sin(a) * 1.02, 0.1) for a in (math.pi * k / 10 for k in range(11))], o.husk, around=8, steps=2, flat=1.5, lumps=0.05, seed=i, parent=hull)

    # Thorax and pronotum, a horn, and a short neck.
    orchard.limb('Thorax', [(0.2, 0, 1.55, 0.6), (0.7, 0, 1.6, 0.98), (1.5, 0, 1.55, 0.95), (2.1, 0, 1.45, 0.6)], o.husk, around=22, flutes=6, groove=0.05, lumps=0.06, flat=1.0, parent=hull)
    orchard.plate('Pronotum', (1.15, 0, 1.95), 1.9, 2.5, 0.7, o.chitin, rot=(0, 6, 0), ridges=5, ridge=0.05, thick=0.08, blunt=2.4, along=16, across=20, parent=hull)
    orchard.plate('Collar', (0.3, 0, 2.1), 0.9, 2.3, 0.62, o.shell, rot=(0, -12, 0), ridges=3, thick=0.07, parent=hull)
    orchard.limb('Horn', [(1.5, 0, 2.55, 0.26), (1.95, 0, 2.85, 0.17), (2.45, 0, 3.25, 0.09), (2.6, 0, 3.65, 0.01)], o.bone, around=12, flutes=5, twist=0.5, lumps=0.05, parent=hull)
    for side in (-1, 1):
        orchard.limb('Shoulder horn', [(1.45, side * 0.95, 2.2, 0.2), (1.8, side * 1.3, 2.4, 0.12), (2.3, side * 1.42, 2.6, 0.01)], o.bone, around=10, flutes=4, lumps=0.05, parent=hull)

    # Head: glowing eyes, feelers, and the shovel jaws, which never stop working.
    orchard.limb('Head', [(1.9, 0, 1.45, 0.5), (2.3, 0, 1.4, 0.62), (2.75, 0, 1.25, 0.45), (2.95, 0, 1.12, 0.2)], o.husk, around=20, flutes=4, groove=0.05, lumps=0.05, parent=hull)
    orchard.plate('Brow', (2.45, 0, 1.75), 1.0, 1.05, 0.26, o.shell, rot=(0, 20, 0), ridges=3, parent=hull)
    jaws = []
    for i, side in enumerate((-1, 1)):
        kit.blob('Eye', (0.34, 0.24, 0.3), (2.5, side * 0.56, 1.5), o.amber, lumps=0.02, detail=3, parent=hull)
        feeler = [(2.7, side * 0.3, 1.7, 0.05), (3.1, side * 0.65, 2.25, 0.045), (3.7, side * 1.2, 2.45, 0.035), (4.2, side * 1.7, 2.2, 0.03)]
        orchard.limb('Feeler', feeler, o.chitin, around=6, steps=5, parent=hull)
        orchard.stamp('Feeler combs', orchard.leaf(width=0.3), [orchard.lie(Vector(p[:3]), (0.5, side * 0.6 * way, 0.25 * way), size=0.32) for p in kit.curve(feeler, 5)[7:] for way in (-1, 1)], o.vine, hull)
        jaw = kit.part(f'Jaw{i}', (2.6, side * 0.42, 1.05), hull, kit.sway('Z', side * 11, 0.45))
        orchard.limb('Jaw arm', [(-0.1, 0, 0.1, 0.26), (0.35, side * 0.35, 0.0, 0.24), (0.8, side * 0.45, -0.25, 0.16)], o.husk, around=12, flutes=3, parent=jaw)

        def shovel(u, v, side=side):
            # A scooped blade that curves in towards its partner and scrapes the ground.
            turn = -0.5 + 1.75 * u
            r = 0.92 - 0.12 * u
            high = 0.44 * math.sin(math.pi * min(0.98, 0.2 + 0.72 * u)) ** 0.5
            return 0.72 + r * math.sin(turn), side * (-0.38 + r * math.cos(turn) + 0.16 * (1 - v * v) + 0.03 * math.cos(u * 34)), -0.5 + high * v - 0.08 * u

        orchard.sheet('Shovel', shovel, o.bone, 26, 8, lambda u, v: 0.09 - 0.05 * u, parent=jaw)
        teeth = [orchard.stand(Vector(shovel(u, -0.98)), (0.9, -side * 0.3, -0.35), size=0.3) for u in (0.25, 0.42, 0.59, 0.76, 0.93)]
        orchard.thorns('Teeth', teeth, o.thorn, jaw, bend=0.1)
        jaws.append(jaw)

    # Wing cases, propped open so that the load shows from above.
    for side in (-1, 1):
        def case(u, v, side=side):
            w = 0.92 * max(0.03, math.sin(math.pi * min(0.99, 0.05 + 0.94 * u ** 0.9))) ** 0.6
            y = 1.55 + w * (v + 1) * 0.66
            z = 2.4 + 1.3 * (v + 1) * w - 0.42 * (v + 1) ** 2 * w + 0.05 * math.cos(v * 14) - 0.25 * (u - 0.4) ** 2 * 2
            return 0.55 - 4.3 * u, side * (y - 0.35 * u * u), z

        orchard.sheet('Wing case', case, o.shell, 20, 16, 0.07, parent=hull)
        for k in range(5):
            u = 0.12 + k * 0.17
            a, b = Vector(case(u, -0.85)), Vector(case(u, 0.2))
            orchard.limb('Case strut', [(a.x, a.y, a.z - 0.1, 0.07), ((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2 - 0.12, 0.05), (b.x, b.y, b.z - 0.04, 0.03)], o.bone, around=6, steps=3, parent=hull)
        orchard.limb('Hinge', [(0.7, side * 1.2, 2.1, 0.2), (0.45, side * 1.5, 2.3, 0.22), (0.1, side * 1.6, 2.35, 0.12)], o.bone, around=10, parent=hull)

    # Legs, in the usual two sets of three.
    legs = []
    for i, (x, reach, lean) in enumerate(((1.6, 2.55, 0.85), (0.55, 2.9, -0.1), (-0.6, 2.75, -1.0))):
        for j, side in enumerate((1, -1)):
            l = orchard.insect_leg(i * 2 + j, (x, side * 0.85, 1.3), (x + lean * 0.45, side * reach * 0.72, 2.05 - 0.1 * i), (x + lean, side * reach, 0), o, hull, 0.5 * ((i + j) % 2), fat=0.24, claw=0.36)
            legs += [l.upper, l.lower]

    orchard.limb('Tail', [(-3.3, 0, 1.6, 0.35), (-3.75, 0, 1.65, 0.2), (-4.05, 0, 1.95, 0.02)], o.husk, around=10, flutes=4, parent=hull)
    pron = [m for m in orchard.scatter(next(c for c in hull.children if c.name.startswith('Collar')), 7, 5, lambda p, n: n.z > 0.5, (0.3, 0.55), sink=0.1)]
    orchard.stamp('Moss', orchard.tuft(), pron, o.moss, hull)
    return orchard.grown((hull, *jaws, *legs), 0.95)


if __name__ == '__main__':
    kit.preview(build, 'gatherer')
