"""Mother Tree, the Orchard's headquarters.

A hollow trunk as wide as a house, grown rather than built. Light spills from its doors and up the
open throat of the trunk; decks and stairs of shelf fungus climb it, and the crown leaves a gap in
the middle to let the sky in.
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
    o = orchard.paints(size=1.7)
    hull = kit.part('Hull')
    ground = orchard.bed(4, o, hull, seed=7, height=0.5, roots=12, inner=3.6)
    cx = 0.7  # The trunk stands back a little, to leave a forecourt at -X.

    def swell(t):
        return 0.3 * (1 - t) ** 3 + 0.055

    trunk = [(cx, 0, -0.3, 4.0), (cx, 0, 1.4, 3.55), (cx, 0, 3.8, 3.0), (cx - 0.1, 0, 6.6, 2.7), (cx - 0.1, 0, 9.0, 2.85), (cx, 0, 10.6, 3.35)]
    bole = orchard.limb('Trunk', trunk, o.bark, around=66, steps=5, flutes=11, groove=swell, twist=0.02, lumps=0.13, mouth=4.6, seed=2, parent=hull)
    kit.lathe('Heartlight', [(0, 2.3), (0.4, 1.6), (0.7, 0.3)], o.sap, at=(cx, 0, 7.2), axis='Z', segments=28, parent=hull)
    orchard.hoop('Trunk lip', (cx, 0, 10.55), (0, 0, 1), 3.2, 0.34, o.bark, around=9, count=40, flutes=3, swell=0.25, parent=hull)
    rng = random.Random(11)
    for i in range(11):
        a = math.tau * (i + 0.5) / 11
        if abs(math.cos(a) + 1) < 0.12:
            continue
        far = rng.uniform(5.9, 7.1)
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Buttress', orchard.root((cx + 3.1 * c, 3.1 * s, 2.6), (cx * 0.3 + far * c, far * s, 0.05), 0.75, seed=i, hump=-0.25, tip=0.2, bends=5, wander=0.7), o.bark, around=10, steps=3, flutes=4, twist=0.15, seed=i, parent=hull)

    entrance(o, hull, cx)
    for a, z, r in ((152, 5.6, 0.42), (214, 5.0, 0.5), (196, 8.9, 0.4), (166, 8.5, 0.34), (240, 7.4, 0.42), (128, 7.7, 0.4), (262, 4.2, 0.45), (100, 4.9, 0.45), (282, 8.4, 0.36), (75, 8.2, 0.36)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        orchard.knothole((cx + 2.86 * c, 2.86 * s, z), (c, s, 0.05), r, o, hull)

    # Decks, and a stair of shelf fungus winding up to them.
    decks = ((196, 285, 6.3), (95, 172, 6.9), (-60, 60, 7.4))
    for a0, a1, z in decks:
        orchard.deck(a0, a1, 2.6, 4.75, z, o, hull, at=(cx, 0))
    steps = []
    for i in range(17):
        a = math.radians(290 - 5.4 * i)
        r = 3.65 - 0.05 * i
        steps.append(orchard.stand((cx + r * math.cos(a), r * math.sin(a), 0.75 + 0.33 * i), (0, 0, 1), a, (0.85, 0.85, 0.5)))
    orchard.stamp('Stair', orchard.mushroom(cap=0.75, tall=0.25), steps, o.bone, hull)
    for a, z, wide, long in ((238, 6.15, 1.5, 2.7), (133, 6.75, 1.5, 2.9), (262, 6.15, 1.1, 1.9)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        orchard.banner((cx + 4.85 * c, 4.85 * s, z), wide, long, (c, s), o, hull)
    # Petal parasols over the decks carry the owner's colour to the sky.
    for a, z in ((240, 6.3), (134, 6.9), (0, 7.4)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        x, y = cx + 4.1 * c, 4.1 * s
        orchard.limb('Parasol stem', [(x, y, z, 0.12), (x + 0.1, y, z + 1.2, 0.09), (x, y, z + 2.0, 0.07)], o.vine, around=7, parent=hull)
        orchard.stamp('Parasol', orchard.petal(width=0.95, cup=0.1, curl=0.5), orchard.ring(7, 0.05, z + 1.75, 4, 1.45, at=(x, y)), o.petal, hull)

    # Boughs in three groups that sway against each other, each ending in a ball of leaves.
    parts = [hull]
    tips = [(-0.5, 5.0, 13.6, 2.0), (0.4, 5.3, 14.8, 2.05), (1.3, 5.2, 13.2, 1.95), (2.12, 5.2, 14.2, 1.75), (4.2, 5.0, 13.0, 1.75), (4.95, 5.3, 14.4, 1.95)]
    for g in range(3):
        base = (cx, 0, 10.0)
        crown = kit.part(f'Crown{g}', base, hull, kit.sway('XY'[g % 2], 1.1, 0.12, g * 0.33))
        clumps = []
        for a, r, z, fat in tips[g * 2:g * 2 + 2]:
            c, s = math.cos(a), math.sin(a)
            clumps.append((r * c, r * s, z - 10, fat))
            clumps.append(((r - 0.7) * math.cos(a + 0.42), (r - 0.7) * math.sin(a + 0.42), z - 8.9, fat * 0.68))
            bough = [(2.5 * c, 2.5 * s, -1.6, 0.95), (3.1 * c, 3.1 * s, 0.6, 0.72), (r * 0.82 * c, r * 0.82 * s, (z - 10) * 0.62, 0.45), (r * c, r * s, z - 9.6, 0.14)]
            orchard.limb('Bough', bough, o.bark, around=12, steps=4, flutes=5, twist=0.15, seed=a, parent=crown)
            for k in (-1, 1):
                b = a + k * 0.36
                orchard.limb('Branch', [(3.3 * c, 3.3 * s, 1.1, 0.36), ((r - 0.6) * math.cos(b * 0.6 + a * 0.4), (r - 0.6) * math.sin(b * 0.6 + a * 0.4), (z - 10) * 0.7, 0.22), ((r + 0.2) * math.cos(b), (r + 0.2) * math.sin(b), z - 9.6, 0.05)], o.bark, around=8, steps=3, flutes=3, seed=a + k, parent=crown)
                orchard.lantern(((r - 0.7) * math.cos(b), (r - 0.7) * math.sin(b), z - 11.2), o, crown, size=0.62, cord=1.0, glow=o.sap if k > 0 else o.amber)
        orchard.canopy('Foliage', clumps, o.foliage, crown, count=6, size=2.55, seed=g, core=o.moss)
        orchard.blossoms('Blossom', clumps[::2], o, crown, each=2, size=1.3, seed=g)
        orchard.blossoms('Blossom', clumps[1::2], o, crown, each=1, size=1.2, seed=g + 5)
        parts.append(crown)

    orchard.stamp('Trunk moss', orchard.tuft(), orchard.scatter(bole, 16, 5, lambda p, n: n.z > 0.12 and p.z < 9.5, (0.7, 1.5), sink=0.12), o.moss, hull)
    orchard.undergrowth(ground, o, hull, seed=3, ferns=4, tufts=14, caps=8, clear=5.0, size=0.75, keep=lambda p: not (p.x < -3 and abs(p.y) < 2.2))
    return orchard.grown(parts, 0.9)


def entrance(o, hull, cx):
    """Tall doors like the veins of a leaf with the light behind them, under a hood of petals."""
    x = cx - 4.55
    for y, wide, high, turn in ((0, 1.35, 4.3, 0), (3.05, 0.75, 2.5, -46), (-3.05, 0.75, 2.5, 46)):
        a = math.radians(turn)
        back = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-back.y, back.x, 0))
        at = Vector((x + (0 if y == 0 else 0.75), y, 0.35))

        def spot(across, up, out, at=at, side=side, back=back, wide=wide, high=high):
            return at + side * across * wide + Vector((0, 0, up * high)) - back * out

        def arch(t):
            # T runs up one side and down the other.
            return math.cos(math.pi * t) * (1 - 0.1 * math.sin(math.pi * t)), math.sin(math.pi * t) ** 0.62

        orchard.sheet('Door glow', lambda u, v: spot(v * math.sqrt(max(0.0, 1 - u ** 3.4)), u * 0.97, -0.25 + 0.2 * (1 - v * v)), o.amber, 8, 6, 0.05, parent=hull)
        for layer, (grow, out, fat) in enumerate(((1.12, 0.1, 0.34), (1.32, -0.22, 0.42))):
            points = []
            for i in range(13):
                c, s = arch(i / 12)
                points.append((*spot(c * grow, s * (1 + (grow - 1) * 0.45) - 0.04, out), fat * wide ** 0.4 * (1 + 0.15 * math.sin(i * 2))))
            orchard.limb('Door arch', points, o.bark if layer else o.wood, around=10, steps=2, flutes=4, twist=0.2, seed=layer + y, parent=hull)
        orchard.limb('Door midrib', [(*spot(0, -0.02, 0.02), 0.11), (*spot(0.02, 0.5, 0.06), 0.09), (*spot(0, 1.0, 0.02), 0.04)], o.wood, around=7, parent=hull)
        for k in range(4):
            for s in (-1, 1):
                low = 0.04 + k * 0.2
                orchard.limb('Door vein', [(*spot(0, low, 0.03), 0.06), (*spot(s * 0.45, low + 0.12, 0.06), 0.05), (*spot(s * 0.95 * math.sqrt(1 - min(0.98, low + 0.22) ** 3), low + 0.2, 0.0), 0.035)], o.wood, around=4, steps=2, lumps=0, parent=hull)
        spots = []
        for k in range(5):
            t = math.radians(28 + 31 * k)
            top = spot(math.cos(t) * 1.25, math.sin(t) ** 0.7 * 1.08, 0.1)
            spots.append(orchard.lie(top, -back * 0.9 + side * math.cos(t) * 0.55 + Vector((0, 0, 0.42)), Vector((0, 0, 1)) + side * math.cos(t), 1.75 if y == 0 else 1.0))
        orchard.stamp('Door petals', orchard.petal(width=0.8), spots, o.petal, hull)
        for s in (-1, 1):
            orchard.lantern(spot(s * 1.55, 0.72, 0.75), o, hull, size=0.5 * wide ** 0.5, cord=0.35)
            orchard.limb('Lamp arm', [(*spot(s * 1.35, 0.55, 0.0), 0.1), (*spot(s * 1.5, 0.76, 0.35), 0.07), (*spot(s * 1.55, 0.72, 0.75), 0.03)], o.bark, around=6, steps=4, parent=hull)
    # A path of flat stones to the main door.
    for i in range(7):
        kit.blob('Paving', (0.95, 1.5 + 0.3 * math.sin(i * 2), 0.22), (x - 0.7 - i * 0.55, 0.35 * math.sin(i * 1.9), 0.46 - 0.035 * i), o.bone, lumps=0.3, seed=i, detail=2, rot=(0, 0, i * 40), parent=hull)


if __name__ == '__main__':
    kit.preview(build, 'mother_tree', building=True)
