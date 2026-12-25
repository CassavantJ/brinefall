"""Breakwater, the Meridian Compact's capital hovercraft.

A harbour wall that goes to sea: the bow is a curved, overhanging sea wall set with five horns that
throw up standing water, sheltering a two-gun turret, a glass bridge and three great fans.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m


def wall(angle, out, z):
    """A point on the sea wall: degrees round the bow, metres out from its foot, and height."""
    a = math.radians(angle)
    return (2.75 + (2.72 + out) * math.cos(a) ** 0.92, (2.74 + out) * math.sin(a), z)


PROFILE = [(0.0, 0.95), (-0.12, 1.33), (-0.17, 1.72), (-0.12, 2.1), (0.04, 2.45), (0.32, 2.74), (0.5, 2.85)]


def build():
    p = m.paints()
    hull = kit.part('Hull')
    turret = kit.part('Turret', (1.35, 0, 2.62), hull, kit.aim())
    guns = [kit.part(f'Gun{i}', (1.15, side * 0.42, 0.6), turret, kit.recoil(0.5)) for i, side in enumerate((-1, 1))]

    form = [(-5.7, 2.1, 0.98, 1.72), (-5.1, 2.5, 0.84, 1.94), (-2.6, 2.76, 0.76, 2.1), (1.5, 2.72, 0.76, 2.1), (3.5, 2.36, 0.8, 2.0), (4.6, 1.72, 0.9, 1.86), (5.25, 0.9, 1.05, 1.66)]
    full = m.boat(p, form, hull, square=4.2, seams=(-3.7, -0.7, 2.9), out=0.2, low=0.52, top=1.08, finger=0.17)

    # The sea wall, its coloured face, buttresses behind and the wave horns through it.
    spread = range(-66, 67, 6)
    m.sheet('Sea wall', [[wall(a, out, z - 0.55 * (abs(a) / 66) ** 3 * max(0, z - 1.4)) for a in spread] for out, z in kit.curve(PROFILE, 3)], p.shell, thick=0.17, parent=hull)
    for lo, hi in ((-60, -36), (-30, -6), (6, 30), (36, 60)):
        m.sheet('Wall panel', [[wall(lo + (hi - lo) * i / 6, out + 0.1, z - 0.55 * (abs(lo + (hi - lo) * i / 6) / 66) ** 3 * max(0, z - 1.4)) for i in range(7)] for out, z in kit.curve(PROFILE, 3)[8:17]], p.team, thick=0.05, parent=hull)
    m.pipe('Wall lip', [wall(a, 0.54, 2.86 - 0.79 * (abs(a) / 66) ** 3) for a in spread], 0.085, p.alloy, parent=hull, smooth=False)
    for a in (-55, -33, -11, 11, 33, 55):
        f = m.frame((*wall(a, 0, 0)[:2], 0), (0, 0, a), hull)
        kit.prism('Buttress', [(-0.95, 1.7), (-0.3, 2.45 - 0.3 * (abs(a) / 55) ** 3), (-0.06, 2.3 - 0.3 * (abs(a) / 55) ** 3), (-0.12, 1.5)], 0.12, p.shell, bevel=0.03, parent=f)
    for a in (-48, -24, 0, 24, 48):
        f = m.frame(wall(a, -0.12, 1.86 - 0.08 * abs(a) / 48), (0, 0, a), hull)
        kit.lathe('Horn', [(-0.1, 0.2), (0.1, 0.22), (0.2, 0.3), (0.4, 0.42), (0.44, 0.42), (0.42, 0.37), (0.2, 0.2)], p.alloy, segments=36, parent=f)
        kit.lathe('Horn glow', [(0.2, 0.2), (0.24, 0.2)], p.brine, segments=28, parent=f)
        kit.lathe('Horn ring', [(0.27, 0.3), (0.3, 0.29), (0.31, 0.27), (0.28, 0.27)], p.beacon, segments=28, parent=f, ring=True)
        kit.lathe('Horn driver', [(-0.62, 0.14), (-0.58, 0.24), (-0.2, 0.26), (-0.12, 0.2)], p.dark, segments=28, parent=f)
        for k in range(2):
            kit.lathe('Driver fin', [(-0.52 + k * 0.1, 0.24), (-0.51 + k * 0.1, 0.3), (-0.48 + k * 0.1, 0.3), (-0.47 + k * 0.1, 0.24)], p.brass, segments=20, parent=f)

    # Turret.
    kit.lathe('Barbette', [(-0.62, 1.62), (-0.3, 1.56), (-0.12, 1.5), (0.0, 1.44), (0.04, 1.36)], p.dark, at=(1.35, 0, 2.62), axis='Z', segments=64, parent=hull)
    shape = [(-1.7, 0.4, 0.2, 0.62), (-1.3, 0.95, 0.08, 0.86), (-0.3, 1.32, 0.05, 1.04), (0.7, 1.14, 0.05, 0.96), (1.35, 0.72, 0.12, 0.72)]
    turned = kit.curve(shape, 7)
    kit.loft('Turret shell', turned, p.shell, square=2.8, around=56, parent=turret)
    kit.loft('Turret crown', kit.curve([(-1.45, 0.42, 0.6, 0.82), (-0.9, 0.62, 0.7, 1.0), (-0.2, 0.56, 0.8, 1.075), (0.3, 0.36, 0.8, 1.04)], 6), p.team, square=3.2, parent=turret)
    kit.loft('Turret window', kit.curve([(0.42, 0.42, 0.72, 1.05), (0.85, 0.44, 0.6, 0.97), (1.2, 0.34, 0.5, 0.8)], 5), p.glass, square=2.5, parent=turret)
    m.seam('Turret gap', turned, -0.62, p.dark, turret, square=2.8)
    m.beacon(p, (-0.95, 0.72, 0.9), turret, size=0.05)
    for side, gun in zip((-1, 1), guns):
        kit.lathe('Sleeve', [(-0.2, 0.2), (0.0, 0.25), (0.8, 0.17), (0.86, 0.13)], p.shell, segments=32, parent=gun)
        kit.lathe('Barrel', [(0.6, 0.1), (2.7, 0.08), (2.72, 0.125), (3.2, 0.125), (3.23, 0.1), (3.23, 0.06), (2.8, 0.055)], p.alloy, segments=28, parent=gun)
        for k in range(4):
            kit.lathe('Cooling fin', [(1.05 + k * 0.17, 0.1), (1.06 + k * 0.17, 0.145), (1.12 + k * 0.17, 0.145), (1.13 + k * 0.17, 0.1)], p.dark, segments=28, parent=gun)
        kit.box('Turret hatch', (0.5, 0.42, 0.05), (-0.75, side * 0.86, 0.83), p.dark, bevel=0.018, rot=(side * -24, 0, 0), parent=turret)
        m.pipe('Turret rail', [(-1.3, side * 0.86, 0.72), (-1.3, side * 0.96, 0.95), (-0.2, side * 1.2, 1.02), (-0.1, side * 1.2, 0.85)], 0.018, p.alloy, parent=turret, smooth=False)

    # Deckhouse and glass bridge, stepped aft, with wings over the side decks.
    at = (-2.35, 0, 0)
    m.stack('Deckhouse', [(1.95, 1.7, 1.72), (3.13, 1.6, 1.6), (3.24, 1.72, 1.72), (3.32, 1.7, 1.7)], p.shell, at=at, square=5, around=56, parent=hull)
    panes = [m.place((-3.35 + i * 0.5, s * 1.64, 2.66), (s * 5.8, 0, 0)) for i in range(5) for s in (-1, 1)]
    m.boxes('Deckhouse window frames', (0.44, 0.08, 0.38), panes, p.dark, bevel=0.012, parent=hull)
    m.boxes('Deckhouse windows', (0.35, 0.1, 0.29), panes, p.window, bevel=0.006, parent=hull)
    m.cab(p, (-2.05, 0, 3.3), (2.2, 2.5), hull, z=1.16, square=3.4, lean=0.12)
    m.boxes('Bridge wings', (0.62, 0.72, 0.07), [m.place((-1.75, s * 1.62, 3.33)) for s in (-1, 1)], p.shell, bevel=0.02, parent=hull)
    for s in (-1, 1):
        m.rail(p, [(-2.05, s * 1.96, 3.36), (-1.46, s * 1.96, 3.36), (-1.46, s * 1.4, 3.36)], hull, height=0.4)
        m.beacon(p, (-1.6, s * 1.86, 3.36), hull, size=0.05)
    m.wing('Mast', [(3.9, -2.55, -3.35, 0, 0.3), (4.9, -2.8, -3.3, 0, 0.2), (5.6, -2.94, -3.24, 0, 0.13)], p.shell, upright=True, parent=hull)
    radar = m.radar(p, 'Radar', (-3.08, 0, 5.85), hull, wide=1.5, turns=0.3, post=0.3)
    m.rods('Yards', [((-3.05, -0.95, 5.02), (-3.05, 0.95, 5.02)), ((-3.05, -0.55, 5.35), (-3.05, 0.55, 5.35))], 0.03, p.alloy, hull)
    for y in (-0.92, 0.92):
        m.pipe('Aerial', [(-3.05, y, 5.02), (-3.08, y, 5.9), (-3.16, y, 6.6)], 0.011, p.dark, parent=hull)
        kit.blob('Dome', (0.36, 0.36, 0.42), (-3.05, y * 0.55, 5.24), p.shell, lumps=0, detail=3, parent=hull)
    kit.box('Pennant', (0.75, 0.015, 0.34), (-3.62, 0, 5.05), p.team, bevel=0, rot=(0, -6, 0), parent=hull)

    # Three fans astern on a shared fairing, with rudders.
    fans = []
    kit.loft('Engine fairing', kit.curve([(-5.55, 1.7, 1.5, 2.1), (-5.0, 2.05, 1.5, 2.42), (-4.35, 1.95, 1.6, 2.44), (-3.9, 1.5, 1.7, 2.2)], 5), p.shell, square=4, around=56, parent=hull)
    for i, (y, z, r) in enumerate(((-1.62, 3.18, 0.86), (0, 3.3, 0.7), (1.62, 3.18, 0.86))):
        fans.append(m.ducted_fan(p, f'Fan{i}', (-5.1, y, z), r, hull, turns=(-4, 5, 4)[i], count=9))
        kit.prism('Fan pylon', [(-5.5, 1.9), (-5.4, 2.5), (-4.8, 2.5), (-4.3, 2.1)], 0.3, p.shell, y=y, bevel=0.05, parent=hull)
        kit.prism('Rudder', [(-6.0, z - 0.75), (-6.08, z + 0.8), (-5.74, z + 0.8), (-5.66, z - 0.75)], 0.07, p.team, y=y, bevel=0.02, parent=hull)
        m.vents(p, (-4.28, y * 0.75, 2.42), 5, 0.7, hull, pitch=0.12, rot=(0, 8, 0))

    # Side decks: rails, hatches, a launch in davits, life rings, lamps, cable reels.
    for s in (-1, 1):
        m.rail(p, [(x, s * (m.deck(full, x)[0] - 0.12), m.deck(full, x)[1] - 0.03) for x in (-4.4, -3.6, -2.8, -2.0, -1.2, -0.4, 0.4, 1.2, 2.0, 2.8)], hull, height=0.46, spacing=0.8, thick=0.017)
        m.hatch(p, (-0.1, s * 2.02, 2.1), (0.66, 0.56), hull)
        m.vents(p, (0.62, s * 2.2, 2.09), 4, 0.42, hull, pitch=0.13)
        for x in (-3.9, 2.55):
            kit.lathe('Life ring', [(-0.04, 0.17), (0, 0.24), (0.04, 0.17), (0, 0.12)], p.team, at=(x, s * 2.52, 2.32), axis='Y', segments=28, parent=hull, ring=True)
        kit.box('Cleat', (0.36, 0.08, 0.09), (3.1, s * 2.2, 2.08), p.alloy, bevel=0.03, parent=hull)
        for x in (-4.3, -1.2, 1.6):
            kit.box('Fender', (0.95, 0.16, 0.24), (x, s * 2.76, 1.72), p.rubber, bevel=0.07, parent=hull)
        m.ports(p, 'Port', [(x, s * 2.735, 1.28) for x in (-3.4, -2.8, -2.2, -0.2, 0.4)], 0.085, (0, s, 0), hull)
    launch = m.frame((-2.7, -2.24, 2.42), (0, 0, 0), hull)
    kit.loft('Launch', kit.curve([(-0.95, 0.24, 0.0, 0.3), (-0.3, 0.32, -0.06, 0.34), (0.5, 0.26, -0.03, 0.34), (1.0, 0.04, 0.16, 0.34)], 5), p.shell, square=2.6, parent=launch)
    kit.loft('Launch cover', kit.curve([(-0.85, 0.2, 0.26, 0.36), (-0.2, 0.27, 0.28, 0.44), (0.5, 0.2, 0.28, 0.4)], 4), p.team, square=2.6, parent=launch)
    for x in (-0.6, 0.55):
        m.pipe('Davit', [(x, 0.45, -0.35), (x, 0.44, 0.5), (x, 0.25, 0.78), (x, 0.0, 0.72), (x, 0, 0.4)], 0.035, p.alloy, parent=launch)
    kit.lathe('Cable reel', [(-0.3, 0.3), (-0.26, 0.3), (-0.25, 0.2), (0.25, 0.2), (0.26, 0.3), (0.3, 0.3)], p.dark, at=(-3.2, 2.12, 2.42), axis='X', segments=32, parent=hull)
    m.hatch(p, (3.35, 0, 2.02), (0.7, 0.7), hull)
    return hull, turret, *guns, radar, *fans


if __name__ == '__main__':
    kit.preview(build, 'breakwater', turn=-14)
