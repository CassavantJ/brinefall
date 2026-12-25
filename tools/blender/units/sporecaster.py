"""Sporecaster, the Orchard's artillery.

A pitcher plant that has pulled up its roots and walks on them. The tall ribbed throat swallows
air and coughs out spores from the sacs that hang round its waist.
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
    skin = orchard.skin('Pitcher', '7d8436', '6a2c26', 0.8, (1, 1, 0.45), rough=0.42, bump=0.5, depth=0.02, bands=1.2, dust=0.1)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (-0.2, 0, 1.95), move=kit.aim())
    throat = kit.part('Throat', (0, 0, 0), turret, kit.recoil(0.4))

    # The root ball, with a skirt of leaves.
    ball = orchard.limb('Root ball', [(0, 0, 0.65, 0.35), (0, 0, 0.95, 0.95), (0, 0, 1.45, 1.2), (0, 0, 1.85, 0.85), (0, 0, 2.05, 0.55)], o.bark, around=30, steps=5, flutes=9, groove=0.1, twist=0.12, lumps=0.2, parent=hull)
    orchard.stamp('Skirt', orchard.petal(width=0.7, cup=0.25, curl=0.5), orchard.ring(7, 0.72, 1.72, -4, 1.6), o.petal, hull)
    orchard.stamp('Under skirt', orchard.leaf(width=0.5, droop=0.5), orchard.ring(9, 0.8, 1.55, -14, 1.7, turn=0.5), o.leaf, hull)

    # Six root legs that arch out like a spider's.
    legs = []
    for i, (a, reach) in enumerate(((38, 2.9), (-38, 2.9), (92, 2.6), (-92, 2.6), (145, 2.9), (-145, 2.9))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        l = orchard.leg(i, (c * 0.75, s * 0.75, 1.35), (c * reach * 0.62, s * reach * 0.62, 1.75), (c * reach, s * reach, 0), hull, (0, 0.5, 0.5, 0, 0, 0.5)[i], degrees=17, fold=22, axis='X')
        k, d = l.knee, l.foot
        orchard.limb('Upper root', [(-c * 0.2, -s * 0.2, 0, 0.36), (k.x * 0.5, k.y * 0.5, k.z * 0.85, 0.32), (k.x, k.y, k.z, 0.24)], o.bark, around=12, steps=5, flutes=4, groove=0.12, twist=0.3, seed=i, parent=l.upper)
        shin = [(-c * 0.08, -s * 0.08, 0.03, 0.24), (d.x * 0.45 + c * 0.14, d.y * 0.45 + s * 0.14, d.z * 0.3, 0.23), (d.x * 0.85, d.y * 0.85, d.z * 0.72, 0.16), (d.x, d.y, d.z + 0.08, 0.15)]
        orchard.limb('Lower root', shin, o.bark, around=12, steps=5, flutes=4, groove=0.12, twist=0.4, seed=i + 6, parent=l.lower)
        orchard.limb('Rootlet', orchard.winding(shin, 1.1, 0.0, 0.055, i * 0.2), o.briar, around=6, steps=2, parent=l.lower)
        orchard.toes((d.x, d.y, d.z), (c, s), o.briar, l.lower, count=4, long=0.6, radius=0.08, spread=210, seed=i, drop=0.12)
        orchard.stamp('Knee moss', orchard.tuft(), [orchard.stand((k.x, k.y, k.z + 0.16), (c * 0.3, s * 0.3, 1), i, 0.5)], o.moss, l.upper)
        legs += [l.upper, l.lower]

    # The pitcher: it swells low down, narrows, then opens into a wide lip under its lid.
    spine = [(0.0, 0, -0.35, 0.4), (-0.35, 0, 0.15, 0.72), (-0.72, 0, 0.95, 1.08), (-0.6, 0, 1.9, 0.98), (-0.1, 0, 2.75, 0.74), (0.6, 0, 3.4, 0.76), (1.05, 0, 3.72, 0.98)]
    pitcher = orchard.limb('Pitcher', spine, skin, around=36, steps=6, flutes=12, groove=0.045, lumps=0.05, mouth=1.1, parent=throat)
    end, before = Vector(spine[-1][:3]), Vector(spine[-2][:3])
    way = (end - before).normalized()
    for i, k in enumerate((8, 13, 18, 23, 28, 32)):
        path = kit.curve(spine, 6)
        x, y, z, r = path[k]
        orchard.hoop('Throat ring', (x, y, z), Vector(path[k + 1][:3]) - Vector(path[k - 1][:3]), r * 1.0, 0.085, o.husk, around=7, count=28, swell=0.15, seed=i, parent=throat)
    orchard.hoop('Lip', end, way, 0.98, 0.2, o.flesh, around=12, count=36, swell=0.12, parent=throat)
    kit.blob('Gullet glow', (1.0, 1.35, 1.35), end - way * 0.75, o.sap, lumps=0.1, detail=3, parent=throat)
    fangs = []
    side = Vector((0, 1, 0))
    up = way.cross(side)
    for i in range(16):
        a = math.tau * i / 16
        out = side * math.cos(a) + up * math.sin(a)
        fangs.append(orchard.stand(end + out * 0.9 + way * 0.1, way * 0.9 - out * 0.35, size=0.42))
    orchard.thorns('Fangs', fangs, o.thorn, throat, bend=0.0)

    # The lid, in the owner's colour, on a neck that grows up the back of the throat.
    top = end - up * 0.98
    if top.z < end.z:
        up = -up
        top = end - up * 0.98
    orchard.limb('Lid neck', [(-0.95, 0, 2.6, 0.14), (-0.35, 0, 3.6, 0.17), (*(top - way * 0.15), 0.18), (*(top + Vector((0.35, 0, 0.3))), 0.12), (*(top + Vector((1.2, 0, 0.72))), 0.06)], o.wood, around=10, flutes=3, parent=throat)

    def lid(u, v):
        w = 1.12 * max(0.02, math.sin(math.pi * min(0.997, 0.12 + 0.88 * u))) ** 0.75
        return top + Vector((-0.1 + 2.35 * u, v * w, 0.12 + 0.62 * math.sin(u * 2.7) - 0.3 * v * v * w + 0.03 * math.cos(v * 12)))

    orchard.sheet('Lid', lid, o.petal, 20, 16, 0.05, unit=True, parent=throat)

    # Spore sacs swinging at its waist.
    sacs = []
    for i, (a, high) in enumerate(((60, 1.25), (-60, 1.2), (125, 1.5), (-125, 1.45), (180, 1.75))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        far = 1.45
        orchard.limb('Sac arm', [(-0.55 + c * 0.6, s * 0.6, high - 0.1, 0.12), (-0.5 + c * 1.1, s * 1.1, high + 0.35, 0.08), (-0.45 + c * far, s * far, high + 0.1, 0.05)], o.vine, around=8, parent=turret)
        sac = kit.part(f'Sac{i}', (-0.45 + c * far, s * far, high + 0.1), turret, kit.sway('X' if i % 2 else 'Y', 9, 0.4, i * 0.21))
        orchard.limb('Sac', [(0, 0, 0.05, 0.05), (0, 0, -0.2, 0.14), (0, 0, -0.62, 0.38), (0, 0, -1.0, 0.34), (0, 0, -1.2, 0.08)], o.amber, around=18, steps=5, flutes=6, groove=0.06, lumps=0.08, seed=i, parent=sac)
        for k in range(6):
            b = math.tau * k / 6
            orchard.limb('Sac net', [(0, 0, -0.02, 0.045), (0.2 * math.cos(b), 0.2 * math.sin(b), -0.28, 0.03), (0.4 * math.cos(b), 0.4 * math.sin(b), -0.68, 0.028), (0.3 * math.cos(b), 0.3 * math.sin(b), -1.08, 0.02), (0, 0, -1.26, 0.03)], o.vine, around=5, steps=3, lumps=0, parent=sac)
        sacs.append(sac)
    orchard.stamp('Collar leaves', orchard.leaf(width=0.55), orchard.ring(8, 0.55, 0.1, 25, 0.95), o.leaf, turret)
    orchard.stamp('Moss', orchard.tuft(), orchard.scatter(ball, 8, 3, lambda p, n: n.z > 0.2, (0.4, 0.7), sink=0.1), o.moss, hull)
    return orchard.grown((hull, turret, throat, *sacs, *legs), 1.0)


if __name__ == '__main__':
    kit.preview(build, 'sporecaster', turn=-14)
