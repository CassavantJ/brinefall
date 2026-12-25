"""Slag Hauler, the Kharsa Foundries' harvester.

A mine wagon on tracks: a toothed scoop as wide as the machine, a bucket chain up the middle, and
behind it a high riveted hopper, flared at the top and heaped with pale halcite.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit


def build():
    p = kh.paints()
    hull = kit.part('Hull')
    scoop = kit.part('Scoop', (1.5, 0, 1.05), hull, kit.sway('Y', 5, 0.14))
    drum = kit.part('Drum', (0.62, 0, 3.42), hull, kit.spin('Y', 0.35))

    # Chassis, fenders and running gear.
    kit.prism('Chassis', [(-3.2, 0.6), (-3.35, 1.15), (-3.0, 1.35), (2.0, 1.35), (2.25, 1.0), (1.9, 0.55)], 1.95, p.plate, parent=hull)
    for side in (-1, 1):
        y = side * 1.42
        kh.gear(y, side, [(1.95, 0.84, 0.36), (-2.95, 0.84, 0.38)] + [(-2.25 + i * 0.86, 0.44, 0.38) for i in range(5)], p, hull)
        kit.prism('Fender', [(-3.4, 1.12), (-3.3, 1.42), (2.0, 1.42), (2.5, 1.1), (2.42, 1.04), (1.95, 1.32), (-3.2, 1.32)], 0.86, p.plate, y=side * 1.5, bevel=0.015, parent=hull)
        for i in range(4):
            kit.box('Fender seam', (0.02, 0.8, 0.012), (-2.0 + i * 0.95, side * 1.5, 1.425), p.dark, bevel=0, parent=hull)
            kh.panel('Skirt', (1.18, 0.36), kh.facing((-2.55 + i * 1.24, side * 1.9, 1.2), (0, side, -0.08)), p.team if i in (0, 3) else p.steel, p.steel, pitch=0.26, parent=hull)

    hopper(p, hull)
    front(p, hull)
    bucket_chain(p, hull, drum)
    dig(p, scoop)
    return hull, scoop, drum


def hopper(p, hull):
    low, high = (-2.85, 0.05, -0.95, 0.95), (-3.35, 0.45, -1.85, 1.85)
    bottom, top = 1.4, 3.1
    kh.tub('Hopper', low, high, bottom, top, 0.09, p.plate, hull)
    kh.crystals('Halcite', (-3.25, -1.75), (0.35, 1.75), 2.86, 0.62, 230, p.halcite, hull, seed=3, size=(0.16, 0.42))
    # A broad rolled rim in the owner's colour, which is what you see from above.
    x0, x1, y0, y1 = high
    rim = [((x1 - x0 + 0.34, 0.24, 0.13), ((x0 + x1) / 2, s * y1, top)) for s in (-1, 1)] + [((0.24, y1 - y0 - 0.2, 0.13), (x, 0, top)) for x in (x0, x1)]
    kh.boxes('Rim', rim, p.team, bevel=0.03, parent=hull)
    spots = [(x, s * y1, top + 0.06) for s in (-1, 1) for x in [x0 + i * 0.38 for i in range(11)]]
    kh.rivets('Rim rivets', spots + [(x0, -1.5 + i * 0.375, top + 0.06) for i in range(9)], p.steel, 0.034, parent=hull)

    def side_point(t, along, s):
        """A point t of the way up a flared side, and where that side faces."""
        y = s * (low[3] + (high[3] - low[3]) * t)
        x = low[0] + (high[0] - low[0]) * t + (low[1] - low[0] + (high[1] - low[1] - high[0] + low[0]) * t) * along
        return x, y, bottom + (top - bottom) * t

    for s in (-1, 1):
        out = (0, s * 1.7, -0.9)
        ribs = []
        for along in (0.02, 0.26, 0.5, 0.74, 0.98):
            a, b = side_point(0.0, along, s), side_point(0.95, along, s)
            ribs.append(((a[0], a[1] + s * 0.03, a[2]), (b[0], b[1] + s * 0.03, b[2])))
        kh.bars('Hopper ribs', ribs, 0.075, p.steel, hull, sides=4)
        spots = [(side_point(t / 9 + 0.03, along + d, s), out) for along in (0.02, 0.26, 0.5, 0.74, 0.98) for d in (-0.033, 0.033) for t in range(9)]
        kh.rivets('Hopper rivets', spots, p.steel, 0.026, parent=hull)
        a, b = side_point(0.52, 0.0, s), side_point(0.52, 1.0, s)
        kh.bars('Hopper waist', [(a, b)], 0.06, p.burnt, hull, sides=4)
    # Tail: a hinged discharge gate held by two latches, and a ladder.
    tail = kh.facing((-3.17, 0, 2.2), (-1.7, 0, -0.5))
    kh.panel('Tail gate', (1.7, 1.15), tail, p.steel, p.steel, thick=0.09, pitch=0.24, parent=hull)
    kh.boxes('Gate bands', [((0.12, 1.4, 0.07), (x, 0, 0.12)) for x in (-0.55, 0.55)] + [((2.0, 0.1, 0.07), (0, -0.35, 0.13))], p.burnt, tail, 0.015, hull)
    kh.ladder('Ladder', (-3.05, 1.2, 1.4), (-3.52, 1.3, 3.15), p.steel, parent=hull)
    for s in (-1, 1):
        kit.lathe('Tail drum', [(-0.45, 0.17), (-0.42, 0.21), (0.42, 0.21), (0.45, 0.17)], p.burnt, at=(-3.42, s * 0.55, 1.5), axis='Y', segments=22, parent=hull)


def front(p, hull):
    # Cab on the left, boxed in by plate, with a team roof.
    kit.prism('Cab', [(0.72, 1.4), (0.72, 2.75), (1.62, 2.82), (2.02, 2.1), (2.12, 1.4)], 1.05, p.plate, y=1.28, bevel=0.04, taper=0.06, parent=hull)
    kit.box('Cab roof', (1.15, 1.2, 0.09), (1.13, 1.28, 2.84), p.team, bevel=0.03, rot=(0, -4, 0), parent=hull)
    kit.box('Windscreen', (0.05, 0.84, 0.56), (1.85, 1.28, 2.46), p.glass, bevel=0.01, rot=(0, -29, 0), parent=hull)
    kh.boxes('Screen bars', [((0.045, 0.62, 0.05), (x, 0, 0.03)) for x in (-0.3, 0, 0.3)], p.steel, kh.facing((1.86, 1.28, 2.45), (0.87, 0, 0.49)), parent=hull)
    kit.box('Side window', (0.5, 0.04, 0.42), (1.2, 1.79, 2.35), p.glass, bevel=0.01, parent=hull)
    kit.box('Door', (0.66, 0.05, 0.62), (1.22, 1.81, 1.75), p.steel, bevel=0.015, parent=hull)
    kit.lathe('Work lamp', [(0, 0.1), (0.14, 0.13)], p.steel, at=(1.35, 0.95, 2.98), segments=18, parent=hull)
    kit.lathe('Work lamp glass', [(0.14, 0.1), (0.15, 0.1)], p.lamp, at=(1.35, 0.95, 2.98), segments=18, parent=hull)
    # Boiler on the right: a grille of fire, a stack, and pipes.
    kit.prism('Engine', [(0.7, 1.4), (0.7, 2.3), (1.75, 2.3), (2.1, 1.95), (2.1, 1.4)], 1.05, p.plate, y=-1.28, bevel=0.04, parent=hull)
    kh.grille('Firebox', (0.62, 0.3), kh.facing((2.11, -1.28, 1.68), (1, 0, 0)), p.fire, p.burnt, 6, parent=hull)
    kh.grille('Deck grille', (0.66, 0.42), kh.facing((1.42, -1.5, 2.3), (0, 0, 1)), p.fire, p.burnt, 6, 0.06, parent=hull)
    kh.stack('Stack', (1.0, -1.08, 2.25), 1.75, 0.17, p.burnt, p.steel, hull)
    kh.main('Feed', [(1.0, -1.72, 2.2), (0.85, -1.85, 2.45), (0.9, -1.55, 2.62), (1.0, -1.2, 2.6)], 0.055, p.burnt, p.steel, hull)
    kit.lathe('Air bottle', [(-0.34, 0.05), (-0.28, 0.12), (0.28, 0.12), (0.34, 0.05)], p.brass, at=(1.45, -1.92, 1.62), segments=18, parent=hull)
    # Stowage on the fenders beside the hopper.
    kit.box('Tool locker', (1.1, 0.42, 0.3), (-0.55, -1.66, 1.57), p.steel, bevel=0.03, parent=hull)
    kh.boxes('Locker straps', [((0.05, 0.45, 0.33), (x, -1.66, 1.57)) for x in (-0.9, -0.2)], p.burnt, bevel=0.008, parent=hull)
    kh.bars('Pry bars', [((-2.9, -1.72 + d, 1.46), (-1.3, -1.72 + d, 1.46)) for d in (0, 0.08)], 0.022, p.steel, hull)
    kh.chain('Tow chain', kh.sag((-3.1, 1.78, 1.47), (0.4, 1.78, 1.47), 0.0, 5), p.dark, 0.18, 0.024, hull)
    for y in (-1.72, 1.72):
        kh.headlamp((2.2, y, 1.62), p, hull, 0.11)


def bucket_chain(p, hull, drum):
    foot, head = (2.15, 0, 1.15), (0.62, 0, 3.42)
    slope = math.degrees(math.atan2(head[2] - foot[2], foot[0] - head[0]))
    long = math.dist(foot, head)
    mid = [(a + b) / 2 for a, b in zip(foot, head)]
    for s in (-1, 1):
        kit.box('Elevator cheek', (long + 0.35, 0.07, 0.46), (mid[0], s * 0.42, mid[2]), p.steel, bevel=0.02, rot=(0, slope, 0), parent=hull)
        kit.lathe('Elevator boss', [(0, 0.17), (0.09, 0.17), (0.12, 0.1)] if s > 0 else [(0, 0.17), (-0.09, 0.17), (-0.12, 0.1)], p.brass, at=(head[0], s * 0.45, head[2]), axis='Y', segments=18, parent=hull)
        kh.bars('Elevator prop', [((0.6, s * 0.42, 1.4), (0.75, s * 0.42, 3.1))], 0.05, p.steel, hull, sides=4)
    lean = kh.facing(mid, (math.sin(math.radians(slope)), 0, math.cos(math.radians(slope))), (-1, 0, 1))
    kh.boxes('Buckets', [((0.7, 0.05, 0.24), (0, -long / 2 + 0.16 + i * 0.27, 0.17)) for i in range(10)] + [((0.72, 0.16, 0.05), (0, -long / 2 + 0.24 + i * 0.27, 0.07)) for i in range(10)], p.burnt, lean, 0.008, hull)
    kh.crystals('Bucket load', (0.95, -0.28), (1.35, 0.28), 2.7, 0.2, 9, p.halcite, hull, seed=8, size=(0.1, 0.17))
    kh.wheel('Head', 0.27, 0.62, (0, 0, 0), 'Y', p.burnt, 6, 10, parent=drum)
    kit.prism('Chute', [(0.62, 3.2), (0.0, 3.08), (-0.05, 3.2), (0.6, 3.36)], 0.9, p.steel, bevel=0.015, parent=hull)


def dig(p, scoop):
    """The scoop: a curved plate shell with ribs behind and a row of digging teeth."""
    curve = [(1.0, 0.36), (1.02, 0.02), (1.12, -0.35), (1.4, -0.72), (1.85, -0.92), (2.62, -0.96)]
    inner = [(2.6, -0.89), (1.9, -0.83), (1.5, -0.63), (1.25, -0.3), (1.13, 0.05), (1.1, 0.36)]
    kit.prism('Scoop shell', curve + inner, 3.7, p.steel, bevel=0.012, parent=scoop)
    for s in (-1, 1):
        kit.prism('Scoop cheek', curve + [(2.3, -0.4), (1.55, 0.3)], 0.09, p.team, y=s * 1.86, bevel=0.02, parent=scoop)
        kit.prism('Arm', [(-0.12, -0.14), (-0.12, 0.16), (0.7, 0.3), (1.05, 0.05), (1.1, -0.32), (0.6, 0.02)], 0.2, p.plate, y=s * 0.78, bevel=0.03, parent=scoop)
        kit.lathe('Arm pin', [(-0.2, 0.1), (-0.18, 0.14), (0.18, 0.14), (0.2, 0.1)], p.brass, at=(0, s * 0.78, 0), axis='Y', segments=18, parent=scoop)
        kh.bars('Ram', [((0.15, s * 1.15, 0.5), (0.75, s * 1.15, 0.36))], 0.085, p.burnt, scoop, sides=12)
        kh.bars('Ram rod', [((0.7, s * 1.15, 0.37), (1.08, s * 1.15, 0.28))], 0.045, p.steel, scoop, sides=10)
    kit.box('Scoop beam', (0.2, 3.76, 0.2), (1.05, 0, 0.38), p.team, bevel=0.04, parent=scoop)
    kh.rivets('Beam rivets', [(1.05, -1.75 + i * 0.35, 0.475) for i in range(11)], p.steel, 0.034, parent=scoop)
    for i in range(7):
        y = -1.65 + i * 0.55
        kit.prism('Tooth', [(2.42, -0.985), (2.42, -0.83), (2.62, -0.83), (3.02, -0.95), (3.02, -0.99)], 0.24, p.burnt, y=y, bevel=0.015, taper=0.03, parent=scoop)
        kit.prism('Scoop rib', [(0.94, 0.3), (0.96, -0.02), (1.06, -0.4), (1.36, -0.78), (1.5, -0.8), (1.2, -0.38), (1.08, 0.0), (1.06, 0.3)], 0.07, p.burnt, y=y, bevel=0.01, parent=scoop)
    kh.crystals('Scooped', (1.35, -1.7), (2.35, 1.7), -0.82, 0.3, 80, p.halcite, scoop, seed=11, size=(0.12, 0.26))


if __name__ == '__main__':
    kit.preview(build, 'slag_hauler')
