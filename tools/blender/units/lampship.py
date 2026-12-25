"""Lampship, the Meridian Compact's long-range gun.

A lighthouse taken to war: a ringed glass lens as tall as a man on a turntable, with three mirror
petals that snap open round it to gather the light when it fires.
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
    turret = kit.part('Turret', (0.15, 0, 1.44), hull, kit.aim())
    lens = kit.part('Lens', (0.2, 0, 1.36), turret, kit.recoil(0.22))
    left = kit.part('PetalLeft', (0.05, 1.22, 0), lens, kit.strike('Z', 34))
    right = kit.part('PetalRight', (0.05, -1.22, 0), lens, kit.strike('Z', -34))
    crown = kit.part('PetalTop', (0.05, 0, 1.22), lens, kit.strike('Y', -34))

    form = [(-3.4, 1.2, 0.66, 1.16), (-2.95, 1.5, 0.56, 1.3), (-1.3, 1.78, 0.52, 1.4), (0.6, 1.76, 0.52, 1.38), (2.0, 1.4, 0.56, 1.24), (3.1, 0.8, 0.68, 1.06), (3.7, 0.2, 0.82, 0.94)]
    full = m.boat(p, form, hull, seams=(-1.75, 1.95))
    kit.loft('Fore deck', kit.curve([(1.98, 0.86, 1.05, 1.27), (2.6, 0.62, 0.95, 1.19), (3.2, 0.3, 0.9, 1.07)], 6), p.team, square=4, parent=hull)

    # Bridge right forward and low, engines and capacitor drums astern.
    m.cab(p, (1.95, 0, 1.16), (0.95, 1.15), hull, z=0.62, lean=0.1)
    for side in (-1, 1):
        kit.prism('Fan pylon', [(-3.2, 1.05), (-3.15, 1.4), (-2.8, 1.4), (-2.5, 1.15)], 0.18, p.shell, y=side * 0.92, parent=hull)
        kit.prism('Rudder', [(-3.62, 1.4), (-3.7, 2.24), (-3.44, 2.24), (-3.38, 1.4)], 0.05, p.team, y=side * 0.92, bevel=0.015, parent=hull)
        for i, x in enumerate((-2.0, -1.62)):
            kit.lathe('Capacitor', [(0, 0.17), (0.05, 0.2), (0.5, 0.2), (0.54, 0.14), (0.6, 0.12)], p.brass if i else p.alloy, at=(x, side * 0.92, 1.34), axis='Z', segments=28, parent=hull)
            kit.lathe('Capacitor band', [(0.2, 0.2), (0.21, 0.212), (0.32, 0.212), (0.33, 0.2)], p.brine, at=(x, side * 0.92, 1.34), axis='Z', segments=28, parent=hull)
        m.pipe('Feed cable', [(-1.62, side * 0.92, 1.92), (-1.25, side * 0.98, 2.0), (-0.95, side * 0.72, 1.6), (-0.8, side * 0.5, 1.44)], 0.045, p.rubber, parent=hull)
        m.rail(p, [(x, side * (m.deck(full, x)[0] - 0.14), m.deck(full, x)[1] - 0.02) for x in (-2.5, -1.7, -0.9, 0, 0.9, 1.7)], hull)
        kit.box('Bow lamp', (0.2, 0.08, 0.05), (3.1, side * 0.55, 1.0), p.lamp, bevel=0.015, rot=(0, 18, side * -30), parent=hull)
        m.beacon(p, (-3.0, side * 1.28, 1.26), hull)
        m.hatch(p, (0.95, side * 1.34, 1.37), (0.56, 0.34), hull, rot=(side * -4, 3, 0))
        # Legs folded along the hull that steady it while it fires.
        kit.prism('Steadying leg', [(-0.55, 0.92), (-0.5, 1.12), (0.45, 1.06), (0.5, 0.92)], 0.1, p.alloy, y=side * 1.84, bevel=0.025, parent=hull)
        kit.lathe('Leg foot', [(-0.05, 0.17), (0.05, 0.17)], p.dark, at=(-0.55, side * 1.92, 1.02), axis='Y', segments=20, parent=hull)
    kit.loft('Engine hump', kit.curve([(-3.0, 0.3, 1.1, 1.5), (-2.6, 0.46, 1.1, 1.7), (-1.7, 0.42, 1.2, 1.62), (-1.4, 0.3, 1.2, 1.46)], 5), p.shell, square=2.8, parent=hull)
    m.vents(p, (-2.2, 0, 1.69), 6, 0.5, hull, pitch=0.1)
    fans = [m.ducted_fan(p, f'Fan{i}', (-2.98, side * 0.92, 1.82), 0.52, hull, turns=side * 6) for i, side in enumerate((-1, 1))]

    # Turntable, with a yoke like the frame of a great ship's lamp.
    kit.lathe('Ring', [(-0.08, 1.22), (0.04, 1.22), (0.06, 1.16), (0.06, 0.4)], p.dark, axis='Z', segments=64, parent=turret)
    kit.lathe('Turntable', [(0.0, 1.12), (0.1, 1.12), (0.16, 1.04), (0.2, 0.7)], p.shell, axis='Z', segments=64, parent=turret)
    m.boxes('Turntable studs', (0.16, 0.05, 0.05), m.ring(28, 1.12, 0.09), p.alloy, bevel=0.01, parent=turret)
    for side in (-1, 1):
        kit.prism('Yoke', [(-0.55, 0.12), (-0.2, 0.95), (0.0, 1.58), (0.4, 1.58), (0.5, 1.0), (0.75, 0.12)], 0.14, p.shell, y=side * 1.0, bevel=0.04, parent=turret)
        kit.prism('Yoke flash', [(-0.34, 0.24), (-0.08, 0.95), (0.06, 1.36), (0.18, 1.36), (0.1, 0.9), (-0.06, 0.24)], 0.17, p.team, y=side * 1.0, bevel=0.015, parent=turret)
        kit.lathe('Trunnion', [(-0.12, 0.2), (0.12, 0.2), (0.15, 0.12)], p.brass, at=(0.2, side * 1.06, 1.36), axis='Y', segments=28, parent=turret)
        m.pipe('Yoke rail', [(-0.9, side * 0.62, 0.18), (-0.9, side * 0.62, 0.7), (-0.3, side * 0.86, 0.9)], 0.02, p.alloy, parent=turret)

    # The lamp house, tapering astern, finned like a searchlight.
    kit.lathe('Lamp house', [(-1.3, 0.12), (-1.24, 0.34), (-0.95, 0.44), (-0.5, 0.72), (-0.16, 0.86), (-0.05, 0.86)], p.shell, segments=56, parent=lens)
    for i in range(5):
        x = -0.98 + i * 0.11
        r = 0.47 + i * 0.065
        kit.lathe('Cooling fin', [(x, r - 0.05), (x + 0.01, r + 0.08), (x + 0.035, r + 0.08), (x + 0.045, r - 0.05)], p.alloy, segments=48, parent=lens)
    kit.lathe('Lamp cap', [(-1.42, 0.05), (-1.4, 0.16), (-1.24, 0.2)], p.brass, segments=28, parent=lens)
    kit.box('Sight', (0.42, 0.16, 0.16), (-0.35, 0.46, 0.86), p.dark, bevel=0.03, parent=lens)
    kit.lathe('Sight glass', [(0, 0.055), (0.01, 0.055)], p.beacon, at=(-0.14, 0.46, 0.86), segments=16, parent=lens)

    # The lens itself: a bull's-eye and stepped rings, each in brass.
    def bulge(r):
        return 0.12 + 0.42 * math.sqrt(max(0.0, 1 - (r / 1.22) ** 2))
    kit.lathe('Lens back', [(-0.08, 1.02), (0.02, 1.1), (0.1, 1.1)], p.lens, segments=64, parent=lens)
    edges = [0.3, 0.46, 0.62, 0.78, 0.93, 1.07]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        kit.lathe('Lens ring', [(0.0, b - 0.015), (bulge(b) - 0.07, b - 0.015), (bulge(a) + 0.03, a + 0.03), (bulge(a) - 0.02, a + 0.012), (0.0, a + 0.012)], p.lens, segments=56, parent=lens, ring=True)
        kit.lathe('Lens came', [(bulge(b) - 0.12, b - 0.02), (bulge(b) - 0.03, b - 0.014), (bulge(b) - 0.03, b + 0.012), (bulge(b) - 0.12, b + 0.016)], p.brass, segments=56, parent=lens, ring=True)
    kit.lathe("Bull's-eye", [(0.0, 0.285), (0.45, 0.28), (0.55, 0.2), (0.6, 0.08)], kit.glow('Lamp heart', 'ffd68a', 3), segments=48, parent=lens)
    kit.lathe("Bull's-eye came", [(0.4, 0.28), (0.5, 0.285), (0.5, 0.325), (0.4, 0.33)], p.brass, segments=48, parent=lens, ring=True)
    m.rods('Lens bars', [((bulge(0.34) - 0.0, 0.33 * math.cos(a), 0.33 * math.sin(a)), (bulge(1.06) - 0.02, 1.09 * math.cos(a), 1.09 * math.sin(a))) for a in (math.radians(22.5 + 45 * i) for i in range(8))], 0.022, p.brass, lens)
    kit.lathe('Lens hoop', [(-0.1, 1.07), (-0.08, 1.2), (0.14, 1.2), (0.17, 1.14), (0.17, 1.07)], p.shell, segments=72, parent=lens, ring=True)
    kit.lathe('Lens hoop band', [(-0.02, 1.19), (0.0, 1.215), (0.07, 1.215), (0.09, 1.19)], p.team, segments=72, parent=lens, ring=True)

    # Petals: three fans of mirror facets, half folded forward until it fires.
    petal(p, left, lambda u, v: (0.18 + 0.74 * v, 0.05 + 0.62 * v + 0.1 * (1 - u * u), u * (0.98 - 0.42 * v)))
    petal(p, right, lambda u, v: (0.18 + 0.74 * v, -0.05 - 0.62 * v - 0.1 * (1 - u * u), u * (0.98 - 0.42 * v)))
    petal(p, crown, lambda u, v: (0.18 + 0.74 * v, u * (0.92 - 0.4 * v), 0.05 + 0.62 * v + 0.1 * (1 - u * u)))
    return hull, turret, lens, left, right, crown, *fans


def petal(p, part, at):
    """A mirror leaf over (u across, v outward), backed in white with a coloured rim and ribs."""
    n, k = 5, 6
    kit_rows = [[at(-1 + 2 * j / (n * 2), i / k) for j in range(n * 2 + 1)] for i in range(k + 1)]
    m.sheet('Petal back', kit_rows, p.shell, thick=0.05, parent=part)
    middle = [sum(q[a] for row in kit_rows for q in row) / ((k + 1) * (n * 2 + 1)) for a in range(3)]
    for j in range(n):
        a, b = -1 + 2 * (j + 0.06) / n, -1 + 2 * (j + 0.94) / n
        quad = [[at(a + (b - a) * s, 0.06 + 0.86 * t) for s in (0, 0.5, 1)] for t in (0, 0.33, 0.66, 1)]
        # Sit the glass just inside, on the side that faces the lens.
        inward = [(-q) * 0.035 for q in (0, middle[1] / max(abs(middle[1]) + abs(middle[2]), 1e-6), middle[2] / max(abs(middle[1]) + abs(middle[2]), 1e-6))]
        m.sheet('Mirror', [[(x + 0.02, y + inward[1], z + inward[2]) for x, y, z in row] for row in quad], p.mirror, thick=0.012, parent=part)
    m.pipe('Petal rim', [at(-1 + 2 * i / 14, 1.0) for i in range(15)], 0.035, p.team, parent=part, smooth=False)
    for u in (-1, 1):
        m.pipe('Petal edge', [at(u, i / 6) for i in range(7)], 0.028, p.alloy, parent=part, smooth=False)
    ax = 'Y' if abs(middle[2]) > abs(middle[1]) else 'Z'
    kit.lathe('Hinge', [(-0.42, 0.045), (0.42, 0.045)], p.brass, at=(0.02, 0, 0), axis=ax, segments=16, parent=part)
    for s in (-0.3, 0, 0.3):
        q = at(s * 1.6, 0.35)
        root = (0.02, s, 0) if ax == 'Y' else (0.02, 0, s)
        m.pipe('Petal stay', [root, q], 0.022, p.alloy, parent=part, smooth=False)


if __name__ == '__main__':
    kit.preview(build, 'lampship', turn=-14)
