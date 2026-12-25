"""Signal Room, the Boreal Signal's tech building.

A windowless black gem of a building, cut in flat faces so that nothing it hears comes back out. Small
dishes cover it, each listening to something different, and a wide radar sweeps round on the roof.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bmesh
from mathutils import Vector

import boreal
import kit


def gem():
    """Corner points of the building in four rings, and its triangular faces."""
    rng = random.Random(12)
    rings = []
    for count, radius, z, turn in ((8, 4.7, 0.3, 0.5), (8, 5.0, 3.1, 0.0), (8, 3.75, 5.9, 0.5), (8, 2.0, 7.5, 0.0)):
        ring = []
        for i in range(count):
            a = math.tau * (i + turn) / count + math.pi / 8
            r = radius * (1 + (rng.uniform(-0.05, 0.05) if z > 1 else 0))
            ring.append(Vector((r * math.cos(a), r * math.sin(a), z + (rng.uniform(-0.28, 0.28) if 1 < z < 7 else 0))))
        rings.append(ring)
    faces = []
    for k, (low, high) in enumerate(zip(rings, rings[1:])):
        shift = 1 if k % 2 == 0 else 0
        for i in range(8):
            j = (i + 1) % 8
            up = (i + shift) % 8
            faces.append((low[i], low[j], high[up]))
            faces.append((high[up], high[(up - 1) % 8], low[i]))
    return rings, faces


def plate(name, corners, inset, lift, thick, material, hull):
    """A slab lying on one face, drawn in from its edges."""
    middle = sum(corners, Vector()) / len(corners)
    out = (corners[1] - corners[0]).cross(corners[2] - corners[0]).normalized()
    if out.dot(middle - Vector((0, 0, middle.z * 0.6))) < 0:
        out = -out
    pts = [middle + (c - middle) * (1 - inset / max((c - middle).length, 0.1)) for c in corners]
    bm = bmesh.new()
    low = [bm.verts.new(q + out * lift) for q in pts]
    high = [bm.verts.new(q + (middle - q).normalized() * thick * 0.6 + out * (lift + thick)) for q in pts]
    bm.faces.new(low)
    bm.faces.new(high)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((low[i], low[j], high[j], high[i]))
    return kit._object(name, bm, material, hull)


def build():
    p = boreal.paints(patch=0.7, frost=0.36)
    hull = kit.part('Hull')
    kit.footing(3, p.concrete, hull)
    rings, faces = gem()

    # The core, then a separate plate on every face with dark joints between, some in violet.
    bm = bmesh.new()
    at = {}
    for face in faces:
        for q in face:
            at.setdefault(tuple(q), None)
    for q in at:
        at[q] = bm.verts.new(q)
    for face in faces:
        bm.faces.new([at[tuple(q)] for q in face])
    bm.faces.new([at[tuple(q)] for q in rings[-1]])
    kit._object('Core', bm, p.dark, hull, smooth=False)
    rng = random.Random(5)
    violet = {17, 20, 25, 28, 34, 37, 41, 44}
    spots = []
    for i, face in enumerate(faces):
        plate('Plate', face, 0.16, 0.0, 0.12, p.team if i in violet else p.black if i % 7 else p.grey, hull)
        middle = sum(face, Vector()) / 3
        out = (face[1] - face[0]).cross(face[2] - face[0]).normalized()
        out = out if out.dot(Vector((middle.x, middle.y, 1.0))) > 0 else -out
        spots.append((middle, out))
    # Light leaking along some of the joints, and studs at the corners.
    for k, i in ((1, 0), (1, 3), (1, 5), (2, 1), (2, 4), (2, 6)):
        a, b = rings[k][i], rings[k + 1][(i + (0 if k == 1 else 1)) % 8]
        off = Vector((a.x, a.y, 0)).normalized() * 0.05
        boreal.rod('Joint light', a + off, b + off, 0.05, p.glow, hull, 8)
    for ring in rings[1:]:
        for q in ring:
            kit.blob('Corner', (0.3, 0.3, 0.3), q, p.steel, lumps=0, detail=1, parent=hull)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            boreal.rod('Edge', a, b, 0.06, p.grey, hull, 8)

    # Dishes of every size on the plates, each pointing its own way. The front gets the best of them.
    used = 0
    for i, (middle, out) in enumerate(spots):
        if i in violet or middle.z < 1.6 or (i * 7) % 12 > 7 or (middle.x < -3.4 and abs(middle.y) < 2.2 and middle.z < 3.4):
            continue
        r = (0.82, 0.55, 0.66, 0.46)[used % 4]
        used += 1
        foot, tip = middle + out * 0.1, middle + out * (0.3 + r * 0.5)
        boreal.rod('Dish arm', foot, tip, 0.07, p.steel, hull)
        kit.blob('Dish joint', (0.24, 0.24, 0.24), tip, p.black, lumps=0, detail=1, parent=hull)
        look = (out + Vector((rng.uniform(-0.35, 0.1), rng.uniform(-0.3, 0.3), rng.uniform(0.1, 0.6)))).normalized()
        turn, lift = math.degrees(math.atan2(look.y, look.x)), math.degrees(math.asin(look.z))
        boreal.dish(f'Dish {i}', r, p, hull, at=tuple(tip + look * r * 0.24), rot=(0, -lift, turn), ribs=8 if r < 0.7 else 10, rim=p.steel if used % 3 else p.team)

    # The way in: a wedge of a porch with a lit slot of a door.
    boreal.facet('Porch', [(-5.45, 0.95, 0.3, 2.35, 0.45, 0.02), (-3.6, 1.2, 0.3, 2.9, 0.5, 0.02)], p.black, hull)
    boreal.box('Porch well', (0.06, 1.15, 1.7), (-5.46, 0, 1.2), p.dark, bevel=0.02, parent=hull)
    for y in (-0.33, 0.33):
        boreal.box('Door leaf', (0.08, 0.58, 1.55), (-5.49, y, 1.13), p.grey, bevel=0.03, parent=hull)
    boreal.box('Door slot', (0.06, 0.07, 1.4), (-5.55, 0, 1.15), p.lamp, bevel=0, parent=hull)
    boreal.limb('Porch hood', (-5.7, 0, 2.3), (-4.3, 0, 2.78), [(0, 1.3, 0.1), (0.1, 1.7, 0.12), (1, 1.7, 0.12)], p.team, hull)
    for y in (-0.95, 0.95):
        boreal.box('Porch light', (0.05, 0.08, 1.3), (-5.47, y * 0.78, 1.2), p.glow, bevel=0, parent=hull)
        boreal.lamp_post((-5.45, y * 2.3, 0.3), 2.3, p, hull, lean=(0, -y * 0.4))
    boreal.icicles([(-5.7, -0.75 + i * 0.125, 2.24) for i in range(13) if i % 4 != 1], p, hull, size=(0.12, 0.42), seed=3)

    # The roof: a drum with hatches, a mast, and the sweeping radar.
    kit.lathe('Roof drum', [(7.4, 1.75), (7.75, 1.7), (7.85, 1.5), (8.0, 0.8), (8.05, 0.45)], p.black, axis='Z', segments=8, parent=hull)
    kit.lathe('Roof light', [(7.56, 1.66), (7.56, 1.76), (7.66, 1.75), (7.66, 1.65)], p.glow, axis='Z', segments=8, parent=hull, ring=True)
    boreal.snow('Roof snow', boreal.on_dome((0, 0, 7.82), 1.6, 0.16), p, hull, wrap=True, thick=0.16, cover=0.5, seed=8, fade=(0.1, 0.15))
    kit.lathe('Radar post', [(8.0, 0.34), (8.15, 0.2), (8.8, 0.16), (8.85, 0.3), (8.95, 0.3)], p.steel, axis='Z', segments=26, parent=hull)
    radar = kit.part('Radar', (0, 0, 8.95), hull, kit.spin('Z', 0.18))
    kit.lathe('Radar head', [(0, 0.3), (0.34, 0.28), (0.42, 0.12)], p.black, axis='Z', segments=26, parent=radar)
    span = [-2.5 + i * 0.3125 for i in range(17)]
    curve = lambda y: 0.75 - 0.6 * (y / 2.5) ** 2
    for z, wide in ((0.3, 0.09), (0.85, 0.07), (1.4, 0.09)):
        boreal.sweep('Radar rail', [(curve(y), y, z) for y in span], wide, wide, p.steel, radar, bevel=0)
    boreal.cloth('Radar mesh', lambda u, v: (curve(-2.4 + 4.8 * u) + 0.12 * (2 * v - 1) ** 2, -2.4 + 4.8 * u, 0.34 + 1.02 * v), p.team, radar, across=16, along=4, thick=0.03)
    for y in span[::2]:
        boreal.rod('Radar rib', (curve(y) - 0.04, y, 0.28), (curve(y) - 0.04, y, 1.44), 0.03, p.steel, radar, 8)
        boreal.rod('Radar stay', (0.0, y * 0.08, 0.3), (curve(y) - 0.05, y, 0.85), 0.022, p.grey, radar, 8)
    boreal.limb('Radar feed', (0.2, 0, 0.3), (2.1, 0, 0.85), [(0, 0.16, 0.16), (1, 0.08, 0.08)], p.black, radar)
    boreal.box('Feed horn', (0.24, 0.5, 0.24), (2.1, 0, 0.88), p.black, bevel=0.03, parent=radar)
    boreal.box('Feed light', (0.02, 0.38, 0.12), (1.975, 0, 0.88), p.glow, bevel=0, parent=radar)
    boreal.box('Radar weight', (0.5, 0.7, 0.34), (-0.55, 0, 0.26), p.plain, bevel=0.05, parent=radar)

    # Masts in the yard, cable troughs, plant and drifts.
    for x, y, h in ((4.9, 4.9, 6.2), (4.9, -4.9, 4.8), (-4.9, 4.9, 4.2)):
        kit.lathe('Mast foot', [(0.25, 0.4), (0.4, 0.38), (0.48, 0.2)], p.grey, at=(x, y, 0), axis='Z', segments=20, parent=hull)
        kit.lattice('Yard mast', (x, y, 0.4), (x, y, h), 0.5, 0.16, p.plain, bays=7, thick=0.03, parent=hull)
        boreal.aerial((x, y, h), 1.3, p, hull, thick=0.026)
        boreal.hose('Feeder', [(x, y, 0.55), (x * 0.92, y * 0.9, 0.5), (x * 0.8, y * 0.78, 0.8), (x * 0.72, y * 0.7, 1.1)], 0.055, p.rubber, hull)
    boreal.box('Plant', (1.5, 1.1, 1.1), (-4.7, -4.7, 0.85), p.black, bevel=0.06, parent=hull)
    boreal.louvres((-5.46, -4.7, 0.9), (0.7, 0.8), 5, p, hull, rot=(0, -90, 0))
    boreal.box('Plant lid', (1.6, 1.2, 0.1), (-4.7, -4.7, 1.42), p.team, bevel=0.03, parent=hull)
    boreal.finned('Plant pipe', (-3.9, -4.9, 0.8), (-1.6, -5.1, 0.8), 0.1, p, hull)
    for i, (x, y, w, d, h) in enumerate(((-3.6, 4.6, 1.8, 1.3, 0.7), (1.4, 5.1, 3.4, 1.0, 0.8), (5.2, 1.0, 0.9, 3.0, 0.7), (1.6, -5.1, 3.0, 0.9, 0.7), (-5.0, -2.9, 1.0, 1.3, 0.5))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 61)
    return hull, radar


if __name__ == '__main__':
    kit.preview(build, 'signal_room', building=True)
