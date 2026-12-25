"""Ice Mill, the Boreal Signal's refinery.

Harvesters tip their crystal into a pit at the front. A conveyor hauls it up to a pair of toothed drums
that crack it, and it falls down chutes into two open hoppers.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix

import boreal
import kit

LINE = -1.5  # Where the conveyor and the crusher stand across the yard.


def teeth(name, radius, wide, rows, around, size, material, parent):
    """Steel wedges standing out of a drum in staggered rows."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=size * 0.62, radius2=size * 0.14, depth=size)
    places = []
    for k in range(rows):
        y = wide * ((k + 0.5) / rows - 0.5)
        for i in range(around):
            a = math.tau * (i + 0.5 * (k % 2)) / around
            places.append(Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation((0, y, radius + size * 0.4)) @ Matrix.Rotation(0.35, 4, 'Y'))
    kit.stamp(name, bm, places, material, name, parent)


def hopper(x, y, p, hull, seed, radius=1.75):
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        c, s = math.cos(a), math.sin(a)
        boreal.limb('Hopper leg', (x + radius * 1.02 * c, y + radius * 1.02 * s, 0.3), (x + radius * 0.98 * c, y + radius * 0.98 * s, 3.1), [(0, 0.3, 0.36), (0.1, 0.2, 0.26), (1, 0.2, 0.26)], p.black, hull, across=(-s, c, 0))
        n = a + math.tau / 6
        boreal.rod('Hopper brace', (x + radius * c, y + radius * s, 0.5), (x + radius * math.cos(n), y + radius * math.sin(n), 2.1), 0.04, p.steel, hull, 8)
    kit.lathe('Hopper', [(0.9, 0.3), (1.0, 0.42), (2.3, radius), (3.7, radius), (3.7, radius - 0.12), (2.4, radius - 0.14), (2.38, 0.05)], p.grey, at=(x, y, 0), axis='Z', segments=52, parent=hull)
    kit.lathe('Hopper rim', [(3.5, radius - 0.02), (3.5, radius + 0.14), (3.78, radius + 0.14), (3.78, radius - 0.14)], p.team, at=(x, y, 0), axis='Z', segments=52, parent=hull, ring=True)
    for z in (2.35, 2.9):
        kit.lathe('Hopper band', [(z, radius - 0.01), (z, radius + 0.07), (z + 0.1, radius + 0.07), (z + 0.1, radius - 0.01)], p.steel, at=(x, y, 0), axis='Z', segments=52, parent=hull, ring=True)
    kit.lathe('Hopper gate', [(0.55, 0.26), (0.6, 0.38), (0.9, 0.38), (0.95, 0.3)], p.steel, at=(x, y, 0), axis='Z', segments=24, parent=hull)
    side = radius * 0.66
    boreal.crystals(f'Fill {seed}', (x - side, y - side, 3.25), (x + side, y + side, 3.25), 120, p, hull, size=(0.4, 0.95), seed=seed, heap=0.85)
    boreal.box('Level light', (0.05, 0.12, 0.9), (x - radius - 0.03, y, 3.0), p.glow, bevel=0.01, parent=hull)


def build():
    p = boreal.paints(patch=1.0)
    hull = kit.part('Hull')
    kit.footing(3, p.concrete, hull)
    big = kit.part('Crusher', (1.75, LINE, 6.35), hull, kit.spin('Y', 0.22))
    small = kit.part('Roller', (3.55, LINE, 6.2), hull, kit.spin('Y', -0.34))
    wheel = kit.part('Flywheel', (1.75, LINE - 2.15, 6.35), hull, kit.spin('Y', 0.22))

    # The pit: low armoured walls round a heap, open to the front.
    for y in (LINE - 1.75, LINE + 1.75):
        boreal.limb('Pit wall', (-5.45, y, 0.75), (-3.0, y, 0.95), [(0, 0.24, 0.7), (0.15, 0.3, 1.1), (1, 0.3, 1.5)], p.black, hull, bevel=0.03)
        boreal.limb('Pit cap', (-5.2, y, 1.32), (-3.0, y, 1.72), [(0, 0.3, 0.08), (0.06, 0.4, 0.1), (1, 0.4, 0.1)], p.team, hull)
        boreal.lamp_post((-5.3, y + math.copysign(0.45, y - LINE), 0.3), 2.7, p, hull, lean=(0.35, 0))
    boreal.box('Pit back', (0.3, 3.4, 1.3), (-2.95, LINE, 0.9), p.black, bevel=0.04, parent=hull)
    boreal.crystals('Pit load', (-5.1, LINE - 1.35, 0.35), (-3.3, LINE + 1.35, 0.35), 90, p, hull, size=(0.35, 0.8), seed=5, heap=0.6)

    # The conveyor, built flat and tipped up.
    foot, head = (-4.1, 0.75), (0.75, 6.9)
    long = math.dist(foot, head)
    slope = math.degrees(math.atan2(head[1] - foot[1], head[0] - foot[0]))
    line = boreal.mount('Conveyor', (foot[0], LINE, foot[1]), (0, -slope, 0), hull)
    boreal.box('Belt', (long, 1.15, 0.07), (long / 2, 0, 0), p.rubber, bevel=0.01, parent=line)
    for side in (-1, 1):
        boreal.box('Conveyor rail', (long, 0.12, 0.34), (long / 2, side * 0.68, 0.04), p.black, bevel=0.02, parent=line)
        boreal.box('Conveyor chord', (long * 0.94, 0.09, 0.09), (long / 2, side * 0.68, -0.72), p.grey, bevel=0.015, parent=line)
        boreal.box('Conveyor stripe', (long * 0.9, 0.14, 0.08), (long / 2, side * 0.68, 0.24), p.team, bevel=0.015, parent=line)
        n = 10
        for i in range(n):
            u, v = long * (0.03 + 0.94 * i / n), long * (0.03 + 0.94 * (i + 1) / n)
            boreal.rod('Conveyor lace', (u, side * 0.68, -0.1 if i % 2 else -0.7), (v, side * 0.68, -0.7 if i % 2 else -0.1), 0.028, p.steel, line, 8)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.07, radius2=0.07, depth=1.25, matrix=Matrix.Rotation(math.pi / 2, 4, 'X'))
    kit.stamp('Rollers', bm, [Matrix.Translation((0.2 + i * 0.42, 0, -0.1)) for i in range(int(long / 0.42))], p.steel, 'roller', line)
    boreal.crystals('Belt load', (0.4, -0.36, 0.08), (long - 0.3, 0.36, 0.08), 75, p, line, size=(0.2, 0.46), seed=9, heap=0.08)
    kit.railing('Conveyor walk', [(0.9, -1.25, -0.1), (long - 0.4, -1.25, -0.1)], p.steel, height=0.8, parent=line)
    boreal.box('Conveyor plank', (long - 1.2, 0.5, 0.05), (long / 2 + 0.2, -1.0, -0.12), p.plain, bevel=0.01, parent=line)
    for x, z in ((-2.0, 2.7), (-0.55, 4.5)):
        for side in (-1, 1):
            boreal.limb('Conveyor leg', (x, LINE + side * 1.05, 0.3), (x, LINE + side * 0.72, z), [(0, 0.28, 0.32), (0.06, 0.16, 0.2), (1, 0.16, 0.2)], p.black, hull)
        boreal.rod('Leg tie', (x, LINE - 0.98, 0.9), (x, LINE + 0.8, z - 0.5), 0.045, p.steel, hull)
        boreal.rod('Leg tie', (x, LINE + 0.98, 0.9), (x, LINE - 0.8, z - 0.5), 0.045, p.steel, hull)

    # The crusher: two toothed drums between heavy cheeks, open on top.
    kit.lathe('Drum', [(-1.3, 0.3), (-1.28, 1.05), (1.28, 1.05), (1.3, 0.3)], p.plain, axis='Y', segments=52, parent=big)
    teeth('Big teeth', 1.03, 2.5, 8, 14, 0.34, p.steel, big)
    kit.lathe('Drum', [(-1.3, 0.2), (-1.28, 0.62), (1.28, 0.62), (1.3, 0.2)], p.plain, axis='Y', segments=40, parent=small)
    teeth('Small teeth', 0.6, 2.5, 8, 9, 0.28, p.steel, small)
    for side in (-1, 1):
        y = LINE + side * 1.52
        kit.prism('Cheek', [(0.35, 4.6), (0.25, 6.4), (0.75, 7.3), (2.4, 7.55), (4.2, 7.1), (4.55, 6.3), (4.35, 4.6)], 0.26, p.black, y=y, bevel=0.05, parent=hull)
        kit.prism('Cheek plate', [(0.75, 6.75), (1.0, 7.12), (2.4, 7.32), (3.95, 6.95), (4.1, 6.6), (2.4, 6.95)], 0.1, p.team, y=LINE + side * 1.66, bevel=0.02, parent=hull)
        for x, z, r in ((1.75, 6.35, 0.5), (3.55, 6.2, 0.36)):
            boreal.drum('Bearing', (x, LINE + side * 1.72, z), r, 0.36, p, hull)
        for x in (0.6, 4.1):
            boreal.limb('Crusher leg', (x, y + side * 0.12, 0.3), (x, y, 4.8), [(0, 0.5, 0.56), (0.08, 0.34, 0.4), (0.9, 0.34, 0.4), (1, 0.4, 0.5)], p.black, hull, bevel=0.03)
        boreal.rod('Crusher brace', (0.6, y, 0.8), (4.1, y, 4.2), 0.06, p.grey, hull)
        boreal.rod('Crusher brace', (4.1, y, 0.8), (0.6, y, 4.2), 0.06, p.grey, hull)
        boreal.bolts('Cheek bolts', [(x, LINE + side * 1.66, 5.0) for x in (0.7, 1.4, 2.1, 2.8, 3.5, 4.1)], p.steel, radius=0.06, height=0.05, normal=(0, side, 0), parent=hull)
    boreal.box('Crusher back', (0.2, 2.9, 1.9), (4.4, LINE, 5.9), p.black, bevel=0.04, rot=(0, 5, 0), parent=hull)
    boreal.box('Crusher lip', (0.2, 2.9, 1.1), (0.32, LINE, 5.4), p.black, bevel=0.04, rot=(0, -4, 0), parent=hull)
    boreal.limb('Funnel', (2.35, LINE, 4.9), (2.35, LINE, 3.55), [(0, 2.8, 3.9), (0.25, 2.8, 3.9), (1, 1.2, 1.3)], p.grey, hull, bevel=0.03, cut=0.15)
    boreal.icicles([(0.5 + i * 0.4, LINE + s * 1.4, 4.62) for i in range(10) for s in (-1, 1) if (i + s) % 3], p, hull, size=(0.2, 0.6), seed=4, thick=0.045)
    kit.lathe('Wheel rim', [(-0.1, 0.86), (-0.12, 1.0), (0.12, 1.0), (0.1, 0.86)], p.steel, axis='Y', segments=44, parent=wheel, ring=True)
    kit.lathe('Wheel hub', [(-0.16, 0.12), (-0.14, 0.24), (0.3, 0.24), (0.32, 0.12)], p.black, axis='Y', segments=24, parent=wheel)
    for i in range(5):
        a = math.tau * i / 5
        boreal.limb('Wheel spoke', (0.18 * math.cos(a), 0, 0.18 * math.sin(a)), (0.9 * math.cos(a), 0, 0.9 * math.sin(a)), [(0, 0.12, 0.2), (1, 0.09, 0.13)], p.team if i == 0 else p.grey, wheel)

    # Chutes down to the hoppers.
    for x, y, z in ((-0.35, 1.6, 4.05), (2.9, 1.9, 4.05)):
        boreal.limb('Chute', (2.35, LINE + 0.1, 4.25), (x + (0.5 if x < 0 else 0), y, z), [(0, 0.95, 0.72), (0.9, 0.8, 0.5), (1, 0.9, 0.6)], p.black, hull, across=(1, 0, 0), bevel=0.03)
        boreal.limb('Chute cap', (2.35, LINE + 1.7, 4.62), (x + (0.5 if x < 0 else 0), y - 0.3, z + 0.3), [(0, 0.6, 0.06), (1, 0.6, 0.06)], p.team, hull, across=(1, 0, 0))
    hopper(-0.9, 3.35, p, hull, 1)
    hopper(3.4, 3.5, p, hull, 2)

    # The motor house and the operator's cabin on its stilts.
    boreal.facet('Motor house', [(0.6, 0.85, 0.3, 2.7, 0.25, 0.05), (3.9, 0.85, 0.3, 2.7, 0.25, 0.05)], p.black, hull, y=-4.7)
    boreal.snow('Motor house snow', boreal.on_flat((0.5, -5.5, 2.7), (4.0, -3.95, 2.7)), p, hull, across=34, along=16, thick=0.22, cover=0.6, seed=7, fade=(0.1, 0.1))
    boreal.box('Roof panel', (1.0, 1.35, 0.06), (3.2, -4.7, 2.72), p.team, bevel=0.02, parent=hull)
    boreal.louvres((0.57, -4.7, 1.6), (1.1, 1.1), 7, p, hull, rot=(0, -90, 0))
    for z in (1, -1):
        boreal.hose('Drive belt', [(1.75 + z * 0.98, LINE - 2.15, 6.35), (1.75 + z * 0.3, LINE - 2.15, 2.75)], 0.05, p.rubber, hull, smooth=False)
    boreal.box('Belt guard', (1.0, 0.5, 0.6), (1.75, LINE - 2.25, 2.85), p.grey, bevel=0.05, parent=hull)
    boreal.facet('Cabin', [(-3.2, 0.72, 2.55, 4.1, 0.2), (-1.5, 0.72, 2.55, 4.1, 0.2)], p.black, hull, y=-4.5)
    boreal.box('Cabin roof', (1.95, 1.65, 0.1), (-2.35, -4.5, 4.14), p.team, bevel=0.03, parent=hull)
    boreal.snow('Cabin snow', boreal.on_flat((-3.3, -5.3, 4.19), (-1.4, -3.7, 4.19)), p, hull, across=22, along=18, thick=0.17, cover=0.52, seed=12, fade=(0.1, 0.1))
    for y in (-4.85, -4.15):
        boreal.box('Cabin window', (0.04, 0.58, 0.6), (-3.22, y, 3.45), p.warm, bevel=0.01, parent=hull)
        boreal.box('Cabin bar', (0.07, 0.04, 0.62), (-3.23, y, 3.45), p.steel, bevel=0, parent=hull)
    boreal.box('Cabin side window', (1.0, 0.04, 0.5), (-2.35, -3.77, 3.45), p.warm, bevel=0.01, parent=hull)
    for x in (-3.0, -1.7):
        for y in (-5.05, -3.95):
            boreal.rod('Cabin stilt', (x, y, 0.3), (x, y, 2.6), 0.08, p.plain, hull)
    boreal.rod('Stilt brace', (-3.0, -5.05, 0.5), (-1.7, -5.05, 2.4), 0.04, p.steel, hull)
    boreal.rod('Stilt brace', (-3.0, -3.95, 2.4), (-1.7, -3.95, 0.5), 0.04, p.steel, hull)
    boreal.ladder((-3.55, -4.5, 0.3), (-3.28, -4.5, 2.7), p, hull)
    boreal.dish('Cabin dish', 0.45, p, hull, at=(-1.9, -4.9, 4.75), rot=(0, -32, 200), ribs=8)
    boreal.rod('Dish post', (-1.88, -4.9, 4.15), (-1.88, -4.9, 4.72), 0.04, p.grey, hull)
    boreal.aerial((-2.9, -4.1, 4.18), 1.8, p, hull)

    # Snow heaps and spill.
    for i, (x, y, w, d, h) in enumerate(((-4.4, 2.4, 2.4, 2.6, 1.0), (-3.4, 4.6, 3.2, 1.6, 0.8), (5.1, 0.6, 1.0, 2.6, 0.7), (-1.6, 0.6, 1.6, 1.3, 0.5), (5.0, -4.6, 1.0, 1.6, 0.6), (1.2, 5.3, 2.4, 0.7, 0.5), (-0.6, -5.2, 1.5, 0.9, 0.45))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 31)
    boreal.crystals('Spill', (-4.6, 0.6, 0.3), (-2.6, 1.4, 0.3), 22, p, hull, size=(0.2, 0.45), seed=15, heap=0.05)
    return hull, big, small, wheel


if __name__ == '__main__':
    kit.preview(build, 'ice_mill', building=True)
