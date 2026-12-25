"""Choir, the Boreal Signal's resonance battery.

A four-legged platform carrying five graded horns in a rack, fed from one wind chest like a rank of
organ pipes. Three of them singing together can flatten a street.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit


def build():
    p = boreal.paints(patch=1.5)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (-0.35, 0, 3.12), hull, kit.aim())
    rack = kit.part('Horns', (-0.35, 0, 1.0), turret, kit.recoil(0.35))

    # The platform: a flat chamfered body with a cab slung under its chin.
    boreal.facet('Body', [(-2.5, 0.7, 2.3, 2.85, 0.16), (-2.2, 1.15, 2.15, 3.02, 0.26), (1.3, 1.15, 2.15, 3.02, 0.26), (1.9, 0.8, 2.3, 2.85, 0.2)], p.black, hull)
    boreal.facet('Keel', [(-1.7, 0.5, 1.9, 2.3, 0.14), (0.8, 0.5, 1.85, 2.3, 0.14)], p.plain, hull)
    boreal.facet('Cab', [(1.35, 0.62, 1.9, 2.95, 0.18), (2.0, 0.68, 1.75, 3.0, 0.22), (2.55, 0.42, 1.9, 2.6, 0.18)], p.black, hull)
    boreal.limb('Cab glass', (2.1, 0, 2.95), (2.55, 0, 2.58), [(0, 0.84, 0.05), (1, 0.58, 0.05)], p.glass, hull)
    boreal.limb('Chin light', (2.54, 0, 2.32), (2.58, 0, 2.26), [(0, 0.6, 0.04), (1, 0.6, 0.04)], p.glow, hull, bevel=0)
    for side in (-1, 1):
        boreal.limb('Deck panel', (-2.05, side * 0.86, 3.03), (-1.35, side * 0.86, 3.03), [(0, 0.44, 0.05), (1, 0.44, 0.05)], p.team, hull)
        boreal.limb('Deck panel', (0.55, side * 0.86, 3.03), (1.25, side * 0.86, 3.03), [(0, 0.44, 0.05), (1, 0.44, 0.05)], p.team, hull)
        boreal.limb('Side panel', (-1.5, side * 1.16, 2.58), (0.7, side * 1.16, 2.58), [(0, 0.04, 0.22), (0.06, 0.06, 0.34), (0.94, 0.06, 0.34), (1, 0.04, 0.22)], p.team, hull)
        boreal.bolts('Side bolts', kit.row((-1.3, side * 1.2, 2.58), (0.5, side * 1.2, 2.58), 8), p.steel, radius=0.028, normal=(0, side, 0), parent=hull)
        boreal.hose('Rail', [(-2.1, side * 1.1, 3.0), (-2.1, side * 1.1, 3.3), (-0.4, side * 1.14, 3.32), (1.2, side * 1.1, 3.3), (1.2, side * 1.1, 3.0)], 0.022, p.steel, hull, smooth=False)
        boreal.spindle('Air bottle', (-1.4, side * 0.72, 2.05), (0.6, side * 0.72, 2.05), [(0, 0.06), (0.04, 0.16), (0.08, 0.2), (0.92, 0.2), (0.96, 0.16), (1, 0.06)], p.lagging, hull)
        for x in (-1.0, -0.4, 0.2):
            kit.lathe('Bottle strap', [(-0.03, 0.19), (-0.03, 0.225), (0.03, 0.225), (0.03, 0.19)], p.steel, at=(x, side * 0.72, 2.05), segments=18, parent=hull, ring=True)
        kit.lathe('Lamp', [(-0.1, 0.05), (0, 0.1), (0.03, 0.09)], p.plain, at=(2.4, side * 0.5, 2.05), segments=20, parent=hull)
        kit.lathe('Lamp glass', [(0.02, 0.08), (0.04, 0.07)], p.lamp, at=(2.4, side * 0.5, 2.05), segments=18, parent=hull)
    boreal.louvres((-2.36, 0, 2.9), (0.36, 1.0), 4, p, hull, rot=(0, -28, 0))
    boreal.ladder((-2.62, 0.45, 1.5), (-2.5, 0.45, 2.75), p, hull, wide=0.36)
    boreal.aerial((-2.1, -0.95, 3.0), 1.7, p, hull, thick=0.024)
    boreal.icicles([(x, s * 0.9, 2.18) for s in (-1, 1) for x in (-2.0, -1.75, -1.5, 0.9, 1.1)], p, hull, size=(0.1, 0.35))

    # Turntable, A-frames, and the wind chest behind the horns.
    kit.lathe('Turntable', [(-0.12, 1.0), (0.0, 1.05), (0.1, 1.05), (0.14, 0.95)], p.steel, axis='Z', segments=56, parent=turret)
    boreal.facet('Bed', [(-1.25, 0.85, 0.12, 0.42, 0.1), (0.75, 0.85, 0.12, 0.42, 0.1)], p.black, turret)
    for side in (-1, 1):
        boreal.limb('Frame', (0.55, side * 1.25, 0.3), (-0.2, side * 1.5, 1.42), [(0, 0.14, 0.34), (1, 0.12, 0.2)], p.grey, turret)
        boreal.limb('Frame', (-1.1, side * 1.25, 0.3), (-0.2, side * 1.5, 1.42), [(0, 0.14, 0.34), (1, 0.12, 0.2)], p.grey, turret)
        boreal.beam('Frame foot', (-1.15, side * 0.8, 0.28), (-1.15, side * 1.3, 0.28), 0.2, 0.2, p.grey, turret, across=(1, 0, 0))
        boreal.beam('Frame foot', (0.55, side * 0.8, 0.28), (0.55, side * 1.3, 0.28), 0.2, 0.2, p.grey, turret, across=(1, 0, 0))
        boreal.drum('Pivot', (-0.2, side * 1.5, 1.42), 0.2, 0.26, p, turret, studs=6)
        boreal.piston((-0.95, side * 1.0, 0.4), (0.3, side * 1.0, 1.1), 0.08, p, turret)
    boreal.box('Seat back', (0.1, 0.5, 0.5), (-1.3, -0.45, 0.75), p.team, bevel=0.03, rot=(0, -10, 0), parent=turret)
    boreal.box('Console', (0.3, 0.6, 0.4), (-0.95, 0.4, 0.62), p.grey, bevel=0.03, parent=turret)
    boreal.box('Console light', (0.02, 0.44, 0.16), (-1.11, 0.4, 0.68), p.glow, bevel=0, parent=turret)

    tilted = boreal.mount('Rack', (0, 0, 0.0), (0, -20, 0), rack)
    boreal.beam('Rack bar', (0.75, -1.75, 0.02), (0.75, 1.75, 0.02), 0.22, 0.16, p.black, tilted, across=(1, 0, 0), bevel=0.02)
    boreal.beam('Rack bar', (0.0, -1.7, 0.1), (0.0, 1.7, 0.1), 0.2, 0.2, p.black, tilted, across=(1, 0, 0), bevel=0.02)
    kit.lathe('Wind chest', [(-1.75, 0.16), (-1.7, 0.27), (-1.5, 0.31), (1.3, 0.31), (1.5, 0.27), (1.55, 0.16)], p.black, at=(-0.95, 0.05, -0.12), axis='Y', segments=36, parent=tilted)
    for y in (-1.45, -0.72, 0, 0.72, 1.2):
        kit.lathe('Chest band', [(-0.05, 0.3), (-0.05, 0.345), (0.05, 0.345), (0.05, 0.3)], p.team, at=(-0.95, y, -0.12), axis='Y', segments=24, parent=tilted, ring=True)
    y = -1.72
    for i in range(5):
        k = 1 - i * 0.155
        mouth, long, throat = 0.5 * k, 3.5 * k ** 1.15, 0.125 * k
        y += mouth * 1.13
        z = 0.42 + 0.06 * i
        boreal.horn(f'Horn {i}', long, throat, mouth, p, tilted, at=(-0.2, y, z), bands=4, segments=34, skin=p.grey if i % 2 else p.black)
        boreal.hose('Wind pipe', [(-0.95, y, 0.12), (-0.95, y, z * 0.9), (-0.75, y, z), (-0.2 - throat * 2, y, z)], throat * 0.9, p.steel, tilted)
        for x in (0.0, 0.75):
            boreal.limb('Cradle', (x, y, 0.08), (x, y, z - throat * 1.1), [(0, 0.12, 0.24), (1, 0.08, 0.14)], p.grey, tilted, across=(1, 0, 0))
        y += mouth * 1.13

    legs = []
    for i, (x, side, phase) in enumerate(((1.0, 1, 0), (1.0, -1, 0.5), (-1.9, 1, 0.5), (-1.9, -1, 0))):
        kick = 0.6 if x > 0 else -0.6
        legs += boreal.leg(i, (x, side * 1.42, 2.55), (x + kick, side * 1.95, 1.75), (x + kick * 0.5, side * 2.1, 0.3), hull, p, phase=phase, swing=17, fold=30, thick=0.34, back=x < 0, pad=False)
    return hull, turret, rack, *legs


if __name__ == '__main__':
    kit.preview(build, 'choir', turn=-14)
