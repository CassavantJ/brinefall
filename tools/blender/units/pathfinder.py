"""Pathfinder, the Boreal Signal's light scout.

A two-legged runner with backward knees like a wading bird's. The driver lies along a narrow spine
under a glass blister, and a round head full of lenses looks about at the end of a short neck.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit


def build():
    p = boreal.paints(patch=2.0)
    hull = kit.part('Hull')
    head = kit.part('Turret', (1.42, 0, 3.2), hull, kit.aim())
    gun = kit.part('Gun', (0.12, -0.42, -0.12), head, kit.recoil(0.2))

    # A narrow spine: blunt at the chest, thin at the tail.
    boreal.facet('Spine', [(-1.45, 0.14, 2.72, 2.98, 0.05), (-0.95, 0.34, 2.5, 3.06, 0.14), (-0.1, 0.46, 2.36, 3.1, 0.18), (0.62, 0.42, 2.4, 3.02, 0.17), (1.02, 0.22, 2.56, 2.88, 0.09)], p.black, hull)
    kit.lathe('Axle', [(-0.5, 0.16), (-0.48, 0.25), (0.48, 0.25), (0.5, 0.16)], p.grey, at=(-0.05, 0, 2.55), axis='Y', parent=hull)
    kit.loft('Blister', kit.curve([(-0.62, 0.12, 2.98, 3.14), (-0.3, 0.27, 2.92, 3.36), (0.15, 0.3, 2.9, 3.42), (0.56, 0.2, 2.88, 3.2), (0.7, 0.08, 2.9, 3.04)], 5), p.glass, square=2.2, around=28, parent=hull)
    for x, r, z in ((-0.28, 0.3, 3.38), (0.2, 0.32, 3.42)):
        boreal.sweep('Blister hoop', [(x, r, 3.02), (x, r * 0.8, z - 0.12), (x, r * 0.35, z), (x, -r * 0.35, z), (x, -r * 0.8, z - 0.12), (x, -r, 3.02)], 0.05, 0.03, p.steel, hull, up=(1, 0, 0), bevel=0)
    # A long tail that balances the head, with a violet fin and trailing aerials.
    boreal.limb('Tail', (-1.3, 0, 2.86), (-2.65, 0, 3.12), [(0, 0.2, 0.2), (0.6, 0.12, 0.13), (1, 0.07, 0.07)], p.grey, hull)
    for i, x in enumerate((-1.75, -2.0, -2.25, -2.5)):
        boreal.rod('Tail bar', (x, -0.42 + i * 0.06, 3.0 - x * 0.03), (x, 0.42 - i * 0.06, 3.0 - x * 0.03), 0.012, p.steel, hull, 8)
    for side in (-1, 1):
        boreal.limb('Tail plane', (-2.45, side * 0.04, 3.1), (-2.7, side * 0.5, 3.34), [(0, 0.36, 0.05), (1, 0.18, 0.035)], p.team, hull, across=(1, 0, 0))
        boreal.hose('Trailing aerial', [(-2.7, side * 0.48, 3.33), (-3.0, side * 0.52, 3.36), (-3.3, side * 0.58, 3.26)], 0.009, p.dark, hull)
        boreal.limb('Flank panel', (-0.8, side * 0.425, 2.82), (0.62, side * 0.45, 2.76), [(0, 0.04, 0.2), (0.3, 0.05, 0.34, 0.02), (0.9, 0.05, 0.3), (1, 0.04, 0.18)], p.team, hull)
        boreal.bolts('Flank bolts', kit.row((-0.55, side * 0.475, 2.84), (0.5, side * 0.485, 2.78), 5), p.steel, radius=0.02, height=0.016, normal=(0, side, 0), parent=hull)
        boreal.spindle('Bottle', (-1.2, side * 0.32, 2.62), (-0.55, side * 0.42, 2.52), [(0, 0.03), (0.08, 0.09), (0.9, 0.09), (1, 0.03)], p.lagging, hull)
        boreal.hose('Hose', [(-0.9, side * 0.3, 2.55), (-0.6, side * 0.55, 2.4), (-0.25, side * 0.6, 2.5)], 0.03, p.rubber, hull)
        kit.lathe('Lamp', [(-0.08, 0.04), (0, 0.065), (0.02, 0.055)], p.plain, at=(1.0, side * 0.16, 2.5), segments=18, parent=hull)
        kit.lathe('Lamp glass', [(0.015, 0.05), (0.03, 0.045)], p.lamp, at=(1.0, side * 0.16, 2.5), segments=18, parent=hull)
    boreal.louvres((-0.88, 0, 3.05), (0.3, 0.34), 4, p, hull, rot=(0, -6, 0))
    boreal.icicles([(-1.1, 0.1, 2.56), (-0.8, -0.12, 2.48), (-0.5, 0.05, 2.42), (0.4, 0.1, 2.42), (0.6, -0.08, 2.45)], p, hull, size=(0.08, 0.2), thick=0.02)

    # The neck, and a round head: one great violet eye, small eyes round it and two ears.
    boreal.limb('Neck', (0.75, 0, 2.74), (1.42, 0, 3.0), [(0, 0.3, 0.32), (0.5, 0.2, 0.22), (1, 0.24, 0.24)], p.plain, hull)
    kit.lathe('Neck ring', [(-0.2, 0.12), (-0.17, 0.2), (-0.1, 0.2), (-0.07, 0.13)], p.steel, at=(1.42, 0, 3.12), axis='Z', segments=28, parent=hull)
    for side in (-1, 1):
        boreal.piston((0.62, side * 0.22, 2.98), (1.34, side * 0.13, 3.0), 0.035, p, hull)
    kit.lathe('Skull', [(-0.36, 0.06), (-0.33, 0.18), (-0.22, 0.29), (-0.02, 0.35), (0.16, 0.33), (0.27, 0.26), (0.3, 0.2)], p.black, at=(0.05, 0, 0.26), segments=40, parent=head)
    kit.lathe('Skull band', [(-0.08, 0.34), (-0.08, 0.375), (0.06, 0.375), (0.06, 0.34)], p.team, at=(0.05, 0, 0.26), segments=40, parent=head, ring=True)
    kit.lathe('Eye barrel', [(0.24, 0.17), (0.25, 0.22), (0.42, 0.2), (0.43, 0.15), (0.34, 0.14)], p.grey, at=(0.05, 0, 0.26), segments=32, parent=head)
    kit.lathe('Eye', [(0.33, 0.14), (0.37, 0.12), (0.39, 0.05)], p.glow, at=(0.05, 0, 0.26), segments=28, parent=head)
    for y, z in ((0.27, 0.42), (-0.27, 0.42), (0.3, 0.16), (-0.3, 0.16)):
        kit.lathe('Small eye', [(0.1, 0.05), (0.27, 0.06), (0.28, 0.045)], p.plain, at=(0.05, y * 0.82, z), segments=16, parent=head)
        kit.lathe('Small lens', [(0.27, 0.045), (0.285, 0.035)], p.lamp, at=(0.05, y * 0.82, z), segments=14, parent=head)
    # One dish cocked over the left cheek and a row of antenna bars on the right, so it never looks tame.
    boreal.rod('Ear post', (-0.06, 0.2, 0.5), (-0.14, 0.3, 0.86), 0.03, p.steel, head)
    boreal.dish('Ear', 0.3, p, head, at=(-0.12, 0.3, 0.9), rot=(0, -30, 14), ribs=8)
    boreal.rod('Bar post', (-0.1, -0.2, 0.5), (-0.1, -0.24, 1.0), 0.02, p.steel, head)
    for i in range(4):
        boreal.rod('Antenna bar', (-0.1, -0.24 - 0.2 + i * 0.03, 0.72 + i * 0.09), (-0.1, -0.24 + 0.2 - i * 0.03, 0.72 + i * 0.09), 0.01, p.steel, head, 8)
    boreal.limb('Brow', (-0.3, 0, 0.58), (0.36, 0, 0.62), [(0, 0.2, 0.05), (0.5, 0.42, 0.06), (1, 0.34, 0.04)], p.team, head)
    for side in (-1, 1):
        boreal.box('Cheek', (0.3, 0.07, 0.2), (0.06, side * 0.37, 0.2), p.grey, bevel=0.025, parent=head)
    boreal.aerial((-0.24, -0.02, 0.54), 1.05, p, head, thick=0.016)
    # A light gun on the cheek, fed from a drum.
    boreal.box('Gun block', (0.42, 0.14, 0.18), (0, 0, 0.04), p.black, bevel=0.025, parent=gun)
    kit.lathe('Gun barrel', [(0.18, 0.055), (0.5, 0.05), (0.52, 0.032), (0.98, 0.028), (0.99, 0.045), (1.12, 0.045), (1.13, 0.022), (1.0, 0.02)], p.steel, at=(0, 0, 0.05), segments=20, parent=gun)
    kit.lathe('Gun drum', [(-0.07, 0.08), (-0.06, 0.12), (0.06, 0.12), (0.07, 0.08)], p.grey, at=(-0.05, -0.02, -0.08), axis='Y', segments=22, parent=gun)
    boreal.box('Gun arm', (0.12, 0.3, 0.09), (-0.05, 0.16, 0.08), p.steel, bevel=0.02, parent=gun)

    legs = []
    for i, side in enumerate((-1, 1)):
        legs += boreal.leg(i, (-0.05, side * 0.66, 2.55), (-0.78, side * 0.72, 1.42), (-0.02, side * 0.76, 0.26), hull, p, phase=i * 0.5, swing=24, fold=34, thick=0.25, back=True)
    return hull, head, gun, *legs


if __name__ == '__main__':
    kit.preview(build, 'pathfinder', turn=-14)
