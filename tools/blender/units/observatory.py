"""Observatory, the Meridian Compact's highest art.

A white slit dome turning slowly on a pillared drum, with the barrel of a great telescope thrust out
through its open shutters, and a second small dome keeping watch beside it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m

AT = (1.15, -0.35)
R = 3.72


def build():
    p = m.paints()
    hull = kit.part('Hull')
    m.quay(p, 3, hull)
    at = (*AT, 0)
    centre = Matrix.Translation(at)

    # Drum: pillars, tall lit windows between them, a coloured frieze, and a gallery round the top.
    kit.lathe('Podium', [(0.28, 4.45), (0.5, 4.43), (0.52, 4.22), (0.72, 4.2)], p.concrete, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Drum', [(0.7, 3.82), (3.5, 3.72)], p.shell, at=at, axis='Z', segments=96, parent=hull)
    m.boxes('Drum windows', (0.1, 0.5, 1.5), [centre @ q for i, q in enumerate(m.ring(18, 3.75, 2.0, start=10)) if i % 5 != 3], p.window, bevel=0.04, parent=hull)
    m.boxes('Dark windows', (0.1, 0.5, 1.5), [centre @ q for i, q in enumerate(m.ring(18, 3.75, 2.0, start=10)) if i % 5 == 3], p.glass, bevel=0.04, parent=hull)
    m.boxes('Window bars', (0.13, 0.04, 1.54), [centre @ q for q in m.ring(18, 3.76, 2.0, start=10)], p.brass, bevel=0, parent=hull)
    m.boxes('Pillars', (0.34, 0.26, 2.75), [centre @ q for q in m.ring(18, 3.86, 2.08)], p.shell, bevel=0.05, parent=hull, segments=2)
    kit.lathe('Frieze', [(2.98, 3.9), (2.99, 3.95), (3.3, 3.95), (3.31, 3.9)], p.team, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Gallery', [(3.32, 3.7), (3.4, 4.42), (3.48, 4.52), (3.6, 4.52), (3.64, 4.44)], p.shell, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Gallery deck', [(3.5, 4.4), (3.66, 4.4)], p.teak, at=at, axis='Z', segments=96, parent=hull)
    circle = [(AT[0] + 4.4 * math.cos(math.radians(a)), AT[1] + 4.4 * math.sin(math.radians(a)), 3.63) for a in range(0, 361, 10)]
    m.rail(p, circle, hull, height=0.72, spacing=0.8, thick=0.028)
    m.pipe('Mid rail', [(x, y, z + 0.38) for x, y, z in circle], 0.016, p.alloy, parent=hull, smooth=False)
    kit.lathe('Dome track', [(3.6, 3.84), (3.84, 3.84), (3.86, 3.7)], p.dark, at=at, axis='Z', segments=96, parent=hull)
    m.boxes('Dome bogies', (0.2, 0.34, 0.2), [centre @ q for q in m.ring(14, 3.86, 3.78, start=12)], p.alloy, bevel=0.03, parent=hull)

    # The dome turns with the telescope. Everything in it is built along +X, then swung to the front.
    dome = kit.part('Dome', (*AT, 3.86), hull, kit.spin('Z', 0.012))
    f = m.frame((0, 0, 0), (0, 0, 196), dome)
    skin = kit.lathe('Dome shell', [(0.0, R + 0.08), (0.12, R + 0.1), (0.14, R + 0.02)] + m.arc(R, 3, 89, 26) + m.arc(R - 0.16, 89, 0, 14), p.shell, axis='Z', segments=112)
    m.carve(skin, kit.box('Slit', (4.6, 1.5, 4.2), (1.62, 0, 2.55), p.dark, bevel=0))
    skin.parent = f
    kit.lathe('Dome floor', [(0.0, R - 0.25), (0.05, R - 0.25)], p.dark, axis='Z', segments=64, parent=f)
    kit.lathe('Dome band', [(0.16, R + 0.03), (0.17, R + 0.06), (0.42, R + 0.03), (0.43, R - 0.01)], p.team, axis='Z', segments=112, parent=f, ring=True)
    for k in range(1, 12):
        a = math.radians(30 * k)
        m.pipe('Dome rib', [((R + 0.015) * math.cos(e) * math.cos(a), (R + 0.015) * math.cos(e) * math.sin(a), (R + 0.015) * math.sin(e)) for e in (math.radians(d) for d in range(4, (70 if k in (1, 11) else 84), 8))], 0.03, p.alloy, parent=f, smooth=False)

    def over(e, y, r):
        """A point on the dome beside the slit: e degrees up from the front, y across."""
        q = math.sqrt(max(r * r - y * y, 0))
        return (q * math.cos(math.radians(e)), y, q * math.sin(math.radians(e)))
    for s in (-1, 1):
        # Shutters slid open to each side, their rails, and the slit's own frame.
        m.sheet('Shutter', [[over(e, s * y, R + 0.13) for y in (0.8, 1.1, 1.4, 1.72)] for e in range(9, 99, 9)], p.team, thick=0.09, parent=f)
        m.pipe('Slit frame', [over(e, s * 0.77, R + 0.05) for e in range(7, 107, 7)], 0.075, p.shell, parent=f, smooth=False)
        m.pipe('Shutter lip', [over(e, s * 1.74, R + 0.14) for e in range(9, 99, 9)], 0.045, p.alloy, parent=f, smooth=False)
    for e in (8, 100):
        m.rods('Shutter rail', [(over(e, -2.0, R + 0.06), over(e, 2.0, R + 0.06))], 0.05, p.alloy, f)

    # The telescope: open truss between the mirror cell and a long white barrel.
    t = m.frame((0, 0, 1.15), (0, -36, 0), f)
    kit.lathe('Barrel', [(1.0, 0.6), (1.05, 0.66), (4.0, 0.6), (4.05, 0.68), (4.35, 0.7), (4.75, 0.76), (4.8, 0.74), (4.7, 0.62), (4.2, 0.55)], p.shell, segments=56, parent=t)
    kit.lathe('Objective', [(4.3, 0.56), (4.42, 0.5), (4.5, 0.34), (4.54, 0.05)], p.lens, segments=48, parent=t)
    for x, r, wide in ((2.9, 0.63, 0.42), (4.42, 0.7, 0.14)):
        kit.lathe('Barrel band', [(x, r - 0.02), (x + 0.01, r + 0.03), (x + wide, r + 0.03), (x + wide + 0.01, r - 0.02)], p.team if x < 4 else p.brass, segments=56, parent=t, ring=True)
    for x in (3.5, 3.62, 3.74):
        kit.lathe('Focus ring', [(x, 0.6), (x + 0.01, 0.665), (x + 0.06, 0.665), (x + 0.07, 0.6)], p.brass, segments=56, parent=t, ring=True)
    kit.lathe('Mirror cell', [(-1.3, 0.3), (-1.25, 0.72), (-0.8, 0.8), (-0.6, 0.8), (-0.58, 0.7)], p.alloy, segments=48, parent=t)
    m.rods('Truss', [((-0.6, 0.72 * math.cos(a), 0.72 * math.sin(a)), (1.05, 0.62 * math.cos(b), 0.62 * math.sin(b))) for i in range(6) for a, b in ((math.tau * i / 6, math.tau * (i + 0.5) / 6), (math.tau * (i + 1) / 6, math.tau * (i + 0.5) / 6))], 0.04, p.alloy, t)
    kit.lathe('Finder', [(1.8, 0.07), (1.82, 0.11), (3.5, 0.1), (3.52, 0.14), (3.72, 0.14), (3.72, 0.1)], p.brass, at=(0, 0.42, 0.62), segments=24, parent=t)
    for x in (2.1, 3.3):
        kit.box('Finder clamp', (0.1, 0.12, 0.2), (x, 0.4, 0.56), p.dark, bevel=0.02, parent=t)
    for s in (-1, 1):
        kit.prism('Fork', [(-0.7, 0.05), (-0.35, 1.5), (0.35, 1.5), (0.7, 0.05)], 0.2, p.shell, y=s * 0.95, bevel=0.05, parent=f)
    kit.box('Dome lamp', (0.1, 0.5, 0.08), (R - 0.02, 0, 0.55), p.lamp, bevel=0.02, parent=f)

    # Entrance hall at the front, with steps, doors and its own small terrace.
    front = AT[0] - 3.85
    m.stack('Entrance', [(0.3, 1.15, 1.35), (2.75, 1.1, 1.3), (2.86, 1.22, 1.42), (3.0, 1.2, 1.4)], p.shell, at=(front - 0.45, AT[1], 0), square=6, parent=hull)
    m.stack('Entrance roof', [(2.96, 1.05, 1.25), (3.05, 1.05, 1.25)], p.team, at=(front - 0.45, AT[1], 0), square=6, parent=hull)
    m.boxes('Doors', (0.08, 0.62, 1.65), [m.place((front - 1.6, AT[1] + s * 0.34, 1.4)) for s in (-1, 1)], p.teak, bevel=0.03, parent=hull)
    m.ports(p, 'Door port', [(front - 1.65, AT[1] + s * 0.34, 1.75) for s in (-1, 1)], 0.14, (-1, 0, 0), hull)
    kit.box('Door hood', (0.7, 1.9, 0.1), (front - 1.85, AT[1], 2.42), p.team, bevel=0.03, rot=(0, -6, 0), parent=hull)
    m.boxes('Hood brackets', (0.55, 0.06, 0.08), [m.place((front - 1.8, AT[1] + s * 0.8, 2.22), (0, 35, 0)) for s in (-1, 1)], p.brass, bevel=0.015, parent=hull)
    m.boxes('Steps', (0.36, 1.9, 0.13), [m.place((front - 1.78 - i * 0.3, AT[1], 0.5 - i * 0.1)) for i in range(2)], p.concrete, bevel=0.02, parent=hull)
    m.stairs(p, (-3.1, -4.75, 0.3), (0.1, -4.75, 3.6), 0.75, hull, count=14)

    # The small dome on its own drum, shut, with a survey mirror and mast behind.
    x, y = -3.55, 3.7
    kit.lathe('Small drum', [(0.28, 1.55), (0.5, 1.5), (0.55, 1.36), (1.9, 1.32), (1.96, 1.44), (2.1, 1.46), (2.14, 1.38)], p.shell, at=(x, y, 0), axis='Z', segments=64, parent=hull)
    kit.lathe('Small frieze', [(1.62, 1.33), (1.63, 1.375), (1.82, 1.37), (1.83, 1.32)], p.team, at=(x, y, 0), axis='Z', segments=64, parent=hull)
    small = kit.part('SmallDome', (x, y, 2.14), hull, kit.sway('Z', 35, 0.03))
    kit.lathe('Small shell', m.arc(1.34, 0, 88, 14), p.shell, axis='Z', segments=64, parent=small)
    m.sheet('Small shutter', [[(math.sqrt(1.38 ** 2 - w * w) * -math.cos(math.radians(e)), w, math.sqrt(1.38 ** 2 - w * w) * math.sin(math.radians(e))) for w in (-0.32, 0, 0.32)] for e in range(4, 100, 12)], p.team, thick=0.06, parent=small)
    for s in (-1, 1):
        m.pipe('Small rail', [(math.sqrt(1.38 ** 2 - 0.16) * -math.cos(math.radians(e)), s * 0.4, math.sqrt(1.38 ** 2 - 0.16) * math.sin(math.radians(e))) for e in range(4, 160, 12)], 0.035, p.brass, parent=small, smooth=False)
    m.ports(p, 'Small port', [(x + 1.35 * math.cos(math.radians(a)), y + 1.35 * math.sin(math.radians(a)), 1.15) for a in (180,)], 0.2, (-1, 0, 0), hull)
    m.ports(p, 'Side port', [(x, y - 1.35, 1.15)], 0.2, (0, -1, 0), hull)
    mast = (4.85, 4.7)
    kit.lattice('Mast', (*mast, 0.3), (*mast, 6.2), 0.8, 0.28, p.alloy, bays=8, thick=0.045, parent=hull)
    radar = m.radar(p, 'Radar', (*mast, 6.6), hull, wide=1.2, turns=0.25, post=0.42)
    dish = m.frame((mast[0] - 0.4, mast[1] - 0.1, 4.6), (0, -80, 25), hull)
    kit.lathe('Dish', [(0.0, 0.08), (0.05, 0.3), (0.2, 0.6), (0.23, 0.6), (0.09, 0.28), (0.06, 0.06)], p.shell, axis='Z', segments=40, parent=dish)
    m.pipe('Dish horn', [(0, 0, 0.05), (0, 0, 0.42)], 0.025, p.brass, parent=dish, smooth=False)
    kit.box('Instrument hut', (1.3, 1.5, 1.5), (4.7, -4.7, 1.05), p.shell, bevel=0.1, parent=hull)
    kit.box('Hut roof', (1.45, 1.65, 0.12), (4.7, -4.7, 1.84), p.team, bevel=0.04, parent=hull)
    m.vents(p, (4.7, -4.7, 1.92), 5, 0.8, hull, pitch=0.16)
    m.pipe('Hut main', [(4.1, -4.4, 0.9), (3.7, -4.0, 0.9), (3.4, -3.6, 1.0)], 0.12, p.brass, parent=hull)
    m.drum(p, (-4.75, 1.5, 0.82), 0.52, 0.6, hull, cable=p.rubber)
    m.lamppost(p, (-5.25, -1.9, 0.3), hull, tall=2.3, arm=(0.4, 0.2))
    m.lamppost(p, (-5.25, 0.75, 0.3), hull, tall=2.3, arm=(0.4, -0.2))
    return hull, dome, small, radar


if __name__ == '__main__':
    kit.preview(build, 'observatory', building=True)
