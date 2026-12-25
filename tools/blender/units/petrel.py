"""Petrel, the Meridian Compact's drone tender.

A floating nest: a flat deck with six small drones asleep in round cradles, a glass bridge offset at
the bow, a radar mast, and twin light guns for when the drones are away.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m

NESTS = [(x, y) for x in (-1.95, -0.62, 0.71) for y in (-0.86, 0.86)]


def build():
    p = m.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (2.12, -0.62, 1.38), hull, kit.aim())
    gun = kit.part('Guns', (0.2, 0, 0.26), turret, kit.recoil(0.16))

    form = [(-3.4, 1.42, 0.64, 1.16), (-2.95, 1.7, 0.56, 1.28), (-1.4, 1.84, 0.52, 1.34), (0.8, 1.82, 0.52, 1.34), (2.0, 1.52, 0.56, 1.26), (3.0, 0.94, 0.66, 1.1), (3.6, 0.3, 0.8, 0.96)]
    full = m.boat(p, form, hull, square=3.8, seams=(-2.62, 1.4))
    m.stack('Flight deck', [(1.2, 2.02, 1.74), (1.36, 2.04, 1.76), (1.4, 2.0, 1.72)], p.grip, at=(-0.62, 0, 0), square=8, parent=hull)
    m.stack('Deck edge', [(1.22, 2.0, 1.72), (1.22, 2.08, 1.8), (1.43, 2.08, 1.8), (1.43, 2.02, 1.74)], p.team, at=(-0.62, 0, 0), square=8, ring=True, parent=hull)

    # Nests: a dished ring with three clamps and a ring of small lights.
    lights, clamps = [], []
    for x, y in NESTS:
        kit.lathe('Nest', [(1.36, 0.62), (1.47, 0.6), (1.49, 0.56), (1.41, 0.5), (1.4, 0.2)], p.shell, at=(x, y, 0), axis='Z', segments=48, parent=hull)
        kit.lathe('Nest well', [(1.3, 0.49), (1.418, 0.49)], p.dark, at=(x, y, 0), axis='Z', segments=40, parent=hull)
        lights += [Matrix.Translation((x, y, 0)) @ q for q in m.ring(6, 0.585, 1.48, start=30)]
        clamps += [Matrix.Translation((x, y, 0)) @ q for q in m.ring(3, 0.52, 1.5, start=0 if y > 0 else 60)]
    m.boxes('Nest lights', (0.05, 0.09, 0.025), lights, p.beacon, bevel=0, parent=hull)
    m.boxes('Nest clamps', (0.2, 0.08, 0.08), clamps, p.alloy, bevel=0.015, parent=hull)
    drones(p, hull)
    m.boxes('Deck lines', (0.05, 0.3, 0.012), [m.place((-2.55 + i * 0.42, 0, 1.402)) for i in range(10)], p.shell, bevel=0, parent=hull)

    # Bridge to port, guns to starboard.
    m.cab(p, (2.0, 0.46, 1.2), (1.3, 1.12), hull, z=0.98, lean=0.16)
    kit.lathe('Gun ring', [(1.1, 0.5), (1.34, 0.46), (1.4, 0.42)], p.dark, at=(2.12, -0.62, 0), axis='Z', segments=40, parent=hull)
    kit.loft('Gun house', kit.curve([(-0.44, 0.16, 0.06, 0.34), (-0.2, 0.36, 0.03, 0.5), (0.16, 0.38, 0.03, 0.48), (0.42, 0.2, 0.08, 0.36)], 5), p.shell, square=2.8, parent=turret)
    kit.loft('Gun house flash', kit.curve([(-0.36, 0.2, 0.32, 0.44), (-0.14, 0.24, 0.4, 0.535), (0.1, 0.2, 0.4, 0.52)], 4), p.team, square=3, parent=turret)
    kit.box('Gun sight', (0.14, 0.12, 0.12), (0.14, 0, 0.54), p.dark, bevel=0.025, parent=turret)
    kit.box('Gun sight glass', (0.01, 0.08, 0.06), (0.214, 0, 0.55), p.beacon, bevel=0, parent=turret)
    for side in (-1, 1):
        y = side * 0.24
        kit.lathe('Gun sleeve', [(-0.1, 0.08), (0.24, 0.085), (0.3, 0.06)], p.dark, at=(0, y, 0), segments=20, parent=gun)
        kit.lathe('Barrel', [(0.2, 0.038), (1.15, 0.032), (1.16, 0.052), (1.34, 0.052), (1.35, 0.03), (1.2, 0.02)], p.alloy, at=(0, y, 0), segments=18, parent=gun)
        kit.lathe('Muzzle band', [(0.6, 0.036), (0.61, 0.05), (0.68, 0.05), (0.69, 0.036)], p.dark, at=(0, y, 0), segments=18, parent=gun)

    # Radar mast between the fans, with its yards, lights and aerials.
    kit.prism('Mast foot', [(-3.2, 1.1), (-3.05, 1.75), (-2.8, 1.75), (-2.6, 1.1)], 0.5, p.shell, bevel=0.06, taper=0.12, parent=hull)
    m.wing('Mast', [(1.6, -2.62, -3.16, 0, 0.2), (2.5, -2.76, -3.12, 0, 0.14), (3.2, -2.84, -3.08, 0, 0.1)], p.shell, upright=True, parent=hull)
    radar = m.radar(p, 'Radar', (-2.95, 0, 3.42), hull, wide=1.1, turns=0.35, post=0.24)
    m.rods('Yards', [((-2.95, -0.62, 2.72), (-2.95, 0.62, 2.72)), ((-2.95, -0.36, 2.98), (-2.95, 0.36, 2.98))], 0.022, p.alloy, hull)
    for y in (-0.6, 0.6):
        m.pipe('Aerial', [(-2.95, y, 2.72), (-2.97, y, 3.4), (-3.02, y, 3.9)], 0.008, p.dark, parent=hull)
        kit.blob('Dome', (0.22, 0.22, 0.26), (-2.95, y * 0.55, 3.08), p.shell, lumps=0, detail=3, parent=hull)
    fans = [m.ducted_fan(p, f'Fan{i}', (-3.05, side * 1.06, 1.84), 0.5, hull, turns=side * 6) for i, side in enumerate((-1, 1))]
    for side in (-1, 1):
        kit.prism('Fan pylon', [(-3.3, 1.05), (-3.22, 1.42), (-2.88, 1.42), (-2.68, 1.15)], 0.18, p.shell, y=side * 1.06, parent=hull)
        kit.prism('Rudder', [(-3.66, 1.44), (-3.74, 2.24), (-3.5, 2.24), (-3.42, 1.44)], 0.05, p.team, y=side * 1.06, bevel=0.015, parent=hull)
        m.rail(p, [(x, side * (m.deck(full, x)[0] - 0.12), m.deck(full, x)[1] - 0.03) for x in (1.62, 2.05, 2.5, 2.95)], hull, height=0.26, spacing=0.5)
        kit.box('Bow lamp', (0.2, 0.09, 0.05), (3.12, side * 0.68, 1.02), p.lamp, bevel=0.015, rot=(0, 16, side * -30), parent=hull)
        # Spare battery packs racked along the hull, and a net below the deck edge.
        for i in range(5):
            kit.box('Battery', (0.42, 0.14, 0.2), (-2.0 + i * 0.5, side * 1.9, 1.08), p.alloy if i % 2 else p.dark, bevel=0.03, parent=hull)
    m.hatch(p, (2.82, 0, 1.135), (0.4, 0.4), hull, rot=(0, 9, 0))
    return hull, turret, gun, radar, *fans


def drones(p, hull):
    """Six ring-winged drones: hub, three little rotors in shrouds, a sensor eye, and a coloured back."""
    z = 1.62
    turns = [Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians((k * 47) % 34 - 17), 4, 'Z') for k, (x, y) in enumerate(NESTS)]
    spots = [(0.27, 0), (-0.17, 0.27), (-0.17, -0.27)]
    shroud = [kit.lathe('s', [(-0.05, 0.175), (-0.04, 0.205), (0.04, 0.2), (0.06, 0.175), (0.0, 0.165)], None, at=(x, y, 0), axis='Z', segments=24, ring=True) for x, y in spots]
    kit.stamp('Drone shrouds', m.melt(*shroud), turns, p.shell, 'drone shroud', hull)
    blades = [kit.box('b', (0.33, 0.045, 0.012), (x, y, 0.01), None, bevel=0, rot=(0, 0, a + 40 * k)) for k, (x, y) in enumerate(spots) for a in (0, 90)] + [kit.lathe('h', [(-0.05, 0.03), (0.04, 0.03)], None, at=(x, y, 0), axis='Z', segments=12) for x, y in spots]
    kit.stamp('Drone rotors', m.melt(*blades), turns, p.dark, 'drone rotor', hull)
    kit.stamp('Drone back', m.melt(kit.loft('t', kit.curve([(-0.24, 0.05, 0.0, 0.08), (-0.05, 0.12, -0.03, 0.14), (0.16, 0.08, -0.02, 0.1), (0.24, 0.02, 0.0, 0.05)], 4), None, square=2.4, around=20)), turns, p.team, 'drone back', hull)
    kit.stamp('Drone belly', m.melt(kit.blob('d', (0.3, 0.2, 0.18), (0, 0, -0.06), None, lumps=0, detail=2)), turns, p.dark, 'drone belly', hull)


if __name__ == '__main__':
    kit.preview(build, 'petrel', turn=-14)
