"""Old Mother, the Kharsa Foundries' land-crawling furnace.

The first smelter the guilds ever built, put on eight crawler tracks when the cliffs fell and never
let go out since. She rams with an iron prow, feeds through a barred maw, and spits slag over it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Vector

import kharsa as kh
import kit

HEART = (-0.9, 0, 2.95)  # Foot of the furnace.


def build():
    p = kh.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (3.35, 0, 6.12), move=kit.aim())
    gun = kit.part('Gun', (0.75, 0, 0.62), turret, kit.recoil(0.5))
    crane = kit.part('Crane', (-4.0, 2.75, 5.0), hull, kit.sway('Z', 24, 0.04))
    flywheel = kit.part('Flywheel', (-5.3, -3.12, 4.15), hull, kit.spin('Y', 0.4))
    running(p, hull)
    prow(p, hull)
    maw(p, hull)
    furnace(p, hull)
    engine_house(p, hull, flywheel)
    slag_gun(p, turret, gun)
    boom(p, crane)
    fittings(p, hull)
    return hull, turret, gun, crane, flywheel


def running(p, hull):
    for x in (3.55, -4.35):
        for side in (-1, 1):
            for y in (2.42, 3.62):
                kh.crawler(side * y, [(x - 2.05, 1.08, 0.66), (x + 2.05, 1.08, 0.66), (x - 1.05, 0.8, 0.6), (x, 0.8, 0.6), (x + 1.05, 0.8, 0.6)], p, hull, side=side)
            kit.prism('Bogie', [(x - 1.7, 1.0), (x - 0.7, 2.3), (x + 0.7, 2.3), (x + 1.7, 1.0), (x + 1.0, 0.7), (x - 1.0, 0.7)], 0.2, p.dark, y=side * 3.02, bevel=0.03, parent=hull)
            guard = [(x - 2.95, 1.5), (x - 2.35, 2.05), (x + 2.35, 2.05), (x + 2.95, 1.5), (x + 2.85, 1.42), (x + 2.3, 1.93), (x - 2.3, 1.93), (x - 2.85, 1.42)]
            kit.prism('Track guard', guard, 2.42, p.team, y=side * 3.03, bevel=0.02, parent=hull)
            kh.boxes('Guard straps', [((0.12, 2.5, 0.06), (x + d, side * 3.03, 2.07)) for d in (-1.6, 0, 1.6)], p.steel, bevel=0.015, parent=hull)
            kh.rivets('Guard rivets', [(x - 2.1 + i * 0.42, side * 4.12, 2.05) for i in range(11)], p.steel, 0.045, parent=hull)
    # The great frame: two girders and a riveted deck.
    kit.box('Deck', (13.6, 5.6, 0.5), (-0.6, 0, 2.62), p.plate, bevel=0.05, parent=hull)
    for side in (-1, 1):
        kit.box('Girder', (13.4, 0.3, 0.95), (-0.6, side * 2.75, 2.45), p.steel, bevel=0.04, parent=hull)
        kh.boxes('Girder ribs', [((0.12, 0.14, 0.85), (-7.0 + i * 0.8, side * 2.95, 2.45)) for i in range(17)], p.steel, bevel=0.015, parent=hull)
        kh.rivets('Girder rivets', [((-6.8 + i * 0.4, side * 2.9, z), (0, side, 0)) for i in range(32) for z in (2.08, 2.82)], p.steel, 0.042, parent=hull)


def prow(p, hull):
    """A plough wide enough to flatten a wall, with a cast beak on the centre line."""
    bm = bmesh.new()
    for at in ((8.6, 0, 0.42), (6.3, 4.1, 0.5), (6.3, -4.1, 0.5), (5.7, 3.4, 0.6), (5.7, -3.4, 0.6), (7.75, 0, 2.75), (6.0, 3.85, 2.35), (6.0, -3.85, 2.35), (5.3, 3.0, 2.8), (5.3, -3.0, 2.8)):
        bm.verts.new(at)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    kit._bevel(bm, 0.05)
    kit._object('Plough', bm, p.steel, hull)
    kit.prism('Beak', [(6.6, 2.85), (7.9, 2.95), (8.9, 2.3), (9.35, 1.25), (9.2, 0.75), (8.5, 0.32), (7.0, 0.32)], 0.75, p.burnt, bevel=0.12, parent=hull)
    kh.rivets('Beak bolts', [((x, s * 0.375, z), (0, s, 0)) for s in (-1, 1) for x, z in ((8.0, 2.55), (8.5, 2.1), (8.8, 1.5), (8.7, 0.95))], p.steel, 0.075, parent=hull)
    for s in (-1, 1):
        low, high = Vector((8.6, 0, 0.42)), Vector((7.75, 0, 2.75))
        far_low, far_high = Vector((6.3, s * 4.1, 0.5)), Vector((6.0, s * 3.85, 2.35))
        out = (far_low - low).cross(high - low) * -s
        out = out if out.x > 0 else -out
        out.normalize()
        for i in range(1, 6):
            t = i / 5.6
            a, b = low.lerp(far_low, t), high.lerp(far_high, t)
            kh.bars('Plough rib', [(a + out * 0.03, b + out * 0.03)], 0.12, p.burnt, hull, sides=4)
        for t in (0.27, 0.62):
            a, b = (low.lerp(high, 0.5).lerp(far_low.lerp(far_high, 0.5), t + d) for d in (-0.075, 0.075))
            mid = (a + b) / 2 + out * 0.02
            kh.panel('Plough plate', (0.62, 1.55), kh.facing(mid, out), p.team, p.steel, 0.05, 0.26, 0.042, parent=hull)
        for i in range(6):
            a = low.lerp(far_low, (i + 0.9) / 6.2) + out * 0.12
            kit.box('Plough tooth', (0.5, 0.3, 0.2), a, p.burnt, bevel=0.04, rot=(0, 0, s * 29), parent=hull)
        kh.bars('Plough prop', [((5.6, s * 2.2, 2.7), (4.9, s * 1.9, 3.6))], 0.12, p.steel, hull, sides=8)


def maw(p, hull):
    """The feeding house: a barred mouth of fire over the prow."""
    kit.prism('Maw house', [(1.2, 2.8), (1.2, 5.9), (4.6, 5.9), (5.25, 5.2), (5.45, 2.8)], 4.5, p.plate, bevel=0.08, taper=0.18, parent=hull)
    kit.prism('Maw brow', [(4.3, 5.75), (5.35, 5.75), (6.0, 5.2), (5.95, 4.95), (5.2, 5.1)], 4.1, p.team, bevel=0.05, parent=hull)
    kh.rivets('Brow rivets', [(4.75, -1.85 + i * 0.37, 5.75) for i in range(11)], p.steel, 0.05, parent=hull)
    arch = [math.pi * i / 12 for i in range(13)]
    ring = [(5.5, -1.62, 2.9)] + [(5.45, -1.62 * math.cos(a), 3.75 + 1.05 * math.sin(a)) for a in arch] + [(5.5, 1.62, 2.9)]
    face = bmesh.new()
    face.faces.new([face.verts.new((5.42, y, z)) for _, y, z in ring])
    kit._object('Maw fire', face, p.molten, hull)
    kit.pipe('Maw ring', ring, 0.24, p.burnt, parent=hull, smooth=False)
    kh.rivets('Maw bolts', [((x + 0.22, y, z), (1, 0, 0)) for x, y, z in ring], p.steel, 0.075, parent=hull)
    # Jaws: iron teeth from above and below that never quite meet.
    for i in range(6):
        y = -1.25 + i * 0.5
        top = 3.75 + 1.05 * math.sqrt(1 - (y / 1.62) ** 2)
        kit.prism('Upper tooth', [(5.42, top), (5.72, top), (5.66, top - 0.62), (5.5, top - 0.78)], 0.24, p.steel, y=y, bevel=0.03, parent=hull)
        if i < 5:
            kit.prism('Lower tooth', [(5.42, 2.85), (5.78, 2.85), (5.7, 3.35), (5.54, 3.55)], 0.24, p.steel, y=y + 0.25, bevel=0.03, parent=hull)
    kit.box('Sill', (0.6, 3.9, 0.22), (5.65, 0, 2.85), p.burnt, bevel=0.05, parent=hull)
    for s in (-1, 1):
        kh.headlamp((5.55, s * 1.95, 4.75), p, hull, 0.2)
        for x in (2.1, 3.7):
            kh.grille('Side grille', (0.95, 0.85), kh.facing((x, s * 2.2, 4.35), (0, s, 0.055)), p.fire, p.burnt, 6, parent=hull)
        kh.rivets('House rivets', [((1.45 + i * 0.4, s * 2.12, 5.6), (0, s, 0.06)) for i in range(9)], p.steel, 0.042, parent=hull)
        kh.boxes('House ribs', [((0.14, 0.14, 2.9), (x, s * 2.2, 4.3)) for x in (1.4, 2.9, 4.5)], p.steel, bevel=0.02, parent=hull)


def furnace(p, hull):
    x, y, z = HEART
    kit.lathe('Furnace', [(0, 2.35), (0.5, 2.5), (1.9, 2.72), (2.5, 2.62), (4.6, 1.85), (4.75, 2.05), (5.3, 2.1), (5.35, 1.65), (4.6, 1.5)], p.burnt, at=HEART, axis='Z', segments=52, parent=hull)
    kit.lathe('Throat', [(4.85, 1.62), (4.9, 1.6)], p.hot, at=HEART, axis='Z', segments=40, parent=hull)
    kh.bars('Throat bars', [((x + 1.75 * math.cos(a), 1.75 * math.sin(a), z + 5.3), (x - 1.75 * math.cos(a), -1.75 * math.sin(a), z + 5.3)) for a in (0, math.pi / 3, 2 * math.pi / 3)], 0.075, p.steel, hull, sides=4)
    for h, r in ((0.55, 2.52), (1.85, 2.73), (3.4, 2.32), (4.2, 2.02)):
        kit.lathe('Hoop', [(h, r - 0.05), (h + 0.01, r + 0.07), (h + 0.24, r + 0.07), (h + 0.25, r - 0.05)], p.steel, at=HEART, axis='Z', segments=52, parent=hull)
        kh.rivets('Hoop rivets', kh.ring_spots((x, y, z + h + 0.125), r + 0.065, 30), p.steel, 0.045, parent=hull)
    kit.lathe('Collar', [(4.85, 2.06), (4.86, 2.17), (5.12, 2.17), (5.13, 2.06)], p.team, at=HEART, axis='Z', segments=52, parent=hull, ring=True)
    # Tapping ports round the belly, and air mains that feed them.
    for a in (-150, -112, -68, 68, 112, 150):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        kh.grille('Port', (0.55, 0.5), kh.facing((x + 2.6 * c, y + 2.6 * s, z + 1.2), (c, s, -0.12)), p.fire, p.steel, 4, parent=hull)
        kh.main('Blast pipe', [(x + 2.6 * c, y + 2.6 * s, z + 0.75), (x + 2.95 * c, y + 2.95 * s, z + 0.6), (x + 3.0 * c, y + 3.0 * s, z + 0.1)], 0.12, p.burnt, p.steel, hull, collars=(1,))
    # The walkway round her shoulders.
    kit.lathe('Walkway', [(2.62, 2.45), (2.62, 3.4), (2.72, 3.4), (2.72, 2.45)], p.dark, at=HEART, axis='Z', segments=44, parent=hull, ring=True)
    ring = [(x + 3.32 * math.cos(math.tau * i / 26), 3.32 * math.sin(math.tau * i / 26), z + 2.72) for i in range(27)]
    kit.railing('Walkway rail', ring, p.steel, height=0.85, spacing=0.9, thick=0.03, parent=hull)
    kh.bars('Walkway brackets', [((x + 2.6 * math.cos(a), 2.6 * math.sin(a), z + 1.9), (x + 3.3 * math.cos(a), 3.3 * math.sin(a), z + 2.62)) for a in (math.tau * i / 13 for i in range(13))], 0.06, p.steel, hull, sides=4)
    for a in (-128, -90, -52, 52, 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        kh.chain('Hanging chain', kh.sag((x + 3.38 * c, 3.38 * s, z + 2.62), (x + 3.38 * math.cos(math.radians(a + 26)), 3.38 * math.sin(math.radians(a + 26)), z + 2.62), 0.7, 11), p.dark, 0.26, 0.035, hull)
    kh.ladder('Furnace ladder', (x + 0.4, -2.72, z + 2.7), (x + 0.4, -2.0, z + 5.2), p.steel, (1, 0, 0), 0.5, hull)


def engine_house(p, hull, flywheel):
    kit.box('Engine house', (3.6, 4.7, 2.1), (-5.55, 0, 3.9), p.plate, bevel=0.07, parent=hull)
    kit.prism('Engine roof', [(-7.5, 4.9), (-7.2, 5.35), (-5.9, 5.62), (-5.2, 5.62), (-3.8, 5.35), (-3.6, 4.9)], 5.0, p.steel, bevel=0.05, parent=hull)
    for s in (-1, 1):
        kh.panel('Roof panel', (1.5, 1.35), kh.facing((-5.55, s * 1.55, 5.62), (0, 0, 1)), p.team, p.steel, 0.05, 0.3, 0.04, parent=hull)
        kh.boxes('House ribs', [((0.14, 0.14, 2.1), (x, s * 2.38, 3.9)) for x in (-7.2, -6.0, -4.6, -3.95)], p.steel, bevel=0.02, parent=hull)
        kh.window('House window', (0.8, 0.9), kh.facing((-6.6, s * 2.36, 4.1), (0, s, 0)), p.warm, p.steel, cols=2, rows=2, parent=hull)
    kh.grille('Rear fire', (2.4, 0.9), kh.facing((-7.36, 0, 3.75), (-1, 0, 0)), p.fire, p.burnt, 10, parent=hull)
    for (x, y), tall, r in (((-6.75, -1.55), 5.6, 0.46), ((-6.75, 1.55), 5.0, 0.46), ((-4.45, -1.6), 4.5, 0.38), ((-6.85, 0.0), 6.3, 0.5)):
        kh.stack('Stack', (x, y, 5.1), tall, r, p.burnt, p.team if tall > 5.2 else p.steel, hull, p.fire, bands=3)
    kh.bars('Stack stays', [((-6.75, -1.55, 8.6), (-6.85, 0, 8.9)), ((-6.75, 1.55, 8.6), (-6.85, 0, 8.9)), ((-6.75, -1.55, 8.4), (-4.45, -1.6, 8.2))], 0.05, p.steel, hull, sides=4)
    for s in (-1, 1):
        kh.main('Hot main', [(-4.4, s * 0.8, 5.5), (-3.9, s * 0.8, 6.5), (-3.3, s * 0.75, 7.3), (-2.4, s * 0.6, 7.7)], 0.27, p.burnt, p.steel, hull, collars=(0, 1, 2, -1))
    # Flywheel and its crank on the near side.
    kh.wheel('Wheel', 1.12, 0.2, (0, 0, 0), 'Y', p.burnt, 6, parent=flywheel)
    kh.bars('Crank', [((0.55, -0.1, 0.3), (0.55, -0.32, 0.3))], 0.07, p.brass, flywheel, sides=12)
    kh.bars('Flywheel axle', [((-5.3, -2.2, 4.15), (-5.3, -3.35, 4.15))], 0.11, p.steel, hull, sides=14)
    kit.lathe('Cylinder', [(-0.62, 0.3), (-0.58, 0.36), (0.58, 0.36), (0.62, 0.3)], p.brass, at=(-3.35, -2.72, 3.55), segments=26, parent=hull)
    kh.bars('Rod', [((-3.9, -2.72, 3.55), (-4.7, -3.0, 3.9))], 0.06, p.steel, hull, sides=10)


def slag_gun(p, turret, gun):
    kit.lathe('Turret ring', [(-0.24, 1.55), (0.05, 1.55), (0.1, 1.45), (0.16, 1.45)], p.dark, axis='Z', segments=48, parent=turret)
    kit.prism('Turret shell', [(-1.35, 0.12), (-1.5, 0.75), (-1.05, 1.25), (0.35, 1.25), (1.05, 0.95), (1.15, 0.12)], 2.5, p.plate, bevel=0.08, taper=0.3, parent=turret)
    kh.panel('Turret roof', (1.5, 1.05), kh.facing((-0.35, 0, 1.25), (0, 0, 1)), p.team, p.steel, 0.05, 0.25, 0.038, parent=turret)
    kit.lathe('Hatch', [(0, 0.34), (0.1, 0.34), (0.16, 0.24)], p.steel, at=(-0.35, 0.0, 1.29), axis='Z', segments=26, parent=turret)
    for s in (-1, 1):
        kh.panel('Cheek', (1.3, 0.72), kh.facing((-0.2, s * 1.13, 0.66), (0, s, 0.27)), p.steel, p.steel, 0.07, 0.26, 0.038, parent=turret)
        kit.lathe('Slag tank', [(0, 0.2), (0.05, 0.27), (0.75, 0.27), (0.85, 0.14)], p.burnt, at=(-1.62, s * 0.55, 0.15), axis='Z', segments=22, parent=turret)
    kit.box('Mantlet', (0.6, 1.15, 0.85), (0.25, 0, 0), p.steel, bevel=0.12, parent=gun)
    kit.lathe('Barrel', [(0.4, 0.4), (1.1, 0.36), (1.12, 0.3), (2.1, 0.32), (2.12, 0.46), (2.55, 0.5), (2.6, 0.46), (2.6, 0.3), (1.6, 0.24)], p.burnt, segments=36, parent=gun)
    kit.lathe('Barrel fire', [(1.75, 0.27), (1.77, 0.27)], p.fire, segments=26, parent=gun)
    for x in (0.7, 1.35, 1.75):
        kit.lathe('Barrel hoop', [(x, 0.3), (x + 0.01, 0.42), (x + 0.15, 0.42), (x + 0.16, 0.3)], p.steel, segments=34, parent=gun, ring=True)


def boom(p, crane):
    """The mending crane, with a gun barrel for some luckier tank on its hook."""
    kit.lathe('Post', [(-2.1, 0.42), (-0.2, 0.36), (-0.15, 0.55), (0.02, 0.55)], p.steel, axis='Z', segments=26, parent=crane)
    kit.box('Cab', (1.15, 1.0, 1.05), (-0.1, 0.1, 0.56), p.team, bevel=0.06, parent=crane)
    kit.box('Cab glass', (0.05, 0.75, 0.5), (0.48, 0.1, 0.7), p.warm, bevel=0.01, parent=crane)
    kit.box('Counterweight', (0.75, 1.1, 0.75), (-1.1, 0, 0.6), p.burnt, bevel=0.07, parent=crane)
    # Slewed out over the side, where it clears the furnace.
    tip = (2.0, 3.9, 3.0)
    kh.truss('Boom', (0.2, 0.35, 1.0), tip, 0.62, 0.55, p.steel, 8, 0.055, 0.45, crane)
    kh.bars('Boom stay', [((-0.8, -0.1, 1.0), (-0.5, 0.0, 2.6)), ((-0.5, 0.0, 2.6), tip), ((-0.1, 0.1, 1.1), (-0.5, 0.0, 2.6))], 0.035, p.dark, crane)
    kit.lathe('Sheave', [(-0.07, 0.26), (-0.02, 0.21), (0.02, 0.21), (0.07, 0.26)], p.brass, at=tip, segments=22, parent=crane)
    kh.chain('Fall', [tip, (2.0, 3.9, 0.55)], p.dark, 0.24, 0.034, crane)
    kit.box('Hook block', (0.3, 0.3, 0.42), (2.0, 3.9, 0.4), p.team, bevel=0.05, parent=crane)
    for s in (-1, 1):
        kh.bars('Sling', [((2.0, 3.9, 0.25), (2.0 + s * 0.8, 3.9, -0.35))], 0.025, p.dark, crane)
    kit.lathe('Slung barrel', [(-1.5, 0.19), (-0.3, 0.17), (1.1, 0.13), (1.12, 0.2), (1.5, 0.2), (1.5, 0.12)], p.rust, at=(2.0, 3.9, -0.5), segments=20, parent=crane)


def fittings(p, hull):
    # Deck rails, a mess door with steps for the shift she carries, crates and tanks.
    for s in (-1, 1):
        kit.railing('Deck rail', [(-3.5, s * 2.85, 2.9), (0.9, s * 2.85, 2.9)] if s > 0 else [(-0.6, s * 2.85, 2.9), (0.9, s * 2.85, 2.9)], p.steel, height=0.85, spacing=0.75, thick=0.028, parent=hull)
        kh.main('Fuel main', [(1.4, s * 2.55, 3.05), (-1.5, s * 2.9, 3.05), (-3.6, s * 2.6, 3.1)], 0.13, p.brass, p.steel, hull)
        for x in (4.9, 5.35):
            kit.lathe('Quench tank', [(0, 0.2), (0.06, 0.26), (1.1, 0.26), (1.22, 0.12)], p.burnt if x < 5 else p.brass, at=(x - 0.2, s * 2.55, 2.87), axis='Z', segments=20, parent=hull)
    frame = kh.facing((1.8, -2.35, 3.6), (0, -1, 0.05))
    kh.panel('Door', (0.95, 1.35), frame, p.team, p.steel, 0.09, 0.24, 0.035, parent=hull)
    kit.box('Door lamp', (0.22, 0.16, 0.14), (1.8, -2.5, 4.5), p.lamp, bevel=0.03, parent=hull)
    kh.boxes('Steps', [((1.0, 0.34, 0.07), (1.8, -2.9 - i * 0.28, 2.8 - i * 0.24)) for i in range(6)], p.dark, bevel=0.01, parent=hull)
    kh.bars('Step rails', [((x, -2.9, 3.6), (x, -4.35, 2.35)) for x in (1.28, 2.32)] + [((x, -4.35, 1.55), (x, -4.35, 2.35)) for x in (1.28, 2.32)], 0.03, p.steel, hull)


if __name__ == '__main__':
    kit.preview(build, 'old_mother', turn=-12)
