"""Great Furnace, the pride of the Kharsa Foundries.

A tower built to be seen from the next camp: a brick keep with fire in its arches, a finned iron
shaft ringed with walkways, and an open throat under a crown of cranes and hanging chain. A stream
of slag falls down its face into a basin at the door, day and night.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Vector

import kharsa as kh
import kit

X = 0.9  # The shaft stands a little back from the middle, to leave a yard in front.
CROWN = 14.2


def radius(z):
    """The shaft's outline."""
    points = ((3.6, 3.35), (5.2, 3.45), (6.6, 3.3), (9.5, 2.65), (12.6, 2.15), (13.4, 2.3), (CROWN, 2.75))
    for (a, r), (b, q) in zip(points, points[1:]):
        if z <= b:
            return r + (q - r) * (z - a) / (b - a)
    return points[-1][1]


def around(a, r, z):
    return Vector((X + r * math.cos(a), r * math.sin(a), z))


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    bell = kit.part('Bell', (X, 0, 15.55), hull, kit.bob(0.35, 0.09))
    falls = [kit.part(f'Fall{i}', around(a, 3.75, 15.35), hull, kit.sway('XY'[i % 2], 4, 0.13 + 0.03 * i, i * 0.3)) for i, a in enumerate(math.radians(d) for d in (135, 235, 10))]
    kit.footing(3, p.stone, hull)
    keep(p, hull)
    shaft(p, hull)
    crown(p, hull, bell, falls)
    stream(p, hull)
    works(p, hull)
    return [hull, bell, *falls]


def keep(p, hull):
    kit.box('Keep', (8.6, 8.6, 3.2), (X, 0, 1.9), p.brick, bevel=0.06, parent=hull)
    kit.box('Keep plinth', (9.0, 9.0, 0.7), (X, 0, 0.6), p.stone, bevel=0.1, parent=hull)
    kit.box('Keep cap', (9.1, 9.1, 0.32), (X, 0, 3.6), p.stone, bevel=0.1, parent=hull)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = X + sx * 4.05, sy * 4.05
            kit.box('Corner tower', (1.5, 1.5, 4.6), (cx, cy, 2.5), p.brick, bevel=0.05, parent=hull)
            kit.box('Corner cap', (1.8, 1.8, 0.28), (cx, cy, 4.9), p.stone, bevel=0.08, parent=hull)
            kit.prism('Corner roof', [(cx - 0.85, 5.02), (cx - 0.3, 5.75), (cx + 0.3, 5.75), (cx + 0.85, 5.02)], 1.7, p.team if sx < 0 else p.steel, y=cy, bevel=0.04, taper=0.55, parent=hull)
            kit.lathe('Corner cowl', [(5.7, 0.2), (6.3, 0.18), (6.32, 0.3), (6.5, 0.26), (6.62, 0.08)], p.burnt, at=(cx, cy, 0), axis='Z', segments=20, parent=hull)
            # A leaning strut from each corner to the shaft.
            a = math.atan2(sy, sx)
            kh.truss('Flying strut', (cx - sx * 0.2, cy - sy * 0.2, 4.95), around(a, radius(8.0) - 0.05, 8.0), 0.55, 0.55, p.steel, 5, 0.06, parent=hull)
    # Fire in arched mouths: three a side, and the great tap in front.
    for out, up in (((0, -1), None), ((0, 1), None), ((-1, 0), None)):
        for d in (-2.1, 0, 2.1):
            if out[0] and d == 0:
                continue
            at = (X + d, out[1] * 4.31, 1.75) if out[1] else (X - 4.31, d, 1.75)
            mouth(p, hull, kh.facing(at, (*out, 0)), 1.25, 1.9)


def mouth(p, hull, frame, wide, high):
    r = wide / 2
    line = [(-r, -high / 2)] + [(-r * math.cos(math.pi * i / 10), high / 2 - r + r * math.sin(math.pi * i / 10)) for i in range(11)] + [(r, -high / 2)]
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(frame @ Vector((x, y, 0.02))) for x, y in line])
    kit._object('Mouth fire', bm, p.fire, hull)
    kit.pipe('Mouth ring', [frame @ Vector((x, y, 0.06)) for x, y in line], 0.13, p.burnt, parent=hull, smooth=False)
    kh.boxes('Mouth bars', [((0.07, high - 0.1, 0.08), (-r + wide * (i + 1) / 6, -0.05, 0.09)) for i in range(5)] + [((wide, 0.08, 0.1), (0, y, 0.1)) for y in (-high * 0.18, high * 0.14)], p.steel, frame, 0.01, hull)


def shaft(p, hull):
    profile = [(z, radius(z)) for z in (3.6, 5.2, 6.6, 8.0, 9.5, 11.0, 12.6, 13.4, CROWN)]
    kit.lathe('Shaft', profile + [(CROWN + 0.02, 2.05), (12.9, 1.75)], p.burnt, at=(X, 0, 0), axis='Z', segments=64, parent=hull)
    kit.lathe('Throat', [(13.5, 1.95), (13.55, 1.93)], p.hot, at=(X, 0, 0), axis='Z', segments=48, parent=hull)
    # Cooling fins up the whole height, which give the tower its outline.
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        fin = [(radius(z) - 0.05, z) for z in (3.7, 5.2, 6.6, 9.5, 12.6, 13.4)] + [(radius(z) + w, z) for z, w in ((13.5, 0.12), (12.4, 0.34), (9.5, 0.34), (6.6, 0.38), (5.2, 0.4), (3.7, 0.55))]
        obj = kit.prism('Fin', fin, 0.15, p.steel, bevel=0.02, parent=hull)
        obj.rotation_euler.z = a
        obj.location.x = X
    for z, paint in ((4.0, p.steel), (6.0, p.steel), (8.05, p.team), (10.6, p.steel), (12.3, p.team), (13.75, p.steel)):
        r = radius(z + 0.12)
        kit.lathe('Hoop', [(z, r - 0.1), (z, r + 0.13), (z + 0.32, r + 0.11), (z + 0.32, r - 0.12)], paint, at=(X, 0, 0), axis='Z', segments=60, parent=hull, ring=True)
        kh.rivets('Hoop rivets', kh.ring_spots((X, 0, z + 0.16), r + 0.115, 36), p.steel, 0.05, parent=hull)
    # Peepholes glow between the fins.
    for z, turn in ((5.1, 0), (7.2, 0), (11.4, 0)):
        for i in range(12):
            if (i + round(z)) % 3 == 0:
                continue
            a = math.tau * i / 12
            c, s = math.cos(a), math.sin(a)
            kh.grille('Peephole', (0.5, 0.62), kh.facing(around(a, radius(z) - 0.01, z), (c, s, 0.1)), p.fire, p.dark, 3, 0.08, hull)
    for z, wide in ((6.75, 1.2), (9.6, 1.15), (12.75, 1.25)):
        walkway(p, hull, z, radius(z) + 0.3, radius(z) + wide)
    for lo, hi, a in ((3.8, 6.75, -2.3), (6.85, 9.6, -1.95), (9.7, 12.75, -2.45)):
        q, r = around(a, radius(lo) + 0.75, lo), around(a, radius(hi) + 0.75, hi)
        kh.ladder('Ladder', q, r, p.steel, (-math.sin(a), math.cos(a), 0), 0.5, hull)
        kh.bars('Ladder hoops', [(q.lerp(r, t), around(a, radius(lo + (hi - lo) * t) - 0.05, lo + (hi - lo) * t)) for t in (0.3, 0.7)], 0.04, p.steel, hull)


def walkway(p, hull, z, inner, outer):
    kit.lathe('Walkway', [(z, inner - 0.3), (z, outer), (z + 0.1, outer), (z + 0.1, inner - 0.3)], p.dark, at=(X, 0, 0), axis='Z', segments=48, parent=hull, ring=True)
    kit.lathe('Walkway edge', [(z - 0.1, outer - 0.03), (z - 0.1, outer + 0.05), (z + 0.14, outer + 0.05), (z + 0.14, outer - 0.03)], p.steel, at=(X, 0, 0), axis='Z', segments=48, parent=hull, ring=True)
    kit.railing('Walkway rail', [around(math.tau * i / 28, outer - 0.04, z + 0.1) for i in range(29)], p.steel, height=0.85, spacing=0.85, thick=0.03, parent=hull)
    kh.bars('Brackets', [(around(a, inner - 0.3, z - 0.8), around(a, outer - 0.1, z - 0.02)) for a in (math.tau * i / 14 for i in range(14))], 0.055, p.steel, hull, sides=4)
    # Chain looped between the brackets, uneven where a length has been borrowed.
    for i in (0, 1, 3, 4, 6, 8, 9, 11, 12):
        a, b = math.tau * i / 14, math.tau * (i + 1) / 14
        kh.chain('Loop', kh.sag(around(a, outer + 0.02, z - 0.08), around(b, outer + 0.02, z - 0.08), 0.75 if i % 3 else 0.45, 9), p.dark, 0.42, 0.055, hull)


def crown(p, hull, bell, falls):
    """Six horns bent over the throat, a gantry for the charging bell and three jibs."""
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        horn = kit.prism('Horn', [(2.15, CROWN - 0.25), (2.95, CROWN - 0.3), (3.15, CROWN + 0.7), (2.7, CROWN + 1.55), (2.85, CROWN + 0.75), (2.5, CROWN + 0.2)], 0.4, p.steel, bevel=0.04, parent=hull)
        horn.rotation_euler.z = a
        horn.location.x = X
    kit.lathe('Lip', [(CROWN - 0.15, 2.1), (CROWN - 0.15, 2.85), (CROWN + 0.16, 2.9), (CROWN + 0.16, 2.05)], p.team, at=(X, 0, 0), axis='Z', segments=60, parent=hull, ring=True)
    kh.rivets('Lip rivets', [(around(math.tau * i / 40, 2.72, CROWN + 0.155), (0, 0, 1)) for i in range(40)], p.steel, 0.05, parent=hull)
    legs = [math.radians(d) for d in (0, 90, 180, 270)]
    top = Vector((X, 0, 17.4))
    kh.bars('Gantry', [(around(a, 2.6, CROWN), top + Vector((0.35 * math.cos(a), 0.35 * math.sin(a), 0))) for a in legs], 0.13, p.steel, hull, sides=4)
    kh.bars('Gantry ties', [(around(legs[i], 1.75, 15.4 + 0.5), around(legs[(i + 1) % 4], 1.75, 15.4 + 0.5)) for i in range(4)], 0.07, p.steel, hull, sides=4)
    kit.lathe('Gantry head', [(17.2, 0.5), (17.25, 0.6), (17.5, 0.6), (17.55, 0.42), (17.85, 0.3), (18.0, 0.08)], p.brass, at=(X, 0, 0), axis='Z', segments=30, parent=hull)
    # The bell that drops each charge.
    kit.lathe('Bell', [(-0.75, 0.95), (-0.68, 1.0), (-0.15, 0.55), (0.2, 0.28), (0.4, 0.2)], p.burnt, axis='Z', segments=36, parent=bell)
    kit.lathe('Bell rim', [(-0.76, 0.9), (-0.76, 1.05), (-0.62, 1.03), (-0.62, 0.88)], p.brass, axis='Z', segments=36, parent=bell, ring=True)
    kh.bars('Bell rod', [((0, 0, 0.3), (0, 0, 1.75))], 0.07, p.steel, bell, sides=10)
    loads = (p.team, p.rust, p.burnt)
    for i, (fall, d) in enumerate(zip(falls, (135, 235, 10))):
        a = math.radians(d)
        kh.truss('Jib', around(a, 2.2, CROWN + 0.25), around(a, 3.75, 15.35), 0.42, 0.36, p.steel, 4, 0.05, 0.5, hull)
        kh.bars('Jib stay', [(around(a, 3.7, 15.45), top)], 0.035, p.dark, hull)
        long = (6.0, 4.6, 5.2)[i]
        kit.lathe('Sheave', [(-0.06, 0.24), (-0.02, 0.19), (0.02, 0.19), (0.06, 0.24)], p.brass, axis='XY'[i % 2], segments=22, parent=fall)
        kh.chain('Fall chain', [(0, 0, -0.1), (0, 0, -long)], p.dark, 0.32, 0.045, fall)
        kit.lathe('Bucket', [(-0.95, 0.3), (-0.88, 0.4), (-0.12, 0.52), (-0.08, 0.6), (0.02, 0.6), (0.02, 0.48), (-0.75, 0.34)], loads[i], at=(0, 0, -long - 0.7), axis='Z', segments=28, parent=fall)
        kh.bars('Bucket bail', [((0.5 * math.cos(b), 0.5 * math.sin(b), -long - 0.72), (0, 0, -long)) for b in (0, math.tau / 3, 2 * math.tau / 3)], 0.03, p.steel, fall)
        kit.lathe('Bucket load', [(-0.2, 0.46), (-0.18, 0.44)], p.hot if i == 1 else p.coal, at=(0, 0, -long - 0.7), axis='Z', segments=24, parent=fall)


def stream(p, hull):
    """The tap: a spout high on the face, a fall of slag, and the basin it runs into."""
    x = X - 3.3
    kit.prism('Spout', [(x + 0.5, 5.9), (x - 1.3, 5.35), (x - 1.42, 5.55), (x - 1.35, 5.85), (x + 0.5, 6.5)], 1.15, p.steel, bevel=0.05, parent=hull)
    kit.box('Spout slag', (1.55, 0.7, 0.05), (x - 0.62, 0, 6.03), p.hot, bevel=0, rot=(0, -17.5, 0), parent=hull)
    for s in (-1, 1):
        kh.bars('Spout brace', [((x - 1.0, s * 0.5, 5.4), (X - 4.3, s * 0.9, 3.7))], 0.09, p.steel, hull, sides=4)
    fall = [(x - 1.4, 0, 5.72, 0.3), (x - 1.72, 0, 5.3, 0.27), (x - 1.86, 0, 4.0, 0.22), (x - 1.9, 0, 2.4, 0.2), (x - 1.92, 0, 0.8, 0.3)]
    kit.tube('Slag fall', fall, p.hot, around=16, steps=6, lumps=0.25, parent=hull)
    basin = (x - 1.92, 0, 0)
    kit.lathe('Basin', [(0.3, 1.25), (0.4, 1.3), (1.0, 1.32), (1.05, 1.42), (1.2, 1.42), (1.2, 1.12), (0.7, 1.05)], p.stone, at=basin, axis='Z', segments=12, parent=hull)
    kit.lathe('Basin slag', [(0.96, 1.12), (0.98, 1.1)], p.hot, at=basin, axis='Z', segments=36, parent=hull)
    kit.lathe('Basin band', [(0.55, 1.28), (0.55, 1.39), (0.75, 1.39), (0.75, 1.28)], p.steel, at=basin, axis='Z', segments=36, parent=hull, ring=True)
    for s in (-1, 1):
        # Channels away to the moulds on either side.
        kit.box('Channel', (0.75, 2.6, 0.45), (x - 2.0, s * 2.55, 0.62), p.stone, bevel=0.05, parent=hull)
        kit.box('Channel slag', (0.4, 2.55, 0.04), (x - 2.0, s * 2.45, 0.85), p.hot, bevel=0, parent=hull)
        kh.tub('Mould', (x - 2.65, x - 1.35, s * 4.6 - 0.75, s * 4.6 + 0.75), (x - 2.7, x - 1.3, s * 4.6 - 0.8, s * 4.6 + 0.8), 0.28, 0.82, 0.15, p.burnt, hull)
        kit.box('Mould slag', (1.05, 1.2, 0.04), (x - 2.0, s * 4.6, 0.68), p.molten, bevel=0, parent=hull)
        kit.box('Yard lamp post', (0.14, 0.14, 2.4), (x - 2.95, s * 1.75, 1.5), p.steel, bevel=0.02, parent=hull)
        kit.box('Yard lamp', (0.3, 0.3, 0.4), (x - 2.95, s * 1.75, 2.85), p.lamp, bevel=0.06, parent=hull)
        kit.box('Yard lamp hood', (0.48, 0.48, 0.1), (x - 2.95, s * 1.75, 3.1), p.team, bevel=0.03, parent=hull)


def works(p, hull):
    # Blast mains climb the back, and a hanging banner faces the yard on each side of the spout.
    for a, r, paint in ((2.62, 0.24, p.plate), (-0.95, 0.3, p.burnt), (0.95, 0.24, p.plate)):
        zs = (3.7, 5.5, 8.5, 11.5)
        kh.main('Blast main', [around(a, radius(z) + 0.62, z) for z in zs] + [around(a, radius(12.2) - 0.1, 12.2)], r, paint, p.steel, hull, collars=(0, 1, 2, 3))
    for d in (152, 208):
        a = math.radians(d)
        c, s = math.cos(a), math.sin(a)
        kh.panel('Banner plate', (1.0, 1.75), kh.facing(around(a, 3.42, 5.15), (c, s, 0.04)), p.team, p.steel, 0.08, 0.3, 0.045, parent=hull)
    for i, y in enumerate((-1.6, 1.6)):
        kh.stack('Side stack', (X + 3.7, y, 3.7), 7.4 - i * 1.1, 0.46, p.brick, p.steel, hull, p.fire, bands=3)
    kit.clutter('Keep plant', (X - 3.2, -3.9, 3.76), (X + 2.6, -3.75, 3.76), 5, p.plate, tall=(0.3, 0.8), seed=3, parent=hull)
    kit.clutter('Keep plant', (X - 3.2, 3.75, 3.76), (X + 2.6, 3.9, 3.76), 5, p.plate, tall=(0.3, 0.8), seed=8, parent=hull)
    kit.railing('Keep rail', [(X - 4.35, -3.2, 3.76), (X - 4.35, -1.0, 3.76)], p.steel, height=0.8, spacing=0.7, thick=0.03, parent=hull)
    kit.railing('Keep rail', [(X - 4.35, 1.0, 3.76), (X - 4.35, 3.2, 3.76)], p.steel, height=0.8, spacing=0.7, thick=0.03, parent=hull)


if __name__ == '__main__':
    kit.preview(build, 'great_furnace', building=True)
