"""Drop Forge, the Kharsa Foundries' siege mortar.

Somebody stood a drop hammer on tracks and put a mortar under it. The tup falls on the breech, the
great stubby barrel throws a casting over the horizon, and two spades keep it all from sliding home.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit

LIFT = 50  # The barrel's elevation in degrees.


def build():
    p = kh.paints()
    hull = kit.part('Hull')
    gun = kit.part('Gun', (-0.9, 0, 2.15), hull, kit.recoil(0.45))
    tup = kit.part('Tup', (-1.35, 0, 4.75), hull, kit.bob(0.1, 0.35))
    spade = kit.part('Spade', (-3.55, 0, 1.15), hull, kit.strike('Y', -13))
    chassis(p, hull)
    frame(p, hull)
    barrel(p, gun)
    hammer(p, tup)
    spades(p, spade)
    return hull, gun, tup, spade


def chassis(p, hull):
    kit.prism('Tub', [(-3.7, 0.6), (-3.85, 1.15), (-3.6, 1.5), (2.9, 1.5), (3.5, 1.1), (3.2, 0.55)], 2.1, p.plate, bevel=0.05, parent=hull)
    for side in (-1, 1):
        y = side * 1.52
        kh.gear(y, side, [(3.0, 0.86, 0.38), (-3.25, 0.88, 0.4)] + [(-2.5 + i * 0.8, 0.45, 0.39) for i in range(7)], p, hull, width=0.7)
        kit.prism('Fender', [(-3.7, 1.24), (-3.6, 1.52), (3.0, 1.52), (3.65, 1.16), (3.55, 1.1), (2.95, 1.4), (-3.55, 1.4)], 0.95, p.plate, y=side * 1.56, bevel=0.018, parent=hull)
        for i in range(5):
            kh.panel('Skirt', (1.2, 0.4), kh.facing((-2.75 + i * 1.28, side * 2.0, 1.28), (0, side, 0)), p.team if i in (0, 4) else p.plate, p.steel, pitch=0.27, parent=hull)
        # Slide rails that the whole mortar kicks back along.
        kit.box('Slide', (4.2, 0.26, 0.2), (-0.85, side * 0.66, 1.6), p.steel, bevel=0.03, parent=hull)
        kh.rivets('Slide bolts', [(-2.8 + i * 0.35, side * 0.86, 1.52) for i in range(12)], p.steel, 0.034, parent=hull)
        kh.headlamp((3.42, side * 1.72, 1.42), p, hull, 0.12)
    kh.panel('Prow plate', (1.9, 0.5), kh.facing((3.24, 0, 1.33), (0.55, 0, 0.83)), p.team, p.steel, pitch=0.24, parent=hull)
    for y in (-0.8, 0.8):
        kit.pipe('Tow hook', [(3.4, y, 0.95), (3.62, y, 0.97), (3.64, y, 0.82), (3.5, y, 0.78)], 0.035, p.steel, parent=hull)
    # Castings waiting their turn, ringed in the owner's colour.
    for i, x in enumerate((-0.55, 0.35, 1.25)):
        kit.box('Shot cradle', (0.62, 0.6, 0.16), (x, -1.6, 1.58), p.dark, bevel=0.03, parent=hull)
        kit.lathe('Shot', [(-0.42, 0.12), (-0.34, 0.3), (0.12, 0.33), (0.34, 0.2), (0.44, 0.06)], p.burnt, at=(x, -1.6, 1.93), axis='Z', segments=26, parent=hull)
        kit.lathe('Shot ring', [(-0.13, 0.31), (-0.12, 0.345), (-0.02, 0.345), (-0.01, 0.31)], p.team if i != 1 else p.brass, at=(x, -1.6, 1.93), axis='Z', segments=26, parent=hull)
    # Driver's cab on the left, boiler nose in the middle.
    kit.prism('Cab', [(1.5, 1.5), (1.5, 2.55), (2.45, 2.55), (2.85, 2.15), (3.0, 1.5)], 1.15, p.plate, y=1.4, bevel=0.04, taper=0.06, parent=hull)
    kit.box('Cab roof', (1.05, 1.16, 0.08), (1.98, 1.4, 2.58), p.team, bevel=0.025, parent=hull)
    kit.box('Cab slit', (0.05, 0.8, 0.2), (2.72, 1.4, 2.28), p.warm, bevel=0.01, rot=(0, -45, 0), parent=hull)
    kit.box('Cab visor', (0.32, 0.98, 0.04), (2.72, 1.4, 2.46), p.steel, bevel=0.01, rot=(0, 18, 0), parent=hull)
    kit.lathe('Cab hatch', [(0, 0.27), (0.07, 0.27), (0.11, 0.2)], p.steel, at=(1.85, 1.4, 2.62), axis='Z', segments=24, parent=hull)
    kit.prism('Boiler', [(1.55, 1.5), (1.6, 2.0), (1.9, 2.2), (2.75, 2.1), (3.2, 1.5)], 1.35, p.burnt, y=0.05, bevel=0.05, parent=hull)
    kh.grille('Fire grille', (0.95, 0.42), kh.facing((2.98, 0.05, 1.82), (0.8, 0, 0.6)), p.fire, p.steel, 7, parent=hull)
    kh.stack('Stack', (2.2, -0.92, 1.5), 1.75, 0.18, p.burnt, p.steel, hull)
    kh.main('Steam', [(1.75, 0.3, 2.1), (1.4, 0.95, 2.3), (0.4, 1.35, 2.2), (-0.6, 1.42, 2.6)], 0.08, p.brass, p.steel, hull)
    kit.lathe('Reservoir', [(-0.75, 0.12), (-0.66, 0.26), (0.66, 0.26), (0.75, 0.12)], p.plate, at=(0.35, 1.62, 1.8), segments=24, parent=hull)
    for x in (-0.1, 0.8):
        kit.lathe('Reservoir strap', [(0, 0.275), (0.07, 0.275)], p.steel, at=(x, 1.62, 1.8), segments=24, parent=hull)


def frame(p, hull):
    """The hammer frame: two cast legs, a crown, and the steam cylinder that lifts the tup."""
    for s in (-1, 1):
        y = s * 1.22
        kit.prism('Leg', [(-2.6, 1.45), (-1.95, 3.6), (-1.85, 5.2), (-0.85, 5.2), (-0.75, 3.6), (-0.1, 1.45), (-0.75, 1.45), (-1.12, 2.7), (-1.58, 2.7), (-1.95, 1.45)], 0.34, p.plate, y=y, bevel=0.05, parent=hull)
        kit.box('Leg foot', (2.75, 0.62, 0.22), (-1.35, y, 1.6), p.steel, bevel=0.04, parent=hull)
        for x in (-1.92, -0.78):
            kh.rivets('Leg rivets', [((x + (0.02 if x < -1 else -0.02) * i, y + s * 0.168, 3.65 + i * 0.27), (0, s, 0)) for i in range(6)], p.steel, 0.036, parent=hull)
        kh.panel('Leg badge', (0.62, 0.95), kh.facing((-1.35, y + s * 0.168, 4.4), (0, s, 0)), p.team, p.steel, 0.04, 0.2, 0.024, parent=hull)
        kh.boxes('Guide', [((0.16, 0.12, 2.3), (-1.35, s * 1.0, 4.0))], p.steel, bevel=0.02, parent=hull)
        kh.bars('Leg brace', [((-0.6, s * 1.22, 3.3), (0.95, s * 0.95, 1.6)), ((-2.1, s * 1.22, 3.4), (-3.2, s * 0.95, 1.55))], 0.085, p.burnt, hull, sides=4)
    kit.prism('Crown', [(-2.0, 5.1), (-1.95, 5.55), (-1.7, 5.8), (-1.0, 5.8), (-0.75, 5.55), (-0.7, 5.1)], 2.95, p.steel, bevel=0.06, parent=hull)
    kit.box('Crown plate', (0.62, 2.55, 0.05), (-1.35, 0, 5.82), p.team, bevel=0.015, parent=hull)
    kh.rivets('Crown rivets', [(x, -1.2 + i * 0.3, 5.845) for x in (-1.58, -1.12) for i in range(9) if abs(i - 4) > 1], p.steel, 0.034, parent=hull)
    kit.lathe('Cylinder', [(0, 0.52), (0.1, 0.52), (0.12, 0.4), (1.05, 0.4), (1.07, 0.5), (1.18, 0.5), (1.24, 0.3), (1.36, 0.14)], p.burnt, at=(-1.35, 0, 5.8), axis='Z', segments=36, parent=hull)
    for z in (6.15, 6.4, 6.65):
        kit.lathe('Cylinder band', [(0, 0.4), (0.01, 0.43), (0.07, 0.43), (0.08, 0.4)], p.brass, at=(-1.35, 0, z), axis='Z', segments=36, parent=hull)
    kh.rivets('Cylinder bolts', [((q.x, q.y, 5.89), (0, 0, 1)) for q, _ in kh.ring_spots((-1.35, 0, 0), 0.47, 14)], p.steel, 0.03, parent=hull)
    kh.main('Riser', [(-0.6, 1.42, 2.6), (-0.55, 1.5, 4.2), (-0.7, 1.25, 6.1), (-1.0, 0.3, 6.65)], 0.07, p.brass, p.steel, hull)
    kh.ladder('Ladder', (-2.05, -1.46, 1.75), (-1.75, -1.46, 5.3), p.steel, (1, 0, 0), 0.4, hull)


def barrel(p, gun):
    """A stub mortar leaning back in its sled. The muzzle is the widest thing on the machine."""
    form = [(-1.05, 0.35), (-1.0, 0.62), (-0.75, 0.8), (0.1, 0.8), (0.14, 0.7), (1.75, 0.68), (1.8, 0.84), (2.3, 0.88), (2.36, 0.82), (2.36, 0.56), (0.4, 0.5)]
    turn = -math.radians(LIFT)
    pieces = [
        kit.lathe('Mortar', form, p.burnt, segments=52, parent=gun),
        kit.lathe('Muzzle band', [(1.95, 0.85), (1.96, 0.905), (2.12, 0.915), (2.13, 0.87)], p.team, segments=52, parent=gun, ring=True),
        kh.rivets('Muzzle bolts', kh.ring_spots((1.87, 0, 0), 0.855, 18, 'X'), p.steel, 0.04, parent=gun),
        kh.rivets('Breech bolts', kh.ring_spots((-0.62, 0, 0), 0.795, 16, 'X'), p.steel, 0.045, parent=gun),
        kit.lathe('Anvil cap', [(-0.3, 0.44), (-0.28, 0.5), (0.0, 0.5), (0.02, 0.44)], p.steel, at=(-1.02, 0, 0), segments=30, parent=gun),
    ]
    pieces.append(kit.lathe('Bore', [(2.3, 0.6), (2.34, 0.545), (0.9, 0.535), (0.89, 0.6)], p.soot, segments=40, parent=gun, ring=True))
    pieces.append(kit.lathe('Bore end', [(0.9, 0.55), (0.92, 0.55)], p.soot, segments=40, parent=gun))
    for x in (0.45, 0.9, 1.35):
        pieces.append(kit.lathe('Barrel hoop', [(x, 0.66), (x + 0.02, 0.765), (x + 0.16, 0.765), (x + 0.18, 0.66)], p.steel, segments=44, parent=gun))
    for o in pieces:
        o.matrix_basis = kh.Matrix.Rotation(turn, 4, 'Y') @ o.matrix_basis
    for s in (-1, 1):
        kit.prism('Sled cheek', [(-1.05, -0.45), (-0.85, 0.28), (-0.3, 0.42), (0.35, 0.3), (1.5, 0.95), (1.78, 0.75), (1.7, -0.45)], 0.16, p.steel, y=s * 0.88, bevel=0.03, parent=gun)
        kit.lathe('Trunnion', [(s * 0.7, 0.24), (s * 1.0, 0.24), (s * 1.02, 0.15)], p.brass, axis='Y', segments=22, parent=gun)
        kh.rivets('Sled rivets', [((-0.7 + i * 0.4, s * 0.962, -0.3), (0, s, 0)) for i in range(6)], p.steel, 0.034, parent=gun)
        kh.bars('Buffer', [((1.7, s * 0.62, -0.2), (2.3, s * 0.62, -0.2))], 0.1, p.burnt, gun, sides=14)
    kit.box('Sled bed', (2.7, 1.62, 0.14), (0.32, 0, -0.4), p.dark, bevel=0.03, parent=gun)
    kh.wheel('Elevating wheel', 0.34, 0.06, (0.7, -1.02, 0.12), 'Y', p.brass, 5, parent=gun)


def hammer(p, tup):
    kit.box('Tup', (0.95, 1.72, 0.55), (0, 0, 0), p.steel, bevel=0.07, parent=tup)
    kit.box('Tup nose', (0.62, 0.7, 0.4), (0, 0, -0.42), p.burnt, bevel=0.06, parent=tup)
    kh.boxes('Tup bands', [((1.0, 0.12, 0.6), (0, y, 0)) for y in (-0.55, 0.55)], p.burnt, bevel=0.02, parent=tup)
    kh.bars('Piston', [((0, 0, 0.2), (0, 0, 1.3))], 0.13, p.brass, tup, sides=20)


def spades(p, spade):
    """Hung clear of the ground until the shot, when the kick digs them in."""
    for s in (-1, 1):
        y = s * 0.92
        kit.prism('Spade arm', [(0.1, 0.12), (0.08, -0.2), (-1.0, -0.55), (-1.25, -0.4), (-0.95, -0.12)], 0.2, p.steel, y=y, bevel=0.035, parent=spade)
        kit.lathe('Spade pin', [(-0.2, 0.12), (-0.18, 0.16), (0.18, 0.16), (0.2, 0.12)], p.brass, at=(0, y, 0), axis='Y', segments=18, parent=spade)
        kit.prism('Spade blade', [(-1.0, -0.05), (-1.12, 0.02), (-1.42, -0.5), (-1.5, -0.86), (-1.4, -0.86), (-1.26, -0.5)], 1.35, p.team, y=y, bevel=0.02, parent=spade)
        kh.boxes('Spade ribs', [((0.09, 0.09, 0.62), (-1.17, y + d, -0.32)) for d in (-0.5, 0, 0.5)], p.steel, bevel=0.015, parent=spade)
        for d in (-0.5, -0.17, 0.17, 0.5):
            kit.prism('Spade tooth', [(-1.38, -0.7), (-1.5, -0.68), (-1.6, -1.0), (-1.54, -1.02)], 0.17, p.burnt, y=y + d, bevel=0.01, parent=spade)
        kh.bars('Spade ram', [((0.35, y, 0.5), (-0.4, y, 0.12))], 0.09, p.burnt, spade, sides=14)
        kh.bars('Spade rod', [((-0.35, y, 0.15), (-0.98, y, -0.18))], 0.05, p.steel, spade, sides=12)
    kh.bars('Spade tie', [((-0.75, -0.92, -0.3), (-0.75, 0.92, -0.3))], 0.07, p.burnt, spade, sides=4)


if __name__ == '__main__':
    kit.preview(build, 'drop_forge')
