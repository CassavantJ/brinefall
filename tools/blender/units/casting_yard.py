"""Casting Yard, the Kharsa Foundries' vehicle works.

An iron hall with no walls to speak of: two rows of columns, a roof left open along the middle for the
smoke, a travelling crane with a tank hull in its chains, and doors big enough for Old Mother.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit

SIDE = 5.0  # Half the distance between the rows of columns.
RAIL = 5.7  # Height of the crane rails.
BAYS = (-4.6, -2.3, 0.0, 2.3, 4.6)


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    bridge = kit.part('Bridge', (0.6, 0, RAIL + 0.35), hull, kit.bob(0.6, 0.035, axis='X'))
    load = kit.part('Load', (0, 0, -0.1), bridge, kit.sway('Y', 2.2, 0.17))
    kit.footing(3, p.stone, hull)
    frame(p, hull)
    roof(p, hull)
    doors(p, hull)
    floor(p, hull)
    back(p, hull)
    crane(p, bridge)
    casting(p, load)
    return hull, bridge, load


def frame(p, hull):
    for s in (-1, 1):
        for x in BAYS:
            kh.boxes('Column', [((0.12, 0.42, RAIL + 1.2), (x - 0.16, s * SIDE, RAIL / 2 + 0.85)), ((0.12, 0.42, RAIL + 1.2), (x + 0.16, s * SIDE, RAIL / 2 + 0.85)), ((0.3, 0.1, RAIL + 1.2), (x, s * SIDE, RAIL / 2 + 0.85))], p.steel, bevel=0.012, parent=hull)
            kit.box('Column foot', (0.8, 0.8, 0.4), (x, s * SIDE, 0.45), p.stone, bevel=0.05, parent=hull)
            kit.prism('Corbel', [(x - 0.2, RAIL - 0.75), (x + 0.2, RAIL - 0.75), (x + 0.2, RAIL - 0.2), (x - 0.2, RAIL - 0.2)], 0.7, p.steel, y=s * (SIDE - 0.3), bevel=0.02, parent=hull)
            kh.rivets('Column rivets', [((x + d, s * (SIDE + 0.21), 1.0 + i * 0.42), (0, s, 0)) for d in (-0.16, 0.16) for i in range(12)], p.steel, 0.03, parent=hull)
        # Crane rail on a deep girder, and low brick walls with the sides open above.
        kit.box('Rail girder', (10.4, 0.34, 0.5), (0.1, s * (SIDE - 0.42), RAIL - 0.05), p.plate, bevel=0.03, parent=hull)
        kit.box('Crane rail', (10.4, 0.1, 0.1), (0.1, s * (SIDE - 0.42), RAIL + 0.25), p.brass, bevel=0.02, parent=hull)
        kit.box('Eaves beam', (10.5, 0.24, 0.3), (0.1, s * SIDE, RAIL + 1.45), p.steel, bevel=0.03, parent=hull)
        for a, b in zip(BAYS, BAYS[1:]):
            mid = (a + b) / 2
            kit.box('Dwarf wall', (1.75, 0.34, 1.35), (mid, s * SIDE, 0.95), p.brick, bevel=0.03, parent=hull)
            kit.box('Wall cap', (1.85, 0.46, 0.12), (mid, s * SIDE, 1.67), p.stone, bevel=0.03, parent=hull)
        kh.bars('Wind brace', [((BAYS[3], s * (SIDE + 0.1), 1.8), (BAYS[4], s * (SIDE + 0.1), RAIL - 0.4)), ((BAYS[4], s * (SIDE + 0.1), 1.8), (BAYS[3], s * (SIDE + 0.1), RAIL - 0.4))], 0.05, p.steel, hull, sides=4)


def roof(p, hull):
    eave, ridge = RAIL + 1.6, RAIL + 3.1
    slope = (ridge - eave) / SIDE
    for x in BAYS:
        kh.bars('Rafters', [((x, s * SIDE, eave), (x, s * 0.9, ridge - 0.9 * slope)) for s in (-1, 1)] + [((x, -0.9, ridge - 0.9 * slope), (x, 0.9, ridge - 0.9 * slope))], 0.1, p.steel, hull, sides=4)
        if x != BAYS[-1]:
            continue  # Clear above the crane, so that its load shows from the air.
        kh.bars('Truss', [((x, s * 3.0, eave + 2.0 * slope), (x, s * 3.0, eave + 0.05)) for s in (-1, 1)] + [((x, -SIDE, eave), (x, SIDE, eave))] + [((x, s * 3.0, eave), (x, s * 0.9, ridge - 0.9 * slope)) for s in (-1, 1)] + [((x, s * 0.9, eave), (x, s * 0.9, ridge - 0.9 * slope)) for s in (-1, 1)], 0.05, p.steel, hull, sides=4)
    for s in (-1, 1):
        # Sheets cover the outer slopes. The middle stays open to let the heat, and your eye, through.
        for i, (a, b) in enumerate(zip(BAYS, BAYS[1:])):
            inner = 3.1 if i < 3 else 0.9
            kh.roofing('Roof', (a + 0.03, s * inner, ridge - inner * slope + 0.14), (b - a - 0.06, 0, 0), (0, s * (SIDE + 0.45 - inner), -(SIDE + 0.45 - inner) * slope), p.team if i in (0, 2) else p.rust, pitch=0.33, rib=0.07, parent=hull)
        kh.bars('Purlins', [((BAYS[0], s * y, ridge - y * slope + 0.06), (BAYS[-1], s * y, ridge - y * slope + 0.06)) for y in (0.9, 3.1, 4.2)], 0.06, p.steel, hull, sides=4)
        for x in (1.1, 3.4):
            y = s * 3.9
            kit.lathe('Cowl', [(0, 0.3), (0.5, 0.26), (0.52, 0.44), (0.7, 0.4), (0.88, 0.1)], p.steel, at=(x, y, ridge - 3.9 * slope + 0.1), axis='Z', segments=22, parent=hull)
    # A smoke ventilator over the furnaces at the back.
    kit.prism('Ventilator', [(2.45, ridge - 0.3), (2.45, ridge + 0.45), (4.65, ridge + 0.45), (4.65, ridge - 0.3)], 1.7, p.plate, bevel=0.03, taper=0.12, parent=hull)
    kh.grille('Ventilator front', (1.2, 0.4), kh.facing((2.45, 0, ridge + 0.08), (-1, 0, 0)), p.fire, p.dark, 8, 0.07, hull)
    kit.box('Ventilator cap', (2.5, 1.9, 0.1), (3.55, 0, ridge + 0.5), p.steel, bevel=0.03, parent=hull)


def doors(p, hull):
    """A portal at -X with its two sliding doors run back as far as they go."""
    x = -5.15
    kh.truss('Portal beam', (x, -5.4, RAIL + 0.75), (x, 5.4, RAIL + 0.75), 0.6, 0.9, p.steel, 10, 0.08, parent=hull)
    kit.box('Door track', (0.3, 10.9, 0.16), (x - 0.24, 0, RAIL + 0.2), p.dark, bevel=0.02, parent=hull)
    for s in (-1, 1):
        kit.box('Portal leg', (0.55, 0.5, RAIL + 1.0), (x, s * 5.25, RAIL / 2 + 0.7), p.plate, bevel=0.04, parent=hull)
        # Each door is a braced steel leaf, painted in quarters.
        y = s * 4.15
        kit.box('Door leaf', (0.12, 2.45, RAIL - 0.25), (x - 0.3, y, RAIL / 2 + 0.2), p.steel, bevel=0.02, parent=hull)
        for row, z in enumerate((1.65, 4.25)):
            for col, dy in enumerate((-0.58, 0.58)):
                kh.panel('Door plate', (1.0, 2.3), kh.facing((x - 0.36, y + dy, z), (-1, 0, 0)), p.team if (row + col) % 2 else p.plate, p.steel, 0.05, 0.32, 0.04, parent=hull)
        kh.bars('Door brace', [((x - 0.44, y - 1.1, 0.55), (x - 0.44, y + 1.1, 2.75)), ((x - 0.44, y + 1.1, 3.1), (x - 0.44, y - 1.1, 5.35))], 0.06, p.burnt, hull, sides=4)
        for dy in (-0.8, 0.8):
            kit.lathe('Door wheel', [(-0.06, 0.13), (-0.04, 0.2), (0.04, 0.2), (0.06, 0.13)], p.brass, at=(x - 0.32, y + dy, RAIL + 0.32), segments=20, parent=hull)
        kit.box('Portal lamp', (0.34, 0.34, 0.4), (x - 0.2, s * 2.3, RAIL + 0.65), p.lamp, bevel=0.06, parent=hull)
        kit.box('Portal lamp hood', (0.55, 0.55, 0.1), (x - 0.2, s * 2.3, RAIL + 0.92), p.steel, bevel=0.03, parent=hull)
    kh.panel('Portal badge', (3.2, 0.72), kh.facing((x - 0.42, 0, RAIL + 0.75), (-1, 0, 0)), p.team, p.steel, 0.07, 0.3, 0.045, parent=hull)
    kh.wheel('Portal cog', 0.52, 0.1, (x - 0.56, 0, RAIL + 0.75), 'X', p.brass, 6, 14, parent=hull)
    # Track for finished hulls to roll out on.
    for s in (-1, 1):
        kit.box('Way', (7.2, 0.42, 0.1), (-1.95, s * 1.42, 0.33), p.dark, bevel=0.02, parent=hull)
        kh.boxes('Way cleats', [((0.06, 0.4, 0.05), (-5.4 + i * 0.3, s * 1.42, 0.4)) for i in range(23)], p.steel, parent=hull)


def floor(p, hull):
    # Moulds on the left, half of them just poured. Finished pieces on the right.
    for i, x in enumerate((-3.4, -1.85, -0.3, 1.25)):
        kh.tub('Mould', (x - 0.62, x + 0.62, 2.55, 4.1), (x - 0.66, x + 0.66, 2.5, 4.15), 0.28, 0.85, 0.16, p.stone, hull)
        kit.box('Mould fill', (0.95, 1.25, 0.05), (x, 3.32, 0.74), (p.hot, p.molten, p.molten, p.dark)[i], bevel=0, parent=hull)
        kh.boxes('Mould clamps', [((0.1, 1.75, 0.09), (x + d, 3.32, 0.89)) for d in (-0.38, 0.38)], p.steel, bevel=0.015, parent=hull)
    for i in range(5):
        kit.lathe('Cast wheel', [(-0.1, 0.12), (-0.09, 0.4), (0.09, 0.4), (0.1, 0.12)], p.dark, at=(-3.6 + i * 0.24, -3.45, 0.72), segments=28, parent=hull)
    for i, (x, y) in enumerate(((-1.7, -3.5), (-1.7, -3.1), (-1.68, -3.3))):
        kit.lathe('Cast barrel', [(-1.0, 0.18), (0.6, 0.13), (0.62, 0.19), (1.0, 0.19), (1.0, 0.1)], p.burnt, at=(x, y, 0.5 if i < 2 else 0.83), segments=20, parent=hull)
    kit.box('Barrel rack', (1.3, 1.0, 0.14), (-1.75, -3.3, 0.33), p.timber, bevel=0.02, parent=hull)
    for i in range(4):
        kit.box('Cast plate', (1.35, 1.0, 0.07), (0.9 + i * 0.03, -3.4, 0.38 + i * 0.1), (p.rust, p.steel, p.plate, p.team)[i], bevel=0.012, rot=(0, 0, i * 5 - 6), parent=hull)
    kit.clutter('Tools', (2.3, -4.2, 0.3), (3.6, -2.7, 0.3), 6, p.plate, tall=(0.3, 0.9), seed=5, parent=hull)


def back(p, hull):
    """The cupola furnaces that feed the moulds, against a brick rear wall."""
    kit.box('Back wall', (0.5, 10.0, 4.9), (5.3, 0, 2.7), p.brick, bevel=0.04, parent=hull)
    kit.box('Back cap', (0.66, 10.2, 0.2), (5.3, 0, 5.22), p.stone, bevel=0.05, parent=hull)
    for y, tall in ((3.1, 9.6), (-2.9, 10.6)):
        x = 4.1
        kit.lathe('Cupola', [(0.3, 1.0), (0.9, 1.0), (0.95, 0.85), (4.4, 0.85), (5.6, 0.5), (tall - 0.7, 0.44), (tall - 0.68, 0.6), (tall, 0.6), (tall, 0.45), (tall - 1.0, 0.4)], p.burnt, at=(x, y, 0), axis='Z', segments=40, parent=hull)
        kit.lathe('Cupola fire', [(tall - 0.4, 0.46), (tall - 0.38, 0.44)], p.fire, at=(x, y, 0), axis='Z', segments=28, parent=hull)
        for h, r in ((1.6, 0.84), (2.9, 0.84), (4.2, 0.84)):
            kit.lathe('Cupola hoop', [(h, r), (h, r + 0.07), (h + 0.16, r + 0.07), (h + 0.16, r)], p.steel, at=(x, y, 0), axis='Z', segments=40, parent=hull, ring=True)
        kit.lathe('Cupola stripe', [(tall - 1.6, 0.44), (tall - 1.6, 0.54), (tall - 1.2, 0.54), (tall - 1.2, 0.44)], p.team, at=(x, y, 0), axis='Z', segments=32, parent=hull, ring=True)
        kh.grille('Cupola door', (0.75, 0.7), kh.facing((x - 0.88, y, 1.15), (-1, 0, 0)), p.fire, p.dark, 5, 0.08, hull)
        kit.prism('Spout', [(x - 1.6, 0.62), (x - 1.6, 0.76), (x - 0.8, 0.98), (x - 0.8, 0.72)], 0.42, p.steel, y=y, bevel=0.02, parent=hull)
        kit.box('Spout slag', (0.75, 0.26, 0.04), (x - 1.2, y, 0.9), p.hot, bevel=0, rot=(0, -15, 0), parent=hull)
    kh.main('Air main', [(4.75, 0.0, 1.9), (4.8, 0.1, 3.3), (4.75, 0.9, 3.9), (4.4, 2.4, 3.9)], 0.2, p.plate, p.steel, hull, collars=(0, 1, 2, -1))
    kh.main('Air main', [(4.8, 0.1, 3.3), (4.75, -0.8, 3.9), (4.4, -2.2, 3.9)], 0.2, p.plate, p.steel, hull, collars=(1, -1))
    kit.lathe('Blower', [(-0.4, 0.5), (-0.38, 0.9), (0.38, 0.9), (0.4, 0.5)], p.plate, at=(4.45, 0, 1.25), axis='Y', segments=36, parent=hull)
    kit.lathe('Blower boss', [(-0.55, 0.12), (-0.52, 0.24), (-0.36, 0.3)], p.brass, at=(4.45, 0, 1.25), axis='Y', segments=22, parent=hull)


def crane(p, bridge):
    span = SIDE - 0.42
    for d in (-0.62, 0.62):
        kit.box('Bridge girder', (0.26, span * 2 + 0.3, 0.55), (d, 0, 0.25), p.team, bevel=0.03, parent=bridge)
        kh.rivets('Girder rivets', [(d, -span + i * 0.42, 0.527) for i in range(23)], p.steel, 0.04, parent=bridge)
        kh.boxes('Girder ribs', [((0.32, 0.07, 0.5), (d, -span + 0.6 + i * 0.92, 0.25)) for i in range(9)], p.steel, bevel=0.01, parent=bridge)
    for s in (-1, 1):
        kit.box('End truck', (2.0, 0.36, 0.42), (0, s * span, 0.14), p.steel, bevel=0.04, parent=bridge)
        for d in (-0.72, 0.72):
            kit.lathe('Truck wheel', [(-0.08, 0.14), (-0.07, 0.24), (0.07, 0.24), (0.08, 0.14)], p.dark, at=(d, s * (span - 0.02), 0.18), axis='Y', segments=20, parent=bridge)
    # Trolley and winch in the middle, driver's cab hung at one end.
    kit.box('Trolley', (1.7, 1.5, 0.2), (0, 0, 0.62), p.dark, bevel=0.03, parent=bridge)
    kit.lathe('Winch drum', [(-0.55, 0.34), (-0.5, 0.34), (-0.5, 0.24), (0.5, 0.24), (0.5, 0.34), (0.55, 0.34)], p.burnt, at=(-0.1, 0, 1.0), axis='Y', segments=26, parent=bridge)
    kit.box('Winch motor', (0.6, 0.5, 0.5), (0.5, 0.3, 0.95), p.plate, bevel=0.05, parent=bridge)
    kit.box('Crane cab', (1.0, 1.0, 1.1), (-0.95, -3.4, -0.35), p.plate, bevel=0.05, parent=bridge)
    kit.box('Crane cab light', (0.04, 0.8, 0.5), (-1.46, -3.4, -0.2), p.warm, bevel=0.01, parent=bridge)


def casting(p, load):
    """A tank hull on its way to the tracks, hung by four chains from a spreader beam."""
    for d in (-0.12, 0.12):
        kh.bars('Hoist rope', [((d, 0, 0.8), (d, 0, -0.35))], 0.03, p.dark, load)
    kit.box('Hook block', (0.42, 0.42, 0.45), (0, 0, -0.5), p.team, bevel=0.07, parent=load)
    kit.box('Spreader', (3.0, 0.22, 0.26), (0, 0, -0.85), p.steel, bevel=0.03, parent=load)
    z = -2.15
    for x in (-1.35, 1.35):
        for s in (-1, 1):
            kh.chain('Sling', [(x, 0, -0.95), (x * 1.1, s * 1.05, z + 0.55)], p.dark, 0.2, 0.028, load)
    hung = set(load.children)
    fresh = kit.painted('Fresh casting', '9a9184', bare='c4bcae', rough=0.45, wear=0.5, metal_paint=0.6, dust_amount=0.0)  # Bright, not yet weathered.
    kit.prism('New tub', [(-2.4, z - 0.55), (-2.55, z), (-2.25, z + 0.42), (1.3, z + 0.42), (1.95, z + 0.05), (1.7, z - 0.6)], 1.55, fresh, bevel=0.04, parent=load)
    kit.prism('New prow', [(1.0, z + 0.45), (2.2, z + 0.36), (2.95, z + 0.12), (2.85, z - 0.06), (1.95, z - 0.25), (1.3, z - 0.3)], 1.95, fresh, bevel=0.05, taper=0.1, parent=load)
    for s in (-1, 1):
        kit.prism('New sponson', [(-2.45, z + 0.16), (-2.45, z + 0.42), (1.4, z + 0.42), (2.0, z + 0.2), (1.95, z + 0.14)], 0.72, fresh, y=s * 1.1, bevel=0.02, parent=load)
        for i in range(5):
            wheel = kit.lathe('New wheel', [(a * s, b) for a, b in ((-0.12, 0.27), (-0.1, 0.3), (0.1, 0.3), (0.13, 0.26), (0.13, 0.16), (0.2, 0.08))], p.dark, at=(-1.75 + i * 0.7, s * 1.02, z - 0.42), axis='Y', segments=24, parent=load)
            kit.repeats(wheel, f'new wheel {s}', 1)
    kit.lathe('Turret well', [(0, 0.82), (0.08, 0.82), (0.08, 0.68), (0, 0.68)], p.dark, at=(-0.45, 0, z + 0.42), axis='Z', segments=40, parent=load, ring=True)
    kit.lathe('Well shade', [(0, 0.69), (0.012, 0.69)], p.soot, at=(-0.45, 0, z + 0.425), axis='Z', segments=36, parent=load)
    kh.panel('Primer', (1.5, 0.95), kh.facing((1.62, 0, z + 0.42), (0.075, 0, 1), (-1, 0, 0)), p.team, p.steel, 0.04, 0.24, 0.03, parent=load)
    for s in (-1, 1):
        kh.panel('Side primer', (0.6, 1.5), kh.facing((-1.35, s * 1.1, z + 0.42), (0, 0, 1), (-1, 0, 0)), p.team if s < 0 else p.steel, p.steel, 0.03, 0.24, 0.026, parent=load)
    for o in set(load.children) - hung:
        # Nose to the doors, and a size up, so that it reads from the air.
        o.matrix_basis = kh.Matrix.Translation((0, 0, z)) @ kh.Matrix.Scale(1.2, 4) @ kh.Matrix.Translation((0, 0, -z)) @ kh.Matrix.Rotation(math.pi, 4, 'Z') @ o.matrix_basis


if __name__ == '__main__':
    kit.preview(build, 'casting_yard', building=True)
