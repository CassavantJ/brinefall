"""Tender, the Orchard's gardener and foot soldier.

Robed in undyed seed silk under a cape of living leaves, behind a mask woven from a split husk. A
quill crossbow does the pruning, and the flasks on the belt hold whatever is still growing.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard
import people

TEXTURE = 1024


def build():
    o = orchard.paints(size=0.3)
    skin = kit.natural('Skin', '8a6448', '6c4a36', scale=6, rough=0.6, bump=0.1)
    robe = orchard.skin('Robe', '8c8064', '5f5540', 2.0, (5, 5, 1), rough=0.9, bump=0.5, depth=0.03, dust=0.7, size=0.4)
    leather = orchard.skin('Wrap', '4d3a26', '2c2116', 3.0, rough=0.75, bump=0.5, depth=0.02, bands=9, size=0.5)

    f = people.figure(skin, robe, leather, hold='rifle', bulk=1.06, stride=24)
    body = f.body

    # The robe: a wrapped tunic flaring from a belt, split so that the legs can move.
    def skirt(u, v):
        a = math.pi * v * 0.94 + math.pi
        r = 0.172 + 0.17 * u ** 1.2 + 0.018 * u * math.cos(a * 9)
        return -r * math.cos(a) * 0.82, -r * math.sin(a), 1.03 - 0.52 * u - 0.03 * math.cos(a * 3) * u

    orchard.sheet('Skirt', skirt, robe, 12, 60, 0.012, parent=body)
    for i, thigh in enumerate(f.thighs):
        side = (-1, 1)[i]
        orchard.sheet('Front panel', lambda u, v, side=side: (0.15 + 0.04 * u - 0.035 * v * v + 0.008 * math.cos(v * 7 + u * 3), side * 0.015 + 0.08 * v * (1 + 0.35 * u), 0.05 - 0.5 * u - 0.05 * math.cos(v * 1.5) * u), o.sail, 8, 8, 0.012, parent=thigh)
    orchard.limb('Sash', [(0.185 * math.cos(a) * 0.76, 0.19 * math.sin(a), 1.02 + 0.012 * math.sin(a * 2), 0.03) for a in (math.tau * i / 20 for i in range(21))], leather, around=8, steps=2, flat=1.0, lumps=0.2, parent=body)
    orchard.sheet('Stole', lambda u, v: (0.168 + 0.025 * math.sin(u * 3) - 0.03 * v * v, 0.0 + 0.07 * v * (0.7 + 0.5 * u), 1.44 - 0.42 * u), o.sail, 8, 6, 0.012, parent=body)

    # Cape of overlapping leaves in the owner's colour, the thing you see from above.
    for row, (count, r, z, size, tilt, spread) in enumerate(((11, 0.14, 1.3, 0.44, -62, 230), (9, 0.115, 1.42, 0.38, -48, 250), (7, 0.07, 1.525, 0.33, -30, 280))):
        spots = []
        for i in range(count):
            a = math.pi + math.radians(spread) * (i / (count - 1) - 0.5)
            t = math.radians(tilt)
            out = Vector((math.cos(a) * 0.85, math.sin(a) * 1.25, 0))
            way = out.normalized() * math.cos(t) + Vector((0, 0, math.sin(t)))
            spots.append(orchard.lie(Vector((-0.01, 0, z)) + out * r, way, out.normalized() * 0.8 + Vector((0, 0, 0.6)), size))
        orchard.stamp('Cape leaves', orchard.leaf(width=0.52, droop=0.2), spots, o.petal, body)
    orchard.limb('Cowl', [(0.13 * math.cos(a) - 0.01, 0.15 * math.sin(a), 1.545 - 0.03 * math.cos(a), 0.045) for a in (math.tau * i / 18 for i in range(19))], robe, around=9, steps=2, lumps=0.25, parent=body)

    # The husk mask: a tall split seed with ribs, narrow lit eyes and a crown of sprigs.
    orchard.limb('Hood', [(-0.05, 0, 1.56, 0.11), (-0.04, 0, 1.68, 0.138), (-0.05, 0, 1.82, 0.115), (-0.12, 0, 1.93, 0.05), (-0.2, 0, 1.97, 0.01)], robe, around=18, lumps=0.08, parent=body)

    def mask(u, v):
        w = 0.105 * max(0.05, math.sin(math.pi * min(0.985, 0.07 + 0.91 * u)) ** 0.7)
        ridge = 0.007 * math.cos(v * 13)
        return 0.065 + 0.085 * math.sqrt(max(0, 1 - (v * 0.95) ** 2)) + ridge + 0.035 * math.sin(math.pi * u), v * w, 1.94 - 0.42 * u

    orchard.sheet('Mask', mask, o.wood, 18, 20, 0.014, parent=body)
    for i in range(4):
        z = 1.86 - i * 0.075
        u = (1.94 - z) / 0.42
        orchard.limb('Mask weave', [Vector((*(Vector(mask(u, v)) + Vector((0.013, 0, 0))), 0.0075)) for v in (-0.95, -0.6, -0.2, 0.2, 0.6, 0.95)], o.bone, around=6, steps=3, parent=body)
    for side in (-1, 1):
        kit.blob('Eye', (0.025, 0.058, 0.026), (0.182, side * 0.045, 1.752), o.lamp, lumps=0, detail=2, rot=(side * 14, 0, 0), parent=body)
        orchard.limb('Sprig', [(0.0, side * 0.09, 1.82, 0.014), (-0.02, side * 0.18, 1.98, 0.01), (-0.09, side * 0.22, 2.1, 0.003)], o.bark, around=6, steps=4, parent=body)
        orchard.stamp('Sprig leaves', orchard.leaf(width=0.45), [orchard.lie((-0.02 - 0.02 * k, side * (0.15 + 0.022 * k), 1.92 + 0.05 * k), (-0.3, side * (1 - 2 * (k % 2)), 0.5), size=0.11) for k in range(4)], o.leaf, body)

    # Quill crossbow: a grown stock, two bowed limbs and a rack of quills.
    y = -0.09
    orchard.limb('Stock', [(-0.12, y, 1.2, 0.035), (0.05, y, 1.235, 0.036), (0.25, y, 1.262, 0.034), (0.55, y, 1.275, 0.028), (0.86, y, 1.285, 0.022)], o.wood, around=10, flutes=3, parent=body)
    for side in (-1, 1):
        orchard.limb('Bow', [(0.78, y, 1.285, 0.026), (0.82, y + side * 0.15, 1.3, 0.02), (0.72, y + side * 0.31, 1.3, 0.013), (0.6, y + side * 0.36, 1.3, 0.005)], o.bone, around=8, steps=5, parent=body)
        orchard.limb('String', [(0.61, y + side * 0.355, 1.3, 0.003), (0.34, y, 1.305, 0.003)], o.silk, around=4, steps=1, lumps=0, parent=body)
        orchard.stamp('Bow leaf', orchard.leaf(), [orchard.lie((0.8, y + side * 0.12, 1.31), (-0.6, side, 0.4), size=0.12)], o.leaf, body)
    orchard.thorns('Loaded quill', [orchard.stand((0.36, y, 1.312), (1, 0, 0.02), size=(0.09, 0.09, 0.62))], o.thorn, body, bend=0)
    orchard.thorns('Quill rack', [orchard.stand((-0.17 - 0.02 * (i % 2), -0.16 + 0.026 * i, 1.24), (-0.18, -0.25 + 0.05 * i, 1), size=(0.11, 0.11, 0.46)) for i in range(7)], o.thorn, body, bend=0)
    orchard.limb('Quiver', [(-0.17, -0.09, 1.08, 0.05), (-0.18, -0.09, 1.2, 0.075), (-0.19, -0.1, 1.36, 0.08)], o.husk, around=12, mouth=0.05, parent=body)

    # Glowing flasks: one large on the back, small ones along the belt.
    orchard.limb('Gourd', [(-0.2, 0.09, 1.1, 0.05), (-0.22, 0.09, 1.19, 0.092), (-0.215, 0.09, 1.31, 0.06), (-0.2, 0.09, 1.4, 0.028)], o.sap, around=14, lumps=0.04, parent=body)
    orchard.hoop('Gourd net', (-0.219, 0.09, 1.21), (0, 0, 1), 0.092, 0.008, leather, around=5, count=14, parent=body)
    for a in (40, -48, 78, -80):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        orchard.limb('Flask', [(c * 0.17, s * 0.215, 0.885, 0.02), (c * 0.172, s * 0.218, 0.915, 0.034), (c * 0.166, s * 0.212, 0.965, 0.022), (c * 0.155, s * 0.2, 1.0, 0.012)], o.sap if a > 0 else o.amber, around=10, steps=4, lumps=0, parent=body)
    return orchard.grown(f.parts)


if __name__ == '__main__':
    kit.preview(build, 'tender')
