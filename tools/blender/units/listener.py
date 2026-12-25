"""Listener, the Boreal Signal's rank and file.

A polar station's night watch: a long parka with a furred hood, a headset with two great round ear
dishes, a radio on the back and a long carbine. Standing still, it can hear a boot fall through fog.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit
import people

TEXTURE = 1024


def build():
    p = boreal.paints(frost=0.25, patch=6.0, small=True)
    cloth, fur, skin, leather, team = boreal.cloths()
    f = people.figure(skin, cloth, leather, hold='rifle', bulk=1.18)
    body = f.body
    boreal.parka(f, cloth, fur, team, p)
    boreal.mantle(body, team, fur)
    people.belt_kit(body, leather, p.steel)

    # The long carbine, with a listening tube along the top and a violet coil at the muzzle.
    people.rifle(body, p.plain, p.dark, length=1.25, thick=1.3)
    kit.lathe('Tube sight', [(0, 0.02), (0.01, 0.032), (0.08, 0.026), (0.3, 0.024), (0.36, 0.036), (0.37, 0.03)], p.steel, at=(0.1, -0.09, 1.375), segments=18, parent=body)
    for i in range(3):
        kit.lathe('Muzzle coil', [(0, 0.02), (0, 0.036), (0.022, 0.036), (0.022, 0.02)], p.glow if i == 1 else p.steel, at=(1.1 + i * 0.045, -0.09, 1.285), segments=18, parent=body)

    # Headset: two great round dishes hung at the ears on a sprung band, cocked apart to find the range.
    boreal.hose('Headband', [(-0.04, 0.19, 1.7), (-0.04, 0.17, 1.86), (-0.04, 0, 1.915), (-0.04, -0.17, 1.86), (-0.04, -0.19, 1.7)], 0.014, p.steel, body)
    for side in (-1, 1):
        kit.lathe('Ear cup', [(-0.05, 0.05), (-0.035, 0.066), (0.035, 0.066), (0.05, 0.04)], p.plain, at=(-0.04, side * 0.19, 1.7), axis='Y', segments=22, parent=body)
        boreal.rod('Ear arm', (-0.04, side * 0.22, 1.7), (-0.05, side * 0.3, 1.71), 0.016, p.steel, body)
        boreal.dish(f'Ear {side}', 0.15, p, body, at=(-0.05, side * 0.3, 1.715), rot=(0, -12, side * 44), ribs=8, deep=0.36, legs=3)

    # Radio pack: frame, box, rolled blanket and a whip aerial.
    boreal.box('Radio', (0.14, 0.3, 0.36), (-0.24, 0, 1.27), p.black, bevel=0.02, parent=body)
    boreal.box('Radio lid', (0.17, 0.33, 0.06), (-0.24, 0, 1.47), p.team, bevel=0.02, parent=body)
    boreal.box('Radio face', (0.012, 0.2, 0.16), (-0.316, 0.02, 1.32), p.grey, bevel=0.004, parent=body)
    boreal.box('Radio light', (0.01, 0.12, 0.02), (-0.324, 0.02, 1.36), p.glow, bevel=0, parent=body)
    kit.lathe('Blanket', [(-0.2, 0.05), (-0.19, 0.068), (0.19, 0.068), (0.2, 0.05)], team, at=(-0.25, 0, 1.05), axis='Y', segments=22, parent=body)
    for y in (-0.11, 0.11):
        kit.lathe('Blanket strap', [(-0.012, 0.07), (0.012, 0.07)], p.dark, at=(-0.25, y, 1.05), axis='Y', segments=22, parent=body)
        boreal.hose('Pack strap', [(-0.17, y, 1.44), (0.0, y * 1.2, 1.55), (0.15, y, 1.4), (0.16, y * 1.1, 1.2)], 0.014, p.dark, body)
    boreal.aerial((-0.26, 0.12, 1.49), 0.62, p, body, thick=0.01, lean=0.12)
    boreal.hose('Headset lead', [(-0.03, 0.2, 1.68), (-0.14, 0.24, 1.55), (-0.24, 0.14, 1.48)], 0.007, p.rubber, body)
    return f.parts


if __name__ == '__main__':
    kit.preview(build, 'listener')
