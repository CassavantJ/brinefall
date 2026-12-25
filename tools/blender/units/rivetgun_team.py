"""Rivetgun Team, the Kharsa Foundries' answer to armour.

Two foundry hands and a pneumatic rivet cannon on a wheeled tripod. One leans on the grips and aims,
the other feeds the belt from a crate on their hip and carries the air on their back.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bpy
from mathutils import Euler, Matrix, Vector

import kharsa as kh
import kit
import people

TEXTURE = 1024

# Hands for gripping a waist-high gun, and for passing up a belt.
people.HOLDS['grips'] = ((0.42, -0.13, 1.16), (0.42, 0.13, 1.16))
people.HOLDS['feed'] = ((0.36, -0.2, 1.14), (0.3, 0.12, 1.02))


def build():
    p = kh.paints()
    skin = kit.natural('Skin', '7a4c36', '5c3828', scale=5, rough=0.55, bump=0.1)
    cloth = kit.natural('Work cloth', '5b5142', '453d32', scale=7, rough=0.9, bump=0.35, depth=0.01, dust_amount=0.6)
    leather = kit.natural('Leather', '4a2f1f', '2d1d14', scale=8, rough=0.6, bump=0.4, depth=0.008)

    hull = kit.part('Hull')
    gun = kit.part('Gun', (0.42, -0.36, 1.18), hull, kit.recoil(0.14))
    wheels = [kit.part(f'Wheel{i}', (0.66, -0.36 + s * 0.4, 0.21), hull, kit.roll(0.21)) for i, s in enumerate((-1, 1))]

    aimer = people.figure(skin, cloth, leather, hold='grips', bulk=1.12)
    dress(p, aimer, leather, cloth)
    apron(p, aimer, leather)
    feeder = people.figure(skin, cloth, leather, hold='feed', bulk=1.16)
    dress(p, feeder, leather, cloth)
    tank(p, feeder, leather)
    legs = join(hull, aimer, 'A', (-0.42, -0.36), lean=9) + join(hull, feeder, 'B', (0.12, 0.44), turn=-32)

    cannon(p, hull, gun, wheels)
    belt(p, hull)
    return [hull, gun, *wheels, *legs]


def join(hull, figure, tag, at, turn=0, lean=0):
    """Moves a whole figure onto the shared Hull. Only its clothes and flesh turn: hips just shift."""
    shift = Matrix.Translation((*at, 0))
    spin = shift @ Matrix.Translation((0, 0, 0.95)) @ Euler((0, math.radians(lean), math.radians(turn))).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -0.95))
    bpy.context.view_layer.update()
    for child in list(figure.body.children):
        if child in figure.thighs:
            child.location += Vector((*at, 0))
        else:
            child.matrix_basis = spin @ child.matrix_basis
        child.parent = hull
    bpy.data.objects.remove(figure.body)
    legs = []
    for i, (thigh, shin) in enumerate(zip(figure.thighs, figure.shins)):
        thigh.name, shin.name = f'Thigh{tag}{i}', f'Shin{tag}{i}'
        legs += [thigh, shin]
    return legs


def dress(p, f, leather, cloth):
    """Steel cap, pauldrons and knee plates: the same issue kit as the Shiftworker."""
    people.belt_kit(f.body, leather, p.steel)
    people.helmet(f.body, p.team, brim=0.035)
    kit.pipe('Cap ridge', [(-0.115 + 0.005, 0, 1.745), (-0.09, 0, 1.815), (0.005, 0, 1.858), (0.1, 0, 1.815), (0.12, 0, 1.745)], 0.012, p.steel, parent=f.body)
    for i, side in enumerate((-1, 1)):
        kit.box('Shoulder plate', (0.21, 0.18, 0.05), (-0.01, side * 0.25, 1.53), p.team, bevel=0.024, rot=(side * -30, 0, 0), parent=f.body)
        kit.box('Shoulder lame', (0.18, 0.05, 0.1), (-0.01, side * 0.335, 1.45), p.steel, bevel=0.02, rot=(side * -14, 0, 0), parent=f.body)
        kit.box('Knee plate', (0.05, 0.12, 0.15), (0.064, 0, 0.0), p.steel, bevel=0.02, parent=f.shins[i])
        kit.box('Shin plate', (0.03, 0.09, 0.2), (0.05, 0, -0.18), leather, bevel=0.012, parent=f.shins[i])


def apron(p, f, leather):
    kit.box('Apron', (0.03, 0.31, 0.36), (0.148, 0, 1.24), leather, bevel=0.012, rot=(0, -6, 0), parent=f.body)
    for thigh in f.thighs:
        kit.box('Apron tail', (0.026, 0.16, 0.42), (0.105, 0, -0.2), leather, bevel=0.01, rot=(0, 2, 0), parent=thigh)
    # Welding goggles, and a rolled blanket with spare barrels on the back.
    for y in (-0.036, 0.036):
        kit.lathe('Goggle', [(0, 0.03), (0.03, 0.028)], p.brass, at=(0.112, y, 1.705), segments=14, parent=f.body)
        kit.lathe('Goggle glass', [(0.03, 0.021), (0.034, 0.019)], p.ember, at=(0.112, y, 1.705), segments=14, parent=f.body)
    kit.lathe('Blanket', [(-0.2, 0.05), (-0.19, 0.075), (0.19, 0.075), (0.2, 0.05)], p.canvas, at=(-0.2, 0, 1.44), axis='Y', segments=18, parent=f.body)
    for y in (-0.06, 0.06):
        kit.lathe('Spare barrel', [(0, 0.034), (0.5, 0.034), (0.51, 0.022)], p.burnt, at=(-0.2, y, 0.9), axis='Z', segments=14, parent=f.body)
    kit.box('Back plate', (0.04, 0.3, 0.4), (-0.15, 0, 1.2), leather, bevel=0.015, parent=f.body)


def tank(p, f, leather):
    """Two air bottles with a gauge and a valve wheel, and a lamp on the chest."""
    kit.box('Pack frame', (0.05, 0.34, 0.44), (-0.165, 0, 1.24), leather, bevel=0.015, parent=f.body)
    for y in (-0.105, 0.105):
        kit.lathe('Air bottle', [(0, 0.05), (0.03, 0.095), (0.46, 0.095), (0.53, 0.05), (0.57, 0.03)], p.brass if y > 0 else p.steel, at=(-0.27, y, 0.98), axis='Z', segments=20, parent=f.body)
        for z in (1.08, 1.34):
            kit.lathe('Bottle strap', [(0, 0.1), (0.03, 0.1)], p.dark, at=(-0.27, y, z), axis='Z', segments=20, parent=f.body)
    kit.lathe('Gauge', [(0, 0.045), (0.025, 0.045)], p.warm, at=(-0.27, 0, 1.56), axis='Z', segments=16, parent=f.body)
    kit.box('Chest lamp', (0.06, 0.09, 0.09), (0.16, 0.07, 1.36), p.steel, bevel=0.015, parent=f.body)
    kit.box('Chest lamp glass', (0.012, 0.06, 0.06), (0.192, 0.07, 1.36), p.lamp, bevel=0.004, parent=f.body)


def cannon(p, hull, gun, wheels):
    y = -0.36
    # Tripod: two wheeled legs forward, a trail with a spade behind.
    kit.lathe('Pintle', [(0, 0.07), (0.05, 0.085), (0.12, 0.085), (0.2, 0.05)], p.steel, at=(0.5, y, 0.86), axis='Z', segments=20, parent=hull)
    kit.box('Cradle', (0.32, 0.15, 0.05), (0.5, y, 1.06), p.steel, bevel=0.012, parent=hull)
    for i, s in enumerate((-1, 1)):
        kit.pipe('Leg', [(0.52, y + s * 0.05, 0.92), (0.6, y + s * 0.2, 0.56), (0.66, y + s * 0.33, 0.21)], 0.034, p.plate, parent=hull)
        kh.bars('Stub axle', [((0.66, y + s * 0.3, 0.21), (0.66, y + s * 0.44, 0.21))], 0.022, p.steel, hull, sides=10)
        kh.wheel('Wheel', 0.21, 0.055, (0, 0, 0), 'Y', p.dark, 6, parent=wheels[i])
    kh.bars('Spreader', [((0.6, y - 0.21, 0.52), (0.6, y + 0.21, 0.52))], 0.018, p.steel, hull)
    kit.pipe('Trail', [(0.48, y, 0.9), (0.3, y, 0.6), (0.14, y, 0.12)], 0.036, p.plate, parent=hull)
    kit.box('Trail foot', (0.16, 0.2, 0.05), (0.13, y, 0.06), p.steel, bevel=0.012, rot=(0, 14, 0), parent=hull)
    # The gun: a square breech, a finned barrel as thick as a leg and a small shield.
    kit.box('Breech', (0.44, 0.17, 0.19), (0.05, 0, 0), p.steel, bevel=0.02, parent=gun)
    kit.box('Breech cover', (0.36, 0.13, 0.05), (0.06, 0, 0.11), p.team, bevel=0.015, parent=gun)
    kh.rivets('Breech rivets', [(x, s * 0.05, 0.133) for x in (-0.08, 0.02, 0.12, 0.2) for s in (-1, 1)], p.brass, 0.011, parent=gun)
    kit.lathe('Barrel', [(0.26, 0.075), (0.3, 0.085), (0.9, 0.07), (0.92, 0.05), (1.1, 0.05), (1.11, 0.085), (1.26, 0.09), (1.28, 0.08), (1.28, 0.046), (1.0, 0.04)], p.burnt, segments=26, parent=gun)
    for i in range(9):
        x = 0.36 + i * 0.06
        kit.lathe('Fin', [(x, 0.07), (x + 0.004, 0.104), (x + 0.02, 0.104), (x + 0.024, 0.07)], p.steel, segments=22, parent=gun)
    kit.lathe('Recuperator', [(0.1, 0.02), (0.13, 0.036), (0.72, 0.036), (0.76, 0.02)], p.brass, at=(0, 0, -0.12), segments=16, parent=gun)
    for s in (-1, 1):
        kit.prism('Shield', [(0.24, -0.16), (0.24, 0.2), (0.27, 0.3), (0.29, 0.3), (0.27, 0.2), (0.27, -0.16)], 0.2, p.team, y=s * 0.19, bevel=0.006, parent=gun)
        kh.rivets('Shield rivets', [((0.272, s * (0.13 + 0.06 * i), z), (1, 0, 0)) for i in range(3) for z in (-0.12, 0.17)], p.steel, 0.011, parent=gun)
        kit.pipe('Grip', [(-0.14, s * 0.05, 0.02), (-0.28, s * 0.1, 0.03), (-0.38, s * 0.13, -0.03)], 0.016, p.dark, parent=gun)
    kit.box('Sight', (0.08, 0.03, 0.08), (0.0, 0, 0.17), p.dark, bevel=0.006, parent=gun)


def belt(p, hull):
    """A belt of fat brass rivets from the feeder's crate to the breech, and more in boxes below."""
    kit.box('Crate', (0.3, 0.2, 0.2), (0.36, 0.34, 0.86), p.plate, bevel=0.012, rot=(0, 0, -32), parent=hull)
    path = [Vector(q) for q in kh.sag((0.38, 0.32, 0.98), (0.47, -0.26, 1.2), 0.1, 19)]
    kh.bars('Rivet belt', [(q + Vector((-0.06, 0, 0)), q + Vector((0.06, 0, 0))) for q in path], 0.014, p.brass, hull, sides=7)
    kh.bars('Rivet heads', [(q + Vector((0.055, 0, 0)), q + Vector((0.075, 0, 0))) for q in path], 0.021, p.steel, hull, sides=8)
    kit.pipe('Air hose', [(-0.13, 0.62, 1.52), (0.02, 0.2, 1.58), (0.2, -0.1, 1.2), (0.42, -0.3, 1.04)], 0.014, p.dark, parent=hull)


if __name__ == '__main__':
    kit.preview(build, 'rivetgun_team')
