"""Elder Grove, where the Orchard keeps its oldest secrets.

Five old trees stand in a ring with their faces to the middle, holding something up between them by
staring at it. Their crowns have grown into one another; the front is left open for visitors.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix, Vector

import kit
import orchard


def build():
    o = orchard.paints(size=1.4)
    hull = kit.part('Hull')
    ground = orchard.bed(3, o, hull, seed=51, height=0.4, roots=6, inner=2.4)
    parts = [hull]
    crowns = []
    for i, (a, high, fat, face) in enumerate(((0, 9.4, 1.35, 5.7), (57, 7.9, 1.2, 4.5), (-57, 8.3, 1.2, 4.7), (110, 5.2, 0.95, 2.9), (-110, 5.6, 1.0, 3.1))):
        crowns.append(watcher(o, hull, math.radians(a), high, fat, face, i))

    # The crowns are plaited together, except across the front.
    order = sorted(crowns, key=lambda p: math.atan2(p.y, p.x))
    for k in range(2):
        hoop = []
        for i, p in enumerate(order):
            hoop.append((p.x * (0.93 + 0.08 * k), p.y * (0.93 + 0.08 * k), p.z - 1.0 + 0.3 * k, 0.2 - 0.03 * k))
            if i < len(order) - 1:
                q = p.lerp(order[i + 1], 0.5)
                hoop.append((q.x * (1.12 - 0.1 * k), q.y * (1.12 - 0.1 * k), q.z - 0.7 + 0.45 * (-1) ** (i + k), 0.15))
        orchard.limb('Plait', hoop, o.briar if k else o.vine, around=8, steps=7, flutes=3, twist=0.3, seed=k, parent=hull)
    for i in range(len(order) - 1):
        q = order[i].lerp(order[i + 1], 0.5)
        orchard.lantern((q.x * 1.1, q.y * 1.1, q.z - 0.8), o, hull, size=0.6, cord=0.7, glow=o.amber)

    # The pool under the seed, ringed with standing bones.
    def pool(u, v):
        r = 0.02 + 1.75 * u
        a = math.pi * v
        return r * math.cos(a), r * math.sin(a), 0.62 + 0.03 * math.cos(r * 10)

    orchard.sheet('Pool', pool, o.sap, 6, 28, 0.02, parent=hull)
    orchard.hoop('Pool rim', (0, 0, 0.55), (0, 0, 1), 1.85, 0.27, o.bark, around=9, count=36, flutes=3, swell=0.3, parent=hull)
    for i in range(10):
        a = math.tau * (i + 0.5) / 10
        c, s = math.cos(a), math.sin(a)
        orchard.limb('Pool rib', [(c * 2.05, s * 2.05, 0.2, 0.2), (c * 2.25, s * 2.25, 0.95, 0.15), (c * 2.0, s * 2.0, 1.6, 0.08), (c * 1.65, s * 1.65, 1.85, 0.008)], o.bone, around=7, steps=3, flutes=3, seed=i, parent=hull)

    # The seed itself, and two rings of petals that circle it in opposite directions.
    seed = kit.part('Seed', (0, 0, 4.0), hull, kit.bob(0.28, 0.12))
    orchard.limb('Seed heart', [(0, 0, -1.35, 0.05), (0, 0, -1.0, 0.42), (0, 0, -0.2, 0.98), (0, 0, 0.5, 0.86), (0, 0, 1.15, 0.36), (0, 0, 1.6, 0.03)], o.sap, around=26, steps=5, flutes=8, groove=0.05, twist=0.15, lumps=0.03, parent=seed)
    for k in range(8):
        a = math.tau * k / 8
        path = []
        for z, r in ((-1.5, 0.05), (-1.0, 0.5), (-0.2, 1.06), (0.5, 0.95), (1.05, 0.5)):
            b = a + 0.35 * z
            path.append((r * math.cos(b), r * math.sin(b), z, 0.085 if abs(z) < 1 else 0.05))
        orchard.limb('Seed vein', path, o.wood, around=5, steps=3, lumps=0.05, parent=seed)
    orchard.limb('Seed tail', [(0, 0, -1.3, 0.09), (0.12, 0, -1.8, 0.07), (-0.08, 0.08, -2.3, 0.05), (0.05, 0, -2.75, 0.008)], o.vine, around=7, steps=4, parent=seed)
    parts.append(seed)
    for k, (z, r, count, size, turns, paint) in enumerate(((0.55, 1.75, 9, 1.25, 0.05, o.petal), (-0.5, 1.5, 11, 0.8, -0.08, o.shell))):
        ring = kit.part(f'Halo{k}', (0, 0, z), seed, kit.spin('Z', turns))
        if k == 0:
            orchard.stamp('Halo petals', orchard.petal(width=0.7), orchard.ring(count, r - 0.45, 0, 14, size), paint, ring)
        else:
            for i in range(count):
                a = math.tau * i / count
                orchard.plate('Halo husk', (r * math.cos(a), r * math.sin(a), 0), 0.62, 0.5, 0.16, o.bone, rot=(0, 90, math.degrees(a)), ridges=3, ridge=0.02, thick=0.05, along=5, across=4, seed=i, parent=ring)
            for i in range(count):
                a = math.tau * (i + 0.5) / count
                kit.blob('Halo bead', (0.14, 0.14, 0.16), (r * math.cos(a), r * math.sin(a), 0.05), o.lamp, lumps=0, detail=1, parent=ring)
        parts.append(ring)

    for i in range(6):
        kit.blob('Paving', (0.8, 1.3 + 0.25 * math.sin(i * 2), 0.22), (-2.55 - i * 0.5, 0.25 * math.sin(i * 1.9), 0.44 - 0.03 * i), o.bone, lumps=0.3, seed=i, detail=2, rot=(0, 0, i * 40), parent=hull)
    orchard.undergrowth(ground, o, hull, seed=5, ferns=7, tufts=20, caps=10, clear=2.6, size=0.5, keep=lambda p: not (p.x < -2 and abs(p.y) < 1.1))
    return orchard.grown(parts, 0.9)


def watcher(o, hull, a, high, fat, face, seed):
    """One old tree with its eyes at a height, turned to the middle and a little to the front. Returns where its crown is."""
    base = Vector((4.05 * math.cos(a), 4.05 * math.sin(a), 0))
    look = math.atan2(-base.y, -3.2 - base.x)
    turn = Matrix.Rotation(look, 4, 'Z')
    lean = 0.12

    def put(x, y, z):
        # X here points the way the tree is looking.
        return base + (turn @ Vector((x + lean * z * 0.35 * math.sin(z * 0.5), y, z)))

    def limb(name, points, material, **more):
        return orchard.limb(name, [(*put(x, y, z), r) for x, y, z, r in points], material, parent=hull, **more)

    trunk = limb('Trunk', [(0, 0, -0.2, fat * 1.3), (0, 0, 1.0, fat * 0.98), (0, 0, face - 1.1, fat * 0.95), (0, 0, face + 0.5, fat * 0.92), (-0.05, 0, face * 0.35 + high * 0.65, fat * 0.68), (0, 0, high, fat * 0.42)], o.bark, around=24, steps=4, flutes=7, groove=lambda t: 0.28 * (1 - t) ** 4 + 0.07, twist=0.05, lumps=0.18, seed=seed)
    for k in range(4):
        b = math.tau * (k + 0.5) / 4
        end = put(1.35 * math.cos(b), 1.5 * math.sin(b), 0.12)
        end.x, end.y = max(-5.55, min(5.55, end.x)), max(-5.55, min(5.55, end.y))
        start = put(0.7 * fat * math.cos(b), 0.7 * fat * math.sin(b), 0.95)
        orchard.limb('Trunk root', orchard.root(start, end, 0.3, seed=seed + k, hump=0.02, tip=0.09), o.bark, around=8, steps=2, flutes=3, seed=k, parent=hull)

    # The face: brows, lit hollows, a long nose, a mouth and a beard of root.
    z, f = face, fat * 0.95
    limb('Brow', [(f * 0.55, -0.85 * f, z + 0.5, 0.12), (f * 1.05, -0.4 * f, z + 0.72, 0.24), (f * 1.16, 0, z + 0.48, 0.24), (f * 1.05, 0.4 * f, z + 0.72, 0.24), (f * 0.55, 0.85 * f, z + 0.5, 0.12)], o.bark, around=9, steps=3, flutes=3, seed=seed)
    limb('Nose', [(f * 1.0, 0, z + 0.5, 0.16), (f * 1.28, 0, z, 0.2), (f * 1.38, 0.03, z - 0.4, 0.27), (f * 1.1, 0, z - 0.62, 0.12)], o.bark, around=9, steps=3, flutes=3, seed=seed + 2)
    for side in (-1, 1):
        eye = kit.blob('Eye', (0.3, 0.6, 0.46), put(f * 0.98, side * 0.44 * f, z + 0.2), o.amber if seed % 2 else o.sap, lumps=0.05, detail=2, parent=hull)
        eye.rotation_euler.z = look + side * 0.45
        limb('Cheek', [(f * 0.85, side * 0.75 * f, z + 0.1, 0.1), (f * 1.05, side * 0.55 * f, z - 0.2, 0.19), (f * 1.05, side * 0.5 * f, z - 0.7, 0.13)], o.bark, around=8, steps=3, seed=seed + 3)
        limb('Beard', [(f * 0.95, side * 0.3 * f, z - 1.15, 0.17), (f * 1.2, side * 0.4 * f, z - 1.75, 0.13), (f * 1.1, side * 0.3 * f, z - 2.5, 0.03)], o.briar, around=7, steps=3, flutes=3, seed=seed + 5)
    limb('Lip', [(f * 0.8, -0.5 * f, z - 0.95, 0.09), (f * 1.1, -0.2 * f, z - 0.85, 0.13), (f * 1.1, 0.2 * f, z - 0.85, 0.13), (f * 0.8, 0.5 * f, z - 0.95, 0.09)], o.bark, around=8, steps=4)
    limb('Chin', [(f * 0.7, -0.45 * f, z - 1.05, 0.1), (f * 1.05, 0, z - 1.35, 0.2), (f * 0.7, 0.45 * f, z - 1.05, 0.1)], o.bark, around=9, steps=4)
    mouth = kit.blob('Mouth', (0.24, 0.8 * f, 0.3), put(f * 0.97, 0, z - 1.08), o.amber if seed % 2 else o.sap, lumps=0.05, detail=2, parent=hull)
    mouth.rotation_euler.z = look

    # A small crown, blossoming, on boughs like antlers.
    clumps = []
    for k, (x, y, dz, r) in enumerate(((-0.55, 0.0, 0.7, 1.1), (0.15, 0.95, 0.05, 0.8), (0.1, -0.95, 0.2, 0.8))):
        p = put(x, y, high + dz)
        p.x, p.y = max(-4.1, min(4.1, p.x)), max(-4.1, min(4.1, p.y))
        clumps.append((*p, r))
        q = put(x * 0.4, y * 0.55, high * 0.86)
        orchard.limb('Bough', [(*put(0, 0, high * 0.7), 0.3), (*q, 0.2), (*p, 0.06)], o.bark, around=8, steps=3, flutes=3, seed=k, parent=hull)
    orchard.canopy('Foliage', clumps, o.foliage, hull, count=7, size=1.55, seed=seed, core=o.moss)
    orchard.blossoms('Blossom', clumps[:2], o, hull, each=2, size=0.8, seed=seed)
    orchard.stamp('Trunk moss', orchard.tuft(), orchard.scatter(trunk, 5, seed, lambda p, n: n.z > 0.05 and p.z > 1, (0.4, 0.8), sink=0.08), o.moss, hull)
    return put(0, 0, high)


if __name__ == '__main__':
    kit.preview(build, 'elder_grove', building=True)
