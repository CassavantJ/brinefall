"""Slipway, the Meridian Compact's factory.

A sloping launch hall open to the front, roofed with curved white shells on tall ribs. A tank's
hull lies on the ways inside, plated aft and still bare frames at the bow, under a travelling crane.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m

RIBS = (-3.7, -1.5, 0.75, 3.0, 5.2)


def arch(x, t, grow=0.0):
    """A point on the hall's cross-section: t runs from 0 at the right foot to 180 at the left."""
    a = math.radians(t)
    c = math.cos(a)
    return (x, -(4.75 + grow) * math.copysign(abs(c) ** 0.82, c), 0.3 + (6.5 + grow) * math.sin(a) ** 0.85)


def slope(x):
    return 0.42 + (x + 5.6) * 0.085


def build():
    p = m.paints()
    spark = kit.glow('Weld', 'd6ecff', 13)
    hull = kit.part('Hull')
    crane = kit.part('Crane', (-0.4, 0, 5.55), hull, kit.bob(1.5, 0.035, axis='X'))
    m.quay(p, 3, hull)

    # The ways: a sloping bed with sleepers, two rails and side walls.
    kit.prism('Ways', [(-5.62, 0.28), (-5.62, slope(-5.62)), (5.2, slope(5.2)), (5.2, 0.28)], 5.0, p.concrete, bevel=0.04, parent=hull)
    tilt = -math.degrees(math.atan(0.085))
    m.boxes('Sleepers', (0.24, 3.6, 0.09), [m.place((x, 0, slope(x) + 0.03), (0, tilt, 0)) for x in (-5.2 + i * 0.62 for i in range(17))], p.teak, bevel=0.02, parent=hull)
    for y in (-1.15, 1.15):
        m.rods('Rail', [((-5.55, y, slope(-5.55) + 0.12), (5.1, y, slope(5.1) + 0.12))], 0.06, p.alloy, hull)
    m.boxes('Slip lights', (0.18, 0.09, 0.06), [m.place((-5.3 + i * 0.9, s * 2.32, slope(-5.3 + i * 0.9) + 0.02), (0, tilt, 0)) for i in range(12) for s in (-1, 1)], p.beacon, bevel=0.012, parent=hull)
    m.boxes('Slip marks', (0.5, 0.2, 0.02), [m.place((-5.2 + i * 0.75, s * 2.05, slope(-5.2 + i * 0.75) + 0.01), (0, tilt, s * 40)) for i in range(4) for s in (-1, 1)], p.team, bevel=0, parent=hull)

    # Ribs, then shells between them: white wall, a strip of lit glass, a white or coloured roof, and
    # a skylight of slim bars left open along the ridge. The front bay is only the gantry.
    for i, x in enumerate(RIBS):
        big = 0.3 if i == 0 else 0.2
        kit.tube('Rib', [(*arch(x, t, 0.06), big * (1.25 - 0.45 * math.sin(math.radians(t)))) for t in range(0, 181, 12)], p.shell, around=16, steps=2, flat=1.25, parent=hull)
        for s in (-1, 1):
            kit.box('Rib shoe', (0.85, 0.75, 0.5), (x, s * 4.82, 0.5), p.alloy, bevel=0.08, parent=hull)
    kit.tube('Gantry flash', [(*arch(RIBS[0], t, 0.06), 0.33 * (1.25 - 0.45 * math.sin(math.radians(t)))) for t in range(60, 121, 12)], p.team, around=16, steps=2, flat=1.25, parent=hull)
    for k, (x0, x1) in enumerate(zip(RIBS[1:], RIBS[2:])):
        xs = [x0 + (x1 - x0) * u for u in (0, 0.25, 0.5, 0.75, 1)]
        for flip in (False, True):
            def band(a, b, n, lift):
                return [[arch(x, 180 - t if flip else t, lift + 0.16 * math.sin(math.pi * u / 4)) for u, x in enumerate(xs)] for t in (a + (b - a) * i / n for i in range(n + 1))]
            m.sheet('Hall wall', band(2, 15, 4, -0.05), p.shell, thick=0.12, parent=hull)
            m.sheet('Hall glass', band(15, 26, 4, -0.12), p.window if (k + flip) % 2 else p.glass, thick=0.05, parent=hull)
            m.sheet('Roof shell', band(26, 68, 9, 0.0), p.team if k == 1 else p.shell, thick=0.13, parent=hull)
            m.rods('Glass bars', [(arch(x0 + (x1 - x0) * u, 180 - t if flip else t, 0.02), arch(x0 + (x1 - x0) * u, 180 - t - 11 if flip else t + 11, 0.02)) for u in (0.2, 0.4, 0.6, 0.8) for t in (15,)], 0.035, p.alloy, hull)
    m.rods('Skylight bars', [(arch(x, 68), arch(x, 90)) for x in (RIBS[1] + 0.45 * i for i in range(1, 15))] + [(arch(x, 90), arch(x, 112)) for x in (RIBS[1] + 0.45 * i for i in range(1, 15))], 0.03, p.alloy, hull)
    m.rods('Purlins', [(arch(RIBS[0], t), arch(RIBS[-1], t)) for t in (68, 90, 112)], 0.07, p.alloy, hull)
    m.rods('Gantry braces', [(arch(RIBS[0], t), arch(RIBS[1], u)) for t, u in ((26, 40), (40, 26), (154, 140), (140, 154), (68, 90), (112, 90))], 0.045, p.alloy, hull)
    m.sheet('Back wall', [[(5.15, y * w, z) for y in (-1, -0.5, 0, 0.5, 1)] for z, w in ((0.3, 4.7), (2.2, 4.45), (4.0, 3.75), (5.5, 2.6), (6.5, 1.1))], p.shell, thick=0.14, parent=hull)

    # The boat: finished aft, frames and stringers forward, bow pointing down the ways.
    work = m.frame((-0.55, 0, slope(-0.55) + 0.28), (0, math.degrees(math.atan(0.085)), 180), hull)
    form = [(-3.0, 1.3, 0.3, 0.95), (-2.5, 1.5, 0.22, 1.12), (-0.9, 1.62, 0.18, 1.24), (0.9, 1.54, 0.18, 1.2), (2.2, 1.2, 0.22, 1.04), (3.1, 0.66, 0.34, 0.84), (3.6, 0.15, 0.48, 0.72)]
    full = kit.curve(form, 8)
    cut = next(i for i, s in enumerate(full) if s[0] > -0.35)
    kit.loft('New hull', full[:cut], p.shell, square=3.4, around=48, parent=work)
    kit.loft('New flash', [(x, w + 0.015, lo + (hi - lo) * 0.44, lo + (hi - lo) * 0.7) for x, w, lo, hi in full[4:cut]], p.team, square=5, around=40, parent=work)
    kit.lathe('Turret well', [(1.1, 0.8), (1.27, 0.8), (1.28, 0.7)], p.dark, at=(-1.1, 0, 0), axis='Z', segments=40, parent=work)
    for s in full[cut::3]:
        m.seam('Frame', full, s[0], p.brass, work, radius=0.045, reach=360)
    for dy, k in ((1, 0.5), (0.78, 0.94), (0.72, 0.07), (0, 0.0), (0.3, 1.0)):
        for s in ((-1, 1) if dy else (1,)):
            m.pipe('Stringer', [(x, s * w * dy, lo + (hi - lo) * k) for x, w, lo, hi in full[cut - 1::3]], 0.032, p.alloy, parent=work)
    for x in (-2.3, -0.7, 0.9, 2.4):
        for s in (-1, 1):
            kit.prism('Cradle block', [(x - 0.14, -0.22), (x - 0.14, 0.3), (x + 0.14, 0.3), (x + 0.14, -0.22)], 0.3, p.teak, y=s * 0.95, bevel=0.03, parent=work)
    # Two people at work, one welding.
    m.sailor(p, (-2.4, 1.72, slope(-2.4) + 0.5), hull, turn=-90, lean=10, reach=0.36)
    kit.box('Trestle', (0.6, 0.5, 0.5), (-2.4, 1.74, slope(-2.4) + 0.25), p.teak, bevel=0.04, parent=hull)
    kit.blob('Weld light', (0.1, 0.1, 0.1), (-2.4, 1.24, slope(-2.4) + 0.84), spark, lumps=0, detail=2, parent=hull)
    m.sailor(p, (0.6, -2.0, slope(0.6) + 1.0), hull, turn=95, reach=0.4, tone='54382a')
    # Scaffold down one side.
    m.boxes('Scaffold deck', (1.5, 0.55, 0.05), [m.place((x, -2.05, slope(x) + 0.96)) for x in (-0.2, 1.4, 3.0)], p.teak, bevel=0.01, parent=hull)
    m.rods('Scaffold', [((x, y, slope(x)), (x, y, slope(x) + 1.7)) for x in (-0.95, 0.6, 2.2, 3.75) for y in (-1.8, -2.3)] + [((-0.95, -2.3, slope(-0.95) + 1.6), (3.75, -2.3, slope(3.75) + 1.6))], 0.032, p.alloy, hull)

    # Travelling crane on rails under the ribs, carrying a turret shell.
    for s in (-1, 1):
        m.rods('Crane rail', [((RIBS[0], s * 2.75, 5.72), (RIBS[-1], s * 2.75, 5.72))], 0.09, p.dark, hull)
        kit.box('End truck', (0.95, 0.24, 0.26), (0, s * 2.75, 0.32), p.dark, bevel=0.05, parent=crane)
    kit.box('Bridge', (0.42, 5.6, 0.4), (0, 0, 0.2), p.team, bevel=0.06, parent=crane)
    m.boxes('Bridge plates', (0.46, 0.09, 0.44), [m.place((0, y, 0.2)) for y in (-2.2, -1.1, 0, 1.1, 2.2)], p.alloy, bevel=0.015, parent=crane)
    kit.box('Trolley', (0.72, 0.8, 0.34), (0, 0.15, -0.08), p.alloy, bevel=0.05, parent=crane)
    m.rods('Falls', [((sx * 0.12, 0.15 + sy * 0.12, -0.2), (sx * 0.08, 0.15 + sy * 0.08, -1.3)) for sx in (-1, 1) for sy in (-1, 1)] + [((0, 0.15, -1.55), (dx, 0.15 + dy, -2.1)) for dx, dy in ((0.55, 0), (-0.7, 0), (0, 0.5), (0, -0.5))], 0.018, p.dark, crane)
    kit.box('Hook block', (0.24, 0.26, 0.34), (0, 0.15, -1.42), p.team, bevel=0.05, parent=crane)
    kit.loft('Turret shell', kit.curve([(-1.05, 0.14, -2.5, -2.36), (-0.6, 0.56, -2.56, -2.18), (0.2, 0.7, -2.58, -2.06), (0.8, 0.4, -2.54, -2.2)], 5), p.shell, y=0.15, square=2.7, around=40, parent=crane)

    # Yard: cable drum, plate rack, crates, mast light, side office and a roof extractor.
    m.drum(p, (-4.75, 3.6, 1.0), 0.72, 0.9, hull, cable=p.brass)
    m.boxes('Plate rack', (1.3, 0.06, 0.95), [m.place((-4.7, -3.1 - i * 0.16, 0.8), (8, 0, 0)) for i in range(5)], p.alloy, bevel=0.01, parent=hull)
    m.boxes('Rack posts', (0.09, 1.0, 1.2), [m.place((x, -3.42, 0.62)) for x in (-5.3, -4.1)], p.team, bevel=0.02, parent=hull)
    m.boxes('Crates', (0.7, 0.6, 0.5), [m.place((-5.1, -4.8, 0.55), (0, 0, 12)), m.place((-4.3, -4.9, 0.55), (0, 0, -8)), m.place((-4.75, -4.85, 1.05), (0, 0, 30))], p.teak, bevel=0.03, parent=hull)
    m.lamppost(p, (-5.3, 2.85, 0.3), hull, tall=3.0, arm=(0.3, -0.5))
    m.lamppost(p, (-5.3, -2.75, 0.3), hull, tall=3.0, arm=(0.3, 0.5))
    fan = m.ducted_fan(p, 'Vent', (4.1, 0, 7.2), 0.62, hull, turns=1.6, axis='Z', long=0.8)
    kit.lathe('Vent base', [(6.4, 0.95), (6.75, 0.85), (6.95, 0.72)], p.shell, at=(4.1, 0, 0), axis='Z', segments=40, parent=hull)
    for x in RIBS[1:]:
        m.beacon(p, arch(x, 90, 0.2), hull, size=0.06)
    return hull, crane, fan


if __name__ == '__main__':
    kit.preview(build, 'slipway', building=True)
