"""Flare Mast, the Meridian Compact's anti-air post.

Ship's distress flares grown teeth: a fanned cluster of eleven launch tubes tipped at the sky on a
turntable, with the crew's seat beside it and a little radar on top.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m

TEXTURE = 1024


def build():
    p = m.paints()
    flare = kit.glow('Flare tip', 'ffb35c', 3)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 2.62), hull, kit.aim())
    tubes = kit.part('Tubes', (0.0, 0, 1.0), turret, kit.recoil(0.16))

    m.quay(p, 1, hull)
    # Three swept legs under a slim column, so it can't be taken for the Lens Post.
    kit.lathe('Socket', [(0.3, 0.72), (0.5, 0.7), (0.62, 0.5), (0.7, 0.42)], p.concrete, axis='Z', segments=40, parent=hull)
    kit.lathe('Column', [(0.5, 0.4), (1.2, 0.3), (2.1, 0.3), (2.3, 0.44), (2.44, 0.62)], p.shell, axis='Z', segments=40, parent=hull)
    kit.lathe('Column band', [(1.3, 0.295), (1.31, 0.325), (1.62, 0.325), (1.63, 0.295)], p.team, axis='Z', segments=40, parent=hull)
    for a in (0, 120, 240):
        f = m.frame((0, 0, 0), (0, 0, a), hull)
        kit.tube('Leg', [(0.2, 0, 2.05, 0.12), (0.62, 0, 1.75, 0.13), (1.08, 0, 1.05, 0.14), (1.3, 0, 0.42, 0.15)], p.shell, around=20, parent=f)
        kit.lathe('Leg pad', [(0.3, 0.3), (0.38, 0.3), (0.44, 0.2), (0.5, 0.16)], p.alloy, at=(1.32, 0, 0), axis='Z', segments=28, parent=f)
        kit.tube('Leg flash', [(0.97, 0, 1.27, 0.15), (1.12, 0, 0.98, 0.154)], p.team, around=20, steps=2, parent=f)
        m.beacon(p, (1.32, 0.42, 0.3), f, size=0.045)
    # Ammunition: a rack of spare flares and two crates, with a ladder up the column.
    kit.box('Rack', (0.34, 0.95, 0.5), (-1.2, -1.0, 0.55), p.shell, bevel=0.05, rot=(0, 0, 35), parent=hull)
    f = m.frame((-1.2, -1.0, 0.8), (0, 0, 35), hull)
    for i in range(5):
        kit.lathe('Spare flare', [(-0.1, 0.07), (0.25, 0.07), (0.3, 0.03)], p.team if i % 2 else p.alloy, at=(0, -0.36 + i * 0.18, 0), axis='Z', segments=16, parent=f)
    kit.box('Crate', (0.5, 0.62, 0.36), (1.1, 1.12, 0.49), p.alloy, bevel=0.04, rot=(0, 0, 40), parent=hull)
    kit.box('Crate strap', (0.52, 0.07, 0.38), (1.1, 1.12, 0.49), p.team, bevel=0.01, rot=(0, 0, 40), parent=hull)
    m.ladder(p, (-0.62, 0.0, 0.5), (-0.62, 0.0, 2.5), hull, wide=0.36, spacing=0.25)
    m.pipe('Main', [(0.7, -1.5, 0.34), (0.5, -0.9, 0.42), (0.36, -0.36, 0.9), (0.28, -0.24, 2.2)], 0.045, p.rubber, parent=hull)

    # Turntable with a deck, two cheek plates and the seat.
    kit.lathe('Ring', [(-0.2, 0.62), (-0.05, 0.7), (0.0, 0.7)], p.dark, axis='Z', segments=48, parent=turret)
    kit.lathe('Turntable', [(0.0, 1.0), (0.04, 1.06), (0.12, 1.06), (0.15, 1.0)], p.shell, axis='Z', segments=56, parent=turret)
    kit.lathe('Turntable grip', [(0.12, 0.95), (0.162, 0.95)], p.grip, axis='Z', segments=48, parent=turret)
    for side in (-1, 1):
        kit.prism('Cheek', [(-0.5, 0.14), (-0.4, 0.55), (-0.14, 1.14), (0.14, 1.14), (0.34, 0.7), (0.5, 0.14)], 0.1, p.shell, y=side * 0.56, bevel=0.03, parent=turret)
        kit.lathe('Trunnion', [(-0.07, 0.17), (0.07, 0.17), (0.1, 0.08)], p.brass, at=(0, side * 0.6, 1.0), axis='Y', segments=24, parent=turret)
        m.pipe('Ram', [(0.52, side * 0.4, 0.2), (0.36, side * 0.4, 0.75)], 0.045, p.alloy, parent=turret, smooth=False)
    kit.box('Seat', (0.32, 0.36, 0.09), (-0.5, 0.86, 0.5), p.teak, bevel=0.03, parent=turret)
    kit.box('Seat back', (0.08, 0.36, 0.42), (-0.68, 0.86, 0.74), p.teak, bevel=0.03, rot=(0, -10, 0), parent=turret)
    m.pipe('Seat stem', [(-0.5, 0.86, 0.14), (-0.5, 0.86, 0.48)], 0.05, p.alloy, parent=turret, smooth=False)
    m.sailor(p, (-0.52, 0.86, 0.54), turret, reach=0.38)
    kit.box('Console', (0.12, 0.34, 0.22), (0.02, 0.88, 0.86), p.dark, bevel=0.03, rot=(0, -28, 0), parent=turret)
    kit.box('Console screen', (0.012, 0.26, 0.13), (-0.055, 0.88, 0.89), p.brine, bevel=0.004, rot=(0, -28, 0), parent=turret)
    m.pipe('Console stem', [(0.06, 0.88, 0.14), (0.04, 0.88, 0.8)], 0.035, p.alloy, parent=turret, smooth=False)
    radar = m.radar(p, 'Radar', (-0.72, -0.62, 1.5), turret, wide=0.62, turns=0.6, post=1.36)

    # Eleven tubes in three ranks, splayed like a hand and tipped at the sky.
    rake = m.frame((0, 0, 0), (0, -48, 0), tubes)
    kit.box('Bed', (0.95, 0.86, 0.12), (0.1, 0, -0.34), p.dark, bevel=0.03, parent=rake)
    kit.loft('Breech block', kit.curve([(-0.62, 0.4, -0.3, 0.3), (-0.45, 0.5, -0.38, 0.4), (-0.15, 0.5, -0.38, 0.4)], 4), p.shell, square=4, parent=rake)
    places = []
    for z, count in ((-0.24, 4), (0.02, 3), (0.28, 4)):
        for i in range(count):
            u = i - (count - 1) / 2
            places.append(m.place((-0.2, u * 0.24, z), (0, -z * 14, u * 3.4)))
    shell = m.melt(kit.lathe('t', [(0, 0.09), (0.02, 0.105), (1.45, 0.105), (1.46, 0.122), (1.6, 0.122), (1.61, 0.085), (1.3, 0.08)], None, segments=20))
    kit.stamp('Tubes', shell, places, p.shell, 'flare tube', rake)
    collar = m.melt(*(kit.lathe('c', [(x, 0.1), (x + 0.005, 0.115), (x + w, 0.115), (x + w + 0.005, 0.1)], None, segments=20) for x, w in ((1.12, 0.24), (0.42, 0.08))))
    kit.stamp('Tube collars', collar, places, p.team, 'flare collar', rake)
    kit.stamp('Flare tips', m.melt(kit.lathe('f', [(1.3, 0.078), (1.5, 0.074), (1.58, 0.045), (1.61, 0.012)], None, segments=16)), places, flare, 'flare tip', rake)
    for x, a in ((0.36, 0.53), (0.86, 0.56)):
        m.stack('Clamp', [(-0.035, 0.47, a), (0.035, 0.47, a), (0.035, 0.4, a - 0.07), (-0.035, 0.4, a - 0.07)], p.alloy, square=6, ring=True, parent=rake).matrix_basis = Matrix.Translation((x, 0, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    kit.box('Finder', (0.36, 0.09, 0.09), (0.25, 0.0, 0.52), p.dark, bevel=0.02, parent=rake)
    kit.lathe('Finder glass', [(0, 0.034), (0.01, 0.034)], p.beacon, at=(0.43, 0, 0.52), segments=14, parent=rake)
    return hull, turret, tubes, radar


if __name__ == '__main__':
    kit.preview(build, 'flare_mast', building=True, turn=150)
