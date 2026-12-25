"""Knocker, the Boreal Signal's armour breaker.

The biggest hands on the station, in the heaviest parka, with a sound cannon like a great drum slung
at the hip. One knock from it shakes rivets loose.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit
import people

TEXTURE = 1024


def build():
    p = boreal.paints(frost=0.25, patch=5.0, small=True)
    cloth, fur, skin, leather, team = boreal.cloths()
    f = people.figure(skin, cloth, leather, hold='low', bulk=1.42, stride=22)
    body = f.body
    boreal.parka(f, cloth, fur, team, p, bulk=1.2, long=0.4)
    people.belt_kit(body, leather, p.steel)

    # The cannon: a wide shallow drum with a tuned skin, a throat behind it and two grips.
    gun = boreal.mount('Cannon', (0.3, -0.24, 0.98), (0, 4, 0), body)
    kit.lathe('Drum shell', [(-0.22, 0.12), (-0.2, 0.19), (-0.12, 0.235), (0.2, 0.25), (0.24, 0.29), (0.3, 0.29), (0.3, 0.245), (0.22, 0.23), (0.2, 0.05)], p.black, segments=44, parent=gun)
    kit.lathe('Drum hoop', [(0.2, 0.24), (0.2, 0.3), (0.31, 0.305), (0.31, 0.245)], p.team, segments=44, parent=gun, ring=True)
    kit.lathe('Drum hoop', [(-0.12, 0.225), (-0.12, 0.262), (-0.05, 0.265), (-0.05, 0.23)], p.team, segments=44, parent=gun, ring=True)
    kit.lathe('Drum skin', [(0.215, 0.235), (0.225, 0.2), (0.24, 0.05)], p.pale, segments=40, parent=gun)
    for r in (0.09, 0.17):
        kit.lathe('Skin ring', [(0.222, r), (0.245, r), (0.245, r + 0.014), (0.222, r + 0.014)], p.glow, segments=36, parent=gun, ring=True)
    kit.lathe('Skin boss', [(0.23, 0.05), (0.265, 0.045), (0.28, 0.02)], p.lamp, segments=24, parent=gun)
    for i in range(8):
        a = math.tau * i / 8
        c, s = math.cos(a), math.sin(a)
        boreal.rod('Tension rod', (-0.1, 0.262 * c, 0.262 * s), (0.22, 0.29 * c, 0.29 * s), 0.009, p.steel, gun, 8)
        boreal.box('Tension lug', (0.06, 0.03, 0.03), (0.02, 0.262 * c, 0.262 * s), p.steel, bevel=0.006, rot=(math.degrees(a), 0, 0), parent=gun)
    kit.lathe('Throat', [(-0.52, 0.05), (-0.5, 0.085), (-0.42, 0.09), (-0.4, 0.065), (-0.36, 0.065), (-0.34, 0.1), (-0.24, 0.11), (-0.2, 0.15)], p.grey, segments=30, parent=gun)
    for i in range(4):
        kit.lathe('Throat fin', [(-0.33 + i * 0.03, 0.09), (-0.33 + i * 0.03, 0.135), (-0.318 + i * 0.03, 0.135), (-0.318 + i * 0.03, 0.09)], p.steel, segments=26, parent=gun, ring=True)
    boreal.hose('Fore grip', [(-0.08, 0.1, 0.24), (-0.02, 0.2, 0.3), (0.14, 0.22, 0.3), (0.2, 0.12, 0.26)], 0.016, p.dark, gun)
    boreal.hose('Rear grip', [(-0.38, 0.0, 0.08), (-0.36, 0.0, 0.17), (-0.2, 0.0, 0.2), (-0.14, 0, 0.18)], 0.017, p.dark, gun)
    boreal.hose('Sling', [(0.42, -0.24, 1.24), (0.24, -0.02, 1.42), (0.05, 0.12, 1.56), (-0.12, 0.14, 1.52), (-0.24, -0.06, 1.3), (-0.12, -0.27, 1.1)], 0.02, leather, body)

    # Accumulator on the back: two frosted bottles between violet end plates, feeding the throat.
    boreal.box('Frame', (0.05, 0.38, 0.52), (-0.23, 0, 1.28), p.plain, bevel=0.015, parent=body)
    for side in (-1, 1):
        kit.lathe('Bottle', [(0, 0.05), (0.02, 0.092), (0.46, 0.092), (0.5, 0.05), (0.53, 0.03)], p.lagging, at=(-0.32, side * 0.105, 1.02), axis='Z', segments=26, parent=body)
        for z in (1.1, 1.38):
            kit.lathe('Bottle strap', [(0, 0.098), (0.03, 0.098)], p.steel, at=(-0.32, side * 0.105, z), axis='Z', segments=26, parent=body)
        boreal.box('Shoulder plate', (0.24, 0.2, 0.05), (-0.01, side * 0.29, 1.565), p.team, bevel=0.022, rot=(side * -26, 0, 0), parent=body)
        boreal.box('Shoulder lame', (0.21, 0.05, 0.12), (-0.01, side * 0.385, 1.48), p.grey, bevel=0.02, rot=(side * -12, 0, 0), parent=body)
        boreal.box('Knee pad', (0.05, 0.14, 0.17), (0.09, 0, 0.0), p.grey, bevel=0.022, parent=f.shins[side > 0])
        kit.lathe('Ear muff', [(-0.05, 0.05), (-0.03, 0.085), (0.03, 0.085), (0.05, 0.05)], p.team, at=(-0.04, side * 0.19, 1.72), axis='Y', segments=24, parent=body)
    boreal.box('Top plate', (0.24, 0.44, 0.05), (-0.3, 0, 1.57), p.team, bevel=0.018, parent=body)
    kit.lathe('Gauge', [(0, 0.045), (0.02, 0.045), (0.03, 0.03)], p.glow, at=(-0.3, 0.12, 1.59), axis='Z', segments=18, parent=body)
    boreal.hose('Muff band', [(-0.04, 0.19, 1.76), (-0.04, 0.15, 1.88), (-0.04, 0, 1.91), (-0.04, -0.15, 1.88), (-0.04, -0.19, 1.76)], 0.016, p.steel, body)
    boreal.hose('Feed hose', [(-0.32, -0.12, 1.54), (-0.42, -0.3, 1.45), (-0.4, -0.42, 1.15), (-0.2, -0.36, 1.0), (-0.1, -0.26, 1.02)], 0.026, p.rubber, body)
    return f.parts


if __name__ == '__main__':
    kit.preview(build, 'knocker')
