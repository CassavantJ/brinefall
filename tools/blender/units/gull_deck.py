"""Gull Deck, the Meridian Compact's airfield.

A round landing deck held up on splayed white struts like a table over the tide, its rings and
wing-shaped mark lit from within, watched by a glass control bubble on a stalk.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Matrix

import kit
import meridian as m

AT = (0.3, 0.2)
TOP = 3.3


def build():
    p = m.paints()
    hull = kit.part('Hull')
    m.quay(p, 3, hull)
    centre = Matrix.Translation((*AT, 0))
    at = (*AT, 0)

    # Deck: a dished white saucer with a coloured rim, a grip top and lit rings let into it.
    kit.lathe('Saucer', [(TOP - 0.95, 1.6), (TOP - 0.7, 2.9), (TOP - 0.42, 4.5), (TOP - 0.3, 4.86), (TOP - 0.06, 4.92), (TOP, 4.86)], p.shell, at=at, axis='Z', segments=96, parent=hull)
    kit.lathe('Rim', [(TOP - 0.27, 4.88), (TOP - 0.26, 4.96), (TOP + 0.02, 4.98), (TOP + 0.07, 4.93), (TOP + 0.07, 4.74), (TOP, 4.72)], p.team, at=at, axis='Z', segments=96, parent=hull, ring=True)
    kit.lathe('Deck', [(TOP - 0.1, 4.74), (TOP + 0.03, 4.74)], p.grip, at=at, axis='Z', segments=96, parent=hull)
    for r, wide, paint in ((4.42, 0.05, p.brine), (3.9, 0.16, p.shell), (2.3, 0.22, p.team), (2.02, 0.05, p.brine)):
        kit.lathe('Deck ring', [(TOP + 0.02, r - wide), (TOP + 0.045, r - wide), (TOP + 0.045, r + wide), (TOP + 0.02, r + wide)], paint, at=at, axis='Z', segments=96, parent=hull, ring=True)
    # The mark: a pair of spread wings, pointing home.
    for side in (-1, 1):
        rows = []
        for i in range(9):
            t = i / 8
            y, lead, trail = side * 1.55 * t, -0.95 + 0.75 * t + 0.5 * t * t, -0.25 + 0.55 * t + 0.42 * t * t
            rows.append([(AT[0] + lead, AT[1] + y, TOP + 0.045), (AT[0] + trail, AT[1] + y, TOP + 0.045)])
        m.sheet('Wing mark', rows, p.shell, thick=0.03, parent=hull)
    m.boxes('Radial marks', (0.95, 0.1, 0.02), [centre @ q for q in m.ring(12, 3.1, TOP + 0.04, start=15)], p.shell, bevel=0, parent=hull)
    m.boxes('Approach lights', (0.3, 0.09, 0.05), [centre @ q for a in (160, 170, 180, 190, 200) for q in m.ring(3, 0, 0, start=a)[:1] for q in [q @ m.place((r, 0, TOP + 0.05)) for r in (3.35, 2.85)]], p.lamp, bevel=0.012, parent=hull)
    m.boxes('Edge lights', (0.13, 0.13, 0.12), [centre @ q for q in m.ring(24, 4.84, TOP + 0.11)], p.beacon, bevel=0.03, parent=hull)
    m.boxes('Deck seams', (0.02, 1.35, 0.012), [centre @ q @ m.place((0, 0, 0), (0, 0, 90)) for q in m.ring(12, 3.14, TOP + 0.031)], p.dark, bevel=0, parent=hull)
    m.boxes('Tie downs', (0.12, 0.12, 0.05), [centre @ q for q in m.ring(12, 2.72, TOP + 0.04)], p.alloy, bevel=0.015, parent=hull)

    # Safety net: a sloping skirt of cord on brackets.
    def net(a, r, z):
        a = math.radians(a)
        return (AT[0] + r * math.cos(a), AT[1] + r * math.sin(a), z)
    gaps = [a for a in range(0, 360, 6) if not (192 <= a < 222 or 306 <= a < 336)]
    m.rods('Net frame', [(net(a, 4.92, TOP - 0.16), net(a, 5.42, TOP + 0.02)) for a in gaps], 0.022, p.alloy, hull, segments=6)
    for r, z, thick in ((5.42, TOP + 0.02, 0.026), (5.26, TOP - 0.04, 0.011), (5.09, TOP - 0.1, 0.011)):
        for lo, hi in ((-24, 192), (222, 306)):
            m.pipe('Net cord', [net(a, r, z) for a in range(lo, hi + 1, 6)], thick, p.alloy, parent=hull, smooth=False)

    # Struts, ring beam, and the lift shaft in the middle.
    for i in range(7):
        a = math.tau * (i + 0.25) / 7
        c, s = math.cos(a), math.sin(a)
        foot, head = 4.15, 3.55
        kit.tube('Strut', [(AT[0] + foot * c, AT[1] + foot * s, 0.45, 0.2), (AT[0] + (foot + 0.25) * c, AT[1] + (foot + 0.25) * s, 1.5, 0.17), (AT[0] + head * c, AT[1] + head * s, TOP - 0.5, 0.22)], p.shell, around=20, parent=hull)
        kit.lathe('Strut shoe', [(0.3, 0.46), (0.44, 0.44), (0.54, 0.28)], p.alloy, at=(AT[0] + foot * c, AT[1] + foot * s, 0), axis='Z', segments=28, parent=hull)
        kit.tube('Strut band', [(AT[0] + (foot + 0.235) * c, AT[1] + (foot + 0.235) * s, 1.25, 0.19), (AT[0] + (foot + 0.24) * c, AT[1] + (foot + 0.24) * s, 1.6, 0.185)], p.team, around=20, steps=2, parent=hull)
        b = math.tau * (i + 1.25) / 7
        m.rods('Tie', [((AT[0] + 4.3 * c, AT[1] + 4.3 * s, 1.1), (AT[0] + 3.5 * math.cos(b), AT[1] + 3.5 * math.sin(b), TOP - 0.62))], 0.03, p.alloy, hull)
    kit.lathe('Shaft', [(0.3, 1.25), (0.45, 1.2), (TOP - 0.9, 1.2), (TOP - 0.8, 1.7)], p.shell, at=at, axis='Z', segments=48, parent=hull)
    m.boxes('Shaft windows', (0.08, 0.32, 1.1), [centre @ q for q in m.ring(8, 1.18, 1.5, start=22)], p.window, bevel=0.03, parent=hull)
    kit.box('Shaft door', (0.1, 0.95, 1.5), (AT[0] - 1.18, AT[1], 1.08), p.team, bevel=0.05, parent=hull)

    # Stair up the front to a landing, and the blast fence opposite.
    m.stairs(p, (-5.05, -4.75, 0.3), (-4.55, -1.9, TOP), 0.8, hull, count=13)
    kit.box('Landing', (0.95, 1.1, 0.1), (-4.2, -1.5, TOP - 0.04), p.teak, bevel=0.02, parent=hull)
    m.rods('Landing stays', [((-4.5, y, TOP - 0.08), (-3.55, y * 0.9, TOP - 0.62)) for y in (-1.95, -1.05)], 0.045, p.alloy, hull)
    m.sheet('Blast fence', [[(*net(a, 4.55 + 0.35 * v * v, 0)[:2], TOP + 0.05 + 0.85 * v) for a in range(-22, 23, 4)] for v in (0, 0.35, 0.7, 1)], p.shell, thick=0.07, parent=hull)
    m.sheet('Blast fence stripe', [[(*net(a, 4.50 + 0.35 * v * v, 0)[:2], TOP + 0.05 + 0.85 * v) for a in range(-20, 21, 4)] for v in (0.55, 0.7, 0.88)], p.team, thick=0.05, parent=hull)
    m.rods('Fence stays', [(net(a, 4.86, TOP + 0.75), net(a, 5.2, TOP - 0.05)) for a in (-20, -10, 0, 10, 20)], 0.03, p.alloy, hull)

    # The control bubble on its stalk, with ribs, a cap and the radar.
    bx, by, bz = 3.95, -4.1, 5.35
    kit.lathe('Stalk', [(0.3, 0.95), (0.5, 0.85), (1.2, 0.5), (3.6, 0.42), (4.2, 0.6), (4.55, 1.0), (4.7, 1.12)], p.shell, at=(bx, by, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Stalk band', [(3.0, 0.43), (3.01, 0.465), (3.4, 0.455), (3.41, 0.42)], p.team, at=(bx, by, 0), axis='Z', segments=48, parent=hull)
    kit.lathe('Bubble', m.arc(1.32, -32, 62, 14), p.glass, at=(bx, by, bz), axis='Z', segments=56, parent=hull)
    kit.lathe('Bubble sill', [(-0.76, 1.1), (-0.72, 1.24), (-0.6, 1.28), (-0.56, 1.2)], p.shell, at=(bx, by, bz), axis='Z', segments=56, parent=hull)
    kit.lathe('Bubble light', [(-0.55, 1.21), (-0.5, 1.23)], p.window, at=(bx, by, bz), axis='Z', segments=56, parent=hull)
    for k in range(10):
        a = math.tau * k / 10
        m.pipe('Bubble rib', [(bx + 1.335 * math.cos(e) * math.cos(a), by + 1.335 * math.cos(e) * math.sin(a), bz + 1.335 * math.sin(e)) for e in (math.radians(d) for d in range(-32, 63, 9))], 0.034, p.shell, parent=hull, smooth=False)
    kit.lathe('Bubble cap', [(1.1, 0.74), (1.13, 0.78), (1.24, 0.72), (1.38, 0.42), (1.44, 0.2)], p.team, at=(bx, by, bz), axis='Z', segments=48, parent=hull)
    radar = m.radar(p, 'Radar', (bx, by, bz + 1.95), hull, wide=1.5, turns=0.3, post=0.55)
    m.pipe('Aerial', [(bx + 0.5, by - 0.3, bz + 1.2), (bx + 0.52, by - 0.3, bz + 2.4), (bx + 0.6, by - 0.3, bz + 3.0)], 0.014, p.dark, parent=hull)
    kit.box('Bridge', (1.5, 0.75, 0.09), (3.1, -3.2, TOP - 0.02), p.teak, bevel=0.02, rot=(0, 0, -47), parent=hull)

    # Windsock on the rim, and what a flight deck keeps under it: tanks, drums, crates, a hose reel.
    x, y, z = net(118, 5.0, TOP)
    m.pipe('Sock pole', [(x, y, z - 0.3), (x, y, z + 2.1)], 0.035, p.alloy, parent=hull, smooth=False)
    sock = kit.part('Windsock', (x, y, z + 2.0), hull, kit.sway('Z', 18, 0.22))
    for i in range(5):
        kit.lathe('Sock', [(0.05 + i * 0.27, 0.2 - i * 0.022), (0.32 + i * 0.27, 0.178 - i * 0.022)], p.shell if i % 2 else p.team, at=(0, 0, 0), segments=24, parent=sock)
    for i, y in enumerate((3.6, 4.65)):
        kit.lathe('Fuel tank', [(-1.25, 0.14), (-1.12, 0.4), (1.12, 0.4), (1.25, 0.14)], p.shell if i else p.alloy, at=(-3.6, y, 0.8), segments=36, parent=hull)
        for x in (-4.35, -2.85):
            kit.lathe('Tank strap', [(-0.06, 0.4), (-0.05, 0.42), (0.05, 0.42), (0.06, 0.4)], p.team, at=(x, y, 0.8), segments=36, parent=hull)
            kit.box('Tank saddle', (0.16, 0.7, 0.3), (x, y, 0.44), p.dark, bevel=0.04, parent=hull)
    m.pipe('Fuel line', [(-2.3, 3.6, 0.8), (-1.6, 3.4, 0.7), (-0.9, 2.4, 0.5), (-0.4, 1.4, 0.5)], 0.07, p.brass, parent=hull)
    m.drum(p, (-4.6, 1.3, 0.92), 0.62, 0.7, hull, cable=p.rubber)
    m.boxes('Crates', (0.8, 0.65, 0.55), [m.place((-4.4, -0.2, 0.58), (0, 0, 14)), m.place((4.9, 4.5, 0.58), (0, 0, -20)), m.place((4.6, 3.6, 0.58))], p.teak, bevel=0.03, parent=hull)
    m.lamppost(p, (-5.3, 2.6, 0.3), hull, tall=2.3, arm=(0.3, -0.5))
    cart = m.frame((AT[0] + 1.6, AT[1] + 3.35, TOP + 0.03), (0, 0, -28), hull)
    kit.box('Cart', (0.9, 0.48, 0.24), (0, 0, 0.26), p.team, bevel=0.06, parent=cart)
    kit.lathe('Cart tank', [(-0.3, 0.1), (-0.25, 0.17), (0.25, 0.17), (0.3, 0.1)], p.shell, at=(-0.1, 0, 0.5), segments=24, parent=cart)
    for sx in (-0.28, 0.28):
        kit.lathe('Cart wheel', [(-0.29, 0.09), (-0.27, 0.12), (0.27, 0.12), (0.29, 0.09)], p.rubber, at=(sx, 0, 0.12), axis='Y', segments=20, parent=cart)
    return hull, radar, sock


if __name__ == '__main__':
    kit.preview(build, 'gull_deck', building=True)
