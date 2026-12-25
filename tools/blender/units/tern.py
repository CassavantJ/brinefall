"""Tern, the Meridian Compact's scout.

An open two-seat racing skiff: nearly all bow, one big fan astern, and a light gun riding on the
roll hoop above the second seat.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m


def build():
    p = m.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (-0.42, 0, 2.06), hull, kit.aim())
    gun = kit.part('Gun', (0.12, 0, 0.2), turret, kit.recoil(0.12))

    form = [(-2.05, 0.66, 0.44, 0.84), (-1.65, 0.88, 0.38, 0.98), (-0.5, 0.98, 0.34, 1.06), (0.7, 0.82, 0.36, 1.02), (1.9, 0.44, 0.46, 0.92), (2.6, 0.18, 0.58, 0.82), (2.95, 0.05, 0.68, 0.78)]
    full = kit.curve(form, 8)
    shell = kit.loft('Shell', full, p.shell, square=3.0, around=56)
    m.carve(shell, m.stack('Well', [(0.6, 0.86, 0.5), (1.0, 0.98, 0.58), (1.5, 1.02, 0.62)], p.dark, at=(-0.42, 0, 0), square=2.6))
    shell.parent = hull
    kit.loft('Flash', kit.curve([(x, w + 0.014, lo + (hi - lo) * 0.42, lo + (hi - lo) * 0.7) for x, w, lo, hi in form[1:-1]], 7), p.team, square=5, around=40, parent=hull)
    kit.loft('Bow stripe', kit.curve([(0.72, 0.34, 0.9, 1.045), (1.4, 0.36, 0.86, 1.0), (2.2, 0.2, 0.76, 0.9), (2.7, 0.07, 0.7, 0.82)], 6), p.team, square=3.2, parent=hull)
    m.skirt(form[:-1], p.rubber, hull, out=0.09, low=0.22, top=0.5, finger=0.075)
    kit.lathe('Bow eye', [(-0.02, 0.05), (0.02, 0.05)], p.alloy, at=(2.96, 0, 0.75), axis='Y', segments=16, parent=hull)

    # Cockpit: coaming, seats in line, a console, a wheel, and two crew.
    rim = [(-0.42 + 1.0 * math.copysign(abs(math.cos(a)) ** 0.77, math.cos(a)), 0.6 * math.copysign(abs(math.sin(a)) ** 0.77, math.sin(a))) for a in (math.tau * i / 40 for i in range(41))]
    m.pipe('Coaming', [(x, y, m.deck(full, x)[1] + 0.005 - 0.08 * max(0, abs(y) - 0.45)) for x, y in rim], 0.035, p.rubber, parent=hull, smooth=False)
    for x, turn in ((0.08, 0), (-0.82, 0)):
        kit.box('Seat', (0.4, 0.42, 0.12), (x - 0.05, 0, 0.72), p.teak, bevel=0.04, parent=hull)
        kit.box('Seat back', (0.1, 0.42, 0.5), (x - 0.28, 0, 0.95), p.teak, bevel=0.04, rot=(0, -10, 0), parent=hull)
        kit.box('Headrest', (0.1, 0.24, 0.12), (x - 0.34, 0, 1.24), p.dark, bevel=0.04, rot=(0, -10, 0), parent=hull)
    m.sailor(p, (0.03, 0, 0.74), hull)
    m.sailor(p, (-0.87, 0, 0.78), hull, tone='54382a', reach=0.36)
    kit.prism('Console', [(0.36, 0.8), (0.34, 1.02), (0.56, 1.14), (0.66, 0.98)], 0.8, p.dark, bevel=0.03, parent=hull)
    kit.box('Screen', (0.02, 0.3, 0.09), (0.405, 0.1, 1.07), p.brine, bevel=0.004, rot=(0, 60, 0), parent=hull)
    kit.lathe('Wheel', [(-0.015, 0.13), (0, 0.15), (0.015, 0.13), (0, 0.115)], p.dark, at=(0.33, 0, 1.03), axis='X', segments=24, parent=hull, ring=True)
    m.sheet('Windscreen', [[(0.7 - 0.5 * abs(math.sin(a)) ** 1.6 - 0.32 * v, (0.52 - 0.08 * v) * math.sin(a), 1.02 + 0.36 * v - 0.12 * v * abs(math.sin(a))) for a in (math.radians(d) for d in range(-80, 81, 10))] for v in (0, 0.33, 0.66, 1)], p.glass, thick=0.018, parent=hull)
    m.pipe('Screen frame', [(0.38 - 0.5 * abs(math.sin(a)) ** 1.6, 0.44 * math.sin(a), 1.39 - 0.12 * abs(math.sin(a))) for a in (math.radians(d) for d in range(-80, 81, 10))], 0.016, p.alloy, parent=hull, smooth=False)

    # The hoop, braced aft, and the gun on it.
    for x, r in ((-0.42, 0.045), (-0.58, 0.032)):
        m.pipe('Hoop', [(x - 0.15, -0.84, 0.95), (x - 0.08, -0.8, 1.5), (x, -0.5, 1.92), (x, 0, 2.02), (x, 0.5, 1.92), (x - 0.08, 0.8, 1.5), (x - 0.15, 0.84, 0.95)], r, p.alloy, parent=hull)
    m.rods('Hoop braces', [((-0.55, s * 0.72, 1.7), (-1.35, s * 0.62, 1.02)) for s in (-1, 1)], 0.028, p.alloy, hull)
    kit.lathe('Hoop pad', [(-0.1, 0.14), (-0.02, 0.19), (0.02, 0.19)], p.shell, at=(-0.45, 0, 2.03), axis='Z', segments=28, parent=hull)
    kit.lathe('Pintle', [(0, 0.16), (0.05, 0.16), (0.08, 0.07), (0.2, 0.06)], p.alloy, axis='Z', segments=24, parent=turret)
    m.sheet('Shield', [[(0.5 - 0.1 * abs(y) / 0.36 - 0.12 * max(0, z), y * (1 - 0.25 * max(0, z)), 0.2 + z * 0.34) for y in (-0.34, -0.22, -0.08, 0.08, 0.22, 0.34)] for z in (-0.35, 0, 0.35, 0.62)], p.team, thick=0.025, parent=turret)
    kit.box('Yoke', (0.18, 0.2, 0.08), (0.1, 0, 0.14), p.alloy, bevel=0.02, parent=turret)
    kit.box('Receiver', (0.55, 0.11, 0.15), (0.02, 0, 0.02), p.dark, bevel=0.025, parent=gun)
    kit.lathe('Magazine', [(-0.09, 0.1), (-0.07, 0.13), (0.07, 0.13), (0.09, 0.1)], p.shell, at=(0.05, 0.16, 0.02), axis='Y', segments=28, parent=gun)
    kit.lathe('Barrel', [(0.25, 0.06), (0.55, 0.055), (0.57, 0.034), (1.32, 0.03), (1.34, 0.05), (1.5, 0.05), (1.51, 0.03), (1.4, 0.02)], p.alloy, parent=gun, segments=20)
    for i in range(5):
        kit.lathe('Fin', [(0.6 + i * 0.07, 0.03), (0.605 + i * 0.07, 0.054), (0.625 + i * 0.07, 0.054), (0.63 + i * 0.07, 0.03)], p.dark, segments=20, parent=gun)
    kit.box('Marking light', (0.18, 0.07, 0.07), (0.3, -0.12, 0.05), p.shell, bevel=0.02, parent=gun)
    kit.lathe('Marking lens', [(0, 0.03), (0.01, 0.03)], p.beacon, at=(0.39, -0.12, 0.05), segments=16, parent=gun)

    # One big fan, its engine and twin rudders.
    fan = m.ducted_fan(p, 'Fan', (-1.72, 0, 1.68), 0.72, hull, turns=7, count=9)
    kit.loft('Engine', kit.curve([(-1.95, 0.3, 0.7, 1.05), (-1.6, 0.36, 0.7, 1.2), (-1.36, 0.28, 0.8, 1.1)], 5), p.shell, square=2.8, parent=hull)
    kit.prism('Fan foot', [(-2.0, 0.8), (-1.95, 1.1), (-1.55, 1.1), (-1.35, 0.8)], 0.7, p.shell, bevel=0.05, taper=0.14, parent=hull)
    for side in (-1, 1):
        kit.prism('Rudder', [(-2.36, 1.08), (-2.44, 2.28), (-2.2, 2.28), (-2.14, 1.08)], 0.04, p.team, y=side * 0.34, bevel=0.012, parent=hull)
        kit.prism('Tail boom', [(-2.36, 0.94), (-2.34, 1.12), (-1.7, 0.98), (-1.7, 0.86)], 0.07, p.shell, y=side * 0.34, bevel=0.015, parent=hull)
        kit.box('Bow lamp', (0.2, 0.05, 0.05), (2.02, side * 0.36, 0.89), p.lamp, bevel=0.015, rot=(0, 12, side * -20), parent=hull)
        m.rail(p, [(x, side * (m.deck(full, x)[0] - 0.17), m.deck(full, x)[1] - 0.02) for x in (0.9, 1.4, 1.9)], hull, height=0.16, spacing=0.4, thick=0.011)
        m.vents(p, (-1.32, side * 0.66, 1.0), 3, 0.16, hull, pitch=0.09, rot=(side * -10, 3, 0))
        m.beacon(p, (-1.86, side * 0.58, 0.93), hull, size=0.032)
        kit.lathe('Fuel can', [(-0.2, 0.06), (-0.18, 0.09), (0.18, 0.09), (0.2, 0.06)], p.team if side > 0 else p.alloy, at=(-0.6, side * 0.86, 1.1), segments=20, parent=hull)
    m.pipe('Whip', [(-1.3, 0.3, 1.1), (-1.36, 0.3, 2.4), (-1.5, 0.3, 3.1)], 0.008, p.dark, parent=hull)
    kit.box('Pennant', (0.26, 0.01, 0.15), (-1.6, 0.3, 2.95), p.team, bevel=0, rot=(0, -10, 0), parent=hull)
    return hull, turret, gun, fan


if __name__ == '__main__':
    kit.preview(build, 'tern', turn=-14)
