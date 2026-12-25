"""Bellows, the Kharsa Foundries' airship gunship.

A gasbag shingled in riveted plate and hooped with steel, a firebox gondola slung beneath it to
keep the air hot, guns out on sponsons where they clear the bag, and two pusher propellers.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix, Vector

import kharsa as kh
import kit

# The bag as (x, half width, bottom, top).
BAG = kit.curve([(-7.2, 0.3, 4.15, 4.75), (-6.2, 1.2, 3.2, 5.65), (-4.4, 2.1, 2.45, 6.35), (-1.5, 2.72, 1.98, 6.8), (1.6, 2.78, 1.95, 6.85), (4.2, 2.36, 2.3, 6.5), (6.2, 1.42, 3.05, 5.75), (7.2, 0.4, 4.05, 4.8)], 10)
HOOPS = (-6.35, -5.2, -3.9, -2.5, -1.1, 0.3, 1.7, 3.1, 4.4, 5.6, 6.5)


def skin(x, angle, out=0.0):
    """A point on the bag, with the angle measured from the left side over the top."""
    for a, b in zip(BAG, BAG[1:]):
        if x <= b[0]:
            break
    t = max(0.0, min(1.0, (x - a[0]) / (b[0] - a[0])))
    _, wide, low, high = (p + (q - p) * t for p, q in zip(a, b))
    r = math.radians(angle)
    return Vector((x, (wide + out) * math.cos(r), (low + high) / 2 + ((high - low) / 2 + out) * math.sin(r)))


def build():
    p = kh.paints()
    hull = kit.part('Hull')
    guns = [kit.part(f'Gun{i}', (1.75, s * 3.85, 3.25), hull, kit.recoil(0.4)) for i, s in enumerate((-1, 1))]
    props = [kit.part(f'Prop{i}', (-4.62, s * 3.75, 3.35), hull, kit.spin('X', s * 1.6)) for i, s in enumerate((-1, 1))]
    bag(p, hull)
    spine(p, hull)
    tail(p, hull)
    gondola(p, hull)
    for i, s in enumerate((-1, 1)):
        engine(p, hull, props[i], s)
        sponson(p, hull, guns[i], s)
    return [hull, *guns, *props]


def bag(p, hull):
    kit.loft('Bag', BAG, p.burnt, square=2, around=48, parent=hull)
    sector = 30
    for i, (x0, x1) in enumerate(zip(HOOPS, HOOPS[1:])):
        for k in range(12):
            a0 = k * sector - 15
            upper = 0 <= k <= 6
            paint = p.team if upper and i in (2, 6, 9) else p.rust if (i * 5 + k * 7) % 11 == 0 else p.plate if upper else p.steel
            plate(p, hull, (x0 + 0.05, x1 - 0.05), (a0 + 1.2, a0 + sector - 1.2), paint)
    spots = []
    for x in HOOPS:
        ring = [skin(x, a * 12, 0.05) for a in range(31)]
        kit.pipe('Hoop', ring, 0.075, p.steel, parent=hull, smooth=False)
        for a in range(0, 360, 15):
            for d in (-0.16, 0.16):
                at = skin(x + d, a + 7, 0.05)
                spots.append((at, (0, math.cos(math.radians(a + 7)), math.sin(math.radians(a + 7)))))
    kh.rivets('Hoop rivets', spots, p.steel, 0.045, parent=hull)
    # A cast nose with a mooring ring.
    kit.lathe('Nose', [(6.55, 1.12), (6.7, 1.1), (7.15, 0.62), (7.4, 0.3), (7.62, 0.26), (7.66, 0.1)], p.steel, at=(0, 0, 4.42), segments=32, parent=hull)
    kit.pipe('Mooring ring', [(7.6, 0.22 * math.cos(a), 4.42 + 0.22 * math.sin(a)) for a in [math.tau * i / 14 for i in range(15)]], 0.045, p.brass, parent=hull, smooth=False)


def plate(p, hull, xs, angles, paint):
    """One armour shingle that follows the bag's curve."""
    bm = bmesh.new()
    n = 3
    layers = [[[bm.verts.new(skin(xs[0] + (xs[1] - xs[0]) * i / n, angles[0] + (angles[1] - angles[0]) * j / n, out)) for j in range(n + 1)] for i in range(n + 1)] for out in (-0.03, 0.055)]
    top = layers[1]
    for i in range(n):
        for j in range(n):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
    rim = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
    for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((layers[0][a][b], layers[0][c][d], layers[1][c][d], layers[1][a][b]))
    kit._object('Shingle', bm, paint, hull)


def spine(p, hull):
    """A catwalk along the top, with gas valves and a lookout's tub."""
    xs = [-4.6 + i * 0.6 for i in range(16)]
    walk = [skin(x, 90, 0.16) for x in xs]
    for a, b in zip(walk, walk[1:]):
        mid, d = (a + b) / 2, b - a
        kit.box('Catwalk', (d.length + 0.02, 0.72, 0.05), mid, p.dark, bevel=0.01, rot=(0, -math.degrees(math.atan2(d.z, d.x)), 0), parent=hull)
    for s in (-1, 1):
        kit.railing('Rail', [q + Vector((0, s * 0.36, 0)) for q in walk[::3]], p.steel, height=0.62, spacing=0.9, parent=hull)
    # Hot air vents: brass collars with the firebox glowing up through them.
    for x, r in ((-5.35, 0.5), (4.95, 0.56)):
        at = skin(x, 90)
        kit.lathe('Vent', [(-0.25, r), (0.2, r), (0.24, r * 1.2), (0.42, r * 1.2), (0.42, r * 0.92), (0.1, r * 0.85)], p.brass, at=at, axis='Z', segments=28, parent=hull)
        kit.lathe('Vent fire', [(0.24, r * 0.92), (0.25, r * 0.9)], p.fire, at=at, axis='Z', segments=28, parent=hull)
        kh.boxes('Vent bars', [((r * 2, 0.06, 0.06), (at.x, y * r, at.z + 0.4)) for y in (-0.55, 0, 0.55)], p.steel, parent=hull)
    at = skin(3.2, 90, 0.05)
    kit.lathe('Lookout tub', [(0, 0.5), (0.75, 0.56), (0.8, 0.6), (0.86, 0.6), (0.86, 0.5), (0.3, 0.46)], p.plate, at=at + Vector((0.65, 0, -0.32)), axis='Z', segments=28, parent=hull)
    kit.lathe('Lookout rim', [(0.36, 0.6), (0.36, 0.66), (0.5, 0.66), (0.5, 0.6)], p.team, at=at + Vector((0.65, 0, 0)), axis='Z', segments=28, parent=hull, ring=True)
    kh.headlamp((at.x + 1.35, 0, at.z + 0.25), p, hull, 0.16)
    for s in (-1, 1):
        for x in (-3.2, -0.4, 2.4):
            kit.lathe('Side valve', [(0, 0.24), (0.1, 0.24), (0.16, 0.16)], p.dark, at=skin(x, 90 - s * 42, 0.04), axis='Z', segments=18, parent=hull)


def tail(p, hull):
    for k, turn in enumerate((0, 90, 180, 270)):
        grow = 0.72 if turn == 180 else 1.0
        fin = [(-7.35, 0.5), (-7.7, 2.75 * grow), (-6.7, 2.85 * grow), (-5.3, 2.0), (-4.75, 1.75), (-5.4, 1.2), (-6.4, 0.7)]
        pieces = [kit.prism('Fin', fin, 0.14, p.team if turn != 180 else p.plate, bevel=0.03, parent=hull)]
        pieces.append(kit.prism('Rudder', [(-7.42, 0.7), (-7.75, 2.6 * grow), (-8.15, 2.45 * grow), (-8.0, 0.8)], 0.08, p.steel, bevel=0.02, parent=hull))
        pieces.append(kh.bars('Fin ribs', [((-7.2, s * 0.08, r), (-5.0 - (r - 1.7) * 1.1, s * 0.08, r)) for s in (-1, 1) for r in ((1.7, 2.1, 2.5) if grow == 1 else (1.7,))], 0.035, p.steel, hull, sides=4))
        pieces.append(kh.rivets('Fin rivets', [((-7.35 + i * 0.3, s * 0.07, 1.42 + 0.0 * i), (0, s, 0)) for s in (-1, 1) for i in range(6)], p.steel, 0.035, parent=hull))
        for o in pieces:
            o.rotation_euler.x = math.radians(turn)
            o.location.z = 4.45


def gondola(p, hull):
    keel = [(-3.1, 1.25), (-2.8, 0.6), (-1.7, 0.4), (2.3, 0.4), (3.3, 0.85), (3.75, 1.5), (3.35, 2.25), (-2.9, 2.25)]
    kit.prism('Gondola', keel, 2.0, p.plate, bevel=0.07, taper=-0.14, parent=hull)
    for x in (-1.2, 0.0, 1.2, 2.4):
        for s in (-1, 1):
            kit.box('Gondola rib', (0.09, 0.07, 1.6), (x, s * 1.09, 1.35), p.steel, bevel=0.015, rot=(-s * 4.5, 0, 0), parent=hull)
            kh.rivets('Rib rivets', [((x, s * (1.09 + 0.08 * (z - 1.35)) + s * 0.03, z), (0, s, 0)) for z in (0.75, 1.05, 1.35, 1.65, 1.95)], p.steel, 0.026, parent=hull)
    for s in (-1, 1):
        for x in (0.6, 1.8):
            kh.window('Gondola window', (0.62, 0.42), kh.facing((x, s * 1.12, 1.68), (0, s, -0.08)), p.warm, p.steel, cols=2, rows=1, parent=hull)
        # The firebox, bulging out at the stern, its fire showing through the bars.
        kh.grille('Firebox', (1.05, 0.62), kh.facing((-2.25, s * 1.32, 1.42), (0, s, 0)), p.fire, p.burnt, 7, parent=hull)
        kh.main('Flue', [(-3.0, s * 0.62, 1.7), (-3.7, s * 0.7, 1.75), (-4.5, s * 0.8, 1.7), (-5.3, s * 0.85, 2.0)], 0.2, p.burnt, p.steel, hull, collars=(0, 1, 2, -1))
        kit.lathe('Air bottle', [(-0.55, 0.06), (-0.46, 0.17), (0.46, 0.17), (0.55, 0.06)], p.brass, at=(0.2, s * 1.22, 0.72), segments=20, parent=hull)
        kh.bars('Skid', [((-2.3, s * 0.95, 0.1), (2.7, s * 0.95, 0.1)), ((2.7, s * 0.95, 0.1), (3.2, s * 0.95, 0.42))], 0.06, p.steel, hull, sides=8)
        kh.bars('Skid struts', [((x, s * 0.95, 0.1), (x, s * 0.82, 0.55)) for x in (-1.8, 0.2, 2.2)], 0.045, p.steel, hull)
        kh.bars('Slings', [((x, s * 1.05, 2.1), skin(x + d, 270 + s * 40, 0.05)) for x in (-2.4, -0.6, 1.2, 2.9) for d in (-0.5, 0.5)], 0.03, p.steel, hull)
    kit.box('Firebox casing', (1.6, 2.6, 1.15), (-2.25, 0, 1.42), p.burnt, bevel=0.06, parent=hull)
    kh.grille('Stoke door', (0.95, 0.5), kh.facing((-3.1, 0, 1.45), (-1, 0, 0)), p.fire, p.steel, 6, parent=hull)
    for y in (-0.52, 0, 0.52):
        kit.box('Bridge glass', (0.04, 0.44, 0.52), (3.6, y, 1.84), p.warm, bevel=0.01, rot=(0, 28, 0), parent=hull)
    kit.box('Bridge brow', (0.35, 2.1, 0.07), (3.5, 0, 2.2), p.team, bevel=0.02, parent=hull)
    kh.headlamp((3.55, 0, 1.12), p, hull, 0.17)
    kh.chain('Anchor chain', [(3.0, -0.9, 1.0), (3.02, -0.98, 0.35)], p.dark, 0.17, 0.024, hull)


def engine(p, hull, prop, s):
    at = (-3.7, s * 3.75, 3.35)
    kit.lathe('Nacelle', [(-0.85, 0.2), (-0.8, 0.36), (-0.2, 0.46), (0.75, 0.46), (0.95, 0.3), (1.0, 0.15)], p.plate, at=at, segments=30, parent=hull)
    kit.lathe('Nacelle band', [(0.35, 0.46), (0.36, 0.5), (0.62, 0.5), (0.63, 0.46)], p.team, at=at, segments=30, parent=hull)
    kh.rivets('Nacelle rivets', kh.ring_spots((at[0] - 0.1, at[1], at[2]), 0.455, 14, 'X'), p.steel, 0.03, parent=hull)
    for k in range(4):
        kit.box('Cooling rib', (0.6, 0.05, 0.12), (at[0] - 0.3, at[1] - 0.24 + k * 0.16, at[2] + 0.45), p.dark, bevel=0.01, parent=hull)
    kh.main('Exhaust', [(at[0] + 0.5, at[1] + s * 0.36, at[2] + 0.2), (at[0] + 0.3, at[1] + s * 0.62, at[2] + 0.4), (at[0] - 0.4, at[1] + s * 0.66, at[2] + 0.5)], 0.08, p.burnt, p.steel, hull)
    kh.truss('Outrigger', (-3.6, s * 1.6, 3.0), (-3.6, s * 3.4, 3.35), 0.6, 0.36, p.steel, 4, 0.05, parent=hull)
    kh.bars('Outrigger brace', [((-2.7, s * 1.2, 2.1), (-3.5, s * 3.5, 3.0))], 0.055, p.steel, hull, sides=8)
    # Guard ring and a broad four-bladed screw.
    ring = [(-4.62, at[1] + 1.32 * math.cos(a), at[2] + 1.32 * math.sin(a)) for a in [math.tau * i / 28 for i in range(29)]]
    kit.pipe('Prop guard', ring, 0.05, p.steel, parent=hull, smooth=False)
    kh.bars('Guard spokes', [((-4.3, at[1] + 0.3 * math.cos(a), at[2] + 0.3 * math.sin(a)), (-4.6, at[1] + 1.32 * math.cos(a), at[2] + 1.32 * math.sin(a))) for a in (0.5, 1.57, 2.64, 3.64, 4.71, 5.78)], 0.026, p.steel, hull)
    kit.lathe('Boss', [(-0.3, 0.03), (-0.2, 0.14), (0.08, 0.18), (0.16, 0.12)], p.brass, segments=22, parent=prop)
    bm = bmesh.new()
    for r0, r1, w0, w1, twist in ((0.1, 0.55, 0.13, 0.2, 0.75), (0.55, 1.2, 0.2, 0.15, 0.45)):
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, (r0 + r1) / 2)) @ Matrix.Rotation(twist * s, 4, 'Z') @ Matrix.Diagonal((0.045, (w0 + w1), r1 - r0 + 0.02, 1)))
    kit.stamp('Blades', bm, [Matrix.Rotation(math.tau * i / 4 + 0.4, 4, 'X') for i in range(4)], p.steel, f'bellows blade {s}', prop)


def sponson(p, hull, gun, s):
    at = (1.35, s * 3.85, 2.42)
    kit.lathe('Sponson', [(-0.4, 0.3), (-0.34, 0.66), (0, 1.02), (0.52, 1.1), (0.56, 1.16), (0.64, 1.16), (0.64, 1.0), (0.1, 0.95)], p.plate, at=at, axis='Z', segments=32, parent=hull)
    kit.lathe('Sponson rim', [(0.48, 1.08), (0.48, 1.24), (0.66, 1.24), (0.66, 1.08)], p.team, at=at, axis='Z', segments=32, parent=hull, ring=True)
    kh.rivets('Sponson rivets', kh.ring_spots((at[0], at[1], at[2] + 0.28), 1.06, 22), p.steel, 0.034, parent=hull)
    kh.truss('Sponson arm', (1.35, s * 1.0, 1.95), (1.35, s * 2.95, 2.45), 0.8, 0.4, p.steel, 4, 0.055, parent=hull)
    kh.bars('Sponson brace', [((x, s * 1.08, 1.0), (1.35 + d, s * 3.3, 2.1)) for x, d in ((0.5, -0.3), (2.2, 0.3))], 0.055, p.steel, hull, sides=8)
    kit.lathe('Gun post', [(0, 0.24), (0.74, 0.18)], p.dark, at=(at[0] + 0.1, at[1], at[2] + 0.05), axis='Z', segments=18, parent=hull)
    kit.box('Ready box', (0.4, 0.5, 0.3), (at[0] - 0.52, at[1], at[2] + 0.62), p.brass, bevel=0.03, parent=hull)
    # Twin short guns with one shield.
    kit.box('Breech', (0.95, 0.8, 0.46), (-0.25, 0, 0), p.steel, bevel=0.05, parent=gun)
    kit.box('Breech plate', (0.7, 0.64, 0.04), (-0.25, 0, 0.24), p.team, bevel=0.012, parent=gun)
    kit.prism('Shield', [(0.26, -0.45), (0.2, 0.05), (0.0, 0.6), (0.08, 0.63), (0.29, 0.07), (0.35, -0.45)], 1.55, p.plate, bevel=0.02, parent=gun)
    kh.rivets('Shield rivets', [((0.285, y, z), (1, 0, 0.1)) for y in (-0.7, 0.7) for z in (-0.32, -0.18, -0.04)], p.steel, 0.028, parent=gun)
    for d in (-0.23, 0.23):
        kit.lathe('Barrel', [(0.2, 0.19), (1.0, 0.17), (1.02, 0.13), (2.0, 0.12), (2.01, 0.18), (2.4, 0.18), (2.42, 0.16), (2.42, 0.09), (1.5, 0.08)], p.burnt, at=(0, d, 0), segments=22, parent=gun)
        for x in (0.45, 0.68):
            kit.lathe('Barrel band', [(x, 0.17), (x + 0.01, 0.215), (x + 0.1, 0.215), (x + 0.11, 0.17)], p.steel, at=(0, d, 0), segments=22, parent=gun)


if __name__ == '__main__':
    kit.preview(build, 'bellows')
