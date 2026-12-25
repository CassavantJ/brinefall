"""Strider, the Boreal Signal's main walker.

A compact black hull slung between two strong legs, tall enough to wade the brine. On top turns a
great tuning fork: it rings, and whatever stands in front of it is shaken apart.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit


def build():
    p = boreal.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (-0.1, 0, 5.02), hull, kit.aim())
    gun = kit.part('Gun', (1.25, 0, 0.5), turret, kit.recoil(0.45))

    # Hull: a chamfered black pod hung on one great axle.
    boreal.facet('Hull pod', [(-2.05, 0.5, 3.95, 4.55, 0.16), (-1.75, 0.86, 3.72, 4.88, 0.3), (-0.4, 1.0, 3.5, 5.0, 0.34), (0.85, 0.94, 3.52, 4.92, 0.34), (1.75, 0.62, 3.72, 4.52, 0.26), (2.08, 0.34, 3.86, 4.28, 0.14)], p.black, hull)
    kit.lathe('Axle', [(-1.02, 0.3), (-1.0, 0.44), (-0.66, 0.46), (0.66, 0.46), (1.0, 0.44), (1.02, 0.3)], p.grey, at=(0, 0, 3.7), axis='Y', parent=hull)
    boreal.facet('Belly', [(-1.3, 0.4, 3.3, 3.75, 0.14), (0.9, 0.44, 3.24, 3.75, 0.14), (1.35, 0.26, 3.5, 3.8, 0.1)], p.plain, hull)
    for side in (-1, 1):
        # Fore deck and flank panels in the owner's colour, split by seams.
        boreal.limb('Fore panel', (0.72, side * 0.33, 4.95), (1.72, side * 0.22, 4.52), [(0, 0.5, 0.05), (1, 0.32, 0.05)], p.team, hull)
        boreal.limb('Flank panel', (-1.45, side * 0.97, 4.3), (0.75, side * 1.01, 4.3), [(0, 0.05, 0.42), (0.1, 0.06, 0.58), (0.9, 0.06, 0.58), (1, 0.05, 0.4)], p.team, hull)
        boreal.bolts('Flank bolts', [q for z in (4.09, 4.51) for q in kit.row((-1.2, side * 1.03, z), (0.55, side * 1.05, z), 6)], p.steel, radius=0.028, normal=(0, side, 0), parent=hull)
        # Pressure bottles, rails, hoses down to the hips.
        boreal.spindle('Bottle', (-1.62, side * 1.02, 4.86), (-0.42, side * 1.08, 4.96), [(0, 0.04), (0.05, 0.13), (0.14, 0.18), (0.86, 0.18), (0.95, 0.12), (1, 0.04)], p.lagging, hull)
        for x in (-1.3, -0.75):
            kit.lathe('Bottle strap', [(-0.03, 0.17), (-0.03, 0.2), (0.03, 0.2), (0.03, 0.17)], p.steel, at=(x, side * (1.05 + (x + 1) * 0.05), 4.91 + (x + 1) * 0.08), parent=hull, ring=True, segments=24)
        boreal.hose('Hip hose', [(-1.5, side * 0.9, 4.1), (-1.2, side * 1.25, 3.8), (-0.6, side * 1.2, 3.55), (-0.25, side * 1.2, 3.75)], 0.05, p.rubber, hull)
        boreal.hose('Hip hose', [(-1.4, side * 0.85, 3.95), (-1.0, side * 1.1, 3.5), (-0.5, side * 1.0, 3.3), (0, side * 0.95, 3.35)], 0.035, p.rubber, hull)
        boreal.hose('Rail', [(0.2, side * 0.92, 5.0), (0.2, side * 0.98, 5.22), (0.95, side * 0.84, 5.16), (1.0, side * 0.8, 4.9)], 0.022, p.steel, hull)
        boreal.piston((0.95, side * 0.55, 3.6), (0.12, side * 0.86, 3.36), 0.08, p, hull)
        # Listening ears either side of the nose, and the lamps under them.
        boreal.dish(f'Ear {side}', 0.36, p, hull, at=(1.42, side * 0.86, 4.72), rot=(0, -8, side * 24), ribs=8, rim=p.steel)
        boreal.box('Ear bracket', (0.3, 0.16, 0.12), (1.22, side * 0.78, 4.62), p.steel, bevel=0.02, rot=(0, 0, side * 24), parent=hull)
        kit.lathe('Headlamp', [(-0.12, 0.05), (-0.08, 0.1), (0.03, 0.12), (0.05, 0.1)], p.plain, at=(2.02, side * 0.42, 3.82), segments=24, parent=hull)
        kit.lathe('Headlamp glass', [(0.045, 0.085), (0.06, 0.075)], p.lamp, at=(2.02, side * 0.42, 3.82), segments=20, parent=hull)
    boreal.limb('Visor', (1.74, 0, 4.36), (2.0, 0, 4.2), [(0, 0.86, 0.17), (1, 0.6, 0.14)], p.glass, hull)
    boreal.limb('Visor light', (1.96, 0, 4.12), (2.08, 0, 4.06), [(0, 0.62, 0.035), (1, 0.52, 0.035)], p.glow, hull, bevel=0)
    boreal.louvres((-1.94, 0, 4.72), (0.42, 0.72), 5, p, hull, rot=(0, -42, 0))
    boreal.louvres((-1.42, 0, 4.93), (0.42, 1.0), 5, p, hull, rot=(0, -5, 0))
    for y in (-0.24, 0.24):
        kit.lathe('Exhaust', [(0, 0.09), (0.3, 0.09), (0.32, 0.12), (0.42, 0.12), (0.42, 0.08), (0.2, 0.07)], p.plain, at=(-1.86, y, 4.02), axis='Z', segments=20, parent=hull).rotation_euler.y = -1.2
    boreal.aerial((-1.62, 0.56, 4.88), 1.9, p, hull)
    boreal.icicles([(x, s * 0.72, 3.62) for s in (-1, 1) for x in (-1.3, -1.05, -0.8, 0.5, 0.72)] + [(x, 0.1, 3.3) for x in (-1.1, -0.7, 0.4)], p, hull, size=(0.1, 0.32))
    boreal.ladder((-2.12, 0.0, 3.2), (-2.12, 0.0, 4.4), p, hull)

    legs = []
    for i, side in enumerate((-1, 1)):
        legs += boreal.leg(i, (0, side * 1.32, 3.7), (0.86, side * 1.42, 2.1), (0.02, side * 1.48, 0.44), hull, p, phase=i * 0.5, swing=20, fold=40, thick=0.42)

    # Turret: a low cradle that holds the fork by its stem, with the cabin hatch and a counterweight.
    kit.lathe('Turret ring', [(-0.1, 0.72), (0.03, 0.74), (0.06, 0.68)], p.steel, axis='Z', segments=48, parent=turret)
    boreal.facet('Cradle', [(-1.0, 0.42, 0.1, 0.55, 0.12), (-0.7, 0.62, 0.05, 0.78, 0.2), (0.25, 0.62, 0.05, 0.82, 0.2), (0.75, 0.42, 0.16, 0.76, 0.14)], p.black, turret)
    boreal.facet('Counterweight', [(-1.5, 0.4, 0.16, 0.6, 0.1), (-1.42, 0.5, 0.1, 0.7, 0.14), (-0.98, 0.5, 0.1, 0.7, 0.14)], p.team, turret)
    boreal.bolts('Weight bolts', [(-1.2, y, 0.71) for y in (-0.3, 0, 0.3)], p.steel, radius=0.035, parent=turret)
    boreal.hatch((-0.38, -0.2, 0.79), 0.25, p, turret)
    boreal.box('Sight', (0.3, 0.2, 0.2), (0.1, 0.36, 0.9), p.grey, bevel=0.03, parent=turret)
    boreal.box('Sight glass', (0.02, 0.13, 0.1), (0.255, 0.36, 0.92), p.glow, bevel=0, parent=turret)
    for side in (-1, 1):
        boreal.piston((-0.5, side * 0.72, 0.3), (0.85, side * 0.34, 0.5), 0.07, p, turret)
        boreal.hose('Fork cable', [(-0.6, side * 0.45, 0.72), (-0.1, side * 0.62, 1.02), (0.5, side * 0.4, 0.98), (0.82, side * 0.1, 0.72)], 0.032, p.rubber, turret)
    boreal.aerial((-0.8, 0.42, 0.72), 1.2, p, turret, thick=0.02)
    boreal.fork('Fork', 3.0, 1.08, 0.2, p, gun, stem=0.95)
    kit.lathe('Fork collar', [(-0.62, 0.2), (-0.6, 0.3), (-0.46, 0.3), (-0.44, 0.2)], p.black, segments=28, parent=gun)
    return hull, turret, gun, *legs


if __name__ == '__main__':
    kit.preview(build, 'strider', turn=-14)
