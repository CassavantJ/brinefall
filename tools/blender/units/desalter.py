"""Desalter, the Meridian Compact's refinery.

Three tall glass columns of glowing brine, each boiled down further than the last. Dredgers come up
the apron at the front and are emptied by a swinging suction arm; a brass coil carries off the heat.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m

COLUMNS = [((2.9, -3.1), 1.3, 7.4, 0.8), ((3.3, 0.35), 1.45, 9.2, 0.62), ((2.7, 3.7), 1.2, 6.2, 0.42)]


def column(p, brine, hull, i, at, r, tall, full):
    """A glass column: white foot, a lit part up to the brine's level, dark glass above, cage and cap."""
    x, y = at
    foot = 1.15
    level = foot + (tall - foot - 0.6) * full
    kit.lathe('Column foot', [(0.28, r + 0.42), (0.55, r + 0.4), (0.7, r + 0.24), (0.98, r + 0.2), (foot, r + 0.12), (foot + 0.06, r)], p.shell, at=(x, y, 0), axis='Z', segments=56, parent=hull)
    kit.lathe('Foot band', [(0.72, r + 0.24), (0.73, r + 0.265), (0.95, r + 0.235), (0.96, r + 0.21)], p.team, at=(x, y, 0), axis='Z', segments=56, parent=hull)
    for k, paint in enumerate(brine):
        lo, hi = (foot + (level - foot) * q for q in ((0, 0.42, 0.78, 1)[k], (0, 0.42, 0.78, 1)[k + 1]))
        kit.lathe('Brine', [(lo, r - 0.04), (hi, r - 0.04)], paint, at=(x, y, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Brine line', [(level - 0.02, r - 0.03), (level + 0.05, r - 0.03)], p.beacon, at=(x, y, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Column glass', [(level, r - 0.04), (tall - 0.4, r - 0.04)], p.glass, at=(x, y, 0), axis='Z', segments=48, parent=hull)
    m.boxes('Cage', (0.09, 0.13, tall - foot - 0.3), [m.Matrix.Translation((x, y, 0)) @ q for q in m.ring(12, r, (tall + foot - 0.4) / 2)], p.shell, bevel=0.02, parent=hull)
    hoops = max(3, round((tall - foot) / 1.15))
    for k in range(1, hoops):
        z = foot + (tall - 0.4 - foot) * k / hoops
        kit.lathe('Hoop', [(z - 0.05, r - 0.05), (z - 0.05, r + 0.08), (z + 0.05, r + 0.08), (z + 0.05, r - 0.05)], p.alloy, at=(x, y, 0), axis='Z', segments=36, parent=hull, ring=True)
    kit.lathe('Cap', [(tall - 0.45, r), (tall - 0.42, r + 0.16), (tall - 0.16, r + 0.18), (tall - 0.12, r + 0.1), (tall + 0.18, r * 0.72), (tall + 0.32, r * 0.36), (tall + 0.36, 0.2)], p.shell, at=(x, y, 0), axis='Z', segments=56, parent=hull)
    kit.lathe('Cap band', [(tall - 0.4, r + 0.165), (tall - 0.39, r + 0.19), (tall - 0.2, r + 0.2), (tall - 0.19, r + 0.17)], p.team, at=(x, y, 0), axis='Z', segments=56, parent=hull)
    # A slow stirring motor on top, with paddles that show it turning.
    stir = kit.part(f'Stirrer{i}', (x, y, tall + 0.36), hull, kit.spin('Z', (0.25, -0.18, 0.32)[i]))
    kit.lathe('Motor', [(0, 0.24), (0.04, 0.28), (0.34, 0.28), (0.4, 0.18), (0.46, 0.06)], p.dark, axis='Z', segments=28, parent=stir)
    m.boxes('Governor arms', (r * 0.95, 0.07, 0.05), [m.Matrix.Rotation(math.tau * k / 3, 4, 'Z') @ m.place((r * 0.5, 0, 0.3)) for k in range(3)], p.alloy, bevel=0.015, parent=stir)
    for k in range(3):
        a = math.tau * k / 3
        kit.blob('Governor', (0.26, 0.26, 0.26), (r * 0.98 * math.cos(a), r * 0.98 * math.sin(a), 0.3), p.team if k == 0 else p.brass, lumps=0, detail=2, parent=stir)
    m.beacon(p, (x - r * 0.5, y + r * 0.5, tall + 0.12), hull, size=0.06)
    return stir


def build():
    p = m.paints()
    # Heaviest and darkest at the bottom, where the salt gathers.
    brine = [kit.glow('Deep brine', '067a70', 0.7), kit.glow('Mid brine', '0a9c8c', 1.0), kit.glow('Top brine', '1fc4ae', 1.5)]
    hull = kit.part('Hull')
    m.quay(p, 3, hull)
    stirs = [column(p, brine, hull, i, *c) for i, c in enumerate(COLUMNS)]
    arm = kit.part('Arm', (-1.55, 2.85, 3.55), hull, kit.sway('Z', 16, 0.06))

    # Big mains between the columns, and the walkway linking their shoulders.
    for (a, ra, ta, _), (b, rb, tb, _) in zip(COLUMNS, COLUMNS[1:]):
        for z, thick in ((1.75, 0.2), (2.3, 0.12)):
            m.pipe('Main', [(a[0] - 0.3, a[1] + ra, z), (a[0] - 0.7, (a[1] + b[1]) / 2, z), (b[0] - 0.3, b[1] - rb, z)], thick, p.shell if thick > 0.15 else p.brass, parent=hull)
        z = 4.4
        p0, p1 = (a[0] - ra - 0.42, a[1], z), (b[0] - rb - 0.42, b[1], z)
        turn = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
        long = math.dist(p0, p1)
        kit.box('Walkway', (long + 0.3, 0.75, 0.09), [(u + v) / 2 for u, v in zip(p0, p1)], p.grip, bevel=0.02, rot=(0, 0, turn), parent=hull)
        m.rail(p, [(p0[0] - 0.36, p0[1], z + 0.04), (p1[0] - 0.36, p1[1], z + 0.04)], hull, height=0.85, spacing=0.7, thick=0.028)
        m.rods('Walkway stays', [((p0[0] + 0.1, p0[1], z - 0.04), (p0[0] + 0.42, p0[1], z - 0.8)), ((p1[0] + 0.1, p1[1], z - 0.04), (p1[0] + 0.42, p1[1], z - 0.8))], 0.05, p.alloy, hull)
    m.ladder(p, (1.05, -3.75, 0.3), (1.05, -3.75, 5.2), hull, wide=0.42)

    # Cooling coils: one wound up the shortest column, one lying in a trough.
    m.coil('Riser coil', (2.7, 3.7, 1.35), 1.42, 1.9, 5, 0.085, p.brass, hull)
    m.stack('Trough', [(0.28, 2.0, 0.78), (0.95, 2.06, 0.84), (1.0, 1.96, 0.74), (0.5, 1.92, 0.7)], p.shell, at=(-0.15, -4.35, 0), square=6, ring=True, parent=hull)
    m.stack('Trough water', [(0.5, 1.94, 0.72), (0.8, 1.95, 0.73)], p.water, at=(-0.15, -4.35, 0), square=6, parent=hull)
    m.coil('Trough coil', (-1.85, -4.35, 1.0), 0.52, 3.4, 9, 0.075, p.brass, hull, axis='X')
    m.pipe('Coil feed', [(1.5, -4.35, 1.45), (1.95, -4.35, 1.7), (2.2, -4.1, 1.6), (2.4, -3.9, 1.3)], 0.1, p.brass, parent=hull)

    # Apron: a coloured dock with guide lights, kerbs, and a grated hopper at its head.
    kit.box('Apron', (4.5, 4.6, 0.08), (-3.3, 0, 0.33), p.grip, bevel=0.02, parent=hull)
    m.boxes('Chevrons', (0.26, 1.35, 0.02), [m.place((-5.0 + i * 0.85, s * 0.62, 0.38), (0, 0, s * 38)) for i in range(4) for s in (-1, 1)], p.team, bevel=0, parent=hull)
    for s in (-1, 1):
        kit.prism('Kerb', [(-5.45, 0.3), (-5.3, 0.6), (-1.0, 0.72), (-0.9, 0.3)], 0.3, p.shell, y=s * 2.4, bevel=0.05, parent=hull)
        m.boxes('Kerb lights', (0.16, 0.07, 0.07), [m.place((-5.0 + i * 0.75, s * 2.23, 0.55)) for i in range(6)], p.beacon, bevel=0.012, parent=hull)
        kit.box('Bumper', (0.3, 0.9, 0.55), (-1.05, s * 1.5, 0.62), p.rubber, bevel=0.1, parent=hull)
    m.stack('Hopper', [(0.3, 0.8, 1.85), (1.25, 1.0, 2.1), (1.34, 1.02, 2.12), (1.34, 0.9, 2.0), (0.7, 0.7, 1.75)], p.shell, at=(0.1, 0, 0), square=6, around=56, ring=True, parent=hull)
    m.stack('Hopper band', [(1.0, 0.96, 2.05), (1.01, 0.985, 2.075), (1.2, 1.015, 2.11), (1.21, 0.99, 2.08)], p.team, at=(0.1, 0, 0), square=6, around=56, ring=True, parent=hull)
    m.crystals('Crystal', (-0.62, -1.7, 1.12), (0.82, 1.7, 1.12), 95, p, hull, size=(0.24, 0.56), heap=0.3)
    m.boxes('Grate', (1.8, 0.05, 0.09), [m.place((0.1, -1.6 + i * 0.4, 1.36)) for i in range(9)], p.alloy, bevel=0.01, parent=hull)
    m.pipe('Screw', [(0.7, 0.2, 0.9), (1.4, 0.3, 1.4), (1.95, 0.35, 1.85)], 0.32, p.alloy, parent=hull, smooth=False)

    # The unloading arm on its post, reaching over the dock.
    kit.lathe('Arm post', [(0.3, 0.55), (0.5, 0.52), (0.7, 0.34), (3.0, 0.28), (3.2, 0.42), (3.5, 0.42)], p.shell, at=(-1.55, 2.85, 0), axis='Z', segments=36, parent=hull)
    kit.lathe('Arm head', [(0, 0.45), (0.08, 0.5), (0.42, 0.5), (0.5, 0.36), (0.6, 0.12)], p.team, axis='Z', segments=36, parent=arm)
    kit.tube('Arm', [(-0.2, 0.5, 0.35, 0.2), (-0.5, -0.4, 0.75, 0.19), (-1.3, -1.7, 1.0, 0.16), (-1.9, -2.6, 0.75, 0.14)], p.shell, around=22, parent=arm)
    kit.box('Counterweight', (0.7, 0.5, 0.5), (0.2, 0.95, 0.28), p.dark, bevel=0.08, rot=(0, 0, 25), parent=arm)
    m.hose('Arm hose', [(-0.15, 0.1, 0.62), (-0.55, -0.6, 1.12), (-1.35, -1.75, 1.32), (-1.95, -2.7, 1.0), (-2.0, -2.8, 0.2), (-2.0, -2.8, -0.65)], 0.13, p.rubber, p.dark, arm, spacing=0.19)
    kit.lathe('Nozzle', [(-1.2, 0.34), (-1.18, 0.38), (-0.95, 0.22), (-0.6, 0.18), (-0.55, 0.22), (-0.45, 0.22)], p.alloy, at=(-2.0, -2.8, 0), axis='Z', segments=28, parent=arm)
    m.pipe('Arm lamp stay', [(-1.4, -1.9, 0.88), (-1.4, -1.9, 0.68)], 0.03, p.dark, parent=arm, smooth=False)
    kit.box('Arm lamp', (0.2, 0.3, 0.07), (-1.4, -1.9, 0.63), p.lamp, bevel=0.02, parent=arm)

    # Control cabin up on a stalk, pumps, and small stores.
    kit.lathe('Cabin stalk', [(0.3, 0.6), (0.5, 0.45), (1.9, 0.36), (2.1, 0.7)], p.shell, at=(-3.3, -4.1, 0), axis='Z', segments=36, parent=hull)
    kit.box('Cabin deck', (2.7, 2.2, 0.12), (-3.3, -4.1, 2.12), p.teak, bevel=0.03, parent=hull)
    m.cab(p, (-3.3, -4.05, 2.18), (1.9, 1.6), hull, z=1.55, square=3.4, lean=0.02)
    m.rail(p, [(-2.0, -5.1, 2.18), (-4.55, -5.1, 2.18), (-4.55, -3.1, 2.18), (-3.2, -3.1, 2.18)], hull, height=0.7, spacing=0.65, thick=0.024)
    m.stairs(p, (-0.95, -3.35, 0.3), (-2.1, -3.35, 2.18), 0.6, hull, count=8)
    pumps = kit.part('Pumps', (0.2, 4.55, 1.35), hull, kit.bob(0.13, 0.7))
    for x in (-0.5, 0.5):
        kit.box('Pump block', (0.7, 0.9, 0.75), (0.2 + x, 4.55, 0.66), p.shell, bevel=0.08, parent=hull)
        kit.lathe('Pump barrel', [(1.0, 0.24), (1.3, 0.24), (1.34, 0.16)], p.alloy, at=(0.2 + x, 4.55, 0), axis='Z', segments=24, parent=hull)
        kit.lathe('Pump rod', [(-0.4, 0.07), (0.42, 0.07)], p.brass, at=(x, 0, 0), axis='Z', segments=16, parent=pumps)
    kit.box('Pump beam', (1.5, 0.26, 0.16), (0, 0, 0.45), p.team, bevel=0.04, parent=pumps)
    for i, x in enumerate((-4.7, -3.9, -3.1)):
        kit.lathe('Brine tank', [(0.3, 0.34), (0.36, 0.38), (1.2, 0.38), (1.36, 0.22), (1.42, 0.1)], p.alloy if i != 1 else p.team, at=(x, 4.6, 0), axis='Z', segments=28, parent=hull)
    m.pipe('Tank line', [(-4.7, 4.6, 1.4), (-3.9, 4.6, 1.62), (-3.1, 4.6, 1.4), (-1.6, 4.6, 1.0), (-0.6, 4.55, 0.8)], 0.06, p.brass, parent=hull)
    m.lamppost(p, (-5.2, 3.0, 0.3), hull, tall=2.6)
    m.lamppost(p, (-5.2, -2.85, 0.3), hull, tall=2.6)
    return hull, *stirs, arm, pumps


if __name__ == '__main__':
    kit.preview(build, 'desalter', building=True)
