"""Grapeshot Tower, the Kharsa Foundries' answer to aircraft.

A girder mast off a mine head, a turning platform, and five blunderbuss barrels spread like a hand
of cards. Nobody aims it so much as points it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix, Vector

import kharsa as kh
import kit

TEXTURE = 1024
RISE = 34  # How far the barrels point up, in degrees.
FAN = (-38, -19, 0, 19, 38)


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 3.55), move=kit.aim())
    gun = kit.part('Gun', (0.05, 0, 1.0), turret, kit.recoil(0.26))
    kit.footing(1, p.stone, hull)
    mast(p, hull)
    platform(p, turret)
    barrels(p, gun)
    return hull, turret, gun


def mast(p, hull):
    kit.box('Block', (2.6, 2.6, 0.65), (0, 0, 0.55), p.brick, bevel=0.05, parent=hull)
    kit.box('Block cap', (2.75, 2.75, 0.14), (0, 0, 0.92), p.stone, bevel=0.05, parent=hull)
    kit.lattice('Mast', (0, 0, 0.95), (0, 0, 3.3), 2.0, 1.25, p.steel, bays=3, thick=0.085, parent=hull)
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box('Mast foot', (0.46, 0.46, 0.18), (sx, sy, 1.04), p.dark, bevel=0.03, parent=hull)
            kh.rivets('Foot bolts', [(sx + a * 0.15, sy + b * 0.15, 1.12) for a in (-1, 1) for b in (-1, 1)], p.steel, 0.032, parent=hull)
    kit.lathe('Mast head', [(3.18, 0.95), (3.22, 1.02), (3.4, 1.02), (3.42, 0.9), (3.54, 0.9)], p.dark, axis='Z', segments=36, parent=hull)
    # The shot hoist runs up the middle, from a hopper of scrap at the foot.
    kit.box('Hoist tube', (0.4, 0.4, 2.4), (0, 0, 2.05), p.burnt, bevel=0.03, parent=hull)
    kh.grille('Winch fire', (0.6, 0.42), kh.facing((-1.31, 0.55, 0.6), (-1, 0, 0)), p.fire, p.dark, 5, 0.08, hull)
    kh.tub('Hopper', (-1.62, -0.95, -0.9, -0.15), (-1.72, -0.85, -1.02, -0.03), 0.95, 1.5, 0.05, p.team, hull)
    kh.scrap('Shot', (-1.66, -0.96), (-0.9, -0.1), 1.36, 0.2, 10, p, hull, seed=3, size=0.42)
    kh.bars('Hopper legs', [((x, y, 0.3), (x, y, 1.0)) for x in (-1.58,) for y in (-0.86, -0.2)], 0.045, p.steel, hull, sides=4)
    kh.ladder('Ladder', (0.4, -1.2, 0.95), (0.4, -0.78, 3.35), p.steel, (1, 0, 0), 0.4, hull)
    for i, (x, y) in enumerate(((1.5, 1.3), (1.55, 0.88), (1.12, 1.52))):
        kit.lathe('Powder keg', [(0, 0.15), (0.12, 0.19), (0.34, 0.19), (0.46, 0.15)], p.timber if i else p.team, at=(x, y, 0.3), axis='Z', segments=18, parent=hull)
        for z in (0.1, 0.34):
            kit.lathe('Keg hoop', [(z, 0.17), (z, 0.2), (z + 0.04, 0.2), (z + 0.04, 0.17)], p.steel, at=(x, y, 0.3), axis='Z', segments=18, parent=hull, ring=True)


def platform(p, turret):
    kit.lathe('Platform', [(0, 0.9), (0.04, 1.42), (0.14, 1.42), (0.14, 0.3)], p.dark, axis='Z', segments=12, parent=turret)
    kit.lathe('Platform edge', [(-0.02, 1.38), (-0.02, 1.47), (0.2, 1.47), (0.2, 1.38)], p.team, axis='Z', segments=12, parent=turret, ring=True)
    rail = [(1.4 * math.cos(math.radians(a)), 1.4 * math.sin(math.radians(a)), 0.14) for a in range(75, 286, 30)]
    kit.railing('Platform rail', rail, p.steel, height=0.62, spacing=0.7, thick=0.022, parent=turret)
    for s in (-1, 1):
        kit.prism('Cheek', [(-0.5, 0.12), (-0.24, 1.12), (0.0, 1.28), (0.24, 1.12), (0.5, 0.12), (0.24, 0.12), (0.0, 0.7), (-0.24, 0.12)], 0.14, p.plate, y=s * 0.98, bevel=0.025, parent=turret)
        kit.lathe('Bearing', [(s * 0.92, 0.17), (s * 1.08, 0.19), (s * 1.12, 0.1)], p.brass, at=(0.05, 0, 1.0), axis='Y', segments=22, parent=turret)
    kh.wheel('Elevating cog', 0.32, 0.06, (0.05, 1.18, 1.0), 'Y', p.burnt, 5, 12, parent=turret)
    kh.boxes('Deck planks', [((0.05, 2.0 - abs(x) * 0.7, 0.03), (x, 0, 0.15)) for x in (-0.95, -0.6, -0.25, 0.1, 0.45, 0.8, 1.1)], p.steel, parent=turret)
    for i, y in enumerate((-0.35, 0.05, 0.42)):
        kit.lathe('Shot tin', [(0, 0.14), (0.3, 0.14), (0.32, 0.1)], p.team if i == 1 else p.brass, at=(1.08, y, 0.15), axis='Z', segments=16, parent=turret)
    kit.box('Seat', (0.32, 0.36, 0.07), (-0.95, -0.42, 0.55), p.canvas, bevel=0.025, parent=turret)
    kh.bars('Seat post', [((-0.95, -0.42, 0.14), (-0.95, -0.42, 0.52)), ((-1.1, -0.42, 0.55), (-1.16, -0.42, 0.95))], 0.035, p.steel, turret, sides=8)
    kit.lathe('Drum magazine', [(-0.24, 0.24), (-0.22, 0.3), (0.22, 0.3), (0.24, 0.24)], p.brass, at=(-0.72, 0.42, 0.46), axis='Y', segments=26, parent=turret)
    kit.lathe('Search lamp', [(-0.14, 0.09), (-0.05, 0.17), (0.12, 0.19), (0.14, 0.15)], p.steel, at=(0.42, -1.2, 0.62), segments=22, parent=turret)
    kit.lathe('Search glass', [(0.12, 0.15), (0.135, 0.14)], p.lamp, at=(0.42, -1.2, 0.62), segments=22, parent=turret)
    kh.bars('Lamp arm', [((0.35, -1.2, 0.14), (0.4, -1.2, 0.48))], 0.035, p.steel, turret, sides=8)


def barrels(p, gun):
    """Everything here is built level, then tipped up together."""
    tip = Matrix.Rotation(-math.radians(RISE), 4, 'Y')
    kit.lathe('Axle', [(-0.95, 0.12), (0.95, 0.12)], p.steel, axis='Y', segments=20, parent=gun)
    pieces = []
    for i, a in enumerate(FAN):
        turn = tip @ Matrix.Rotation(math.radians(a), 4, 'Z') @ Matrix.Scale(1.14, 4)
        form = [(-0.28, 0.11), (-0.24, 0.17), (0.35, 0.17), (0.38, 0.13), (1.05, 0.125), (1.5, 0.17), (1.82, 0.27), (1.9, 0.275), (1.9, 0.235), (1.45, 0.12), (0.9, 0.09)]
        made = [
            kit.lathe('Barrel', form, p.burnt, at=(0.25, 0, 0), segments=26, parent=gun),
            kit.lathe('Barrel hoop', [(0.62, 0.11), (0.62, 0.17), (0.72, 0.17), (0.72, 0.11)], p.steel, at=(0.25, 0, 0), segments=26, parent=gun, ring=True),
            kit.lathe('Mouth band', [(1.68, 0.2), (1.68, 0.265), (1.8, 0.29), (1.8, 0.22)], p.team if i % 2 == 0 else p.brass, at=(0.25, 0, 0), segments=26, parent=gun, ring=True),
            kit.box('Lock', (0.24, 0.12, 0.14), (0.2, 0, 0.17), p.brass, bevel=0.02, parent=gun),
        ]
        for o in made:
            o.matrix_basis = turn @ o.matrix_basis
        pieces += made
    level = [
        kit.box('Breech beam', (0.4, 1.35, 0.34), (0.02, 0, -0.02), p.steel, bevel=0.05, parent=gun),
        kit.box('Breech plate', (0.3, 1.1, 0.05), (-0.02, 0, 0.17), p.team, bevel=0.015, parent=gun),
        kh.rivets('Breech rivets', [(-0.02, -0.46 + 0.184 * k, 0.193) for k in range(6)], p.steel, 0.026, parent=gun),
        kh.bars('Spreader', [((0.25 + 1.12 * math.cos(math.radians(a)), 1.12 * math.sin(math.radians(a)), -0.12), (0.25 + 1.12 * math.cos(math.radians(b)), 1.12 * math.sin(math.radians(b)), -0.12)) for a, b in zip(FAN, FAN[1:])], 0.05, p.steel, gun, sides=4),
        kit.lathe('Trough', [(-0.55, 0.12), (0.55, 0.12)], p.brass, at=(-0.24, 0, 0.12), axis='Y', segments=18, parent=gun),
    ]
    for o in level:
        o.matrix_basis = tip @ o.matrix_basis


if __name__ == '__main__':
    kit.preview(build, 'grapeshot_tower', turn=205, building=True)
