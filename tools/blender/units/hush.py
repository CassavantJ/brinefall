"""Hush, the Boreal Signal's jammer.

A slim walker under a wide umbrella of black mesh. The umbrella turns all day long, and nothing
beneath it can be heard.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit

GORES = 12
WIDE = 3.05


def shade(a, r):
    """A point of the umbrella: domed, sagging between ribs, its edge scalloped."""
    between = 0.5 - 0.5 * math.cos(a * GORES)
    reach = r * (1 - 0.075 * between * r / WIDE)
    k = reach / WIDE
    return (reach * math.cos(a), reach * math.sin(a), 0.95 * (1 - k ** 1.9) - 0.1 * between * k)


def build():
    p = boreal.paints(patch=1.8)
    mesh = kit.painted('Black mesh', '14161c', bare='2a2e36', rough=0.75, wear=0.1, dust='b4b8bd', dust_amount=0.1)
    hull = kit.part('Hull')
    top = kit.part('Umbrella', (-0.1, 0, 4.55), hull, kit.spin('Z', 0.07))

    # A slim body, taller than it is wide, with the mast growing out of it.
    boreal.facet('Body', [(-1.25, 0.26, 2.25, 2.85, 0.1), (-0.95, 0.46, 2.0, 3.08, 0.18), (0.45, 0.48, 1.95, 3.1, 0.2), (1.1, 0.36, 2.1, 2.85, 0.16), (1.4, 0.18, 2.25, 2.55, 0.08)], p.black, hull)
    boreal.limb('Visor', (1.12, 0, 2.8), (1.4, 0, 2.52), [(0, 0.5, 0.06), (1, 0.3, 0.05)], p.glass, hull)
    boreal.limb('Nose light', (1.38, 0, 2.38), (1.42, 0, 2.34), [(0, 0.26, 0.03), (1, 0.26, 0.03)], p.glow, hull, bevel=0)
    for side in (-1, 1):
        boreal.limb('Flank panel', (-0.8, side * 0.475, 2.62), (0.55, side * 0.485, 2.62), [(0, 0.04, 0.3), (0.12, 0.05, 0.46), (0.88, 0.05, 0.46), (1, 0.04, 0.3)], p.team, hull)
        boreal.bolts('Flank bolts', kit.row((-0.65, side * 0.505, 2.62), (0.42, side * 0.515, 2.62), 5), p.steel, radius=0.022, normal=(0, side, 0), parent=hull)
        kit.lathe('Coil', [(-0.3, 0.1), (-0.28, 0.17)] + [q for i in range(6) for q in ((-0.24 + i * 0.085, 0.19), (-0.2 + i * 0.085, 0.145))] + [(0.28, 0.17), (0.3, 0.1)], p.steel, at=(-0.75, side * 0.62, 2.2), axis='Z', segments=24, parent=hull)
        boreal.hose('Coil cable', [(-0.75, side * 0.62, 2.5), (-0.6, side * 0.55, 3.2), (-0.3, side * 0.25, 3.4), (-0.15, side * 0.12, 3.3)], 0.03, p.rubber, hull)
        kit.lathe('Lamp', [(-0.08, 0.04), (0, 0.075), (0.02, 0.065)], p.plain, at=(1.22, side * 0.26, 2.2), segments=18, parent=hull)
        kit.lathe('Lamp glass', [(0.015, 0.06), (0.03, 0.05)], p.lamp, at=(1.22, side * 0.26, 2.2), segments=16, parent=hull)
    boreal.louvres((-1.1, 0, 2.98), (0.34, 0.48), 4, p, hull, rot=(0, -36, 0))
    boreal.hatch((0.55, 0, 3.1), 0.2, p, hull, rot=(0, 5, 0))

    # The mast: insulators and violet rings, stayed by four struts.
    kit.lathe('Mast', [(0, 0.26), (0.12, 0.24), (0.2, 0.13), (1.42, 0.085), (1.46, 0.15)], p.grey, at=(-0.1, 0, 3.05), axis='Z', segments=28, parent=hull)
    for i in range(5):
        z = 3.42 + i * 0.17
        kit.lathe('Mast disc', [(z, 0.1), (z, 0.24 - i * 0.02), (z + 0.05, 0.22 - i * 0.02), (z + 0.07, 0.1)], p.glow if i in (1, 3) else p.plain, at=(-0.1, 0, 0), axis='Z', segments=30, parent=hull, ring=True)
    for x, y in ((0.35, 0.3), (0.35, -0.3), (-0.6, 0.3), (-0.6, -0.3)):
        boreal.rod('Mast stay', (x, y, 3.06), (-0.1 + (x + 0.1) * 0.2, y * 0.25, 4.36), 0.024, p.steel, hull, 8)

    # The umbrella: ribs and stays, mesh gores with some in the owner's colour, open net at the crown.
    kit.lathe('Crown', [(-0.1, 0.13), (-0.06, 0.24), (0.1, 0.26), (0.9, 0.11), (0.96, 0.2), (1.08, 0.18), (1.2, 0.05), (1.7, 0.03)], p.black, axis='Z', segments=30, parent=top)
    kit.lathe('Crown light', [(1.08, 0.12), (1.1, 0.16), (1.16, 0.16), (1.18, 0.12)], p.glow, axis='Z', segments=28, parent=top)
    for i in range(GORES):
        a = math.tau * i / GORES
        rib = [shade(a, WIDE * u) for u in (0.04, 0.2, 0.4, 0.6, 0.8, 1.0, 1.04)]
        boreal.sweep('Rib', [(x, y, z + 0.01) for x, y, z in rib], 0.05, 0.075, p.steel, top, bevel=0, ends=(1.2, 0.6))
        x, y, z = shade(a, WIDE * 0.52)
        boreal.rod('Stretcher', (0.2 * math.cos(a), 0.2 * math.sin(a), 0.05), (x, y, z - 0.03), 0.018, p.grey, top, 8)
        x, y, z = shade(a, WIDE * 1.04)
        kit.lathe('Rib tip', [(-0.12, 0.012), (-0.08, 0.04), (0.03, 0.04), (0.05, 0.02)], p.glow if i % 3 == 0 else p.steel, at=(x, y, z), axis='Z', segments=12, parent=top)
        gap = math.tau / GORES
        solid = p.team if i % 3 == 1 else mesh
        boreal.cloth('Gore', lambda u, v, a=a: shade(a + gap * (0.02 + 0.96 * u), WIDE * (0.44 + 0.56 * v)), solid, top, across=6, along=6, thick=0.014)
        # The weave: hoops across every gore and threads down it.
        for r in (0.14, 0.21, 0.28, 0.35, 0.44, 0.62, 0.8, 1.0):
            pts = [shade(a + gap * u / 3, WIDE * r) for u in range(4)]
            boreal.hose('Hoop', [(x, y, z + 0.012) for x, y, z in pts], 0.011 if r < 1 else 0.022, p.dark if r < 1 else p.steel, top, smooth=False)
        for u in (0.2, 0.4, 0.6, 0.8):
            boreal.hose('Thread', [(q[0], q[1], q[2] + 0.012) for q in (shade(a + gap * u, WIDE * r) for r in ((0.14, 0.3, 0.44, 0.72, 1.0) if u in (0.4, 0.8) else (0.44, 0.72, 1.0)))], 0.008, p.dark, top, smooth=False)

    legs = []
    for i, (x, side, phase) in enumerate(((0.6, 1, 0), (0.6, -1, 0.5), (-0.8, 1, 0.5), (-0.8, -1, 0))):
        kick = 0.85 if x > 0 else -0.85
        kit.lathe('Hip mount', [(-0.12, 0.14), (0.12, 0.18)], p.grey, at=(x, side * 0.5, 2.35), axis='Y', segments=20, parent=hull)
        legs += boreal.leg(i, (x, side * 0.66, 2.35), (x + kick * 0.7, side * 1.15, 1.75), (x + kick, side * 1.5, 0.24), hull, p, phase=phase, swing=20, fold=30, thick=0.21, back=x < 0, pad=False)
    return hull, top, *legs


if __name__ == '__main__':
    kit.preview(build, 'hush')
