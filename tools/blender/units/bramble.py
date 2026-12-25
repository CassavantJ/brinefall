"""Bramble, the Orchard's living tank.

A heart of dark wood with briar wound round it like yarn, walking on four stumps. One great bud
grows from its back on a twisted stem, and it spits the thorn it is holding.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix, Vector

import kit
import orchard


def build():
    o = orchard.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (-0.15, 0, 2.42), move=kit.aim())
    gun = kit.part('Thorn', (1.45, 0, 1.3), turret, kit.recoil(0.6))

    # The heart, and the briar wound round it.
    kit.blob('Heart', (4.3, 2.7, 1.9), (0, 0, 1.55), o.husk, lumps=0.1, detail=3, parent=hull)
    rng = random.Random(4)
    vines = []
    for i in range(15):
        tilt = Matrix.Rotation(rng.uniform(-0.75, 0.75), 3, 'Z') @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 3, 'Y')
        slide = -1.55 + 3.1 * i / 14
        fat = rng.uniform(0.15, 0.27)
        points = []
        for k in range(13):
            a = math.tau * k / 12 + i
            p = tilt @ Vector((0, math.cos(a), math.sin(a)))
            x = p.x * 1.1 + slide
            girth = math.sqrt(max(0.12, 1 - (x / 2.45) ** 2))
            points.append((x, p.y * 1.45 * girth, 1.55 + p.z * 1.02 * girth, fat * (0.85 + 0.3 * math.sin(k * 1.7 + i))))
        vines.append(orchard.limb('Briar', points, o.briar if i % 4 else o.vine, around=8, steps=2, flutes=4, groove=0.13, twist=0.5, seed=i, parent=hull))

    # Plates of chitin grown over the shoulders and rump, in the owner's colour.
    for side in (-1, 1):
        for x, w, turn in ((1.0, 1.3, 14), (-0.95, 1.35, -12)):
            orchard.plate('Shoulder plate', (x, side * 1.12, 2.2), 1.5, w, 0.36, o.shell, rot=(side * -36, 4, side * turn), ridges=5, ridge=0.03, seed=x + side, parent=hull)
    for i in range(3):
        orchard.plate('Rump plate', (-1.62 - i * 0.24, 0, 2.18 - i * 0.36), 0.95, 1.5 - i * 0.22, 0.26, o.shell, rot=(0, -28 - i * 20, 0), ridges=5, ridge=0.025, seed=i, parent=hull)
    # A blunt snout of bone with briar brows and two rows of glowing beads for eyes.
    orchard.limb('Snout', [(1.6, 0, 1.75, 0.55), (2.15, 0, 1.62, 0.5), (2.6, 0, 1.4, 0.3), (2.78, 0, 1.25, 0.12)], o.bone, flutes=6, groove=0.08, flat=0.8, parent=hull)
    for side in (-1, 1):
        orchard.limb('Brow', [(1.5, side * 0.62, 2.05, 0.16), (2.1, side * 0.5, 2.02, 0.17), (2.6, side * 0.3, 1.7, 0.12), (2.95, side * 0.36, 1.5, 0.02)], o.briar, around=10, flutes=4, parent=hull)
        for k in range(3):
            kit.blob('Eye', (0.12, 0.09, 0.1), (2.2 + k * 0.15, side * (0.5 - k * 0.075), 1.72 - k * 0.07), o.lamp, lumps=0, detail=2, parent=hull)
        orchard.limb('Tusk', [(2.2, side * 0.42, 1.3, 0.13), (2.65, side * 0.62, 1.12, 0.1), (3.05, side * 0.5, 1.2, 0.05), (3.2, side * 0.36, 1.35, 0.01)], o.bone, around=9, parent=hull)

    # Stump legs. Each has its own coil of vine.
    legs = []
    for i, (x, y, phase) in enumerate(((1.35, 1.2, 0), (1.35, -1.2, 0.5), (-1.35, 1.2, 0.5), (-1.35, -1.2, 0))):
        s, f = math.copysign(1, y), math.copysign(1, x)
        l = orchard.leg(i, (x, y, 1.55), (x + f * 0.34, y + s * 0.52, 0.95), (x + f * 0.42, y + s * 0.6, 0), hull, phase, degrees=17, fold=30)
        k, d = l.knee, l.foot
        thigh = [(-f * 0.1, -s * 0.25, 0.1, 0.5), (k.x * 0.5, k.y * 0.6, 0.02, 0.56), (k.x, k.y, k.z, 0.46)]
        orchard.limb('Thigh', thigh, o.bark, around=16, flutes=5, groove=0.1, twist=0.2, seed=i, parent=l.upper)
        orchard.plate('Hip plate', (k.x * 0.62, k.y * 0.8, 0.36), 0.95, 0.9, 0.24, o.chitin, rot=(s * -40, 0, s * f * 20), ridges=3, seed=i, parent=l.upper)
        shin = [(0, 0, 0.1, 0.42), (d.x * 0.5, d.y * 0.5, -0.4, 0.4), (d.x, d.y, d.z + 0.12, 0.52)]
        orchard.limb('Shin', shin, o.bark, around=16, flutes=5, groove=0.12, twist=0.3, seed=i + 5, parent=l.lower)
        orchard.limb('Leg vine', orchard.winding(shin, 1.4, 0.02, 0.07, phase=i * 0.3), o.vine, around=7, steps=2, parent=l.lower)
        orchard.toes((d.x, d.y, d.z), l.out, o.briar, l.lower, count=6, long=0.78, radius=0.14, spread=300, seed=i)
        legs += [l.upper, l.lower]

    # The stem and the bud. Sepals of the owner's colour hold the thorn.
    stem = [(0, 0, -0.35, 0.62), (-0.18, 0, 0.25, 0.44), (-0.32, 0, 0.75, 0.38), (-0.12, 0, 1.15, 0.5)]
    orchard.limb('Stem', stem, o.vine, around=18, flutes=6, groove=0.16, twist=0.6, parent=turret)
    for k in range(3):
        orchard.limb('Stem briar', orchard.winding(stem, 1.3, 0.02, 0.12, phase=k / 3, end=0.09), o.briar, around=6, steps=2, parent=turret)
    orchard.thorn_bud(o, turret, gun)

    # Thorns all over the briar, leaves and moss where the light falls.
    spikes = [m for i, v in enumerate(vines) for m in orchard.scatter(v, 7, i, lambda p, n: p.z > 0.9 and n.z > -0.2 and n.dot(p - Vector((0, 0, 1.55))) > 0.5, (0.22, 0.4), sink=0.04)]
    orchard.thorns('Thorns', spikes, o.thorn, hull)
    leaves = [m for i, v in enumerate(vines) for m in orchard.scatter(v, 5, i + 40, lambda p, n: n.z > 0.35, (0.35, 0.6), ahead=lambda p: (p.x, p.y, 0), lift=0.45)]
    orchard.stamp('Leaves', orchard.leaf(), leaves, o.leaf, hull)
    orchard.stamp('Stem leaves', orchard.leaf(width=0.5), orchard.ring(6, 0.42, 0.18, 28, 0.85), o.leaf, turret)
    orchard.stamp('Moss', orchard.tuft(), [m for i, v in enumerate(vines) for m in orchard.scatter(v, 1, i + 80, lambda p, n: n.z > 0.75, (0.25, 0.5), sink=0.1)], o.moss, hull)
    return orchard.grown((hull, turret, gun, *legs), 1.18)


if __name__ == '__main__':
    kit.preview(build, 'bramble', turn=-14)
