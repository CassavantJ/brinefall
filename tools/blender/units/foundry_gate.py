"""Foundry Gate, the Kharsa Foundries' headquarters.

A gatehouse from the southern cliffs carried out in pieces and bolted down on the seabed: brick
flanks, an arch with the furnace roaring behind it, a sawtooth roof and four stacks.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit


def build():
    soot = '1b1714'
    brick = kit.brick('Brick', '5a3022', cover=soot, cover_amount=0.3)
    stone = kit.natural('Slab', '6f6a60', '544f47', scale=1.2, rough=0.9, bump=0.5, dust_amount=0.8)
    steel = kit.painted('Raw steel', '4b4744', bare='8a857e', rough=0.42, wear=0.55, metal_paint=0.75)
    plate = kit.painted('Foundry grey', '5a544c', rough=0.55, wear=0.5, cover=soot, cover_amount=0.25)
    team = kit.painted('Team paint', 'a5330a', rough=0.42, wear=0.5, dust_amount=0.2, team=True)
    burnt = kit.painted('Burnt steel', '3a2c28', bare='7c5a48', rough=0.5, wear=0.6, metal_paint=0.7, dust_amount=0.1)
    fire = kit.glow('Fire', 'ff4a0c', 3)
    lamp = kit.glow('Lamp', 'ffb060', 3)

    hull = kit.part('Hull')
    fan = kit.part('Fan', (3.4, 0, 9.4), hull, kit.spin('Z', 0.9))
    crane = kit.part('Crane', (-5.2, 0, 7.55), hull, kit.sway('Z', 26, 0.05))
    kit.footing(4, stone, hull)

    # The two brick flanks and the hall between them.
    for side in (-1, 1):
        y = side * 5.1
        kit.box('Flank', (13.2, 4.2, 6.4), (0.2, y, 3.4), brick, bevel=0.05, parent=hull)
        kit.box('Plinth', (13.6, 4.6, 0.8), (0.2, y, 0.6), stone, bevel=0.08, parent=hull)
        kit.box('Cornice', (13.7, 4.7, 0.35), (0.2, y, 6.7), stone, bevel=0.08, parent=hull)
        for x in (-6.35, -2.1, 2.3, 6.7):
            kit.box('Buttress', (0.7, 0.55, 6.2), (x, side * 7.25, 3.2), brick, bevel=0.05, parent=hull)
        # Tall windows with the glow of the pour behind them.
        for x in (-4.2, 0.1, 4.5):
            kit.box('Window glow', (1.5, 0.08, 2.7), (x, side * 7.17, 3.8), fire, bevel=0, parent=hull)
            for k in range(4):
                kit.box('Mullion', (0.07, 0.14, 2.8), (x - 0.66 + k * 0.44, side * 7.2, 3.8), steel, bevel=0.01, parent=hull)
            for z in (2.45, 3.35, 4.25, 5.15):
                kit.box('Transom', (1.6, 0.14, 0.07), (x, side * 7.2, z), steel, bevel=0.01, parent=hull)
        for z in (1.9, 3.8):
            for dy in (-1.1, 1.1):
                kit.box('Front window', (0.1, 0.9, 1.2), (-6.42, y + dy, z), fire, bevel=0, parent=hull)
                for k in (-0.22, 0.22):
                    kit.box('Front bar', (0.14, 0.05, 1.24), (-6.44, y + dy + k, z), steel, bevel=0, parent=hull)
                kit.box('Lintel', (0.22, 1.2, 0.22), (-6.45, y + dy, z + 0.74), stone, bevel=0.03, parent=hull)
        kit.box('Banner', (0.07, 1.9, 2.9), (-6.5, side * 5.1, 5.55), team, bevel=0.02, parent=hull)
        # Stacks, banded, with a throat of fire.
        for x in (2.0, 5.2):
            kit.lathe('Stack', [(0, 1.05), (0.5, 0.95), (6.6, 0.68), (6.8, 0.84), (7.4, 0.84), (7.42, 0.6), (6.4, 0.56)], brick if x > 3 else burnt, at=(x, y, 6.7), axis='Z', segments=36, parent=hull)
            kit.lathe('Stack throat', [(0, 0.57), (0.02, 0.57)], fire, at=(x, y, 13.2), axis='Z', segments=24, parent=hull)
            for z in (8.1, 9.9, 11.7):
                kit.lathe('Stack band', [(0, 0.93 - (z - 7) * 0.045), (0.02, 0.97 - (z - 7) * 0.045), (0.2, 0.97 - (z - 7) * 0.045), (0.22, 0.93 - (z - 7) * 0.045)], team if z == 11.7 else steel, at=(x, y, z), axis='Z', segments=36, parent=hull)
        kit.clutter('Roof plant', (-5.6, y - 1.6, 6.86), (0.4, y + 1.6, 6.86), 9, plate, tall=(0.3, 1.0), seed=4 + side, parent=hull)
        kit.railing('Parapet', [(-6.5, side * 2.95, 6.88), (-6.5, side * 7.3, 6.88), (6.9, side * 7.3, 6.88)], steel, parent=hull)
        kit.pipe('Main', [(6.2, side * 2.9, 1.2), (6.2, side * 2.9, 7.4), (4.4, side * 2.9, 7.9), (4.4, side * 1.0, 8.4)], 0.32, burnt, parent=hull)

    # The arch, recessed, with the furnace behind a portcullis of girders.
    kit.box('Hall', (11.6, 6.2, 7.4), (1.0, 0, 3.8), plate, bevel=0.08, parent=hull)
    kit.box('Arch fire', (0.1, 4.0, 4.6), (-4.86, 0, 2.6), fire, bevel=0, parent=hull)
    for k in range(6):
        kit.box('Gate bar', (0.2, 0.16, 5.0), (-5.05, -1.75 + k * 0.7, 2.7), steel, bevel=0.02, parent=hull)
    for z in (1.2, 2.7, 4.2):
        kit.box('Gate rail', (0.24, 4.2, 0.22), (-5.12, 0, z), steel, bevel=0.03, parent=hull)
    arch = [math.pi * i / 14 for i in range(15)]
    kit.pipe('Arch ring', [(-5.6, -2.45, 0.4)] + [(-5.6, -2.45 * math.cos(a), 4.3 + 1.7 * math.sin(a)) for a in arch] + [(-5.6, 2.45, 0.4)], 0.34, burnt, parent=hull, smooth=False)
    kit.bolts('Arch rivets', [(-5.96, -2.45 * math.cos(a), 4.3 + 1.7 * math.sin(a)) for a in arch], steel, radius=0.1, height=0.07, normal=(-1, 0, 0), parent=hull)
    kit.box('Gate head', (1.2, 6.2, 1.5), (-5.1, 0, 6.85), plate, bevel=0.07, parent=hull)
    kit.box('Name plate', (0.12, 4.6, 0.95), (-5.74, 0, 6.9), team, bevel=0.04, parent=hull)
    kit.bolts('Plate rivets', [(-5.81, y, z) for z in (6.55, 7.25) for y in [-2.1 + i * 0.6 for i in range(8)]], steel, radius=0.06, height=0.05, normal=(-1, 0, 0), parent=hull)
    for y in (-2.75, 2.75):
        kit.box('Gate lamp', (0.3, 0.34, 0.5), (-6.0, y, 5.0), lamp, bevel=0.06, parent=hull)
        kit.box('Lamp hood', (0.5, 0.5, 0.12), (-5.98, y, 5.32), steel, bevel=0.03, parent=hull)

    # Sawtooth roof, lit from inside, with the great extractor fan at the back.
    for i in range(4):
        x = -3.4 + i * 1.75
        kit.prism('Saw roof', [(x, 7.5), (x + 0.12, 8.75), (x + 1.72, 7.5)], 5.9, plate, bevel=0.03, parent=hull)
        kit.box('Saw light', (0.06, 5.2, 0.7), (x - 0.0, 0, 8.05), lamp, bevel=0, rot=(0, 5, 0), parent=hull)
        for k in range(7):
            kit.box('Saw bar', (0.1, 0.06, 0.95), (x - 0.02, -2.4 + k * 0.8, 8.05), steel, bevel=0, rot=(0, 5, 0), parent=hull)
    kit.lathe('Fan housing', [(-1.9, 1.75), (-0.2, 1.75), (0.3, 1.95), (0.32, 1.6), (-0.4, 1.55), (-1.9, 1.5)], burnt, at=(3.4 + 1.4, 0, 9.4), axis='Z', segments=48, parent=hull, ring=True)
    fan.location.x = 4.8
    kit.lathe('Fan hub', [(-0.25, 0.3), (0.1, 0.34), (0.25, 0.12)], steel, axis='Z', parent=fan)
    for i in range(6):
        a = math.tau * i / 6
        kit.box('Fan blade', (1.25, 0.42, 0.04), (0.88 * math.cos(a), 0.88 * math.sin(a), 0), steel, bevel=0.01, rot=(24, 0, math.degrees(a)), parent=fan)

    # A slewing crane over the gate.
    kit.lathe('Crane post', [(0, 0.45), (0.9, 0.36), (1.0, 0.5), (1.15, 0.5)], steel, axis='Z', parent=crane)
    kit.box('Crane cab', (1.3, 1.1, 1.0), (0.5, 0, 1.6), team, bevel=0.06, parent=crane)
    kit.box('Crane glass', (0.05, 0.9, 0.45), (-0.17, 0, 1.75), lamp, bevel=0, parent=crane)
    for side in (-1, 1):
        kit.pipe('Jib', [(0.2, side * 0.4, 1.9), (-3.6, side * 0.14, 4.0)], 0.07, steel, parent=crane, smooth=False)
        kit.pipe('Jib foot', [(0.2, side * 0.4, 1.3), (-3.6, side * 0.14, 3.85)], 0.07, steel, parent=crane, smooth=False)
        for k in range(6):
            t = k / 6
            kit.pipe('Jib lace', [(0.2 - 3.8 * t, side * (0.4 - 0.26 * t), 1.3 + 2.55 * t), (0.2 - 3.8 * (t + 1 / 6), side * (0.4 - 0.26 * (t + 1 / 6)), 1.9 + 2.1 * (t + 1 / 6))], 0.035, steel, parent=crane, smooth=False)
    kit.box('Counterweight', (0.9, 1.2, 0.8), (1.5, 0, 1.5), burnt, bevel=0.06, parent=crane)
    kit.pipe('Cable', [(-3.6, 0, 3.9), (-3.6, 0, 1.4)], 0.03, steel, parent=crane, smooth=False)
    kit.box('Hook block', (0.35, 0.3, 0.45), (-3.6, 0, 1.2), team, bevel=0.06, parent=crane)
    return hull, fan, crane


if __name__ == '__main__':
    kit.preview(build, 'foundry_gate', building=True)
