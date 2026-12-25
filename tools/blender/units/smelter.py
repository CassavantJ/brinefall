"""Smelter, the Kharsa Foundries' refinery.

A blast furnace with everything it eats and everything it leaves: a tipping bay of halcite for the
haulers, a skip that climbs the incline to the throat, stoves for the blast, and a river of slag.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit

AT = (1.6, 1.5)  # Middle of the furnace.


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    # The skip rides the incline: one part slides along X, and its child up Z in time with it.
    wheels = kit.part('SkipWheels', (-2.0, AT[1], 5.05), hull, kit.bob(1.75, 0.07, axis='X'))
    skip = kit.part('Skip', (0, 0, 0), wheels, kit.bob(2.73, 0.07))
    kit.footing(3, p.stone, hull)
    furnace(p, hull)
    incline(p, hull, wheels, skip)
    bay(p, hull)
    pour(p, hull)
    stoves(p, hull)
    return hull, wheels, skip


def furnace(p, hull):
    x, y = AT
    at = (x, y, 0)
    kit.box('Cast house', (5.0, 5.0, 1.0), (x, y, 0.75), p.brick, bevel=0.05, parent=hull)
    kit.box('Cast floor', (5.25, 5.25, 0.18), (x, y, 1.3), p.stone, bevel=0.05, parent=hull)
    kit.lathe('Shell', [(1.3, 1.75), (2.6, 1.85), (3.6, 2.2), (4.6, 2.15), (8.4, 1.3), (8.5, 1.55), (8.95, 1.6), (9.0, 1.2), (8.2, 1.05)], p.burnt, at=at, axis='Z', segments=56, parent=hull)
    kit.lathe('Throat', [(8.55, 1.18), (8.6, 1.16)], p.hot, at=at, axis='Z', segments=40, parent=hull)
    for h, r in ((1.9, 1.83), (3.5, 2.19), (4.6, 2.17), (5.7, 1.93), (6.8, 1.69), (7.8, 1.46)):
        kit.lathe('Hoop', [(h, r - 0.08), (h, r + 0.08), (h + 0.22, r + 0.06), (h + 0.22, r - 0.12)], p.team if h == 4.6 else p.steel, at=at, axis='Z', segments=52, parent=hull, ring=True)
        kh.rivets('Hoop rivets', kh.ring_spots((x, y, h + 0.11), r + 0.065, 26), p.steel, 0.042, parent=hull)
    kh.bars('Shell seams', [((x + 2.12 * math.cos(a), y + 2.12 * math.sin(a), 4.7), (x + 1.31 * math.cos(a), y + 1.31 * math.sin(a), 8.4)) for a in (math.tau * i / 9 for i in range(9))], 0.055, p.steel, hull, sides=4)
    # The bustle main and its tuyeres, with fire at each peephole.
    ring = [(x + 2.75 * math.cos(math.tau * i / 30), y + 2.75 * math.sin(math.tau * i / 30), 3.15) for i in range(31)]
    kit.pipe('Bustle main', ring, 0.26, p.steel, parent=hull, smooth=False)
    for i in range(10):
        a = math.tau * (i + 0.5) / 10
        c, s = math.cos(a), math.sin(a)
        kh.main('Tuyere', [(x + 2.72 * c, y + 2.72 * s, 3.0), (x + 2.55 * c, y + 2.55 * s, 2.45), (x + 1.8 * c, y + 1.8 * s, 2.25)], 0.11, p.burnt, p.brass, hull, collars=(1,))
        kit.box('Peephole', (0.12, 0.26, 0.26), (x + 1.88 * c, y + 1.88 * s, 1.78), p.fire, bevel=0.02, rot=(0, 0, math.degrees(a)), parent=hull)
        if i % 2:
            kit.lathe('Column', [(1.35, 0.2), (1.5, 0.14), (4.5, 0.14), (4.6, 0.22)], p.dark, at=(x + 2.32 * c, y + 2.32 * s, 0), axis='Z', segments=16, parent=hull)
    # Two walkways, the upper one for the charging crew.
    for h, inner, outer in ((5.0, 1.95, 2.75), (8.05, 1.35, 2.35)):
        kit.lathe('Gallery', [(h, inner), (h, outer), (h + 0.09, outer), (h + 0.09, inner)], p.dark, at=at, axis='Z', segments=40, parent=hull, ring=True)
        rail = [(x + (outer - 0.07) * math.cos(math.tau * i / 22), y + (outer - 0.07) * math.sin(math.tau * i / 22), h + 0.09) for i in range(23)]
        kit.railing('Gallery rail', rail, p.steel, height=0.8, spacing=0.8, thick=0.028, parent=hull)
        kh.bars('Gallery brackets', [((x + (inner - 0.05) * math.cos(a), y + (inner - 0.05) * math.sin(a), h - 0.65), (x + (outer - 0.1) * math.cos(a), y + (outer - 0.1) * math.sin(a), h)) for a in (math.tau * i / 12 for i in range(12))], 0.05, p.steel, hull, sides=4)
    kh.ladder('Shell ladder', (x - 0.3, y - 2.62, 5.1), (x - 0.3, y - 1.75, 8.6), p.steel, (1, 0, 0), 0.42, hull)
    # The downcomer that takes the furnace's breath to the stoves.
    kh.main('Downcomer', [(x + 0.75, y - 0.9, 9.0), (x + 1.2, y - 1.6, 10.2), (x + 1.9, y - 2.9, 9.4), (x + 2.2, y - 3.6, 7.4)], 0.36, p.plate, p.steel, hull, collars=(0, 1, 2, -1))


def incline(p, hull, wheels, skip):
    foot, head = (-4.35, AT[1], 0.7), (1.25, AT[1], 9.45)
    kh.truss('Incline', (foot[0], AT[1], foot[2] - 0.2), (head[0], AT[1], head[2] - 0.2), 1.35, 0.5, p.steel, 11, 0.075, parent=hull)
    for s in (-1, 1):
        kh.bars('Skip rail', [((foot[0] - 0.2, AT[1] + s * 0.5, foot[2] + 0.1), (head[0], AT[1] + s * 0.5, head[2] + 0.12))], 0.055, p.brass, hull, sides=4)
        kh.bars('Incline leg', [((-1.35, AT[1] + s * 0.62, 5.0), (-1.7, AT[1] + s * 1.0, 0.3)), ((-0.2, AT[1] + s * 0.62, 6.9), (-1.35, AT[1] + s * 0.62, 5.0))], 0.085, p.steel, hull, sides=4)
        kit.prism('Head frame', [(0.55, 8.6), (0.95, 10.75), (1.35, 10.75), (2.1, 8.6), (1.8, 8.6), (1.2, 10.2), (0.85, 8.6)], 0.14, p.steel, y=AT[1] + s * 0.82, bevel=0.02, parent=hull)
    kit.lathe('Head sheave', [(-0.1, 0.48), (-0.03, 0.4), (0.03, 0.4), (0.1, 0.48)], p.team, at=(1.12, AT[1], 10.6), axis='Y', segments=30, parent=hull)
    kh.bars('Sheave pin', [((1.12, AT[1] - 0.95, 10.6), (1.12, AT[1] + 0.95, 10.6))], 0.07, p.steel, hull, sides=10)
    kh.bars('Hoist rope', [((-4.2, AT[1], 1.35), (0.72, AT[1], 10.85)), ((1.4, AT[1], 10.95), (3.6, 4.6, 2.5))], 0.03, p.dark, hull)
    # The winding house behind, on the left.
    kit.box('Winding house', (1.9, 1.5, 1.9), (4.55, 4.75, 1.25), p.brick, bevel=0.04, parent=hull)
    kit.prism('Winding roof', [(3.45, 2.2), (4.55, 2.95), (5.65, 2.2)], 1.75, p.team, y=4.75, bevel=0.03, parent=hull)
    kh.window('Winding window', (0.7, 0.7), kh.facing((3.59, 4.75, 1.35), (-1, 0, 0)), p.warm, p.steel, p.stone, 2, 2, hull)
    # The skip itself, tipped to ride level on the slope.
    slope = math.degrees(math.atan2(head[2] - foot[2], head[0] - foot[0]))
    kh.bars('Skip axles', [((x, -0.62, z), (x, 0.62, z)) for x, z in ((-0.3, -0.3), (0.12, 0.38))], 0.06, p.dark, wheels, sides=10)
    pieces = [
        kh.tub('Skip body', (-0.62, 0.42, -0.46, 0.46), (-0.72, 0.62, -0.56, 0.56), 0.12, 0.85, 0.06, p.team, skip),
        kh.crystals('Skip load', (-0.66, -0.5), (0.56, 0.5), 0.7, 0.25, 26, p.halcite, skip, seed=6, size=(0.12, 0.24)),
        kh.boxes('Skip bands', [((0.07, 1.12, 0.6), (x, 0, 0.45)) for x in (-0.45, 0.3)], p.steel, bevel=0.012, parent=skip),
    ]
    for o in skip.children:
        o.rotation_euler.y = -math.radians(slope - 38)


def bay(p, hull):
    """Where the haulers tip: a grated pit of halcite between striped kerbs, facing the yard."""
    y0, y1 = -5.3, -0.75
    mid = (y0 + y1) / 2
    kh.tub('Pit', (-4.75, -2.05, y0 + 0.5, y1 - 0.5), (-4.95, -1.85, y0 + 0.3, y1 - 0.3), 0.28, 1.05, 0.14, p.stone, hull)
    kh.crystals('Pit load', (-4.8, y0 + 0.45), (-2.0, y1 - 0.45), 0.72, 0.62, 170, p.halcite, hull, seed=4, size=(0.16, 0.42))
    kh.bars('Grizzly bars', [((-4.9, y, 1.08), (-1.9, y, 1.08)) for y in (y0 + 0.9, y0 + 1.6, y0 + 2.95, y0 + 3.65)], 0.045, p.steel, hull, sides=4)
    for y in (y0 + 0.12, y1 - 0.12):
        kit.box('Bay wall', (3.7, 0.3, 1.1), (-3.65, y, 0.85), p.brick, bevel=0.04, parent=hull)
        kit.box('Bay cap', (3.8, 0.4, 0.14), (-3.65, y, 1.46), p.team, bevel=0.03, parent=hull)
        kh.boxes('Cap marks', [((0.26, 0.42, 0.02), (-5.2 + i * 0.62, y, 1.535), 28) for i in range(6)], p.dark, parent=hull)
        kit.box('Bay post', (0.22, 0.22, 2.5), (-5.42, y, 1.5), p.steel, bevel=0.03, parent=hull)
        kit.box('Bay lamp', (0.3, 0.3, 0.32), (-5.42, y, 2.9), p.lamp, bevel=0.05, parent=hull)
        kit.box('Bay lamp hood', (0.46, 0.46, 0.1), (-5.42, y, 3.12), p.steel, bevel=0.03, parent=hull)
    kit.prism('Tipping ramp', [(-5.7, 0.26), (-5.05, 0.75), (-4.95, 0.75), (-4.95, 0.26)], y1 - y0 - 0.5, p.dark, y=mid, bevel=0.02, parent=hull)
    kh.boxes('Ramp cleats', [((0.06, y1 - y0 - 0.7, 0.05), (-5.55 + i * 0.16, mid, 0.42 + i * 0.12)) for i in range(4)], p.steel, parent=hull)
    # A belt from the pit to the foot of the skip.
    kit.box('Belt', (0.8, 3.0, 0.1), (-4.2, 0.35, 1.05), p.dark, bevel=0.03, rot=(-8, 0, 0), parent=hull)
    for s in (-1, 1):
        kit.box('Belt side', (0.07, 3.1, 0.24), (-4.2 + s * 0.42, 0.35, 1.08), p.steel, bevel=0.015, rot=(-8, 0, 0), parent=hull)
    kh.crystals('Belt load', (-4.5, -1.0), (-3.9, 1.5), 1.08, 0.12, 26, p.halcite, hull, seed=9, size=(0.1, 0.2))


def pour(p, hull):
    """Slag runs from the taphole down a brick channel into a ladle on rails."""
    x, y = AT
    run = [(0.35, 0.2, 1.52), (-0.3, -0.9, 1.45), (-0.55, -2.1, 1.38), (0.1, -3.0, 1.32), (1.0, -3.35, 1.28)]
    kit.box('Taphole', (0.9, 0.7, 0.8), (0.5, 0.35, 1.75), p.steel, bevel=0.06, rot=(0, 0, 45), parent=hull)
    path = kit.curve(run, 7)
    kh.boxes('Channel', [((0.42, 0.95, 0.42), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - 0.2), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))) for a, b in zip(path, path[1:])], p.stone, bevel=0.03, parent=hull)
    kh.boxes('Slag run', [((0.44, 0.5, 0.05), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + 0.02), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))) for a, b in zip(path, path[1:])], p.hot, parent=hull)
    kh.boxes('Channel piers', [((0.5, 0.5, 0.9), (q[0], q[1], 0.7)) for q in run[1:]], p.brick, bevel=0.03, parent=hull)
    # The ladle on its bogie.
    lx, ly = 1.9, -4.0
    kit.lathe('Ladle', [(0.75, 0.55), (0.85, 0.75), (1.85, 0.98), (1.88, 1.1), (2.02, 1.1), (2.03, 0.96), (1.75, 0.9), (1.0, 0.65)], p.burnt, at=(lx, ly, 0), axis='Z', segments=42, parent=hull)
    kit.lathe('Ladle slag', [(1.82, 0.92), (1.84, 0.9)], p.hot, at=(lx, ly, 0), axis='Z', segments=36, parent=hull)
    for h, r in ((1.12, 0.83), (1.5, 0.92)):
        kit.lathe('Ladle band', [(h, r - 0.05), (h, r + 0.05), (h + 0.12, r + 0.07), (h + 0.12, r - 0.03)], p.steel, at=(lx, ly, 0), axis='Z', segments=42, parent=hull, ring=True)
    for s in (-1, 1):
        kit.prism('Ladle stand', [(lx - 0.75, 0.62), (lx - 0.2, 1.62), (lx + 0.2, 1.62), (lx + 0.75, 0.62)], 0.16, p.team, y=ly + s * 1.12, bevel=0.03, parent=hull)
        kh.bars('Ladle rail', [((-1.0, ly + s * 0.72, 0.36), (5.4, ly + s * 0.72, 0.36))], 0.06, p.steel, hull, sides=4)
        for dx in (-0.55, 0.55):
            kit.lathe('Bogie wheel', [(-0.08, 0.16), (-0.06, 0.22), (0.06, 0.22), (0.08, 0.16)], p.dark, at=(lx + dx, ly + s * 0.72, 0.6), axis='Y', segments=20, parent=hull)
    kit.box('Bogie', (2.0, 2.0, 0.18), (lx, ly, 0.68), p.dark, bevel=0.03, parent=hull)
    kh.boxes('Sleepers', [((0.2, 2.1, 0.1), (-0.9 + i * 0.6, ly, 0.31)) for i in range(11)], p.timber, bevel=0.015, parent=hull)


def stoves(p, hull):
    for x, y in ((4.55, -2.1), (4.55, -0.25)):
        tall = 6.6
        kit.lathe('Stove', [(0.3, 0.92), (0.7, 0.92), (0.72, 0.82), (tall - 0.7, 0.82), (tall - 0.3, 0.66), (tall, 0.3), (tall + 0.05, 0.1)], p.plate, at=(x, y, 0), axis='Z', segments=36, parent=hull)
        for h in (1.8, 3.3, 4.8):
            kit.lathe('Stove hoop', [(h, 0.8), (h, 0.88), (h + 0.14, 0.88), (h + 0.14, 0.8)], p.steel, at=(x, y, 0), axis='Z', segments=36, parent=hull, ring=True)
        kit.lathe('Stove cap', [(tall - 0.78, 0.8), (tall - 0.78, 0.87), (tall - 0.4, 0.77), (tall - 0.4, 0.7)], p.team, at=(x, y, 0), axis='Z', segments=36, parent=hull, ring=True)
        kh.grille('Burner', (0.5, 0.45), kh.facing((x - 0.84, y, 1.2), (-1, 0, 0)), p.fire, p.dark, 5, 0.08, hull)
    kh.main('Hot blast', [(4.5, -0.25, 6.6), (4.5, -1.2, 7.35), (4.5, -2.1, 6.6)], 0.26, p.burnt, p.steel, hull)
    kh.main('Blast feed', [(4.0, -0.25, 2.6), (3.9, 0.3, 2.9), (3.95, 1.0, 3.15)], 0.24, p.burnt, p.steel, hull)
    kh.stack('Stack', (4.7, 2.6, 0.3), 10.6, 0.66, p.brick, p.team, hull, p.fire, bands=3, segments=36)
    kit.box('Stack foot', (1.7, 1.7, 1.2), (4.7, 2.6, 0.8), p.brick, bevel=0.05, parent=hull)
    kit.clutter('Yard stores', (3.2, -5.3, 0.3), (5.4, -5.0, 0.3), 4, p.plate, tall=(0.3, 0.7), seed=6, parent=hull)
    kit.clutter('Back stores', (-1.2, 4.9, 0.3), (2.9, 5.2, 0.3), 5, p.rust, tall=(0.3, 0.8), seed=2, parent=hull)
    kh.scrap('Slag tip', (-5.4, 3.2), (-2.6, 5.4), 0.28, 0.6, 12, p, hull, seed=9)


if __name__ == '__main__':
    kit.preview(build, 'smelter', building=True)
