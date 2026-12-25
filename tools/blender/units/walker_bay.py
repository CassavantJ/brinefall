"""Walker Bay, the Boreal Signal's factory.

A tall gantry hall with no front wall. Inside, a crane carries the half-built legs of a walker, feet
dangling, between two storeys of work platforms.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit

TALL = 8.6
IN = 3.15  # Half the clear width of the bay.


def build():
    p = boreal.paints(patch=0.8)
    deck = kit.painted('Bay deck', '3f4854', bare='7d8794', rough=0.5, wear=0.35, dust_amount=0.04)
    hull = kit.part('Hull')
    kit.footing(3, p.concrete, hull)
    crane = kit.part('Crane', (-1.95, 0, TALL + 0.35), hull, kit.bob(0.6, 0.05, axis='X'))
    boreal.box('Bay floor', (9.6, IN * 2, 0.1), (-0.5, 0, 0.32), deck, bevel=0.02, parent=hull)
    for y in (-2.3, 2.3):
        boreal.box('Floor light', (8.6, 0.12, 0.05), (-0.8, y, 0.385), p.glow, bevel=0, parent=hull)
        boreal.box('Floor rail', (9.4, 0.14, 0.09), (-0.5, y * 0.72, 0.4), p.steel, bevel=0.01, parent=hull)

    # Side blocks: insulated walls between black portal frames, each frame a leaning buttress.
    for side in (-1, 1):
        y = side * 4.2
        boreal.box('Side block', (9.4, 1.9, TALL - 0.5), (0.3, y, 0.3 + (TALL - 0.5) / 2), p.lagging, bevel=0.06, parent=hull)
        boreal.box('Side plinth', (9.7, 2.2, 0.8), (0.3, y, 0.65), p.black, bevel=0.06, parent=hull)
        for i, x in enumerate((-4.4, -2.05, 0.3, 2.65, 5.0)):
            boreal.limb('Buttress', (x, side * 5.45, 0.3), (x, side * 4.75, TALL + 0.1), [(0, 0.42, 0.6), (0.5, 0.36, 0.5), (1, 0.34, 0.44)], p.black, hull, across=(1, 0, 0), bevel=0.03)
            boreal.limb('Inner post', (x, side * 3.12, 0.3), (x, side * 3.12, TALL), [(0, 0.34, 0.34), (1, 0.34, 0.34)], p.black, hull, across=(1, 0, 0), bevel=0.02)
            if i < 4:
                m = x + 1.175
                boreal.box('Wall panel', (1.7, 0.08, 2.0), (m, side * 5.18, 5.9), p.team if i % 2 == 0 else p.grey, bevel=0.03, rot=(side * 4.5, 0, 0), parent=hull)
                boreal.box('Wall window', (1.4, 0.06, 0.4), (m, side * 5.17, 3.9), p.warm, bevel=0.01, parent=hull)
                boreal.box('Window hood', (1.6, 0.3, 0.06), (m, side * 5.26, 4.2), p.steel, bevel=0.01, rot=(side * -10, 0, 0), parent=hull)
                for z in (1.6, 2.5):
                    boreal.finned('Heater', (m - 0.8, side * 5.3, z), (m + 0.8, side * 5.3, z), 0.07, p, hull, spacing=0.19, reach=2.1)
                boreal.box('Bay light', (1.6, 0.05, 0.14), (m, side * 3.22, 6.9), p.lamp if i == 1 else p.glow, bevel=0, parent=hull)
        # Two storeys of platforms along the inner wall.
        for z in (2.9, 5.1):
            boreal.box('Platform', (8.4, 0.8, 0.1), (0.4, side * 2.85, z), p.grey, bevel=0.02, parent=hull)
            kit.railing('Platform rail', [(-3.8, side * 2.48, z + 0.05), (4.5, side * 2.48, z + 0.05)], p.steel, height=0.8, spacing=1.0, parent=hull)
        boreal.ladder((-4.0, side * 2.75, 0.4), (-4.0, side * 2.75, 5.9), p, hull)

        # Roof over each side: a deck edged in violet, under snow, with plant on it.
        boreal.box('Roof deck', (10.0, 2.3, 0.24), (0.3, side * 4.15, TALL + 0.02), p.black, bevel=0.05, parent=hull)
        boreal.box('Roof edge', (10.05, 0.22, 0.36), (0.3, side * 5.2, TALL + 0.06), p.team, bevel=0.04, parent=hull)
        boreal.snow('Roof snow', boreal.on_flat((-4.6, side * 4.15 - 0.95, TALL + 0.14), (5.2, side * 4.15 + 0.95, TALL + 0.14)), p, hull, across=64, along=16, thick=0.24, cover=0.5, seed=4 + side, fade=(0.12, 0.12))
        boreal.icicles([(-4.6 + i * 0.27, side * 5.3, TALL - 0.1) for i in range(36) if (i * 5 + side) % 7 < 4], p, hull, size=(0.2, 0.75), seed=side + 3, thick=0.05)
        for x in (-2.6, 2.2):
            kit.lathe('Roof cowl', [(0, 0.42), (0.35, 0.4), (0.4, 0.56), (0.62, 0.56), (0.8, 0.3), (0.84, 0.1)], p.grey, at=(x, side * 4.3, TALL + 0.12), axis='Z', segments=30, parent=hull)
            kit.lathe('Cowl band', [(0.44, 0.54), (0.44, 0.6), (0.56, 0.6), (0.56, 0.54)], p.team, at=(x, side * 4.3, TALL + 0.12), axis='Z', segments=30, parent=hull, ring=True)
        # The crane's rails, on brackets over the bay.
        boreal.beam('Crane rail', (-5.3, side * 2.75, TALL + 0.18), (5.2, side * 2.75, TALL + 0.18), 0.3, 0.42, p.grey, hull, bevel=0.03)
        boreal.box('Rail stripe', (10.0, 0.05, 0.2), (0.0, side * 2.93, TALL + 0.2), p.glow, bevel=0, parent=hull)

    # Roof girders across the bay, left open so the work shows from above.
    for x in (0.3, 2.65, 5.0):
        boreal.beam('Roof girder', (x, -3.2, TALL + 0.75), (x, 3.2, TALL + 0.75), 0.3, 0.36, p.black, hull, across=(1, 0, 0), bevel=0.03)
        for side in (-1, 1):
            boreal.rod('Girder strut', (x, side * 3.1, TALL + 0.1), (x, side * 1.6, TALL + 0.7), 0.06, p.steel, hull)
    boreal.box('Back wall', (0.4, 6.4, TALL - 0.3), (4.95, 0, 0.3 + (TALL - 0.3) / 2), p.black, bevel=0.05, parent=hull)
    boreal.limb('Back roof', (2.7, 0, TALL + 0.98), (5.3, 0, TALL + 0.98), [(0, 6.3, 0.12), (1, 6.3, 0.12)], p.grey, hull)
    boreal.snow('Back snow', boreal.on_flat((2.6, -3.1, TALL + 1.04), (5.35, 3.1, TALL + 1.04)), p, hull, across=26, along=48, thick=0.26, cover=0.58, seed=14, fade=(0.06, 0.06))
    for y in (-1.8, 0, 1.8):
        boreal.box('Back light', (0.05, 1.1, 2.4), (4.73, y, 5.4), p.glow, bevel=0.01, parent=hull)
        for z in (4.6, 5.4, 6.2):
            boreal.box('Back bar', (0.09, 1.2, 0.07), (4.71, y, z), p.steel, bevel=0, parent=hull)

    # The mouth: a deep portal with a violet lintel, lamps and folded doors.
    for side in (-1, 1):
        boreal.limb('Portal post', (-4.85, side * 3.35, 0.3), (-4.85, side * 3.2, TALL + 0.3), [(0, 0.9, 0.9), (0.08, 0.7, 0.7), (0.92, 0.66, 0.66), (1, 0.8, 0.8)], p.black, hull, bevel=0.05)
        for i in range(4):
            z = 1.5 + i * 1.75
            boreal.box('Portal light', (0.06, 0.34, 0.8), (-5.21, side * 3.28, z), p.glow, bevel=0.01, parent=hull)
        for i in range(3):
            boreal.box('Folded door', (0.12, 0.72, TALL - 1.4), (-4.95 + i * 0.05, side * (3.95 + i * 0.52), 0.35 + (TALL - 1.4) / 2), p.team if i == 0 else p.grey, bevel=0.03, rot=(0, 0, side * (30 if i % 2 else -30)), parent=hull)
        kit.lathe('Beacon', [(0, 0.14), (0.05, 0.16), (0.2, 0.14), (0.26, 0.05)], p.lamp, at=(-4.85, side * 3.2, TALL + 0.98), axis='Z', segments=20, parent=hull)
    boreal.beam('Lintel', (-4.85, -3.7, TALL + 0.55), (-4.85, 3.7, TALL + 0.55), 0.8, 0.85, p.black, hull, across=(1, 0, 0), bevel=0.06)
    boreal.box('Lintel plate', (0.1, 5.4, 0.6), (-5.28, 0, TALL + 0.55), p.team, bevel=0.04, parent=hull)
    boreal.bolts('Lintel bolts', [(-5.34, -2.4 + i * 0.6, z) for i in range(9) for z in (TALL + 0.34, TALL + 0.76)], p.steel, radius=0.05, height=0.04, normal=(-1, 0, 0), parent=hull)
    boreal.icicles([(-5.2, -3.5 + i * 0.22, TALL + 0.14) for i in range(33) if i % 5 not in (1, 2)], p, hull, size=(0.2, 0.8), seed=8, thick=0.05)

    # The crane: a double beam on wheels, a hoist, and the walker's hips and legs on four chains.
    for x in (-0.55, 0.55):
        boreal.beam('Crane beam', (x, -2.95, 0.35), (x, 2.95, 0.35), 0.26, 0.5, p.team, crane, across=(1, 0, 0), bevel=0.03)
    for side in (-1, 1):
        boreal.box('Crane truck', (1.9, 0.44, 0.34), (0, side * 2.75, 0.14), p.black, bevel=0.04, parent=crane)
    boreal.box('Hoist', (1.0, 1.2, 0.6), (0, 0, 0.72), p.grey, bevel=0.06, parent=crane)
    kit.lathe('Hoist drum', [(-0.5, 0.2), (-0.48, 0.34), (-0.4, 0.34), (-0.38, 0.24), (0.38, 0.24), (0.4, 0.34), (0.48, 0.34), (0.5, 0.2)], p.steel, at=(0, 0, 0.18), axis='Y', segments=28, parent=crane)
    for x in (-0.35, 0.35):
        for y in (-0.5, 0.5):
            boreal.rod('Hoist chain', (x * 0.4, y * 0.6, 0.0), (x, y, -3.3), 0.035, p.steel, crane, 8)
    kit.lathe('Walker axle', [(-1.15, 0.3), (-1.12, 0.46), (-0.7, 0.5), (0.7, 0.5), (1.12, 0.46), (1.15, 0.3)], p.black, at=(0, 0, -3.6), axis='Y', segments=36, parent=crane)
    boreal.facet('Walker pelvis', [(-0.8, 0.42, -3.95, -3.15, 0.14), (0, 0.66, -4.15, -3.0, 0.2), (0.85, 0.42, -3.9, -3.2, 0.14)], p.grey, crane)
    for i, side in enumerate((-1, 1)):
        boreal.leg(i, (0, side * 1.4, -3.6), (-0.75 + i * 0.3, side * 1.45, -5.2), (-0.35 + i * 0.35, side * 1.48, -6.85), crane, p, thick=0.5, back=True, high=1, still=True)
        boreal.hose('Test cable', [(0.1, side * 0.4, 0.4), (0.3, side * 1.2, -1.2), (0.2, side * 1.9, -2.6), (0, side * 1.72, -3.5)], 0.04, p.rubber, crane)

    # Yard: spare plates, a tool cart, lamps and banked snow.
    boreal.box('Tool cart', (0.9, 0.6, 0.7), (-3.2, -1.9, 0.78), p.team, bevel=0.05, parent=hull)
    kit.clutter('Stores', (0.6, -2.0, 0.37), (4.0, 2.0, 0.37), 7, p.grey, tall=(0.3, 0.9), seed=5, parent=hull)
    boreal.aerial((4.9, 4.3, TALL + 0.1), 3.2, p, hull, thick=0.045)
    boreal.dish('Roof dish', 0.75, p, hull, at=(4.2, -4.2, TALL + 1.15), rot=(0, -35, 200), ribs=10)
    kit.lathe('Dish post', [(0, 0.26), (0.1, 0.1), (1.1, 0.08)], p.grey, at=(4.25, -4.2, TALL + 0.1), axis='Z', segments=18, parent=hull)
    for i, (x, y, w, d, h) in enumerate(((-5.3, 5.0, 0.8, 1.1, 0.55), (-5.3, -5.1, 0.8, 1.0, 0.5), (0.5, 5.5, 5.5, 0.45, 0.5), (1.4, -5.5, 6.0, 0.45, 0.5), (5.45, 0.4, 0.5, 6.0, 0.7))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 41)
    return hull, crane


if __name__ == '__main__':
    kit.preview(build, 'walker_bay', building=True)
