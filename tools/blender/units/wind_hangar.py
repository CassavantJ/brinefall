"""Wind Hangar, the Boreal Signal's airfield.

A lit landing pad on short legs, screened from the gale by slatted wind fences, in front of a low
arched hangar half buried in snow. A windsock says when it is safe to fly.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix, Vector

import boreal
import kit

PAD = (-1.6, 0.0)
R = 3.5
DECK = 1.0


def fence(a0, a1, count, p, hull):
    """Slatted panels leaning out along an arc of the pad."""
    turn = lambda a, r, z: (PAD[0] + r * math.cos(a), PAD[1] + r * math.sin(a), z)
    slat = bmesh.new()
    wide = R * (a1 - a0) / count * 0.93
    bmesh.ops.create_cube(slat, size=1)
    bmesh.ops.transform(slat, matrix=Matrix.Rotation(0.5, 4, 'Y') @ Matrix.Diagonal((0.17, wide, 0.022, 1)), verts=slat.verts)
    places = []
    for i in range(count):
        a = a0 + (a1 - a0) * (i + 0.5) / count
        for k in range(7):
            t = 0.12 + k * 0.125
            places.append(Matrix.Translation(turn(a, R + 0.1 + 0.42 * t, DECK + 2.05 * t)) @ Matrix.Rotation(a, 4, 'Z'))
        boreal.beam('Fence top', turn(a - (a1 - a0) / count * 0.48, R + 0.54, DECK + 2.05), turn(a + (a1 - a0) / count * 0.48, R + 0.54, DECK + 2.05), 0.13, 0.22, p.team, hull, across=(math.cos(a), math.sin(a), 0), bevel=0.02)
    kit.stamp('Slats', slat, places, p.grey, f'fence slat {count}', hull)
    for i in range(count + 1):
        a = a0 + (a1 - a0) * i / count
        across = (-math.sin(a), math.cos(a), 0)
        boreal.limb('Fence post', turn(a, R + 0.08, DECK - 0.1), turn(a, R + 0.56, DECK + 2.2), [(0, 0.12, 0.26), (0.7, 0.1, 0.16), (1, 0.08, 0.1)], p.black, hull, across=across)
        boreal.rod('Fence stay', turn(a, R + 0.42, DECK + 1.5), turn(a, R + 0.62, 0.3), 0.035, p.steel, hull, 8)


def build():
    p = boreal.paints(patch=0.9)
    tarmac = boreal.rime(kit.painted('Pad deck', '2f3742', bare='6c7683', rough=0.55, wear=0.25, dust_amount=0.05), 0.26, 0.6, 0.05)
    hull = kit.part('Hull')
    kit.footing(3, p.concrete, hull)

    # The pad: a twelve-sided deck with a grid of plates, a ring of lamps and a violet landing mark.
    kit.lathe('Pad', [(DECK - 0.3, R - 0.35), (DECK - 0.22, R + 0.05), (DECK - 0.04, R + 0.1), (DECK, R + 0.02)], tarmac, at=(*PAD, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Pad skirt', [(DECK - 0.24, R + 0.04), (DECK - 0.24, R + 0.16), (DECK - 0.02, R + 0.18), (DECK - 0.02, R + 0.04)], p.black, at=(*PAD, 0), axis='Z', segments=48, parent=hull, ring=True)
    for r, w, m in ((2.95, 0.16, p.team), (1.75, 0.3, p.team), (2.35, 0.06, p.glow), (0.55, 0.06, p.glow)):
        kit.lathe('Pad ring', [(DECK - 0.01, r), (DECK + 0.015, r), (DECK + 0.015, r + w), (DECK - 0.01, r + w)], m, at=(*PAD, 0), axis='Z', segments=72, parent=hull, ring=True)
    for i in range(4):
        a = math.radians(45 + i * 90)
        c, s = math.cos(a), math.sin(a)
        boreal.beam('Pad mark', (PAD[0] + 0.72 * c, PAD[1] + 0.72 * s, DECK + 0.006), (PAD[0] + 1.66 * c, PAD[1] + 1.66 * s, DECK + 0.006), 0.26, 0.02, p.team, hull, across=(-s, c, 0), bevel=0)
    for i in range(24):
        a = math.tau * (i + 0.5) / 24
        kit.lathe('Pad lamp', [(0, 0.1), (0.05, 0.09), (0.09, 0.04)], p.lamp if i % 2 else p.glow, at=(PAD[0] + 3.3 * math.cos(a), PAD[1] + 3.3 * math.sin(a), DECK), axis='Z', segments=8, parent=hull)
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        c, s = math.cos(a), math.sin(a)
        boreal.limb('Pad leg', (PAD[0] + 3.35 * c, PAD[1] + 3.35 * s, 0.25), (PAD[0] + 3.15 * c, PAD[1] + 3.15 * s, DECK - 0.2), [(0, 0.34, 0.4), (0.3, 0.2, 0.26), (1, 0.24, 0.4)], p.grey, hull, across=(-s, c, 0))
    fence(math.radians(38), math.radians(150), 6, p, hull)
    fence(math.radians(210), math.radians(322), 6, p, hull)

    # Steps up to the pad at the front, with a control post beside them.
    for i in range(4):
        boreal.box('Step', (0.24, 1.5, 0.08), (PAD[0] - R - 0.16 - i * 0.11, 0, DECK - 0.12 - i * 0.18), p.grey, bevel=0.015, parent=hull)
    boreal.facet('Control post', [(-5.35, 0.62, 0.3, 2.9, 0.22, 0.04), (-4.3, 0.62, 0.3, 2.9, 0.22, 0.04)], p.black, hull, y=-3.95)
    boreal.box('Post glass', (1.1, 1.28, 0.5), (-4.83, -3.95, 2.32), p.warm, bevel=0.03, parent=hull)
    for x in (-5.36, -4.83, -4.3):
        for y in (-4.57, -3.33):
            boreal.box('Post mullion', (0.08, 0.08, 0.6), (x, y, 2.3), p.steel, bevel=0.01, parent=hull)
    for y in (-4.32, -3.95, -3.58):
        boreal.box('Post bar', (1.2, 0.04, 0.54), (-4.83, y, 2.32), p.steel, bevel=0, parent=hull)
    boreal.box('Post sill', (1.24, 1.42, 0.08), (-4.83, -3.95, 2.02), p.grey, bevel=0.02, parent=hull)
    boreal.box('Post roof', (1.5, 1.65, 0.12), (-4.83, -3.95, 2.92), p.team, bevel=0.035, parent=hull)
    boreal.snow('Post snow', boreal.on_flat((-5.5, -4.7, 2.98), (-4.15, -3.2, 2.98)), p, hull, across=18, along=18, thick=0.18, cover=0.55, seed=3, fade=(0.1, 0.1))
    radar = kit.part('Radar', (-4.83, -3.95, 3.75), hull, kit.spin('Z', 0.3))
    kit.lathe('Radar post', [(-0.8, 0.14), (-0.7, 0.07), (0, 0.06)], p.grey, at=(-4.83, -3.95, 3.75), axis='Z', segments=16, parent=hull)
    boreal.sweep('Radar sail', [(0.12 - 0.16 * (y / 0.75) ** 2, y, 0.2) for y in [-0.75 + i * 0.1875 for i in range(9)]], 0.045, 0.34, p.pale, radar)
    kit.lathe('Radar head', [(0, 0.12), (0.14, 0.12), (0.18, 0.05)], p.steel, axis='Z', segments=18, parent=radar)

    # The hangar: a low ribbed arch, open to the pad, with a craft's nose in the light inside.
    x0, x1 = 2.35, 5.55
    boreal.vault('Hangar shell', (x0, 0, 0.3), (x1, 0, 0.3), 4.55, 0.5, p.lagging, hull, thick=0.28, flat=0.66, around=36)
    for i in range(6):
        x = x0 + (x1 - x0) * i / 5
        boreal.vault('Hangar rib', (x - 0.12, 0, 0.3), (x + 0.12, 0, 0.3), 4.75 if i else 4.95, 0.5, p.team if i in (0, 3) else p.black, hull, thick=0.42 if i else 0.6, flat=0.67, around=36)
    boreal.box('Hangar back', (0.2, 8.9, 1.4), (x1 - 0.2, 0, 0.95), p.black, bevel=0.03, parent=hull)
    boreal.vault('Hangar end', (x1 - 0.24, 0, 0.3), (x1 - 0.1, 0, 0.3), 4.45, 0.5, p.black, hull, flat=0.65, around=36)
    boreal.box('Hangar floor', (3.2, 8.4, 0.12), (x0 + 1.5, 0, 0.34), tarmac, bevel=0.02, parent=hull)
    for y in (-3.0, -1.5, 0, 1.5, 3.0):
        boreal.box('Hangar light', (0.06, 0.9, 0.5), (x1 - 0.28, y, 1.7), p.glow, bevel=0.01, parent=hull)
        boreal.box('Light bar', (0.1, 0.06, 0.55), (x1 - 0.3, y, 1.7), p.steel, bevel=0, parent=hull)
    boreal.snow('Hangar snow', boreal.on_arch((x0 + 0.25, 0, 0.85), (x1, 0, 0.85), 4.83, 74, flat=0.67), p, hull, across=40, along=70, thick=0.34, cover=0.8, seed=6, fade=(0.16, 0.16), sink=0.4)
    boreal.icicles([(x0 - 0.12, 4.75 * math.cos(a), 0.8 + 4.75 * 0.67 * math.sin(a) - 0.1) for a in [math.pi * (0.14 + 0.72 * i / 34) for i in range(35)] if round(a * 17) % 4], p, hull, size=(0.2, 0.7), seed=5, thick=0.05)
    # Ramp from hangar to pad, and the parked craft: a dark dart with folded violet wings.
    boreal.limb('Ramp', (1.6, 0, DECK - 0.06), (2.8, 0, 0.44), [(0, 2.6, 0.12), (1, 2.9, 0.12)], p.grey, hull)
    boreal.facet('Craft', [(2.75, 0.08, 1.12, 1.24, 0.03), (3.3, 0.36, 0.95, 1.42, 0.14), (4.4, 0.6, 0.85, 1.7, 0.24), (5.1, 0.5, 0.9, 1.6, 0.2)], p.black, hull)
    boreal.limb('Craft glass', (3.25, 0, 1.47), (3.95, 0, 1.68), [(0, 0.3, 0.06), (1, 0.6, 0.06)], p.glass, hull)
    for side in (-1, 1):
        boreal.limb('Craft wing', (4.3, side * 0.5, 1.3), (4.7, side * 2.5, 1.75), [(0, 1.3, 0.16), (1, 0.7, 0.07)], p.team, hull, across=(1, 0, 0))
        kit.lathe('Craft duct', [(-0.1, 0.5), (-0.08, 0.58), (0.1, 0.58), (0.12, 0.5)], p.black, at=(3.55, side * 1.35, 1.2), axis='Z', segments=30, parent=hull, ring=True)
        boreal.beam('Craft arm', (4.1, side * 0.4, 1.15), (3.55, side * 1.35, 1.12), 0.16, 0.08, p.grey, hull, across=(0, 0, 1))
        boreal.rod('Craft leg', (4.2, side * 0.4, 0.95), (4.2, side * 0.62, 0.42), 0.05, p.steel, hull)

    # The windsock on its mast: hoops and a sleeve of violet and white bands that swings about.
    mast = (-4.6, 4.45)
    kit.lathe('Sock mast', [(0.28, 0.3), (0.42, 0.28), (0.48, 0.11), (4.9, 0.06), (5.1, 0.09), (5.2, 0.03)], p.plain, at=(*mast, 0), axis='Z', segments=20, parent=hull)
    boreal.wires((*mast, 4.4), [(-5.5, 5.4, 0.3), (-5.5, 3.6, 0.3), (-3.4, 5.4, 0.3)], p, hull)
    sock = kit.part('Windsock', (*mast, 4.95), hull, kit.sway('Z', 16, 0.17))
    white = kit.natural('Sock white', 'dfe3e6', 'b9c0c8', scale=5, rough=0.85, bump=0.3, dust_amount=0.0)
    cloth = kit.natural('Sock violet', '5a22b4', '43198a', scale=5, rough=0.85, bump=0.3, dust_amount=0.0, team=True)
    path = [Vector((0.1 + 0.42 * i, 0.05 * math.sin(i * 1.3), -0.045 * i * i * 0.5)) for i in range(7)]
    for i in range(5):
        a, b = path[i], path[i + 1]
        boreal.spindle('Sock band', a, b, [(0, 0.36 - i * 0.045), (0.5, 0.345 - i * 0.045), (1, 0.315 - i * 0.045)], cloth if i % 2 == 0 else white, sock, 26)
    kit.lathe('Sock hoop', [(-0.02, 0.35), (-0.02, 0.39), (0.03, 0.39), (0.03, 0.35)], p.steel, at=(0.1, 0, 0), segments=30, parent=sock, ring=True)
    for z in (-0.33, 0.33):
        boreal.rod('Sock bridle', (0, 0, 0), (0.1, 0, z), 0.018, p.steel, sock, 8)

    # Fuel bottles, floodlights and drifts banked against the fences.
    for i in range(4):
        kit.lathe('Fuel bottle', [(0, 0.24), (0.06, 0.3), (1.3, 0.3), (1.5, 0.18), (1.56, 0.08), (1.7, 0.08)], p.lagging if i % 2 else p.grey, at=(1.5 + i * 0.1, 4.0 + (i % 2) * 0.66, 0.3) if i < 2 else (0.85, 4.35 + (i % 2) * 0.66, 0.3), axis='Z', segments=24, parent=hull)
    for y in (-4.95, 5.0):
        boreal.lamp_post((1.9, y, 0.3), 4.2, p, hull, lean=(-0.6, 0))
    for i, (x, y, w, d, h) in enumerate(((-5.0, -1.9, 1.2, 2.0, 0.7), (-5.0, 2.2, 1.3, 2.4, 0.75), (-1.8, 4.9, 4.4, 1.4, 0.9), (-1.6, -4.9, 4.6, 1.4, 0.95), (4.0, 5.3, 2.8, 0.8, 0.8), (4.0, -5.3, 2.8, 0.8, 0.7))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 51)
    return hull, radar, sock


if __name__ == '__main__':
    kit.preview(build, 'wind_hangar', building=True)
