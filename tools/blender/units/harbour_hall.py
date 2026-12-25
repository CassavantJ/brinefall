"""Harbour Hall, the Meridian Compact's headquarters.

A glass hall with five tall white shells set round it like sails turning on one wind, a slipway
running out from under them with a launch on it, and a harbour light at the corner of the quay.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m

AT = (1.5, 0.0)
# Where each one faces, its height, and half its spread in degrees. The front pair leave room for the door.
SAILS = [(0, 12.4, 41), (66, 11.2, 40), (126, 8.8, 35), (232, 9.4, 35), (294, 11.8, 40)]


def sail(face, high, wide, u, v, out=0.0):
    """A point on a sail: u across it from 0 to 1, v up it. Out pushes it off the surface."""
    spread = wide * max(0.0, 1 - v ** 1.7) ** 0.72
    angle = math.radians(face + (2 * u - 1) * spread + 30 * v ** 1.5)
    # One edge stands further out than the other, so that each sail tucks behind the next.
    r = 1.0 + (4.55 + 1.15 * u - 1.0) * max(0.0, 1 - v ** 2.3) + 0.35 * math.sin(math.pi * u) * (1 - v) + out
    foot = 0.55 + 2.5 * math.sin(math.pi * u) ** 0.7
    return (AT[0] + r * math.cos(angle), AT[1] + r * math.sin(angle), foot + (high - foot) * v)


def build():
    p = m.paints()
    hull = kit.part('Hull')
    m.quay(p, 4, hull)
    at = (*AT, 0)
    centre = Matrix.Translation(at)

    # The hall: a stepped glass dome on a round floor, with lit storeys, mullions and hoops.
    kit.lathe('Terrace', [(0.28, 6.05), (0.44, 6.03), (0.46, 5.75), (0.62, 5.73)], p.concrete, at=at, axis='Z', segments=96, parent=hull)
    glass = [(0.6, 4.2), (3.4, 4.2), (5.2, 3.75), (6.7, 2.85), (7.7, 1.7), (8.1, 0.7)]
    skin = kit.curve(glass, 5)
    kit.lathe('Hall glass', skin, p.glass, at=at, axis='Z', segments=72, parent=hull)
    for z, r in ((1.35, 4.2), (3.0, 4.2), (4.55, 3.95)):
        spots = m.ring(36, r + 0.0, z, start=5)
        m.boxes('Lit rooms', (0.05, 0.6, 0.85), [centre @ q for i, q in enumerate(spots) if (i * 5 + round(z)) % 7 not in (1, 4)], p.window, bevel=0.02, parent=hull)
    for i in range(24):
        a = math.tau * i / 24
        m.pipe('Mullion', [(AT[0] + (r + 0.03) * math.cos(a), AT[1] + (r + 0.03) * math.sin(a), z) for z, r in skin[::2]], 0.055, p.shell, parent=hull, smooth=False)
    for z, r in ((2.1, 4.24), (3.75, 4.17), (5.2, 3.79), (6.7, 2.9)):
        kit.lathe('Storey', [(z - 0.09, r - 0.06), (z - 0.09, r + 0.1), (z + 0.09, r + 0.1), (z + 0.09, r - 0.06)], p.shell, at=at, axis='Z', segments=72, parent=hull, ring=True)
    kit.lathe('Oculus', [(7.9, 0.95), (8.15, 0.98), (8.3, 0.8), (8.45, 0.3)], p.brass, at=at, axis='Z', segments=40, parent=hull)

    # Sails: thick white shells with a coloured leading edge, battens, and shoes where they land.
    us = [i / 14 for i in range(15)]
    vs = [0, 0.05, 0.12, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.78, 0.86, 0.92, 0.97, 0.995]
    for face, high, wide in SAILS:
        m.sheet('Sail', [[sail(face, high, wide, u, v) for u in us[:12]] for v in vs], p.shell, thick=0.16, parent=hull)
        m.sheet('Leading band', [[sail(face, high, wide, u, v) for u in us[11:]] for v in vs], p.team, thick=0.17, parent=hull)
        m.pipe('Sail edge', [sail(face, high, wide, 1.0, v, 0.0) for v in vs], 0.13, p.shell, parent=hull, smooth=False)
        m.pipe('Sail luff', [sail(face, high, wide, 0.0, v, 0.0) for v in vs], 0.11, p.shell, parent=hull, smooth=False)
        m.pipe('Sail foot', [sail(face, high, wide, u, 0.0) for u in us], 0.12, p.shell, parent=hull, smooth=False)
        for v in (0.2, 0.36, 0.52, 0.68, 0.82):
            m.pipe('Batten', [sail(face, high, wide, u, v, 0.085) for u in us[:12]], 0.025, p.alloy, parent=hull, smooth=False)
        for u in (0.0, 1.0):
            x, y, z = sail(face, high, wide, u, 0)
            kit.lathe('Sail shoe', [(0.3, 0.46), (0.5, 0.44), (0.66, 0.26), (0.78, 0.2)], p.alloy, at=(x, y, 0), axis='Z', segments=28, parent=hull)
        x, y, z = sail(face, high, wide, 0.5, 0.995)
        kit.lathe('Sail pin', [(-0.3, 0.12), (0.0, 0.1), (0.5, 0.03)], p.brass, at=(x, y, z), axis='Z', segments=16, parent=hull)
        # Struts from the hall to the back of each sail.
        m.rods('Sail struts', [(sail(face, high, wide, u, v, -0.05), (AT[0] + r * math.cos(math.radians(face + d)), AT[1] + r * math.sin(math.radians(face + d)), z)) for u, v, r, d, z in ((0.3, 0.22, 4.2, -8, 3.7), (0.7, 0.22, 4.2, 14, 3.7), (0.5, 0.5, 2.8, 14, 6.6))], 0.06, p.alloy, hull)

    # Way in, between the two front sails: a canopied stair, doors, and flags of light in the paving.
    front = AT[0] - 4.25
    kit.box('Lobby', (1.5, 2.3, 2.5), (front - 0.45, 0, 1.85), p.shell, bevel=0.2, parent=hull)
    m.boxes('Lobby doors', (0.08, 0.8, 1.9), [m.place((front - 1.2, s * 0.44, 1.6)) for s in (-1, 1)], p.team, bevel=0.04, parent=hull)
    m.boxes('Lobby panes', (0.1, 0.4, 1.0), [m.place((front - 1.21, s * 0.44, 1.8)) for s in (-1, 1)], p.window, bevel=0.03, parent=hull)
    m.sheet('Lobby canopy', [[(front - 0.6 - 1.5 * v, y, 3.25 + 0.3 * math.cos(y * 0.95) + 0.2 * v) for y in (-1.6, -1.2, -0.8, -0.4, 0, 0.4, 0.8, 1.2, 1.6)] for v in (0, 0.35, 0.7, 1)], p.shell, thick=0.1, parent=hull)
    m.boxes('Canopy light', (0.9, 0.12, 0.04), [m.place((front - 1.45, y, 3.32), (0, 0, 0)) for y in (-0.6, 0.6)], p.lamp, bevel=0.01, parent=hull)
    m.boxes('Lobby steps', (0.4, 2.7, 0.16), [m.place((front - 1.4 - i * 0.36, 0, 0.56 - i * 0.12)) for i in range(2)], p.concrete, bevel=0.025, parent=hull)
    m.boxes('Path lights', (0.28, 0.1, 0.03), [m.place((-7.0 + i * 0.7, s * 1.0, 0.315)) for i in range(5) for s in (-1, 1)], p.beacon, bevel=0.01, parent=hull)
    m.boxes('Path inlay', (0.5, 1.5, 0.02), [m.place((-6.85 + i * 0.75, 0, 0.31)) for i in range(4)], p.team, bevel=0, parent=hull)

    # Slipway on the left: a flooded cut between walls, rails, winch, and a launch half out of it.
    y0 = 4.75
    kit.box('Slip water', (4.6, 2.5, 0.06), (-5.35, y0, 0.33), p.water, bevel=0.01, parent=hull)
    kit.prism('Slip ramp', [(-5.6, 0.3), (-2.2, 1.05), (-1.8, 1.05), (-1.8, 0.3)], 2.5, p.concrete, y=y0, bevel=0.02, parent=hull)
    for s in (-1, 1):
        kit.prism('Slip wall', [(-7.6, 0.28), (-7.6, 0.62), (-4.6, 0.72), (-1.7, 1.25), (-1.7, 0.28)], 0.26, p.shell, y=y0 + s * 1.38, bevel=0.05, parent=hull)
        m.rods('Slip rail', [((-7.4, y0 + s * 0.55, 0.28), (-1.9, y0 + s * 0.55, 1.2))], 0.05, p.alloy, hull)
        m.boxes('Slip lights', (0.16, 0.12, 0.08), [m.place((-7.2 + i * 1.0, y0 + s * 1.38, 0.68 + 0.012 * i + 0.11 * max(0, i - 3))) for i in range(6)], p.beacon, bevel=0.015, parent=hull)
    m.boxes('Slip sleepers', (0.2, 1.9, 0.07), [m.place((-5.3 + i * 0.5, y0, 0.42 + i * 0.105), (0, -12.4, 0)) for i in range(7)], p.teak, bevel=0.015, parent=hull)
    boat = m.frame((-4.6, y0, 0.72), (0, 9.6, 180), hull)
    form = [(-1.7, 0.56, 0.1, 0.72), (-1.2, 0.72, 0.0, 0.8), (0.1, 0.78, -0.04, 0.86), (1.2, 0.5, 0.06, 0.88), (2.0, 0.1, 0.36, 0.88)]
    launch = kit.loft('Launch', kit.curve(form, 7), p.shell, square=2.7, around=44)
    m.carve(launch, m.stack('Launch well', [(0.35, 0.62, 0.4), (1.2, 0.72, 0.52)], p.teak, at=(-0.85, 0, 0), square=3))
    launch.parent = boat
    kit.loft('Launch stripe', kit.curve([(x, w + 0.014, lo + (hi - lo) * 0.52, lo + (hi - lo) * 0.76) for x, w, lo, hi in form[:-1]] + [(1.85, 0.21, 0.56, 0.72)], 6), p.team, square=5, parent=boat)
    m.cab(p, (0.35, 0, 0.78), (0.95, 0.9), boat, z=0.7)
    kit.box('Launch thwart', (0.24, 0.9, 0.05), (-1.0, 0, 0.66), p.teak, bevel=0.015, parent=boat)
    kit.lathe('Winch', [(-0.5, 0.36), (-0.44, 0.36), (-0.43, 0.22), (0.43, 0.22), (0.44, 0.36), (0.5, 0.36)], p.dark, at=(-1.45, y0, 1.35), axis='Y', segments=32, parent=hull)
    kit.box('Winch bed', (0.8, 1.4, 0.75), (-1.4, y0, 0.68), p.shell, bevel=0.06, parent=hull)
    m.pipe('Winch cable', [(-1.6, y0, 1.2), (-2.88, y0, 1.12)], 0.02, p.dark, parent=hull, smooth=False)

    # A jib crane beside the slip.
    crane = kit.part('Crane', (-3.35, 6.85, 2.9), hull, kit.sway('Z', 24, 0.045))
    kit.lathe('Crane post', [(0.3, 0.42), (0.5, 0.4), (0.7, 0.26), (2.6, 0.22), (2.75, 0.34), (2.9, 0.34)], p.shell, at=(-3.35, 6.85, 0), axis='Z', segments=32, parent=hull)
    kit.box('Crane head', (0.8, 0.62, 0.5), (0.1, 0, 0.25), p.team, bevel=0.08, parent=crane)
    m.rods('Jib', [((-0.2, s * 0.18, 0.4), (-2.3, -1.1 + s * 0.06, 1.7)) for s in (-1, 1)] + [((-0.2, 0, 0.1), (-2.3, -1.1, 1.6)), ((0.3, 0, 0.5), (0.2, 0, 1.6)), ((0.2, 0, 1.6), (-2.3, -1.1, 1.7))], 0.05, p.alloy, crane)
    kit.box('Crane weight', (0.5, 0.5, 0.42), (0.65, 0.2, 0.25), p.dark, bevel=0.06, parent=crane)
    m.pipe('Crane fall', [(-2.3, -1.1, 1.65), (-2.3, -1.1, 0.1)], 0.018, p.dark, parent=crane, smooth=False)
    kit.box('Crane hook', (0.2, 0.2, 0.3), (-2.3, -1.1, 0.0), p.team, bevel=0.05, parent=crane)

    # The harbour light on the right: a banded tower, gallery, and a lamp whose lens sweeps round.
    lx, ly = -5.55, -5.55
    kit.lathe('Light foot', [(0.28, 1.6), (0.7, 1.55), (0.8, 1.3), (1.1, 1.22)], p.concrete, at=(lx, ly, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Light tower', [(1.05, 1.12), (2.0, 0.92), (4.0, 0.72), (6.2, 0.62), (6.5, 0.72)], p.shell, at=(lx, ly, 0), axis='Z', segments=48, parent=hull)
    for z, r0, r1 in ((2.3, 0.885, 0.795), (4.7, 0.69, 0.655)):
        kit.lathe('Light band', [(z, r0 - 0.02), (z + 0.01, r0 + 0.012), (z + 0.9, r1 + 0.012), (z + 0.91, r1 - 0.02)], p.team, at=(lx, ly, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Light gallery', [(6.4, 0.7), (6.5, 1.12), (6.6, 1.18), (6.72, 1.18), (6.76, 1.1)], p.shell, at=(lx, ly, 0), axis='Z', segments=48, parent=hull)
    m.rail(p, [(lx + 1.08 * math.cos(a), ly + 1.08 * math.sin(a), 6.74) for a in (math.tau * i / 20 for i in range(21))], hull, height=0.5, spacing=0.5, thick=0.022)
    kit.box('Light door', (0.1, 0.62, 1.2), (lx - 1.0, ly, 1.62), p.team, bevel=0.04, rot=(0, 10, 0), parent=hull)
    m.ports(p, 'Light port', [(lx - 0.76, ly, 4.0), (lx - 0.7, ly, 5.95)], 0.14, (-1, 0, 0.08), hull)
    m.rods('Lantern bars', [((lx + 0.62 * math.cos(a), ly + 0.62 * math.sin(a), 6.7), (lx + 0.62 * math.cos(a), ly + 0.62 * math.sin(a), 7.95)) for a in (math.tau * i / 8 for i in range(8))], 0.035, p.shell, hull)
    kit.lathe('Lantern roof', [(7.9, 0.7), (7.96, 0.8), (8.05, 0.78), (8.4, 0.4), (8.55, 0.16), (8.62, 0.16), (8.66, 0.04)], p.team, at=(lx, ly, 0), axis='Z', segments=40, parent=hull)
    m.pipe('Lantern rod', [(lx, ly, 8.6), (lx, ly, 9.4)], 0.025, p.brass, parent=hull, smooth=False)
    light = kit.part('Light', (lx, ly, 7.32), hull, kit.spin('Z', 0.12))
    kit.lathe('Light core', [(-0.5, 0.2), (-0.3, 0.3), (0.3, 0.3), (0.5, 0.2)], kit.glow('Harbour light', 'ffe3a8', 5), axis='Z', segments=32, parent=light)
    for a in (0, 180):
        f = m.frame((0, 0, 0), (0, 0, a), light)
        kit.lathe('Light lens', [(0.28, 0.4), (0.36, 0.36), (0.44, 0.2), (0.46, 0.04)], p.lens, segments=36, parent=f)
        for r in (0.18, 0.29, 0.41):
            kit.lathe('Light came', [(0.3, r - 0.015), (0.47 - r * 0.25, r - 0.015), (0.47 - r * 0.25, r + 0.015), (0.3, r + 0.015)], p.brass, segments=36, parent=f, ring=True)
    kit.lathe('Light table', [(-0.6, 0.45), (-0.5, 0.45)], p.brass, axis='Z', segments=32, parent=light)

    # Behind and beside: radar mast, a service block, moored buoys, drums, crates and lamps.
    kit.lattice('Mast', (6.75, -6.3, 0.3), (6.75, -6.3, 8.2), 1.0, 0.3, p.alloy, bays=9, thick=0.05, parent=hull)
    radar = m.radar(p, 'Radar', (6.75, -6.3, 8.7), hull, wide=1.7, turns=0.25, post=0.5)
    m.stack('Service block', [(0.3, 1.3, 1.15), (2.3, 1.25, 1.1), (2.42, 1.38, 1.22), (2.55, 1.36, 1.2)], p.shell, at=(6.0, 6.05, 0), square=6, parent=hull)
    m.stack('Service roof', [(2.5, 1.2, 1.05), (2.6, 1.2, 1.05)], p.team, at=(6.0, 6.05, 0), square=6, parent=hull)
    m.vents(p, (6.0, 6.05, 2.62), 7, 1.0, hull, pitch=0.18)
    for i, (x, y) in enumerate(((-0.9, -6.9), (0.1, -6.9), (1.1, -6.9))):
        paint = (p.team, p.brass, p.team)[i]
        kit.lathe('Buoy', [(0.3, 0.3), (0.38, 0.42), (0.85, 0.42), (0.98, 0.26), (1.5, 0.1), (1.62, 0.1)], paint, at=(x, y, 0), axis='Z', segments=28, parent=hull)
        m.beacon(p, (x, y, 1.62), hull, size=0.05)
    m.drum(p, (-3.0, -6.6, 0.98), 0.7, 0.8, hull, cable=p.rubber)
    m.boxes('Crates', (0.8, 0.7, 0.6), [m.place(q, (0, 0, a)) for q, a in (((-6.9, -2.9, 0.6), 12), ((-6.8, -2.0, 0.6), -6), ((-6.85, -2.5, 1.2), 28), ((2.6, -6.95, 0.6), 5))], p.teak, bevel=0.03, parent=hull)
    m.bollards(p, [(-7.2, y, 0.3) for y in (-4.0, 2.6)] + [(x, -7.35, 0.3) for x in (-3.9, 3.6, 5.2)] + [(x, 7.3, 0.3) for x in (0.2, 2.6, 4.4)], hull, size=0.15)
    for q, arm in (((-7.1, -1.55, 0.3), (0.5, 0.2)), ((-7.1, 1.55, 0.3), (0.5, -0.2)), ((-4.0, -4.6, 0.3), (0.4, 0.4))):
        m.lamppost(p, q, hull, tall=2.9, arm=arm)
    return hull, crane, light, radar


if __name__ == '__main__':
    kit.preview(build, 'harbour_hall', building=True)
