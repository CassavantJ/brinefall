"""Lens Post, the Meridian Compact's gun tower.

A lighthouse shrunk to one gun: a white mast with a gallery, and on it an open optical bench where
three brass-ringed lenses squeeze a lamp down to a needle.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m

TEXTURE = 1024


def build():
    p = m.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 3.72), hull, kit.aim())
    bench = kit.part('Bench', (0.05, 0, 0.98), turret, kit.recoil(0.18))

    m.quay(p, 1, hull)
    kit.lathe('Plinth', [(0.3, 1.36), (0.52, 1.32), (0.6, 1.2), (0.9, 1.08), (0.96, 0.96)], p.concrete, axis='Z', segments=48, parent=hull)
    kit.lathe('Mast', [(0.9, 0.86), (1.0, 0.8), (1.5, 0.6), (2.3, 0.47), (3.0, 0.45), (3.3, 0.56), (3.42, 0.72)], p.shell, axis='Z', segments=48, parent=hull)
    for z, r, h in ((1.62, 0.6, 0.26), (2.62, 0.475, 0.16)):
        kit.lathe('Mast band', [(z, r - 0.03), (z + 0.01, r + 0.012), (z + h, r - 0.03 + 0.012), (z + h + 0.01, r - 0.09)], p.team, axis='Z', segments=48, parent=hull)
    kit.lathe('Gallery', [(3.38, 0.7), (3.4, 1.18), (3.44, 1.24), (3.52, 1.24), (3.54, 1.18)], p.shell, axis='Z', segments=56, parent=hull)
    kit.lathe('Gallery floor', [(3.5, 1.16), (3.555, 1.16)], p.teak, axis='Z', segments=48, parent=hull)
    kit.lathe('Gallery edge', [(3.42, 1.235), (3.43, 1.26), (3.5, 1.26), (3.51, 1.235)], p.team, axis='Z', segments=56, parent=hull, ring=True)
    # The rail leaves a gap for the ladder.
    ends = [(1.16 * math.cos(math.radians(a)), 1.16 * math.sin(math.radians(a)), 3.54) for a in range(198, 523, 18)]
    m.rail(p, ends, hull, height=0.5, spacing=0.5, thick=0.018)
    m.pipe('Mid rail', [(x, y, z + 0.27) for x, y, z in ends], 0.012, p.alloy, parent=hull, smooth=False)
    m.boxes('Gallery brackets', (0.42, 0.06, 0.26), [q @ m.place((0, 0, 0), (0, -28, 0)) for q in m.ring(8, 0.82, 3.24, start=22.5)], p.alloy, bevel=0.02, parent=hull)
    m.ladder(p, (-1.16, 0, 0.9), (-1.2, 0, 3.55), hull, wide=0.4, spacing=0.26)
    m.rods('Ladder ties', [((-1.17, s * 0.2, z), (-0.5, s * 0.12, z)) for z in (1.3, 2.2, 3.0) for s in (-1, 1)], 0.018, p.alloy, hull)

    # Switch box, battery drum and cables at the foot.
    kit.box('Switch box', (0.36, 0.5, 0.72), (-1.2, 0.95, 0.68), p.shell, bevel=0.05, rot=(0, 0, -38), parent=hull)
    kit.box('Switch door', (0.02, 0.38, 0.54), (-1.35, 1.065, 0.7), p.team, bevel=0.01, rot=(0, 0, -38), parent=hull)
    kit.lathe('Battery', [(0, 0.3), (0.05, 0.34), (0.8, 0.34), (0.86, 0.24), (0.94, 0.12)], p.alloy, at=(1.05, -1.05, 0.3), axis='Z', segments=32, parent=hull)
    for z in (0.52, 0.76):
        kit.lathe('Battery glow', [(z, 0.34), (z + 0.01, 0.35), (z + 0.08, 0.35), (z + 0.09, 0.34)], p.brine, at=(1.05, -1.05, 0.3), axis='Z', segments=32, parent=hull)
    m.pipe('Main', [(1.05, -1.05, 1.24), (1.0, -1.0, 1.5), (0.62, -0.6, 1.62), (0.42, -0.4, 1.9), (0.36, -0.34, 3.0), (0.5, -0.48, 3.4)], 0.05, p.rubber, parent=hull)
    m.pipe('Lead', [(-1.05, 0.82, 0.8), (-0.8, 0.66, 1.05), (-0.55, 0.45, 1.3)], 0.035, p.rubber, parent=hull)
    for a in (60, 150, 240, 330):
        r = math.radians(a)
        m.beacon(p, (1.46 * math.cos(r), 1.46 * math.sin(r), 0.3), hull, size=0.045)

    # Turret: a round base and a forked yoke, a gunner's shield to one side.
    kit.lathe('Turret ring', [(-0.18, 0.62), (0.0, 0.66), (0.08, 0.66), (0.14, 0.52), (0.3, 0.4)], p.dark, axis='Z', segments=48, parent=turret)
    for side in (-1, 1):
        kit.prism('Yoke', [(-0.42, 0.1), (-0.34, 0.5), (-0.12, 1.12), (0.22, 1.12), (0.3, 0.6), (0.36, 0.1)], 0.1, p.shell, y=side * 0.5, bevel=0.03, parent=turret)
        kit.lathe('Trunnion', [(-0.06, 0.15), (0.06, 0.15), (0.09, 0.08)], p.brass, at=(0.05, side * 0.54, 0.98), axis='Y', segments=24, parent=turret)
        kit.prism('Yoke flash', [(-0.26, 0.2), (-0.2, 0.5), (-0.06, 0.8), (0.1, 0.8), (0.12, 0.5), (0.14, 0.2)], 0.12, p.team, y=side * 0.5, bevel=0.01, parent=turret)

    # The bench: lamp house, rails, and three lenses each smaller than the last.
    kit.lathe('Lamp house', [(-1.12, 0.1), (-1.06, 0.26), (-0.8, 0.36), (-0.35, 0.42), (0.1, 0.42), (0.16, 0.36)], p.shell, segments=48, parent=bench)
    kit.lathe('Lamp house band', [(-0.2, 0.42), (-0.19, 0.435), (0.04, 0.435), (0.05, 0.42)], p.team, segments=48, parent=bench)
    kit.loft('Lamp house saddle', kit.curve([(-1.0, 0.1, 0.18, 0.31), (-0.7, 0.2, 0.2, 0.42), (-0.24, 0.24, 0.2, 0.465)], 5), p.team, square=2.6, parent=bench)
    for i in range(4):
        x = -0.78 + i * 0.12
        kit.lathe('Cooling fin', [(x, 0.33), (x + 0.01, 0.46), (x + 0.03, 0.46), (x + 0.04, 0.33)], p.alloy, segments=40, parent=bench)
    m.rods('Bench rails', [((0.0, r * math.cos(a), r * math.sin(a)), (1.62, r * 0.62 * math.cos(a), r * 0.62 * math.sin(a))) for r in (0.42,) for a in (math.radians(d) for d in (30, 150, 270))], 0.026, p.alloy, bench)
    for x, r in ((0.34, 0.5), (0.92, 0.4), (1.46, 0.3)):
        kit.lathe('Lens', [(-0.11, 0.02), (-0.1, r * 0.4), (-0.04, r * 0.86), (0.04, r * 0.86), (0.1, r * 0.4), (0.11, 0.02)], p.lens, at=(x, 0, 0), segments=40, parent=bench)
        kit.lathe('Lens ring', [(-0.07, r * 0.84), (-0.06, r), (0.06, r), (0.07, r * 0.84)], p.brass, at=(x, 0, 0), segments=48, parent=bench, ring=True)
        kit.lathe('Lens step', [(0.05, r * 0.52), (0.105, r * 0.52), (0.1, r * 0.6), (0.05, r * 0.62)], p.brass, at=(x, 0, 0), segments=40, parent=bench, ring=True)
    kit.lathe('Needle', [(1.46, 0.12), (1.62, 0.1), (1.98, 0.07), (2.0, 0.1), (2.12, 0.1), (2.13, 0.055), (2.0, 0.045)], p.alloy, segments=28, parent=bench)
    kit.lathe('Needle light', [(2.06, 0.045), (2.09, 0.045)], p.beacon, segments=16, parent=bench)
    kit.box('Finder', (0.5, 0.1, 0.1), (-0.05, 0.3, 0.42), p.dark, bevel=0.02, parent=bench)
    kit.lathe('Finder glass', [(0, 0.035), (0.01, 0.035)], p.beacon, at=(0.2, 0.3, 0.42), segments=16, parent=bench)
    m.pipe('Power lead', [(-1.05, 0, -0.1), (-1.15, 0, -0.45), (-0.8, 0, -0.75), (-0.4, 0, -0.7)], 0.04, p.rubber, parent=bench)
    m.pipe('Vane', [(-0.95, 0, 0.3), (-0.96, 0, 0.9)], 0.01, p.dark, parent=bench, smooth=False)
    return hull, turret, bench


if __name__ == '__main__':
    kit.preview(build, 'lens_post', building=True, turn=205)
