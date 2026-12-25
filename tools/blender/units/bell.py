"""Bell, the Boreal Signal's great engine of war.

A walking tripod as tall as a church tower, carrying one immense bell of black bronze inside a violet
ring. A swinging ram strikes it, and everything within hearing falls down, friends included.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit

RING = 9.3   # Height of the ring that the legs and the bell hang from.
WIDE = 3.95  # Its radius.


def build():
    p = boreal.paints(patch=0.8)
    hull = kit.part('Hull')
    at = lambda a, r, z: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)

    # The ring: a deep violet hoop with a steel rail above and below, walked on by its crew.
    kit.lathe('Ring', [(-0.36, WIDE - 0.26), (-0.42, WIDE), (-0.36, WIDE + 0.26), (0.3, WIDE + 0.3), (0.38, WIDE + 0.2), (0.38, WIDE - 0.2), (0.3, WIDE - 0.3)], p.team, at=(0, 0, RING), axis='Z', segments=72, parent=hull, ring=True)
    for z, r in ((-0.22, WIDE + 0.3), (0.16, WIDE + 0.31)):
        kit.lathe('Ring band', [(z, r - 0.06), (z, r + 0.07), (z + 0.1, r + 0.07), (z + 0.1, r - 0.06)], p.black, at=(0, 0, RING), axis='Z', segments=72, parent=hull, ring=True)
    kit.lathe('Ring light', [(-0.06, WIDE + 0.27), (-0.06, WIDE + 0.32), (0.06, WIDE + 0.32), (0.06, WIDE + 0.27)], p.glow, at=(0, 0, RING), axis='Z', segments=72, parent=hull, ring=True)
    kit.lathe('Walkway', [(0.36, WIDE + 0.12), (0.36, WIDE + 0.85), (0.44, WIDE + 0.85), (0.44, WIDE + 0.12)], p.plain, at=(0, 0, RING), axis='Z', segments=60, parent=hull, ring=True)
    kit.railing('Rail', boreal.ring_points((0, 0, RING + 0.44), WIDE + 0.8, 36) + boreal.ring_points((0, 0, RING + 0.44), WIDE + 0.8, 1), p.steel, height=0.85, spacing=0.8, thick=0.028, parent=hull)
    boreal.bolts('Ring bolts', boreal.ring_points((0, 0, RING + 0.39), WIDE, 40), p.steel, radius=0.07, height=0.06, parent=hull)

    # The crown: three arched girders meeting over the bell, with the wheelhouse on top.
    for a in (60, 180, 300):
        side = at(a + 90, 1, 0)
        boreal.sweep('Crown girder', [at(a, r, z) for r, z in ((WIDE, RING + 0.2), (WIDE - 0.35, RING + 1.3), (WIDE - 1.2, RING + 2.15), (1.4, RING + 2.6), (0.3, RING + 2.75))], 0.42, 0.62, p.black, hull, up=(0, 0, 1), bevel=0.03)
        for w in (-1, 1):
            off = [c * 0.24 * w for c in side]
            boreal.sweep('Girder flange', [tuple(q + o for q, o in zip(at(a, r, z), off)) for r, z in ((WIDE, RING + 0.4), (WIDE - 0.3, RING + 1.45), (WIDE - 1.1, RING + 2.4), (1.4, RING + 2.88))], 0.09, 0.16, p.grey, hull, bevel=0)
        boreal.piston(at(a, WIDE - 0.35, RING + 0.35), at(a, 1.6, RING + 2.25), 0.15, p, hull)
        boreal.hose('Crown cable', [at(a + 8, WIDE, RING + 0.4), at(a + 9, WIDE - 0.6, RING + 1.7), at(a + 14, 1.7, RING + 2.6), at(a + 20, 0.8, RING + 3.0)], 0.06, p.rubber, hull)
    kit.lathe('Crown hub', [(2.25, 0.5), (2.35, 0.95), (2.6, 1.15), (3.0, 1.15), (3.1, 1.0)], p.grey, at=(0, 0, RING), axis='Z', segments=40, parent=hull)
    kit.lathe('Wheelhouse', [(3.05, 1.25), (3.15, 1.35), (4.35, 1.25), (4.45, 1.3)], p.black, at=(0, 0, RING), axis='Z', segments=8, parent=hull)
    kit.lathe('House roof', [(4.42, 1.5), (4.52, 1.5), (4.95, 0.7), (5.0, 0.3)], p.team, at=(0, 0, RING), axis='Z', segments=8, parent=hull)
    boreal.snow('Roof snow', boreal.on_dome((0, 0, RING + 4.5), 1.45, 0.5), p, hull, wrap=True, thick=0.13, cover=0.42, seed=3, fade=(0, 0.2))
    for i in range(8):
        a = i * 45 + 22.5
        boreal.box('House window', (0.05, 0.6, 0.4), at(a, 1.215, RING + 3.85), p.warm if i % 3 else p.glass, bevel=0.01, rot=(0, -5, a), parent=hull)
        boreal.box('House bar', (0.09, 0.05, 0.46), at(a, 1.225, RING + 3.85), p.steel, bevel=0, rot=(0, -5, a), parent=hull)
    boreal.dish('House dish', 0.55, p, hull, at=(0.55, 0.75, RING + 5.4), rot=(0, -30, 30), ribs=8)
    boreal.rod('Dish post', (0.55, 0.75, RING + 4.7), (0.55, 0.75, RING + 5.35), 0.05, p.grey, hull)
    boreal.aerial((-0.5, -0.6, RING + 4.75), 2.2, p, hull, thick=0.045)

    # The bell itself, with its yoke, relief bands and rings of violet light.
    bell = kit.part('Bell', (0, 0, RING + 2.1), hull, kit.sway('Y', 2.2, 0.28))
    kit.lathe('Yoke', [(-0.62, 0.5), (-0.5, 0.62), (0.0, 0.42), (0.35, 0.3)], p.steel, axis='Z', segments=32, parent=bell)
    form = [(-0.55, 0.55), (-0.62, 1.05), (-0.8, 1.45), (-1.2, 1.7), (-1.9, 1.84), (-2.8, 1.98), (-3.6, 2.2), (-4.3, 2.58), (-4.75, 2.98), (-4.95, 3.08), (-5.05, 3.02)]
    kit.lathe('Bell metal', kit.curve(form, 3) + [(-4.98, 2.82), (-4.4, 2.42), (-3.4, 2.0), (-2.0, 1.68), (-1.0, 1.35), (-0.95, 0.05)], p.bronze, axis='Z', segments=64, parent=bell)
    for z, r, wide in ((-1.24, 1.71, 0.1), (-1.5, 1.77, 0.06), (-3.3, 2.1, 0.07), (-3.95, 2.38, 0.1), (-4.55, 2.8, 0.09)):
        kit.lathe('Bell bead', [(z - wide, r - 0.05), (z - wide * 0.6, r + 0.07), (z + wide * 0.6, r + 0.06), (z + wide, r - 0.08)], p.bronze, axis='Z', segments=64, parent=bell, ring=True)
    for z, r in ((-1.8, 1.83), (-3.02, 2.02)):
        kit.lathe('Bell light', [(z, r - 0.05), (z, r + 0.045), (z + 0.13, r + 0.035), (z + 0.13, r - 0.05)], p.glow, axis='Z', segments=64, parent=bell, ring=True)
    kit.lathe('Bell belt', [(-2.72, 1.9), (-2.72, 2.05), (-2.1, 1.96), (-2.1, 1.8)], p.team, axis='Z', segments=64, parent=bell, ring=True)
    boreal.bolts('Bell studs', boreal.ring_points((0, 0, -0.66), 1.12, 12), p.steel, radius=0.08, height=0.08, parent=bell)
    boreal.icicles([q for i, q in enumerate(boreal.ring_points((0, 0, -5.02), 3.0, 60)) if i % 5 in (0, 1)], p, bell, size=(0.2, 0.7), thick=0.05)
    kit.lathe('Clapper', [(-5.5, 0.15), (-5.35, 0.4), (-5.0, 0.45), (-4.7, 0.2), (-1.0, 0.09)], p.steel, axis='Z', segments=24, parent=bell)

    # The ram that strikes it, swinging from a gantry behind.
    ram = kit.part('Striker', (-WIDE - 0.65, 0, RING + 1.75), hull, kit.strike('Y', -17))
    for w in (-1, 1):
        boreal.limb('Gantry', (-WIDE + 0.1, w * 1.1, RING + 0.3), (-WIDE - 0.65, w * 0.55, RING + 1.75), [(0, 0.28, 0.5), (1, 0.24, 0.34)], p.black, hull)
        boreal.piston((-WIDE - 0.4, w * 1.2, RING + 0.2), (-WIDE - 0.65, w * 0.62, RING + 1.5), 0.09, p, hull)
    boreal.drum('Ram pivot', (0, 0, 0), 0.34, 0.9, p, ram)
    boreal.limb('Ram arm', (0, 0, 0), (-0.15, 0, -5.0), [(0, 0.4, 0.5), (0.5, 0.3, 0.42), (1, 0.4, 0.5)], p.grey, ram, bevel=0.03)
    for w in (-1, 1):
        boreal.rod('Ram stay', (0, w * 0.36, -0.1), (-0.15, w * 0.16, -4.6), 0.045, p.steel, ram)
    kit.lathe('Ram head', [(-1.1, 0.4), (-1.05, 0.56), (-0.4, 0.58), (-0.36, 0.48), (0.2, 0.48), (0.24, 0.56), (0.62, 0.56), (0.78, 0.38), (0.82, 0.2)], p.bronze, at=(-0.15, 0, -5.0), segments=40, parent=ram)
    kit.lathe('Ram band', [(-0.3, 0.46), (-0.3, 0.54), (0.14, 0.54), (0.14, 0.46)], p.team, at=(-0.15, 0, -5.0), segments=40, parent=ram, ring=True)

    # Three legs, one ahead and two behind, on brackets bolted to the ring.
    legs = []
    for i, (a, phase) in enumerate(((0, 0), (120, 0.33), (240, 0.67))):
        hip = at(a, WIDE + 0.95, RING - 0.25)
        if a == 0:
            boreal.box('Hip bracket', (1.3, 1.9, 1.1), at(a, WIDE + 0.4, RING - 0.2), p.black, bevel=0.1, parent=hull)
        else:
            boreal.box('Hip bracket', (1.4, 1.3, 1.1), at(a, WIDE + 0.2, RING - 0.2), p.black, bevel=0.1, rot=(0, 0, a), parent=hull)
        boreal.bolts('Bracket bolts', [tuple(c + d for c, d in zip(at(a, WIDE + 0.3, RING + 0.36), (dx, dy, 0))) for dx in (-0.4, 0.4) for dy in (-0.4, 0.4)], p.steel, radius=0.08, height=0.07, parent=hull)
        bend = 0.7 if a == 0 else 0.55
        knee = at(a, WIDE + 1.75, 5.2)
        foot = at(a, WIDE + 1.95, 0.85)
        legs += boreal.leg(i, hip, (knee[0] + (bend if a else 0.45), knee[1], knee[2]), (foot[0], foot[1], foot[2]), hull, p, phase=phase, swing=13, fold=26, thick=0.82)
    return hull, bell, ram, *legs


if __name__ == '__main__':
    kit.preview(build, 'bell')
