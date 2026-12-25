"""Thorn Post, the Orchard's gun tower.

A vine as thick as a barrel has coiled up on itself like a spring and grown one bud, which turns to
follow anything that moves.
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
    o = orchard.paints(size=0.9)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 3.35), move=kit.aim())
    gun = kit.part('Thorn', (0.95, 0, 0.95), turret, kit.recoil(0.45))
    ground = orchard.bed(1, o, hull, seed=4, height=0.3, roots=7, inner=0.9)

    # The coil, wide at the foot and tightening as it climbs, round a stake of bone.
    coil = []
    for i in range(34):
        t = i / 33
        a = math.tau * 3.1 * t + 0.6
        r = 1.12 - 0.72 * t ** 0.8
        coil.append((r * math.cos(a), r * math.sin(a), 0.22 + 2.75 * t ** 1.05, 0.36 - 0.1 * t))
    vine = orchard.limb('Coil', coil, o.vine, around=14, steps=3, flutes=5, groove=0.1, twist=0.35, lumps=0.12, parent=hull)
    orchard.limb('Coil tail', [(*coil[0][:3], 0.36), (1.0, 1.05, 0.2, 0.26), (0.55, 1.5, 0.12, 0.14), (0.0, 1.62, 0.22, 0.03)], o.vine, around=10, flutes=4, parent=hull)
    orchard.limb('Stake', [(0, 0, 0.0, 0.62), (0, 0, 1.2, 0.42), (0, 0, 2.6, 0.32), (0, 0, 3.25, 0.4)], o.bark, around=16, flutes=6, groove=0.12, twist=0.2, parent=hull)
    orchard.limb('Second vine', orchard.winding([(0, 0, 0.1, 0.95), (0, 0, 1.4, 0.75), (0, 0, 3.0, 0.3)], -2.3, 0.0, 0.12, phase=0.3, end=0.07), o.briar, around=8, steps=2, flutes=3, parent=hull)
    core = Vector((0, 0, 0))
    spikes = orchard.scatter(vine, 34, 2, lambda p, n: n.dot(Vector((p.x, p.y, 0)).normalized()) > 0.45 and p.z > 0.45, (0.3, 0.5), gap=0.28, sink=0.04)
    orchard.thorns('Thorns', spikes, o.thorn, hull, bend=0.35, fat=0.17)
    orchard.stamp('Coil leaves', orchard.leaf(width=0.5), orchard.scatter(vine, 14, 8, lambda p, n: n.z > 0.35, (0.55, 0.85), ahead=lambda p: (p.x, p.y, 0), lift=0.35), o.leaf, hull)
    orchard.stamp('Foot petals', orchard.petal(width=0.8, cup=0.25, curl=0.5), orchard.ring(5, 1.0, 0.3, 22, 0.85, turn=0.3), o.petal, hull)
    orchard.stamp('Moss', orchard.tuft(), orchard.scatter(vine, 7, 5, lambda p, n: n.z > 0.75, (0.35, 0.55), sink=0.02), o.moss, hull)

    # The bud on its neck.
    orchard.hoop('Collar', (0, 0, -0.05), (0, 0, 1), 0.42, 0.13, o.bone, around=9, count=20, swell=0.15, parent=turret)
    neck = [(0, 0, -0.25, 0.36), (-0.14, 0, 0.2, 0.29), (-0.22, 0, 0.55, 0.27), (-0.1, 0, 0.85, 0.34)]
    orchard.limb('Neck', neck, o.vine, around=14, flutes=5, groove=0.12, twist=0.6, parent=turret)
    orchard.limb('Neck briar', orchard.winding(neck, 1.4, 0.0, 0.07, phase=0.2), o.briar, around=7, steps=2, parent=turret)
    orchard.thorn_bud(o, turret, gun, x=0.0, z=0.95, size=0.655)
    orchard.stamp('Neck leaves', orchard.leaf(width=0.5), orchard.ring(5, 0.3, 0.05, 25, 0.75), o.leaf, turret)
    orchard.undergrowth(ground, o, hull, seed=6, ferns=3, tufts=9, caps=5, clear=1.35, size=0.24)
    return orchard.grown((hull, turret, gun))


if __name__ == '__main__':
    kit.preview(build, 'thorn_post', building=True, turn=150)
