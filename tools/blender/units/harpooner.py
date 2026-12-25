"""Harpooner, the Meridian Compact's answer to armour.

A whaler turned tank hunter: a barbed dart as long as an arm in a shoulder tube, tied by steel cable
to the drum on the back, and a diver's round-windowed helmet against the kick.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m
import people

TEXTURE = 1024


def build():
    p = m.paints(fine=True)
    skin = kit.natural('Skin', '5c4032', '4a3227', scale=5, rough=0.55, bump=0.1)
    suit = kit.natural('Drysuit', '35454b', '27343a', scale=6, rough=0.65, bump=0.3, depth=0.008, dust_amount=0.4)
    boots = kit.natural('Boots', '3c4448', '2b3134', scale=6, rough=0.7, bump=0.3, depth=0.006, dust_amount=0.8)

    f = people.figure(skin, suit, boots, hold='shoulder', bulk=1.18, stride=23, rate=0.68)
    body = f.body
    launcher = kit.part('Launcher', (0.06, -0.285, 1.6), body, kit.recoil(0.14))
    m.vest(p, body, puffs=3, thick=0.036)
    people.belt_kit(body, p.dark, p.brass)

    # Diver's helmet: a white ball with a brass-rimmed window, side ports and a coloured crown.
    kit.lathe('Helmet', m.arc(0.158, -42, 88, 12, squash=1.0), p.shell, at=(0.005, 0, 1.7), axis='Z', segments=36, parent=body)
    kit.lathe('Crown', m.arc(0.164, 38, 88, 6), p.team, at=(0.005, 0, 1.7), axis='Z', segments=36, parent=body)
    kit.lathe('Collar ring', [(0, 0.13), (0.01, 0.16), (0.045, 0.16), (0.055, 0.13)], p.brass, at=(0.0, 0, 1.55), axis='Z', segments=36, parent=body)
    kit.lathe('Window rim', [(0.0, 0.11), (0.035, 0.105), (0.04, 0.085), (0.0, 0.085)], p.brass, at=(0.112, 0, 1.7), segments=28, parent=body, ring=True)
    kit.lathe('Window', [(0, 0.09), (0.02, 0.085), (0.035, 0.05), (0.04, 0.01)], p.glass, at=(0.112, 0, 1.7), segments=28, parent=body)
    for side in (-1, 1):
        kit.lathe('Side port', [(-0.012, 0.045), (0.012, 0.04)], p.brass, at=(0.01, side * 0.158, 1.71), axis='Y', segments=20, parent=body)

    # Launcher: a fat tube with a shoulder pad, sight, grips, a shield plate and the dart in its mouth.
    tube = [(-0.62, 0.07), (-0.6, 0.1), (-0.5, 0.105), (-0.46, 0.082), (0.5, 0.082), (0.52, 0.1), (0.62, 0.1), (0.63, 0.075), (0.45, 0.07)]
    kit.lathe('Tube', tube, p.shell, segments=28, parent=launcher)
    for x, wide in ((-0.32, 0.06), (0.36, 0.1)):
        kit.lathe('Tube band', [(x, 0.083), (x + 0.006, 0.09), (x + wide, 0.09), (x + wide + 0.006, 0.083)], p.team, segments=28, parent=launcher)
    kit.lathe('Breech', [(-0.72, 0.03), (-0.7, 0.062), (-0.6, 0.07)], p.dark, segments=24, parent=launcher)
    kit.box('Shoulder pad', (0.24, 0.13, 0.05), (-0.06, 0.03, -0.095), p.dark, bevel=0.02, parent=launcher)
    kit.box('Trigger grip', (0.04, 0.035, 0.13), (0.14, 0.02, -0.13), p.dark, bevel=0.012, rot=(0, 14, 0), parent=launcher)
    m.pipe('Fore grip', [(0.3, 0.05, -0.07), (0.31, 0.1, -0.13), (0.4, 0.1, -0.13), (0.42, 0.05, -0.07)], 0.013, p.dark, parent=launcher)
    kit.box('Sight body', (0.16, 0.05, 0.075), (0.16, 0.085, 0.085), p.dark, bevel=0.012, parent=launcher)
    kit.box('Sight glass', (0.008, 0.036, 0.05), (0.242, 0.085, 0.087), p.beacon, bevel=0, parent=launcher)
    m.sheet('Blast plate', [[(0.44 - 1.1 * u * u, 0.02 + u, v) for u in (-0.17, -0.1, 0, 0.1, 0.17)] for v in (0.085, 0.13, 0.2)], p.team, thick=0.014, parent=launcher)
    kit.lathe('Dart', [(0.4, 0.028), (0.88, 0.026), (0.9, 0.045), (0.96, 0.045), (1.18, 0.006)], p.alloy, segments=18, parent=launcher)
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        barb = kit.prism('Barb', [(0.92, 0.03), (0.74, 0.115), (0.8, 0.03)], 0.012, p.alloy, bevel=0.003, parent=launcher)
        barb.rotation_euler.x = a
        fin = kit.prism('Dart fin', [(0.7, 0.02), (0.56, 0.068), (0.5, 0.068), (0.52, 0.02)], 0.01, p.brass, bevel=0.002, parent=launcher)
        fin.rotation_euler.x = a + 1

    # The cable drum in its frame, and its line up to the breech.
    kit.box('Drum frame', (0.05, 0.36, 0.42), (-0.205, 0.02, 1.24), p.dark, bevel=0.02, parent=body)
    for y in (-0.145, 0.185):
        kit.lathe('Drum flange', [(-0.012, 0.19), (0.0, 0.2), (0.012, 0.19), (0.012, 0.05), (-0.012, 0.05)], p.team, at=(-0.36, y, 1.22), axis='Y', segments=36, parent=body, ring=True)
        kit.lathe('Drum hub', [(-0.03, 0.055), (0.03, 0.055)], p.brass, at=(-0.36, y, 1.22), axis='Y', segments=20, parent=body)
        kit.prism('Drum arm', [(-0.2, 1.38), (-0.2, 1.06), (-0.4, 1.19), (-0.4, 1.25)], 0.025, p.alloy, y=y + (0.03 if y > 0 else -0.03), bevel=0.006, parent=body)
    turns = [q for i in range(12) for q in ((-0.13 + i * 0.027, 0.148), (-0.117 + i * 0.027, 0.163))]
    kit.lathe('Cable', turns, p.alloy, at=(-0.36, 0, 1.22), axis='Y', segments=32, parent=body)
    m.pipe('Tether', [(-0.36, 0.0, 1.385), (-0.42, -0.1, 1.56), (-0.56, -0.24, 1.68), (-0.72, -0.285, 1.62), (-0.66, -0.285, 1.6)], 0.012, p.alloy, parent=body)
    for i, side in enumerate((-1, 1)):
        kit.blob('Shoulder pad', (0.22, 0.19, 0.12) if side > 0 else (0.2, 0.14, 0.09), (-0.01, side * 0.265, 1.5 if side > 0 else 1.485), p.team, lumps=0, detail=3, rot=(side * -26, 0, 0), parent=body)
        kit.box('Thigh plate', (0.05, 0.15, 0.27), (0.1, side * 0.012, -0.2), p.shell, bevel=0.022, rot=(0, 3, 0), parent=f.thighs[i])
        kit.blob('Knee cup', (0.09, 0.14, 0.15), (0.055, 0, 0.0), p.brass, lumps=0, detail=3, parent=f.shins[i])
        kit.box('Shin guard', (0.045, 0.115, 0.27), (0.062, 0, -0.21), p.shell, bevel=0.02, rot=(0, 4, 0), parent=f.shins[i])
        kit.tube('Weighted cuff', [(0, 0, -0.36, 0.075), (0, 0, -0.31, 0.078)], p.dark, around=20, steps=1, parent=f.shins[i])
    for i in range(2):
        kit.lathe('Spare dart', [(0, 0.016), (0.42, 0.016), (0.43, 0.03), (0.54, 0.004)], p.alloy, at=(-0.14 - i * 0.045, 0.24, 1.06), axis='Z', segments=12, parent=body)
    return [*f.parts, launcher]


if __name__ == '__main__':
    kit.preview(build, 'harpooner')
