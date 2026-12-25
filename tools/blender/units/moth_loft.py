"""Moth Loft, the Orchard's airfield.

Three trunks bent together hold up a cocoon the size of a barn, woven from the moths' own silk. They
sleep in it, land on the lily pads in front, and hang about on the perches between flights.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard

TOP = 10.8


def build():
    o = orchard.paints(size=1.4)
    hull = kit.part('Hull')
    ground = orchard.bed(3, o, hull, seed=31, height=0.38, roots=8, inner=3.0)
    parts = [hull]
    cx = 0.9

    # Trunks that lean in and knot together at the top.
    bends = {}
    for i, a in enumerate((8, 128, -128)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        path = [(cx + 4.1 * c, 4.4 * s, -0.2, 0.95), (cx + 4.35 * c, 4.6 * s, 1.6, 0.68), (cx + 4.2 * c, 4.4 * s, 4.6, 0.52), (cx + 3.1 * c, 3.2 * s, 7.8, 0.42), (cx + 1.2 * c, 1.2 * s, 9.9, 0.36), (cx - 0.7 * c, -0.7 * s, TOP + 0.2, 0.26), (cx - 1.8 * c, -1.8 * s, TOP + 1.3, 0.05)]
        bends[a] = path
        trunk = orchard.limb('Trunk', path, o.bark, around=18, steps=5, flutes=6, groove=lambda t: 0.3 * (1 - t) ** 4 + 0.09, twist=0.08, lumps=0.16, seed=i, parent=hull)
        orchard.limb('Trunk vine', orchard.winding(path[:5], 2.4, 0.0, 0.1, phase=i * 0.3, steps=6), o.vine, around=6, steps=1, parent=hull)
        for k in range(4):
            b = math.radians(a) + (k - 1.5) * 0.75
            orchard.limb('Trunk root', orchard.root((cx + 4.1 * c + 0.4 * math.cos(b), 4.4 * s + 0.4 * math.sin(b), 0.8), (min(5.5, cx + 4.1 * c + 1.45 * math.cos(b)), max(-5.5, min(5.5, 4.4 * s + 1.45 * math.sin(b))), 0.15), 0.28, seed=k, hump=0.05, tip=0.08), o.bark, around=8, steps=3, flutes=3, seed=k, parent=hull)
        # Perches with lanterns, scarred by claws.
        for k, (node, long) in enumerate(((2, 1.5), (3, 1.7))):
            x, y, z, r = path[node]
            t = math.radians(a) + (0.9 if k else -0.9)
            end = Vector((x + long * math.cos(t), y + long * math.sin(t), z + 0.35))
            end.x, end.y = max(-5.6, min(5.6, end.x)), max(-5.6, min(5.6, end.y))
            orchard.limb('Perch', [(x, y, z, 0.24), ((x + end.x) / 2, (y + end.y) / 2, z + 0.05, 0.17), (*end, 0.11)], o.bare, around=8, steps=4, flutes=3, seed=k, parent=hull)
            orchard.lantern((*(end - Vector((0, 0, 0.05))),), o, hull, size=0.55, cord=0.5, glow=o.sap if k else o.amber)
            orchard.stamp('Perch sprays', orchard.spray(), [orchard.lie(end, (math.cos(t + d), math.sin(t + d), 0.4), size=0.95) for d in (-0.8, 0.1, 0.9)], o.foliage, hull)
        orchard.stamp('Trunk moss', orchard.tuft(), orchard.scatter(trunk, 7, i, lambda p, n: n.z > 0.3 and p.z > 1, (0.4, 0.8), sink=0.05), o.moss, hull)
    orchard.hoop('Top knot', (cx, 0, TOP - 0.15), (0, 0, 1), 0.62, 0.24, o.briar, around=9, count=22, flutes=3, swell=0.3, parent=hull)

    # Coloured silk stretched between the trunks, high up where it is seen first.
    for a, b in ((8, 128), (-128, 8), (128, -128)):
        one, two = kit.curve(bends[a], 6), kit.curve(bends[b], 6)
        span = (13, 27) if (a, b) != (128, -128) else (20, 28)

        def sail(u, v, one=one, two=two, span=span):
            k = span[0] + (span[1] - span[0]) * u
            i = int(k)
            p, q = (Vector(w[i][:3]).lerp(Vector(w[i + 1][:3]), k - i) for w in (one, two))
            t = (v + 1) / 2
            mid = Vector((cx, 0, 0)).lerp((p + q) / 2, 0.55)
            mid.z = p.z - 0.55 - 0.1 * math.cos(v * 20)
            sag = 4 * t * (1 - t)
            return p.lerp(q, t).lerp(mid, sag * 0.55)

        orchard.sheet('Sail', sail, o.sail, 10, 18, 0.05, parent=hull)
        for u in (0.0,):
            orchard.limb('Sail cord', [(*sail(u, v), 0.055) for v in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)], o.bone, around=5, steps=3, lumps=0, parent=hull)

    # The cocoon hangs inside on its own, so that it can swing.
    loft = kit.part('Loft', (cx, 0, TOP - 0.3), hull, kit.sway('Y', 1.6, 0.13))
    parts.append(loft)
    keys = [(0.0, 0.16), (-0.9, 0.3), (-2.0, 1.15), (-3.6, 2.25), (-5.2, 2.5), (-6.6, 1.95), (-7.6, 0.95), (-8.2, 0.12)]
    orchard.limb('Cocoon', [(0, 0, z, r) for z, r in keys], o.silk, around=32, steps=4, flutes=0, lumps=0.02, parent=loft)
    weave = [(0, 0, z, r) for z, r in keys[1:-1]]
    for k in range(7):
        for way in (-1, 1):
            orchard.limb('Weave', orchard.winding(weave, way * 1.15, 0.05, 0.085, phase=k / 7, end=0.07, steps=5), o.wood if way > 0 else o.silk, around=5, steps=1, lumps=0, parent=loft)
    for z, r, fat in ((-2.35, 1.42, 0.2), (-4.4, 2.44, 0.2), (-6.45, 2.05, 0.2)):
        orchard.hoop('Silk band', (0, 0, z), (0, 0, 1), r, fat, o.sail, around=8, count=36, flutes=3, swell=0.1, parent=loft)
    for a, z, r in ((180, -5.3, 0.95), (128, -3.5, 0.6), (232, -3.6, 0.62), (62, -5.0, 0.8), (-62, -5.2, 0.8)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        lie = 2.45 if z < -4 else 2.18
        at, n = Vector((lie * c, lie * s, z)), Vector((c, s, 0.15 if z > -4 else -0.05)).normalized()
        pane = kit.blob('Hatch glow', (0.35, r * 1.7, r * 2.0), at, o.amber, lumps=0.04, detail=2, parent=loft)
        pane.rotation_euler = n.to_track_quat('X', 'Z').to_euler()
        for grow, fat in ((1.0, 0.2), (1.22, 0.13)):
            orchard.hoop('Hatch rim', at + n * (0.2 if grow == 1 else 0.08), n, r * grow, fat, o.silk, around=8, count=22, squash=0.86, swell=0.15, seed=a + grow, parent=loft)
        orchard.stamp('Hatch hood', orchard.petal(width=0.85, cup=-0.2, curl=0.4), [orchard.lie(at + Vector((0, 0, r * 1.05)) + Vector((-s, c, 0)) * d * r * 0.55, n + Vector((0, 0, 0.35)) + Vector((-s, c, 0)) * d * 0.4, (0, 0, 1), r * 1.45) for d in (-1, 0, 1)], o.petal, loft)

    # Lily pads to land on.
    for i, (x, y, z, r) in enumerate(((-3.35, 0.0, 1.35, 2.0), (-2.5, 3.75, 2.5, 1.35), (-2.5, -3.75, 2.1, 1.35))):
        pad(o, hull, x, y, z, r, i)

    parts += moth(o, hull, (-2.5, 3.75, 2.75))
    orchard.undergrowth(ground, o, hull, seed=7, ferns=5, tufts=16, caps=7, clear=2.4, size=0.5)
    return orchard.grown(parts, 0.95)


def pad(o, hull, x, y, z, r, seed):
    """A lily pad on a stalk, notched, turned up at the rim, with lights round it."""
    def leaf(u, v):
        a = math.pi * v * 0.955
        out = r * u * (1 + 0.035 * math.sin(a * 7))
        return x + out * math.cos(a), y + out * math.sin(a), z + 0.3 * u ** 6 - 0.12 * u + 0.035 * math.cos(a * 16) * u

    orchard.sheet('Pad', leaf, o.vine, 6, 36, 0.09, parent=hull)
    orchard.limb('Pad rim', [(*leaf(1, v), 0.1) for v in [k / 8 - 1 for k in range(17)]], o.shell, around=7, steps=3, parent=hull)
    for k in range(9):
        v = -0.92 + 1.84 * k / 8
        orchard.limb('Pad vein', [(*(Vector(leaf(u, v)) + Vector((0, 0, 0.05))), 0.075 * (1.1 - u)) for u in (0.03, 0.35, 0.7, 0.98)], o.bone, around=4, steps=2, lumps=0, parent=hull)
        p = Vector(leaf(1.0, v))
        kit.blob('Pad light', (0.16, 0.16, 0.18), p + Vector((0, 0, 0.13)), o.lamp, lumps=0, detail=1, parent=hull)
    orchard.limb('Pad stalk', [(x + 0.35, y * 0.9, 0.0, 0.34), (x + 0.2, y * 0.95, z * 0.5, 0.24), (x, y, z - 0.08, 0.3)], o.vine, around=12, flutes=4, twist=0.3, seed=seed, parent=hull)
    for k in range(4):
        a = math.tau * k / 4 + 0.5
        orchard.limb('Pad strut', [(x + 0.12, y * 0.97, z * 0.62, 0.12), (x + 0.4 * r * math.cos(a), y + 0.4 * r * math.sin(a), z - 0.3, 0.08), (x + 0.75 * r * math.cos(a), y + 0.75 * r * math.sin(a), z - 0.08, 0.04)], o.vine, around=6, steps=3, parent=hull)


def moth(o, hull, at):
    """One of the residents, resting with its wings half open."""
    x, y, z = at
    fur = orchard.skin('Fur', 'a88c62', '5c4329', 3.0, (1, 1, 0.3), rough=0.95, bump=0.9, depth=0.03, dust=0)
    orchard.limb('Moth', [(x + 0.75, y, z - 0.02, 0.05), (x + 0.45, y, z + 0.02, 0.17), (x, y, z + 0.1, 0.2), (x - 0.3, y, z + 0.16, 0.25), (x - 0.55, y, z + 0.14, 0.17), (x - 0.72, y, z + 0.1, 0.08)], fur, around=12, steps=4, lumps=0.15, parent=hull)
    wings = []
    for i, side in enumerate((-1, 1)):
        orchard.limb('Moth feeler', [(x - 0.65, y + side * 0.06, z + 0.2, 0.02), (x - 0.95, y + side * 0.25, z + 0.42, 0.018), (x - 1.2, y + side * 0.5, z + 0.4, 0.006)], o.husk, around=5, steps=4, parent=hull)
        wing = kit.part(f'Wing{i}', (x - 0.2, y + side * 0.12, z + 0.25), hull, kit.sway('X', side * 7, 0.22))
        places = [orchard.lie((0, 0, 0.02), (-0.2, side, 0.42), (0, side * -0.4, 1), 1.55), orchard.lie((0.15, 0, 0), (0.75, side * 0.8, 0.3), (0, side * -0.3, 1), 1.3)]
        orchard.stamp('Moth wing', orchard.petal(width=0.95, cup=0.1, curl=0.15), places, o.petal, wing)
        wings.append(wing)
    return wings


if __name__ == '__main__':
    kit.preview(build, 'moth_loft', building=True)
