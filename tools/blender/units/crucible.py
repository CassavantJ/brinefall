"""Crucible, the Kharsa Foundries' slag thrower.

A foundry ladle taken off its crane and bolted to a tank: an open pot of molten slag slung in a
yoke, tipping into a short wide nozzle that throws it over whatever is in front.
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
    turret = kit.part('Turret', (-0.35, 0, 1.6), move=kit.aim())
    ladle = kit.part('Ladle', (-0.15, 0, 1.42), turret, kit.strike('Y', 20))
    gun = kit.part('Gun', (1.2, 0, 0.62), turret, kit.recoil(0.22))
    body(p, hull)
    yoke(p, turret)
    pot(p, ladle)
    nozzle(p, gun)
    return hull, turret, ladle, gun


def body(p, hull):
    kit.prism('Tub', [(-3.3, 0.55), (-3.5, 1.1), (-3.2, 1.55), (1.9, 1.55), (3.0, 1.12), (3.35, 0.85), (2.6, 0.5)], 2.0, p.plate, bevel=0.05, parent=hull)
    # A blunt prow with a heat shield, so the crew can stand behind their own fire.
    kit.prism('Prow', [(2.0, 1.6), (3.2, 1.2), (3.7, 0.95), (3.55, 0.62), (2.5, 0.5)], 2.2, p.steel, bevel=0.06, taper=0.1, parent=hull)
    kh.panel('Glacis', (1.7, 0.95), kh.facing((2.55, 0, 1.43), (0.32, 0, 1), (-1, 0, 0)), p.team, p.steel, pitch=0.24, parent=hull)
    for y in (-0.6, 0, 0.6):
        kit.prism('Prow rib', [(3.0, 1.26), (3.24, 1.24), (3.76, 0.98), (3.62, 0.6), (3.5, 0.64), (3.6, 0.94)], 0.09, p.burnt, y=y, bevel=0.012, parent=hull)
    for side in (-1, 1):
        y = side * 1.44
        kh.gear(y, side, [(2.6, 0.82, 0.36), (-2.95, 0.84, 0.38)] + [(-2.2 + i * 0.84, 0.44, 0.38) for i in range(6)], p, hull, width=0.62)
        kit.prism('Sponson', [(-3.4, 1.26), (-3.4, 1.58), (2.1, 1.58), (2.95, 1.28), (2.9, 1.2)], 0.94, p.plate, y=side * 1.46, bevel=0.025, parent=hull)
        for i in range(4):
            kh.panel('Skirt', (1.24, 0.5), kh.facing((-2.62 + i * 1.32, side * 1.95, 1.18), (0, side, 0.07)), p.team if i in (0, 2) else p.plate, p.steel, pitch=0.28, parent=hull)
        kh.headlamp((2.62, side * 1.62, 1.6), p, hull, 0.12)
        # Slag moulds along the deck, one still hot.
        kh.tub('Mould', (1.05, 1.95, side * 1.5 - 0.3, side * 1.5 + 0.3), (1.0, 2.0, side * 1.5 - 0.34, side * 1.5 + 0.34), 1.58, 1.84, 0.07, p.burnt, hull)
        kit.box('Mould fill', (0.86, 0.54, 0.05), (1.5, side * 1.5, 1.76), p.molten if side < 0 else p.dark, bevel=0, parent=hull)
        kit.pipe('Tow hook', [(3.6, side * 0.72, 0.9), (3.86, side * 0.72, 0.92), (3.88, side * 0.72, 0.76), (3.72, side * 0.72, 0.72)], 0.035, p.steel, parent=hull)
    # Furnace at the stern that keeps the pot alive.
    kit.prism('Furnace', [(-3.45, 1.55), (-3.4, 2.2), (-3.1, 2.42), (-2.45, 2.42), (-2.2, 2.15), (-2.15, 1.55)], 1.9, p.burnt, bevel=0.05, parent=hull)
    kh.grille('Furnace door', (0.95, 0.4), kh.facing((-3.42, 0, 1.88), (-1, 0, 0.07)), p.fire, p.steel, 7, parent=hull)
    kh.grille('Furnace top', (1.0, 0.36), kh.facing((-2.78, 0, 2.42), (0, 0, 1)), p.fire, p.dark, 8, 0.06, parent=hull)
    kh.boxes('Furnace straps', [((0.07, 1.96, 0.06), (x, 0, 2.43)) for x in (-3.08, -2.46)] + [((0.06, 1.98, 0.12), (-3.44, 0, z)) for z in (1.62,)], p.steel, bevel=0.012, parent=hull)
    for side, tall in ((-1, 1.9), (1, 1.55)):
        kh.stack('Stack', (-2.9, side * 1.28, 1.56), tall, 0.19, p.burnt, p.team if side < 0 else p.steel, hull)
        kh.main('Flue', [(-2.7, side * 0.9, 1.95), (-2.75, side * 1.12, 1.95), (-2.88, side * 1.22, 2.0)], 0.1, p.burnt, p.steel, hull)
        kit.box('Coal box', (0.95, 0.56, 0.32), (-1.75, side * 1.5, 1.74), p.plate, bevel=0.03, parent=hull)
        kh.boxes('Coal straps', [((0.05, 0.59, 0.35), (x, side * 1.5, 1.74)) for x in (-2.05, -1.45)], p.burnt, bevel=0.008, parent=hull)
        kit.pipe('Rake', [(-1.15, side * 1.82, 1.63), (0.8, side * 1.82, 1.63)], 0.022, p.timber, parent=hull, smooth=False)


def yoke(p, turret):
    kit.lathe('Ring', [(-0.1, 1.42), (0.06, 1.42), (0.1, 1.34), (0.14, 1.34)], p.dark, axis='Z', segments=56, parent=turret)
    kh.rivets('Ring bolts', [(q, (0, 0, 1)) for q, _ in kh.ring_spots((0, 0, 0.058), 1.385, 26)], p.steel, 0.03, parent=turret)
    kit.prism('Bed', [(-1.2, 0.12), (-1.15, 0.36), (1.1, 0.36), (1.45, 0.12)], 2.0, p.plate, bevel=0.04, parent=turret)
    for s in (-1, 1):
        # Cast A-frames carrying the trunnions, capped in the owner's colour.
        kit.prism('Yoke', [(-1.0, 0.3), (-0.42, 1.55), (-0.15, 1.72), (0.12, 1.55), (0.72, 0.3), (0.36, 0.3), (0.02, 1.0), (-0.32, 1.0), (-0.62, 0.3)], 0.2, p.steel, y=s * 1.36, bevel=0.035, parent=turret)
        kit.box('Yoke cap', (0.66, 0.34, 0.12), (-0.15, s * 1.36, 1.74), p.team, bevel=0.03, parent=turret)
        kit.lathe('Trunnion', [(0, 0.24), (s * 0.05, 0.27), (s * 0.12, 0.27), (s * 0.16, 0.16)], p.brass, at=(-0.15, s * 1.45, 1.42), axis='Y', segments=22, parent=turret)
        kit.box('Yoke foot', (1.95, 0.42, 0.14), (-0.14, s * 1.32, 0.26), p.plate, bevel=0.03, parent=turret)
        kh.rivets('Foot bolts', [(-0.95 + 0.27 * i, s * 1.48, 0.33) for i in range(7)], p.steel, 0.032, parent=turret)
        kh.bars('Tilt ram', [((-1.05, s * 1.16, 0.42), (-0.75, s * 1.12, 1.0))], 0.075, p.burnt, turret, sides=12)
        kh.bars('Tilt rod', [((-0.78, s * 1.12, 0.95), (-0.58, s * 1.1, 1.36))], 0.04, p.steel, turret, sides=10)
    kh.wheel('Tilt cog', 0.42, 0.08, (-0.15, -1.62, 1.42), 'Y', p.burnt, 5, 14, parent=turret)
    kit.box('Tilt motor', (0.42, 0.3, 0.36), (-0.72, -1.58, 0.92), p.plate, bevel=0.04, parent=turret)
    # Driver's shield and seat for the ladleman, behind the pot.
    kh.panel('Shield', (1.7, 0.85), kh.facing((-1.42, 0, 0.72), (-1, 0, 0.12)), p.plate, p.steel, pitch=0.3, parent=turret)
    kit.box('Shield slit', (0.06, 0.7, 0.1), (-1.5, 0, 0.92), p.warm, bevel=0, parent=turret)


def pot(p, ladle):
    """The ladle, leaning a little so that the slag shows."""
    shell = [(-1.0, 0.55), (-0.9, 0.82), (0.32, 1.06), (0.36, 1.17), (0.5, 1.17), (0.52, 1.02), (0.2, 0.96), (-0.6, 0.7)]
    pieces = [
        kit.lathe('Pot', shell, p.burnt, axis='Z', segments=48, parent=ladle),
        kit.lathe('Slag', [(0.3, 0.97), (0.31, 0.95)], p.molten, axis='Z', segments=48, parent=ladle),
        kit.prism('Lip', [(0.92, 0.28), (0.95, 0.52), (1.5, 0.62), (1.52, 0.55), (1.12, 0.36)], 0.62, p.burnt, bevel=0.02, parent=ladle),
        kit.box('Lip slag', (0.62, 0.38, 0.03), (1.17, 0, 0.575), p.molten, bevel=0, rot=(0, -10, 0), parent=ladle),
        kh.boxes('Pot ribs', [((0.1, 0.1, 1.2), (0.98 * math.cos(a), 0.98 * math.sin(a), -0.28), math.degrees(a)) for a in (math.tau * (i + 0.5) / 10 for i in range(10))], p.steel, bevel=0.015, parent=ladle),
        kh.rivets('Pot rivets', [((q.x, q.y, 0.43), n) for q, n in kh.ring_spots((0, 0, 0), 1.165, 28)], p.steel, 0.032, parent=ladle),
    ]
    for z, r in ((-0.55, 0.94), (0.0, 1.05)):
        pieces.append(kit.lathe('Pot band', [(z, r - 0.06), (z + 0.01, r + 0.03), (z + 0.14, r + 0.055), (z + 0.15, r - 0.05)], p.steel, axis='Z', segments=48, parent=ladle))
    for o in pieces:
        o.rotation_euler.y += math.radians(12)
    for s in (-1, 1):
        kit.lathe('Pin', [(s * 0.95, 0.2), (s * 1.3, 0.17)], p.steel, axis='Y', segments=20, parent=ladle)


def nozzle(p, gun):
    # The trough that catches the pour, and the flared mouth.
    kit.prism('Trough', [(-0.35, -0.28), (-0.45, 0.34), (0.3, 0.3), (0.55, 0.22), (0.55, -0.24)], 0.92, p.steel, bevel=0.04, parent=gun)
    kit.box('Trough slag', (0.55, 0.6, 0.03), (-0.08, 0, 0.335), p.molten, bevel=0, rot=(0, 3, 0), parent=gun)
    kit.loft('Nozzle', [(0.4, 0.36, -0.26, 0.24), (0.85, 0.34, -0.22, 0.2), (1.5, 0.58, -0.24, 0.24), (1.62, 0.66, -0.29, 0.29), (1.72, 0.66, -0.29, 0.29), (1.73, 0.58, -0.21, 0.21), (1.4, 0.46, -0.15, 0.15)], p.burnt, square=5, around=40, parent=gun)
    kit.box('Nozzle fire', (0.02, 0.96, 0.3), (1.43, 0, 0), p.fire, bevel=0, parent=gun)
    for x, w, h in ((0.62, 0.38, 0.25), (0.98, 0.42, 0.25), (1.26, 0.53, 0.265)):
        kit.box('Nozzle band', (0.09, w * 2, h * 2), (x, 0, 0), p.steel, bevel=0.03, parent=gun)
    kh.boxes('Nozzle fins', [((0.7, 0.035, 0.12), (1.0, y, 0.27)) for y in (-0.24, -0.08, 0.08, 0.24)], p.burnt, bevel=0.01, parent=gun)
    for s in (-1, 1):
        kh.main('Air line', [(1.2, s * 0.62, -0.05), (0.6, s * 0.72, -0.12), (0.0, s * 0.62, -0.2), (-0.4, s * 0.55, -0.3)], 0.05, p.brass, p.steel, gun)


if __name__ == '__main__':
    kit.preview(build, 'crucible', turn=-14)
