"""Elder, the Orchard's colossus.

An old tree that got up. It walks on four great roots with its heart burning in a cage of ribs,
carries a wood of its own on its back, and settles arguments with one enormous club.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard


def build():
    o = orchard.paints(size=1.7)
    hull = kit.part('Hull')
    club = kit.part('Club', (1.0, 2.7, 9.0), hull, kit.strike('Y', 112))
    crown = kit.part('Crown', (-0.6, 0.2, 10.6), hull, kit.sway('X', 2.2, 0.14))
    hand = kit.part('Hand', (0.9, -2.5, 8.7), hull, kit.sway('Y', 7, 0.2))

    # A hunched trunk, open at the chest.
    trunk = [(-0.4, 0, 3.6, 1.1), (-0.4, 0, 4.4, 2.0), (-0.3, 0, 5.8, 1.9), (-0.2, 0, 7.3, 1.95), (0.1, 0, 8.8, 2.25), (0.2, 0, 10.0, 1.7), (0.0, 0, 10.9, 0.9)]
    body = orchard.limb('Trunk', trunk, o.bark, around=44, steps=6, flutes=11, groove=0.09, twist=0.05, lumps=0.16, parent=hull)
    orchard.limb('Shoulders', [(0.6, 2.9, 8.9, 0.9), (0.4, 1.8, 9.3, 1.35), (0.2, 0, 9.6, 1.35), (0.4, -1.7, 9.2, 1.15), (0.7, -2.6, 8.7, 0.75)], o.bark, around=22, flutes=7, groove=0.1, twist=0.1, seed=3, parent=hull)
    kit.blob('Heart', (1.8, 2.2, 2.6), (1.5, 0, 7.0), o.amber, lumps=0.25, detail=3, parent=hull)
    orchard.hoop('Heart rim', (1.75, 0, 7.0), (1, 0, 0.05), 1.42, 0.36, o.bark, around=10, count=28, squash=0.86, swell=0.25, seed=2, parent=hull)
    for i in range(5):
        z = 5.95 + i * 0.52
        w = 1.35 * math.sqrt(max(0.1, 1 - ((z - 7.0) / 1.55) ** 2))
        for side in (-1, 1):
            orchard.limb('Rib', [(1.35, side * (w + 0.25), z + 0.25, 0.2), (2.2, side * w * 0.85, z + 0.1, 0.17), (2.6, side * w * 0.42, z - 0.05, 0.11), (2.62, side * 0.12, z - 0.15, 0.02)], o.bone, around=9, steps=5, flutes=3, seed=i, parent=hull)

    # A face of knots and bark, tusked, under a heavy brow.
    orchard.limb('Head', [(1.0, 0, 9.7, 0.95), (2.0, 0, 9.75, 0.98), (2.9, 0, 9.35, 0.72), (3.3, 0, 8.95, 0.34)], o.bark, around=24, flutes=6, groove=0.09, lumps=0.2, seed=5, parent=hull)
    orchard.limb('Brow', [(1.9, -1.15, 9.75, 0.2), (2.55, -0.65, 10.2, 0.32), (2.95, 0, 10.05, 0.3), (2.55, 0.65, 10.2, 0.32), (1.9, 1.15, 9.75, 0.2)], o.bark, around=12, flutes=4, seed=8, parent=hull)
    for side in (-1, 1):
        kit.blob('Eye', (0.4, 0.42, 0.3), (2.78, side * 0.46, 9.68), o.sap, lumps=0, detail=3, parent=hull)
        orchard.limb('Beard', [(2.7, side * 0.35, 8.95, 0.22), (2.95, side * 0.45, 8.2, 0.17), (2.75, side * 0.35, 7.5, 0.05)], o.briar, around=9, flutes=3, seed=side, parent=hull)
        orchard.limb('Tusk', [(2.6, side * 0.65, 9.0, 0.25), (3.3, side * 1.05, 8.75, 0.2), (3.95, side * 0.95, 9.2, 0.11), (4.1, side * 0.7, 9.75, 0.01)], o.bone, around=10, steps=6, flutes=4, parent=hull)
        orchard.limb('Antler', [(1.7, side * 0.8, 10.3, 0.28), (1.9, side * 1.5, 11.5, 0.2), (2.7, side * 2.1, 12.4, 0.13), (3.4, side * 2.1, 13.3, 0.03)], o.bare, around=9, flutes=3, seed=side + 4, parent=hull)
        orchard.limb('Tine', [(2.0, side * 1.6, 11.7, 0.15), (1.5, side * 2.4, 12.4, 0.1), (1.6, side * 2.7, 13.1, 0.02)], o.bare, around=7, parent=hull)

    # Coloured plates across the back and shoulders.
    for side in (-1, 1):
        for i in range(3):
            orchard.plate('Shoulder plate', (0.5 - i * 0.15, side * (2.9 - i * 0.75), 9.8 + i * 0.6), 3.3 - i * 0.2, 2.1, 0.6, o.shell, rot=(side * (-52 + i * 14), 4, side * 6), ridges=5, ridge=0.06, thick=0.13, wobble=0.06, seed=i + side, parent=hull)
    for i in range(4):
        orchard.plate('Back plate', (-1.75 - 0.28 * math.sin(i * 1.0), 0, 9.6 - i * 1.25), 2.0, 2.5 - i * 0.28, 0.6, o.shell if i % 2 == 0 else o.chitin, rot=(0, -70 - i * 5, 0), ridges=5, ridge=0.05, thick=0.12, wobble=0.06, seed=i, parent=hull)

    # Four root legs that split and grip.
    legs = []
    for i, (fx, s, phase) in enumerate(((1, 1, 0), (1, -1, 0.5), (-1, 1, 0.5), (-1, -1, 0))):
        hip = (fx * 1.0 - 0.3, s * 1.05, 4.7)
        l = orchard.leg(i, hip, (fx * 2.6 - 0.2, s * 2.5, 4.0), (fx * 3.5 - 0.1, s * 3.3, 0), hull, phase, degrees=15, fold=22)
        k, d = l.knee, l.foot
        thigh = [(-fx * 0.3, -s * 0.4, 0.2, 1.05), (k.x * 0.45, k.y * 0.45, 0.15, 1.05), (k.x * 0.85, k.y * 0.85, k.z * 0.6, 0.92), (k.x, k.y, k.z - 0.1, 0.82)]
        orchard.limb('Thigh', thigh, o.bark, around=20, steps=5, flutes=6, groove=0.13, twist=0.12, lumps=0.18, seed=i, parent=l.upper)
        shin = [(-fx * 0.1, -s * 0.1, 0.35, 0.78), (d.x * 0.35 + fx * 0.2, d.y * 0.35 + s * 0.2, d.z * 0.3, 0.8), (d.x * 0.75, d.y * 0.75, d.z * 0.68, 0.62), (d.x, d.y, d.z + 0.3, 0.82)]
        orchard.limb('Shin', shin, o.bark, around=20, steps=5, flutes=6, groove=0.14, twist=0.15, lumps=0.18, seed=i + 5, parent=l.lower)
        for v in range(2):
            orchard.limb('Leg vine', orchard.winding(shin, 1.2, 0.02, 0.13, phase=i * 0.3 + v * 0.45, steps=6), o.briar if v else o.vine, around=6, steps=1, parent=l.lower)
        orchard.toes((d.x, d.y, d.z), l.out, o.bark, l.lower, count=6, long=1.7, radius=0.3, spread=300, seed=i, drop=0.35)
        orchard.plate('Knee plate', (k.x + fx * 0.45, k.y + s * 0.42, k.z + 0.35), 1.5, 1.4, 0.45, o.bone, rot=(s * -38, fx * 38, 0), ridges=3, ridge=0.05, thick=0.1, seed=i, along=10, across=10, parent=l.upper)
        orchard.stamp('Leg moss', orchard.tuft(), [orchard.stand((k.x * 0.6, k.y * 0.6, 0.95), (fx * 0.2, s * 0.3, 1), i, 1.0), orchard.stand((k.x * 0.2, k.y * 0.3, 1.15), (0, s * 0.2, 1), i + 2, 0.8)], o.moss, l.upper)
        legs += [l.upper, l.lower]

    # The club: a thick arm raised out to the side, ending in a knot of root, bone and stone.
    arm = [(-0.2, -0.5, 0.2, 1.0), (0.4, 1.1, 0.05, 0.92), (1.1, 2.2, 0.5, 0.74), (2.1, 2.7, 1.8, 0.68), (3.0, 2.8, 3.1, 0.95)]
    orchard.limb('Club arm', arm, o.bark, around=20, steps=6, flutes=6, groove=0.14, twist=0.12, lumps=0.2, seed=20, parent=club)
    for v in range(2):
        orchard.limb('Arm vine', orchard.winding(arm, 1.6, 0.02, 0.15, phase=v * 0.5, end=0.12, steps=6), o.briar if v else o.vine, around=7, steps=1, parent=club)
    head = [(2.7, 2.75, 2.7, 0.8), (3.1, 2.8, 3.3, 1.5), (3.7, 2.8, 4.2, 1.75), (4.25, 2.75, 5.0, 1.35), (4.5, 2.7, 5.4, 0.6)]
    knot = orchard.limb('Club head', head, o.bark, around=30, steps=5, flutes=7, groove=0.12, twist=0.1, lumps=0.4, seed=22, parent=club)
    middle, way = Vector(head[2][:3]), (Vector(head[3][:3]) - Vector(head[1][:3])).normalized()
    spikes = orchard.scatter(knot, 17, 6, lambda p, n: (p - middle).dot(way) > -0.9 and n.dot(way) > -0.4, (0.85, 1.35), gap=0.85, sink=0.1)
    orchard.thorns('Club spikes', spikes, o.thorn, club, bend=0.12, fat=0.24)
    for t in (-0.75, 0.55):
        orchard.hoop('Club band', middle + way * t, way, 1.72 if t < 0 else 1.66, 0.24, o.bone, around=8, count=24, swell=0.2, seed=t, parent=club)
    orchard.plate('Arm plate', (0.5, 1.2, 0.95), 1.9, 2.3, 0.5, o.shell, rot=(-24, -8, -16), ridges=3, ridge=0.05, thick=0.11, parent=club)

    # The other arm is only a branch with fingers.
    orchard.limb('Branch arm', [(0, 0.3, 0, 0.72), (0.4, -1.0, -0.8, 0.5), (1.2, -1.5, -2.2, 0.36), (2.3, -1.2, -3.1, 0.3)], o.bark, around=14, steps=6, flutes=4, twist=0.2, seed=31, parent=hand)
    for k, (dx, dy, dz) in enumerate(((1.5, 0.6, -0.5), (1.7, 0.0, -0.9), (1.4, -0.6, -1.0), (0.5, -0.7, -1.2))):
        orchard.limb('Finger', [(2.2, -1.2, -3.05, 0.24), (2.2 + dx * 0.6, -1.2 - dy * 0.9, -3.05 + dz * 0.3, 0.17), (2.2 + dx, -1.2 - dy, -3.05 + dz * 1.3, 0.02)], o.bare, around=8, steps=4, seed=k, parent=hand)
    orchard.stamp('Arm sprays', orchard.spray(), [orchard.lie((0.3 + 0.35 * k, -0.9 - 0.2 * k, -0.4 - 0.55 * k), (0.4, -1, 0.5 - k * 0.3), size=1.4) for k in range(4)], o.leaf, hand)

    # The wood it carries: boughs, foliage and blossom, open enough to see the shoulders.
    clumps = [(-2.0, -1.6, 1.9, 1.45), (-2.1, 1.7, 2.2, 1.6), (-0.8, 0.1, 3.2, 1.55), (-3.3, 0.0, 1.0, 1.4), (-0.6, -2.7, 1.8, 0.95)]
    for i, (x, y, z, r) in enumerate(clumps):
        orchard.limb('Bough', [(0.1, y * 0.1, -0.7, 0.5), (x * 0.45, y * 0.35, z * 0.3, 0.34), (x * 0.85, y * 0.85, z * 0.72, 0.22), (x, y, z + r * 0.2, 0.08)], o.bark, around=9, steps=4, flutes=3, twist=0.2, seed=i, parent=crown)
    orchard.canopy('Foliage', clumps, o.foliage, crown, count=13, size=1.6, seed=2, core=o.moss)
    orchard.blossoms('Blossom', clumps, o, crown, each=3, size=0.95, seed=4)
    orchard.stamp('Trunk moss', orchard.tuft(), orchard.scatter(body, 14, 3, lambda p, n: p.z > 7.5 and n.z > 0.1, (0.7, 1.3), sink=0.1), o.moss, hull)
    orchard.stamp('Brackets', orchard.mushroom(cap=0.9, tall=0.2), [orchard.stand(m.translation, (0, 0, 1), 0, 0.75) for m in orchard.scatter(body, 9, 12, lambda p, n: p.z < 8 and p.x < 0.9 and abs(n.z) < 0.4, gap=0.8)], o.bone, hull)
    return orchard.grown((hull, club, crown, hand, *legs))


if __name__ == '__main__':
    kit.preview(build, 'elder')
