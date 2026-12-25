"""Balloon Shed, the Kharsa Foundries' airfield.

A tall arched shed of ribs and sheet with a Bellows nosing out of it, a lattice mooring mast, and the
gas works that fill her: a rising gasholder and a round pressure tank.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Vector

import kharsa as kh
import kit

MID, HALF, HIGH = 1.7, 3.55, 8.4  # The arch: centre line, half width and height.
RIBS = [-3.9 + i * 1.84 for i in range(6)]
MAST = (-3.9, -4.0)
HOLDER = (3.35, -3.7)


def arch(t, out=0.0):
    """A point (y, z) on the shed's outline, from the left foot at 0 to the right at 1."""
    a = math.pi * t
    c, s = math.cos(a), math.sin(a)
    return MID + (HALF + out) * math.copysign(abs(c) ** 0.72, c), 0.3 + (HIGH + out) * max(s, 0) ** 0.8


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    holder = kit.part('Holder', (*HOLDER, 2.6), hull, kit.bob(0.45, 0.05))
    head = kit.part('MastHead', (*MAST, 11.2), hull, kit.sway('Z', 24, 0.06))
    vent = kit.part('Vent', (1.6, MID, HIGH + 0.95), hull, kit.spin('Z', 0.4))
    kit.footing(3, p.stone, hull)
    shed(p, hull, vent)
    balloon(p, hull)
    mast(p, hull, head)
    gasworks(p, hull, holder)
    return hull, holder, head, vent


def shed(p, hull, vent):
    n = 16
    for i, (x0, x1) in enumerate(zip(RIBS, RIBS[1:])):
        for k in range(n):
            bm = bmesh.new()
            lit = k in (5, 10) and i % 2 == 0
            t0, t1 = k / n, (k + 1) / n
            rows = []
            for out in (0.0, 0.07):
                rows.append([[bm.verts.new((x, *arch(t, out + (0.05 if j % 2 and out and not lit else 0)))) for t in (t0, t1)] for j, x in enumerate([x0 + (x1 - x0) * j / 10 for j in range(11)])])
            for layer in rows:
                for a, b in zip(layer, layer[1:]):
                    bm.faces.new((a[0], b[0], b[1], a[1]))
            for e in (0, 1):
                for j in range(10):
                    bm.faces.new((rows[0][j][e], rows[0][j + 1][e], rows[1][j + 1][e], rows[1][j][e]))
            paint = p.warm if lit else p.team if i in (0, 3) and 3 <= k <= 12 and k not in (7, 8) else p.rust if (i * 3 + k) % 4 else p.plate
            kit._object('Sheet', bm, paint, hull, smooth=False)
            if lit:
                kh.bars('Glazing bars', [((x, *arch(t0, 0.09)), (x, *arch(t1, 0.09))) for x in [x0 + (x1 - x0) * j / 5 for j in range(6)]] + [((x0, *arch(t, 0.09)), (x1, *arch(t, 0.09))) for t in (t0, (t0 + t1) / 2, t1)], 0.045, p.steel, hull, sides=4)
    for x in RIBS:
        front = x == RIBS[0]
        for out, r in ((0.2, 0.1), (0.42 if front else 0.0, 0.1)):
            kit.pipe('Rib', [(x, *arch(k / 28, out)) for k in range(29)], r, p.steel, parent=hull, smooth=False)
        if front:
            kh.bars('Rib lacing', [((x, *arch(k / 28, 0.2 if k % 2 else 0.42)), (x, *arch((k + 1) / 28, 0.42 if k % 2 else 0.2))) for k in range(28)], 0.035, p.steel, hull)
        spots = []
        for k in range(1, 24):
            y, z = arch(k / 24, 0.1)
            spots += [((x + d, y, z), (0, y - MID, (z - 2) * 0.6)) for d in (-0.16, 0.16)]
        kh.rivets('Rib rivets', spots, p.steel, 0.04, parent=hull)
        for s in (-1, 1):
            kit.box('Rib foot', (0.6, 0.7, 0.7), (x, MID + s * (HALF + 0.1), 0.6), p.stone, bevel=0.06, parent=hull)
    # Ridge walk with cowls, and a turning vent.
    kit.box('Ridge walk', (9.0, 0.7, 0.07), (0.7, MID, HIGH + 0.52), p.dark, bevel=0.01, parent=hull)
    for s in (-1, 1):
        kit.railing('Ridge rail', [(-3.7, MID + s * 0.33, HIGH + 0.55), (5.1, MID + s * 0.33, HIGH + 0.55)], p.steel, height=0.65, spacing=1.0, thick=0.028, parent=hull)
    kit.lathe('Vent neck', [(-0.45, 0.42), (0, 0.36)], p.steel, at=vent.location, axis='Z', segments=24, parent=hull)
    kit.lathe('Vent head', [(0, 0.36), (0.05, 0.46), (0.5, 0.46), (0.66, 0.26), (0.7, 0.06)], p.brass, axis='Z', segments=26, parent=vent)
    kh.boxes('Vent fins', [((0.12, 0.025, 0.42), (0.49 * math.cos(a), 0.49 * math.sin(a), 0.28), math.degrees(a) + 40) for a in (math.tau * i / 14 for i in range(14))], p.steel, parent=vent)
    # A braced back wall with a lit fan window.
    bm = bmesh.new()
    outline = [arch(k / 24, 0.02) for k in range(25)]
    loops = [[bm.verts.new((x, y, z)) for y, z in outline] for x in (5.15, 5.35)]
    bm.faces.new(loops[0])
    bm.faces.new(loops[1])
    for k in range(24):
        bm.faces.new((loops[0][k], loops[0][k + 1], loops[1][k + 1], loops[1][k]))
    kit._object('Back wall', bm, p.plate, hull)
    for y in (-1.6, 0.0, 1.6):
        kh.window('Back window', (1.0, 2.4), kh.facing((5.36, MID + y, 3.4), (1, 0, 0)), p.warm, p.steel, None, 2, 4, hull)
    # Curtain doors, folded back in leaves on both sides of the mouth.
    for s in (-1, 1):
        for i in range(3):
            y = MID + s * (HALF + 0.05 - i * 0.12)
            kh.panel('Door leaf', (0.72, 5.2 - i * 0.12), kh.facing((-4.55 + (0.12 if i % 2 else -0.05), y - s * i * 0.26, 2.95), (-1, s * (0.9 if i % 2 else -0.9), 0)), p.team if i == 1 else p.steel, p.steel, 0.06, 0.5, 0.035, parent=hull)
        kit.box('Mouth lamp', (0.32, 0.32, 0.36), (-4.35, MID + s * 2.75, 7.05), p.lamp, bevel=0.06, parent=hull)
        kit.box('Lamp hood', (0.5, 0.5, 0.1), (-4.35, MID + s * 2.75, 7.3), p.steel, bevel=0.03, parent=hull)


def balloon(p, hull):
    """The nose of a Bellows on its cradle, enough of it to know what is inside."""
    z = 4.6
    form = [(-5.35, 0.3), (-5.05, 0.95), (-4.4, 1.65), (-3.2, 2.25), (-1.4, 2.65), (1.0, 2.75), (3.4, 2.2), (4.6, 1.2)]
    kit.lathe('Bag', kit.curve(form, 4), p.plate, at=(0, MID, z), segments=36, parent=hull)
    kit.lathe('Nose', [(-5.55, 0.12), (-5.5, 0.34), (-5.2, 0.76), (-5.04, 1.02), (-5.0, 0.98)], p.steel, at=(0, MID, z), segments=36, parent=hull)
    kit.lathe('Bag stripe', [(-4.42, 1.62), (-4.44, 1.72), (-3.72, 2.12), (-3.7, 2.0)], p.team, at=(0, MID, z), segments=36, parent=hull, ring=True)
    for x, r in ((-4.45, 1.66), (-3.7, 2.08), (-2.7, 2.42), (-1.5, 2.64)):
        kit.lathe('Bag hoop', [(x - 0.06, r - 0.05), (x - 0.06, r + 0.08), (x + 0.06, r + 0.09), (x + 0.06, r - 0.04)], p.steel, at=(0, MID, z), segments=36, parent=hull, ring=True)
        kh.rivets('Bag rivets', kh.ring_spots((x + 0.18, MID, z), r + 0.07, 26, 'X'), p.steel, 0.04, parent=hull)
    for x in (-3.4, -1.2, 1.2):
        kit.prism('Cradle', [(x - 0.7, 0.3), (x - 0.25, 2.5), (x + 0.25, 2.5), (x + 0.7, 0.3), (x + 0.4, 0.3), (x, 2.0), (x - 0.4, 0.3)], 3.0, p.timber, y=MID, bevel=0.03, parent=hull)
    for s in (-1, 1):
        kit.box('Dock rail', (9.2, 0.16, 0.12), (0.5, MID + s * 1.7, 0.36), p.steel, bevel=0.02, parent=hull)


def mast(p, hull, head):
    x, y = MAST
    kit.box('Mast base', (2.0, 2.0, 0.7), (x, y, 0.6), p.brick, bevel=0.05, parent=hull)
    kit.box('Mast cap', (2.2, 2.2, 0.16), (x, y, 1.0), p.stone, bevel=0.05, parent=hull)
    kit.lattice('Mast', (x, y, 1.0), (x, y, 9.9), 1.5, 0.62, p.steel, bays=8, thick=0.075, parent=hull)
    kh.ladder('Mast ladder', (x - 0.72, y, 1.1), (x - 0.36, y, 9.8), p.dark, (0, 1, 0), 0.36, hull)
    kit.lathe('Mast deck', [(9.8, 0.25), (9.85, 1.15), (9.97, 1.15), (9.97, 0.25)], p.dark, at=(x, y, 0), axis='Z', segments=8, parent=hull)
    kit.railing('Deck rail', [(x + 1.08 * math.cos(a), y + 1.08 * math.sin(a), 9.97) for a in [math.tau * i / 8 for i in range(9)]], p.steel, height=0.75, spacing=0.6, thick=0.026, parent=hull)
    kh.bars('Deck brackets', [((x + 0.35 * a, y + 0.35 * b, 9.0), (x + 0.8 * a, y + 0.8 * b, 9.85)) for a in (-1, 1) for b in (-1, 1)], 0.05, p.steel, hull, sides=4)
    kit.lathe('Mast neck', [(9.95, 0.34), (10.4, 0.26), (11.2, 0.22)], p.plate, at=(x, y, 0), axis='Z', segments=22, parent=hull)
    # The turning head: a mooring cone, a wind sleeve in the owner's colour and a beacon.
    kit.lathe('Head collar', [(-0.1, 0.32), (0, 0.38), (0.22, 0.38), (0.3, 0.2), (0.95, 0.1)], p.brass, axis='Z', segments=24, parent=head)
    kit.lathe('Mooring cone', [(-1.45, 0.36), (-1.45, 0.42), (-1.25, 0.36), (-0.7, 0.18), (0.3, 0.16), (0.32, 0.1), (-1.1, 0.08), (-1.2, 0.26)], p.steel, at=(0, 0, 0.1), segments=26, parent=head)
    kit.lathe('Cone band', [(-1.46, 0.38), (-1.46, 0.47), (-1.34, 0.45), (-1.34, 0.34)], p.team, at=(0, 0, 0.1), segments=26, parent=head, ring=True)
    kit.lathe('Beacon', [(0.95, 0.12), (1.0, 0.16), (1.2, 0.16), (1.3, 0.05)], p.ember, axis='Z', segments=18, parent=head)
    kh.bars('Sleeve arm', [((0, 0, 0.7), (0.6, 0, 0.7))], 0.04, p.steel, head)
    sleeve = [(0.55, 0.3), (0.95, 0.28), (1.0, 0.25), (1.4, 0.24), (1.45, 0.2), (1.85, 0.19), (1.9, 0.15), (2.3, 0.12)]
    for i in range(4):
        kit.tube('Sleeve', [(sleeve[2 * i][0], 0, 0.7 - 0.05 * i * i, sleeve[2 * i][1]), (sleeve[2 * i + 1][0], 0, 0.7 - 0.05 * (i + 1) ** 2, sleeve[2 * i + 1][1])], p.team if i % 2 == 0 else p.canvas, around=18, steps=3, parent=head)
    for i, (a, b) in enumerate((((x + 0.4, y, 9.6), (-0.2, -5.3, 0.4)), ((x, y + 0.4, 9.6), (-5.4, -1.9, 0.4)))):
        kh.bars('Guy', [(a, b)], 0.022, p.dark, hull)
        kit.box('Guy block', (0.5, 0.5, 0.4), b, p.stone, bevel=0.05, parent=hull)
    kit.lathe('Capstan', [(0, 0.34), (0.08, 0.34), (0.14, 0.2), (0.5, 0.2), (0.58, 0.32), (0.7, 0.3)], p.burnt, at=(-1.9, -3.2, 0.3), axis='Z', segments=24, parent=hull)
    kit.pipe('Mooring rope', [(-1.9, -3.0, 0.65), (-3.0, -1.2, 0.36), (-4.9, 0.3, 1.8), (-5.5, MID, 4.5)], 0.03, p.canvas, parent=hull)


def gasworks(p, hull, holder):
    x, y = HOLDER
    kit.lathe('Holder tank', [(0.3, 1.72), (2.0, 1.72), (2.02, 1.82), (2.16, 1.82), (2.16, 1.6), (1.9, 1.56)], p.plate, at=(x, y, 0), axis='Z', segments=48, parent=hull)
    for h in (0.7, 1.35):
        kh.rivets('Tank rivets', kh.ring_spots((x, y, h), 1.715, 34), p.steel, 0.04, parent=hull)
    kit.lathe('Bell', [(-0.9, 1.5), (0.95, 1.5), (1.1, 1.42), (1.35, 0.8), (1.42, 0.1)], p.rust, axis='Z', segments=48, parent=holder)
    kit.lathe('Bell band', [(0.55, 1.48), (0.55, 1.57), (0.9, 1.57), (0.9, 1.48)], p.team, axis='Z', segments=48, parent=holder, ring=True)
    kh.bars('Bell ribs', [((1.44 * math.cos(a), 1.44 * math.sin(a), 1.1), (0.2 * math.cos(a), 0.2 * math.sin(a), 1.44)) for a in (math.tau * i / 10 for i in range(10))], 0.04, p.steel, holder, sides=4)
    posts = [(x + 1.95 * math.cos(math.tau * i / 6 + 0.5), y + 1.85 * math.sin(math.tau * i / 6 + 0.5)) for i in range(6)]
    kh.bars('Guide posts', [((a, b, 0.3), (a, b, 5.0)) for a, b in posts], 0.09, p.steel, hull, sides=4)
    kh.bars('Guide ring', [((*posts[i], h), (*posts[(i + 1) % 6], h)) for i in range(6) for h in (3.4, 4.95)] + [((*posts[i], 3.4), (*posts[(i + 1) % 6], 4.95)) for i in range(6)], 0.045, p.steel, hull, sides=4)
    # The ball tank, and pipes from the gas works into the shed.
    bx, by = 0.35, -4.2
    ball = [(1.15 * -math.cos(math.pi * i / 14), max(0.03, 1.15 * math.sin(math.pi * i / 14))) for i in range(15)]
    kit.lathe('Ball tank', ball, p.plate, at=(bx, by, 1.95), axis='Z', segments=40, parent=hull)
    kit.lathe('Ball belt', [(-0.14, 1.12), (-0.14, 1.23), (0.14, 1.23), (0.14, 1.12)], p.team, at=(bx, by, 1.95), axis='Z', segments=40, parent=hull, ring=True)
    kh.rivets('Ball rivets', kh.ring_spots((bx, by, 1.95), 1.225, 26), p.steel, 0.035, parent=hull)
    kh.bars('Ball legs', [((bx + 1.12 * math.cos(a), by + 1.12 * math.sin(a), 0.3), (bx + 1.05 * math.cos(a), by + 1.05 * math.sin(a), 1.9)) for a in (math.tau * i / 6 for i in range(6))], 0.07, p.steel, hull, sides=8)
    kit.lathe('Ball valve', [(1.1, 0.2), (1.3, 0.2), (1.32, 0.28), (1.42, 0.28)], p.brass, at=(bx, by, 1.95), axis='Z', segments=20, parent=hull)
    kh.main('Gas main', [(bx, by, 3.3), (bx + 0.1, by + 0.7, 3.6), (bx + 0.2, -2.6, 2.6), (bx + 0.2, -1.75, 2.5)], 0.13, p.brass, p.steel, hull)
    kh.main('Holder main', [(bx + 1.1, by, 1.2), (1.4, by, 1.1), (x - 1.65, by + 0.1, 1.1)], 0.13, p.brass, p.steel, hull)
    kh.wheel('Valve wheel', 0.24, 0.05, (0.55, -2.35, 3.0), 'Z', p.team, 5, parent=hull)


if __name__ == '__main__':
    kit.preview(build, 'balloon_shed', building=True)
