"""Press, the Orchard's refinery.

Two living trunks have been trained into a frame for one huge wooden screw. It squeezes crystal in
a staved vat until it runs, and the juice sets in tanks of amber resin.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix, Vector

import kit
import orchard


def build():
    o = orchard.paints(size=1.35)
    hull = kit.part('Hull')
    x0 = 1.0
    screw = kit.part('Screw', (x0, 0, 5.0), hull, kit.spin('Z', 0.07))
    plate = kit.part('Plate', (x0, 0, 2.75), hull, kit.bob(0.16, 0.14))
    ground = orchard.bed(3, o, hull, seed=5, height=0.4, roots=9, inner=3.6)

    # The frame: two trunks that lean together and fuse into a beam over the vat.
    for side in (-1, 1):
        trunk = [(x0 + 0.2, side * 3.75, -0.2, 1.15), (x0 + 0.1, side * 3.6, 1.2, 0.95), (x0, side * 3.45, 3.6, 0.8), (x0, side * 3.05, 6.0, 0.85), (x0, side * 1.9, 7.35, 0.88), (x0, side * 0.5, 7.7, 0.95), (x0, side * -0.3, 7.7, 0.9)]
        orchard.limb('Frame trunk', trunk, o.bark, around=21, steps=5, flutes=7, groove=lambda t: 0.2 * (1 - t) ** 3 + 0.08, twist=0.06, lumps=0.16, seed=side + 2, parent=hull)
        orchard.limb('Frame brace', [(x0 + 1.9, side * 4.3, 0.0, 0.55), (x0 + 1.5, side * 4.0, 2.6, 0.42), (x0 + 0.5, side * 3.3, 5.4, 0.36), (x0 + 0.1, side * 2.2, 6.9, 0.3)], o.bark, around=12, flutes=4, twist=0.2, seed=side + 5, parent=hull)
        for v in range(2):
            orchard.limb('Frame vine', orchard.winding(trunk[:6], 2.2, 0.02, 0.13, phase=v * 0.5 + 0.2), o.vine if v else o.briar, around=6, steps=1, parent=hull)
        for i in range(5):
            a = math.radians(-100 + 50 * i) if side < 0 else math.radians(100 - 50 * i)
            c, s = math.cos(a), math.sin(a)
            orchard.limb('Trunk root', orchard.root((x0 + 0.2 + c * 0.7, side * 3.75 + s * 0.5, 0.9), (x0 + 0.2 + c * 1.9, side * 3.75 + s * 1.6 * (0.6 if s * side > 0 else 1), 0.15), 0.34, seed=i, hump=0.05, tip=0.1), o.bark, around=9, steps=4, flutes=3, seed=i, parent=hull)
        orchard.canopy('Foliage', [(x0 - 0.1, side * 3.9, 7.6, 1.25), (x0 + 0.9, side * 2.6, 8.4, 1.1)], o.foliage, hull, count=9, size=1.45, seed=side + 3, core=o.moss)
        orchard.banner((x0 - 0.95, side * 2.15, 7.0), 1.25, 2.6, (-1, 0), o, hull)
    orchard.hoop('Screw collar', (x0, 0, 7.05), (0, 0, 1), 1.0, 0.32, o.bone, around=10, count=28, swell=0.12, parent=hull)
    orchard.hoop('Screw collar', (x0, 0, 8.3), (0, 0, 1), 0.98, 0.3, o.bone, around=10, count=28, swell=0.12, seed=2, parent=hull)

    # The screw, with its turning bars and a coloured flower for a cap.
    shaft = [(0, 0, -1.9, 0.62), (0, 0, 1.0, 0.6), (0, 0, 3.0, 0.6), (0, 0, 5.0, 0.58)]
    orchard.limb('Shaft', shaft, o.wood, around=20, steps=3, lumps=0.03, parent=screw)
    for k in range(2):
        orchard.limb('Thread', orchard.winding(shaft, 6.5, 0.02, 0.17, phase=k / 2, end=0.17, steps=26), o.wood, around=6, steps=1, lumps=0.03, parent=screw)
    for k in range(4):
        a = math.tau * k / 4
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Turning bar', [(0.3 * c, 0.3 * s, 4.65, 0.24), (1.6 * c, 1.6 * s, 4.75, 0.18), (2.7 * c, 2.7 * s, 4.55, 0.16)], o.bark, around=9, steps=4, flutes=3, seed=k, parent=screw)
        kit.blob('Bar knob', (0.55, 0.55, 0.6), (2.75 * c, 2.75 * s, 4.55), o.bone, lumps=0.2, detail=2, parent=screw)
        orchard.lantern((2.35 * c, 2.35 * s, 4.45), o, screw, size=0.42, cord=0.35)
    orchard.stamp('Cap petals', orchard.petal(width=0.8), orchard.ring(8, 0.2, 5.0, 18, 1.9) + orchard.ring(6, 0.15, 5.15, 42, 1.25, turn=0.5), o.petal, screw)
    kit.blob('Cap heart', (0.8, 0.8, 0.6), (0, 0, 5.3), o.amber, lumps=0.08, detail=2, parent=screw)

    # The follower that bears down, and the staved vat of crystal under it.
    kit.lathe('Follower', [(-0.25, 1.75), (-0.15, 1.95), (0.15, 1.95), (0.3, 1.7), (0.42, 1.0), (0.75, 0.8), (0.8, 0.7)], o.wood, axis='Z', segments=36, parent=plate)
    for k in range(8):
        a = math.tau * k / 8
        orchard.limb('Follower rib', [(0.7 * math.cos(a), 0.7 * math.sin(a), 0.62, 0.15), (1.4 * math.cos(a), 1.4 * math.sin(a), 0.42, 0.13), (1.95 * math.cos(a), 1.95 * math.sin(a), 0.05, 0.1)], o.bark, around=7, steps=3, parent=plate)
    orchard.heap((x0, 0, 1.75), (4.0, 4.0, 1.7), 34, o, hull, seed=4, big=(0.6, 1.05))
    staves = 22
    for k in range(staves):
        a = math.tau * k / staves
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Stave', [(x0 + 1.85 * c, 1.85 * s, 0.1, 0.27), (x0 + 2.2 * c, 2.2 * s, 0.95, 0.28), (x0 + 2.15 * c, 2.15 * s, 1.75 + 0.12 * math.sin(k * 2.7), 0.24)], o.wood if k % 4 else o.bark, around=6, steps=2, flat=0.7, seed=k, parent=hull)
    for z, r in ((0.6, 2.36), (1.45, 2.46)):
        orchard.hoop('Vat hoop', (x0, 0, z), (0, 0, 1), r, 0.11, o.bone, around=7, count=36, swell=0.1, parent=hull)

    # Tanks of resin where the juice sets, fed by root pipes.
    for i, (x, y, r, h) in enumerate(((-1.6, -4.15, 1.05, 2.9), (-1.4, 4.2, 1.15, 3.3), (4.3, -2.0, 1.05, 3.0), (4.35, 1.4, 1.15, 3.6))):
        tank(o, hull, x, y, r, h, i)
        a = Vector((x0 + (x - x0) * 0.45, y * 0.45, 0.8))
        b = Vector((x, y, h * 0.55))
        orchard.limb('Juice pipe', [(*a, 0.2), (*(a.lerp(b, 0.35) + Vector((0, 0, 0.9))), 0.17), (*(a.lerp(b, 0.75) + Vector((0, 0, 0.8))), 0.16), (*b, 0.2)], o.vine, around=9, steps=5, flutes=3, twist=0.4, seed=i, parent=hull)

    tongue(o, hull, x0)
    orchard.undergrowth(ground, o, hull, seed=9, ferns=5, tufts=18, caps=7, clear=4.2, size=0.55, keep=lambda p: not (p.x < 0 and abs(p.y) < 2.6))
    return orchard.grown((hull, screw, plate), 0.975)


def tank(o, hull, x, y, r, h, seed):
    """A gourd of clear resin with crystal settling in it, held in bark fingers."""
    orchard.limb('Tank', [(x, y, 0.2, r * 0.6), (x, y, h * 0.25, r), (x, y, h * 0.55, r * 0.92), (x, y, h * 0.82, r * 0.5), (x, y, h, r * 0.3)], o.resin, around=18, steps=3, flutes=6, groove=0.03, lumps=0.04, seed=seed, parent=hull)
    for k in range(6):
        a = math.tau * (k + seed * 0.3) / 6
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Tank finger', [(x + c * r * 1.05, y + s * r * 1.05, 0.1, 0.22), (x + c * r * 1.1, y + s * r * 1.1, h * 0.3, 0.14), (x + c * r * 0.95, y + s * r * 0.95, h * 0.6, 0.09), (x + c * r * 0.62, y + s * r * 0.62, h * 0.8, 0.03)], o.bark, around=6, steps=3, flutes=3, seed=k + seed, parent=hull)
    kit.lathe('Tank rim', [(0, r * 0.34), (0.05, r * 0.46), (0.2, r * 0.46), (0.25, r * 0.3)], o.bone, at=(x, y, h), axis='Z', segments=18, parent=hull)
    orchard.stamp('Tank crystals', orchard.crystal(), [orchard.stand((x + 0.12 * math.cos(k * 2.2), y + 0.12 * math.sin(k * 2.2), h + 0.1), (0.4 * math.cos(k * 2.2), 0.4 * math.sin(k * 2.2), 1), k, r * (0.75 + 0.12 * (k % 3))) for k in range(5)], o.crystal, hull)


def tongue(o, hull, x0):
    """The receiving apron: a great curled leaf that harvesters tip their loads into."""
    def trough(u, v):
        wide = 2.35 - 0.85 * u
        return -5.5 + 5.1 * u, wide * v, 0.42 + 0.75 * abs(v) ** 2.6 * (0.55 + 0.45 * u) + 0.5 * u ** 1.6 + 0.04 * math.cos(v * 15)

    orchard.sheet('Tongue', trough, o.shell, 16, 18, 0.12, parent=hull)
    orchard.limb('Tongue midrib', [(*(Vector(trough(u, 0)) + Vector((0, 0, 0.02))), 0.16 - 0.06 * u) for u in (0, 0.3, 0.6, 1)], o.bone, around=8, parent=hull)
    for side in (-1, 1):
        orchard.limb('Tongue edge', [(*trough(u, side), 0.19) for u in (0, 0.25, 0.5, 0.75, 1)], o.bark, around=9, steps=5, flutes=3, twist=0.3, seed=side, parent=hull)
        for k in range(5):
            p = Vector(trough(0.1 + k * 0.19, side))
            kit.blob('Guide bead', (0.22, 0.22, 0.26), p + Vector((0, side * 0.05, 0.22)), o.lamp, lumps=0, detail=1, parent=hull)
    spots = []
    for k in range(20):
        u, v = 0.3 + 0.7 * ((k * 0.618) % 1), 0.7 * math.sin(k * 2.4)
        spots.append(orchard.stand(trough(u, v), (0.5 * math.sin(k * 1.7), 0.5 * math.cos(k * 2.9), 1), k, 0.4 + 0.45 * u))
    orchard.stamp('Loose crystal', orchard.crystal(), spots, o.crystal, hull)


if __name__ == '__main__':
    kit.preview(build, 'press', building=True)
