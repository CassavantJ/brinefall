"""Resonator, the Boreal Signal's gun tower.

A tuning fork the length of a rowing boat, cradled in front of a sounding ring on a three-legged stand.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit

TEXTURE = 1024


def build():
    p = boreal.paints(patch=1.8)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 3.35), hull, kit.aim())
    gun = kit.part('Gun', (0.45, 0, 0.82), turret, kit.recoil(0.4))
    kit.footing(1, p.concrete, hull, lift=0.22)
    kit.lathe('Plinth', [(0.2, 1.35), (0.32, 1.35), (0.42, 1.2), (0.44, 0.9)], p.grey, at=(0, 0, 0), axis='Z', segments=6, parent=hull)

    # Three braced legs up to a collar, round a central cable trunk.
    kit.lathe('Trunk', [(0.4, 0.34), (0.6, 0.24), (2.7, 0.2), (2.85, 0.3)], p.plain, axis='Z', segments=24, parent=hull)
    for z in (1.0, 1.45, 1.9):
        kit.lathe('Trunk light', [(z, 0.22), (z, 0.265), (z + 0.07, 0.265), (z + 0.07, 0.22)], p.glow, axis='Z', segments=28, parent=hull, ring=True)
    for i in range(3):
        a = math.radians(60 + i * 120)
        c, s = math.cos(a), math.sin(a)
        across = (-s, c, 0)
        boreal.limb('Leg', (0.42 * c, 0.42 * s, 2.95), (1.42 * c, 1.42 * s, 0.4), [(0, 0.34, 0.4), (0.3, 0.3, 0.44), (0.8, 0.22, 0.28), (1, 0.24, 0.24)], p.black, hull, across=across, bevel=0.02)
        boreal.limb('Leg plate', (0.72 * c, 0.72 * s, 2.86), (1.2 * c, 1.2 * s, 1.55), [(0, 0.2, 0.05), (0.12, 0.34, 0.06), (1, 0.22, 0.05)], p.team, hull, across=across)
        boreal.piston((0.3 * c, 0.3 * s, 1.0), (1.0 * c, 1.0 * s, 1.55), 0.07, p, hull)
        kit.lathe('Foot', [(0.2, 0.36), (0.32, 0.36), (0.46, 0.22), (0.56, 0.18)], p.grey, at=(1.44 * c, 1.44 * s, 0), axis='Z', segments=20, parent=hull)
        boreal.bolts('Foot bolts', boreal.ring_points((1.44 * c, 1.44 * s, 0.33), 0.29, 6), p.steel, radius=0.035, parent=hull)
        boreal.hose('Leg cable', [(0.3 * c, 0.3 * s, 2.8), (0.8 * c - 0.14 * s, 0.8 * s + 0.14 * c, 2.0), (1.1 * c - 0.16 * s, 1.1 * s + 0.16 * c, 1.0), (1.2 * c - 0.3 * s, 1.2 * s + 0.3 * c, 0.42)], 0.03, p.rubber, hull)
    kit.lathe('Collar', [(2.75, 0.5), (2.85, 0.66), (3.1, 0.72), (3.2, 0.62), (3.3, 0.62)], p.grey, axis='Z', segments=36, parent=hull)
    boreal.icicles([(q[0], q[1], 2.88) for q in boreal.ring_points((0, 0, 0), 0.64, 14)][::2], p, hull, size=(0.12, 0.35))
    boreal.ladder((-0.98, 0, 0.44), (-0.72, 0, 3.0), p, hull, wide=0.32)
    boreal.box('Junction box', (0.4, 0.5, 0.55), (-1.25, -0.95, 0.5), p.black, bevel=0.03, parent=hull)
    boreal.box('Junction light', (0.02, 0.3, 0.06), (-1.455, -0.95, 0.62), p.glow, bevel=0, parent=hull)
    boreal.hose('Junction cable', [(-1.1, -0.95, 0.76), (-0.8, -0.7, 0.95), (-0.4, -0.3, 0.7), (-0.2, -0.15, 0.6)], 0.04, p.rubber, hull)
    boreal.heap((1.2, -1.2, 0.2), (1.1, 0.9, 0.35), p, hull, seed=3)
    boreal.heap((-1.25, 1.25, 0.2), (0.9, 1.0, 0.3), p, hull, seed=5)

    # The turntable, the gunner's console and the yoke that carries the fork.
    kit.lathe('Turntable', [(-0.06, 0.66), (0.0, 0.76), (0.12, 0.76), (0.18, 0.64)], p.steel, axis='Z', segments=40, parent=turret)
    boreal.facet('Bed', [(-0.95, 0.36, 0.12, 0.44, 0.08), (-0.6, 0.5, 0.12, 0.5, 0.1), (0.5, 0.46, 0.12, 0.42, 0.1), (0.75, 0.3, 0.14, 0.34, 0.06)], p.black, turret)
    for side in (-1, 1):
        boreal.limb('Yoke', (-0.05, side * 0.5, 0.2), (0.05, side * 0.52, 1.0), [(0, 0.14, 0.8), (0.6, 0.12, 0.42), (1, 0.12, 0.36)], p.black, turret, bevel=0.02)
        boreal.drum('Trunnion', (0.05, side * 0.52, 0.84), 0.19, 0.24, p, turret, studs=6)
        boreal.piston((-0.6, side * 0.4, 0.45), (0.3, side * 0.4, 0.66), 0.055, p, turret)
    boreal.box('Weight', (0.36, 0.86, 0.5), (-1.02, 0, 0.62), p.team, bevel=0.05, parent=turret)
    boreal.bolts('Weight bolts', [(-1.02 + dx, dy, 0.88) for dx in (-0.1, 0.1) for dy in (-0.32, 0, 0.32)], p.steel, radius=0.03, parent=turret)
    boreal.aerial((-0.7, 0.36, 0.5), 1.4, p, turret, thick=0.02)
    boreal.box('Sight', (0.26, 0.16, 0.16), (-0.25, -0.4, 0.58), p.grey, bevel=0.025, parent=turret)
    boreal.box('Sight glass', (0.02, 0.1, 0.08), (-0.115, -0.4, 0.6), p.lamp, bevel=0, parent=turret)

    # The fork, and the great sounding ring standing upright behind it.
    boreal.fork('Fork', 1.85, 0.86, 0.17, p, gun, stem=0.8, at=(0.1, 0, 0))
    kit.lathe('Sounding ring', [(-0.62, 0.66), (-0.66, 0.74), (-0.6, 0.84), (-0.46, 0.84), (-0.4, 0.74), (-0.44, 0.66)], p.team, segments=52, parent=gun, ring=True)
    kit.lathe('Ring light', [(-0.39, 0.7), (-0.37, 0.7), (-0.37, 0.76), (-0.39, 0.76)], p.glow, segments=52, parent=gun, ring=True)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        boreal.rod('Ring spoke', (-0.53, 0.14 * math.cos(a), 0.14 * math.sin(a)), (-0.53, 0.7 * math.cos(a), 0.7 * math.sin(a)), 0.03, p.steel, gun)
    kit.lathe('Ring hub', [(-0.78, 0.12), (-0.74, 0.22), (-0.32, 0.22), (-0.28, 0.12)], p.black, segments=28, parent=gun)
    return hull, turret, gun


if __name__ == '__main__':
    kit.preview(build, 'resonator', turn=-14)
