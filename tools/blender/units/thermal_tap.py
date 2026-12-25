"""Thermal Tap, the Boreal Signal's generator.

A well drilled down to the hot rock. Steam comes up a lagged riser, spins a great vent rotor on its way
out, and sheds the last of its heat through finned pipes that keep the yard clear of snow.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix

import boreal
import kit


def build():
    p = boreal.paints(patch=1.1)
    hull = kit.part('Hull')
    well = (0.7, 0.35)
    rotor = kit.part('Rotor', (*well, 5.0), hull, kit.spin('Z', 0.45))
    kit.footing(2, p.concrete, hull)

    # The well head: a stepped collar, a ring of glowing vents, and the riser inside a derrick.
    kit.lathe('Collar', [(0.28, 2.05), (0.62, 2.0), (0.72, 1.85), (0.74, 1.62), (1.05, 1.55), (1.15, 1.4)], p.concrete, at=(*well, 0), axis='Z', segments=12, parent=hull)
    kit.lathe('Casing', [(1.0, 1.25), (1.2, 1.3), (1.9, 1.2), (2.0, 1.0), (2.1, 0.82), (3.6, 0.78), (3.75, 1.1), (3.9, 1.2)], p.black, at=(*well, 0), axis='Z', segments=48, parent=hull)
    for i in range(14):
        a = math.tau * i / 14
        boreal.box('Heat slot', (0.06, 0.26, 0.4), (well[0] + 1.24 * math.cos(a), well[1] + 1.24 * math.sin(a), 1.52), p.glow, bevel=0, rot=(0, 0, math.degrees(a)), parent=hull)
    kit.lathe('Slot band', [(1.78, 1.2), (1.78, 1.36), (1.88, 1.36), (1.88, 1.2)], p.team, at=(*well, 0), axis='Z', segments=48, parent=hull, ring=True)
    for z in (2.4, 2.85, 3.3):
        kit.lathe('Riser flange', [(z, 0.75), (z, 0.95), (z + 0.09, 0.95), (z + 0.09, 0.75)], p.steel, at=(*well, 0), axis='Z', segments=40, parent=hull, ring=True)
        boreal.bolts('Flange bolts', boreal.ring_points((*well, z + 0.1), 0.88, 16), p.steel, radius=0.035, height=0.05, parent=hull)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        c, s = math.cos(a), math.sin(a)
        boreal.limb('Derrick leg', (well[0] + 1.95 * c, well[1] + 1.95 * s, 0.6), (well[0] + 1.82 * c, well[1] + 1.82 * s, 4.75), [(0, 0.24, 0.42), (0.1, 0.18, 0.3), (0.9, 0.18, 0.3), (1, 0.24, 0.4)], p.black, hull, across=(-s, c, 0))
        n = math.tau * (i + 1.5) / 6
        for z, w in ((2.2, 1.9), (3.5, 1.86)):
            boreal.rod('Derrick tie', (well[0] + w * c, well[1] + w * s, z), (well[0] + w * math.cos(n), well[1] + w * math.sin(n), z), 0.05, p.grey, hull)
        boreal.rod('Derrick brace', (well[0] + 1.88 * c, well[1] + 1.88 * s, 2.2), (well[0] + 1.86 * math.cos(n), well[1] + 1.86 * math.sin(n), 3.5), 0.035, p.steel, hull, 8)

    # The rotor in its cowl: wide pitched blades under a violet rim, seen from above.
    kit.lathe('Cowl', [(4.45, 1.95), (4.5, 2.12), (5.15, 2.2), (5.4, 2.36), (5.44, 2.22), (5.2, 2.05), (4.6, 1.98)], p.black, at=(*well, 0), axis='Z', segments=64, parent=hull, ring=True)
    kit.lathe('Cowl rim', [(5.3, 2.26), (5.38, 2.44), (5.5, 2.42), (5.5, 2.2), (5.4, 2.16)], p.team, at=(*well, 0), axis='Z', segments=64, parent=hull, ring=True)
    boreal.bolts('Cowl bolts', boreal.ring_points((*well, 5.51), 2.31, 28), p.steel, radius=0.04, height=0.04, parent=hull)
    kit.lathe('Rotor shaft', [(-1.25, 0.3), (-0.2, 0.28), (-0.15, 0.5), (0.18, 0.5), (0.4, 0.34), (0.55, 0.1)], p.steel, axis='Z', segments=36, parent=rotor)
    kit.lathe('Rotor light', [(0.19, 0.38), (0.19, 0.47), (0.24, 0.47), (0.24, 0.38)], p.glow, axis='Z', segments=36, parent=rotor, ring=True)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        out = v.co.x + 0.5
        lean = 0.72 - 0.34 * out
        x, y, z = 0.44 + 1.48 * out, v.co.y * (0.5 + 0.34 * out), v.co.z * 0.035
        v.co = (x, y * math.cos(lean), z + y * math.sin(lean))
    kit.stamp('Rotor blades', bm, [Matrix.Rotation(math.tau * i / 9, 4, 'Z') for i in range(9)], p.grey, 'vent blade', rotor)
    kit.lathe('Rotor ring', [(-0.03, 1.28), (-0.03, 1.34), (0.05, 1.34), (0.05, 1.28)], p.steel, axis='Z', segments=52, parent=rotor, ring=True)
    kit.lathe('Steam glow', [(4.02, 1.7), (4.04, 1.5)], p.glow, at=(*well, 0), axis='Z', segments=36, parent=hull)
    kit.lathe('Diffuser', [(3.8, 1.1), (4.0, 1.75), (4.5, 2.0), (4.5, 1.94), (4.05, 1.7), (3.86, 1.0)], p.plain, at=(*well, 0), axis='Z', segments=48, parent=hull, ring=True)

    # Finned pipes running out to a manifold along the front, with valves on every one.
    for k, y in enumerate((-2.9, -1.95, 1.75, 2.7)):
        z = 0.85 + (k % 2) * 0.12
        boreal.finned('Finned pipe', (-2.55, y, z), (2.9 if abs(y) > 2.3 else -0.85, y, z), 0.15, p, hull, fins=p.grey, reach=2.0)
        for x in ((-2.2, 0.2, 2.6) if abs(y) > 2.3 else (-2.2, -1.1)):
            boreal.limb('Pipe saddle', (x, y, 0.3), (x, y, z), [(0, 0.34, 0.24), (1, 0.2, 0.12)], p.black, hull)
        if abs(y) > 2.3:
            boreal.hose('Return', [(2.85, y, z), (3.2, y, z), (3.25, y * 0.8, 1.2), (2.6, y * 0.5, 1.6), (1.4, y * 0.28 + 0.2, 1.65)], 0.15, p.steel, hull)
        else:
            boreal.hose('Return', [(-0.9, y, z), (-0.6, y, z + 0.1), (-0.3, y * 0.75, 1.35), (0.1, y * 0.4 + 0.2, 1.5)], 0.15, p.steel, hull)
        boreal.valve((-2.75, y, z + 0.16), 0.2, p, hull)
    boreal.hose('Manifold', [(-2.95, -3.2, 0.95), (-2.95, 3.0, 0.95)], 0.24, p.lagging, hull, smooth=False)
    for y in (-3.0, -2.4, -1.4, -0.4, 0.6, 1.3, 2.2, 2.9):
        kit.lathe('Manifold band', [(-0.05, 0.23), (-0.05, 0.29), (0.05, 0.29), (0.05, 0.23)], p.steel, at=(-2.95, y, 0.95), axis='Y', segments=28, parent=hull, ring=True)

    # The keeper's hut at the front, with a lit door, a gauge board and snow on the roof.
    boreal.facet('Hut', [(-3.35, 0.95, 0.3, 2.5, 0.3, 0.05), (-1.55, 0.95, 0.3, 2.5, 0.3, 0.05)], p.black, hull, y=-0.3)
    boreal.box('Hut roof', (2.05, 2.05, 0.1), (-2.45, -0.3, 2.54), p.team, bevel=0.03, parent=hull)
    boreal.snow('Hut snow', boreal.on_flat((-3.5, -1.3, 2.59), (-1.45, 0.7, 2.59)), p, hull, across=24, along=22, thick=0.16, cover=0.5, seed=4, fade=(0.08, 0.08))
    boreal.box('Hut door', (0.06, 0.62, 1.4), (-3.37, -0.75, 1.05), p.grey, bevel=0.02, parent=hull)
    boreal.box('Door window', (0.03, 0.3, 0.3), (-3.41, -0.75, 1.42), p.warm, bevel=0.01, parent=hull)
    boreal.box('Hut window', (0.05, 0.7, 0.42), (-3.36, 0.2, 1.55), p.warm, bevel=0.01, parent=hull)
    boreal.box('Window bar', (0.09, 0.05, 0.46), (-3.37, 0.2, 1.55), p.steel, bevel=0, parent=hull)
    boreal.box('Window hood', (0.24, 0.9, 0.06), (-3.44, 0.2, 1.84), p.steel, bevel=0.01, rot=(0, -12, 0), parent=hull)
    boreal.icicles([(-3.5, -1.2 + i * 0.13, 2.5) for i in range(15) if i % 4], p, hull, size=(0.1, 0.4), seed=5)
    boreal.aerial((-1.8, 0.35, 2.58), 1.7, p, hull, thick=0.028)
    kit.lathe('Hut flue', [(2.5, 0.11), (3.25, 0.1), (3.28, 0.17), (3.44, 0.15), (3.5, 0.05)], p.plain, at=(-1.85, -0.95, 0), axis='Z', segments=20, parent=hull)
    boreal.dish('Hut dish', 0.42, p, hull, at=(-2.95, 0.3, 3.1), rot=(0, -35, 170), ribs=8, rim=p.steel)
    boreal.rod('Dish post', (-2.95, 0.3, 2.55), (-2.93, 0.3, 3.08), 0.04, p.grey, hull)

    # Pumps and stores, and snow only where the pipes don't reach.
    for i, (x, y) in enumerate(((2.9, -1.2), (2.9, 1.5))):
        kit.lathe('Pump', [(-0.5, 0.2), (-0.46, 0.34), (0.2, 0.34), (0.24, 0.24), (0.55, 0.22), (0.6, 0.1)], p.black, at=(x, y, 0.75), axis='Y', segments=30, parent=hull)
        boreal.box('Pump bed', (0.8, 1.2, 0.16), (x, y, 0.38), p.grey, bevel=0.03, parent=hull)
        kit.lathe('Pump band', [(-0.2, 0.33), (-0.2, 0.37), (-0.08, 0.37), (-0.08, 0.33)], p.team, at=(x, y, 0.75), axis='Y', segments=30, parent=hull, ring=True)
        boreal.hose('Pump pipe', [(x, y, 1.05), (x - 0.1, y, 1.5), (x - 0.6, y * 0.8, 1.7), (x - 1.0, y * 0.5 + 0.1, 1.7)], 0.1, p.steel, hull)
    for i, (x, y, w, d, h) in enumerate(((3.1, 3.3, 1.0, 0.8, 0.4), (-3.2, 3.2, 1.0, 0.8, 0.45), (3.3, -3.3, 0.8, 0.8, 0.35), (-0.1, 3.45, 2.2, 0.5, 0.3), (-3.4, -1.9, 0.6, 1.2, 0.35))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 11)
    return hull, rotor


if __name__ == '__main__':
    kit.preview(build, 'thermal_tap', building=True)
