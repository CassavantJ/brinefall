"""Whiteout, the Boreal Signal's fog layer.

A black swept wing carried by four ducted rotors. Two frosted tanks ride on its back and feed a row
of trailing nozzles, which lay a freezing fog across everything below.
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
    p = boreal.paints(frost=0.1, patch=0.55)
    iced = boreal.rime(kit.painted('Iced tank', '8f99a5', bare='c9d0d6', rough=0.4, wear=0.3, metal_paint=0.4, dust_amount=0.0), 0.75, 1.5, 0.3)
    skin = boreal.rime(kit.painted('Wing skin', '1f2732', bare='2c3542', rough=0.36, wear=0.05, dust_amount=0.05), 0.12, 0.6, 0.05)
    hull = kit.part('Hull')

    # The body: a flat black dart, glazed in front.
    boreal.facet('Fuselage', [(-2.9, 0.22, -0.12, 0.2, 0.08), (-2.0, 0.55, -0.32, 0.4, 0.2), (0.4, 0.72, -0.42, 0.52, 0.26), (2.0, 0.62, -0.4, 0.42, 0.24), (3.2, 0.34, -0.26, 0.14, 0.14), (3.75, 0.1, -0.14, 0.0, 0.05)], skin, hull)
    kit.loft('Canopy', kit.curve([(1.0, 0.2, 0.36, 0.56), (1.5, 0.4, 0.28, 0.66), (2.2, 0.38, 0.16, 0.56), (3.0, 0.2, 0.0, 0.24), (3.25, 0.08, -0.02, 0.12)], 6), p.glass, square=2.3, around=32, parent=hull)
    for x, r, z in ((1.5, 0.41, 0.68), (2.1, 0.4, 0.6), (2.65, 0.31, 0.41)):
        boreal.sweep('Canopy hoop', [(x, r, z - 0.32), (x, r * 0.82, z - 0.12), (x, r * 0.35, z), (x, -r * 0.35, z), (x, -r * 0.82, z - 0.12), (x, -r, z - 0.32)], 0.05, 0.03, p.steel, hull, up=(1, 0, 0), bevel=0)
    boreal.limb('Spine', (-2.5, 0, 0.34), (0.9, 0, 0.56), [(0, 0.12, 0.16), (0.4, 0.3, 0.22), (1, 0.22, 0.12)], p.plain, hull)
    boreal.louvres((-0.2, 0, 0.62), (0.7, 0.3), 7, p, hull, rot=(0, -3, 0))

    # Wings, with violet outer panels, seams, control surfaces and upturned tips.
    for side in (-1, 1):
        stations = [(side * 0.4, 1.5, -2.2, 0.02, 0.5), (side * 1.4, 0.75, -2.0, 0.04, 0.42), (side * 2.8, -0.45, -2.35, 0.1, 0.27), (side * 4.2, -1.7, -2.95, 0.2, 0.15), (side * 4.75, -2.3, -3.3, 0.42, 0.09)]
        top = boreal.wing('Wing', stations, skin, hull)
        boreal.cloth('Wing panel', lambda u, v: top(0.56 + 0.17 * u, 0.12 + 0.56 * v, 0.012), p.team, hull, across=5, along=10, thick=0.025)
        boreal.cloth('Tip panel', lambda u, v: top(0.79 + 0.2 * u, 0.06 + 0.9 * v, 0.01), p.team, hull, across=5, along=6, thick=0.025)
        for a, b in ((0.3, 0.52), (0.54, 0.73)):
            boreal.cloth('Elevon', lambda u, v: top(a + (b - a) * u, 0.76 + 0.24 * v, 0.014), p.grey, hull, across=5, along=3, thick=0.03)
        for u in (0.535, 0.755):
            boreal.hose('Seam', [top(u, c, 0.012) for c in (0.03, 0.2, 0.4, 0.6, 0.74)], 0.01, p.dark, hull)
        boreal.bolts('Panel bolts', [top(u, c, 0.03) for u in (0.575, 0.715) for c in (0.17, 0.3, 0.45, 0.62)], p.steel, radius=0.022, height=0.014, parent=hull)
        kit.lathe('Wing light', [(0, 0.045), (0.08, 0.05), (0.13, 0.02)], p.glow, at=(-2.25, side * 4.74, 0.46), segments=14, parent=hull)
        boreal.hose('Leading pipe', [top(u, 0.02, 0.02) for u in (0.3, 0.45, 0.6, 0.75)], 0.022, p.steel, hull)

        # Frost tanks strapped to the wing roots.
        y = side * 1.08
        kit.lathe('Tank', [(-2.1, 0.08), (-2.05, 0.22), (-1.85, 0.38), (-1.6, 0.43), (0.75, 0.43), (1.0, 0.38), (1.2, 0.22), (1.26, 0.08)], iced, at=(-0.35, y, 0.6), segments=40, parent=hull)
        for x in (-1.75, -0.55, 0.25):
            kit.lathe('Tank strap', [(-0.06, 0.425), (-0.06, 0.465), (0.06, 0.465), (0.06, 0.425)], p.team if x == -0.55 else p.steel, at=(x, y, 0.6), segments=40, parent=hull, ring=True)
        kit.lathe('Tank valve', [(0, 0.12), (0.06, 0.12), (0.08, 0.05), (0.18, 0.05), (0.18, 0.1), (0.22, 0.1)], p.steel, at=(-1.15, y, 1.0), axis='Z', segments=18, parent=hull)
        boreal.hose('Feed', [(-1.15, y, 1.15), (-1.15, side * 0.75, 1.18), (-1.0, side * 0.35, 0.85), (-0.9, side * 0.1, 0.55)], 0.045, p.steel, hull)
        boreal.hose('Feed', [(-2.42, y, 0.6), (-2.62, y, 0.55), (-2.5, side * 1.3, 0.25), (-2.2, side * 1.7, 0.12)], 0.05, p.steel, hull)
        # Trailing nozzles, crusted with ice, on a spray bar behind the wing.
        boreal.hose('Spray bar', [(-2.3, side * 0.6, 0.0), (-2.25, side * 1.5, 0.02), (-2.55, side * 2.8, 0.08), (-2.95, side * 3.7, 0.14)], 0.05, p.steel, hull)
        for k, ny in enumerate((0.75, 1.3, 1.85, 2.4, 2.95, 3.5)):
            nx = -2.28 - max(0, ny - 1.5) * 0.31
            kit.lathe('Nozzle', [(-0.72, 0.14), (-0.7, 0.155), (-0.5, 0.09), (-0.2, 0.055), (0.0, 0.07), (0.06, 0.04)], iced, at=(nx, side * ny, 0.03 + max(0, ny - 1.5) * 0.045), segments=20, parent=hull)
            kit.lathe('Nozzle throat', [(-0.735, 0.1), (-0.715, 0.12)], p.glow, at=(nx, side * ny, 0.03 + max(0, ny - 1.5) * 0.045), segments=18, parent=hull)
    boreal.icicles([(-2.3 - max(0, abs(y) - 1.5) * 0.31, y, -0.02) for y in [-3.4 + i * 0.34 for i in range(21)] if abs(y) > 0.6], p, hull, size=(0.1, 0.32), thick=0.022)

    # Belly: skids, a listening blister and lamps.
    for side in (-1, 1):
        boreal.sweep('Skid', [(1.7, side * 0.85, -0.78), (1.45, side * 0.85, -0.92), (-1.3, side * 0.85, -0.92), (-1.5, side * 0.85, -0.86)], 0.08, 0.05, p.steel, hull)
        for x in (1.0, -0.9):
            boreal.rod('Skid leg', (x, side * 0.45, -0.3), (x, side * 0.85, -0.9), 0.035, p.grey, hull)
        kit.lathe('Lamp', [(0, 0.06), (0.05, 0.05)], p.lamp, at=(3.1, side * 0.24, -0.12), segments=16, parent=hull)
    kit.blob('Blister', (0.7, 0.6, 0.45), (0.6, 0, -0.42), p.glass, lumps=0, detail=3, parent=hull)
    boreal.aerial((-1.6, 0.0, 0.5), 0.9, p, hull, thick=0.02, lean=0.35)

    # Four ducted rotors: the front pair ahead of the wing, the back pair behind it.
    rotors = []
    bm_places = [Matrix.Rotation(math.tau * i / 5, 4, 'Z') for i in range(5)]
    for i, (x, y, r) in enumerate(((1.55, 2.0, 0.98), (1.55, -2.0, 0.98), (-3.0, 2.15, 0.86), (-3.0, -2.15, 0.86))):
        z = 0.12
        side = 1 if y > 0 else -1
        kit.lathe('Duct', [(-0.2, r + 0.02), (-0.16, r + 0.1), (0.1, r + 0.14), (0.2, r + 0.1), (0.22, r + 0.03), (0.0, r), (-0.18, r - 0.02)], skin, at=(x, y, z), axis='Z', segments=52, parent=hull, ring=True)
        kit.lathe('Duct lip', [(0.17, r + 0.05), (0.21, r + 0.12), (0.25, r + 0.11), (0.255, r + 0.05)], p.team, at=(x, y, z), axis='Z', segments=52, parent=hull, ring=True)
        for a in (0.3, 0.3 + math.tau / 3, 0.3 + 2 * math.tau / 3):
            boreal.beam('Duct spoke', (x, y, z - 0.13), (x + r * math.cos(a), y + r * math.sin(a), z - 0.13), 0.09, 0.05, p.grey, hull, across=(-math.sin(a), math.cos(a), 0))
        kit.lathe('Motor', [(-0.24, 0.08), (-0.2, 0.15), (-0.02, 0.15), (0.0, 0.1)], p.plain, at=(x, y, z), axis='Z', segments=22, parent=hull)
        # Arms from the wing root out to the ducts.
        root = (0.55, side * 1.1, 0.05) if x > 0 else (-1.7, side * 1.55, 0.05)
        end = (x - 0.45, y - side * 0.85, z) if x > 0 else (x + 0.75, y - side * 0.35, z)
        boreal.limb('Duct arm', root, end, [(0, 0.5, 0.2), (1, 0.34, 0.16)], p.black, hull, bevel=0.02)
        rotor = kit.part(f'Rotor{i}', (x, y, z + 0.06), hull, kit.spin('Z', 7 if i in (0, 3) else -7))
        kit.lathe('Rotor hub', [(-0.05, 0.14), (0.04, 0.14), (0.12, 0.08), (0.16, 0.02)], p.steel, axis='Z', segments=22, parent=rotor)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        turn = 0.42 if i in (0, 3) else -0.42
        bmesh.ops.transform(bm, matrix=Matrix.Translation(((r + 0.1) / 2 - 0.01, 0, 0)) @ Matrix.Rotation(turn, 4, 'X') @ Matrix.Diagonal((r - 0.14, 0.17, 0.02, 1)), verts=bm.verts)
        kit.stamp('Blades', bm, bm_places, p.dark, f'blade {turn} {r}', rotor)
        rotors.append(rotor)
    return hull, *rotors


if __name__ == '__main__':
    kit.preview(build, 'whiteout')
