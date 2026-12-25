"""Shiftworker, the Kharsa Foundries' rank and file.

A foundry hand sent out with a rifle: leather apron, welding mask pushed over a steel helmet,
gauntlets, and a lamp because the shift never ends.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import people

TEXTURE = 1024


def build():
    skin = kit.natural('Skin', '8a5a42', '6d4433', scale=5, rough=0.55, bump=0.1)
    canvas = kit.natural('Canvas', '5b5142', '453d32', scale=7, rough=0.9, bump=0.35, depth=0.01, dust_amount=0.6)
    leather = kit.natural('Leather', '4a2f1f', '2d1d14', scale=8, rough=0.6, bump=0.4, depth=0.008)
    steel = kit.painted('Steel', '57524d', bare='938d85', rough=0.4, wear=0.6, metal_paint=0.85, dust_amount=0.15)
    team = kit.painted('Team paint', 'a5330a', rough=0.45, wear=0.5, dust_amount=0.1, team=True)
    wood = kit.natural('Wood', '5a3a22', '3c2616', scale=3, stretch=(1, 8, 8), rough=0.6, bump=0.3, depth=0.006)
    lamp = kit.glow('Lamp', 'ffb45c', 12)

    f = people.figure(skin, canvas, leather, hold='rifle', bulk=1.12)
    body = f.body
    people.rifle(body, steel, wood, length=1.0, thick=1.35)
    people.belt_kit(body, leather, steel)

    # Apron, shoulder plates and gauntlets, painted in the owner's colour where it shows from above.
    kit.box('Apron', (0.03, 0.3, 0.34), (0.142, 0, 1.24), leather, bevel=0.012, rot=(0, -6, 0), parent=body)
    for i, side in enumerate((-1, 1)):
        kit.box('Shoulder plate', (0.2, 0.17, 0.05), (-0.01, side * 0.245, 1.525), team, bevel=0.024, rot=(side * -30, 0, 0), parent=body)
        kit.box('Shoulder lame', (0.17, 0.05, 0.09), (-0.01, side * 0.325, 1.45), team, bevel=0.02, rot=(side * -14, 0, 0), parent=body)
        kit.box('Apron tail', (0.026, 0.15, 0.4), (0.1, side * 0.0, -0.19), leather, bevel=0.01, rot=(0, 2, 0), parent=f.thighs[i])
        kit.box('Knee plate', (0.05, 0.12, 0.15), (0.062, 0, 0.0), steel, bevel=0.02, parent=f.shins[i])
    people.helmet(body, team, brim=0.035)
    kit.prism('Mask', [(0.05, 1.86), (0.19, 1.9), (0.17, 1.79), (0.1, 1.77)], 0.19, steel, bevel=0.015, parent=body)
    kit.box('Mask window', (0.012, 0.12, 0.035), (0.187, 0, 1.852), lamp, bevel=0.004, rot=(0, 12, 0), parent=body)

    # A tank of quenching water on the back, with its hose.
    kit.lathe('Tank', [(0, 0.05), (0.02, 0.085), (0.34, 0.085), (0.38, 0.05), (0.4, 0.03)], steel, at=(-0.22, 0.06, 1.08), axis='Z', parent=body)
    kit.box('Pack frame', (0.05, 0.3, 0.36), (-0.155, 0, 1.24), leather, bevel=0.015, parent=body)
    kit.box('Tool roll', (0.12, 0.34, 0.12), (-0.19, 0, 1.49), canvas, bevel=0.05, parent=body)
    kit.pipe('Hose', [(-0.22, 0.06, 1.47), (-0.12, 0.2, 1.52), (0.08, 0.2, 1.38), (0.14, 0.1, 1.2)], 0.012, leather, parent=body)
    return f.parts


if __name__ == '__main__':
    kit.preview(build, 'shiftworker')
