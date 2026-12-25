"""Quill Spire, the Orchard's answer to aircraft.

A spine grown on its own, one great vertebra on another. The head swivels, and the sheaf of quills
it holds is loosed all together at the sky.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard

TEXTURE = 1024


def build():
    o = orchard.paints(size=0.9)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 3.55), move=kit.aim())
    sheaf = kit.part('Sheaf', (0.1, 0, 0.55), turret, kit.recoil(0.3))
    ground = orchard.bed(1, o, hull, seed=14, height=0.3, roots=6, inner=0.6)

    # Vertebrae, each with a ring, three hooked wings and a back spine; roots grip the lowest.
    count = 6
    for i in range(count):
        t = i / (count - 1)
        z, r = 0.55 + 0.52 * i, 0.62 - 0.27 * t
        orchard.limb('Vertebra', [(0, 0, z - 0.26, r * 0.7), (0, 0, z - 0.17, r), (0, 0, z, r * 0.78), (0, 0, z + 0.15, r * 0.98), (0, 0, z + 0.24, r * 0.68)], o.bone, around=18, steps=3, flutes=6, groove=0.06, lumps=0.1, seed=i, parent=hull)
        orchard.hoop('Gristle', (0, 0, z + 0.27), (0, 0, 1), r * 0.62, 0.075, o.flesh, around=7, count=18, parent=hull)
        for k in range(3):
            a = math.tau * (k + 0.33 * (i % 3)) / 3 + 0.4
            c, s = math.cos(a), math.sin(a)
            far = 1.32 - 0.62 * t
            orchard.limb('Wing', [(c * r * 0.7, s * r * 0.7, z, 0.17 - 0.05 * t), (c * far * 0.75, s * far * 0.75, z + 0.1, 0.12 - 0.04 * t), (c * far, s * far, z + 0.42, 0.06), (c * far * 0.93, s * far * 0.93, z + 0.8 - 0.2 * t, 0.006)], o.bone, around=9, steps=4, flutes=3, groove=0.1, seed=k, parent=hull)
    for i in range(6):
        a = math.tau * i / 6
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Grip root', orchard.root((c * 0.45, s * 0.45, 0.85), (c * 1.55, s * 1.55, 0.1), 0.2, seed=i, hump=0.1, tip=0.05), o.bark, around=9, steps=4, flutes=3, twist=0.3, seed=i, parent=hull)
    # Loose quills all the way up, and a creeper that has found its way in.
    rng = random.Random(5)
    spots = []
    for i in range(54):
        a, z = i * 2.39996, 0.75 + 2.55 * i / 54
        r = 0.5 - 0.24 * i / 54
        spots.append(orchard.stand((r * math.cos(a), r * math.sin(a), z), (math.cos(a), math.sin(a), rng.uniform(0.35, 0.95)), rng.uniform(0, 6), (0.32, 0.32, rng.uniform(0.75, 1.25))))
    orchard.thorns('Side quills', spots, o.thorn, hull, bend=0.12, fat=0.1)
    creeper = orchard.limb('Creeper', orchard.winding([(0, 0, 0.3, 0.68), (0, 0, 1.8, 0.52), (0, 0, 3.2, 0.36)], 2.1, 0.0, 0.085, phase=0.1), o.vine, around=7, steps=2, flutes=3, parent=hull)
    orchard.stamp('Creeper leaves', orchard.leaf(width=0.5), orchard.scatter(creeper, 13, 3, lambda p, n: n.z > 0.1, (0.35, 0.55), ahead=lambda p: (p.x, p.y, -0.1), lift=0.35), o.leaf, hull)
    orchard.stamp('Foot petals', orchard.petal(width=0.8, cup=0.25, curl=0.5), orchard.ring(5, 0.85, 0.42, 20, 0.8), o.petal, hull)

    # The head: a cup of muscle in a ruff of petals, tipped back to hold the sheaf at the sky.
    lean = Vector((0.62, 0, 0.78)).normalized()
    side = Vector((0, 1, 0))
    up = lean.cross(side)
    orchard.hoop('Collar', (0, 0, -0.08), (0, 0, 1), 0.36, 0.13, o.bone, around=9, count=20, swell=0.15, parent=turret)
    cup = [Vector((0, 0, -0.2)), Vector((-0.08, 0, 0.12)), Vector((0.0, 0, 0.42)), Vector((0.0, 0, 0.42)) + lean * 0.42]
    orchard.limb('Cup', [(*p, r) for p, r in zip(cup, (0.3, 0.33, 0.5, 0.62))], o.husk, around=20, steps=5, flutes=7, groove=0.07, mouth=0.35, parent=turret)
    orchard.hoop('Cup lip', cup[-1], lean, 0.6, 0.1, o.flesh, around=8, count=22, parent=turret)
    ruff = []
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        out = side * math.cos(a) + up * math.sin(a)
        ruff.append(orchard.lie(cup[-1] + out * 0.5 - lean * 0.12, out * 0.85 + lean * 0.5, lean - out * 0.4, 0.95))
    orchard.stamp('Ruff', orchard.petal(width=0.8, cup=0.25, curl=0.45), ruff, o.petal, turret)
    for s in (-1, 1):
        for k in range(3):
            kit.blob('Eye', (0.13, 0.1, 0.13), (0.4 - 0.13 * k, s * (0.32 + 0.07 * k), 0.2 + 0.07 * k), o.sap, lumps=0, detail=2, parent=turret)
        orchard.limb('Horn', [(-0.15, s * 0.42, 0.3, 0.13), (-0.42, s * 0.75, 0.5, 0.1), (-0.5, s * 0.95, 1.0, 0.05), (-0.3, s * 1.0, 1.45, 0.006)], o.bone, around=8, steps=4, flutes=3, parent=turret)
    quills = []
    for i in range(37):
        r = 0.44 * math.sqrt((i + 0.4) / 37)
        a = i * 2.39996
        out = side * math.cos(a) + up * math.sin(a)
        way = lean + out * r * 0.95
        quills.append(orchard.stand(out * r - lean * 0.1, way, a, (0.5, 0.5, 2.15 - 1.3 * r + 0.18 * math.sin(i * 1.9))))
    orchard.thorns('Quills', quills, o.thorn, sheaf, bend=0.03, fat=0.1)
    kit.blob('Sheaf root', (0.8, 0.95, 0.75), -lean * 0.12, o.sap, lumps=0.12, detail=2, parent=sheaf)
    orchard.undergrowth(ground, o, hull, seed=8, ferns=3, tufts=9, caps=5, clear=1.2, size=0.24)
    return orchard.grown((hull, turret, sheaf))


if __name__ == '__main__':
    kit.preview(build, 'quill_spire', building=True, turn=150)
