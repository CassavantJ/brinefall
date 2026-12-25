"""Boiler House, the Kharsa Foundries' generator.

A locomotive boiler laid on brick saddles under half a roof, its fire door open to the yard, turning
a flywheel taller than a man. One stack, one coal heap, and somebody always shovelling.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit

Y = 0.95  # The boiler's centre line.


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    flywheel = kit.part('Flywheel', (-1.75, -2.12, 2.0), hull, kit.spin('X', 0.3))
    rod = kit.part('Rod', (0.75, -2.2, 1.35), hull, kit.bob(0.22, 0.3, axis='X'))
    kit.footing(2, p.stone, hull)
    boiler(p, hull)
    shed(p, hull)
    engine(p, hull, flywheel, rod)
    yard(p, hull)
    return hull, flywheel, rod


def boiler(p, hull):
    at = (0, Y, 2.3)
    kit.lathe('Boiler', [(-3.05, 1.12), (-3.0, 1.36), (2.6, 1.36), (2.9, 1.1), (3.0, 0.5)], p.burnt, at=at, segments=52, parent=hull)
    # The front: a riveted ring, a fire door under a smoke hatch, and gauges.
    kit.lathe('Front ring', [(-3.18, 1.2), (-3.2, 1.46), (-2.85, 1.46), (-2.84, 1.3)], p.steel, at=at, segments=52, parent=hull)
    kh.rivets('Front rivets', [(q, (-1, 0, 0)) for q, _ in kh.ring_spots((-3.2, Y, 2.3), 1.34, 26, 'X')], p.steel, 0.045, parent=hull)
    face = kh.facing((-3.19, Y, 1.62), (-1, 0, 0))
    kh.grille('Fire door', (1.25, 0.62), face, p.fire, p.dark, 8, 0.1, hull)
    kit.lathe('Smoke hatch', [(-0.16, 0.12), (-0.12, 0.42), (0, 0.5)], p.steel, at=(-3.2, Y, 2.82), segments=34, parent=hull)
    kh.wheel('Hatch wheel', 0.24, 0.04, (-3.44, Y, 2.82), 'X', p.brass, 4, parent=hull)
    for dy in (-0.78, 0.78):
        kit.lathe('Gauge', [(-0.1, 0.13), (-0.08, 0.17), (0, 0.17)], p.brass, at=(-3.2, Y + dy, 2.75), segments=20, parent=hull)
        kit.lathe('Gauge face', [(-0.11, 0.12), (-0.1, 0.12)], p.warm, at=(-3.2, Y + dy, 2.75), segments=20, parent=hull)
    for i, x in enumerate((-2.35, -1.4, -0.4)):
        kit.lathe('Boiler band', [(0, 1.35), (0.01, 1.43), (0.24, 1.43), (0.25, 1.35)], p.team if i == 1 else p.steel, at=(x, Y, 2.3), segments=52, parent=hull)
        kh.rivets('Band rivets', kh.ring_spots((x + 0.12, Y, 2.3), 1.425, 26, 'X'), p.steel, 0.035, parent=hull)
    for x in (-2.6, -0.9, 1.0):
        kit.box('Saddle', (0.75, 2.5, 0.95), (x, Y, 0.75), p.brick, bevel=0.03, parent=hull)
        kit.box('Saddle cap', (0.9, 2.7, 0.16), (x, Y, 1.2), p.stone, bevel=0.04, parent=hull)
    # Steam dome, safety valves and the main to the engine.
    kit.lathe('Dome', [(1.2, 0.5), (1.32, 0.46), (1.75, 0.46), (1.95, 0.34), (2.05, 0.12)], p.brass, at=(-1.85, Y, 2.3), axis='Z', segments=32, parent=hull)
    for dy in (-0.14, 0.14):
        kit.lathe('Valve', [(1.3, 0.1), (1.62, 0.08), (1.64, 0.13), (1.75, 0.13)], p.steel, at=(-0.75, Y + dy, 2.3), axis='Z', segments=16, parent=hull)
    kh.main('Steam main', [(-1.85, Y - 0.4, 3.95), (-1.7, -0.9, 4.0), (-0.6, -1.85, 3.6), (0.5, -2.2, 2.6), (0.75, -2.2, 1.75)], 0.13, p.brass, p.steel, hull, collars=(0, 1, 3, -1))


def shed(p, hull):
    """Brick back and side, and a gabled sheet roof that stops short of the fire door."""
    x0, x1 = -0.45, 3.45
    left, right, eave, ridge = 3.3, -1.4, 4.15, 5.5
    kit.box('Back wall', (0.4, 4.6, 3.95), (3.2, Y, 2.2), p.brick, bevel=0.04, parent=hull)
    kit.box('Side wall', (3.7, 0.36, 3.0), (1.45, 3.05, 1.75), p.brick, bevel=0.04, parent=hull)
    kit.box('Wall cap', (3.9, 0.5, 0.16), (1.45, 3.05, 3.3), p.stone, bevel=0.04, parent=hull)
    for x in (0.4, 1.5, 2.6):
        kh.window('Side window', (0.62, 1.1), kh.facing((x, 3.24, 2.1), (0, 1, 0)), p.warm, p.steel, p.stone, 2, 3, hull)
    for y in (left - 0.2, right + 0.2):
        for x in (x0 + 0.2, 1.4):
            kit.box('Post', (0.17, 0.17, eave - 0.3), (x, y, (eave + 0.3) / 2), p.steel, bevel=0.02, parent=hull)
            kh.bars('Knee brace', [((x, y, eave - 0.8), (x, y + (0.7 if y < Y else -0.7), eave - 0.08))], 0.055, p.steel, hull, sides=4)
    for x in (x0 + 0.2, 1.4, 3.1):
        mid = (left + right) / 2
        kh.bars('Truss', [((x, left, eave), (x, mid, ridge)), ((x, right, eave), (x, mid, ridge)), ((x, left, eave), (x, right, eave)), ((x, mid, eave), (x, mid, ridge)), ((x, mid - 1.1, eave + 0.7), (x, mid, eave)), ((x, mid + 1.1, eave + 0.7), (x, mid, eave))], 0.065, p.steel, hull, sides=4)
    mid = (left + right) / 2
    wide = (x1 - x0 + 0.3) / 3
    for i in range(3):
        for edge in (left + 0.3, right - 0.3):
            drop = (edge - mid) * (ridge - eave) / (left - mid)
            kh.roofing('Roof', (x0 - 0.15 + i * wide, mid, ridge + 0.1), (wide - 0.03, 0, 0), (0, edge - mid, -abs(drop)), p.team if i == 0 else p.rust, pitch=0.3, rib=0.06, parent=hull)
    kit.box('Ridge cap', (x1 - x0 + 0.4, 0.4, 0.1), ((x0 + x1) / 2, mid, ridge + 0.17), p.steel, bevel=0.03, parent=hull)
    for x in (0.9, 2.2):
        kit.lathe('Roof cowl', [(0, 0.16), (0.42, 0.16), (0.44, 0.27), (0.56, 0.24), (0.68, 0.06)], p.steel, at=(x, mid, ridge + 0.15), axis='Z', segments=20, parent=hull)
    # The stack, on its own square base.
    kit.box('Stack base', (1.55, 1.55, 2.6), (2.55, -2.55, 1.5), p.brick, bevel=0.05, parent=hull)
    kit.box('Stack plinth', (1.75, 1.75, 0.22), (2.55, -2.55, 2.85), p.stone, bevel=0.06, parent=hull)
    kh.stack('Stack', (2.55, -2.55, 2.9), 7.2, 0.58, p.brick, p.team, hull, p.fire, bands=3, segments=34)
    kh.main('Flue', [(2.6, Y - 0.6, 3.1), (2.6, -0.8, 3.15), (2.55, -2.2, 3.1)], 0.3, p.burnt, p.steel, hull, collars=(0, 1))
    kh.ladder('Stack ladder', (1.95, -2.55, 3.0), (2.03, -2.55, 9.2), p.steel, (0, 1, 0), 0.36, hull)


def engine(p, hull, flywheel, rod):
    kh.wheel('Flywheel', 1.52, 0.28, (0, 0, 0), 'X', p.burnt, 8, rim=0.12, parent=flywheel)
    kit.lathe('Flywheel tyre', [(-0.1, 1.5), (-0.1, 1.57), (0.1, 1.57), (0.1, 1.5)], p.team, segments=56, parent=flywheel, ring=True)
    kit.lathe('Crank pin', [(0.1, 0.09), (0.4, 0.09)], p.brass, at=(0, 0.62, 0.2), segments=14, parent=flywheel)
    kit.lathe('Shaft', [(-0.35, 0.13), (1.4, 0.13)], p.steel, at=(-1.75, -2.12, 2.0), segments=20, parent=hull)
    for x in (-2.12, -1.1):
        kit.prism('Bearing', [(x - 0.22, 0.3), (x - 0.12, 1.85), (x - 0.12, 2.25), (x + 0.12, 2.25), (x + 0.12, 1.85), (x + 0.22, 0.3)], 0.4, p.steel, y=-2.12, bevel=0.03, parent=hull)
    kit.box('Wheel pit', (0.7, 2.9, 0.2), (-1.75, -2.12, 0.36), p.dark, bevel=0.04, parent=hull)
    kit.box('Engine bed', (3.0, 1.3, 0.55), (0.55, -2.2, 0.55), p.brick, bevel=0.04, parent=hull)
    kit.lathe('Cylinder', [(0, 0.34), (0.04, 0.44), (0.16, 0.44), (0.18, 0.36), (1.05, 0.36), (1.07, 0.44), (1.2, 0.44), (1.24, 0.3)], p.plate, at=(0.45, -2.2, 1.35), segments=32, parent=hull)
    kh.rivets('Cylinder bolts', [(q, (-1, 0, 0)) for q, _ in kh.ring_spots((0.49, -2.2, 1.35), 0.395, 12, 'X')], p.brass, 0.035, parent=hull)
    kh.bars('Piston', [((-0.95, 0, 0), (0.1, 0, 0))], 0.07, p.brass, rod, sides=14)
    kit.box('Crosshead', (0.3, 0.34, 0.3), (-0.95, 0, 0), p.steel, bevel=0.04, parent=rod)
    # A generator drum on the shaft end, with its cables.
    kit.lathe('Dynamo', [(-0.5, 0.35), (-0.45, 0.6), (0.45, 0.6), (0.5, 0.35)], p.plate, at=(-0.3, -2.12, 2.0), segments=36, parent=hull)
    kh.boxes('Dynamo fins', [((0.72, 0.05, 0.1), (-0.3, -2.12 + 0.62 * math.sin(a), 2.0 + 0.62 * math.cos(a))) for a in (-0.7, -0.35, 0, 0.35, 0.7)], p.dark, bevel=0.01, parent=hull)
    for s in (-1, 1):
        kit.prism('Dynamo foot', [(-0.6, 0.8), (-0.5, 1.8), (-0.1, 1.8), (0.0, 0.8)], 0.12, p.steel, y=-2.12 + s * 0.5, bevel=0.02, parent=hull)
    for d in (0, 0.14, 0.28):
        kit.pipe('Cable', [(-0.1 + d, -2.65, 2.0), (0.1 + d, -3.1, 1.5), (0.6 + d, -3.35, 0.4), (3.4, -3.42 + d * 0.4, 0.36)], 0.04, p.dark, parent=hull)


def yard(p, hull):
    # Coal bunker by the fire door, a barrow, and lamps.
    kh.tub('Bunker', (-3.55, -2.35, 2.62, 3.6), (-3.6, -2.3, 2.58, 3.62), 0.3, 1.2, 0.09, p.timber, hull)
    kh.heap('Coal', (-3.5, 2.66), (-2.4, 3.54), 0.95, 0.5, p.coal, hull, 3, 0.2, 10, True)
    kh.heap('Spilt coal', (-3.7, 1.5), (-2.75, 2.75), 0.26, 0.32, p.coal, hull, 5, 0.16, 9, True)
    kh.bars('Shovel', [((-3.45, 1.35, 0.32), (-3.3, 1.75, 1.35))], 0.025, p.timber, hull)
    kit.box('Shovel blade', (0.05, 0.24, 0.3), (-3.47, 1.3, 0.42), p.steel, bevel=0.01, rot=(20, 0, 0), parent=hull)
    kit.box('Lamp post', (0.12, 0.12, 2.6), (-3.45, -0.35, 1.6), p.steel, bevel=0.02, parent=hull)
    kit.box('Lamp', (0.26, 0.26, 0.34), (-3.45, -0.35, 3.05), p.lamp, bevel=0.05, parent=hull)
    kit.box('Lamp hood', (0.42, 0.42, 0.1), (-3.45, -0.35, 3.28), p.team, bevel=0.03, parent=hull)
    kit.railing('Pit rail', [(-2.45, -3.6, 0.3), (-2.45, -0.75, 0.3)], p.steel, height=0.8, spacing=0.7, thick=0.028, parent=hull)
    for i, (x, y) in enumerate(((-3.3, -3.3), (-3.32, -2.75), (-2.85, -3.35))):
        kit.lathe('Oil drum', [(0, 0.23), (0.02, 0.25), (0.66, 0.25), (0.68, 0.23)], (p.rust, p.team, p.burnt)[i], at=(x, y, 0.3), axis='Z', segments=22, parent=hull)
        for z in (0.5, 0.72):
            kit.lathe('Drum hoop', [(0, 0.265), (0.03, 0.265)], p.steel, at=(x, y, z), axis='Z', segments=22, parent=hull)


if __name__ == '__main__':
    kit.preview(build, 'boiler_house', building=True)
