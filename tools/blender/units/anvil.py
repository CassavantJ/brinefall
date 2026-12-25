"""Anvil, the Kharsa Foundries' main tank.

A foundry's idea of a tank: a thick cast prow that overhangs like the horn of an anvil, open
track runs, a squat riveted turret set well back, and two furnace stacks behind it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit


def build():
    steel = kit.painted('Raw steel', '4b4744', bare='8a857e', rough=0.42, wear=0.55, metal_paint=0.75)
    plate = kit.painted('Foundry grey', '5a544c', rough=0.55, wear=0.5)
    team = kit.painted('Team paint', 'a5330a', rough=0.42, wear=0.56, dust_amount=0.3, team=True)
    dark = kit.painted('Track iron', '2b2725', bare='77716a', rough=0.5, wear=0.6, dust_amount=0.5, metal_paint=0.6)
    burnt = kit.painted('Burnt steel', '3a2c28', bare='7c5a48', rough=0.5, wear=0.6, metal_paint=0.7, dust_amount=0.1)
    ember = kit.glow('Ember', 'ff6a1c', 14)
    lamp = kit.glow('Lamp', 'ffe2b0', 9)

    hull = kit.part('Hull')
    turret = kit.part('Turret', (-0.55, 0, 1.62), move=kit.aim())

    # The body, and the overhanging prow that gives the tank its name.
    kit.prism('Tub', [(-3.3, 0.55), (-3.45, 1.15), (-3.1, 1.6), (1.9, 1.6), (2.6, 1.2), (2.3, 0.5)], 1.9, plate, parent=hull)
    kit.prism('Prow', [(1.45, 1.66), (3.1, 1.52), (4.05, 1.22), (3.95, 1.02), (2.75, 0.78), (2.2, 0.45), (1.7, 0.7)], 2.5, steel, bevel=0.06, taper=0.12, parent=hull)
    kit.box('Prow plate', (1.15, 1.7, 0.07), (2.45, 0, 1.63), team, rot=(0, 5.5, 0), parent=hull)
    kit.bolts('Prow rivets', [p for y in (-0.76, 0.76) for p in kit.row((1.98, y, 1.71), (2.92, y, 1.62), 6)], steel, parent=hull)

    for side in (-1, 1):
        y = side * 1.42
        # Sponson over each track, with a team-coloured skirt hung in three plates.
        kit.prism('Sponson', [(-3.35, 1.3), (-3.35, 1.62), (2.0, 1.62), (2.75, 1.36), (2.7, 1.28)], 0.95, plate, y=y, parent=hull)
        for i in range(3):
            x = -2.35 + i * 1.62
            kit.box('Skirt', (1.54, 0.06, 0.52), (x, side * 1.93, 1.2), team if i != 1 else plate, rot=(side * 4, 0, 0), parent=hull)
            kit.bolts('Skirt rivets', kit.row((x - 0.62, side * 1.98, 1.38), (x + 0.62, side * 1.98, 1.38), 5), steel, normal=(0, side, 0), parent=hull)
        kit.box('Tool locker', (1.3, 0.5, 0.26), (-1.2, side * 1.5, 1.75), steel, parent=hull)
        kit.lathe('Fuel drum', [(-0.42, 0.2), (-0.4, 0.23), (0.4, 0.23), (0.42, 0.2)], burnt, at=(-2.7, side * 1.5, 1.86), parent=hull)
        kit.lathe('Headlamp', [(0, 0.09), (0.1, 0.13), (0.16, 0.13)], steel, at=(2.35, side * 1.45, 1.6), parent=hull)
        kit.lathe('Headlamp glass', [(0, 0.11), (0.02, 0.11)], lamp, at=(2.505, side * 1.45, 1.6), parent=hull)

        # Running gear.
        wheels = [(2.55, 0.78, 0.36), (-2.75, 0.8, 0.38)] + [(-1.95 + i * 0.78, 0.42, 0.36) for i in range(6)]
        for i, (x, z, r) in enumerate(wheels):
            hub = [(-0.2, r * 0.9), (-0.17, r), (0.17, r), (0.2, r * 0.9), (0.2, r * 0.55), (0.14, r * 0.5), (0.24, r * 0.28), (0.27, r * 0.2)]
            wheel = kit.lathe(f'Wheel {i}', [(a * side, b) for a, b in hub], dark, at=(x, y, z), axis='Y', parent=hull)
            kit.repeats(wheel, f'wheel {side}', 1)
        kit.track(wheels, y, dark, hull)

    # Engine deck: grille over the fire, and the stacks.
    kit.box('Firebox glow', (0.9, 1.1, 0.03), (-2.55, 0, 1.605), ember, bevel=0, parent=hull)
    for i in range(8):
        kit.box('Grille bar', (0.055, 1.2, 0.09), (-2.95 + i * 0.115, 0, 1.65), burnt, bevel=0.01, rot=(0, 30, 0), parent=hull)
    for side in (-1, 1):
        kit.lathe('Stack', [(0, 0.17), (0.12, 0.19), (0.14, 0.15), (0.95, 0.14), (0.97, 0.18), (1.1, 0.18), (1.1, 0.13), (0.7, 0.12)], burnt, at=(-3.12, side * 0.78, 1.55), axis='Z', parent=hull)

    # Turret: a low cast drum with a thick faceted face, gun set to the left of the hatch.
    kit.lathe('Turret ring', [(-0.06, 1.02), (0.08, 1.02), (0.1, 0.96)], dark, axis='Z', segments=56, parent=turret)
    kit.prism('Turret shell', [(-1.25, 0.1), (-1.4, 0.45), (-1.1, 0.78), (0.55, 0.8), (1.2, 0.5), (1.15, 0.12)], 2.15, plate, bevel=0.07, taper=0.24, parent=turret)
    for side in (-1, 1):
        for i, x in enumerate((-0.42, 0.34)):
            kit.box('Cheek plate', (0.72, 0.1, 0.46), (x, side * 1.03, 0.42), steel, bevel=0.025, rot=(side * 19, 0, 0), parent=turret)
            kit.bolts('Cheek bolts', [(x + dx, side * 1.075, 0.45) for dx in (-0.28, 0.28)], steel, normal=(0, side, 0.34), parent=turret)
    kit.box('Turret stripe', (0.42, 1.55, 0.03), (-0.72, 0, 0.8), team, bevel=0.01, rot=(0, 0.6, 0), parent=turret)
    kit.lathe('Hatch', [(0, 0.34), (0.1, 0.34), (0.15, 0.28), (0.17, 0.1)], steel, at=(-0.2, -0.42, 0.78), axis='Z', parent=turret)
    kit.box('Sight', (0.3, 0.26, 0.2), (0.28, -0.42, 0.88), steel, parent=turret)
    kit.box('Sight glass', (0.02, 0.18, 0.1), (0.435, -0.42, 0.9), lamp, bevel=0, parent=turret)
    kit.bolts('Turret rivets', [p for y in (-0.72, 0.72) for p in kit.row((-1.0, y, 0.8), (0.4, y, 0.81), 9)], steel, parent=turret)

    gun = kit.part('Gun', (1.0, 0.24, 0.45), turret, kit.recoil(0.45))
    kit.box('Mantlet', (0.45, 0.72, 0.56), (0.12, 0, 0), steel, bevel=0.09, parent=gun)
    barrel = [(0.2, 0.2), (0.75, 0.19), (0.78, 0.155), (2.3, 0.135), (2.32, 0.2), (2.42, 0.21), (2.78, 0.21), (2.84, 0.19), (2.84, 0.1), (2.3, 0.095)]
    kit.lathe('Barrel', barrel, burnt, parent=gun)
    for x in (1.15, 1.5, 1.85):
        kit.lathe('Barrel band', [(x, 0.17), (x + 0.02, 0.185), (x + 0.1, 0.185), (x + 0.12, 0.17)], steel, parent=gun)
    clutter(hull, turret, steel, plate, dark, burnt)
    return hull, turret, gun


def clutter(hull, turret, steel, plate, dark, burnt):
    """The working mess that makes a machine look used: welds, rails, hooks, cable, spares."""
    canvas = kit.painted('Canvas', '5b5138', bare='6b6148', rough=0.9, wear=0.2, dust_amount=0.8)
    # Ribs and weld beads across the prow, spare links bolted down as extra armour.
    for y in (-0.98, 0.98):
        kit.prism('Prow rib', [(2.0, 1.6), (3.15, 1.5), (3.95, 1.22), (3.9, 1.32), (3.1, 1.64), (2.0, 1.74)], 0.08, steel, y=y, bevel=0.012, parent=hull)
    kit.pipe('Prow weld', [(1.95, -1.1, 1.64), (1.95, 0, 1.655), (1.95, 1.1, 1.64)], 0.022, burnt, parent=hull)
    for i in range(6):
        kit.box('Spare link', (0.3, 0.2, 0.06), (3.42, -0.66 + i * 0.264, 1.45), dark, bevel=0.012, rot=(0, 18, 0), parent=hull)
    for side in (-1, 1):
        kit.pipe('Tow hook', [(3.9, side * 0.7, 1.1), (4.12, side * 0.7, 1.12), (4.16, side * 0.7, 0.98), (4.0, side * 0.7, 0.93)], 0.035, steel, parent=hull)
        kit.pipe('Tow cable', [(-0.4, side * 1.72, 1.66), (0.3, side * 1.78, 1.67), (1.1, side * 1.66, 1.66), (1.75, side * 1.76, 1.65)], 0.028, burnt, parent=hull)
        kit.pipe('Handrail', [(-1.0, side * 0.86, 0.85), (-1.0, side * 0.86, 1.0), (-0.2, side * 0.86, 1.0), (-0.2, side * 0.86, 0.85)], 0.018, steel, parent=turret, smooth=False)
        for x in (-1.6, -0.8):
            kit.box('Locker strap', (0.05, 0.53, 0.29), (x, side * 1.5, 1.75), burnt, bevel=0.008, parent=hull)
        for x in (-2.95, -2.45):
            kit.lathe('Drum strap', [(0, 0.24), (0.05, 0.24)], steel, at=(x, side * 1.5, 1.86), parent=hull)
        kit.pipe('Exhaust feed', [(-2.95, side * 0.78, 1.95), (-2.85, side * 0.62, 1.85), (-2.72, side * 0.5, 1.64)], 0.05, burnt, parent=hull)
        for x in (-1.9, -0.75, 0.6):
            kit.box('Deck seam', (0.018, 0.9, 0.012), (x, side * 1.42, 1.622), dark, bevel=0, parent=hull)
    # Bustle rack behind the turret, with rolled canvas and a crate.
    for z in (0.22, 0.5):
        kit.pipe('Rack rail', [(-1.25, -0.8, z), (-1.85, -0.8, z), (-1.85, 0.8, z), (-1.25, 0.8, z)], 0.02, steel, parent=turret, smooth=False)
    for y in (-0.8, -0.27, 0.27, 0.8):
        kit.pipe('Rack post', [(-1.3, y, 0.2), (-1.85, y, 0.2), (-1.85, y, 0.52)], 0.016, steel, parent=turret, smooth=False)
    roll = kit.lathe('Canvas roll', [(-0.62, 0.1), (-0.6, 0.15), (-0.2, 0.165), (0.25, 0.155), (0.6, 0.15), (0.62, 0.1)], canvas, at=(-1.62, -0.1, 0.4), axis='Y', parent=turret)
    roll.rotation_euler.z = 0.05
    kit.box('Crate', (0.36, 0.3, 0.26), (-1.62, 0.62, 0.36), plate, parent=turret)
    for i in range(6):
        a = math.tau * i / 6
        kit.box('Periscope', (0.1, 0.12, 0.09), (-0.2 + 0.4 * math.cos(a), -0.42 + 0.4 * math.sin(a), 0.84), dark, bevel=0.012, rot=(0, 0, math.degrees(a)), parent=turret)
    kit.pipe('Aerial', [(-1.0, 0.7, 0.75), (-1.02, 0.7, 1.6), (-1.12, 0.71, 2.6)], 0.01, dark, parent=turret)


if __name__ == '__main__':
    kit.preview(build, 'anvil', turn=-14)
