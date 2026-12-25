"""Dredger, the Meridian Compact's harvester.

A broad raft that eats the salt pans: a bucket wheel on a swinging boom breaks the crust, a ribbed
hose sucks it aft, and the crystal lies in an open hopper between the crew's glass cab and the fans.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m


def build():
    p = m.paints()
    hull = kit.part('Hull')
    boom = kit.part('Boom', (1.5, 0, 1.62), hull, kit.sway('Y', 2.2, 0.16))
    wheel = kit.part('Wheel', (1.7, 0, -0.74), boom, kit.spin('Y', 0.55))

    form = [(-3.35, 1.5, 0.64, 1.2), (-2.95, 1.86, 0.56, 1.32), (-1.5, 2.04, 0.52, 1.4), (0.5, 2.06, 0.52, 1.4), (1.7, 1.86, 0.54, 1.34), (2.25, 1.42, 0.6, 1.24), (2.48, 0.8, 0.7, 1.12)]
    full = m.boat(p, form, hull, square=4.2, seams=(-2.2, 0.62), finger=0.115)

    # The hopper, ribbed outside, with its load heaped above the rim.
    at = (-0.95, 0, 0)
    m.stack('Hopper', [(1.3, 1.16, 1.2), (2.02, 1.42, 1.5), (2.1, 1.47, 1.55), (2.16, 1.45, 1.53), (2.16, 1.34, 1.42), (1.4, 1.02, 1.06)], p.shell, at=at, square=5, around=56, ring=True, parent=hull)
    m.stack('Hopper band', [(1.84, 1.375, 1.445), (1.86, 1.41, 1.48), (2.03, 1.45, 1.53), (2.05, 1.42, 1.5)], p.team, at=at, square=5, around=56, ring=True, parent=hull)
    m.crystals('Crystal', (-2.1, -1.2, 1.9), (0.2, 1.2, 1.9), 180, p, hull, size=(0.18, 0.44), heap=0.42)
    for side in (-1, 1):
        for i in range(5):
            kit.prism('Hopper rib', [(0, 1.36), (0, 1.84), (0.06, 1.84), (0.06, 1.36)], 0.08, p.alloy, bevel=0.01, parent=m.frame((-1.95 + i * 0.48, side * 1.32, 0), (0, 0, 0), hull)).rotation_euler.x = 0
        # Stern fans on pylons, rudders, rails and deck gear.
        kit.prism('Fan pylon', [(-3.3, 1.1), (-3.2, 1.45), (-2.85, 1.45), (-2.5, 1.2)], 0.2, p.shell, y=side * 1.16, parent=hull)
        kit.prism('Rudder', [(-3.62, 1.5), (-3.68, 2.3), (-3.44, 2.3), (-3.4, 1.5)], 0.05, p.team, y=side * 1.16, bevel=0.015, parent=hull)
        m.rail(p, [(x, side * (m.deck(full, x)[0] - 0.13), m.deck(full, x)[1] - 0.02) for x in (-2.5, -1.7, -0.8, 0.1, 0.9)], hull, height=0.34)
        m.beacon(p, (-2.75, side * 1.72, 1.3), hull)
        kit.box('Bow lamp', (0.16, 0.2, 0.09), (2.12, side * 1.25, 1.24), p.lamp, bevel=0.03, rot=(0, 10, side * 32), parent=hull)
        kit.box('Cleat', (0.24, 0.05, 0.06), (1.55, side * 1.68, 1.37), p.alloy, bevel=0.02, parent=hull)
        kit.box('Gunwale fender', (0.7, 0.12, 0.16), (-0.9, side * 2.06, 1.14), p.rubber, bevel=0.05, parent=hull)
    fans = [m.ducted_fan(p, f'Fan{i}', (-2.98, side * 1.16, 1.86), 0.5, hull, turns=side * 6) for i, side in enumerate((-1, 1))]
    kit.loft('Engine hump', kit.curve([(-3.15, 0.36, 1.1, 1.5), (-2.8, 0.52, 1.1, 1.78), (-2.35, 0.48, 1.2, 1.74)], 5), p.shell, square=3, parent=hull)
    m.vents(p, (-2.76, 0, 1.79), 5, 0.62, hull, pitch=0.1, rot=(0, -3, 0))
    m.hatch(p, (0.86, -1.42, 1.405), (0.5, 0.5), hull)

    # The cab to port, a winch to starboard, and the gallows that hold up the boom.
    m.cab(p, (1.22, 1.22, 1.34), (1.2, 1.02), hull, z=1.12)
    radar = m.radar(p, 'Radar', (1.0, 1.22, 2.62), hull, wide=0.52, post=0.2)
    m.pipe('Aerial', [(0.75, 1.5, 2.4), (0.72, 1.5, 3.1), (0.62, 1.5, 3.6)], 0.008, p.dark, parent=hull)
    kit.lathe('Winch drum', [(-0.26, 0.24), (-0.22, 0.24), (-0.21, 0.15), (0.21, 0.15), (0.22, 0.24), (0.26, 0.24)], p.dark, at=(1.3, -1.12, 1.62), axis='Y', parent=hull)
    for y in (-1.44, -0.8):
        kit.prism('Winch cheek', [(1.02, 1.34), (1.2, 1.72), (1.4, 1.72), (1.58, 1.34)], 0.05, p.team, y=y, bevel=0.012, parent=hull)
    m.rods('Gallows', [((1.0, s * 0.62, 1.36), (1.28, s * 0.32, 2.62)) for s in (-1, 1)] + [((0.62, s * 0.5, 1.36), (1.28, s * 0.32, 2.62)) for s in (-1, 1)] + [((1.28, -0.36, 2.62), (1.28, 0.36, 2.62))], 0.05, p.alloy, hull)
    kit.lathe('Sheave', [(-0.05, 0.1), (-0.03, 0.13), (0, 0.1), (0.03, 0.13), (0.05, 0.1)], p.dark, at=(1.3, 0, 2.62), axis='Y', parent=hull)
    m.pipe('Winch cable', [(1.3, -1.12, 1.78), (1.29, -0.1, 2.72)], 0.014, p.dark, parent=hull, smooth=False)
    m.hose('Suction hose', [(1.5, 0, 1.68), (1.15, 0, 2.05), (0.6, 0, 2.42), (0.0, 0, 2.62), (-0.42, 0, 2.5)], 0.15, p.rubber, p.dark, hull)
    kit.lathe('Spout', [(0, 0.17), (0.02, 0.21), (0.14, 0.21), (0.16, 0.17), (0.34, 0.26), (0.36, 0.2)], p.alloy, at=(-0.36, 0, 2.52), axis='X', segments=28, parent=hull).rotation_euler = (0, math.radians(140), 0)
    m.rods('Hose stand', [((0.28, s * 0.5, 2.12), (0.2, s * 0.08, 2.44)) for s in (-1, 1)], 0.035, p.alloy, hull)

    # The boom: two box arms, a trunnion, the intake hood, and the wheel in their fork.
    kit.lathe('Trunnion', [(-0.72, 0.12), (-0.7, 0.17), (0.7, 0.17), (0.72, 0.12)], p.alloy, axis='Y', parent=boom)
    for side in (-1, 1):
        kit.prism('Trunnion block', [(1.3, 1.24), (1.36, 1.8), (1.64, 1.8), (1.78, 1.24)], 0.12, p.shell, y=side * 0.76, parent=hull)
        kit.prism('Arm', [(-0.12, -0.13), (-0.14, 0.14), (0.55, 0.2), (1.82, -0.58), (1.88, -0.8), (1.68, -0.9), (0.5, -0.12)], 0.12, p.shell, y=side * 0.5, bevel=0.03, parent=boom)
        kit.prism('Arm flash', [(0.16, 0.0), (0.18, 0.12), (0.54, 0.15), (1.5, -0.4), (1.48, -0.5), (0.52, 0.0)], 0.14, p.team, y=side * 0.5, bevel=0.01, parent=boom)
        kit.lathe('Axle cap', [(-0.05, 0.15), (0.02, 0.15), (0.05, 0.08)], p.alloy, at=(1.7, side * 0.58, -0.74), axis='Y', segments=24, parent=boom)
        m.pipe('Stay', [(-0.2, side * 0.1, 1.0), (1.3, side * 0.5, -0.12)], 0.016, p.dark, parent=boom, smooth=False)
        m.pipe('Hydraulic', [(0.25, side * 0.62, 0.02), (1.0, side * 0.6, -0.16), (1.7, side * 0.6, -0.6)], 0.022, p.dark, parent=boom)
    m.sheet('Hood', [[(1.7 + 0.78 * math.cos(math.radians(a)), y, -0.74 + 0.78 * math.sin(math.radians(a))) for y in (-0.42, -0.2, 0, 0.2, 0.42)] for a in range(88, 200, 14)], p.shell, thick=0.05, parent=boom)
    m.pipe('Hood lip', [(1.73, -0.43, 0.05), (1.73, 0.43, 0.05)], 0.03, p.team, parent=boom, smooth=False)
    m.hose('Intake hose', [(1.24, 0, -0.16), (0.86, 0, 0.24), (0.4, 0, 0.3), (0.0, 0, 0.08)], 0.15, p.rubber, p.dark, boom)

    # The wheel: a drum between rims, with nine toothed buckets.
    kit.lathe('Drum', [(-0.36, 0.2), (-0.34, 0.34), (0.34, 0.34), (0.36, 0.2)], p.dark, axis='Y', parent=wheel)
    for y in (-0.33, 0.33):
        kit.lathe('Rim', [(y - 0.03, 0.44), (y - 0.03, 0.54), (y + 0.03, 0.54), (y + 0.03, 0.44)], p.alloy, axis='Y', segments=48, parent=wheel, ring=True)
    m.rods('Spokes', [((0.3 * math.cos(a), y, 0.3 * math.sin(a)), (0.48 * math.cos(a), y, 0.48 * math.sin(a))) for y in (-0.33, 0.33) for a in (math.tau * i / 9 for i in range(9))], 0.03, p.alloy, wheel)
    scoop = m.sheet('Scoop', [[(0.56 + 0.15 * math.cos(math.radians(a)), y, 0.15 * math.sin(math.radians(a))) for y in (-0.34, 0, 0.34)] for a in range(-20, 221, 30)], p.alloy, thick=0.03)
    cheeks = [kit.lathe('Cheek', [(y - 0.015, 0.15), (y + 0.015, 0.15)], p.alloy, at=(0.56, 0, 0), axis='Y', segments=16) for y in (-0.33, 0.33)]
    teeth = [kit.box('Tooth', (0.13, 0.07, 0.04), (0.73, y, -0.05), p.alloy, bevel=0) for y in (-0.27, -0.09, 0.09, 0.27)]
    kit.stamp('Buckets', m.melt(scoop, *cheeks, *teeth), [Matrix.Rotation(math.tau * i / 9, 4, 'Y') for i in range(9)], p.alloy, 'bucket', wheel)
    return hull, boom, wheel, radar, *fans


if __name__ == '__main__':
    kit.preview(build, 'dredger')
