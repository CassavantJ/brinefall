"""Bunkhouse, the Kharsa Foundries' barracks.

A long brick lodging where three shifts share the same beds. A steel mess door stands open under its
awning, stove pipes smoke along the ridge, and the washing never quite dries.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Vector

import kharsa as kh
import kit

FRONT, BACK = -0.55, 3.35  # The lodging's long walls.
EAVE, RIDGE = 4.35, 6.0


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    lines = [kit.part(f'Washing{i}', at, hull, kit.sway('Y', 7, 0.21 + 0.05 * i, i * 0.4)) for i, at in enumerate(((-1.75, 0, 2.62), (-2.75, 0, 2.42)))]
    vent = kit.part('Vent', ((FRONT + BACK) / 2, -0.2, RIDGE + 0.62), hull, kit.spin('Z', 0.45))
    kit.footing(2, p.stone, hull)
    walls(p, hull)
    roof(p, hull, vent)
    door(p, hull)
    washing(p, hull, lines)
    yard(p, hull)
    return [hull, *lines, vent]


def walls(p, hull):
    mid = (FRONT + BACK) / 2
    kit.box('Lodging', (BACK - FRONT, 7.0, EAVE - 0.2), (mid, 0, (EAVE + 0.2) / 2 + 0.05), p.brick, bevel=0.04, parent=hull)
    for s in (-1, 1):
        kit.prism('Gable', [(FRONT, EAVE - 0.1), (mid, RIDGE - 0.12), (BACK, EAVE - 0.1)], 0.34, p.brick, y=s * 3.33, bevel=0.02, parent=hull)
        kh.window('Gable window', (0.7, 0.8), kh.facing((mid, s * 3.51, EAVE + 0.45), (0, s, 0)), p.warm, p.steel, p.stone, 2, 2, hull)
        for x in (0.4, 2.4):
            for z in (1.5, 3.3):
                kh.window('End window', (0.7, 0.95), kh.facing((x, s * 3.51, z), (0, s, 0)), p.warm, p.steel, p.stone, 2, 3, hull)
    kit.box('Plinth', (BACK - FRONT + 0.2, 7.2, 0.55), (mid, 0, 0.5), p.stone, bevel=0.06, parent=hull)
    kit.box('String course', (BACK - FRONT + 0.16, 7.16, 0.2), (mid, 0, 2.42), p.stone, bevel=0.05, parent=hull)
    for y in (-3.45, -1.25, 1.25, 3.45):
        kit.box('Pilaster', (0.28, 0.42, 3.9), (FRONT - 0.06, y, 2.3), p.brick, bevel=0.03, parent=hull)
        kit.lathe('Tie plate', [(-0.06, 0.05), (-0.05, 0.16), (0, 0.2)], p.steel, at=(FRONT - 0.2, y, 2.42), segments=20, parent=hull)
    # Two rows of small windows, a bunk behind each, and one shutter closed for the night shift.
    dark = {(-2.75, 3.35), (2.0, 1.55)}
    for y in (-2.75, -1.95, -0.62, 0.0, 0.62, 1.95, 2.75):
        for z in (1.55, 3.35):
            if abs(y) < 1 and z < 2:
                continue
            frame = kh.facing((FRONT - 0.005, y, z), (-1, 0, 0))
            if (y, z) in dark or (y == 1.95 and z < 2):
                kh.panel('Shutter', (0.55, 0.95), frame, p.steel, p.steel, 0.06, 0.24, 0.024, parent=hull)
            else:
                kh.window('Window', (0.5, 0.9), frame, p.warm, p.steel, p.stone, 2, 3, hull)


def roof(p, hull, vent):
    mid = (FRONT + BACK) / 2
    over = 0.35
    run = (BACK - FRONT) / 2 + over
    drop = run * (RIDGE - EAVE) / ((BACK - FRONT) / 2)
    wide = 7.36 / 4
    for i in range(4):
        for s in (-1, 1):
            kh.roofing('Roof', (mid, -3.68 + i * wide, RIDGE + 0.1), (0, wide - 0.03, 0), (s * run, 0, -drop), p.team if (i, s) in ((3, -1), (0, 1)) else p.rust, pitch=0.31, rib=0.06, parent=hull)
    kit.box('Ridge cap', (0.42, 7.5, 0.1), (mid, 0, RIDGE + 0.14), p.steel, bevel=0.03, parent=hull)
    kit.pipe('Gutter', [(FRONT - over - 0.06, -3.7, EAVE - 0.24), (FRONT - over - 0.06, 3.7, EAVE - 0.24)], 0.08, p.steel, parent=hull, smooth=False)
    kit.pipe('Downpipe', [(FRONT - over - 0.06, 3.55, EAVE - 0.24), (FRONT - 0.12, 3.62, EAVE - 0.6), (FRONT - 0.12, 3.62, 0.4)], 0.06, p.steel, parent=hull, smooth=False)
    # Lit dormers on the front slope.
    slope = (RIDGE - EAVE) / ((BACK - FRONT) / 2)
    for y in (-1.15, 1.15):
        x = FRONT + 0.45
        z = EAVE + 0.45 * slope
        kit.box('Dormer', (1.0, 0.95, 0.85), (x + 0.42, y, z + 0.4), p.plate, bevel=0.03, parent=hull)
        kh.window('Dormer light', (0.6, 0.5), kh.facing((x - 0.085, y, z + 0.45), (-1, 0, 0)), p.warm, p.steel, None, 2, 2, hull)
        for s in (-1, 1):
            kit.box('Dormer roof', (1.25, 0.72, 0.06), (x + 0.36, y + s * 0.29, z + 0.96), p.steel, bevel=0.015, rot=(-s * 28, 0, 0), parent=hull)
    # Stove pipes with cowls, stayed against the wind. No two are the same height.
    for y, x, tall in ((-3.0, 0.75, 2.1), (-0.95, 2.35, 1.5), (0.75, 2.3, 1.9), (3.05, 0.6, 1.6), (2.4, 2.6, 1.35)):
        z = RIDGE - abs(x - mid) * slope - 0.1
        kit.lathe('Stove pipe', [(0, 0.24), (0.14, 0.24), (0.16, 0.14), (tall, 0.14)], p.burnt, at=(x, y, z), axis='Z', segments=20, parent=hull)
        kit.lathe('Cowl', [(0, 0.14), (0.06, 0.24), (0.1, 0.26), (0.3, 0.07)], p.steel, at=(x, y, z + tall + 0.1), axis='Z', segments=20, parent=hull)
        kh.bars('Cowl legs', [((x + 0.12 * c, y + 0.12 * s, z + tall - 0.02), (x + 0.18 * c, y + 0.18 * s, z + tall + 0.18)) for c, s in ((1, 0), (-0.5, 0.86), (-0.5, -0.86))], 0.018, p.steel, hull)
        kh.bars('Pipe stays', [((x, y, z + tall * 0.7), (x, y + d, z + 0.12)) for d in (-0.7, 0.7)], 0.014, p.dark, hull)
    kit.lathe('Vent base', [(0, 0.4), (0.3, 0.3), (0.52, 0.3)], p.steel, at=(mid, -0.2, RIDGE + 0.1), axis='Z', segments=24, parent=hull)
    kit.lathe('Vent head', [(0, 0.3), (0.06, 0.38), (0.42, 0.38), (0.55, 0.22), (0.6, 0.05)], p.brass, axis='Z', segments=24, parent=vent)
    kh.boxes('Vent fins', [((0.09, 0.02, 0.34), (0.4 * math.cos(a), 0.4 * math.sin(a), 0.24), math.degrees(a) + 40) for a in (math.tau * i / 14 for i in range(14))], p.steel, parent=vent)


def door(p, hull):
    """The mess: a double steel door, one leaf open on the light, under a team-coloured awning."""
    x = FRONT - 0.02
    kit.box('Door light', (0.05, 1.5, 1.95), (x - 0.01, 0, 1.28), p.warm, bevel=0, parent=hull)
    kit.box('Door frame', (0.26, 0.2, 2.25), (x - 0.05, -0.86, 1.4), p.steel, bevel=0.03, parent=hull)
    kit.box('Door frame', (0.26, 0.2, 2.25), (x - 0.05, 0.86, 1.4), p.steel, bevel=0.03, parent=hull)
    kit.box('Door head', (0.3, 2.0, 0.26), (x - 0.06, 0, 2.42), p.steel, bevel=0.03, parent=hull)
    kh.panel('Shut leaf', (0.74, 1.95), kh.facing((x - 0.05, -0.38, 1.28), (-1, 0, 0)), p.team, p.steel, 0.07, 0.27, 0.03, parent=hull)
    kh.panel('Open leaf', (0.74, 1.95), kh.facing((x - 0.42, 0.8, 1.28), (0, -1, 0)), p.team, p.steel, 0.07, 0.27, 0.03, parent=hull)
    for i in range(3):
        kit.box('Step', (0.34, 2.1 + 0.2 * i, 0.14), (x - 0.35 - 0.3 * i, 0, 0.5 - i * 0.1), p.stone, bevel=0.025, parent=hull)
    kh.roofing('Awning', (x - 0.05, -1.3, 2.95), (0, 2.6, 0), (-1.25, 0, -0.34), p.team, pitch=0.26, rib=0.05, parent=hull)
    for y in (-1.2, 1.2):
        kh.bars('Awning post', [((x - 1.2, y, 0.3), (x - 1.2, y, 2.6)), ((x - 0.1, y, 2.05), (x - 0.95, y, 2.66))], 0.05, p.steel, hull, sides=4)
    kit.lathe('Mess bell', [(-0.24, 0.17), (-0.2, 0.15), (-0.05, 0.1), (0, 0.04)], p.brass, at=(x - 1.2, -1.02, 2.5), axis='Z', segments=22, parent=hull)
    kit.box('Door lamp', (0.16, 0.2, 0.2), (x - 0.22, 0, 2.72), p.lamp, bevel=0.03, parent=hull)


def washing(p, hull, lines):
    """Blankets, shirts and overalls. Each line is its own part so that it can swing."""
    rng = random.Random(4)
    rags = [p.canvas, p.team, kit.natural('Sheet', '9a9284', '7a7164', scale=5, rough=0.95, bump=0.3, dust_amount=0.2), kit.natural('Blue cloth', '3c4651', '2a323a', scale=5, rough=0.95, bump=0.3, dust_amount=0.2)]
    for i, (pivot, span) in enumerate(zip(lines, ((-3.45, -1.45), (-3.45, -1.45)))):
        top = pivot.location.z
        for y in span:
            kit.box('Line post', (0.09, 0.09, top - 0.2), (pivot.location.x, y, (top + 0.3) / 2), p.timber, bevel=0.015, parent=hull)
            kit.box('Line arm', (0.55, 0.07, 0.07), (pivot.location.x, y, top + 0.02), p.timber, bevel=0.012, parent=hull)
        rope = kh.sag((0, span[0], 0), (0, span[1], 0), 0.08, 9)
        kit.pipe('Line', rope, 0.012, p.dark, parent=pivot, smooth=False)
        y = span[0] + 0.14
        for k in range(4):
            wide, long = rng.uniform(0.34, 0.48), rng.uniform(0.6, 1.05)
            if y + wide > span[1] - 0.05:
                break
            cloth(pivot, y, wide, long, rags[(k + 2 * i + 1) % 4], shirt=(k + i) % 3 == 1)
            y += wide + 0.07


def cloth(pivot, y, wide, long, material, shirt):
    bm = bmesh.new()
    rows, columns = 7, 6
    grid = []
    for i in range(rows):
        v = i / (rows - 1)
        half = wide / 2 * (1.0 if not shirt else 1.25 if v < 0.3 else 0.78)
        grid.append([bm.verts.new((0.05 * math.sin(6 * u + y * 3) * v + 0.06 * v, y + wide / 2 + (2 * u - 1) * half, -0.05 - long * v + 0.03 * math.sin(9 * u) * v)) for u in (j / (columns - 1) for j in range(columns))])
    front = [[bm.verts.new(q.co + Vector((-0.025, 0, 0))) for q in line] for line in grid]
    for sheet in (grid, front):
        for i in range(rows - 1):
            for j in range(columns - 1):
                bm.faces.new((sheet[i][j], sheet[i + 1][j], sheet[i + 1][j + 1], sheet[i][j + 1]))
    edge = [(i, 0) for i in range(rows)] + [(rows - 1, j) for j in range(1, columns)] + [(i, columns - 1) for i in range(rows - 2, -1, -1)] + [(0, j) for j in range(columns - 2, 0, -1)]
    for (a, b), (c, d) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((grid[a][b], grid[c][d], front[c][d], front[a][b]))
    kit._object('Washing', bm, material, pivot)


def yard(p, hull):
    # A water tank on legs at one side, a table for those off shift, coal and crates.
    x, y = -2.35, 2.55
    kit.lathe('Water tank', [(0, 0.78), (0.05, 0.85), (1.25, 0.85), (1.3, 0.9), (1.36, 0.9), (1.62, 0.3), (1.66, 0.08)], p.plate, at=(x, y, 1.95), axis='Z', segments=38, parent=hull)
    for h, paint in ((0.2, p.steel), (0.62, p.team), (1.05, p.steel)):
        kit.lathe('Tank hoop', [(h, 0.84), (h, 0.9), (h + 0.12, 0.9), (h + 0.12, 0.84)], paint, at=(x, y, 1.95), axis='Z', segments=38, parent=hull, ring=True)
    legs = [(x + a * 0.58, y + b * 0.58) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    kh.bars('Tank legs', [((a, b, 0.25), (a, b, 1.98)) for a, b in legs], 0.09, p.steel, hull, sides=4)
    kh.bars('Tank braces', [((*legs[i], 0.4), (*legs[(i + 1) % 4], 1.8)) for i in range(4)] + [((*legs[(i + 1) % 4], 0.4), (*legs[i], 1.8)) for i in range(4)], 0.035, p.steel, hull, sides=4)
    kh.main('Tank feed', [(x + 0.8, y, 2.3), (x + 1.3, y + 0.1, 2.35), (FRONT - 0.05, y + 0.1, 2.75)], 0.08, p.brass, p.steel, hull)
    kit.box('Table', (0.7, 1.5, 0.07), (-3.0, 0.35, 0.98), p.timber, bevel=0.015, parent=hull)
    kh.boxes('Table legs', [((0.08, 0.08, 0.7), (-3.0 + a, 0.35 + b, 0.63)) for a in (-0.27, 0.27) for b in (-0.62, 0.62)] + [((0.24, 1.5, 0.06), (-3.0 + a, 0.35, 0.72)) for a in (-0.6, 0.6)] + [((0.2, 0.07, 0.42), (-3.0 + a, 0.35 + b, 0.5)) for a in (-0.6, 0.6) for b in (-0.6, 0.6)], p.timber, bevel=0.01, parent=hull)
    for a, b in ((-0.1, 0.0), (0.15, 0.4), (0.1, -0.5)):
        kit.lathe('Tin mug', [(0, 0.05), (0.11, 0.05)], p.steel, at=(-3.0 + a, 0.35 + b, 1.015), axis='Z', segments=12, parent=hull)
    for i, (a, b, turn) in enumerate(((-3.35, -0.95, 12), (-3.3, 3.45, -8), (-1.0, 3.25, 5))):
        kit.box('Crate', (0.5, 0.5, 0.46), (a, min(b, 3.4), 0.53), p.timber, bevel=0.02, rot=(0, 0, turn), parent=hull)
        kh.boxes('Crate slats', [((0.53, 0.53, 0.06), (0, 0, z)) for z in (-0.17, 0.17)], p.steel, kh.facing((a, min(b, 3.4), 0.53), (0, 0, 1), (math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0)), 0.01, hull)


if __name__ == '__main__':
    kit.preview(build, 'bunkhouse', building=True)
