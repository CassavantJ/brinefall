"""Chart House, the Meridian Compact's place of learning.

A round glass chart room under a segmented white and coloured roof, and turning above it a brass
astrolabe as wide as the room: ring within ring round a lit globe.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m

AT = (0.9, 0.0)


def hoop(name, r, wide, thick, axis, material, parent, segments=96):
    """A flat band of a ring: wide along its axis, thick outward."""
    kit.lathe(name, [(-wide / 2, r - thick / 2), (-wide / 2, r + thick / 2), (wide / 2, r + thick / 2), (wide / 2, r - thick / 2)], material, axis=axis, segments=segments, parent=parent, ring=True)


def build():
    p = m.paints()
    hull = kit.part('Hull')
    m.quay(p, 3, hull)
    at = (*AT, 0)
    centre = Matrix.Translation(at)

    # Round steps, the glass drum with its mullions, lit from the chart tables inside.
    kit.lathe('Steps', [(0.28, 4.72), (0.46, 4.7), (0.47, 4.42), (0.64, 4.4), (0.65, 4.12), (0.82, 4.1)], p.concrete, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Plinth', [(0.8, 3.72), (1.3, 3.7), (1.36, 3.6)], p.shell, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Glass wall', [(1.3, 3.5), (4.3, 3.5)], p.glass, at=at, axis='Z', segments=96, parent=hull)
    spots = m.ring(24, 3.52, 2.05, start=7.5)
    m.boxes('Table light', (0.03, 0.72, 0.62), [centre @ q for i, q in enumerate(spots) if i % 4 != 1], p.window, bevel=0.02, parent=hull)
    m.boxes('High light', (0.03, 0.72, 0.2), [centre @ Matrix.Translation((0, 0, 1.75)) @ q for i, q in enumerate(spots) if i % 3], p.brine, bevel=0.02, parent=hull)
    m.boxes('Mullions', (0.2, 0.09, 3.05), [centre @ q for q in m.ring(24, 3.58, 2.8)], p.shell, bevel=0.02, parent=hull)
    for z in (1.55, 2.55, 3.55):
        kit.lathe('Transom', [(z - 0.035, 3.48), (z - 0.035, 3.6), (z + 0.035, 3.6), (z + 0.035, 3.48)], p.brass, at=at, axis='Z', segments=96, parent=hull, ring=True)

    # Roof: a broad brim, then twelve petals, every other one coloured, up to a brass collar.
    kit.lathe('Brim', [(4.16, 3.5), (4.26, 4.15), (4.36, 4.28), (4.5, 4.28), (4.56, 4.16), (4.6, 3.9)], p.shell, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Brim light', [(4.2, 3.86), (4.215, 3.86), (4.235, 3.98), (4.22, 3.98)], p.lamp, at=at, axis='Z', segments=96, parent=hull, ring=True)
    curve = [(3.98, 4.56), (3.4, 4.78), (2.6, 5.12), (1.8, 5.42), (1.0, 5.6)]
    for i in range(12):
        a0 = 30 * i
        rows = [[(AT[0] + r * math.cos(math.radians(a0 + 28.6 * u + 0.7)), r * math.sin(math.radians(a0 + 28.6 * u + 0.7)), z + 0.07 * math.sin(math.pi * u)) for u in (0, 0.25, 0.5, 0.75, 1)] for r, z in kit.curve(curve, 3)]
        m.sheet('Roof petal', rows, p.team if i % 2 else p.shell, thick=0.09, parent=hull)
        a = math.radians(a0)
        m.pipe('Roof rib', [(AT[0] + r * math.cos(a), r * math.sin(a), z + 0.06) for r, z in kit.curve(curve, 2)], 0.045, p.brass, parent=hull, smooth=False)
    kit.lathe('Collar', [(5.35, 1.15), (5.66, 1.12), (5.72, 1.0), (5.74, 0.7), (6.0, 0.52), (6.1, 0.52)], p.shell, at=at, axis='Z', segments=56, parent=hull)
    kit.lathe('Collar band', [(5.5, 1.13), (5.51, 1.17), (5.6, 1.165), (5.61, 1.12)], p.brass, at=at, axis='Z', segments=56, parent=hull)

    # Astrolabe. The horizon ring stays still on four brackets; three rings turn inside it.
    mid = (AT[0], AT[1], 8.05)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        c, s = math.cos(r), math.sin(r)
        kit.tube('Bracket', [(AT[0] + 0.45 * c, 0.45 * s, 5.9, 0.12), (AT[0] + 1.7 * c, 1.7 * s, 6.15, 0.1), (AT[0] + 2.4 * c, 2.4 * s, 7.0, 0.085), (AT[0] + 2.52 * c, 2.52 * s, 7.98, 0.08)], p.shell, around=16, parent=hull)
        kit.blob('Bracket ball', (0.26, 0.26, 0.26), (AT[0] + 2.52 * c, 2.52 * s, 8.05), p.brass, lumps=0, detail=3, parent=hull)
    horizon = m.frame(mid, (0, 0, 0), hull)
    hoop('Horizon', 2.52, 0.09, 0.3, 'Z', p.shell, horizon)
    m.boxes('Horizon ticks', (0.2, 0.03, 0.02), m.ring(60, 2.52, 0.052), p.brass, bevel=0, parent=horizon)
    m.boxes('Quarter ticks', (0.26, 0.12, 0.03), m.ring(4, 2.52, 0.055), p.team, bevel=0, parent=horizon)
    outer = kit.part('OuterRing', mid, hull, kit.spin('Z', 0.035))
    hoop('Meridian', 2.24, 0.2, 0.09, 'Y', p.brass, outer)
    m.boxes('Meridian ticks', (0.035, 0.22, 0.03), [Matrix.Rotation(math.tau * i / 36, 4, 'Y') @ m.place((0, 0, 2.29)) for i in range(36)], p.shell, bevel=0, parent=outer)
    for s in (-1, 1):
        kit.lathe('Pole pin', [(0, 0.09), (0.22, 0.07), (0.34, 0.02)], p.brass, at=(0, 0, s * 2.26), axis='Z', segments=20, parent=outer).rotation_euler.x = 0 if s > 0 else math.pi
    middle = kit.part('MiddleRing', (0, 0, 0), outer, kit.spin('X', 0.06))
    hoop('Ecliptic', 1.86, 0.26, 0.07, 'Z', p.shell, middle)
    hoop('Ecliptic stripe', 1.862, 0.1, 0.085, 'Z', p.team, middle)
    m.rods('Ecliptic pins', [((s * 1.86, 0, 0), (s * 2.2, 0, 0)) for s in (-1, 1)], 0.05, p.brass, middle)
    m.boxes('Ecliptic stars', (0.05, 0.1, 0.1), m.ring(12, 1.905, 0.0, start=15), p.beacon, bevel=0.02, parent=middle)
    inner = kit.part('InnerRing', (0, 0, 0), middle, kit.spin('Y', 0.09))
    hoop('Inner ring', 1.46, 0.13, 0.08, 'X', p.brass, inner)
    m.rods('Inner pins', [((0, s * 1.46, 0), (0, s * 1.84, 0)) for s in (-1, 1)], 0.045, p.brass, inner)
    m.rods('Axis', [((0, 0, -1.44), (0, 0, 1.44))], 0.045, p.brass, inner)
    kit.blob('Globe', (1.25, 1.25, 1.25), (0, 0, 0), kit.glow('Globe', '3fd0c0', 1.6), lumps=0, detail=4, parent=inner)
    for axis in 'XYZ':
        hoop('Globe band', 0.635, 0.05, 0.05, axis, p.brass, inner, segments=48)
    kit.blob('Moon', (0.34, 0.34, 0.34), (0, 1.02, 0.62), p.shell, lumps=0, detail=3, parent=inner)

    # Porch at the front with a curved canopy, doors and a carpet of lit steps.
    front = AT[0] - 3.72
    kit.box('Porch', (1.1, 2.2, 2.45), (front - 0.1, 0, 2.0), p.shell, bevel=0.14, parent=hull)
    m.boxes('Doors', (0.07, 0.72, 1.7), [m.place((front - 0.66, s * 0.39, 1.68)) for s in (-1, 1)], p.team, bevel=0.03, parent=hull)
    m.boxes('Door lights', (0.09, 0.34, 0.75), [m.place((front - 0.67, s * 0.39, 1.98)) for s in (-1, 1)], p.window, bevel=0.03, parent=hull)
    m.boxes('Door pulls', (0.06, 0.045, 0.5), [m.place((front - 0.72, s * 0.1, 1.6)) for s in (-1, 1)], p.brass, bevel=0.015, parent=hull)
    m.sheet('Canopy', [[(front - 0.4 - 1.25 * v, y, 3.12 + 0.42 * math.cos(y * 1.05) + 0.12 * v) for y in (-1.5, -1.1, -0.7, -0.35, 0, 0.35, 0.7, 1.1, 1.5)] for v in (0, 0.5, 1)], p.team, thick=0.08, parent=hull)
    m.rods('Canopy posts', [((front - 1.5, s * 1.4, 0.4), (front - 1.55, s * 1.4, 3.28)) for s in (-1, 1)], 0.06, p.brass, hull)
    m.boxes('Porch steps', (0.42, 2.3, 0.17), [m.place((front - 0.85 - i * 0.36, 0, 0.74 - i * 0.17)) for i in range(3)], p.concrete, bevel=0.025, parent=hull)

    # A compass rose laid in the quay before the door, points in brass and colour.
    rose = Matrix.Translation((-4.35, -3.1, 0.31))
    kit.lathe('Rose bed', [(0, 1.15), (0.02, 1.15)], p.shell, at=(-4.35, -3.1, 0.3), axis='Z', segments=64, parent=hull)
    for count, r, wide, paint, start, lift in ((4, 0.86, 0.3, p.brass, 45, 0.012), (4, 1.12, 0.34, p.team, 0, 0.022)):
        for i in range(count):
            a = math.radians(start + 90 * i)
            tip, half = (r * math.cos(a), r * math.sin(a)), wide / 2
            q = [rose @ m.Vector(v) for v in ((-half * math.sin(a), half * math.cos(a), lift), (0, 0, lift), (half * math.sin(a), -half * math.cos(a), lift))]
            t = rose @ m.Vector((*tip, lift))
            m.sheet('Rose point', [q, [t, t + m.Vector((1e-3, 0, 0)), t + m.Vector((2e-3, 0, 0))]], paint, thick=0.02, parent=hull)

    # Annexe for the plotters behind, a tide gauge, and wind cups on a post.
    m.stack('Annexe', [(0.3, 1.35, 1.25), (2.5, 1.3, 1.2), (2.62, 1.42, 1.32), (2.74, 1.4, 1.3)], p.shell, at=(4.1, 4.1, 0), square=6, parent=hull)
    m.stack('Annexe roof', [(2.7, 1.25, 1.15), (2.8, 1.25, 1.15)], p.grip, at=(4.1, 4.1, 0), square=6, parent=hull)
    m.vents(p, (4.1, 4.4, 2.82), 6, 0.6, hull, pitch=0.15)
    m.hatch(p, (4.1, 3.5, 2.81), (0.6, 0.6), hull)
    m.boxes('Annexe windows', (0.08, 0.5, 0.75), [m.place((2.77, 4.1 + y, 1.6)) for y in (-0.55, 0.55)], p.window, bevel=0.03, parent=hull)
    gx, gy = -4.7, 3.7
    kit.lathe('Gauge foot', [(0.3, 0.5), (0.5, 0.48), (0.62, 0.34)], p.brass, at=(gx, gy, 0), axis='Z', segments=36, parent=hull)
    kit.lathe('Gauge brine', [(0.6, 0.22), (1.75, 0.22)], kit.glow('Gauge brine', '0fae9c', 1.3), at=(gx, gy, 0), axis='Z', segments=28, parent=hull)
    kit.lathe('Gauge glass', [(1.75, 0.22), (2.7, 0.22)], p.glass, at=(gx, gy, 0), axis='Z', segments=28, parent=hull)
    kit.lathe('Gauge cap', [(2.68, 0.3), (2.78, 0.32), (2.95, 0.16), (3.1, 0.04)], p.team, at=(gx, gy, 0), axis='Z', segments=28, parent=hull)
    m.rods('Gauge cage', [((gx + 0.27 * math.cos(a), gy + 0.27 * math.sin(a), 0.6), (gx + 0.27 * math.cos(a), gy + 0.27 * math.sin(a), 2.7)) for a in (math.tau * i / 6 for i in range(6))], 0.028, p.brass, hull)
    m.pipe('Cup post', [(4.9, -4.8, 0.3), (4.9, -4.8, 3.3)], 0.05, p.shell, parent=hull, smooth=False)
    cups = kit.part('WindCups', (4.9, -4.8, 3.35), hull, kit.spin('Z', 0.5))
    for i in range(4):
        a = math.tau * i / 4
        m.pipe('Cup arm', [(0, 0, 0), (0.5 * math.cos(a), 0.5 * math.sin(a), 0)], 0.018, p.alloy, parent=cups, smooth=False)
        kit.blob('Cup', (0.2, 0.2, 0.2), (0.55 * math.cos(a), 0.55 * math.sin(a), 0), p.team if i == 0 else p.brass, lumps=0, detail=2, parent=cups)
    kit.prism('Chart case', [(3.6, 0.3), (3.6, 1.1), (4.3, 1.4), (4.3, 0.3)], 1.5, p.teak, y=-4.1, bevel=0.05, parent=hull)
    kit.box('Chart glass', (0.72, 1.3, 0.03), (3.95, -4.1, 1.27), p.glass, bevel=0.01, rot=(0, -23, 0), parent=hull)
    for y in (-1.75, 1.75):
        m.lamppost(p, (-5.2, y, 0.3), hull, tall=2.3, arm=(0.4, 0))
    return hull, outer, middle, inner, cups


if __name__ == '__main__':
    kit.preview(build, 'chart_house', building=True)
