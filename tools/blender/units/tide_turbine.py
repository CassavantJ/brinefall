"""Tide Turbine, the Meridian Compact's generator.

A tidal wheel lifted out of its race: nine broad blades turning slowly in a white crescent cradle
over a basin, with the generator behind it and drums of cable waiting on the quay.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m

MID = (0.35, 0, 3.85)


def rim(angle, r, x=0.0):
    a = math.radians(angle)
    return (MID[0] + x, r * math.cos(a), MID[2] + r * math.sin(a))


def build():
    p = m.paints()
    hull = kit.part('Hull')
    wheel = kit.part('Wheel', MID, hull, kit.spin('X', 0.07))
    m.quay(p, 2, hull)

    # Basin the wheel dips into, with a lip, water and an overflow.
    m.stack('Basin', [(0.28, 1.25, 3.1), (0.98, 1.16, 3.0), (1.06, 1.2, 3.05), (1.12, 1.16, 3.0), (1.12, 0.98, 2.82), (0.6, 0.94, 2.78)], p.shell, at=(MID[0], 0, 0), square=5, around=64, ring=True, parent=hull)
    m.stack('Basin water', [(0.6, 0.98, 2.82), (0.92, 0.99, 2.83)], p.water, at=(MID[0], 0, 0), square=5, around=64, parent=hull)
    m.boxes('Basin glow', (0.05, 0.5, 0.1), [m.place((MID[0] + s * 1.18, y, 0.78)) for s in (-1, 1) for y in (-2.0, -1.2, -0.4, 0.4, 1.2, 2.0)], p.brine, bevel=0.01, parent=hull)

    # The cradle: a crescent, thick below and drawn out to a horn each side.
    horns = [(*rim(a, 3.24 + 0.1 * abs(a + 90) / 118), 0.44 - 0.33 * (abs(a + 90) / 118) ** 1.7) for a in range(-208, 29, 13)]
    kit.tube('Cradle', horns, p.shell, around=28, steps=4, flat=1.5, parent=hull)
    for lo, hi in ((-206, -162), (-18, 26)):
        kit.tube('Horn flash', [(*rim(a, 3.24 + 0.1 * abs(a + 90) / 118), 0.455 - 0.33 * (abs(a + 90) / 118) ** 1.7) for a in range(lo, hi + 1, 11)], p.team, around=28, steps=4, flat=1.5, parent=hull)
    for a in (-206, 26):
        y, z = rim(a, 3.34)[1:]
        m.beacon(p, (MID[0], y, z + 0.1), hull, size=0.07)
    for side in (-1, 1):
        kit.prism('Cradle foot', [(-0.62, 0.3), (-0.5, 1.35), (1.2, 1.35), (1.32, 0.3)], 0.5, p.shell, y=side * 2.45, bevel=0.08, taper=0.08, parent=hull)
        kit.box('Foot plate', (2.5, 0.9, 0.12), (MID[0], side * 2.45, 0.36), p.alloy, bevel=0.03, parent=hull)
        kit.bolts('Foot bolts', [(MID[0] + x, side * 2.45 + y, 0.44) for x in (-1.12, -0.78, 0.78, 1.12) for y in (-0.34, 0.34)], p.dark, radius=0.06, height=0.06, parent=hull)

    # Bearing arms, front and back, that hold the hub.
    for x in (-0.86, 0.86):
        for a in (-90, 14, 166):
            r0, r1 = 0.4, 3.18
            kit.tube('Bearing arm', [(*rim(a, r0, x), 0.17), (*rim(a, (r0 + r1) / 2, x), 0.12), (*rim(a, r1, x * 0.55), 0.13)], p.shell, around=18, flat=1.5, parent=hull)
        kit.lathe('Bearing', [(-0.2, 0.36), (-0.16, 0.44), (0.16, 0.44), (0.2, 0.36)], p.alloy, at=(MID[0] + x, 0, MID[2]), segments=40, parent=hull)
        kit.lathe('Bearing band', [(-0.05, 0.43), (-0.04, 0.46), (0.04, 0.46), (0.05, 0.43)], p.team, at=(MID[0] + x, 0, MID[2]), segments=40, parent=hull)
    kit.lathe('Nose', [(-1.72, 0.03), (-1.68, 0.14), (-1.45, 0.29), (-1.05, 0.38)], p.team, at=MID, segments=40, parent=hull)

    # The wheel: hub, blades, and a studded outer band with coloured marks so it is seen to turn.
    kit.lathe('Hub', [(-0.62, 0.5), (-0.55, 0.64), (0.55, 0.64), (0.62, 0.5)], p.dark, segments=48, parent=wheel)
    m.rotor('Blades', 2.8, 0.62, 9, p.alloy, wheel, chord=0.33, pitch=52, twist=26, thick=0.05, sweep=0.1)
    kit.lathe('Band', [(-0.36, 2.76), (-0.36, 2.86), (0.36, 2.86), (0.36, 2.76)], p.shell, segments=96, parent=wheel, ring=True)
    for x in (-0.36, 0.36):
        kit.lathe('Band lip', [(x - 0.05, 2.74), (x - 0.05, 2.91), (x + 0.05, 2.91), (x + 0.05, 2.74)], p.alloy, segments=96, parent=wheel, ring=True)
    turned = [m.Matrix.Rotation(math.tau * i / 9, 4, 'X') for i in range(9)]
    m.boxes('Band marks', (0.62, 0.9, 0.07), [q @ m.place((0, 0, 2.85)) for q in turned], p.team, bevel=0.012, parent=wheel)
    m.boxes('Root clamps', (0.34, 0.5, 0.2), [q @ m.place((0, 0, 0.68), (0, 0, 40)) for q in turned], p.brass, bevel=0.04, parent=wheel)
    m.boxes('Hub studs', (0.06, 0.12, 0.12), [q @ m.place((x, 0, 0.5)) for q in turned for x in (-0.63, 0.63)], p.alloy, bevel=0.02, parent=wheel)

    # Generator behind, saddled on a pedestal and finned, with a gantry to reach it.
    kit.lathe('Nacelle', [(1.05, 0.42), (1.12, 0.7), (1.3, 0.8), (2.5, 0.8), (2.85, 0.66), (3.05, 0.34), (3.1, 0.1)], p.shell, at=MID, segments=48, parent=hull)
    kit.lathe('Nacelle band', [(1.42, 0.79), (1.44, 0.825), (1.72, 0.825), (1.74, 0.79)], p.team, at=MID, segments=48, parent=hull)
    for i in range(6):
        kit.lathe('Nacelle fin', [(1.86 + i * 0.11, 0.78), (1.87 + i * 0.11, 0.9), (1.9 + i * 0.11, 0.9), (1.91 + i * 0.11, 0.78)], p.alloy, at=MID, segments=48, parent=hull)
    kit.prism('Pedestal', [(1.7, 0.3), (1.95, 2.2), (2.0, 3.3), (2.75, 3.3), (2.95, 2.2), (3.45, 0.3)], 1.1, p.shell, bevel=0.1, taper=0.16, parent=hull)
    kit.box('Pedestal door', (0.05, 0.62, 1.2), (3.31, 0, 1.0), p.team, bevel=0.02, rot=(0, -14.5, 0), parent=hull)
    m.boxes('Gantry deck', (1.7, 0.7, 0.07), [m.place((2.35, 0.98, 3.2))], p.grip, bevel=0.015, parent=hull)
    m.rail(p, [(1.5, 1.32, 3.23), (3.2, 1.32, 3.23), (3.2, 0.64, 3.23)], hull, height=0.8, spacing=0.6, thick=0.025)
    m.rods('Gantry struts', [((x, 1.2, 3.18), (x, 0.48, 2.2)) for x in (1.8, 2.9)], 0.04, p.alloy, hull)
    m.ladder(p, (1.62, 1.42, 0.3), (1.62, 1.42, 4.0), hull, wide=0.36)

    # The quay in front: cable drums, a switch cabinet with insulators, and storage cells.
    m.drum(p, (-2.15, 2.05, 1.12), 0.86, 1.05, hull, cable=p.rubber)
    m.drum(p, (-2.3, 0.55, 0.92), 0.64, 0.8, hull, cable=p.brass)
    m.pipe('Drum lead', [(-2.15, 2.0, 1.8), (-1.5, 2.0, 1.6), (-1.05, 2.1, 0.8), (-0.9, 2.3, 0.4)], 0.06, p.rubber, parent=hull)
    kit.box('Cabinet', (0.8, 1.5, 1.35), (-2.3, -2.35, 0.98), p.shell, bevel=0.07, parent=hull)
    m.boxes('Cabinet doors', (0.03, 0.42, 1.05), [m.place((-2.71, -2.35 + y, 0.98)) for y in (-0.48, 0, 0.48)], p.team, bevel=0.01, parent=hull)
    m.boxes('Cabinet lamps', (0.03, 0.1, 0.05), [m.place((-2.73, -2.35 + y, 1.38)) for y in (-0.48, 0, 0.48)], p.beacon, bevel=0.005, parent=hull)
    for y in (-2.85, -2.35, -1.85):
        kit.lathe('Insulator', [(0, 0.1)] + [q for i in range(4) for q in ((0.04 + i * 0.1, 0.13), (0.09 + i * 0.1, 0.07))] + [(0.5, 0.05), (0.56, 0.05)], p.brass, at=(-2.3, y, 1.65), axis='Z', segments=20, parent=hull)
        m.pipe('Bus', [(-2.3, y, 2.2), (-1.4, y * 0.8, 2.55), (0.6, y * 0.55 - 0.3, 2.2), (2.0, -0.5, 2.7)], 0.03, p.dark, parent=hull)
    for i, y in enumerate((-3.0, -2.2)):
        at = (2.55, y, 0.3)
        kit.lathe('Cell', [(0, 0.3), (0.06, 0.34), (1.3, 0.34), (1.4, 0.24), (1.5, 0.12)], p.alloy, at=at, axis='Z', segments=32, parent=hull)
        for z in (0.35, 0.75):
            kit.lathe('Cell glow', [(z, 0.34), (z + 0.01, 0.355), (z + 0.12, 0.355), (z + 0.13, 0.34)], p.brine, at=at, axis='Z', segments=32, parent=hull)
    m.pipe('Cell pipe', [(2.55, -3.0, 1.8), (2.55, -2.6, 2.05), (2.55, -2.2, 1.8)], 0.05, p.brass, parent=hull)
    m.lamppost(p, (-3.2, -0.75, 0.3), hull, arm=(0.4, 0.3))
    m.lamppost(p, (3.2, 2.9, 0.3), hull, arm=(-0.4, -0.3))
    m.boxes('Quay marks', (0.6, 0.14, 0.012), [m.place((-3.3, y, 0.305), (0, 0, 30)) for y in (-0.1, 0.3, 0.7, 1.1, 1.5, 1.9, 2.3)], p.team, bevel=0, parent=hull)
    return hull, wheel


if __name__ == '__main__':
    kit.preview(build, 'tide_turbine', building=True)
