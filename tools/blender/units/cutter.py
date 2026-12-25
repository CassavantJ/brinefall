"""Cutter, the Meridian Compact's hover tank.

Built by people who used to race yachts: one moulded shell with a raked bow, floating on a soft
skirt, two ducted fans astern and a low glasshouse turret with a long thin gun.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
import bpy
from mathutils import Matrix

import kit


def build():
    shell = kit.painted('Gelcoat', 'c9cdc8', bare='8f938f', rough=0.28, wear=0.12, dust_amount=0.3, dust_soft=0.3)
    team = kit.painted('Team paint', '0f6f70', bare='c2c6c2', rough=0.28, wear=0.16, dust_amount=0.2, team=True, dust_soft=0.3)
    alloy = kit.painted('Brushed alloy', '8d9294', bare='c4c8c8', rough=0.34, wear=0.4, dust_amount=0.2, metal_paint=0.9)
    rubber = kit.painted('Skirt', '1d2021', bare='2c2f30', rough=0.78, wear=0.1, dust_amount=0.55, dust_soft=0.35)
    dark = kit.painted('Fittings', '2a2f33', bare='6f7679', rough=0.45, wear=0.4, dust_amount=0.3)
    glass = kit.painted('Glass', '071417', bare='0b1b1f', rough=0.05, wear=0.0, dust_amount=0.12)
    lamp = kit.glow('Lamp', 'd8f4ff', 9)
    beacon = kit.glow('Beacon', '2fe0d0', 12)

    hull = kit.part('Hull')
    turret = kit.part('Turret', (0.05, 0, 1.52), move=kit.aim())
    gun = kit.part('Gun', (0.95, 0, 0.3), turret, kit.recoil(0.35))
    fans = [kit.part(f'Fan{i}', (-3.02, side * 0.98, 1.92), hull, kit.spin('X', side * 7)) for i, side in enumerate((-1, 1))]

    # Shell, deck and the coloured flash along each side.
    form = [(-3.35, 1.42, 0.62, 1.22), (-2.9, 1.62, 0.55, 1.38), (-1.2, 1.74, 0.52, 1.5), (0.8, 1.66, 0.52, 1.46), (2.2, 1.3, 0.56, 1.28), (3.2, 0.72, 0.68, 1.06), (3.72, 0.16, 0.82, 0.94)]
    kit.loft('Shell', kit.curve(form, 7), shell, square=3.4, around=56, parent=hull)
    kit.loft('Flash', kit.curve([(x, w + 0.018, lo + (hi - lo) * 0.44, lo + (hi - lo) * 0.7) for x, w, lo, hi in form[1:6]], 7), team, square=5, around=40, parent=hull)
    kit.loft('Fore deck', kit.curve([(0.95, 0.85, 1.3, 1.485), (1.9, 0.72, 1.2, 1.4), (2.9, 0.36, 1.0, 1.2)], 6), team, square=4, parent=hull)
    kit.loft('Keel fairing', kit.curve([(-1.6, 0.5, 1.4, 1.66), (-2.4, 0.62, 1.3, 1.78), (-3.2, 0.46, 1.1, 1.6)], 6), shell, square=2.8, parent=hull)

    skirt(form, rubber, hull)
    for side in (-1, 1):
        y = side * 0.98
        # Ducted fans, with a spinner, blades and a guard.
        duct = [(-0.42, 0.62), (-0.36, 0.69), (0.1, 0.72), (0.34, 0.66), (0.36, 0.6), (0.1, 0.57), (-0.4, 0.58)]
        kit.lathe('Duct', duct, shell, at=(-3.02, y, 1.92), segments=48, parent=hull, ring=True)
        kit.lathe('Duct ring', [(-0.02, 0.7), (0.0, 0.74), (0.12, 0.74), (0.14, 0.7)], team, at=(-3.05, y, 1.92), segments=48, parent=hull, ring=True)
        kit.lathe('Spinner', [(-0.3, 0.05), (-0.2, 0.13), (0.1, 0.15), (0.25, 0.09), (0.32, 0.02)], alloy, parent=fans[side > 0])
        blades(side, dark, fans[side > 0])
        kit.prism('Fan pylon', [(-3.25, 1.1), (-3.2, 1.35), (-2.85, 1.35), (-2.65, 1.1)], 0.18, shell, y=y, parent=hull)
        for z in (1.58, 1.92, 2.26):
            half = math.sqrt(0.6 ** 2 - (z - 1.92) ** 2)
            kit.pipe('Guard', [(-3.42, y - half, z), (-3.42, y + half, z)], 0.012, alloy, parent=hull, smooth=False)
        kit.prism('Rudder', [(-3.72, 1.5), (-3.78, 2.34), (-3.5, 2.34), (-3.46, 1.5)], 0.05, team, y=y, bevel=0.015, parent=hull)

        # Rails, cleats, vents and lights down each side.
        rail = [(x, side * (w - 0.32), hi + 0.16) for x, w, _, hi in kit.curve(form[1:5], 3)[1:-1]]
        kit.pipe('Rail', rail, 0.014, alloy, parent=hull)
        for x, ry, z in rail[::2]:
            kit.pipe('Stanchion', [(x, ry, z - 0.3), (x, ry, z)], 0.011, alloy, parent=hull, smooth=False)
        for i in range(5):
            kit.box('Vent', (0.05, 0.34, 0.03), (-1.55 - i * 0.12, side * 1.0, 1.51), dark, bevel=0.008, rot=(0, 28, 0), parent=hull)
        kit.box('Bow lamp', (0.2, 0.1, 0.045), (3.12, side * 0.5, 0.99), lamp, bevel=0.015, rot=(0, 24, side * 24), parent=hull)
        kit.lathe('Marker', [(0, 0.05), (0.05, 0.05), (0.08, 0.025)], beacon, at=(-2.95, side * 1.35, 1.36), axis='Z', parent=hull)
        kit.box('Cleat', (0.26, 0.05, 0.05), (2.25, side * 0.86, 1.33), alloy, bevel=0.02, parent=hull)
        kit.box('Hatch line', (0.7, 0.42, 0.015), (0.35, side * 1.12, 1.475), dark, bevel=0.006, rot=(side * -5, 0, 0), parent=hull)
        kit.box('Hatch', (0.67, 0.39, 0.022), (0.35, side * 1.12, 1.478), shell, bevel=0.008, rot=(side * -5, 0, 0), parent=hull)

    # Turret: a teardrop with a wraparound window, and a slim gun in a sleeve.
    kit.lathe('Ring', [(-0.08, 0.86), (0.05, 0.86), (0.07, 0.8)], dark, axis='Z', segments=56, parent=turret)
    dome = [(-1.35, 0.16, 0.14, 0.3), (-1.0, 0.58, 0.06, 0.5), (-0.2, 0.86, 0.04, 0.66), (0.55, 0.74, 0.04, 0.6), (1.02, 0.4, 0.08, 0.46)]
    kit.loft('Turret shell', kit.curve(dome, 7), shell, square=2.7, around=48, parent=turret)
    kit.loft('Window', kit.curve([(-0.05, 0.6, 0.42, 0.71), (0.35, 0.62, 0.36, 0.69), (0.72, 0.44, 0.3, 0.58)], 6), glass, square=2.4, parent=turret)
    kit.loft('Turret flash', kit.curve([(-1.22, 0.32, 0.3, 0.42), (-0.8, 0.46, 0.4, 0.61), (-0.3, 0.34, 0.5, 0.69)], 5), team, square=3, parent=turret)
    kit.lathe('Radar', [(0, 0.03), (0.34, 0.025)], alloy, at=(-0.75, 0.3, 0.52), axis='Z', parent=turret)
    kit.box('Radar bar', (0.09, 0.62, 0.08), (-0.75, 0.3, 0.9), shell, bevel=0.03, parent=turret)
    kit.pipe('Aerial', [(-0.95, -0.3, 0.45), (-1.0, -0.3, 1.3), (-1.12, -0.3, 2.1)], 0.008, dark, parent=turret)
    kit.lathe('Sleeve', [(-0.1, 0.17), (0.0, 0.19), (0.75, 0.13), (0.8, 0.1)], shell, parent=gun)
    kit.lathe('Barrel', [(0.5, 0.075), (2.55, 0.06), (2.56, 0.085), (2.95, 0.085), (2.97, 0.07), (2.97, 0.04), (2.5, 0.038)], alloy, parent=gun)
    for x in (1.1, 1.3, 1.5):
        kit.lathe('Cooling fin', [(x, 0.08), (x + 0.01, 0.105), (x + 0.05, 0.105), (x + 0.06, 0.08)], dark, parent=gun)
    return hull, turret, gun, *fans


def skirt(form, material, parent):
    """The soft cushion: a rolled bag, and under it a row of fingers that brush the ground."""
    kit.loft('Bag', kit.curve([(x, w + 0.12, 0.36, 0.72) for x, w, _, _ in form[:-1]] + [(3.6, 0.3, 0.44, 0.74)], 7), material, square=3.2, around=48, parent=parent)
    edge = [(x, w + 0.05) for x, w, *_ in kit.curve([(x, w, 0, 0) for x, w, _, _ in form[:-1]] + [(3.55, 0.3, 0, 0)], 12)]
    loop = [(x, -w) for x, w in edge] + [(x, w) for x, w in reversed(edge)]
    lengths = [math.dist(loop[i], loop[(i + 1) % len(loop)]) for i in range(len(loop))]
    count = 74
    places, i, run = [], 0, 0.0
    for k in range(count):
        want = sum(lengths) * k / count
        while run + lengths[i] < want:
            run += lengths[i]
            i += 1
        a, b = loop[i], loop[(i + 1) % len(loop)]
        t = (want - run) / max(lengths[i], 1e-6)
        places.append(Matrix.Translation((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.24)) @ Matrix.Rotation(math.atan2(b[1] - a[1], b[0] - a[0]), 4, 'Z'))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.085, radius2=0.125, depth=0.4)
    kit.stamp('Fingers', bm, places, material, 'finger', parent)


def blades(side, material, parent):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, 0.33)) @ Matrix.Rotation(0.6 * side, 4, 'Z') @ Matrix.Diagonal((0.03, 0.15, 0.46, 1)), verts=bm.verts)
    places = [Matrix.Rotation(math.tau * i / 7, 4, 'X') for i in range(7)]
    kit.stamp('Blades', bm, places, material, f'blade {side}', parent)


if __name__ == '__main__':
    kit.preview(build, 'cutter', turn=-14)
