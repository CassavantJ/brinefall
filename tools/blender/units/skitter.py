"""Skitter, the Orchard's pack hunter.

Quick, thin and mostly legs. Its back is a single stiff leaf, and it runs with two bone blades
folded in front like a mantis at prayer.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard

TEXTURE = 1024


def build():
    o = orchard.paints(size=0.5)
    hull = kit.part('Hull')

    # A wasp-waisted body slung under the leaf.
    orchard.limb('Belly', [(-1.35, 0, 0.72, 0.03), (-1.05, 0, 0.74, 0.2), (-0.55, 0, 0.72, 0.29), (-0.12, 0, 0.78, 0.14), (0.05, 0, 0.8, 0.11), (0.35, 0, 0.82, 0.22), (0.7, 0, 0.84, 0.16)], o.husk, around=16, flutes=0, lumps=0.05, parent=hull)
    for i in range(4):
        orchard.hoop('Belly ring', (-1.02 + i * 0.22, 0, 0.73), (1, 0, 0.02), 0.2 + 0.09 * math.sin(math.pi * (0.25 + i * 0.2)), 0.035, o.bone, around=6, count=16, parent=hull)
    orchard.limb('Sting', [(-1.3, 0, 0.72, 0.07), (-1.55, 0, 0.82, 0.04), (-1.72, 0, 1.02, 0.004)], o.bone, around=7, parent=hull)

    # The leaf: folded along the midrib, toothed at the edge, curling up at the tail.
    def leaf(u, v):
        w = 0.64 * max(0.01, math.sin(math.pi * min(0.997, 0.06 + 0.94 * u) ** 0.8)) ** 0.85
        saw = 1 + 0.09 * abs(v) ** 3 * (1 - ((u * 11) % 1))
        return 0.72 - 2.35 * u, w * v * saw, 1.06 + 0.16 * math.sin(math.pi * u) - 0.26 * abs(v) ** 1.6 * w + 0.35 * max(0, u - 0.62) ** 1.6 * 2 + 0.02 * math.cos(9 * abs(v))

    orchard.sheet('Back leaf', leaf, o.petal, 34, 14, 0.03, unit=True, parent=hull)
    orchard.limb('Midrib', [(*(Vector(leaf(u, 0)) + Vector((0, 0, 0.015))), 0.045 * (1.1 - u)) for u in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], o.bone, around=7, steps=4, parent=hull)
    orchard.thorns('Back thorns', [orchard.stand(Vector(leaf(u, 0)) + Vector((0, 0, 0.03)), (-0.7, 0, 1), math.pi, 0.17 - 0.09 * u) for u in (0.12, 0.26, 0.4, 0.54, 0.68)], o.thorn, hull)

    # A narrow head, big eyes, jaws and whip feelers.
    orchard.limb('Neck', [(0.6, 0, 0.84, 0.14), (0.85, 0, 0.92, 0.09), (0.98, 0, 0.95, 0.1)], o.husk, around=10, parent=hull)
    orchard.limb('Head', [(0.92, 0, 0.98, 0.12), (1.06, 0, 0.98, 0.17), (1.26, 0, 0.9, 0.1), (1.38, 0, 0.82, 0.03)], o.husk, around=14, flutes=3, groove=0.07, lumps=0.04, parent=hull)
    orchard.plate('Crest', (1.0, 0, 1.08), 0.42, 0.3, 0.09, o.shell, rot=(0, 14, 0), thick=0.02, ridges=3, ridge=0.01, along=10, across=8, parent=hull)
    for side in (-1, 1):
        kit.blob('Eye', (0.17, 0.11, 0.13), (1.12, side * 0.13, 1.0), o.amber, lumps=0, detail=3, parent=hull)
        orchard.limb('Jaw', [(1.3, side * 0.05, 0.84, 0.035), (1.45, side * 0.1, 0.76, 0.028), (1.55, side * 0.02, 0.7, 0.004)], o.bone, around=6, steps=4, parent=hull)
        orchard.limb('Feeler', [(1.15, side * 0.06, 1.1, 0.018), (1.3, side * 0.2, 1.45, 0.014), (1.1, side * 0.42, 1.68, 0.01), (0.7, side * 0.6, 1.7, 0.005)], o.husk, around=5, steps=5, parent=hull)

    # Blades, which chop down when it strikes.
    blades = []
    for i, side in enumerate((-1, 1)):
        blade = kit.part(f'Blade{i}', (0.62, side * 0.2, 0.92), hull, kit.strike('Y', 48))
        orchard.limb('Upper arm', [(0, 0, 0, 0.09), (0.18, side * 0.14, 0.24, 0.1), (0.4, side * 0.2, 0.5, 0.065)], o.husk, around=10, flutes=3, lumps=0.05, parent=blade)
        kit.blob('Elbow', (0.16, 0.14, 0.16), (0.42, side * 0.2, 0.52), o.bone, lumps=0.08, detail=2, parent=blade)

        def scythe(u, v, side=side):
            x = 0.4 + 1.02 * u
            z = 0.52 + 0.17 * math.sin(math.pi * u * 0.9) - 0.62 * u * u
            w = 0.13 * max(0.02, (1 - u) ** 0.6) * (1 + 0.5 * math.sin(math.pi * u))
            return x - 0.28 * v * w, side * (0.2 - 0.12 * u * u), z + v * w

        orchard.sheet('Scythe', scythe, o.bone, 18, 6, lambda u, v: 0.05 * (1 - abs(v) ** 2 * 0.85) * (1.05 - u), parent=blade)
        orchard.thorns('Scythe teeth', [orchard.stand(Vector(scythe(u, -0.95)), (0.55, 0, -1), size=0.11) for u in (0.12, 0.25, 0.38, 0.51, 0.64)], o.thorn, blade, bend=0.3)
        orchard.plate('Arm guard', (0.2, side * 0.2, 0.36), 0.52, 0.24, 0.07, o.shell, rot=(side * -55, -52, 0), thick=0.018, along=8, across=8, parent=blade)
        blades.append(blade)

    legs = []
    for i, (x, reach, lean) in enumerate(((0.45, 1.02, 0.42), (0.2, 1.2, -0.08), (-0.05, 1.1, -0.72))):
        for j, side in enumerate((1, -1)):
            l = orchard.insect_leg(i * 2 + j, (x, side * 0.14, 0.78), (x + lean * 0.5, side * reach * 0.6, 1.16), (x + lean, side * reach, 0), o, hull, 0.5 * ((i + j) % 2), fat=0.075, degrees=26, fold=30, spines=4, claw=0.14)
            legs += [l.upper, l.lower]
    return orchard.grown((hull, *blades, *legs), 1.12)


if __name__ == '__main__':
    kit.preview(build, 'skitter')
