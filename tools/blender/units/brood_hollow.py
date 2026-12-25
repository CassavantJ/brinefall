"""Brood Hollow, the Orchard's factory.

A burrow under a shell like a giant woodlouse. Bone ribs hold the mouth open, and the eggs that
line the tunnel glow brighter the nearer they are to hatching into something with legs.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bpy
from mathutils import Vector

import kit
import orchard


def arch(x):
    """Half width and height of the shell at a point along the burrow."""
    t = (x + 3.9) / 9.2
    swell = math.sin(math.pi * min(0.97, max(0.0, 0.3 + 0.66 * t))) ** 0.6
    return 4.95 * swell, 5.3 * swell


def build():
    o = orchard.paints(size=1.35)
    hull = kit.part('Hull')
    ground = orchard.bed(3, o, hull, seed=21, height=0.35, roots=8, inner=4.4)
    for root in [r for r in hull.children if r.name.startswith('Bed root')]:
        middle = sum((v.co for v in root.data.vertices), Vector()) / len(root.data.vertices)
        if middle.x < 0 and abs(middle.y) < 2.6:
            bpy.data.objects.remove(root)  # It would trip people in the doorway.

    # The shell: seven bands, each tucked under the one in front, so that it opens towards -X.
    bands = 7
    plates = []
    for i in range(bands):
        x = 4.6 - i * 1.24

        def band(u, v, x=x):
            a = v * (math.pi / 2 + 0.06)
            at = x + 0.35 - 1.95 * u
            wide, high = arch(at)
            lift = 0.1 + 0.42 * u ** 1.5 + 0.1 * math.cos(a * 9) * math.sin(math.pi * u) + 0.16 * max(0.0, 1 - abs(v) * 8)
            return at + 0.35 * abs(v) ** 2, (wide + lift) * math.sin(a), (high + lift) * math.cos(a)

        plate = orchard.sheet('Shell band', band, o.shell if i in (1, 3, 5) else o.chitin, 8, 30, lambda u, v: 0.1 + 0.12 * u, parent=hull)
        plate.data.attributes.new('rim', 'FLOAT', 'POINT').data.foreach_set('value', [(j / 8) ** 4 for _ in range(2) for j in range(9) for k in range(31)])
        plates.append(plate)
        orchard.limb('Band edge', [(*band(1, v), 0.17 - 0.05 * abs(v)) for v in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)], o.husk, around=8, steps=4, flutes=3, twist=0.3, seed=i, parent=hull)
        spots = [orchard.stand(Vector(band(0.8, v)), (-0.7, v * 1.7, 1.5 - abs(v)), size=1.25 - 0.55 * abs(v)) for v in (-0.62, -0.36, -0.12, 0.12, 0.36, 0.62)]
        orchard.thorns('Shell spines', spots, o.thorn, hull, bend=0.3, fat=0.13)

    # The tunnel: wet lining, bone ribs, and the floor worn smooth by feet.
    def lining(u, v):
        a = v * 1.72
        r = 1 - 0.42 * u
        return -3.7 + 6.6 * u, 3.95 * r * math.sin(a), 0.2 + 4.0 * r * math.cos(a) + 0.35 * u

    orchard.sheet('Lining', lining, o.flesh, 14, 28, 0.08, parent=hull)
    kit.blob('Deep glow', (0.8, 4.2, 4.0), (2.7, 0, 1.7), o.amber, lumps=0.2, detail=3, parent=hull)
    for i in range(5):
        u = 0.02 + i * 0.17
        r = 1 - 0.42 * u
        points = []
        for k in range(11):
            a = -1.62 + 3.24 * k / 10
            points.append((-3.95 + 6.6 * u - 0.45 * math.cos(a), 3.85 * r * math.sin(a), 0.15 + 3.9 * r * math.cos(a), (0.34 if i == 0 else 0.24) * (0.75 + 0.5 * abs(math.sin(a)))))
        orchard.limb('Tunnel rib', points, o.bone, around=10, steps=3, flutes=3, groove=0.08, seed=i, parent=hull)

    def floor(u, v):
        return -5.5 + 8.0 * u + 0.5 * v * v * max(0, 0.3 - u) / 0.3, 2.6 * v * (1 - 0.27 * u) * min(1, 0.72 + u * 1.6), 0.74 + 0.12 * abs(v) ** 2 + 0.03 * math.sin(u * 30) * (1 - v * v) - 0.45 * max(0, 0.22 - u) / 0.22

    orchard.sheet('Floor', floor, o.earth, 20, 8, 0.12, parent=hull)
    for side in (-1, 1):
        orchard.limb('Kerb', [(*floor(u, side), 0.24) for u in (0, 0.25, 0.5, 0.75, 1)], o.bark, around=9, steps=5, flutes=3, twist=0.3, seed=side, parent=hull)
        for k in range(4):
            p = floor(0.03 + 0.12 * k, side * 1.02)
            kit.blob('Guide bead', (0.24, 0.24, 0.28), (p[0], p[1], p[2] + 0.28), o.lamp, lumps=0, detail=2, parent=hull)

    # Eggs along both walls, and a few that rolled outside.
    rng = random.Random(3)
    nests = [(-2.9 + 0.85 * i, side * (2.75 - 0.23 * i), 0.55, 0.62 - 0.03 * i) for i in range(5) for side in (-1, 1)]
    nests += [(-2.4 + 1.1 * i, side * (3.0 - 0.3 * i), 1.35, 0.5) for i in range(3) for side in (-1, 1)]
    nests += [(-4.5, 3.35, 0.4, 0.6), (-4.9, 2.95, 0.35, 0.42), (-4.0, 3.95, 0.4, 0.5), (-4.55, -3.5, 0.4, 0.55), (-4.0, -4.1, 0.4, 0.45)]
    for i, (x, y, z, r) in enumerate(nests):
        egg = [(x, y, z - r * 0.5, r * 0.55), (x, y, z + r * 0.1, r), (x, y, z + r * 0.8, r * 0.82), (x, y, z + r * 1.4, r * 0.2)]
        orchard.limb('Egg', egg, o.sap if i % 3 else o.amber, around=10, steps=3, lumps=0.06, seed=i, parent=hull)
        for k in range(3):
            a = math.tau * k / 3 + rng.uniform(0, 1)
            c, s = math.cos(a), math.sin(a)
            orchard.limb('Egg claw', [(x + c * r * 1.05, y + s * r * 1.05, z - r * 0.6, 0.12), (x + c * r * 1.12, y + s * r * 1.12, z + r * 0.2, 0.08), (x + c * r * 0.8, y + s * r * 0.8, z + r * 0.95, 0.015)], o.husk, around=5, steps=2, lumps=0, parent=hull)

    # Two hooked jaws frame the way in, and never quite keep still.
    parts = [hull]
    for i, side in enumerate((-1, 1)):
        jaw = kit.part(f'Jaw{i}', (-3.85, side * 4.0, 0.9), hull, kit.sway('Z', side * 5, 0.13, 0.1 * i))
        tusk = [(0.4, side * 0.1, -0.7, 0.75), (-0.5, side * 0.35, 0.5, 0.62), (-1.15, side * 0.1, 2.2, 0.42), (-1.2, side * -0.75, 3.7, 0.24), (-0.95, side * -1.7, 4.5, 0.02)]
        orchard.limb('Jaw', tusk, o.bone, around=16, steps=6, flutes=5, groove=0.09, twist=0.1, lumps=0.08, parent=jaw)
        orchard.plate('Jaw plate', (-0.35, side * 0.75, 0.9), 1.9, 1.7, 0.5, o.shell, rot=(side * -72, -50, 0), ridges=3, ridge=0.05, thick=0.12, seed=i, parent=jaw)
        orchard.thorns('Jaw teeth', [orchard.stand(Vector(kit.curve(tusk, 6)[k][:3]) + Vector((0, side * -0.3, 0)), (0, -side, 0.5), size=0.6) for k in (9, 12, 15, 18)], o.thorn, jaw)
        parts.append(jaw)

    # Chimneys that breathe on the crown of the shell.
    for i, (x, y) in enumerate(((2.6, 1.1), (3.3, -0.9), (1.2, -1.6))):
        wide, high = arch(x)
        z = high * math.sqrt(max(0, 1 - (y / wide) ** 2))
        vent = kit.part(f'Vent{i}', (x, y, z), hull, kit.sway('Y', 5, 0.2, i * 0.3))
        stack = [(0, 0, -0.4, 0.5), (0.05, 0, 0.5, 0.4), (0.15, 0, 1.2, 0.36), (0.1, 0, 1.75, 0.52)]
        orchard.limb('Vent', stack, o.vine, around=16, steps=4, flutes=5, twist=0.3, mouth=0.8, seed=i, parent=vent)
        orchard.hoop('Vent lip', (0.1, 0, 1.75), (-0.05, 0, 1), 0.5, 0.12, o.flesh, around=8, count=18, parent=vent)
        kit.blob('Vent glow', (0.6, 0.6, 0.5), (0.12, 0, 1.4), o.sap, lumps=0.1, detail=2, parent=vent)
        parts.append(vent)
    up = lambda p, n: n.z > 0.72
    orchard.stamp('Shell moss', orchard.tuft(), [m for i, p in enumerate(plates) for m in orchard.scatter(p, 3, i, up, (0.8, 1.7), sink=0.1)], o.moss, hull)
    orchard.stamp('Sprouts', orchard.spray(), [m for i, p in enumerate(plates) for m in orchard.scatter(p, 2, i + 20, up, (0.9, 1.3), ahead=(-0.4, 0.4, 0), lift=1.0)], o.foliage, hull)
    orchard.undergrowth(ground, o, hull, seed=4, ferns=5, tufts=16, caps=7, clear=4.6, size=0.55, keep=lambda p: not (p.x < -3 and abs(p.y) < 3.2))
    return orchard.grown(parts)


if __name__ == '__main__':
    kit.preview(build, 'brood_hollow', building=True)
