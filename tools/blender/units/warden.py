"""Warden, the Meridian Compact's rifle infantry.

A harbour guard in a quilted white float vest over a dark wetsuit, sheltering behind a tall, narrow
shield that folds in three on the left arm.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m
import people

TEXTURE = 1024


def build():
    p = m.paints(fine=True)
    skin = kit.natural('Skin', '7d5946', '654536', scale=5, rough=0.55, bump=0.1)
    suit = kit.natural('Wetsuit', '27373e', '1d2a30', scale=6, rough=0.6, bump=0.2, depth=0.006, dust_amount=0.4)
    boots = kit.natural('Boots', '3c4448', '2b3134', scale=6, rough=0.7, bump=0.3, depth=0.006, dust_amount=0.8)

    f = people.figure(skin, suit, boots, hold='rifle', bulk=1.05)
    body = f.body
    m.vest(p, body)
    people.belt_kit(body, p.dark, p.alloy)

    # Rifle: slim and pale, with a glass scope and an alloy barrel shroud.
    people.rifle(body, p.alloy, p.shell, length=1.08, thick=1.3)
    kit.lathe('Scope', [(-0.1, 0.02), (-0.09, 0.027), (0.08, 0.024), (0.12, 0.032), (0.14, 0.032)], p.dark, at=(0.24, -0.09, 1.365), segments=16, parent=body)
    kit.lathe('Scope glass', [(0, 0.024), (0.006, 0.024)], p.lens, at=(0.378, -0.09, 1.365), segments=16, parent=body)

    # Helmet: a peaked shell with a coloured crest, ear cups and a dark visor.
    kit.loft('Helmet', kit.curve([(-0.135, 0.05, 1.68, 0.09 + 1.68), (-0.09, 0.118, 1.655, 1.815), (0.0, 0.138, 1.675, 1.86), (0.09, 0.115, 1.7, 1.83), (0.165, 0.07, 1.735, 1.775)], 5), p.shell, square=2.3, around=32, parent=body)
    kit.loft('Crest', kit.curve([(-0.13, 0.03, 1.74, 1.79), (-0.07, 0.052, 1.78, 1.85), (0.01, 0.056, 1.8, 1.878), (0.09, 0.045, 1.78, 1.846), (0.14, 0.03, 1.755, 1.8)], 5), p.team, square=3, around=24, parent=body)
    kit.loft('Visor', kit.curve([(0.055, 0.098, 1.675, 1.745), (0.11, 0.082, 1.672, 1.742), (0.142, 0.045, 1.678, 1.735)], 4), p.glass, square=2.6, around=28, parent=body)
    for i, side in enumerate((-1, 1)):
        kit.lathe('Ear cup', [(-0.015, 0.045), (0.01, 0.045), (0.02, 0.03)], p.alloy, at=(-0.005, side * 0.125, 1.7), axis='Y', segments=16, parent=body)
        kit.blob('Shoulder pad', (0.2, 0.17, 0.13), (-0.01, side * 0.25, 1.485), p.team, lumps=0, detail=3, rot=(side * -28, 0, 0), parent=body)
        kit.box('Thigh plate', (0.045, 0.13, 0.24), (0.085, side * 0.012, -0.2), p.shell, bevel=0.018, rot=(0, 3, 0), parent=f.thighs[i])
        kit.box('Knee pad', (0.05, 0.115, 0.13), (0.06, 0, 0.0), p.alloy, bevel=0.02, parent=f.shins[i])
        kit.box('Shin guard', (0.035, 0.09, 0.24), (0.055, 0, -0.2), p.shell, bevel=0.015, rot=(0, 4, 0), parent=f.shins[i])
        kit.tube('Thigh stripe', [(0.01, side * 0.004, -0.36, 0.076), (0.01, side * 0.004, -0.32, 0.079)], p.team, around=20, steps=1, parent=f.thighs[i])

    # The shield, in three leaves hinged one above the other, strapped to the left forearm.
    for z, tall, wide in ((1.43, 0.34, 0.4), (1.05, 0.42, 0.42), (0.63, 0.4, 0.4)):
        rows = [[(0.6 - 0.075 * (u / 0.21) ** 2 - 0.05 * abs(z + v * tall / 2 - 1.05), 0.27 + u * wide / 0.42, z + v * tall / 2 - (0.05 * (abs(u) / 0.21) ** 2 if (z > 1.3 and v > 0.9) else 0)) for u in (-0.21, -0.14, -0.07, 0, 0.07, 0.14, 0.21)] for v in (-0.96, -0.3, 0.3, 0.96)]
        m.sheet('Shield leaf', rows, p.shell, thick=0.026, parent=body)
        inner = [[(x + 0.012, 0.27 + (y - 0.27) * 0.8, z + (h - z) * 0.78) for x, y, h in row] for row in rows]
        m.sheet('Shield panel', inner, p.lens if z > 1.3 else p.team, thick=0.022, parent=body)
        m.pipe('Shield edge', [(x + 0.004, y, h) for x, y, h in rows[-1]], 0.012, p.team if z > 1.3 else p.alloy, parent=body, smooth=False)
    for z in (1.262, 0.835):
        for y in (0.14, 0.27, 0.4):
            kit.lathe('Shield hinge', [(-0.035, 0.018), (0.035, 0.018)], p.alloy, at=(0.565 - (0.03 if y != 0.27 else 0), y, z), axis='Y', segments=12, parent=body)
    m.pipe('Shield grip', [(0.56, 0.12, 1.16), (0.5, 0.12, 1.2), (0.5, 0.12, 1.32), (0.56, 0.12, 1.34)], 0.014, p.dark, parent=body)
    kit.tube('Arm strap', [(0.31, 0.21, 1.2, 0.062), (0.36, 0.18, 1.215, 0.06)], p.dark, around=16, steps=1, parent=body)

    # On the back: a slim air bottle, a rolled line and a lamp for night work.
    kit.box('Back plate', (0.05, 0.27, 0.34), (-0.185, 0, 1.25), p.dark, bevel=0.02, parent=body)
    kit.lathe('Air bottle', [(0, 0.03), (0.02, 0.055), (0.27, 0.055), (0.31, 0.03), (0.34, 0.02)], p.team, at=(-0.255, 0.06, 1.08), axis='Z', segments=20, parent=body)
    for x in (0.0, 0.028, 0.056):
        kit.lathe('Line coil', [(-0.012, 0.055), (0, 0.075), (0.012, 0.055), (0, 0.045)], p.teak, at=(-0.215 - x, -0.08, 1.24), axis='X', segments=20, parent=body, ring=True)
    kit.box('Shoulder lamp', (0.04, 0.03, 0.03), (0.11, -0.16, 1.49), p.lamp, bevel=0.01, parent=body)
    m.pipe('Aerial', [(-0.2, 0.13, 1.4), (-0.21, 0.13, 1.8), (-0.25, 0.13, 2.05)], 0.004, p.dark, parent=body)
    return f.parts


if __name__ == '__main__':
    kit.preview(build, 'warden')
