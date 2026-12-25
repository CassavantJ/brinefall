"""Grafting Shed, the Orchard's laboratory.

A greenhouse of bent branches glazed with sheets of resin. Some panes have been let out to make
room, because whatever is growing in there has stopped fitting.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix, Vector

import kit
import orchard

RIBS = 14
PROFILE = [(4.35, 0.3), (4.6, 1.6), (4.35, 3.1), (3.55, 4.7), (2.35, 6.0), (1.2, 6.75)]


def build():
    o = orchard.paints(size=1.4)
    pane = orchard.brew('Resin pane', 'a4641c', '4c260a', 0.55, 0.9, rough=0.08, low=0.3, veins=1.5)
    green = orchard.brew('Green pane', '71803a', '2c3a16', 0.5, 0.9, rough=0.08, low=0.3, veins=1.5)
    hull = kit.part('Hull')
    ground = orchard.bed(3, o, hull, seed=41, height=0.35, roots=8, inner=4.9)
    cx = 0.55
    fine = kit.curve(PROFILE, 6)

    def skin(a, t, grow=0.0):
        """A point on the glasshouse: round it by a, and up it from 0 to 1."""
        k = t * (len(fine) - 1)
        i = min(int(k), len(fine) - 2)
        r, z = (fine[i][j] + (fine[i + 1][j] - fine[i][j]) * (k - i) for j in (0, 1))
        return Vector((cx + (r + grow) * math.cos(a), (r + grow) * math.sin(a), z))

    # Branch ribs, rings to tie them, and a crown where they meet.
    for i in range(RIBS):
        a = math.tau * (i + 0.5) / RIBS
        wander = [0.025 * math.sin(i * 3 + k * 2) for k in range(7)]
        orchard.limb('Rib', [(*skin(a + wander[k], k / 6), 0.25 - 0.016 * k) for k in range(7)], o.bark, around=9, steps=4, flutes=3, twist=0.25, seed=i, parent=hull)
        foot = skin(a, 0)
        orchard.limb('Rib foot', orchard.root((foot.x, foot.y, 0.85), (max(-5.6, min(5.6, foot.x + 0.95 * math.cos(a))), 5.45 * math.sin(a), 0.1), 0.26, seed=i, hump=0.0, tip=0.08), o.bark, around=8, steps=3, flutes=3, seed=i, parent=hull)
    levels = (0.02, 0.27, 0.51, 0.76, 1.0)
    for j, t in enumerate(levels[1:]):
        ring = [(*skin(math.tau * k / 42, t, 0.02), 0.14 if j < 3 else 0.24) for k in range(43)]
        orchard.limb('Tie ring', ring, o.wood if j < 3 else o.bark, around=8, steps=1, flutes=3, seed=j, parent=hull)

    # Panes, row by row. The door takes one in front, the growths have pushed out the rest.
    rng = random.Random(8)
    for j in range(4):
        rows = {pane: [], green: []}
        opened = []
        for i in range(RIBS):
            a = math.tau * i / RIBS
            if j <= 1 and abs(i - RIBS / 2) < 1:
                continue
            turn = Matrix.Translation((cx, 0, 0)) @ Matrix.Rotation(a, 4, 'Z')
            if j == 3 and i % 3 != 1 or j == 2 and i in (2, 4, 5, 6, 8, 9, 10, 12):
                if (i + j) % 2 == 0:
                    opened.append((turn, a))
                continue
            rows[green if (i * 5 + j * 3) % 7 < 2 else pane].append(turn)
        for paint, places in rows.items():
            orchard.stamp(f'Pane {j}', glazing(j, levels, skin, cx), places, paint, hull)
        for turn, a in opened:
            # Propped open from the top edge.
            top = skin(0, levels[j + 1]) - Vector((cx, 0, 0))
            hinge = turn @ Matrix.Translation(top) @ Matrix.Rotation(math.radians(-52), 4, 'Y') @ Matrix.Translation(-top)
            orchard.stamp(f'Pane {j}', glazing(j, levels, skin, cx), [hinge], pane, hull)
            low = hinge @ (skin(0, levels[j] + 0.02) - Vector((cx, 0, 0)))
            orchard.limb('Pane prop', [(*skin(a, levels[j] + 0.02), 0.05), (*low, 0.04)], o.bone, around=5, steps=1, parent=hull)

    porch(o, hull, skin(math.pi, 0.0))
    parts = [hull] + growths(o, hull, cx, rng)
    orchard.undergrowth(ground, o, hull, seed=11, ferns=5, tufts=16, caps=8, clear=5.0, size=0.5, keep=lambda p: not (p.x < -3.5 and abs(p.y) < 1.4))
    # Jars of cuttings along the wall.
    for i, a in enumerate((2.45, 2.62, 2.8, -2.42, -2.6)):
        r = 5.15
        x, y, h = cx + r * math.cos(a), r * math.sin(a), 0.75 + 0.2 * math.sin(i * 2)
        orchard.limb('Jar', [(x, y, 0.3, 0.2), (x, y, 0.45, 0.3), (x, y, h, 0.29), (x, y, h + 0.22, 0.17)], o.sap if i % 2 else o.amber, around=12, steps=3, lumps=0, parent=hull)
        orchard.hoop('Jar rim', (x, y, h + 0.24), (0, 0, 1), 0.17, 0.05, o.bone, around=6, count=12, parent=hull)
        orchard.stamp('Cutting', orchard.leaf(width=0.4), orchard.ring(4, 0.03, h + 0.24, 55, 0.6, turn=i * 0.3, at=(x, y)), o.leaf, hull)
    return orchard.grown(parts, 0.94)


def glazing(j, levels, skin, cx):
    """One bulging sheet of resin that fits between two ribs in a row, ready to be turned into place."""
    half = math.pi / RIBS * 0.93

    def shape(u, v):
        t = levels[j] + 0.012 + (levels[j + 1] - levels[j] - 0.024) * u
        return skin(v * half, t, 0.02 + 0.14 * (1 - v * v) * math.sin(math.pi * u)) - Vector((cx, 0, 0))

    bm, _ = orchard._sheet(shape, 5, 5, 0.06)
    return bm


def porch(o, hull, at):
    """A pointed arch grown from two trunks, with a lit door and a hood of petals."""
    x = at.x - 0.75
    for side in (-1, 1):
        orchard.limb('Porch post', [(x - 0.15, side * 1.35, 0.1, 0.42), (x - 0.1, side * 1.25, 1.5, 0.27), (x - 0.05, side * 0.95, 2.8, 0.25), (x, side * 0.25, 3.7, 0.22), (x + 0.1, side * -0.45, 4.25, 0.05)], o.bark, around=11, steps=5, flutes=4, twist=0.25, seed=side, parent=hull)
        orchard.limb('Porch rail', [(x, side * 1.1, 2.4, 0.18), (at.x + 0.5, side * 1.1, 2.7, 0.18)], o.bark, around=8, parent=hull)
        orchard.lantern((x - 0.35, side * 1.3, 2.6), o, hull, size=0.45, cord=0.3)
        orchard.limb('Lamp arm', [(x - 0.1, side * 1.15, 2.3, 0.08), (x - 0.35, side * 1.3, 2.6, 0.04)], o.bark, around=6, parent=hull)
    orchard.sheet('Door', lambda u, v: (x + 0.35 - 0.12 * (1 - v * v), v * 1.12 * math.sqrt(max(0, 1 - u ** 3)), 0.35 + 3.0 * u), o.amber, 12, 8, 0.05, parent=hull)
    orchard.limb('Door midrib', [(x + 0.2, 0, 0.35, 0.1), (x + 0.17, 0, 1.8, 0.08), (x + 0.24, 0, 3.3, 0.03)], o.wood, around=7, parent=hull)
    for k in range(4):
        for side in (-1, 1):
            z = 0.6 + 0.6 * k
            orchard.limb('Door vein', [(x + 0.18, 0, z, 0.055), (x + 0.2, side * 0.5, z + 0.35, 0.045), (x + 0.3, side * 1.02 * math.sqrt(max(0.05, 1 - ((z + 0.2) / 3.2) ** 3)), z + 0.5, 0.03)], o.wood, around=5, steps=3, lumps=0, parent=hull)
    hood = [orchard.lie((x + 0.1, math.sin(t) * 1.35, 2.35 + 1.45 * math.cos(t)), (-0.95, math.sin(t) * 0.7, 0.45 * math.cos(t) + 0.1), (0, math.sin(t), math.cos(t) + 0.3), 1.55) for t in (-1.15, -0.58, 0, 0.58, 1.15)]
    orchard.stamp('Porch petals', orchard.petal(width=0.85), hood, o.petal, hull)
    for i in range(4):
        kit.blob('Paving', (0.8, 1.35, 0.2), (x - 0.35 - i * 0.42, 0.2 * math.sin(i * 2.4), 0.36 - 0.03 * i), o.bone, lumps=0.3, seed=i, detail=2, rot=(0, 0, i * 50), parent=hull)


def growths(o, hull, cx, rng):
    """What they are growing: fiddleheads, lit bulbs, and one enormous bloom out through the roof."""
    parts = []
    giant = kit.part('Bloom', (cx + 0.3, 0, 1.0), hull, kit.sway('Y', 2.2, 0.15))
    stem = [(0, 0, -0.6, 0.75), (-0.25, 0.1, 1.6, 0.5), (0.2, -0.1, 3.8, 0.42), (-0.1, 0, 5.6, 0.36), (-0.35, 0, 7.0, 0.45)]
    orchard.limb('Bloom stem', stem, o.vine, around=16, steps=6, flutes=5, groove=0.12, twist=0.25, parent=giant)
    orchard.thorns('Bloom thorns', [orchard.stand(Vector(p[:3]) + Vector((math.cos(k * 2.4), math.sin(k * 2.4), 0)) * p[3] * 0.9, (math.cos(k * 2.4), math.sin(k * 2.4), 0.4), size=0.5) for k, p in enumerate(kit.curve(stem, 5)[4:])], o.thorn, giant)
    face = Vector((-0.42, 0, 0.9)).normalized()
    side = Vector((0, 1, 0))
    up = face.cross(side)
    head = Vector(stem[-1][:3])
    for count, out_, size, lift, paint in ((9, 0.45, 2.35, 0.28, o.petal), (7, 0.35, 1.6, 0.75, o.petal)):
        places = []
        for k in range(count):
            a = math.tau * (k + 0.5 * (count == 7)) / count
            flat = side * math.cos(a) + up * math.sin(a)
            places.append(orchard.lie(head + flat * out_, flat + face * lift, face, size))
        orchard.stamp('Bloom petals', orchard.petal(width=0.62), places, paint, giant)
    orchard.limb('Bloom throat', [(*(head - face * 0.3), 0.5), (*(head + face * 0.15), 0.62), (*(head + face * 0.5), 0.68)], o.flesh, around=18, flutes=9, groove=0.06, mouth=0.4, parent=giant)
    kit.blob('Bloom heart', (0.95, 0.95, 0.8), head + face * 0.3, o.amber, lumps=0.2, detail=3, parent=giant)
    for k in range(7):
        a = math.tau * k / 7
        flat = side * math.cos(a) + up * math.sin(a)
        orchard.limb('Stamen', [(*(head + face * 0.4 + flat * 0.25), 0.05), (*(head + face * 1.1 + flat * 0.4), 0.04), (*(head + face * 1.45 + flat * 0.75), 0.03)], o.vine, around=5, steps=3, parent=giant)
        kit.blob('Anther', (0.2, 0.2, 0.24), head + face * 1.45 + flat * 0.75, o.lamp, lumps=0, detail=1, parent=giant)
    parts.append(giant)

    # Fiddleheads reaching for the gaps.
    for i, (a, r, high) in enumerate(((2.3, 2.6, 5.3), (-2.2, 2.7, 4.9), (0.9, 2.5, 5.6), (-0.8, 2.6, 5.1))):
        c, s = math.cos(a), math.sin(a)
        fiddle = kit.part(f'Fiddle{i}', (cx + r * c, r * s, 0.5), hull, kit.sway('XY'[i % 2], 3, 0.19, i * 0.25))
        curl = [(0, 0, -0.3, 0.3), (0.1 * c, 0.1 * s, high * 0.4, 0.22), (0.05 * c, 0.05 * s, high * 0.75, 0.18)]
        for k in range(13):
            t = -0.2 + k * 0.62
            rad = 0.78 * (1 - k / 14)
            curl.append((-0.72 * c + (0.05 + rad * math.cos(t)) * c, -0.72 * s + (0.05 + rad * math.cos(t)) * s, high * 0.8 + 0.25 + rad * math.sin(t), 0.17 - 0.009 * k))
        orchard.limb('Fiddlehead', curl, o.vine, around=9, steps=3, flutes=3, groove=0.12, parent=fiddle)
        path = kit.curve(curl, 3)
        orchard.stamp('Fiddle leaves', orchard.leaf(width=0.35), [orchard.lie(Vector(path[k][:3]), Vector((-s * w, c * w, 0.3)), (c, s, 0.4), 0.62) for k in range(4, 22, 2) for w in (-1, 1)], o.leaf, fiddle)
        parts.append(fiddle)
    for i in range(7):
        a, r = i * 2.4, 1.7 + 0.5 * math.sin(i * 1.9)
        x, y, h = cx + r * math.cos(a), r * math.sin(a), 1.3 + 1.6 * rng.random()
        orchard.limb('Bulb stem', [(x, y, 0.2, 0.14), (x + 0.1, y, h * 0.6, 0.1), (x, y, h, 0.09)], o.vine, around=7, steps=3, parent=hull)
        orchard.limb('Bulb', [(x, y, h, 0.12), (x, y, h + 0.35, 0.42), (x, y, h + 0.8, 0.36), (x, y, h + 1.15, 0.04)], o.sap if i % 2 else o.amber, around=12, steps=3, flutes=6, groove=0.07, parent=hull)
    return parts


if __name__ == '__main__':
    kit.preview(build, 'grafting_shed', building=True)
