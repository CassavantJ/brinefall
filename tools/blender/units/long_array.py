"""Long Array, the Boreal Signal's top research.

Four tall antenna rings standing in a row, each turning slowly in its cradle, with one thin violet beam
threaded through the middle of them all. Nobody on the station will say what is at the other end.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix

import boreal
import kit

AXIS = 4.75  # Height of the beam.


def antenna_ring(i, x, radius, p, hull, turns):
    """One ring: a hoop of steel with violet arcs, spikes pointing in at the beam and coils outside."""
    ring = kit.part(f'Ring{i}', (x, 0, AXIS), hull, kit.spin('X', turns))
    w = 0.3
    kit.lathe('Hoop', [(-w, radius - 0.16), (-w, radius + 0.1), (-w * 0.6, radius + 0.2), (w * 0.6, radius + 0.2), (w, radius + 0.1), (w, radius - 0.16), (w * 0.6, radius - 0.24), (-w * 0.6, radius - 0.24)], p.black, segments=72, parent=ring, ring=True)
    for s in (-1, 1):
        kit.lathe('Hoop light', [(s * (w + 0.012), radius - 0.05), (s * (w + 0.012), radius + 0.02), (s * (w - 0.02), radius + 0.02), (s * (w - 0.02), radius - 0.05)], p.glow, segments=72, parent=ring, ring=True)
    # Violet plates over parts of the rim, so that the turning shows.
    for k in range(3):
        a0 = math.tau * k / 3 + i * 0.7
        arc = [a0 + 1.15 * j / 14 for j in range(15)]
        boreal.sweep('Hoop plate', [(0, (radius + 0.24) * math.cos(a), (radius + 0.24) * math.sin(a)) for a in arc], 0.12, 0.66, p.team, ring, up=(1, 0, 0), cut=0.3)
        m = a0 + 1.15 + 0.47
        boreal.box('Coil box', (0.8, 0.62, 0.34), (0, (radius + 0.24) * math.cos(m), (radius + 0.24) * math.sin(m)), p.grey, bevel=0.05, rot=(math.degrees(m) - 90, 0, 0), parent=ring)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.06, radius2=0.012, depth=1.0, matrix=Matrix.Translation((0, 0, -0.5)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.13, radius2=0.1, depth=0.18, matrix=Matrix.Translation((0, 0, -0.06)))
    kit.stamp('Spikes', bm, [Matrix.Rotation(math.tau * k / 24, 4, 'X') @ Matrix.Translation((0, 0, radius - 0.2)) @ Matrix.Diagonal((1, 1, 1.25 if k % 4 == 0 else 0.7, 1)) for k in range(24)], p.steel, f'spike {i}', ring)
    for k in range(6):
        a = math.tau * k / 6
        q = (0, (radius - 1.5) * -math.sin(a), (radius - 1.5) * math.cos(a))
        kit.blob('Spike tip', (0.15, 0.15, 0.15), q, p.glow, lumps=0, detail=1, parent=ring)
    bolts = [(s * 0.2, (radius + 0.2) * math.cos(a), (radius + 0.2) * math.sin(a)) for s in (-1, 1) for a in [math.tau * k / 12 for k in range(12)]]
    kit.stamp('Hoop bolts', boreal.nub(0.05, 0.05), [Matrix.Translation(q) @ Matrix.Rotation(math.atan2(q[2], q[1]) - math.pi / 2, 4, 'X') for q in bolts], p.steel, 'hoop bolt', ring)
    return ring


def cradle(x, radius, p, hull):
    """What a ring runs in: rollers under it and a braced horn on each side."""
    low = AXIS - radius - 0.22
    boreal.box('Cradle bed', (1.5, 5.2, 0.4), (x, 0, 0.45), p.black, bevel=0.06, parent=hull)
    for side in (-1, 1):
        a = math.radians(24)
        y, z = side * (radius + 0.42) * math.sin(a), AXIS - (radius + 0.42) * math.cos(a)
        boreal.drum('Roller', (x, y, z), 0.24, 0.9, p, hull, axis='X', studs=6, material=p.steel)
        for dx in (-0.56, 0.56):
            boreal.limb('Roller arm', (x + dx, y + side * 0.15, 0.5), (x + dx, y, z), [(0, 0.16, 0.7), (1, 0.14, 0.3)], p.grey, hull, across=(1, 0, 0))
            boreal.limb('Horn', (x + dx, side * 2.5, 0.5), (x + dx * 0.9, side * (radius + 0.62), 3.4), [(0, 0.2, 0.62), (0.6, 0.18, 0.42), (1, 0.16, 0.3)], p.black, hull, across=(1, 0, 0), bevel=0.02)
        boreal.drum('Side roller', (x, side * (radius + 0.46), 3.62), 0.2, 0.96, p, hull, axis='X', studs=6, material=p.steel)
        boreal.piston((x, side * 2.1, 0.65), (x, side * (radius + 0.45), 2.6), 0.1, p, hull)
        boreal.limb('Horn plate', (x - 0.62, side * 2.86, 1.0), (x - 0.58, side * (radius + 0.66), 2.9), [(0, 0.05, 0.3), (0.2, 0.05, 0.46), (1, 0.05, 0.26)], p.team, hull, across=(1, 0, 0))
    boreal.box('Cradle light', (0.08, 1.6, 0.1), (x - 0.76, 0, 0.5), p.glow, bevel=0, parent=hull)


def build():
    p = boreal.paints(patch=0.8)
    hull = kit.part('Hull')
    kit.footing(3, p.concrete, hull)
    rings = []
    for i, (x, radius, turns) in enumerate(((-3.45, 3.15, 0.045), (-1.05, 3.5, -0.035), (1.35, 3.5, 0.03), (3.75, 3.15, -0.045))):
        cradle(x, radius, p, hull)
        rings.append(antenna_ring(i, x, radius, p, hull, turns))

    # The beam, and the emitter and catcher that hold its ends.
    kit.lathe('Beam', [(-4.75, 0.06), (4.95, 0.06)], p.lamp, at=(0, 0, AXIS), segments=16, parent=hull)
    kit.lathe('Beam glow', [(-4.7, 0.1), (-4.7, 0.16), (4.9, 0.16), (4.9, 0.1)], p.glow, at=(0, 0, AXIS), segments=20, parent=hull, ring=True)
    for x, face in ((-4.95, 1), (5.05, -1)):
        boreal.limb('End post', (x, 0, 0.3), (x, 0, AXIS - 0.3), [(0, 1.0, 0.7), (0.1, 0.7, 0.5), (0.8, 0.44, 0.36), (1, 0.5, 0.5)], p.black, hull, bevel=0.03)
        for side in (-1, 1):
            boreal.rod('End stay', (x, side * 1.7, 0.35), (x, side * 0.2, AXIS - 0.9), 0.07, p.grey, hull)
        kit.lathe('End block', [(-0.4, 0.3), (-0.36, 0.5), (0.1, 0.52), (0.2, 0.36), (0.34, 0.3), (0.38, 0.16)], p.black, at=(x, 0, AXIS), segments=28, parent=hull).rotation_euler.z = 0 if face > 0 else math.pi
        kit.lathe('End band', [(-0.24, 0.5), (-0.24, 0.58), (0.0, 0.58), (0.0, 0.5)], p.team, at=(x, 0, AXIS), segments=28, parent=hull, ring=True)
        for k in range(3):
            kit.lathe('End fin', [(0, 0.3), (0, 0.74 - k * 0.08), (0.05, 0.74 - k * 0.08), (0.05, 0.3)], p.steel, at=(x + face * (0.16 + k * 0.1), 0, AXIS), segments=28, parent=hull, ring=True)
        boreal.aerial((x, 0, AXIS + 0.5), 1.5, p, hull, thick=0.03)

    # Power: capacitor banks down one side, a control hut on the other, trunks to every cradle.
    for i in range(6):
        x = -4.3 + i * 1.6
        kit.lathe('Capacitor', [(0.28, 0.42), (0.4, 0.46), (0.5, 0.36), (1.5, 0.36), (1.56, 0.3), (1.6, 0.16)] + [q for k in range(3) for q in ((1.66 + k * 0.13, 0.1), (1.7 + k * 0.13, 0.22), (1.75 + k * 0.13, 0.1))] + [(2.1, 0.06)], p.lagging, at=(x, 5.0, 0), axis='Z', segments=18, parent=hull)
        kit.lathe('Capacitor band', [(1.1, 0.35), (1.1, 0.41), (1.3, 0.41), (1.3, 0.35)], p.team if i % 2 else p.glow, at=(x, 5.0, 0), axis='Z', segments=18, parent=hull, ring=True)
    boreal.hose('Bus bar', [(-4.3 + i * 0.4, 5.0, 2.12 + (0.07 if i % 4 else 0)) for i in range(21)], 0.04, p.steel, hull)
    for x in (-3.45, -1.05, 1.35, 3.75):
        boreal.hose('Trunk', [(x + 0.3, 4.9, 0.55), (x + 0.3, 4.2, 0.4), (x, 3.2, 0.42), (x, 2.4, 0.5)], 0.1, p.rubber, hull)
    boreal.facet('Control hut', [(-4.4, 0.78, 0.3, 2.5, 0.3, 0.05), (-1.2, 0.78, 0.3, 2.5, 0.3, 0.05)], p.black, hull, y=-4.75)
    boreal.box('Hut roof', (3.4, 1.7, 0.1), (-2.8, -4.75, 2.54), p.team, bevel=0.03, parent=hull)
    boreal.snow('Hut snow', boreal.on_flat((-4.5, -5.55, 2.59), (-1.1, -3.95, 2.59)), p, hull, across=36, along=18, thick=0.2, cover=0.55, seed=6, fade=(0.1, 0.1))
    boreal.box('Hut door', (0.06, 0.6, 1.4), (-4.42, -5.0, 1.05), p.grey, bevel=0.02, parent=hull)
    boreal.box('Hut window', (0.05, 0.42, 0.42), (-4.42, -4.35, 1.6), p.warm, bevel=0.01, parent=hull)
    for x in (-3.8, -2.8, -1.8):
        boreal.box('Hut side window', (0.6, 0.05, 0.4), (x, -3.96, 1.65), p.warm, bevel=0.01, parent=hull)
    boreal.icicles([(-4.5, -5.5 + i * 0.12, 2.5) for i in range(14) if i % 3], p, hull, size=(0.1, 0.4), seed=5)
    boreal.dish('Hut dish', 0.5, p, hull, at=(-1.7, -4.75, 3.2), rot=(0, -35, 190), ribs=8)
    boreal.rod('Dish post', (-1.67, -4.75, 2.55), (-1.67, -4.75, 3.17), 0.045, p.grey, hull)
    kit.clutter('Plant', (0.4, -5.2, 0.3), (4.6, -4.3, 0.3), 7, p.grey, tall=(0.4, 1.1), seed=8, parent=hull)
    for i, (x, y, w, d, h) in enumerate(((-5.1, 3.4, 1.0, 1.8, 0.6), (-5.0, -2.7, 1.1, 1.6, 0.6), (5.1, 3.2, 1.0, 2.2, 0.7), (5.1, -3.0, 1.0, 2.0, 0.6), (0.2, 0.0, 0.9, 2.4, 0.45), (-2.25, 0.2, 0.8, 2.6, 0.4), (2.55, -0.2, 0.8, 2.4, 0.4))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 71)
    return hull, *rings


if __name__ == '__main__':
    kit.preview(build, 'long_array', building=True)
