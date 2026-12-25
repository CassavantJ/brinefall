"""Mothwing, the Orchard's aircraft.

A giant moth, thick with fur, that shakes spores from glands under its belly. Its wings carry two
staring eyes in the owner's colour, meant to be seen from above.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
import orchard


def wing_paint(name, eye, reach, team=orchard.TEAM):
    """Scales in bands that follow the wing's edge, with an eyespot. Grain is metres out and metres back."""
    mat = bpy.data.materials.new(name)
    g = orchard.Skin(mat)
    mat['team'] = True
    base = g.tree.nodes.new('ShaderNodeRGB')
    base.name = 'Paint'
    base.outputs[0].default_value = kit.rgb(team)
    at = g.where()
    fine = g.fuzz(at, 14, 6, 0.75, (0.35, 2.2, 1))
    broad = g.fuzz(at, 1.6, 5, 0.6)
    x = g.raw('ADD', g.raw('DIVIDE', g.vector('LENGTH', at), reach), g.raw('MULTIPLY', g.raw('SUBTRACT', broad, 0.5), 0.16))
    cream, brown, dark = kit.rgb('c9b68c'), kit.rgb('6b4a2c'), kit.rgb('2b1d14')
    colour = g.mix(g.ramp(x, 0.05, 0.4), brown, cream)
    colour = g.mix(g.ramp(x, 0.42, 0.47), colour, dark)
    colour = g.mix(g.ramp(x, 0.5, 0.54), colour, base.outputs[0])
    colour = g.mix(g.ramp(x, 0.8, 0.84), colour, dark)
    colour = g.mix(g.ramp(x, 0.86, 0.9), colour, cream)
    colour = g.mix(g.ramp(x, 0.94, 0.99), colour, brown)
    ring = g.vector('DISTANCE', at, eye)
    for size, shade in ((0.62, dark), (0.54, cream), (0.43, base.outputs[0]), (0.27, dark), (0.1, kit.rgb('e8e2c8'))):
        colour = g.mix(g.math('SUBTRACT', 1.0, g.ramp(ring, size - 0.03, size + 0.02)), colour, shade)
    colour = g.mix(g.math('MULTIPLY', g.ramp(fine, 0.35, 0.7), 0.35), colour, dark)
    g.close(colour, g.math('ADD', 0.62, g.math('MULTIPLY', fine, 0.2)), fine, 0.5, 0.012)
    return mat


def build():
    o = orchard.paints()
    fur = orchard.skin('Fur', 'a88c62', '5c4329', 3.0, (1, 1, 0.3), rough=0.95, bump=0.9, depth=0.03, dust=0)
    ruff = orchard.leafy('Ruff', 'cdb98e', '7a5c3a', tip='4a3320', veins=0.01, rough=0.95, vein_colour='cdb98e')
    hull = kit.part('Hull')

    # Body: a furry barrel, a ringed belly and a small head sunk in the ruff.
    chest = orchard.limb('Chest', [(-0.9, 0, 0.0, 0.55), (-0.3, 0, 0.1, 0.92), (0.6, 0, 0.12, 0.98), (1.3, 0, 0.02, 0.7), (1.7, 0, -0.05, 0.42)], fur, around=24, lumps=0.12, parent=hull)
    belly = orchard.limb('Belly', [(-0.6, 0, 0.0, 0.7), (-1.5, 0, -0.08, 0.76), (-2.6, 0, -0.18, 0.6), (-3.5, 0, -0.22, 0.32), (-3.95, 0, -0.2, 0.08)], fur, around=22, lumps=0.06, parent=hull)
    for i in range(6):
        x = -1.1 - i * 0.46
        orchard.hoop('Belly band', (x, 0, -0.05 - 0.034 * i), (1, 0, 0.05), 0.77 - 0.012 * i * i - 0.03 * i, 0.07, o.husk, around=6, count=22, parent=hull)
    orchard.limb('Head', [(1.45, 0, 0.0, 0.4), (1.95, 0, -0.05, 0.44), (2.3, 0, -0.16, 0.26)], fur, around=16, lumps=0.1, parent=hull)
    combs = []
    for side in (-1, 1):
        kit.blob('Eye', (0.4, 0.3, 0.42), (2.02, side * 0.36, -0.02), o.amber, lumps=0, detail=3, parent=hull)
        feeler = [(2.05, side * 0.14, 0.32, 0.05), (2.5, side * 0.5, 0.75, 0.045), (3.0, side * 1.15, 0.8, 0.035), (3.2, side * 1.8, 0.55, 0.012)]
        orchard.limb('Feeler', feeler, o.husk, around=6, parent=hull)
        path = [Vector(p[:3]) for p in kit.curve(feeler, 8)]
        for i in range(3, len(path) - 1):
            ahead = (path[i + 1] - path[i]).normalized()
            for way in (-1, 1):
                out = ahead.cross(Vector((0, 0, 1))).normalized() * way + ahead * 0.5
                combs.append(orchard.lie(path[i], out, (0, 0, 1), (0.5 * math.sin(math.pi * (0.1 + i / len(path) * 0.85)), 0.25, 0.3)))
        orchard.limb('Tongue', [(2.25, side * 0.04, -0.3, 0.05), (2.45, side * 0.03, -0.55, 0.04), (2.3, side * 0.02, -0.72, 0.01)], o.husk, around=6, parent=hull)
    orchard.stamp('Feeler combs', orchard.leaf(width=0.3, fold=0), combs, ruff, hull)

    # Long fur: a ruff round the neck, tufts down the back.
    hair = orchard.scatter(chest, 330, 4, lambda p, n: p.x > -0.7, (0.4, 0.7), ahead=(-1, 0, -0.1), lift=0.5, sink=0.05)
    hair += orchard.scatter(belly, 170, 5, lambda p, n: n.z > -0.4, (0.35, 0.55), ahead=(-1, 0, 0), lift=0.3, sink=0.05)
    orchard.stamp('Tufts', orchard.leaf(width=0.2, droop=0.2, along=2, fat=0.35), hair, ruff, hull)
    orchard.stamp('Tail tuft', orchard.leaf(width=0.3, along=3), [orchard.lie((-3.6, 0.1 * math.sin(i * 2), -0.2 + 0.08 * math.cos(i * 2)), (-1, 0.45 * math.sin(i * 2.4), 0.35 * math.cos(i * 2.4)), size=0.95) for i in range(14)], ruff, hull)

    # Spore glands slung underneath, and legs tucked up between them.
    for side in (-1, 1):
        for i in range(3):
            x = 0.35 - i * 0.95
            orchard.limb('Gland', [(x, side * 0.42, -0.45, 0.12), (x - 0.05, side * 0.62, -0.72, 0.3), (x - 0.15, side * 0.66, -1.05, 0.27), (x - 0.2, side * 0.66, -1.32, 0.07)], o.sap, around=14, steps=4, flutes=5, groove=0.07, parent=hull)
            orchard.hoop('Gland neck', (x, side * 0.5, -0.58), (0.05, side * 0.5, -0.8), 0.2, 0.06, o.husk, around=6, count=14, parent=hull)
        for i in range(3):
            x = 1.1 - i * 0.6
            orchard.limb('Leg', [(x, side * 0.5, -0.5, 0.11), (x + 0.3, side * 1.0, -0.62, 0.09), (x - 0.05, side * 0.82, -1.15, 0.06), (x - 0.5, side * 0.9, -1.4, 0.015)], o.husk, around=7, steps=4, parent=hull)

    # Four wings. Each pair beats about its shoulder, hind wings a little late.
    fore = wing_paint('Fore wing', (3.15, -0.35, 0), 5.0)
    hind = wing_paint('Hind wing', (2.1, -0.75, 0), 3.7)
    wings = []
    for i, side in enumerate((-1, 1)):
        for front, at, paint, phase in ((True, (0.75, side * 0.62, 0.42), fore, 0.0), (False, (-0.35, side * 0.6, 0.3), hind, 0.1)):
            wing = kit.part(f"{'Fore' if front else 'Hind'}wing{i}", at, hull, kit.sway('X', side * (26 if front else 22), 1.5, phase))
            outline = wing_outline(front)

            def skin(u, v, side=side, outline=outline):
                # U runs along the outline, v from the shoulder to the edge.
                t = (v + 1) / 2
                x, y = outline(u)
                r = max(0.02, t)
                sag = 0.24 * math.sin(math.pi * t * 0.9) * (0.4 + 0.6 * math.sin(math.pi * u)) + 0.035 * math.cos(u * math.pi * 14) * t
                return x * r, side * y * r, sag + 0.12 * t

            sheet = orchard.sheet('Wing', skin, paint, 40, 14, lambda u, v: 0.045 - 0.02 * v, parent=wing)
            flat = []
            for v in sheet.data.vertices:
                flat += (abs(v.co.y) + 0.001, v.co.x, 0)
            sheet.data.attributes['grain'].data.foreach_set('vector', flat)
            for k in range(7):
                u = 0.02 + k * 0.96 / 6
                line = [Vector(skin(u, v)) + Vector((0, 0, 0.03)) for v in (-0.96, -0.5, 0.0, 0.5, 0.93)]
                orchard.limb('Wing vein', [(*p, 0.085 * (1 - j * 0.21) * (1.5 if front and k == 0 else 0.6)) for j, p in enumerate(line)], o.husk, around=6, steps=4, lumps=0.05, parent=wing)
            root_ = [orchard.lie((0.1 - 0.2 * k, side * 0.12, 0.08), (-0.35 + 0.1 * k, side, 0.35), (0, 0, 1), 0.85) for k in range(-2, 4)] + [orchard.lie((0.15 - 0.17 * k, side * 0.3, 0.1), (-0.5, side, 0.3), (0, 0, 1), 0.7) for k in range(-3, 4)]
            orchard.stamp('Shoulder fur', orchard.leaf(width=0.24, droop=0.15, along=3), root_, ruff, wing)
            wings.append(wing)
    return orchard.grown((hull, *wings), 1.08)


def wing_outline(front):
    """The trailing and leading edge as (x, y) points from the shoulder, y pointing out."""
    if front:
        keys = [(0.35, 1.2), (0.95, 2.7), (1.0, 4.1), (0.62, 4.95), (0.0, 4.7), (-0.55, 4.15), (-0.85, 3.2), (-1.15, 2.1), (-0.95, 0.9)]
    else:
        keys = [(0.25, 0.9), (0.2, 2.2), (-0.15, 3.1), (-0.85, 3.4), (-1.55, 3.0), (-2.2, 2.6), (-3.0, 2.1), (-2.5, 1.2), (-1.3, 0.35)]
    path = kit.curve(keys, 10)

    def at(u):
        k = u * (len(path) - 1)
        i = min(int(k), len(path) - 2)
        t = k - i
        wave = 1 + (0.025 * math.sin(u * math.tau * 7) if 0.35 < u < 0.95 else 0)
        return tuple((path[i][j] + (path[i + 1][j] - path[i][j]) * t) * wave for j in range(2))

    return at


if __name__ == '__main__':
    kit.preview(build, 'mothwing')
