"""Slag Gun, the Kharsa Foundries' gun tower.

A brick stump with a fire in the bottom of it and a riveted drum on top, and in the drum a gun as
short, as thick and as bad-tempered as the people who cast it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kharsa as kh
import kit

TEXTURE = 1024


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 2.75), move=kit.aim())
    gun = kit.part('Gun', (0.8, 0, 0.82), turret, kit.recoil(0.4))
    kit.footing(1, p.stone, hull)
    stump(p, hull)
    drum(p, turret)
    barrel(p, gun)
    return hull, turret, gun


def stump(p, hull):
    kit.box('Stump', (2.5, 2.5, 2.1), (0, 0, 1.3), p.brick, bevel=0.05, parent=hull)
    kit.box('Skirt', (2.95, 2.95, 0.55), (0, 0, 0.5), p.brick, bevel=0.05, parent=hull)
    kit.box('Skirt cap', (3.05, 3.05, 0.14), (0, 0, 0.82), p.stone, bevel=0.05, parent=hull)
    kit.box('Stump cap', (2.85, 2.85, 0.26), (0, 0, 2.42), p.stone, bevel=0.08, parent=hull)
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box('Corner iron', (0.3, 0.3, 1.5), (sx * 1.2, sy * 1.2, 1.6), p.steel, bevel=0.025, parent=hull)
            for out in ((sx, 0, 0), (0, sy, 0)):
                kh.rivets('Corner rivets', [((sx * 1.2 + out[0] * 0.15 + (0.0 if out[0] else 0.0), sy * 1.2 + out[1] * 0.15, 1.0 + i * 0.28), out) for i in range(5)], p.steel, 0.036, parent=hull)
    # Stoke hole at the front, slits at the sides, a door round the back.
    kh.grille('Stoke hole', (0.95, 0.72), kh.facing((-1.26, 0, 1.5), (-1, 0, 0)), p.fire, p.dark, 6, 0.1, hull)
    kit.prism('Stoke hood', [(-1.2, 2.02), (-1.62, 1.92), (-1.62, 1.99), (-1.2, 2.16)], 1.35, p.team, bevel=0.015, parent=hull)
    for s in (-1, 1):
        kh.window('Slit', (0.24, 0.85), kh.facing((0.1, s * 1.26, 1.55), (0, s, 0)), p.warm, p.steel, p.stone, 1, 2, hull)
    kh.panel('Door', (0.7, 1.4), kh.facing((1.26, 0.4, 1.55), (1, 0, 0)), p.steel, p.steel, 0.06, 0.24, 0.03, parent=hull)
    kit.lathe('Roller path', [(2.5, 1.32), (2.66, 1.32), (2.68, 1.2), (2.74, 1.2)], p.dark, axis='Z', segments=48, parent=hull)
    # Coal, shot and a ladder for the crew.
    kh.heap('Coal', (-1.7, 0.75), (-1.2, 1.65), 0.28, 0.35, p.coal, hull, 2, 0.14, 8, True)
    for i, (x, y) in enumerate(((-1.6, -1.05), (-1.6, -1.42), (-1.25, -1.6))):
        kit.lathe('Shot', [(0, 0.12), (0.04, 0.16), (0.3, 0.16), (0.5, 0.08), (0.56, 0.02)], p.burnt, at=(x, y, 0.3), axis='Z', segments=18, parent=hull)
        kit.lathe('Shot band', [(0.12, 0.155), (0.12, 0.175), (0.18, 0.175), (0.18, 0.155)], p.brass, at=(x, y, 0.3), axis='Z', segments=18, parent=hull, ring=True)
    kh.ladder('Ladder', (0.75, -1.62, 0.35), (0.75, -1.42, 2.6), p.steel, (1, 0, 0), 0.42, hull)


def drum(p, turret):
    kit.lathe('Drum', [(0, 1.4), (0.06, 1.46), (1.25, 1.42), (1.32, 1.34), (1.55, 0.95), (1.62, 0.5)], p.plate, axis='Z', segments=52, parent=turret)
    for z, r, paint in ((0.08, 1.45, p.steel), (1.02, 1.42, p.team)):
        kit.lathe('Drum band', [(z, r - 0.04), (z, r + 0.06), (z + 0.22, r + 0.05), (z + 0.22, r - 0.05)], paint, axis='Z', segments=52, parent=turret, ring=True)
        kh.rivets('Band rivets', kh.ring_spots((0, 0, z + 0.11), r + 0.05, 28), p.steel, 0.036, parent=turret)
    for a in (55, 100, 145, 215, 260, 305):
        r = math.radians(a)
        c, s = math.cos(r), math.sin(r)
        kit.box('Drum rib', (0.1, 0.16, 0.74), (1.45 * c, 1.45 * s, 0.66), p.steel, bevel=0.02, rot=(0, 0, a), parent=turret)
    # Painted roof wedges, a hatch, a sighting hood and a stub of chimney.
    for a in (90, 210, 330):
        ring = [math.radians(a - 26 + 52 * i / 8) for i in range(9)]
        bm = kh.bmesh.new()
        lines = [[bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for t in ring] for r, z in ((1.33, 1.335), (0.97, 1.545), (0.97, 1.59), (1.36, 1.375))]
        for q, w in zip(lines, lines[1:] + lines[:1]):
            for i in range(8):
                bm.faces.new((q[i], q[i + 1], w[i + 1], w[i]))
        for i in (0, -1):
            bm.faces.new([line[i] for line in lines])
        kit._object('Roof wedge', bm, p.team, turret)
    kit.lathe('Hatch', [(1.6, 0.42), (1.7, 0.42), (1.78, 0.3), (1.8, 0.1)], p.steel, at=(-0.1, 0.1, 0), axis='Z', segments=30, parent=turret)
    kit.box('Hatch hinge', (0.16, 0.4, 0.08), (-0.52, 0.1, 1.67), p.dark, bevel=0.015, parent=turret)
    kit.box('Sight hood', (0.42, 0.32, 0.3), (0.55, 0.72, 1.55), p.steel, bevel=0.04, parent=turret)
    kit.box('Sight glass', (0.03, 0.2, 0.12), (0.77, 0.72, 1.6), p.lamp, bevel=0, parent=turret)
    kh.stack('Chimney', (-0.85, -0.72, 1.35), 1.45, 0.15, p.burnt, p.steel, turret, segments=20)
    kh.bars('Shell hoist', [((-0.95, 0.65, 1.3), (-0.95, 0.65, 2.35)), ((-0.95, 0.65, 2.32), (-1.75, 0.95, 2.55)), ((-0.95, 0.65, 1.75), (-1.5, 0.86, 2.45))], 0.05, p.steel, turret, sides=4)
    kh.chain('Hoist chain', [(-1.72, 0.94, 2.5), (-1.72, 0.94, 1.35)], p.dark, 0.14, 0.02, turret)
    kit.lathe('Hoisted shot', [(-0.05, 0.1), (0, 0.15), (0.28, 0.15), (0.45, 0.08), (0.52, 0.02)], p.burnt, at=(-1.72, 0.94, 0.85), axis='Z', segments=18, parent=turret)
    for s in (-1, 1):
        kit.prism('Gun cheek', [(0.7, 0.2), (0.7, 1.3), (1.35, 1.24), (1.62, 0.95), (1.62, 0.35), (1.4, 0.2)], 0.2, p.steel, y=s * 0.58, bevel=0.035, parent=turret)
        kh.rivets('Cheek rivets', [((x, s * 0.68, z), (0, s, 0)) for x, z in ((1.42, 0.36), (1.5, 0.62), (1.42, 0.98), (1.2, 1.14))], p.steel, 0.04, parent=turret)


def barrel(p, gun):
    kit.lathe('Trunnion', [(-0.56, 0.2), (0.56, 0.2)], p.brass, at=(0.45, 0, 0), axis='Y', segments=22, parent=gun)
    form = [(0.0, 0.34), (0.5, 0.42), (0.56, 0.46), (0.78, 0.46), (0.82, 0.38), (1.7, 0.33), (1.74, 0.45), (2.12, 0.49), (2.2, 0.44), (2.2, 0.27), (1.1, 0.22)]
    kit.lathe('Barrel', form, p.burnt, segments=44, parent=gun)
    kit.lathe('Barrel fire', [(1.3, 0.24), (1.32, 0.24)], p.fire, segments=30, parent=gun)
    for x in (1.0, 1.35):
        kit.lathe('Barrel hoop', [(x, 0.3), (x, 0.43), (x + 0.15, 0.43), (x + 0.15, 0.3)], p.steel, segments=40, parent=gun, ring=True)
    kit.lathe('Muzzle band', [(1.84, 0.4), (1.84, 0.52), (2.02, 0.53), (2.02, 0.42)], p.team, segments=44, parent=gun, ring=True)
    kh.rivets('Muzzle bolts', kh.ring_spots((1.93, 0, 0), 0.52, 14, 'X'), p.steel, 0.032, parent=gun)
    for s in (-1, 1):
        kit.lathe('Recoil tube', [(0.1, 0.05), (0.14, 0.085), (1.5, 0.085), (1.54, 0.05)], p.brass, at=(0, s * 0.27, 0.42), segments=16, parent=gun)


if __name__ == '__main__':
    kit.preview(build, 'slag_gun', turn=205, building=True)
