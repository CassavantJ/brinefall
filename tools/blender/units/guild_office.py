"""Guild Office, the Kharsa Foundries' tech building.

Where the guilds keep their patents and their grudges: a stone hall strapped in steel, brass doors
at the head of the steps, and over them a pressure gauge as big as a town clock. It is never at zero.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Matrix, Vector

import kharsa as kh
import kit

FACE = -3.55  # Front of the tower.
DIAL = (FACE - 0.2, 0, 7.15)


def build():
    p = kh.paints(building=True)
    hull = kit.part('Hull')
    needle = kit.part('Needle', (DIAL[0] - 0.24, 0, DIAL[2]), hull, kit.sway('X', 34, 0.09))
    governor = kit.part('Governor', (-2.1, 0, 10.75), hull, kit.spin('Z', 0.55))
    kit.footing(3, p.stone, hull)
    ashlar = kit.brick('Ashlar', '6b645a', mortar='3b3630', long=1.15, high=0.5, cover=kh.SOOT, cover_amount=0.3)
    hall(p, hull, ashlar)
    tower(p, hull, ashlar)
    dial(p, hull, needle)
    door(p, hull)
    whirl(p, governor)
    pipes(p, hull)
    return hull, needle, governor


def hall(p, hull, ashlar):
    x0, x1, y1, top = -1.9, 5.2, 5.1, 5.0
    mid = (x0 + x1) / 2
    kit.box('Hall', (x1 - x0, y1 * 2, top - 0.2), (mid, 0, top / 2 + 0.1), ashlar, bevel=0.06, parent=hull)
    kit.box('Plinth', (x1 - x0 + 0.4, y1 * 2 + 0.4, 1.0), (mid, 0, 0.75), p.stone, bevel=0.1, parent=hull)
    kit.box('Cornice', (x1 - x0 + 0.5, y1 * 2 + 0.5, 0.36), (mid, 0, top + 0.1), p.stone, bevel=0.1, parent=hull)
    for y in (-4.95, -2.35, 2.35, 4.95):
        strap(p, hull, x0 - 0.12, y, top)
    for s in (-1, 1):
        for y in (3.05, 4.2):
            kh.window('Hall window', (0.72, 2.3), kh.facing((x0 - 0.01, s * y, 2.9), (-1, 0, 0)), p.warm, p.steel, p.stone, 2, 5, hull)
        for x in (-0.6, 1.0, 2.6, 4.2):
            kh.window('Side window', (0.8, 2.3), kh.facing((x, s * y1 + s * 0.01, 2.9), (0, s, 0)), p.warm, p.steel, p.stone, 2, 5, hull)
        for x in (-1.75, 0.2, 1.8, 3.4, 5.05):
            kit.prism('Buttress', [(x - 0.2, 0.3), (x - 0.2, top - 0.2), (x + 0.2, top - 0.2), (x + 0.2, 0.3)], 0.42, p.steel, y=s * (y1 + 0.14), bevel=0.03, parent=hull)
            kh.rivets('Buttress rivets', [((x + d, s * (y1 + 0.35), 1.0 + i * 0.36), (0, s, 0)) for d in (-0.12, 0.12) for i in range(11)], p.steel, 0.035, parent=hull)
        # Banners by the tower.
        kit.box('Banner', (0.06, 0.62, 2.7), (x0 - 0.3, s * 2.35, 3.3), p.team, bevel=0.015, parent=hull)
        kit.box('Banner rod', (0.09, 0.85, 0.09), (x0 - 0.32, s * 2.35, 4.7), p.brass, bevel=0.02, parent=hull)
    # A hipped roof of steel sheet, lit along the ridge by a long lantern.
    ridge, lip = 7.0, top + 0.28
    bm = bmesh.new()
    low = [(x0 - 0.1, -y1 - 0.1), (x1 + 0.1, -y1 - 0.1), (x1 + 0.1, y1 + 0.1), (x0 - 0.1, y1 + 0.1)]
    high = [(mid - 1.1, -y1 + 2.2), (mid + 1.1, -y1 + 2.2), (mid + 1.1, y1 - 2.2), (mid - 1.1, y1 - 2.2)]
    rings = [[bm.verts.new((x, y, z)) for x, y in ring] for ring, z in ((low, lip), (high, ridge))]
    bm.faces.new(rings[0])
    bm.faces.new(rings[1])
    for i in range(4):
        bm.faces.new((rings[0][i], rings[0][(i + 1) % 4], rings[1][(i + 1) % 4], rings[1][i]))
    kit._object('Roof', bm, p.plate, hull)
    seams = []
    for i in range(4):
        a, b, c, d = Vector((*low[i], lip)), Vector((*low[(i + 1) % 4], lip)), Vector((*high[(i + 1) % 4], ridge)), Vector((*high[i], ridge))
        count = 11 if i % 2 else 8
        seams += [(a.lerp(b, t / count), d.lerp(c, t / count)) for t in range(count + 1)]
    kh.bars('Roof seams', seams, 0.05, p.steel, hull, sides=4)
    for s in (-1, 1):
        # Two painted bays each side, so that the owner shows from the air.
        for lo, hi in ((0.12, 0.3), (0.7, 0.88)):
            a, b = Vector((low[0][0] if s < 0 else low[1][0], 0, lip)), Vector((high[0][0] if s < 0 else high[1][0], 0, ridge))
            bm = bmesh.new()
            corners = [a + Vector((0, low[0][1] + (low[2][1] - low[0][1]) * t, 0)) for t in (lo, hi)] + [b + Vector((0, high[0][1] + (high[2][1] - high[0][1]) * t, 0)) for t in (hi, lo)]
            out = (corners[1] - corners[0]).cross(corners[3] - corners[0]).normalized()
            out = out if out.z > 0 else -out
            base = [bm.verts.new(q) for q in corners]
            lid = [bm.verts.new(q + out * 0.06) for q in corners]
            bm.faces.new(lid)
            for i in range(4):
                bm.faces.new((base[i], base[(i + 1) % 4], lid[(i + 1) % 4], lid[i]))
            kit._object('Painted bay', bm, p.team, hull)
    kit.box('Lantern', (1.5, 5.4, 0.75), (mid, 0, ridge + 0.32), p.warm, bevel=0.02, parent=hull)
    kh.boxes('Lantern bars', [((1.58, 0.08, 0.8), (mid, -2.7 + i * 0.6, ridge + 0.32)) for i in range(10)] + [((1.58, 5.48, 0.07), (mid, 0, ridge + z)) for z in (0.0, 0.34)], p.steel, bevel=0.01, parent=hull)
    kit.prism('Lantern roof', [(mid - 0.95, ridge + 0.7), (mid, ridge + 1.15), (mid + 0.95, ridge + 0.7)], 5.8, p.steel, bevel=0.03, parent=hull)
    for y in (-3.6, 3.6):
        kh.stack('Chimney', (4.5, y, top + 0.2), 4.2 if y < 0 else 3.6, 0.36, p.brick, p.steel, hull, p.fire)


def strap(p, hull, x, y, top):
    kit.box('Strap', (0.3, 0.5, top - 0.5), (x, y, top / 2 + 0.15), p.steel, bevel=0.03, parent=hull)
    kh.rivets('Strap rivets', [((x - 0.15, y + d, 0.8 + i * 0.36), (-1, 0, 0)) for d in (-0.17, 0.17) for i in range(11)], p.steel, 0.038, parent=hull)


def tower(p, hull, ashlar):
    kit.box('Tower', (3.0, 3.9, 9.3), (FACE + 1.5, 0, 4.9), ashlar, bevel=0.07, parent=hull)
    for z, grow, high in ((0.75, 0.5, 1.0), (4.75, 0.34, 0.3), (9.5, 0.7, 0.42)):
        kit.box('Tower course', (3.0 + grow, 3.9 + grow, high), (FACE + 1.5, 0, z), p.stone, bevel=0.08, parent=hull)
    for y in (-1.85, 1.85):
        for x in (FACE + 0.02, FACE + 2.98):
            kit.box('Corner iron', (0.42, 0.42, 8.4), (x, y, 5.2), p.steel, bevel=0.03, parent=hull)
        kh.rivets('Corner rivets', [((FACE - 0.19, y + d, 1.4 + i * 0.4), (-1, 0, 0)) for d in (-0.13, 0.13) for i in range(20)], p.steel, 0.036, parent=hull)
        kh.window('Tower slit', (0.5, 1.9), kh.facing((FACE + 1.5, math.copysign(1.96, y), 7.2), (0, y, 0)), p.warm, p.steel, p.stone, 1, 4, hull)
    # Stepped steel cap with a painted skirt.
    kit.prism('Cap', [(FACE - 0.15, 9.7), (FACE + 0.5, 10.3), (FACE + 2.5, 10.3), (FACE + 3.15, 9.7)], 4.2, p.team, bevel=0.04, taper=0.62, parent=hull)
    kh.bars('Cap seams', [((FACE - 0.12 + 0.62 * t, y * (1 - 0.29 * t), 9.72 + 0.6 * t), (FACE + 0.5, y * 0.71, 10.32)) for t in (0,) for y in (-1.4, -0.7, 0, 0.7, 1.4)], 0.045, p.steel, hull, sides=4)
    kit.lathe('Cap post', [(10.25, 0.62), (10.4, 0.6), (10.45, 0.3), (10.75, 0.26)], p.brass, at=(-2.1, 0, 0), axis='Z', segments=30, parent=hull)
    kit.railing('Tower rail', [(FACE - 0.2, 2.1, 9.7), (FACE - 0.2, -2.1, 9.7)], p.steel, height=0.6, spacing=0.6, thick=0.026, parent=hull)


def dial(p, hull, needle):
    """The gauge. Its last quarter is painted for danger."""
    x, y, z = DIAL
    ivory = kit.glow('Dial', 'ffdca8', 1.2)
    r = 1.62
    kit.lathe('Bezel', [(0.3, r + 0.1), (-0.12, r + 0.34), (-0.3, r + 0.26), (-0.34, r + 0.02), (-0.12, r - 0.04), (0.3, r - 0.04)], p.brass, at=DIAL, segments=64, parent=hull, ring=True)
    kit.lathe('Dial', [(-0.1, r), (-0.09, r)], ivory, at=DIAL, segments=64, parent=hull)
    kh.rivets('Bezel bolts', [(q, (-1, 0, 0)) for q, _ in kh.ring_spots((x - 0.31, y, z), r + 0.15, 24, 'X')], p.steel, 0.055, parent=hull)
    face = kh.facing((x - 0.105, y, z), (-1, 0, 0))
    ticks, zone = [], []
    for i in range(33):
        a = math.radians(225 - 270 * i / 32)
        long = 0.3 if i % 4 == 0 else 0.15
        at = r - 0.14 - long / 2
        ticks.append(((long, 0.07 if i % 4 == 0 else 0.035, 0.03), (at * math.cos(a), at * math.sin(a), 0), math.degrees(a)))
        if i > 23:
            zone.append(((0.12, 0.17, 0.02), ((r - 0.62) * math.cos(a), (r - 0.62) * math.sin(a), 0), math.degrees(a)))
    kh.boxes('Ticks', ticks, p.soot, face, parent=hull)
    kh.boxes('Danger', zone, p.team, face, parent=hull)
    kit.prism('Needle', [(-0.02, -0.5), (0.02, -0.5), (0.02, 1.36), (-0.02, 1.36)], 0.17, p.soot, bevel=0.01, taper=0.07, parent=needle)
    kit.lathe('Needle boss', [(-0.1, 0.1), (-0.06, 0.2), (0.06, 0.2)], p.brass, segments=24, parent=needle)
    kit.lathe('Needle tail', [(-0.03, 0.17), (0.03, 0.17)], p.soot, at=(0, 0, -0.5), segments=20, parent=needle)
    kit.prism('Dial hood', [(x + 0.2, z + r + 0.45), (x - 0.62, z + r + 0.2), (x - 0.62, z + r + 0.29), (x + 0.2, z + r + 0.56)], 2.6, p.steel, bevel=0.02, parent=hull)


def door(p, hull):
    x = FACE - 0.03
    frame = kh.facing((x - 0.12, 0, 2.55), (-1, 0, 0))
    kit.box('Door light', (0.05, 1.96, 2.7), (x - 0.03, 0, 2.55), p.fire, bevel=0, parent=hull)
    for s in (-1, 1):
        leaf = frame @ Matrix.Translation((s * 0.5, 0, 0))
        kh.panel('Brass door', (0.94, 2.64), leaf, p.brass, p.steel, 0.1, 0.3, 0.038, parent=hull)
        kh.boxes('Door coffers', [((0.6, 0.62, 0.05), (0, dy, 0.12)) for dy in (-0.84, 0, 0.84)], p.brass, leaf, 0.04, hull)
        kh.bars('Door pull', [((x - 0.36, s * 0.14, 2.1), (x - 0.36, s * 0.14, 2.9))], 0.04, p.steel, hull, sides=8)
        kit.box('Jamb', (0.55, 0.36, 3.1), (x - 0.15, s * 1.22, 2.45), p.stone, bevel=0.05, parent=hull)
        kit.box('Door lamp', (0.3, 0.3, 0.46), (x - 0.42, s * 1.72, 3.3), p.lamp, bevel=0.06, parent=hull)
        kit.box('Door lamp cap', (0.46, 0.46, 0.1), (x - 0.42, s * 1.72, 3.58), p.brass, bevel=0.03, parent=hull)
        # Stair cheeks, each with an old casting for a guardian.
        kit.box('Stair cheek', (1.75, 0.5, 0.95), (x - 0.98, s * 1.85, 0.78), p.stone, bevel=0.06, parent=hull)
        kit.lathe('Guardian', [(1.25, 0.32), (1.33, 0.34), (1.36, 0.2), (1.7, 0.2), (1.76, 0.3), (2.2, 0.26), (2.24, 0.1)], p.burnt, at=(x - 1.5, s * 1.85, 0), axis='Z', segments=26, parent=hull)
        kit.lathe('Guardian ring', [(1.88, 0.26), (1.88, 0.33), (2.0, 0.33), (2.0, 0.26)], p.team, at=(x - 1.5, s * 1.85, 0), axis='Z', segments=26, parent=hull, ring=True)
    kit.prism('Pediment', [(x + 0.05, 4.02), (x - 0.72, 4.02), (x - 0.72, 4.2), (x - 0.4, 4.6), (x + 0.05, 4.6)], 3.1, p.steel, bevel=0.03, parent=hull)
    kh.wheel('Guild cog', 0.34, 0.1, (x - 0.62, 0, 4.42), 'X', p.brass, 6, 12, parent=hull)
    for i in range(6):
        kit.box('Stair', (0.34, 3.25, 0.17), (x - 0.4 - i * 0.29, 0, 1.13 - i * 0.16), p.stone, bevel=0.025, parent=hull)
    kit.box('Landing', (0.5, 3.25, 0.95), (x - 0.1, 0, 0.74), p.stone, bevel=0.03, parent=hull)


def whirl(p, governor):
    """A flyball governor, standing in for a weathervane."""
    kh.bars('Spindle', [((0, 0, 0), (0, 0, 1.75))], 0.075, p.steel, governor, sides=12)
    kit.lathe('Top collar', [(1.5, 0.12), (1.55, 0.2), (1.7, 0.2), (1.9, 0.05)], p.brass, axis='Z', segments=22, parent=governor)
    kit.lathe('Sleeve', [(0.35, 0.18), (0.4, 0.24), (0.52, 0.24), (0.56, 0.16)], p.brass, axis='Z', segments=22, parent=governor)
    for a in (0, math.tau / 3, 2 * math.tau / 3):
        c, s = math.cos(a), math.sin(a)
        kh.bars('Arms', [((0.1 * c, 0.1 * s, 1.6), (0.98 * c, 0.98 * s, 0.98)), ((0.18 * c, 0.18 * s, 0.46), (0.56 * c, 0.56 * s, 1.27))], 0.042, p.steel, governor, sides=8)
        ball = [(-0.24 * math.cos(math.pi * i / 10), max(0.02, 0.24 * math.sin(math.pi * i / 10))) for i in range(11)]
        kit.lathe('Ball', ball, p.brass, at=(1.05 * c, 1.05 * s, 0.94), axis='Z', segments=22, parent=governor)


def pipes(p, hull):
    # Pressure mains climb the tower's flanks to feed the gauge, and a receiver sits by the wall.
    for s in (-1, 1):
        for k in range(3):
            y = s * (2.25 + k * 0.3)
            kh.main('Riser', [(-2.25 + k * 0.32, y, 5.3), (-2.25 + k * 0.32, y, 6.4), (-2.25 + k * 0.32, y, 7.75 - k * 0.55), (-2.25 + k * 0.32, y - s * 0.12, 7.95 - k * 0.55), (-2.25 + k * 0.32, y - s * 0.32, 8.0 - k * 0.55), (-2.25 + k * 0.32, s * 1.8, 8.0 - k * 0.55)], 0.11, p.brass if k != 1 else p.burnt, p.steel, hull, collars=(0, 2))
    x, y = -4.3, 4.0
    kit.lathe('Receiver', [(-1.1, 0.2), (-0.98, 0.52), (0.98, 0.52), (1.1, 0.2)], p.plate, at=(x + 0.4, y, 1.1), axis='Y', segments=32, parent=hull)
    for d in (-0.62, 0.62):
        kit.lathe('Receiver band', [(d - 0.08, 0.51), (d - 0.08, 0.58), (d + 0.08, 0.58), (d + 0.08, 0.51)], p.team, at=(x + 0.4, y, 1.1), axis='Y', segments=32, parent=hull, ring=True)
        kit.box('Receiver foot', (0.8, 0.22, 0.5), (x + 0.4, y + d, 0.5), p.stone, bevel=0.04, parent=hull)
    kh.main('Receiver main', [(x + 0.4, y - 0.2, 1.6), (x + 0.5, y - 0.3, 2.1), (-2.8, 3.62, 2.3), (-1.95, 3.62, 2.3)], 0.1, p.brass, p.steel, hull)
    # Railings, a lamp standard and a stack of plan chests on the other side of the steps.
    kit.railing('Area rail', [(-5.4, 2.4, 0.3), (-5.4, 5.4, 0.3), (-2.3, 5.4, 0.3)], p.steel, height=0.85, spacing=0.8, thick=0.03, parent=hull)
    kit.railing('Area rail', [(-5.4, -2.4, 0.3), (-5.4, -5.4, 0.3), (-2.3, -5.4, 0.3)], p.steel, height=0.85, spacing=0.8, thick=0.03, parent=hull)
    kit.lathe('Test bomb', [(0.3, 0.5), (0.42, 0.5), (0.45, 0.3), (1.0, 0.62), (1.7, 0.66), (2.3, 0.4), (2.5, 0.1)], p.burnt, at=(-3.7, -4.0, 0), axis='Z', segments=34, parent=hull)
    kit.lathe('Test bomb band', [(1.2, 0.63), (1.2, 0.72), (1.42, 0.72), (1.42, 0.63)], p.team, at=(-3.7, -4.0, 0), axis='Z', segments=34, parent=hull, ring=True)


if __name__ == '__main__':
    kit.preview(build, 'guild_office', building=True)
