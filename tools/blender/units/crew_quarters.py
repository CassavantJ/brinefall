"""Crew Quarters, the Meridian Compact's barracks.

A liner's deckhouse set down on a quay: three white decks stepped back like stairs, teak underfoot,
striped awnings for the off watch, and a basin with a dinghy tied to a little jetty.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import meridian as m


def awning(p, a, b, out, drop, parent, stripes=9):
    """A scalloped cloth from wall line a-b, reaching out along -X, in stripes."""
    (x, y0, z), (_, y1, _) = a, b
    for paint, first in ((p.team, 0), (p.shell, 1)):
        for i in range(first, stripes, 2):
            t0, t1 = i / stripes, (i + 1) / stripes
            rows = [[(x - out * v, y0 + (y1 - y0) * (t0 + (t1 - t0) * u), z - drop * v ** 1.5 - 0.05 * math.sin(math.pi * u) * v) for u in (0, 0.5, 1)] for v in (0, 0.25, 0.5, 0.75, 1)]
            rows.append([(q[0] - 0.01, q[1], q[2] - 0.16 + (0.07 if k != 1 else 0)) for k, q in enumerate(rows[-1])])
            m.sheet('Awning', rows, paint, thick=0.025, parent=parent)
    m.rods('Awning poles', [((x - out, y, z - drop), (x - out, y, z - 2.0)) for y in (y0, (y0 + y1) / 2, y1)] + [((x - out, y0, z - drop), (x - out, y1, z - drop))], 0.03, p.alloy, parent)


def build():
    p = m.paints()
    hull = kit.part('Hull')
    half = m.quay(p, 2, hull)

    # Three decks. Each is a rounded house, a window band, and an overhanging teak deck above.
    decks = [((0.75, 0.15), 2.75, 3.2, 0.3, 2.3), ((1.25, -0.2), 2.15, 2.5, 2.3, 4.2), ((1.6, 0.35), 1.45, 1.5, 4.2, 5.9)]
    for k, ((x, y), a, b, lo, hi) in enumerate(decks):
        m.stack('Deckhouse', [(lo, a, b), (hi - 0.16, a - 0.05, b - 0.05)], p.shell, at=(x, y, 0), square=7, around=72, parent=hull)
        m.stack('Deck edge', [(hi - 0.2, a - 0.05, b - 0.05), (hi - 0.16, a + 0.2, b + 0.2), (hi - 0.02, a + 0.22, b + 0.22), (hi, a + 0.18, b + 0.18)], p.shell, at=(x, y, 0), square=7, around=72, parent=hull)
        m.stack('Deck', [(hi - 0.05, a + 0.12, b + 0.12), (hi + 0.015, a + 0.12, b + 0.12)], p.teak, at=(x, y, 0), square=7, around=72, parent=hull)
        m.stack('Deck band', [(hi - 0.13, a + 0.2, b + 0.2), (hi - 0.13, a + 0.235, b + 0.235), (hi - 0.05, a + 0.235, b + 0.235), (hi - 0.05, a + 0.2, b + 0.2)], p.team, at=(x, y, 0), square=7, around=72, ring=True, parent=hull)
        m.stack('Skirting', [(lo, a + 0.03, b + 0.03), (lo + 0.18, a + 0.03, b + 0.03), (lo + 0.2, a, b)], p.dark, at=(x, y, 0), square=7, around=72, parent=hull)
        # Cabin windows: rounded, lit in some rooms and dark in others, on all four sides.
        mid = (lo + hi) / 2 + 0.12
        spots = [((x - a, y + b * f, mid), 0) for f in (-0.72, -0.36, 0.36, 0.72)] + [((x + a, y + b * f, mid), 0) for f in (-0.6, 0, 0.6)]
        spots += [((x + a * f, y + s * b, mid), 90) for s in (-1, 1) for f in (-0.66, -0.22, 0.22, 0.66)]
        frames = [m.place(q, (0, 0, r)) for q, r in spots]
        m.boxes('Window frame', (0.1, 0.66, 0.8), frames, p.alloy, bevel=0.03, parent=hull)
        lit = [f for i, f in enumerate(frames) if (i * 7 + k * 3) % 5 < 3]
        m.boxes('Lit window', (0.14, 0.52, 0.66), lit, p.window, bevel=0.03, parent=hull)
        m.boxes('Dark window', (0.14, 0.52, 0.66), [f for f in frames if f not in lit], p.glass, bevel=0.03, parent=hull)
        m.boxes('Window bar', (0.17, 0.035, 0.68), frames, p.shell, bevel=0.008, parent=hull)

    # Rails round the terraces.
    m.rail(p, [(-1.0, 3.35, 2.31), (-2.02, 3.3, 2.31), (-2.12, 3.1, 2.31), (-2.12, 0.62, 2.31)], hull, height=0.62, spacing=0.6, thick=0.024)
    m.rail(p, [(-2.12, -0.3, 2.31), (-2.12, -2.8, 2.31), (-2.0, -3.05, 2.31), (3.4, -3.1, 2.31)], hull, height=0.62, spacing=0.6, thick=0.024)
    m.rail(p, [(3.4, 2.35, 4.21), (-0.85, 2.35, 4.21), (-0.98, 2.2, 4.21), (-0.98, -2.6, 4.21), (-0.85, -2.76, 4.21), (3.3, -2.76, 4.21)], hull, height=0.62, spacing=0.6, thick=0.024)

    # Front door under a white porch, with steps, and a stair up to the first terrace.
    kit.box('Porch', (0.5, 1.25, 1.85), (-2.1, 0.15, 1.2), p.shell, bevel=0.12, parent=hull)
    kit.box('Door', (0.06, 0.74, 1.42), (-2.36, 0.15, 1.05), p.team, bevel=0.05, parent=hull)
    m.ports(p, 'Door light', [(-2.4, 0.15, 1.42)], 0.13, (-1, 0, 0), hull)
    kit.box('Porch lamp', (0.05, 0.5, 0.07), (-2.37, 0.15, 1.94), p.lamp, bevel=0.015, parent=hull)
    m.boxes('Steps', (0.34, 1.3, 0.12), [m.place((-2.62, 0.15, 0.36))], p.teak, bevel=0.02, parent=hull)
    m.stairs(p, (-2.6, -2.95, 0.3), (-2.6, -0.95, 2.3), 0.62, hull, count=9)
    kit.box('Landing', (0.75, 0.75, 0.08), (-2.4, -0.62, 2.27), p.teak, bevel=0.02, parent=hull)

    # Awnings: a broad one on the first terrace, a small one above it.
    awning(p, (-0.95, -2.35, 3.95), (-0.95, 1.95, 3.95), 1.05, 0.3, hull, stripes=11)
    awning(p, (0.12, -0.9, 5.7), (0.12, 1.6, 5.7), 0.85, 0.25, hull, stripes=7)
    for x, y, z in ((-1.5, -1.5, 2.31), (-1.5, 1.1, 2.31)):
        kit.lathe('Table', [(0, 0.16), (0.03, 0.05), (0.42, 0.05), (0.44, 0.28), (0.48, 0.28)], p.teak, at=(x, y, z), axis='Z', segments=20, parent=hull)
        for s in (-1, 1):
            kit.box('Bench', (0.24, 0.5, 0.26), (x, y + s * 0.52, z + 0.13), p.alloy, bevel=0.04, parent=hull)

    # The top: a radar, tank, vents, sun panels, and a flag that never lies still.
    top = 5.92
    kit.box('Plant', (0.9, 0.7, 0.45), (2.4, -0.45, top + 0.22), p.shell, bevel=0.06, parent=hull)
    m.vents(p, (2.4, -0.45, top + 0.46), 5, 0.5, hull)
    kit.lathe('Tank', [(-0.6, 0.12), (-0.52, 0.3), (0.52, 0.3), (0.6, 0.12)], p.team, at=(1.1, 1.25, top + 0.36), axis='X', segments=32, parent=hull)
    for x in (0.75, 1.45):
        kit.box('Tank saddle', (0.1, 0.5, 0.2), (x, 1.25, top + 0.1), p.alloy, bevel=0.02, parent=hull)
    radar = m.radar(p, 'Radar', (1.35, 0.1, top + 1.35), hull, wide=0.95, turns=0.35, post=1.3)
    for i in range(3):
        f = m.frame((0.75, -0.75 + i * 0.02, top + 0.02), (0, 0, 0), hull) if i == 0 else f
        kit.lathe('Cowl', [(0, 0.12), (0.32, 0.11), (0.34, 0.15), (0.46, 0.12), (0.5, 0.03)], p.shell, at=(i * 0.42, 0, 0), axis='Z', segments=20, parent=f)
    m.pipe('Flagpole', [(2.75, 1.2, top), (2.75, 1.2, top + 2.0)], 0.035, p.alloy, parent=hull, smooth=False)
    flag = kit.part('Flag', (2.75, 1.2, top + 1.62), hull, kit.sway('Z', 13, 0.35))
    m.sheet('Flag cloth', [[(-1.35 * u, 0.09 * math.sin(u * 7) * u, v * 0.62 - 0.1 * u * u) for u in (i / 12 for i in range(13))] for v in (-0.5, 0, 0.5)], p.team, thick=0.018, parent=flag)

    # The basin and jetty at the front corner, with the dinghy afloat.
    m.stack('Basin edge', [(0.28, 0.86, 1.2), (0.46, 0.86, 1.2), (0.46, 0.72, 1.06), (0.28, 0.72, 1.06)], p.shell, at=(-2.72, 2.35, 0), square=8, ring=True, parent=hull)
    m.stack('Basin water', [(0.28, 0.74, 1.08), (0.36, 0.74, 1.08)], p.water, at=(-2.72, 2.35, 0), square=8, parent=hull)
    m.boxes('Jetty planks', (0.2, 0.52, 0.05), [m.place((-3.45 + i * 0.22, 1.35, 0.58)) for i in range(7)], p.teak, bevel=0.01, parent=hull)
    m.rods('Jetty piles', [((x, y, 0.3), (x, y, 0.85)) for x in (-3.4, -2.2) for y in (1.1, 1.6)], 0.055, p.teak, hull)
    boat = kit.part('Dinghy', (-2.72, 2.52, 0.4), hull, kit.bob(0.035, 0.28))
    shell = kit.loft('Dinghy hull', kit.curve([(-0.8, 0.02, 0.1, 0.3), (-0.5, 0.2, 0.0, 0.27), (0.1, 0.29, -0.03, 0.26), (0.72, 0.24, 0.02, 0.28)], 5), p.team, square=2.5)
    m.carve(shell, m.stack('Dinghy well', [(0.08, 0.4, 0.13), (0.4, 0.56, 0.22)], p.teak, at=(0.12, 0, 0), square=2.6))
    shell.parent = m.frame((0, 0, 0), (0, 0, -90), boat)
    m.boxes('Thwarts', (0.42, 0.13, 0.03), [m.place((0, y, 0.22)) for y in (0.05, -0.32)], p.teak, bevel=0.008, parent=boat)
    m.rods('Oars', [((0.12, 0.4, 0.28), (-0.02, -0.72, 0.3)), ((-0.14, 0.4, 0.28), (0.04, -0.72, 0.3))], 0.018, p.shell, boat)
    m.pipe('Painter', [(-2.72, 1.6, 0.62), (-2.75, 1.68, 0.5), (-2.72, 1.78, 0.62)], 0.014, p.rubber, parent=hull)
    for z in (0.95, 1.5):
        kit.lathe('Life ring', [(-0.04, 0.15), (0, 0.22), (0.04, 0.15), (0, 0.11)], p.team, at=(-2.1, 2.45 if z < 1 else -2.4, 1.15), axis='X', segments=24, parent=hull, ring=True)
    m.lamppost(p, (-3.35, -0.85, 0.3), hull, arm=(0.35, 0.35))
    m.boxes('Kit lockers', (0.5, 0.8, 0.5), [m.place((-3.1, -2.0, 0.55), (0, 0, 8)), m.place((-3.15, -2.9, 0.55), (0, 0, -5))], p.alloy, bevel=0.05, parent=hull)
    return hull, radar, flag, boat


if __name__ == '__main__':
    kit.preview(build, 'crew_quarters', building=True)
