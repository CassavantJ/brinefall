"""Listening Post, the Boreal Signal's headquarters.

A polar station: drum-shaped huts on stilts, joined by covered walks, crowded round the tower of one
huge steerable dish that never stops searching the horizon.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit


def hut(at, radius, tall, p, hull, seed, windows=8, floor=1.5, door=None, stripe=True):
    """A drum hut on stilts with a band of warm windows, a violet roof ring and snow on top."""
    x, y = at
    legs = 7
    for q in boreal.ring_points((x, y, 0), radius * 0.8, legs, start=seed * 0.3):
        boreal.rod('Stilt', (q[0], q[1], 0.2), (q[0], q[1], floor + 0.1), 0.13, p.plain, hull)
        kit.lathe('Stilt foot', [(0, 0.3), (0.12, 0.3), (0.2, 0.16)], p.grey, at=(q[0], q[1], 0.3), axis='Z', segments=10, parent=hull)
    ring = boreal.ring_points((x, y, 0), radius * 0.8, legs, start=seed * 0.3)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        boreal.rod('Brace', (a[0], a[1], 0.45), (b[0], b[1], floor), 0.045, p.steel, hull, 8)
    top = floor + tall
    kit.lathe('Hut', [(floor - 0.25, radius * 0.8), (floor, radius * 0.98), (floor + 0.1, radius), (top - 0.12, radius), (top, radius * 0.97), (top + 0.05, radius * 0.9)], p.black, at=(x, y, 0), axis='Z', segments=44, parent=hull)
    for z in (floor + 0.16, floor + tall * 0.36, floor + tall * 0.78):
        kit.lathe('Hut band', [(z, radius), (z, radius + 0.07), (z + 0.11, radius + 0.07), (z + 0.11, radius)], p.grey, at=(x, y, 0), axis='Z', segments=44, parent=hull, ring=True)
    # Upright panel ribs all round, and windows between them.
    ribs = 26
    for i in range(ribs):
        a = math.tau * i / ribs
        boreal.box('Rib', (0.09, 0.07, tall - 0.2), (x + (radius + 0.02) * math.cos(a), y + (radius + 0.02) * math.sin(a), floor + tall / 2), p.grey, bevel=0, rot=(0, 0, math.degrees(a)), parent=hull)
    for i in range(ribs):
        a = math.tau * (i + 0.5) / ribs
        if (i * 7 + seed) % 13 < windows:
            c, s = math.cos(a), math.sin(a)
            boreal.box('Window', (0.05, radius * 0.13, tall * 0.18), (x + (radius + 0.005) * c, y + (radius + 0.005) * s, floor + tall * 0.6), p.warm, bevel=0, rot=(0, 0, math.degrees(a)), parent=hull)
            boreal.box('Window hood', (0.16, radius * 0.19, 0.05), (x + (radius + 0.06) * c, y + (radius + 0.06) * s, floor + tall * 0.72), p.steel, bevel=0, rot=(0, 0, math.degrees(a)), parent=hull)
    rise = radius * 0.16
    dome = [(top + rise * (1 - (i / 6) ** 2), radius * 1.02 * i / 6 + 0.01) for i in range(7)]
    kit.lathe('Roof', dome + [(top - 0.08, radius * 1.04), (top - 0.1, radius * 0.9)], p.grey, at=(x, y, 0), axis='Z', segments=44, parent=hull)
    if stripe:
        inner, outer = 0.56, 0.9
        lift = lambda k: top + rise * (1 - k * k * 1.04)
        kit.lathe('Roof ring', [(lift(inner), radius * inner), (lift(inner) + 0.07, radius * inner), (lift(outer) + 0.07, radius * outer), (lift(outer), radius * outer)], p.team, at=(x, y, 0), axis='Z', segments=44, parent=hull, ring=True)
    boreal.snow('Roof snow', boreal.on_dome((x, y, top), radius * 1.03, rise, 1.0), p, hull, wrap=True, thick=0.22, cover=0.56, seed=seed, fade=(0, 0.12))
    boreal.icicles([(q[0], q[1], top - 0.08) for i, q in enumerate(boreal.ring_points((x, y, 0), radius * 1.03, 40)) if (i * 5 + seed) % 7 < 3], p, hull, size=(0.15, 0.55), seed=seed, thick=0.04)
    return top + rise


def walk(a, b, z, p, hull, wide=1.2):
    """A covered passage between huts, on its own legs."""
    ax, ay = a
    bx, by = b
    boreal.sweep('Passage', [(ax, ay, z), (bx, by, z)], wide, 1.5, p.black, hull, bevel=0.03, cut=0.5)
    n = max(2, round(math.dist(a, b) / 0.7))
    for i in range(n + 1):
        t = i / n
        q = (ax + (bx - ax) * t, ay + (by - ay) * t)
        d = ((bx - ax) / math.dist(a, b) * 0.06, (by - ay) / math.dist(a, b) * 0.06)
        boreal.sweep('Passage hoop', [(q[0] - d[0], q[1] - d[1], z), (q[0] + d[0], q[1] + d[1], z)], wide + 0.12, 1.62, p.grey, hull, bevel=0, cut=0.5)


def build():
    p = boreal.paints()
    hull = kit.part('Hull')
    kit.footing(4, p.concrete, hull)

    # The dish tower in the middle.
    head = (0.7, 0.0)
    kit.lathe('Tower base', [(0.2, 2.5), (0.9, 2.45), (1.1, 2.2), (1.2, 1.9)], p.concrete, at=(*head, 0), axis='Z', segments=8, parent=hull)
    kit.lathe('Tower', [(1.0, 1.75), (1.3, 1.6), (6.3, 1.12), (6.5, 1.4), (6.9, 1.5), (7.1, 1.5), (7.15, 1.3)], p.black, at=(*head, 0), axis='Z', segments=48, parent=hull)
    for i in range(8):
        a = math.tau * i / 8 + 0.2
        boreal.limb('Tower fin', (head[0] + 2.1 * math.cos(a), head[1] + 2.1 * math.sin(a), 1.0), (head[0] + 1.18 * math.cos(a), head[1] + 1.18 * math.sin(a), 6.4), [(0, 0.16, 0.5), (0.7, 0.14, 0.4), (1, 0.12, 0.3)], p.grey, hull, across=(-math.sin(a), math.cos(a), 0))
    for z, r in ((2.9, 1.52), (4.6, 1.36)):
        kit.lathe('Tower light', [(z, r - 0.1), (z, r + 0.02), (z + 0.09, r + 0.02), (z + 0.09, r - 0.1)], p.glow, at=(*head, 0), axis='Z', segments=48, parent=hull, ring=True)
    kit.lathe('Gallery', [(6.6, 1.4), (6.6, 2.1), (6.72, 2.1), (6.72, 1.4)], p.plain, at=(*head, 0), axis='Z', segments=40, parent=hull, ring=True)
    kit.railing('Gallery rail', boreal.ring_points((*head, 6.72), 2.04, 20) + boreal.ring_points((*head, 6.72), 2.04, 1), p.steel, height=0.8, spacing=0.7, parent=hull)
    boreal.ladder((head[0] - 1.85, 0.0, 1.0), (head[0] - 1.32, 0, 6.6), p, hull)

    # The great dish, tipped up and forever hunting.
    big = kit.part('Dish', (*head, 7.15), hull, kit.sway('Z', 38, 0.035))
    kit.lathe('Turntable', [(0, 1.3), (0.35, 1.3), (0.4, 1.15), (0.5, 1.15)], p.steel, axis='Z', segments=48, parent=big)
    for side in (-1, 1):
        boreal.limb('Yoke', (0.1, side * 1.15, 0.3), (0.0, side * 1.05, 2.7), [(0, 0.35, 1.7), (0.6, 0.3, 0.95), (1, 0.26, 0.7)], p.black, big, bevel=0.03)
        boreal.drum('Trunnion', (0, side * 1.05, 2.7), 0.48, 0.5, p, big)
        boreal.piston((0.85, side * 0.7, 0.4), (-0.55, side * 0.7, 2.2), 0.14, p, big)
        boreal.limb('Dish arm', (0.75, side * 0.95, 2.35), (-0.75, side * 0.95, 3.2), [(0, 0.2, 0.5), (0.5, 0.24, 0.6), (1, 0.2, 0.4)], p.grey, big)
    boreal.box('Machine house', (1.2, 1.5, 0.9), (0.7, 0, 0.95), p.team, bevel=0.06, parent=big)
    boreal.louvres((1.32, 0, 1.0), (0.6, 1.1), 6, p, big, rot=(0, 90, 0))
    boreal.box('Dish weight', (0.7, 1.5, 0.7), (1.15, 0, 2.15), p.plain, bevel=0.08, rot=(0, 30, 0), parent=big)
    boreal.dish('Great dish', 4.1, p, big, at=(-0.75, 0, 3.15), rot=(0, -38, 180), deep=0.24, ribs=20, legs=4)

    # Huts round it, each its own size, and the walks between.
    front = hut((-4.5, -4.0), 2.75, 2.7, p, hull, 1)
    hut((-4.6, 4.5), 2.3, 2.3, p, hull, 2)
    back = hut((4.6, 4.3), 2.75, 3.3, p, hull, 3)
    hut((4.7, -4.4), 2.4, 2.4, p, hull, 5)
    walk((-4.5, -1.6), (-4.6, 2.5), 2.5, p, hull)
    walk((-3.0, -2.6), (-0.6, -0.8), 2.5, p, hull)
    walk((2.0, 1.2), (3.1, 2.4), 2.5, p, hull)
    walk((4.7, -2.3), (4.7, 1.8), 2.5, p, hull)

    # The way in: a lit porch on the passage, with steps down to the snow.
    boreal.facet('Porch', [(-6.0, 0.95, 1.55, 3.75, 0.35), (-4.2, 0.95, 1.55, 3.75, 0.35)], p.black, hull, y=0.4)
    boreal.box('Door light', (0.05, 1.1, 1.55), (-6.0, 0.4, 2.45), p.warm, bevel=0, parent=hull)
    for y in (-0.16, 0.4, 0.96):
        boreal.box('Door frame', (0.14, 0.09, 1.65), (-6.03, y, 2.45), p.steel, bevel=0.02, parent=hull)
    boreal.box('Door head', (0.7, 2.1, 0.14), (-6.2, 0.4, 3.5), p.team, bevel=0.03, rot=(0, -8, 0), parent=hull)
    boreal.box('Landing', (1.1, 2.0, 0.12), (-6.5, 0.4, 1.55), p.plain, bevel=0.02, parent=hull)
    for i in range(6):
        boreal.box('Tread', (0.34, 1.7, 0.07), (-6.5, -0.85 - i * 0.3, 1.42 - i * 0.2), p.grey, bevel=0.01, rot=(0, 0, 90), parent=hull)
    kit.railing('Porch rail', [(-7.0, 1.4, 1.6), (-7.0, -0.6, 1.6), (-7.0, -2.4, 0.35)], p.steel, height=0.9, parent=hull)
    for y in (-0.4, 1.2):
        boreal.rod('Porch post', (-6.9, y, 0.2), (-6.9, y, 1.5), 0.08, p.plain, hull)
        boreal.lamp_post((-7.2, y * 1.9 - 0.4, 0.3), 2.6, p, hull, lean=(0.4, 0))

    # Masts, small dishes and a sweeping radar on the roofs.
    radar = kit.part('Radar', (4.6, 4.3, back + 1.5), hull, kit.spin('Z', 0.22))
    kit.lathe('Radar post', [(-1.7, 0.3), (-1.5, 0.18), (-0.1, 0.13), (0, 0.22)], p.grey, at=(4.6, 4.3, back + 1.5), axis='Z', segments=20, parent=hull)
    kit.lathe('Radar head', [(0, 0.24), (0.22, 0.24), (0.3, 0.1)], p.steel, axis='Z', segments=24, parent=radar)
    boreal.sweep('Radar sail', [(0.25 - 0.32 * (y / 1.6) ** 2, y, 0.62) for y in [-1.6 + i * 0.32 for i in range(11)]], 0.07, 0.8, p.team, radar)
    for y in (-1.0, 0, 1.0):
        boreal.rod('Radar stay', (-0.1, y * 0.2, 0.2), (0.12, y, 0.6), 0.035, p.steel, radar)
    boreal.dish('Roof dish', 0.85, p, hull, at=(-4.0, -4.4, front + 0.9), rot=(0, -28, 150), ribs=10)
    kit.lathe('Dish post', [(0, 0.3), (0.1, 0.13), (0.95, 0.1)], p.grey, at=(-4.0, -4.4, front - 0.1), axis='Z', segments=18, parent=hull)
    boreal.dish('Low dish', 0.7, p, hull, at=(4.6, -4.4, 5.1), rot=(0, -45, 205), ribs=10, rim=p.steel)
    kit.lathe('Dish post', [(0, 0.3), (0.1, 0.12), (0.8, 0.09)], p.grey, at=(4.6, -4.4, 4.3), axis='Z', segments=18, parent=hull)
    mast = (-5.0, 5.0)
    kit.lattice('Mast', (*mast, 3.9), (*mast, 11.5), 0.7, 0.24, p.plain, bays=11, thick=0.04, parent=hull)
    for z in (6.4, 8.2, 10.0):
        boreal.box('Crossbar', (0.06, 1.7 - (z - 6) * 0.2, 0.06), (*mast, z), p.steel, bevel=0.01, parent=hull)
        for s in (-1, 1):
            boreal.rod('Mast element', (mast[0] - 0.4, mast[1] + s * (0.8 - (z - 6) * 0.1), z), (mast[0] + 0.4, mast[1] + s * (0.8 - (z - 6) * 0.1), z), 0.025, p.steel, hull, 8)
    boreal.aerial((*mast, 11.5), 1.6, p, hull)
    boreal.wires((*mast, 9.6), [(-7.2, 7.2, 0.35), (-7.2, 2.6, 0.35), (-2.0, 7.2, 0.35)], p, hull, thick=0.02)
    kit.clutter('Stores', (-1.8, 5.2, 0.3), (1.8, 7.0, 0.3), 8, p.lagging, tall=(0.4, 1.0), seed=3, parent=hull)
    kit.clutter('Stores', (-1.6, -7.0, 0.3), (1.8, -5.0, 0.3), 9, p.grey, tall=(0.4, 1.1), seed=6, parent=hull)
    for i, (x, y, w, d, h) in enumerate(((-6.4, -6.5, 2.6, 2.0, 0.7), (6.6, 0.1, 1.9, 3.4, 0.9), (-2.4, 6.6, 3.2, 1.7, 0.7), (2.8, -6.7, 3.8, 1.6, 0.8), (6.6, 6.6, 2.0, 2.0, 0.8), (-1.9, -3.4, 2.4, 1.7, 0.5))):
        boreal.heap((x, y, 0.3), (w, d, h), p, hull, seed=i + 2)
    for i, (low, high) in enumerate((((-7.6, -7.6, 0.3), (-1.0, 7.6, 0.3)), ((-1.5, -7.6, 0.3), (7.6, -2.0, 0.3)), ((-1.0, 1.5, 0.3), (7.6, 7.6, 0.3)))):
        boreal.snow('Ground snow', boreal.on_flat(low, high), p, hull, across=36, along=36, thick=0.16, cover=0.42, seed=i + 4, fade=(0.06, 0.06))
    return hull, big, radar


if __name__ == '__main__':
    kit.preview(build, 'listening_post', building=True)
