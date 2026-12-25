"""Sledger, the Boreal Signal's harvester.

A four-legged frame that carries an ice sledge slung between its legs, open to the sky and heaped
with pale crystal. Two long pick arms in front break up the crust.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit


def build():
    p = boreal.paints(patch=1.6)
    hull = kit.part('Hull')
    sledge = kit.part('Sledge', (-0.65, 0, 3.1), hull, kit.sway('X', 2.2, 0.35))

    # The frame: two deep side rails, cross heads over the hips, and hoops to hang the sledge from.
    for side in (-1, 1):
        boreal.limb('Rail', (-2.75, side * 1.22, 2.95), (1.7, side * 1.12, 2.95), [(0, 0.2, 0.26), (0.08, 0.26, 0.4), (0.5, 0.24, 0.3), (0.9, 0.28, 0.42), (1, 0.24, 0.34)], p.black, hull, bevel=0.03)
        boreal.limb('Rail panel', (-1.55, side * 1.35, 3.0), (0.4, side * 1.31, 3.0), [(0, 0.04, 0.24), (0.06, 0.05, 0.36), (0.94, 0.05, 0.36), (1, 0.04, 0.24)], p.team, hull)
        boreal.bolts('Rail bolts', kit.row((-1.35, side * 1.385, 3.0), (0.2, side * 1.35, 3.0), 7), p.steel, radius=0.028, normal=(0, side, 0), parent=hull)
        boreal.hose('Rail pipe', [(-2.5, side * 1.05, 3.2), (-1.4, side * 1.06, 3.22), (-0.2, side * 1.04, 3.22), (1.2, side * 0.96, 3.2)], 0.035, p.steel, hull)
        boreal.hose('Rail cable', [(-2.4, side * 1.36, 2.8), (-1.5, side * 1.42, 2.72), (-0.4, side * 1.4, 2.76), (0.9, side * 1.36, 2.7), (1.6, side * 1.1, 2.8)], 0.028, p.rubber, hull)
        for x in (-2.0, 0.55):
            kit.lathe('Sling reel', [(-0.13, 0.1), (-0.12, 0.17), (-0.08, 0.17), (-0.07, 0.11), (0.07, 0.11), (0.08, 0.17), (0.12, 0.17), (0.13, 0.1)], p.steel, at=(x, side * 1.14, 3.28), axis='Y', segments=22, parent=hull)
    for x, h in ((-2.45, 0.36), (1.25, 0.36)):
        boreal.beam('Cross head', (x, -1.6, 2.92), (x, 1.6, 2.92), 0.4, h, p.grey, hull, across=(1, 0, 0), bevel=0.03)

    # The sledge itself: a planked tub on two runners that curl up in front.
    boreal.limb('Tub floor', (-1.55, 0, -1.62), (1.45, 0, -1.62), [(0, 1.3, 0.12), (1, 1.3, 0.12)], p.plain, sledge)
    for side in (-1, 1):
        boreal.cloth('Tub wall', lambda u, v, s=side: (-1.75 + 3.4 * u + (0.25 - 0.1 * u) * (0.5 - v) * 0.6, s * (0.64 + 0.28 * v), -1.62 + 1.5 * v), p.black, sledge, across=2, along=2, thick=0.07)
        for i in range(6):
            x = -1.55 + i * 0.6
            boreal.limb('Tub rib', (x, side * 0.68, -1.66), (x, side * 0.985, -0.08), [(0, 0.09, 0.07), (1, 0.09, 0.09)], p.grey, sledge, across=(1, 0, 0))
        boreal.sweep('Tub rim', [(-1.82, side * 0.94, -0.1), (1.72, side * 0.94, -0.1)], 0.13, 0.1, p.team, sledge)
        boreal.sweep('Runner', [(-1.85, side * 0.6, -1.92), (-0.5, side * 0.6, -1.95), (1.1, side * 0.6, -1.94), (1.65, side * 0.6, -1.86), (2.0, side * 0.6, -1.62), (2.16, side * 0.6, -1.3), (2.1, side * 0.6, -1.02), (1.9, side * 0.6, -0.92)], 0.13, 0.09, p.steel, sledge, bevel=0.012)
        for x in (-1.3, -0.4, 0.5, 1.3):
            boreal.rod('Runner post', (x, side * 0.6, -1.93), (x, side * 0.6, -1.6), 0.045, p.grey, sledge)
        for x in (-1.35, 1.2):
            for lean in (-0.18, 0.18):
                boreal.hose('Sling', [(x + lean, side * 0.98, -0.1), (x, side * 1.12, 0.16)], 0.024, p.steel, sledge, smooth=False)
    for x, tilt in ((-1.8, -8), (1.68, 8)):
        boreal.box('Tub end', (0.08, 1.72, 1.5), (x, 0, -0.86), p.black, bevel=0.02, rot=(0, tilt, 0), parent=sledge)
        boreal.box('Tub end rim', (0.13, 1.98, 0.1), (x - tilt * 0.008, 0, -0.1), p.team, bevel=0.02, parent=sledge)
    boreal.crystals('Load', (-1.55, -0.72, -0.4), (1.45, 0.72, -0.4), 130, p, sledge, size=(0.35, 0.78), seed=4, heap=0.55)

    # The cab, hung on the front cross head, with lamps, ears and a violet roof.
    boreal.facet('Cab', [(1.35, 0.7, 2.5, 3.75, 0.2), (1.7, 0.82, 2.35, 3.95, 0.24), (2.5, 0.78, 2.3, 3.85, 0.26), (2.98, 0.5, 2.5, 3.2, 0.2)], p.black, hull)
    boreal.limb('Windscreen', (2.56, 0, 3.8), (2.97, 0, 3.22), [(0, 1.02, 0.05), (0.5, 0.98, 0.06), (1, 0.76, 0.05)], p.glass, hull)
    for y in (-0.24, 0.24):
        boreal.beam('Screen bar', (2.55, y * 1.05, 3.84), (2.99, y, 3.22), 0.04, 0.05, p.steel, hull, bevel=0)
    boreal.limb('Cab roof', (1.55, 0, 3.96), (2.46, 0, 3.92), [(0, 0.8, 0.06), (0.1, 1.06, 0.08), (0.9, 1.02, 0.08), (1, 0.8, 0.06)], p.team, hull)
    for side in (-1, 1):
        boreal.box('Window frame', (0.6, 0.05, 0.34), (2.1, side * 0.8, 3.4), p.grey, bevel=0.015, parent=hull)
        for x in (1.97, 2.23):
            boreal.box('Side window', (0.2, 0.02, 0.22), (x, side * 0.826, 3.4), p.warm, bevel=0.01, parent=hull)
        boreal.box('Door', (0.42, 0.03, 0.62), (1.9, side * 0.81, 2.85), p.plain, bevel=0.012, parent=hull)
        kit.lathe('Lamp', [(-0.1, 0.06), (0, 0.11), (0.03, 0.1)], p.plain, at=(2.5, side * 0.52, 4.0), segments=20, parent=hull)
        kit.lathe('Lamp glass', [(0.02, 0.085), (0.04, 0.075)], p.lamp, at=(2.5, side * 0.52, 4.0), segments=18, parent=hull)
        boreal.hose('Grab rail', [(1.5, side * 0.8, 3.6), (1.5, side * 0.95, 3.6), (1.5, side * 0.95, 2.9), (1.5, side * 0.82, 2.9)], 0.02, p.steel, hull, smooth=False)
    boreal.dish('Ear', 0.32, p, hull, at=(1.72, -0.42, 4.28), rot=(0, -22, -20), ribs=8, rim=p.steel)
    boreal.rod('Ear post', (1.68, -0.42, 3.9), (1.68, -0.42, 4.26), 0.035, p.grey, hull)
    boreal.aerial((1.6, 0.46, 3.96), 1.6, p, hull, thick=0.022)

    # The engine over the back cross head: finned block, two chimneys, a heater drum.
    boreal.facet('Engine', [(-3.25, 0.5, 2.75, 3.5, 0.14), (-3.05, 0.78, 2.6, 3.78, 0.2), (-2.4, 0.78, 2.6, 3.7, 0.2), (-2.3, 0.6, 2.75, 3.5, 0.14)], p.black, hull)
    boreal.louvres((-2.7, 0, 3.75), (0.5, 0.95), 6, p, hull, rot=(0, 5, 0))
    for i in range(7):
        boreal.box('Engine fin', (0.06, 1.2, 0.5), (-3.24, 0, 2.9), p.grey, bevel=0.01, parent=hull) if i == 0 else boreal.box('Engine fin', (0.24, 0.035, 0.56), (-3.3, -0.54 + i * 0.155, 3.1), p.steel, bevel=0.008, parent=hull)
    for side in (-1, 1):
        kit.lathe('Chimney', [(0, 0.1), (0.5, 0.09), (0.52, 0.13), (0.72, 0.13), (0.72, 0.09), (0.4, 0.07)], p.plain, at=(-3.0, side * 0.62, 3.62), axis='Z', segments=20, parent=hull)
        boreal.spindle('Heater', (-3.0, side * 0.98, 2.85), (-2.2, side * 0.98, 2.85), [(0, 0.06), (0.06, 0.17), (0.94, 0.17), (1, 0.06)], p.lagging, hull)

    # Twin pick arms: a jointed boom that hunts about, and a pick that comes down hard.
    arms = []
    for i, side in enumerate((-1, 1)):
        arm = kit.part(f'Arm{i}', (2.35, side * 1.08, 2.7), hull, kit.sway('Y', 7, 0.4, i * 0.5))
        pick = kit.part(f'Pick{i}', (1.05, 0, 0.72), arm, kit.strike('Y', 48))
        boreal.beam('Shoulder', (0, -side * 0.42, 0), (0, 0, 0), 0.24, 0.24, p.grey, arm, across=(1, 0, 0))
        boreal.drum('Shoulder joint', (0, 0, 0), 0.23, 0.32, p, arm)
        boreal.limb('Boom', (0, 0, 0), (1.05, 0, 0.72), [(0, 0.2, 0.32), (0.4, 0.2, 0.3), (1, 0.16, 0.2)], p.black, arm)
        boreal.limb('Boom plate', (0.16, 0, 0.32), (0.86, 0, 0.8), [(0, 0.2, 0.05), (1, 0.16, 0.04)], p.team, arm)
        boreal.piston((0.2, 0, -0.14), (1.02, 0, 0.5), 0.065, p, arm)
        boreal.drum('Elbow', (0, 0, 0), 0.17, 0.28, p, pick, studs=6)
        boreal.limb('Pick arm', (0, 0, 0), (0.62, 0, -1.25), [(0, 0.15, 0.24), (0.7, 0.13, 0.18), (1, 0.15, 0.2)], p.grey, pick)
        boreal.piston((0.2, 0, 0.02), (0.72, 0, -0.95), 0.045, p, pick)
        boreal.drum('Pick head', (0.62, 0, -1.25), 0.15, 0.26, p, pick, studs=6)
        boreal.sweep('Pick', [(1.2, 0, -1.2), (0.92, 0, -1.16), (0.62, 0, -1.25), (0.36, 0, -1.5), (0.2, 0, -1.86), (0.14, 0, -2.2)], 0.17, 0.26, p.steel, pick, up=(0, 1, 0), ends=(0.9, 0.22))
        arms += [arm, pick]

    legs = []
    for i, (x, side, phase) in enumerate(((1.25, 1, 0), (1.25, -1, 0.5), (-2.45, 1, 0.5), (-2.45, -1, 0))):
        kick = 0.5 if x > 0 else -0.5
        legs += boreal.leg(i, (x, side * 1.78, 2.92), (x + kick, side * 2.2, 1.95 if x > 0 else 1.95), (x + kick * 0.35, side * 2.32, 0.3), hull, p, phase=phase, swing=17, fold=30, thick=0.32, back=x < 0, pad=False)
    return hull, sledge, *arms, *legs


if __name__ == '__main__':
    kit.preview(build, 'sledger')
