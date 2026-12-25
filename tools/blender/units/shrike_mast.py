"""Shrike Mast, the Boreal Signal's answer to aircraft.

A needle of braced steel with four spike launchers on a swivelling collar, each holding a clutch of
long steel thorns.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit

TEXTURE = 1024


def build():
    p = boreal.paints(patch=1.8)
    hull = kit.part('Hull')
    turret = kit.part('Turret', (0, 0, 3.1), hull, kit.aim())
    kit.footing(1, p.concrete, hull, lift=0.22)

    # Foot, generator housing and the lattice.
    kit.lathe('Plinth', [(0.2, 1.1), (0.36, 1.1), (0.46, 0.95), (0.5, 0.6)], p.black, axis='Z', segments=8, parent=hull)
    kit.lattice('Mast', (0, 0, 0.45), (0, 0, 2.95), 1.05, 0.5, p.black, bays=5, thick=0.055, parent=hull)
    kit.lathe('Riser', [(0.45, 0.2), (0.6, 0.13), (2.9, 0.1)], p.steel, axis='Z', segments=20, parent=hull)
    for z in (0.95, 1.4, 1.85, 2.3):
        kit.lathe('Riser light', [(z, 0.11), (z, 0.17), (z + 0.06, 0.17), (z + 0.06, 0.11)], p.glow, axis='Z', segments=24, parent=hull, ring=True)
    for i in range(4):
        a = math.radians(45 + i * 90)
        c, s = math.cos(a), math.sin(a)
        boreal.limb('Buttress', (1.62 * c, 1.62 * s, 0.24), (0.5 * c, 0.5 * s, 1.85), [(0, 0.14, 0.24), (0.5, 0.16, 0.26), (1, 0.12, 0.14)], p.black, hull, across=(-s, c, 0))
        boreal.limb('Buttress plate', (1.52 * c, 1.52 * s, 0.56), (0.86 * c, 0.86 * s, 1.52), [(0, 0.16, 0.05), (0.2, 0.26, 0.05), (1, 0.16, 0.05)], p.team, hull, across=(-s, c, 0))
        boreal.box('Buttress foot', (0.4, 0.4, 0.14), (1.6 * c, 1.6 * s, 0.27), p.grey, bevel=0.03, rot=(0, 0, 45), parent=hull)
        boreal.bolts('Foot bolts', [(1.6 * c + dx, 1.6 * s + dy, 0.35) for dx, dy in ((0.19, 0), (-0.19, 0), (0, 0.19), (0, -0.19))], p.steel, radius=0.03, parent=hull)
    kit.lathe('Collar', [(2.8, 0.26), (2.86, 0.44), (3.0, 0.46), (3.04, 0.36)], p.grey, axis='Z', segments=32, parent=hull)
    boreal.icicles([(q[0], q[1], 2.84) for q in boreal.ring_points((0, 0, 0), 0.42, 9)], p, hull, size=(0.1, 0.3), thick=0.025)
    boreal.ladder((-0.62, 0.0, 0.45), (-0.36, 0, 2.8), p, hull, wide=0.3)
    boreal.box('Power box', (0.46, 0.6, 0.6), (-1.25, 0.0, 0.5), p.black, bevel=0.035, parent=hull)
    boreal.louvres((-1.485, 0.0, 0.52), (0.36, 0.42), 4, p, hull, rot=(0, -90, 0))
    boreal.hose('Power cable', [(-1.1, 0.0, 0.76), (-0.8, 0.06, 1.0), (-0.4, 0.1, 0.9), (-0.12, 0.04, 0.8)], 0.035, p.rubber, hull)
    boreal.heap((1.25, 0.1, 0.2), (0.8, 1.3, 0.32), p, hull, seed=4)
    boreal.heap((0.1, -1.35, 0.2), (1.3, 0.7, 0.26), p, hull, seed=8)

    # The swivelling head: a drum, a needle rising from it, and a pair of arms on either side.
    kit.lathe('Head', [(-0.04, 0.34), (0.04, 0.42), (0.5, 0.42), (0.62, 0.32), (0.7, 0.2)], p.black, axis='Z', segments=36, parent=turret)
    kit.lathe('Head band', [(0.2, 0.4), (0.2, 0.455), (0.38, 0.455), (0.38, 0.4)], p.team, axis='Z', segments=36, parent=turret, ring=True)
    kit.lathe('Needle', [(0.6, 0.2), (0.75, 0.13), (1.4, 0.1), (1.45, 0.13), (1.52, 0.13), (1.56, 0.075), (2.3, 0.045), (3.3, 0.008)], p.steel, axis='Z', segments=20, parent=turret)
    for i, (z, r) in enumerate(((1.62, 0.22), (1.78, 0.19), (1.94, 0.16), (2.1, 0.13))):
        kit.lathe('Needle disc', [(z, 0.05), (z, r), (z + 0.045, r * 0.94), (z + 0.055, 0.05)], p.glow if i % 2 else p.plain, axis='Z', segments=26, parent=turret, ring=True)
    boreal.dish('Seeker', 0.3, p, turret, at=(0.46, 0, 0.5), rot=(0, -30, 0), ribs=8)
    boreal.box('Head box', (0.34, 0.42, 0.34), (-0.5, 0, 0.3), p.grey, bevel=0.03, parent=turret)
    boreal.louvres((-0.68, 0, 0.3), (0.24, 0.3), 3, p, turret, rot=(0, -90, 0))

    launchers = []
    for i, (side, z) in enumerate(((1, 0.62), (-1, 0.62), (1, 0.02), (-1, 0.02))):
        y = side * (0.92 if z > 0.3 else 1.12)
        boreal.limb('Arm', (0, side * 0.3, 0.3), (0, y - side * 0.05, z + 0.04), [(0, 0.26, 0.22), (1, 0.18, 0.14)], p.black, turret, across=(1, 0, 0))
        boreal.piston((-0.12, side * 0.36, 0.12 if z > 0.3 else 0.5), (-0.12, y - side * 0.12, z), 0.035, p, turret)
        pod = kit.part(f'Launcher{i}', (0, y, z + 0.06), turret, kit.recoil(0.22))
        boreal.drum('Launcher pivot', (0, 0, 0), 0.14, 0.4, p, pod, studs=6)
        tilt = boreal.mount('Launcher tilt', (0, 0, 0.02), (0, -30, 0), pod)
        boreal.facet('Launcher body', [(-0.62, 0.13, -0.02, 0.24, 0.05), (-0.5, 0.19, -0.08, 0.32, 0.07), (0.42, 0.19, -0.08, 0.32, 0.07), (0.5, 0.15, -0.04, 0.28, 0.05)], p.black, tilt)
        boreal.limb('Launcher plate', (-0.46, 0, 0.335), (0.36, 0, 0.335), [(0, 0.2, 0.04), (0.1, 0.28, 0.05), (0.9, 0.28, 0.05), (1, 0.2, 0.04)], p.team, tilt)
        for dy, dz in ((-0.085, 0.04), (0.085, 0.04), (-0.085, 0.2), (0.085, 0.2)):
            kit.lathe('Tube', [(0.44, 0.05), (0.62, 0.066), (0.66, 0.066), (0.66, 0.05)], p.grey, at=(0, dy, dz), segments=16, parent=tilt)
            kit.lathe('Spike', [(0.5, 0.036), (1.12, 0.032), (1.14, 0.048), (1.2, 0.048), (1.24, 0.03), (1.62, 0.003)], p.steel, at=(0, dy, dz), segments=12, parent=tilt)
            kit.lathe('Spike ring', [(1.06, 0.034), (1.06, 0.044), (1.11, 0.044), (1.11, 0.034)], p.glow, at=(0, dy, dz), segments=12, parent=tilt, ring=True)
        boreal.hose('Launcher hose', [(-0.55, 0, 0.1), (-0.62, -side * 0.2, -0.05), (-0.4, -side * 0.5, -0.12)], 0.024, p.rubber, tilt)
        launchers.append(pod)
    return hull, turret, *launchers


if __name__ == '__main__':
    kit.preview(build, 'shrike_mast', turn=-14)
