"""Gannet, the Meridian Compact's dive bomber.

A seabird drawn by a naval architect: a drooping beak, kinked white wings with black tips and a lift
fan sunk in each, and a single long torpedo of a bomb carried against the belly.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m


def build():
    p = m.paints(dust=0)
    hull = kit.part('Hull')

    form = [(-3.0, 0.2, -0.06, 0.3), (-2.2, 0.34, -0.2, 0.42), (-0.9, 0.5, -0.36, 0.54), (0.5, 0.52, -0.4, 0.56), (1.7, 0.42, -0.34, 0.46), (2.6, 0.25, -0.24, 0.24), (3.3, 0.11, -0.2, 0.0), (3.95, 0.015, -0.24, -0.2)]
    full = kit.curve(form, 8)
    split = next(i for i, s in enumerate(full) if s[0] > 2.75)
    kit.loft('Body', full[:split + 1], p.shell, square=2.4, around=48, parent=hull)
    kit.loft('Beak', full[split:], p.dark, square=2.4, around=48, parent=hull)
    kit.loft('Collar', [(x, w + 0.012, lo - 0.012, hi + 0.012) for x, w, lo, hi in full[split - 3:split + 1]], p.team, square=2.4, around=48, parent=hull)
    kit.loft('Canopy', kit.curve([(0.55, 0.12, 0.34, 0.6), (0.95, 0.27, 0.3, 0.77), (1.6, 0.29, 0.2, 0.7), (2.15, 0.2, 0.1, 0.46), (2.5, 0.07, 0.08, 0.29)], 6), p.glass, square=2.3, around=36, parent=hull)
    for x, w, z in ((1.0, 0.275, 0.785), (1.55, 0.3, 0.722)):
        m.pipe('Canopy bar', [(x, w * math.cos(a), 0.3 + (z - 0.3) * math.sin(a)) for a in (math.pi * i / 12 for i in range(13))], 0.018, p.shell, parent=hull, smooth=False)
    kit.loft('Spine', kit.curve([(0.7, 0.14, 0.4, 0.66), (0.1, 0.2, 0.4, 0.78), (-1.2, 0.16, 0.36, 0.7), (-2.3, 0.08, 0.3, 0.5)], 6), p.team, square=2.6, parent=hull)
    for x in (-1.6, -0.1):
        m.seam('Panel gap', full, x, p.dark, hull, square=2.4, reach=250)

    # Wings, cut from one curve: white, then a coloured chevron, then black tips.
    fans = []
    for i, side in enumerate((-1, 1)):
        plan = [(0.3, 1.0, -1.35, 0.1, 0.36), (0.95, 1.2, -1.12, 0.38, 0.34), (1.9, 1.3, -0.8, 0.56, 0.3), (2.7, 0.72, -0.66, 0.48, 0.2), (3.55, -0.34, -1.16, 0.28, 0.12), (4.45, -1.75, -2.15, 0.02, 0.04)]
        cut = [(side * y, *rest) for y, *rest in kit.curve(plan, 8)]
        a, b = (next(k for k, s in enumerate(cut) if abs(s[0]) > y) for y in (2.62, 3.15))
        wing = m.wing('Wing', cut[:a + 1], p.shell, around=32)
        kit_hole = kit.lathe('Fan hole', [(-0.6, 0.67), (0.6, 0.67)], p.dark, at=(0.12, side * 1.32, 0.46), axis='Z', segments=48)
        m.carve(wing, kit_hole)
        wing.parent = hull
        m.wing('Wing chevron', cut[a:b + 1], p.team, around=32, parent=hull)
        m.wing('Wing tip', cut[b:], p.dark, around=32, parent=hull)
        fans.append(m.ducted_fan(p, f'Fan{i}', (0.12, side * 1.32, 0.45), 0.58, hull, turns=side * 6, axis='Z', long=0.62, count=9, band=False))
        m.pipe('Fan lip', [(0.12 + 0.7 * math.cos(t), side * 1.32 + 0.7 * math.sin(t), 0.63) for t in (math.tau * k / 40 for k in range(41))], 0.03, p.team, parent=hull, smooth=False)
        # Flap gaps, tip lights, a wing fence and the root fairing with its intake.
        m.rods('Flap gap', [((-0.8, side * 0.8, 0.44), (-0.55, side * 1.95, 0.63)), ((-0.5, side * 2.05, 0.62), (-0.44, side * 2.6, 0.56))], 0.012, p.dark, hull)
        m.wing('Wing fence', [(0.46, 0.95, -0.82, side * 2.12, 0.05), (0.8, 0.5, -0.9, side * 2.12, 0.03)], p.shell, upright=True, parent=hull)
        kit.lathe('Tip light', [(-0.09, 0.02), (0.0, 0.035), (0.09, 0.02)], p.beacon, at=(-1.62, side * 4.36, 0.05), segments=12, parent=hull)
        kit.loft('Intake', kit.curve([(1.32, 0.15, -0.04, 0.24), (0.9, 0.19, -0.1, 0.34), (-0.6, 0.12, -0.1, 0.3)], 5), p.shell, y=side * 0.56, square=3, parent=hull)
        kit.loft('Intake mouth', [(1.325, 0.115, 0.0, 0.2), (1.335, 0.112, 0.003, 0.197)], p.dark, y=side * 0.56, square=3, parent=hull)
        # Tail: canted fins with coloured rudders, on stubs beside the pusher fan.
        f = m.frame((-2.75, side * 0.42, 0.18), (side * -34, 0, 0), hull)
        m.wing('Tail fin', [(-0.1, 0.42, -0.62, 0, 0.12), (0.7, 0.0, -0.78, 0, 0.08), (1.25, -0.42, -0.92, 0, 0.04)], p.shell, upright=True, parent=f)
        m.wing('Rudder', [(0.14, -0.28, -0.69, 0, 0.11), (0.7, -0.4, -0.82, 0, 0.085), (1.16, -0.6, -0.95, 0, 0.055)], p.team, upright=True, parent=f)
        m.wing('Belly fin', [(side * 0.3, -2.3, -3.1, -0.1, 0.08), (side * 0.82, -2.85, -3.25, -0.42, 0.03)], p.dark, parent=hull)
        kit.box('Landing lamp', (0.05, 0.16, 0.05), (1.27, side * 1.5, 0.48), p.lamp, bevel=0.015, rot=(0, 0, side * 6), parent=hull)
        for k in range(3):
            kit.box('Gill', (0.03, 0.02, 0.2), (-1.35 - k * 0.12, side * 0.485 - side * k * 0.022, 0.1), p.dark, bevel=0.006, rot=(0, 24, 0), parent=hull)
        kit.prism('Skid strut', [(-0.95, -0.3), (-1.1, -0.72), (-1.0, -0.72), (-0.75, -0.3)], 0.05, p.alloy, y=side * 0.4, bevel=0.012, parent=hull)
        m.pipe('Skid', [(-1.5, side * 0.44, -0.7), (-1.35, side * 0.44, -0.74), (-0.6, side * 0.44, -0.74), (-0.4, side * 0.44, -0.66)], 0.035, p.dark, parent=hull)
    tail = m.ducted_fan(p, 'TailFan', (-3.16, 0, 0.12), 0.4, hull, turns=9, count=9)
    m.rods('Tail stators', [((-3.0, 0.1 * math.cos(a), 0.12 + 0.1 * math.sin(a)), (-3.05, 0.42 * math.cos(a), 0.12 + 0.42 * math.sin(a))) for a in (math.radians(45 + 90 * k) for k in range(4))], 0.03, p.shell, hull)
    kit.lathe('Pitot', [(0, 0.014), (0.5, 0.007)], p.alloy, at=(3.85, 0, -0.22), segments=10, parent=hull)
    m.pipe('Whip', [(-1.7, 0, 0.6), (-1.85, 0, 0.95), (-2.05, 0, 1.15)], 0.01, p.dark, parent=hull)
    m.beacon(p, (-0.55, 0, 0.745), hull, size=0.045)

    # The bomb, in a cradle, half sunk in the belly.
    body = [(-1.25, 0.05), (-1.15, 0.14), (-0.75, 0.21), (0.9, 0.22), (1.22, 0.17), (1.42, 0.06), (1.46, 0.02)]
    kit.lathe('Bomb', body, p.alloy, at=(0.1, 0, -0.62), segments=32, parent=hull)
    kit.lathe('Bomb nose', [(1.05, 0.202), (1.06, 0.215), (1.22, 0.18), (1.42, 0.07), (1.48, 0.02)], p.brass, at=(0.1, 0, -0.62), segments=32, parent=hull)
    kit.lathe('Bomb band', [(0.4, 0.22), (0.41, 0.232), (0.62, 0.232), (0.63, 0.22)], p.team, at=(0.1, 0, -0.62), segments=32, parent=hull)
    for k in range(4):
        kit.prism('Bomb fin', [(-0.8, 0.16), (-1.08, 0.34), (-1.3, 0.34), (-1.22, 0.05)], 0.025, p.dark, bevel=0.006, parent=m.frame((0.1, 0, -0.62), (45 + 90 * k, 0, 0), hull))
    for x in (-0.4, 0.75):
        kit.box('Bomb clamp', (0.1, 0.5, 0.2), (x, 0, -0.42), p.dark, bevel=0.03, parent=hull)
    return hull, *fans, tail


if __name__ == '__main__':
    m.fly(build, 'gannet')
