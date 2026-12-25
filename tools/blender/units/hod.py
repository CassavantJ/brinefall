"""Hod, the Kharsa Foundries' salvage truck.

It eats the battlefield: four short track bogies, a blunt cab, a bed heaped with torn plate, and a
slewing jib with a great lifting magnet that never comes back empty.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit


def build():
    p = kh.paints()
    hull = kit.part('Hull')
    crane = kit.part('Crane', (0.42, 0, 1.32), hull, kit.sway('Z', 17, 0.05))
    magnet = kit.part('Magnet', (3.05, 0, 2.38), crane, kit.sway('Y', 5, 0.31))

    # Frame and four three-cornered bogies.
    kh.boxes('Frame', [((5.6, 0.16, 0.26), (-0.25, s * 0.5, 0.98)) for s in (-1, 1)] + [((0.14, 1.0, 0.2), (x, 0, 0.98)) for x in (-2.7, -1.2, 0.3, 1.6)], p.dark, bevel=0.015, parent=hull)
    for x in (1.72, -1.72):
        kit.lathe('Axle', [(-0.95, 0.11), (0.95, 0.11)], p.dark, at=(x, 0, 0.86), axis='Y', segments=16, parent=hull)
        for side in (-1, 1):
            y = side * 1.18
            kh.gear(y, side, [(x, 0.86, 0.27), (x - 0.62, 0.36, 0.28), (x + 0.62, 0.36, 0.28), (x, 0.3, 0.22)], p, hull, width=0.5)
            kit.prism('Bogie plate', [(x - 0.2, 0.95), (x + 0.2, 0.95), (x + 0.6, 0.42), (x + 0.6, 0.3), (x - 0.6, 0.3), (x - 0.6, 0.42)], 0.05, p.steel, y=side * 0.88, bevel=0.012, parent=hull)
            arch = [(x - 0.95, 1.0), (x - 0.62, 1.32), (x + 0.62, 1.32), (x + 0.95, 1.0), (x + 0.87, 0.95), (x + 0.58, 1.24), (x - 0.58, 1.24), (x - 0.87, 0.95)]
            kit.prism('Mudguard', arch, 0.6, p.team, y=side * 1.2, bevel=0.012, parent=hull)
            kh.rivets('Guard rivets', [(x - 0.5 + i * 0.25, side * 1.43, 1.32) for i in range(5)], p.steel, 0.026, parent=hull)

    cab(p, hull)
    bed(p, hull)
    jib(p, hull, crane, magnet)
    return hull, crane, magnet


def cab(p, hull):
    kit.prism('Cab', [(1.35, 1.1), (1.35, 2.35), (2.3, 2.38), (2.62, 1.85), (2.95, 1.75), (3.0, 1.0)], 2.02, p.plate, bevel=0.05, taper=0.07, parent=hull)
    kit.box('Cab roof', (1.06, 1.96, 0.08), (1.82, 0, 2.41), p.team, bevel=0.03, parent=hull)
    kit.box('Roof rib', (0.07, 1.9, 0.05), (1.62, 0, 2.47), p.steel, bevel=0.01, parent=hull)
    for y in (-0.47, 0.47):
        kit.box('Windscreen', (0.04, 0.78, 0.44), (2.49, y, 2.11), p.glass, bevel=0.01, rot=(0, -31, 0), parent=hull)
    for side in (-1, 1):
        kit.box('Side window', (0.5, 0.04, 0.38), (1.9, side * 0.965, 2.08), p.glass, bevel=0.01, parent=hull)
        kh.panel('Door', (0.7, 0.66), kh.facing((1.88, side * 1.0, 1.5), (0, side, 0)), p.steel, p.steel, 0.03, 0.2, 0.018, 0.05, hull)
        kh.headlamp((3.0, side * 0.82, 1.5), p, hull, 0.13)
        kit.pipe('Mirror arm', [(2.45, side * 0.98, 2.2), (2.6, side * 1.2, 2.25), (2.6, side * 1.22, 2.1)], 0.015, p.steel, parent=hull)
        kit.box('Mirror', (0.03, 0.14, 0.24), (2.6, side * 1.24, 2.0), p.steel, bevel=0.01, parent=hull)
    kh.grille('Radiator', (0.92, 0.42), kh.facing((2.99, 0, 1.42), (1, 0, 0.06)), p.fire, p.burnt, 8, 0.07, parent=hull)
    kit.box('Bumper', (0.18, 2.3, 0.22), (3.12, 0, 0.98), p.steel, bevel=0.03, parent=hull)
    kh.boxes('Bull bar', [((0.07, 0.07, 0.75), (3.16, y, 1.35)) for y in (-0.62, 0.62)] + [((0.07, 1.5, 0.07), (3.16, 0, 1.72))], p.burnt, bevel=0.015, parent=hull)
    for side in (-1, 1):
        kit.pipe('Tow hook', [(3.2, side * 0.8, 0.98), (3.36, side * 0.8, 1.0), (3.38, side * 0.8, 0.88), (3.27, side * 0.8, 0.84)], 0.03, p.steel, parent=hull)
    kh.boxes('Bonnet vents', [((0.24, 0.06, 0.03), (2.72, y, 1.83)) for y in (-0.4, -0.2, 0, 0.2, 0.4)], p.dark, bevel=0.008, parent=hull)
    # Beacon and a stack that clears the roof.
    kit.lathe('Beacon', [(0, 0.09), (0.05, 0.09), (0.16, 0.07), (0.2, 0.03)], p.ember, at=(1.98, 0.66, 2.45), axis='Z', segments=16, parent=hull)
    kh.stack('Stack', (1.15, -0.86, 1.2), 1.85, 0.12, p.burnt, p.steel, hull, segments=20)


def bed(p, hull):
    kh.tub('Bed', (-3.05, -0.42, -1.1, 1.1), (-3.2, -0.36, -1.34, 1.34), 1.34, 2.02, 0.07, p.plate, hull)
    kh.boxes('Bed rim', [((2.95, 0.1, 0.09), (-1.78, s * 1.32, 2.03)) for s in (-1, 1)] + [((0.1, 2.7, 0.09), (x, 0, 2.03)) for x in (-3.17, -0.4)], p.team, bevel=0.02, parent=hull)
    for s in (-1, 1):
        kh.bars('Stakes', [((-3.0 + i * 0.62, s * 1.13, 1.32), (-3.05 + i * 0.63, s * 1.38, 2.05)) for i in range(5)], 0.05, p.steel, hull, sides=4)
        kh.chain('Side chain', kh.sag((-2.95, s * 1.42, 1.9), (-0.6, s * 1.42, 1.9), 0.16), p.dark, 0.17, 0.02, hull)
    kh.scrap('Scrap', (-3.05, -1.2), (-0.5, 1.2), 1.72, 0.62, 34, p, hull, seed=5, size=0.95)
    # A dead tank's road wheel and gun barrel on top of the load.
    tyre = kit.lathe('Dead wheel', [(-0.14, 0.12), (-0.1, 0.34), (0.1, 0.38), (0.15, 0.3), (0.12, 0.12)], p.dark, at=(-1.35, 0.5, 2.42), axis='Z', segments=26, parent=hull)
    tyre.rotation_euler = (0.35, -0.3, 0)
    gun = kit.lathe('Dead gun', [(-0.95, 0.12), (0.6, 0.09), (0.62, 0.13), (0.92, 0.13), (0.92, 0.07), (0.5, 0.06)], p.rust, at=(-2.35, -0.35, 2.45), segments=18, parent=hull)
    gun.rotation_euler = (0, 0.32, 2.5)
    kit.box('Tail gate', (0.07, 2.2, 0.5), (-3.24, 0, 1.68), p.steel, bevel=0.015, rot=(0, -10, 0), parent=hull)
    # Cutting gas, a hose reel and lockers for the mending.
    for i, y in enumerate((-0.9, -0.68, 0.9)):
        kit.lathe('Gas bottle', [(0, 0.1), (0.75, 0.1), (0.86, 0.05), (0.95, 0.04)], (p.brass, p.team, p.burnt)[i], at=(-0.2, y, 1.2), axis='Z', segments=16, parent=hull)
    kit.lathe('Hose reel', [(-0.12, 0.27), (-0.1, 0.27), (-0.1, 0.18), (0.1, 0.18), (0.1, 0.27), (0.12, 0.27)], p.canvas, at=(-0.18, 0.62, 1.55), axis='Y', segments=22, parent=hull)
    for s in (-1, 1):
        kit.box('Locker', (0.8, 0.3, 0.36), (0.0, s * 1.22, 0.96), p.steel, bevel=0.025, parent=hull)


def jib(p, hull, crane, magnet):
    kit.lathe('Slew ring', [(0.8, 0.52), (1.0, 0.52), (1.02, 0.46), (1.1, 0.46)], p.dark, at=(0.42, 0, 0.22), axis='Z', segments=32, parent=hull)
    kit.lathe('Turntable', [(0, 0.44), (0.08, 0.46), (0.12, 0.46)], p.steel, axis='Z', segments=32, parent=crane)
    for s in (-1, 1):
        kit.prism('Mast cheek', [(-0.42, 0.1), (-0.22, 1.5), (0.02, 1.78), (0.22, 1.5), (0.4, 0.1)], 0.07, p.plate, y=s * 0.28, bevel=0.015, parent=crane)
        kh.rivets('Mast rivets', [((-0.3 + 0.05 * i, s * 0.315, 0.3 + 0.28 * i), (0, s, 0)) for i in range(5)] + [((0.3 - 0.03 * i, s * 0.315, 0.3 + 0.28 * i), (0, s, 0)) for i in range(5)], p.steel, 0.024, parent=crane)
    kit.lathe('Winch', [(-0.24, 0.24), (-0.2, 0.24), (-0.2, 0.15), (0.2, 0.15), (0.2, 0.24), (0.24, 0.24)], p.burnt, at=(-0.02, 0, 0.55), axis='Y', segments=22, parent=crane)
    kh.truss('Jib', (0.0, 0, 1.5), (3.05, 0, 2.58), 0.5, 0.44, p.team, 7, 0.042, 0.4, crane)
    kit.box('Counterweight', (0.42, 0.72, 0.5), (-0.62, 0, 0.95), p.burnt, bevel=0.05, parent=crane)
    kh.bars('Counter arm', [((-0.05, s * 0.2, 1.4), (-0.62, s * 0.2, 1.1)) for s in (-1, 1)], 0.04, p.steel, crane, sides=4)
    kh.bars('Stay', [((-0.02, s * 0.2, 1.8), (2.4, s * 0.12, 2.56)) for s in (-1, 1)], 0.018, p.dark, crane)
    for y in (-0.05, 0.05):
        kh.bars('Hoist rope', [((0.0, y, 0.7), (0.05, y, 1.75)), ((0.05, y, 1.75), (3.05, y, 2.74))], 0.013, p.dark, crane)
    kit.lathe('Sheave', [(-0.05, 0.19), (-0.02, 0.15), (0.02, 0.15), (0.05, 0.19)], p.brass, at=(3.05, 0, 2.58), axis='Y', segments=22, parent=crane)
    # The magnet hangs from the jib head, with a plate stuck to it.
    kh.bars('Fall', [((0, y, 0.05), (0, y, -0.45)) for y in (-0.05, 0.05)], 0.014, p.dark, magnet)
    kit.box('Hook block', (0.16, 0.2, 0.22), (0, 0, -0.52), p.steel, bevel=0.03, parent=magnet)
    corners = [(0.42 * math.cos(a), 0.42 * math.sin(a), -1.06) for a in (0.5, 2.6, 4.7)]
    for c in corners:
        kh.chain('Magnet chain', [(0, 0, -0.62), c], p.dark, 0.12, 0.016, magnet)
    kit.lathe('Magnet', [(-1.42, 0.5), (-1.4, 0.6), (-1.18, 0.62), (-1.14, 0.56), (-1.06, 0.5), (-1.05, 0.2), (-0.98, 0.18)], p.steel, axis='Z', segments=36, parent=magnet)
    kit.lathe('Magnet band', [(-1.34, 0.6), (-1.33, 0.65), (-1.24, 0.65), (-1.23, 0.6)], p.team, axis='Z', segments=36, parent=magnet)
    kh.rivets('Magnet bolts', [((q.x, q.y, -1.07), (0, 0, 1)) for q, _ in kh.ring_spots((0, 0, 0), 0.47, 12)], p.brass, 0.03, parent=magnet)
    kit.pipe('Magnet lead', [(0.1, 0.1, -1.0), (0.3, 0.25, -0.7), (0.06, 0.12, -0.2), (0, 0.05, 0.1)], 0.018, p.dark, parent=magnet)
    kit.box('Caught plate', (0.95, 0.55, 0.035), (0.12, -0.08, -1.45), p.rust, bevel=0.006, rot=(4, -5, 24), parent=magnet)


if __name__ == '__main__':
    kit.preview(build, 'hod')
