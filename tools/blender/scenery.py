"""What lies about on the drained seabed: halcite, rocks, coral, kelp and what the sea took.

Each asset in units/ is one call to a function here. Scenery never moves, so all of it is one Hull,
sunk a little below z = 0 so that slopes never show a gap.
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

import kit


def materials():
    from types import SimpleNamespace

    return SimpleNamespace(
        halcite=kit.natural('Halcite', 'dcebee', '9cc2cd', scale=2.5, rough=0.24, bump=0.15, dust_amount=0.0),
        glint=kit.glow('Halcite glint', 'a4e2ee', 1.5),
        crust=kit.natural('Salt crust', 'cfc8ba', '9d917c', scale=1.6, rough=0.85, bump=0.8, dust_amount=0.5),
        stone=kit.natural('Seabed stone', '7d766b', '4c463f', scale=0.8, rough=0.86, bump=0.9, depth=0.06, dust_amount=0.75, cover='cbc3b2', cover_amount=0.42),
        dark=kit.natural('Wet stone', '5a554f', '37332f', scale=1.1, rough=0.62, bump=0.9, depth=0.05, dust_amount=0.6, cover='6c7050', cover_amount=0.3),
        coral=kit.natural('Bleached coral', 'd8cbb4', 'a8957c', scale=5.0, rough=0.88, bump=0.9, depth=0.02, dust_amount=0.6),
        rose=kit.natural('Rose coral', 'b98573', '8a5a50', scale=5.0, rough=0.86, bump=0.9, depth=0.02, dust_amount=0.7),
        kelp=kit.natural('Kelp', '59562a', '2f3118', scale=3.0, stretch=(1, 1, 0.3), rough=0.38, bump=0.4, depth=0.01, dust_amount=0.35),
        timber=kit.natural('Old timber', '6a5846', '3b3027', scale=1.5, stretch=(6, 6, 1), rough=0.85, bump=1.0, depth=0.03, dust_amount=0.5, cover='bdb4a2', cover_amount=0.3),
        iron=kit.painted('Rusted iron', '6e3d24', bare='54301f', rough=0.85, wear=0.9, dust_amount=0.6, cover='bdb4a2', cover_amount=0.25),
        hull=kit.painted('Faded hull', '5d6a68', bare='7a4227', rough=0.7, wear=0.78, dust_amount=0.6, cover='c4bcab', cover_amount=0.3),
        keel=kit.painted('Hull below water', '7a3327', bare='5b3220', rough=0.8, wear=0.76, dust_amount=0.8),
        house=kit.painted('Faded white', 'b9b5a8', bare='7a4227', rough=0.7, wear=0.74, dust_amount=0.5),
        dusk=kit.glass('Broken panes'),
    )


# ---------------------------------------------------------------- stone


def boulder(name, size, at, material, seed=1, cuts=16, detail=6, strata=0.0, rough=0.06, parent=None):
    """A broken rock: a ball sliced flat by planes, then weathered. Strata cuts level ledges round it."""
    rng = random.Random(seed)
    planes = []
    for _ in range(cuts):
        way = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.8))).normalized()
        planes.append((way, rng.uniform(0.52, 0.86)))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1.0)
    shift = Vector((seed * 5.7, seed * 2.3, seed))
    for v in bm.verts:
        p = v.co.copy()
        for way, far in planes:
            over = p.dot(way) - far
            if over > 0:
                p -= way * over
        out = p.normalized()
        if strata:
            level = p.z * 4.2 + 0.6 * noise.noise(p * 0.9 + shift)
            step = level - math.floor(level)
            p += Vector((out.x, out.y, 0)) * strata * (min(step * 5, 1.0) - 0.75 * step) * (0.6 + 0.8 * noise.noise(p * 1.3 - shift))
        p += out * (rough * noise.fractal(p * 2.2 + shift, 0.8, 2.1, 5) + rough * 0.35 * noise.fractal(p * 8 + shift, 0.8, 2.1, 3))
        v.co = Vector(a * b / 2 for a, b in zip(p, size))
    obj = kit._object(name, bm, material, parent)
    obj.location = at
    obj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
    return obj


def pebbles(name, reach, count, material, size=(0.12, 0.4), seed=1, parent=None, hollow=0.0):
    """Loose stones round something, larger ones nearer to it."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    for v in bm.verts:
        v.co *= 1 + 0.5 * (noise.cell(v.co * 4.1) - 0.5)
    places = []
    for _ in range(count):
        a, far = rng.uniform(0, math.tau), hollow + (1 - hollow) * math.sqrt(rng.random())
        s = rng.uniform(*size) * (1.25 - 0.75 * far)
        places.append(Matrix.Translation((math.cos(a) * reach * far, math.sin(a) * reach * far, s * 0.12)) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, 'Z')
                      @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, 'X') @ Matrix.Diagonal((s, s * rng.uniform(0.6, 0.95), s * rng.uniform(0.45, 0.8), 1)))
    return kit.stamp(name, bm, places, material, 'pebble ' + name, parent)


def rock(seed, size, kind):
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(seed)
    x, y, z = size
    if kind == 'crag':
        boulder('Crag', (x, y, z * 1.35), (0, 0, z * 0.3), m.stone, seed, cuts=18, strata=0.1, parent=hull)
        for i in range(3):
            a = rng.uniform(0, math.tau)
            s = rng.uniform(0.35, 0.6)
            boulder(f'Shoulder{i}', (x * s, y * s, z * s * 1.2), (math.cos(a) * x * 0.42, math.sin(a) * y * 0.42, z * 0.1), m.stone, seed + 7 * i + 1, cuts=14, detail=5, strata=0.08, parent=hull)
    elif kind == 'slabs':
        for i in range(4):
            tilt = Matrix.Rotation(rng.uniform(-0.05, 0.05), 4, 'X') @ Matrix.Rotation(0.3 + rng.uniform(-0.04, 0.04), 4, 'Y') @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, 'Z')
            slab = boulder(f'Slab{i}', (x * rng.uniform(0.75, 1.0) * (1 - i * 0.12), y * rng.uniform(0.8, 1.05), z * 0.62), (i * x * 0.17 - x * 0.2, rng.uniform(-0.08, 0.08) * y, z * (i * 0.13 - 0.02)), m.stone, seed + i * 3, cuts=22, detail=5, strata=0.09, parent=hull)
            slab.rotation_euler = tilt.to_euler()
    else:
        for i in range(6):
            a = i * 2.4 + rng.uniform(-0.4, 0.4)
            s = rng.uniform(0.3, 0.55) if i else 0.75
            far = 0 if i == 0 else rng.uniform(0.32, 0.5)
            boulder(f'Stone{i}', (x * s, y * s * rng.uniform(0.75, 1), z * s * 1.25), (math.cos(a) * far * x, math.sin(a) * far * y, z * s * 0.3), m.dark, seed + i * 5, cuts=13, detail=5 if i == 0 else 4, parent=hull)
    pebbles('Rubble', max(x, y) * 0.72, 46, m.stone if kind != 'pile' else m.dark, (0.1 * x / 4, 0.42 * x / 4), seed, hull, hollow=0.45)
    return [hull]


# ---------------------------------------------------------------- halcite


def _shard():
    """A six-sided crystal a metre tall with a blunt, lopsided point."""
    bm = bmesh.new()
    rings = []
    for z, r in ((-0.15, 0.15), (0.0, 0.17), (0.72, 0.145)):
        rings.append([bm.verts.new((r * math.cos(math.tau * k / 6), r * math.sin(math.tau * k / 6), z + (0.05 * math.cos(k * 1.7) if z > 0.5 else 0))) for k in range(6)])
    tip = bm.verts.new((0.035, 0.02, 1.0))
    for a, b in zip(rings, rings[1:]):
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    for k in range(6):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % 6], tip))
    bm.faces.new(reversed(rings[0]))
    kit._bevel(bm, 0.012, 1)
    return bm


def halcite(seed, wide=1.5, tall=1.7, count=17):
    """A burst of pale crystals leaning out from the middle, on a crust of salt."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(seed)
    kit.blob('Crust', (wide * 1.9, wide * 1.8, 0.5), (0, 0, -0.06), m.crust, lumps=0.16, scale=1.6, seed=seed, detail=5, parent=hull)
    places = []
    for i in range(count):
        a = i * 2.399 + rng.uniform(-0.3, 0.3)
        far = math.sqrt((i + 0.3) / count)
        lean = far * rng.uniform(0.55, 0.95)
        high = tall * (1 - 0.62 * far) * rng.uniform(0.75, 1.2)
        fat = high * rng.uniform(0.75, 1.15) + 0.18
        places.append(Matrix.Translation((math.cos(a) * far * wide * 0.62, math.sin(a) * far * wide * 0.62, 0.05)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(lean, 4, 'Y')
                      @ Matrix.Rotation(rng.uniform(0, 1), 4, 'Z') @ Matrix.Diagonal((fat, fat, high, 1)))
    lit = max(2, count // 7)
    kit.stamp('Shards', _shard(), places[lit:], m.halcite, 'shard', hull)
    kit.stamp('Charged', _shard(), places[:0] + [p @ Matrix.Diagonal((0.5, 0.5, 0.72, 1)) for p in places[-lit:]], m.glint, 'charged', hull)
    kit.stamp('Heart', _shard(), places[:lit], m.halcite, 'heart', hull)
    chips = []
    for _ in range(26):
        a, far = rng.uniform(0, math.tau), rng.uniform(0.55, 1.15)
        s = rng.uniform(0.12, 0.34)
        chips.append(Matrix.Translation((math.cos(a) * far * wide, math.sin(a) * far * wide, 0.06)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(rng.uniform(0.9, 1.6), 4, 'Y') @ Matrix.Diagonal((s, s, s, 1)))
    kit.stamp('Chips', _shard(), chips, m.halcite, 'chip', hull)
    return [hull]


# ---------------------------------------------------------------- coral and kelp


def _branch(rng, at, way, length, radius, depth, out):
    """Grows a forking branch as lists of (x, y, z, radius)."""
    points = [(*at, radius)]
    here, ahead = Vector(at), Vector(way)
    for i in range(3):
        ahead = (ahead + Vector((rng.gauss(0, 0.16), rng.gauss(0, 0.16), 0.1))).normalized()
        here = here + ahead * length / 3
        points.append((*here, radius * (1 - 0.14 * (i + 1))))
    if depth == 0:
        points.append((*(here + ahead * radius * 0.7), radius * 0.25))
    out.append(points)
    if depth:
        turn = rng.uniform(0, math.tau)
        side = ahead.cross(Vector((0.3, 0.2, 1))).normalized()
        for k in range(rng.choice((2, 3))):
            around = Matrix.Rotation(turn + k * math.tau / 3, 3, ahead) @ side
            _branch(rng, here - ahead * radius * 0.3, (ahead + around * rng.uniform(0.6, 0.95)).normalized(), length * rng.uniform(0.62, 0.82), radius * 0.58, depth - 1, out)


def antler_coral(seed):
    """A tall dead antler coral on a knob of reef, with a brain coral beside it."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(seed)
    boulder('Reef', (2.6, 2.3, 1.3), (0, 0, 0.1), m.coral, seed, cuts=8, detail=5, rough=0.1, parent=hull)
    limbs = []
    for i in range(5):
        a = i * math.tau / 5 + rng.uniform(-0.3, 0.3)
        _branch(rng, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.45), Vector((math.cos(a) * 0.75, math.sin(a) * 0.75, 1)).normalized(), 1.15, 0.2, 3, limbs)
    for i, points in enumerate(limbs):
        kit.tube(f'Limb{i}', points, m.coral, around=8, steps=2, lumps=0.22, seed=i, parent=hull)
    brain_coral('Brain', (1.25, 1.2, 0.95), (1.05, -0.85, 0.28), m.rose, seed, hull)
    brain_coral('Little brain', (0.7, 0.7, 0.5), (-1.1, 0.8, 0.15), m.rose, seed + 1, hull)
    pebbles('Bits', 2.3, 30, m.coral, (0.08, 0.22), seed, hull, hollow=0.45)
    return [hull]


def brain_coral(name, size, at, material, seed, parent):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=0.5)
    shift = Vector((seed * 3.7, seed, 0))
    for v in bm.verts:
        maze = math.sin(13 * noise.noise(v.co * 3.4 + shift) + 4 * noise.noise(v.co * 7 + shift))
        v.co = Vector(a * b for a, b in zip(v.co * (1 + 0.035 * maze + 0.12 * noise.noise(v.co * 2 + shift)), size))
    obj = kit._object(name, bm, material, parent)
    obj.location = at
    return obj


def table_coral(seed):
    """Flat plates on stalks, one above another, and a few fingers."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(seed)
    for i, (x, y, high, wide) in enumerate(((0, 0, 1.15, 1.25), (0.85, 0.75, 0.75, 0.85), (-0.8, 0.6, 0.55, 0.8), (0.35, -1.0, 0.4, 0.75))):
        kit.tube(f'Stalk{i}', [(x, y, -0.3, 0.26), (x, y, high * 0.5, 0.15), (x, y, high, 0.3)], m.coral, around=10, steps=3, lumps=0.25, seed=i, parent=hull)
        bm = bmesh.new()
        rings = []
        for r, z in ((0.02, 0.0), (0.35, 0.02), (0.7, 0.07), (0.95, 0.15), (1.0, 0.13), (0.93, 0.08), (0.6, -0.03), (0.2, -0.12), (0.02, -0.14)):
            loop = []
            for k in range(48):
                a = math.tau * k / 48
                frill = 1 + 0.2 * noise.noise(Vector((math.cos(a) * 1.6 + i * 4, math.sin(a) * 1.6, seed))) + 0.05 * math.sin(a * 17) * r
                loop.append(bm.verts.new((r * wide * frill * math.cos(a), r * wide * frill * math.sin(a), z * wide + 0.06 * r * math.sin(a * 5 + i))))
            rings.append(loop)
        for a, b in zip(rings, rings[1:]):
            for k in range(48):
                bm.faces.new((a[k], a[(k + 1) % 48], b[(k + 1) % 48], b[k]))
        plate = kit._object(f'Plate{i}', bm, m.rose if i % 2 else m.coral, hull)
        plate.location = (x, y, high)
        plate.rotation_euler = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0, 6))
    for i in range(11):
        a, far = rng.uniform(0, math.tau), rng.uniform(1.0, 1.6)
        x, y, high = math.cos(a) * far, math.sin(a) * far, rng.uniform(0.25, 0.6)
        kit.tube(f'Finger{i}', [(x, y, -0.15, 0.09), (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), high, 0.08), (x, y, high + 0.07, 0.03)], m.rose, around=8, steps=3, lumps=0.3, seed=i, parent=hull)
    return [hull]


def kelp(seed):
    """Kelp left lying when the water went: long limp straps from one holdfast, with floats."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(seed)
    boulder('Holdfast', (0.7, 0.65, 0.5), (0, 0, 0.05), m.dark, seed, cuts=9, detail=4, parent=hull)
    floats = []
    for i in range(15):
        a = rng.uniform(-1.1, 1.1) + (math.pi if i % 5 == 0 else 0)
        length, wide = rng.uniform(1.6, 3.2), rng.uniform(0.1, 0.2)
        bm = bmesh.new()
        here, turn, pairs, steps = Vector((0, 0, 0.32)), a, [], 26
        for k in range(steps + 1):
            t = k / steps
            turn += rng.gauss(0, 0.13)
            here = here + Vector((math.cos(turn), math.sin(turn), 0)) * length / steps
            lying = 0.05 + 0.3 * max(0.0, 1 - t * 4) + 0.05 * abs(math.sin(t * 9 + i)) + i * 0.004
            across = Vector((-math.sin(turn), math.cos(turn), 0)) * wide * math.sin(math.pi * min(1.0, t * 0.9 + 0.12)) ** 0.6
            crimp = 0.022 * math.sin(k * 1.9 + i)
            pairs.append([bm.verts.new((here.x + across.x * s, here.y + across.y * s, lying + (crimp * s if s else 0.025))) for s in (-1, 0, 1)])
            if k == 8 and i % 3 == 0:
                floats.append(Matrix.Translation((here.x + across.x, here.y + across.y, lying + 0.05)) @ Matrix.Diagonal((0.14, 0.1, 0.1, 1)))
        for p, q in zip(pairs, pairs[1:]):
            for s in (0, 1):
                bm.faces.new((p[s], p[s + 1], q[s + 1], q[s]))
        strap = kit._object(f'Strap{i}', bm, m.kelp, hull)
        thick = strap.modifiers.new('Thick', 'SOLIDIFY')
        thick.thickness = 0.018
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    kit.stamp('Floats', bm, floats, m.kelp, 'float', hull)
    return [hull]


# ---------------------------------------------------------------- what the sea took


def anchor():
    """A great iron anchor lying half buried, with its chain running off."""
    hull = kit.part('Hull')
    m = materials()
    shank = [(-2.0, 0, 1.25, 0.15), (0, 0, 0.75, 0.17), (1.6, 0, 0.35, 0.21)]
    kit.tube('Shank', shank, m.iron, around=10, steps=5, lumps=0.08, parent=hull)
    arms = [(0.75, -1.45, 0.75, 0.06), (1.25, -1.05, 0.5, 0.15), (1.66, 0, 0.34, 0.24), (1.25, 1.05, 0.2, 0.15), (0.75, 1.45, 0.1, 0.06)]
    kit.tube('Arms', arms, m.iron, around=10, steps=6, lumps=0.08, parent=hull)
    for side, z in ((-1, 0.72), (1, 0.16)):
        kit.prism(f'Fluke{side}', [(-0.42, -0.05), (0.3, -0.05), (0.42, 0.06), (-0.1, 0.1)], 0.62, m.iron, bevel=0.03, parent=hull).matrix_local = Matrix.Translation((0.86, side * 1.3, z)) @ Matrix.Rotation(side * 0.75, 4, 'Z')
    kit.tube('Stock', [(-1.75, -0.15, 2.35, 0.07), (-1.72, 0, 1.2, 0.13), (-1.7, 0.12, 0.0, 0.07)], m.timber, around=10, steps=5, parent=hull)
    ring = [(-2.15 + 0.3 * math.cos(a), 0, 1.3 + 0.3 * math.sin(a)) for a in (math.tau * k / 20 for k in range(21))]
    kit.pipe('Ring', ring, 0.05, m.iron, parent=hull)
    rng = random.Random(4)
    links, here, turn = [], Vector((-2.35, 0, 1.05)), math.pi
    for k in range(34):
        turn += rng.gauss(0, 0.13)
        here = here + Vector((math.cos(turn) * 0.23, math.sin(turn) * 0.23, 0))
        here.z = max(0.05 + 0.02 * math.sin(k), here.z - 0.2)
        links.append(Matrix.Translation(here) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Rotation(math.pi / 2 * (k % 2) + 0.3, 4, 'X'))
    kit.stamp('Chain', _link(0.17, 0.09, 0.03), links, m.iron, 'link', hull)
    kit.blob('Sand', (3.6, 3.2, 0.5), (1.0, 0.5, -0.05), m.crust, lumps=0.3, seed=3, detail=5, parent=hull)
    pebbles('Shells', 2.6, 24, m.coral, (0.06, 0.16), 5, hull)
    return [hull]


def _link(long, wide, thick):
    bm = bmesh.new()
    rings = []
    for i in range(14):
        a = math.tau * i / 14
        middle, out = Vector((math.cos(a) * long, math.sin(a) * wide, 0)), Vector((math.cos(a), math.sin(a), 0))
        rings.append([bm.verts.new(middle + out * thick * math.cos(b) + Vector((0, 0, thick * math.sin(b)))) for b in (math.tau * k / 6 for k in range(6))])
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    return bm


def ship_ribs():
    """The bare ribs of a wooden trader, sunk to the turn of the bilge."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(9)
    kit.tube('Keel', [(-9, 0, 0.4, 0.28), (-4, 0, 0.12, 0.34), (4, 0, 0.12, 0.34), (8, 0, 0.6, 0.3), (9.8, 0, 2.6, 0.24), (10.4, 0, 4.6, 0.16)], m.timber, around=8, steps=5, lumps=0.08, parent=hull)
    kit.tube('Stern post', [(-8.8, 0, 0.2, 0.3), (-9.5, 0, 2.3, 0.24), (-9.9, 0, 4.2, 0.18)], m.timber, around=8, steps=4, lumps=0.08, parent=hull)
    for i in range(15):
        x = -7.8 + i * 1.12
        full = 1 - abs((x + 0.4) / 9.6) ** 2.6
        for side in (-1, 1):
            broken = rng.uniform(0.35, 1.0) if rng.random() < 0.55 else 1.0
            wide, high = 2.9 * full + 0.25, 3.7 + 0.9 * abs(x / 9)
            points = []
            for t in (0, 0.25, 0.5, 0.75, 1.0):
                t *= broken
                a = t * math.pi / 2
                points.append((x + 0.12 * math.sin(t * 5 + i), side * (0.15 + wide * math.sin(a) ** 0.75), 0.1 + high * (1 - math.cos(a)) ** 0.8, 0.2 - 0.08 * t))
            kit.tube(f'Rib{i}{side}', points, m.timber, around=7, steps=4, lumps=0.12, seed=i, parent=hull)
    # A few planks are still nailed on.
    for i in range(16):
        side = rng.choice((-1, 1))
        t = rng.uniform(0.25, 0.85)
        x0, long = rng.uniform(-7, 3), rng.uniform(2.2, 5.5)
        rows = []
        for k in range(9):
            x = x0 + long * k / 8
            full = 1 - abs((x + 0.4) / 9.6) ** 2.6
            a = t * math.pi / 2
            rows.append((x, side * (0.3 + (2.9 * full + 0.25) * math.sin(a) ** 0.75), 0.1 + (3.7 + 0.9 * abs(x / 9)) * (1 - math.cos(a)) ** 0.8))
        bm = bmesh.new()
        lean = Vector((0, side * math.cos(t * 1.4), math.sin(t * 1.4)))
        up = Vector((0, -side * lean.z, abs(lean.y))) * 0.19
        out = Vector((0, side * 0.7, -0.5)).normalized() * 0.07
        loops = [[bm.verts.new(Vector(p) + up * a + out * b) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for p in rows]
        for a, b in zip(loops, loops[1:]):
            for k in range(4):
                bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        bm.faces.new(loops[0])
        bm.faces.new(reversed(loops[-1]))
        kit._object(f'Plank{i}', bm, m.timber, hull)
    for i in range(9):
        kit.box(f'Fallen{i}', (rng.uniform(1.5, 3.5), 0.32, 0.08), (rng.uniform(-7, 7), rng.uniform(-4.2, 4.2), rng.uniform(0.05, 0.25)), m.timber, 0.01, (rng.uniform(-8, 8), rng.uniform(-6, 6), rng.uniform(0, 180)), hull)
    kit.blob('Silt', (15.5, 4.6, 1.1), (-0.3, 0, -0.1), m.crust, lumps=0.3, scale=2.0, seed=2, detail=5, parent=hull)
    boulder('Ballast', (2.6, 1.7, 1.1), (-1.5, 0.3, 0.4), m.dark, 6, detail=5, parent=hull)
    pebbles('Ballast stones', 3.0, 60, m.dark, (0.15, 0.4), 8, hull)
    return [hull]


def shipwreck():
    """A coastal freighter on its bilge, its back broken, aground since the sea left."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(12)
    list_over = Matrix.Rotation(math.radians(17), 4, 'X')

    def shell(name, x0, x1, move):
        """One length of the hull with an open break, painted red below the waterline."""
        steps, around = 26, 22
        for part, low, high, paint in (('lower', 0.0, 0.42, m.keel), ('upper', 0.42, 1.0, m.hull)):
            bm = bmesh.new()
            loops = []
            for i in range(steps + 1):
                x = x0 + (x1 - x0) * i / steps
                full = max(0.03, 1 - max(0.0, (x - 6) / 15) ** 2.1 - max(0.0, (-x - 13) / 8.5) ** 2.6 * 0.6)
                sheer = 6.0 + 0.0055 * max(0, x) ** 2 + 0.003 * min(0, x) ** 2
                row = []
                for k in range(around + 1):
                    t = low + (high - low) * k / around
                    a = min(1.0, t / 0.42) * math.pi / 2
                    wide = 4.1 * full * (math.sin(a) ** 0.5 if t < 0.42 else 1 + 0.05 * (t - 0.42) * (1 + max(0, x) * 0.12))
                    z = 1.7 * (1 - math.cos(a)) if t < 0.42 else 1.7 + (sheer - 1.7) * (t - 0.42) / 0.58
                    dent = 0.09 * noise.noise(Vector((x * 0.45, t * 7, 1))) + 0.03 * math.sin(x * 2.9)
                    row.append((x + (0.5 * noise.noise(Vector((t * 9, x0, 3))) if i in (0, steps) else 0) + max(0, x - 14) * 0.05 * z, wide + dent * full, z))
                loops.append([bm.verts.new((x, s * y, z)) for s, line in ((-1, reversed(row)), (1, row)) for x, y, z in line])
            half = around + 1
            for a, b in zip(loops, loops[1:]):
                for k in range(len(a) - 1):
                    if part == 'upper' and k == half - 1:
                        continue
                    if part == 'upper' and rng.random() < 0.012:
                        continue  # Rusted through.
                    bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
            obj = kit._object(f'{name} {part}', bm, paint, hull)
            obj.modifiers.new('Thick', 'SOLIDIFY').thickness = 0.09
            obj.matrix_local = move
        deck = bmesh.new()
        rows = []
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i / steps
            full = max(0.03, 1 - max(0.0, (x - 6) / 15) ** 2.1 - max(0.0, (-x - 13) / 8.5) ** 2.6 * 0.6)
            z = 5.1 + 0.0055 * max(0, x) ** 2 + 0.003 * min(0, x) ** 2
            rows.append([deck.verts.new((x, y * 4.0 * full, z + 0.12 * (1 - y * y))) for y in (-1, -0.62, 0.62, 1)])
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            middle = x0 + (x1 - x0) * (i + 0.5) / steps
            for k in range(3):
                if k == 1 and (1.5 < middle < 7.5 or 9.0 < middle < 13.5):
                    continue  # Open holds.
                deck.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
        plate = kit._object(f'{name} deck', deck, m.iron, hull)
        plate.modifiers.new('Thick', 'SOLIDIFY').thickness = 0.08
        plate.matrix_local = move

    aft = Matrix.Translation((-0.6, 0, -0.9)) @ list_over @ Matrix.Rotation(math.radians(2), 4, 'Y')
    fore = Matrix.Translation((1.6, 1.0, -1.2)) @ Matrix.Rotation(math.radians(9), 4, 'Z') @ Matrix.Rotation(math.radians(24), 4, 'X') @ Matrix.Rotation(math.radians(-3), 4, 'Y')
    shell('Aft', -21, -0.4, aft)
    shell('Fore', 0.6, 21, fore)

    def fit(obj, place):
        obj.matrix_local = place @ obj.matrix_local
        return obj

    # The house aft: two decks, a wheelhouse and a stack.
    for name, size, at, paint in (('House', (7.6, 6.2, 2.5), (-14.6, 0, 6.6), m.house), ('Bridge deck', (5.2, 5.4, 2.3), (-13.9, 0, 9.0), m.house), ('Wheelhouse', (3.0, 4.6, 2.2), (-13.0, 0, 11.2), m.house),
                                  ('Roof', (3.5, 5.2, 0.14), (-13.0, 0, 12.4), m.iron), ('Boat deck', (6.4, 6.6, 0.12), (-14.1, 0, 7.9), m.iron)):
        obj = kit.box(name, size, (0, 0, 0), paint, 0.05, parent=hull)
        obj.matrix_local = aft @ Matrix.Translation(at)
    for k in range(5):
        pane = kit.box(f'Pane{k}', (0.06, 0.68, 0.8), (0, 0, 0), m.dusk, 0.01, parent=hull)
        pane.matrix_local = aft @ Matrix.Translation((-11.48, -1.8 + k * 0.9, 11.5))
    for side in (-1, 1):
        for k in range(6):
            port = kit.lathe(f'Port{side}{k}', [(0, 0.27), (0.07, 0.27), (0.07, 0.19), (0.03, 0.19)], m.iron, axis='Y', segments=16, parent=hull)
            port.matrix_local = aft @ Matrix.Translation((-17.4 + k * 1.1, side * 3.1, 6.9)) @ Matrix.Rotation(0 if side > 0 else math.pi, 4, 'Z')
    stack = kit.lathe('Stack', [(0, 0.95), (3.6, 0.85), (3.7, 0.95), (3.9, 0.95), (3.9, 0.75), (1.0, 0.75)], m.hull, axis='Z', segments=28, parent=hull)
    stack.matrix_local = aft @ Matrix.Translation((-16.3, 0, 9.6)) @ Matrix.Rotation(math.radians(-6), 4, 'Y')
    # Masts and derricks: one stands, one has come down across the deck.
    for name, points, place in (('Mast', [(8.3, 0, 5, 0.26), (8.3, 0, 11, 0.2), (8.4, 0, 15.5, 0.11)], fore), ('Derrick', [(8.3, 0, 6.6, 0.14), (4.6, 1.6, 9.8, 0.12), (1.6, 2.8, 12.2, 0.08)], fore),
                                ('Fallen mast', [(-3.4, -0.5, 5.4, 0.24), (-6.5, -3.4, 6.3, 0.2), (-8.4, -7.5, 1.9, 0.1)], aft)):
        kit.tube(name, points, m.iron, around=10, steps=4, parent=hull).matrix_local = place
    for x0, x1, place in ((1.5, 7.5, fore), (9.0, 13.5, fore)):
        for side in (-1, 1):
            kit.box(f'Coaming{x0}{side}', (x1 - x0, 0.14, 0.9), (0, 0, 0), m.iron, 0.02, parent=hull).matrix_local = place @ Matrix.Translation(((x0 + x1) / 2, side * 2.4, 5.6))
        for x in (x0, x1):
            kit.box(f'Coaming end{x}', (0.14, 4.9, 0.9), (0, 0, 0), m.iron, 0.02, parent=hull).matrix_local = place @ Matrix.Translation((x, 0, 5.65))
    for i in range(3):
        kit.box(f'Hatch{i}', (1.7, 4.9, 0.12), (0, 0, 0), m.hull, 0.02, parent=hull).matrix_local = fore @ Matrix.Translation((9.9 + i * 1.75, 0.1 * i, 6.2)) @ Matrix.Rotation(0.05 * i, 4, 'Y')
    kit.railing('Rail', [(-20, -3.0, 6.3), (-18, -3.9, 6.2), (-11, -4.1, 6.1)], m.iron, height=1.0, spacing=1.1, thick=0.035, parent=hull).matrix_local = aft
    # Torn frames showing in the break, and what fell out.
    for i in range(7):
        kit.tube(f'Frame{i}', [(-0.5 + i * 0.12, -3.9, 5.5 - i * 0.3, 0.07), (0.1 + i * 0.15, -3.5, 2.4, 0.09), (0.3, 0, 0.6 + i * 0.1, 0.1), (0.1 + i * 0.1, 3.5, 2.2, 0.09)], m.iron, around=6, steps=3, lumps=0.2, seed=i, parent=hull).matrix_local = aft
    for i in range(16):
        a = rng.uniform(0, math.tau)
        kit.box(f'Plate{i}', (rng.uniform(0.7, 2.4), rng.uniform(0.6, 1.5), 0.06), (math.cos(a) * rng.uniform(1, 5), math.sin(a) * rng.uniform(4, 8), rng.uniform(0.02, 0.3)), rng.choice((m.iron, m.hull, m.keel)), 0.01, (rng.uniform(-16, 16), rng.uniform(-16, 16), rng.uniform(0, 180)), hull)
    kit.blob('Silt', (39, 13.5, 2.6), (0, 0.6, -0.5), m.crust, lumps=0.28, scale=2.4, seed=5, detail=6, parent=hull)
    pebbles('Debris', 11, 110, m.dark, (0.2, 0.7), 14, hull, hollow=0.2)
    return [hull]


# ---------------------------------------------------------------- the drowned lighthouse


def old_lighthouse():
    """A stone light on its rock, broken open to seaward, with weed up to the tide line. 16 metres across."""
    hull = kit.part('Hull')
    m = materials()
    rng = random.Random(21)
    boulder('Rock', (15.5, 14.5, 5.2), (0, 0, 0.2), m.dark, 3, cuts=20, strata=0.1, parent=hull)
    for i in range(7):
        a = i * 0.9 + rng.uniform(-0.2, 0.2)
        s = rng.uniform(2.6, 5.0)
        boulder(f'Foot{i}', (s, s * 0.8, s * 0.8), (math.cos(a) * rng.uniform(5.6, 7.0), math.sin(a) * rng.uniform(5.4, 6.6), 0.4), m.stone if i % 2 else m.dark, 40 + i * 3, cuts=14, detail=5, strata=0.08, parent=hull)
    lean = Matrix.Translation((0.3, 0.2, 2.0)) @ Matrix.Rotation(math.radians(3.5), 4, 'Y') @ Matrix.Rotation(math.radians(-2), 4, 'X')

    def wide(z):
        return 3.1 - 0.105 * z + 0.75 * math.exp(-z * 0.9)

    def broken(a, z):
        """Where the wall has fallen away: a bite out of the top that runs down one side."""
        turn = abs((a - 3.6 + math.pi) % math.tau - math.pi)
        return z > 6.4 + turn * 4.4 + 1.3 * noise.noise(Vector((a * 3.1, z * 0.9, 4))) + 0.5 * noise.noise(Vector((a * 11, z * 3, 8)))

    around, high, tall = 72, 64, 14.0
    for band in range(5):
        bm = bmesh.new()
        first, last = high * band // 5, high * (band + 1) // 5
        rows = []
        for j in range(first, last + 1):
            z = tall * j / high
            rows.append([bm.verts.new((math.cos(k / around * math.tau) * r, math.sin(k / around * math.tau) * r, z)) for k in range(around)
                         for r in (wide(z) + 0.035 * noise.noise(Vector((k * 0.5, z * 2.2, band))) - 0.03 * (j % 4 == 0),)])
        for j, (a, b) in enumerate(zip(rows, rows[1:])):
            for k in range(around):
                z = tall * (first + j + 0.5) / high
                angle = (k + 0.5) / around * math.tau
                window = any(abs((angle - w + math.pi) % math.tau - math.pi) < 0.13 and abs(z - h) < 0.55 for w, h in ((2.7, 4.2), (4.9, 7.0), (3.0, 9.6)))
                if broken(angle, z) or window:
                    continue
                bm.faces.new((a[k], a[(k + 1) % around], b[(k + 1) % around], b[k]))
        if not bm.faces:
            continue
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        wall = kit._object(f'Wall{band}', bm, m.keel if band % 2 else m.house, hull)
        thick = wall.modifiers.new('Thick', 'SOLIDIFY')
        thick.thickness = 0.5
        thick.offset = -1
        wall.matrix_local = lean
    # The gallery still holds on the landward side; the lamp room's ribs have folded over.
    floor = kit.lathe('Floor', [(13.7, 0.2), (13.7, 1.9), (13.9, 2.6), (14.08, 2.6), (14.08, 0.2)], m.iron, axis='Z', segments=40, parent=hull)
    floor.matrix_local = lean
    rim = [(math.cos(a) * 2.5, math.sin(a) * 2.5, 14.08) for a in [k * 0.33 - 2.0 for k in range(13)]]
    kit.railing('Gallery', rim, m.iron, height=1.0, spacing=0.8, thick=0.04, parent=hull).matrix_local = lean
    for k in range(10):
        a = k * math.tau / 10
        bend = 0.5 + 0.9 * rng.random() if 2.4 < a < 5.2 else 0.1
        kit.tube(f'Rib{k}', [(math.cos(a) * 1.5, math.sin(a) * 1.5, 14.0, 0.06), (math.cos(a) * (1.5 + bend * 0.4), math.sin(a) * (1.5 + bend * 0.4), 15.4 - bend * 0.3, 0.055), (math.cos(a) * (0.35 + bend * 1.6), math.sin(a) * (0.35 + bend * 1.6), 16.6 - bend * 1.4, 0.05)],
                 m.iron, around=6, steps=4, parent=hull).matrix_local = lean
    cap = kit.lathe('Cap', [(0, 1.75), (0.12, 1.75), (0.75, 0.9), (1.1, 0.2), (1.5, 0.12), (1.5, 0.0)], m.iron, axis='Z', segments=28, parent=hull)
    cap.matrix_local = lean @ Matrix.Translation((0.4, 0.1, 16.1)) @ Matrix.Rotation(math.radians(17), 4, 'Y')
    lamp = kit.lathe('Lamp', [(0, 0.5), (0.3, 0.62), (0.9, 0.62), (1.2, 0.5)], m.dusk, axis='Z', segments=20, parent=hull)
    lamp.matrix_local = lean @ Matrix.Translation((0, 0, 14.3))
    # A door, its steps, and the stones that came down.
    frame = kit.box('Door frame', (0.5, 1.7, 2.6), (-3.55, 0.0, 1.35), m.stone, 0.05, parent=hull)
    frame.matrix_local = lean @ frame.matrix_local
    door = kit.box('Door', (0.3, 1.2, 2.2), (-3.75, 0.0, 1.2), m.timber, 0.03, parent=hull)
    door.matrix_local = lean @ door.matrix_local
    for i in range(6):
        kit.box(f'Step{i}', (0.7, 2.0, 0.34), (-4.4 - i * 0.62, 0.1 * i, 1.95 - i * 0.36), m.stone, 0.05, parent=hull)
    for i in range(46):
        a = 3.6 + rng.gauss(0, 0.55)
        far = rng.uniform(3.4, 7.6)
        s = rng.uniform(0.35, 1.1)
        kit.box(f'Block{i}', (s * 1.4, s, s * 0.7), (math.cos(a) * far, math.sin(a) * far, max(0.1, 2.5 - far * 0.32) + rng.uniform(-0.1, 0.3)), rng.choice((m.house, m.house, m.keel, m.stone)), 0.06, (rng.uniform(-35, 35), rng.uniform(-35, 35), rng.uniform(0, 180)), hull)
    for i in range(34):
        a = rng.uniform(0, math.tau)
        z = rng.uniform(0.2, 2.2)
        r = wide(z) + 0.05
        kit.tube(f'Weed{i}', [(math.cos(a) * r, math.sin(a) * r, z + 2.2, 0.05), (math.cos(a) * (r + 0.12), math.sin(a) * (r + 0.12), z + 1.6, 0.09), (math.cos(a + 0.05) * (r + 0.1), math.sin(a + 0.05) * (r + 0.1), z + 0.9, 0.05)], m.kelp, around=6, steps=4, flat=0.35, lumps=0.4, seed=i, parent=hull)
    pebbles('Debris', 8.4, 90, m.dark, (0.2, 0.8), 9, hull, hollow=0.5)
    return [hull]
