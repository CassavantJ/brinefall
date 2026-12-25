"""Rootwell, the Orchard's generator.

A ring of plaited roots holds up a pool of glowing sap. Ribs lean in over it, each dangling a bulb
that swells and sinks, and broad petals drink the light all round.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard


def build():
    o = orchard.paints(size=1.6)
    hull = kit.part('Hull')
    ground = orchard.bed(2, o, hull, seed=3, roots=11, inner=1.9)
    rng = random.Random(9)

    # The plaited rim: strands that weave in and out round the pool.
    strands = []
    for i in range(5):
        points = []
        for k in range(25):
            a = math.tau * k / 24
            w = math.tau * i / 5 + a * 3
            points.append(((2.15 + 0.3 * math.cos(w)) * math.cos(a), (2.15 + 0.3 * math.cos(w)) * math.sin(a), 0.72 + 0.32 * math.sin(w), 0.25 + 0.05 * math.sin(k + i)))
        strands.append(orchard.limb('Plait', points, o.bark, around=10, steps=4, flutes=4, twist=0.3, seed=i, parent=hull))
    kit.lathe('Basin', [(0, 2.0), (0.62, 2.1)], o.bare, at=(0, 0, 0.1), axis='Z', parent=hull)
    pool(o.sap, hull)
    for i in range(9):
        a = math.tau * i / 9 + 0.2
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Buttress', orchard.root((c * 2.25, s * 2.25, 0.95), (c * 3.5, s * 3.5, 0.0), 0.26, seed=i, hump=0.12, tip=0.08, wander=0.35), o.bark, around=10, steps=5, flutes=3, seed=i, parent=hull)

    # Ribs that lean over the water, with their bulbs.
    parts = []
    for i in range(6):
        a = math.tau * (i + 0.25) / 6
        c, s = math.cos(a), math.sin(a)
        high = 3.7 + 0.7 * math.sin(i * 2.2)
        path = [(2.35, 0.3, 0.34), (2.95, 1.5, 0.27), (2.85, high * 0.75, 0.2), (2.0, high, 0.14), (1.1, high * 0.93, 0.07), (0.95, high * 0.84, 0.03)]
        rib = orchard.limb('Rib', [(r * c, r * s, z, fat) for r, z, fat in path], o.bark, around=12, steps=7, flutes=4, twist=0.25, seed=i, parent=hull)
        orchard.stamp('Rib leaves', orchard.leaf(), orchard.scatter(rib, 12, i, lambda p, n: p.z > 1.8 and n.z > 0.0, (0.4, 0.75), ahead=(c, s, -0.2), lift=0.4), o.leaf, hull)
        orchard.thorns('Rib thorns', orchard.scatter(rib, 8, i + 9, lambda p, n: p.z < 2.6 and n.dot(Vector((c, s, 0))) > 0.2, (0.25, 0.42)), o.thorn, hull)
        bulb = kit.part(f'Bulb{i}', (0.95 * c, 0.95 * s, high * 0.84), hull, kit.bob(0.16, 0.35, i / 6))
        orchard.limb('Cord', [(0, 0, 0.35, 0.03), (0, 0, -0.35, 0.035)], o.vine, around=6, steps=2, parent=bulb)
        orchard.limb('Bulb', [(0, 0, -0.32, 0.05), (0, 0, -0.45, 0.2), (0, 0, -0.75, 0.3), (0, 0, -1.02, 0.17), (0, 0, -1.2, 0.02)], o.sap, around=12, steps=4, flutes=6, groove=0.07, lumps=0.03, parent=bulb)
        orchard.stamp('Bulb cap', orchard.leaf(width=0.6, droop=0.9), orchard.ring(5, 0.04, -0.3, -20, 0.5), o.vine, bulb)
        parts.append(bulb)

    # Petals in the owner's colour, spread flat to the sun between the ribs.
    for layer, (count, tilt, size) in enumerate(((6, 24, 1.75), (6, 6, 1.5))):
        orchard.stamp('Petals', orchard.petal(width=0.85), orchard.ring(count, 2.25, 0.95 - layer * 0.2, tilt, size, turn=0.75 + layer * 0.5), o.petal, hull)

    orchard.stamp('Plait moss', orchard.tuft(), [m for i, v in enumerate(strands) for m in orchard.scatter(v, 4, i, lambda p, n: n.z > 0.6, (0.3, 0.6), sink=0.12)], o.moss, hull)
    beads = [(2.2 * math.cos(a) * r, 2.2 * math.sin(a) * r, z) for a, r, z in ((rng.uniform(0, math.tau), rng.uniform(0.84, 1.2), rng.uniform(0.98, 1.1)) for _ in range(16))]
    for p in beads:
        kit.blob('Bead', (0.12, 0.12, 0.13), p, o.lamp, lumps=0, detail=2, parent=hull)
    orchard.undergrowth(ground, o, hull, seed=5, ferns=9, tufts=24, caps=9, clear=3.1, size=0.42)
    return orchard.grown((hull, *parts))


def pool(material, hull):
    """A sap pool with slow ripples running out from the middle."""
    def shape(u, v):
        a = math.pi * v
        r = 0.02 + 1.95 * u
        return r * math.cos(a), r * math.sin(a), 0.86 + 0.03 * math.cos(r * 9) * (1 - u * 0.6)

    orchard.sheet('Pool', shape, material, 16, 32, 0.02, parent=hull)


if __name__ == '__main__':
    kit.preview(build, 'rootwell', building=True)
