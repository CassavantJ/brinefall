"""What the Kharsa Foundries share: their paint, and the plate, tracks, chain and fire that turn up everywhere.

Anything flat (panels, grilles, windows, doors) is drawn on a frame from facing(): x to the
viewer's right, y up the wall, z out of it. Lists of small pieces become one mesh each.
"""
import math
import random
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit

SOOT = '1b1714'


# ---------------------------------------------------------------- paint


def paints(building=False):
    """The faction's materials, in the colours of the Anvil and the Foundry Gate."""
    soot = {'cover': SOOT, 'cover_amount': 0.25} if building else {}
    wear = 0.5 if building else 0.56
    return SimpleNamespace(
        steel=kit.painted('Raw steel', '4b4744', bare='8a857e', rough=0.42, wear=0.55, metal_paint=0.75),
        plate=kit.painted('Foundry grey', '5a544c', rough=0.55, wear=0.5, **soot),
        team=kit.painted('Team paint', 'a5330a', rough=0.42, wear=wear, dust_amount=0.25, team=True),
        dark=kit.painted('Track iron', '2b2725', bare='77716a', rough=0.5, wear=0.6, dust_amount=0.5, metal_paint=0.6),
        burnt=kit.painted('Burnt steel', '3a2c28', bare='7c5a48', rough=0.5, wear=0.6, metal_paint=0.7, dust_amount=0.1),
        rust=kit.painted('Rusted sheet', '5e3522', bare='7d4a2e', rough=0.8, wear=0.6, dust_amount=0.3, **soot),
        brass=kit.painted('Brass', '8a6428', bare='c9a052', rough=0.34, wear=0.45, metal_paint=0.9, dust_amount=0.1),
        canvas=kit.painted('Canvas', '5b5138', bare='6b6148', rough=0.9, wear=0.2, dust_amount=0.6),
        timber=kit.natural('Timber', '5f4630', '3d2c1e', scale=2.2, stretch=(1, 5, 5), rough=0.8, bump=0.4, depth=0.01),
        halcite=kit.natural('Halcite', 'dcebee', '9cc2cd', scale=2.5, rough=0.24, bump=0.15, dust_amount=0.0),
        soot=kit.painted('Soot', '0b0908', bare='1a1614', rough=0.85, wear=0.3, dust_amount=0.0),
        glass=kit.painted('Glass', '0a1416', bare='0f1d20', rough=0.06, wear=0.0, dust_amount=0.1),
        brick=kit.brick('Brick', '5a3022', cover=SOOT, cover_amount=0.3),
        stone=kit.natural('Slab', '6f6a60', '544f47', scale=1.2, rough=0.9, bump=0.5, dust_amount=0.8),
        ember=kit.glow('Ember', 'ff6a1c', 12),
        fire=kit.glow('Fire', 'ff4a0c', 3),
        warm=kit.glow('Lit window', 'ffb060', 3),
        lamp=kit.glow('Lamp', 'ffe2b0', 9),
        molten=molten(),
        hot=molten('Hot slag', 2.4, 0.35),
        coal=kit.natural('Coal', '1c1a19', '0c0b0b', scale=3, rough=0.5, bump=0.8, dust_amount=0.1),
    )


def molten(name='Molten slag', strength=2.2, crust=0.6):
    """Slag that glows through a dark skin. Crust runs from 0, all bright, to 1, nearly set."""
    mat = bpy.data.materials.new(name)
    g = kit.Graph(mat)
    n = g.noise(1.6, 8, 0.62, stored=True)
    heat = g.ramp(n, 0.28 + 0.2 * crust, 0.4 + 0.25 * crust)
    colour = g.mix(heat, kit.rgb('2a100a'), kit.rgb('ff4d08'))
    colour = g.mix(g.ramp(n, 0.55 + 0.1 * crust, 0.75 + 0.1 * crust), colour, kit.rgb('ff8a24'))
    power = g.tree.nodes.new('ShaderNodeMath')
    power.operation = 'MULTIPLY_ADD'
    for socket, v in zip(power.inputs, (heat, strength, 0.12)):
        g.set(socket, v)
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=colour, Roughness=0.6, Emission_Color=colour, Emission_Strength=power.outputs[0])
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


# ---------------------------------------------------------------- pieces in bulk


def facing(at, out, up=(0, 0, 1)):
    """A frame on a wall: x to the right as you look at it, y up it, z out of it."""
    out, up = Vector(out).normalized(), Vector(up)
    if abs(up.normalized().dot(out)) > 0.99:
        up = Vector((1, 0, 0))
    up = (up - out * up.dot(out)).normalized()
    frame = Matrix((up.cross(out), up, out)).transposed().to_4x4()
    frame.translation = at
    return frame


def boxes(name, pieces, material, frame=None, bevel=0.0, parent=None):
    """Many boxes as one mesh, from (size, centre) or (size, centre, turn about z in degrees)."""
    bm = bmesh.new()
    for size, at, *turn in pieces:
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[0] if turn else 0), 4, 'Z') @ Matrix.Diagonal((*size, 1))
        bmesh.ops.create_cube(bm, size=1, matrix=frame @ m if frame else m)
    kit._bevel(bm, bevel, 1)
    return kit._object(name, bm, material, parent)


def bars(name, pairs, radius, material, parent=None, sides=6, frame=None):
    """Many straight rods as one mesh, from pairs of ends. Four sides make square bar."""
    bm = bmesh.new()
    for p, q in pairs:
        p, q = Vector(p), Vector(q)
        if frame:
            p, q = frame @ p, frame @ q
        d = q - p
        m = Matrix.Translation((p + q) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        if sides == 4:
            m = m @ Matrix.Rotation(math.pi / 4, 4, 'Z')
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=radius, depth=d.length, matrix=m)
    return kit._object(name, bm, material, parent)


def rivets(name, spots, material, radius=0.035, normal=(0, 0, 1), parent=None):
    """Cheap domed rivets, from points that share a normal or from (point, normal) pairs."""
    bm = bmesh.new()
    rings = []
    for r, h in ((1.0, 0.0), (0.58, 0.68)):
        rings.append([bm.verts.new((r * math.cos(math.tau * i / 6), r * math.sin(math.tau * i / 6), h)) for i in range(6)])
    for a, b in zip(rings, rings[1:]):
        for i in range(6):
            bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]))
    bm.faces.new(rings[-1])
    places = []
    for s in spots:
        at, out = s if hasattr(s[0], '__len__') else (s, normal)
        turn = Vector((0, 0, 1)).rotation_difference(Vector(out).normalized()).to_matrix().to_4x4()
        places.append(Matrix.Translation(at) @ turn @ Matrix.Scale(radius, 4))
    return kit.stamp(name, bm, places, material, f'rivet {material.name}', parent)


def ring_spots(centre, radius, count, axis='Z', start=0.0):
    """Points and outward normals round a drum, for rivets."""
    out = []
    for i in range(count):
        a = start + math.tau * i / count
        c, s = math.cos(a), math.sin(a)
        n = Vector({'X': (0, c, s), 'Y': (c, 0, s), 'Z': (c, s, 0)}[axis])
        out.append((Vector(centre) + n * radius, n))
    return out


def edge_spots(wide, high, pitch, inset=0.07):
    """Points round the rim of a w by h plate, in its own frame."""
    x, y = wide / 2 - inset, high / 2 - inset
    nx, ny = max(2, round(2 * x / pitch) + 1), max(2, round(2 * y / pitch) + 1)
    out = [(px, side * y, 0) for px in [-x + 2 * x * i / (nx - 1) for i in range(nx)] for side in (-1, 1)]
    return out + [(side * x, py, 0) for py in [-y + 2 * y * i / (ny - 1) for i in range(1, ny - 1)] for side in (-1, 1)]


# ---------------------------------------------------------------- plate, fire and windows


def panel(name, size, frame, material, rivet, thick=0.05, pitch=0.3, radius=0.028, inset=0.07, parent=None, bevel=0.012):
    """A riveted plate of (width, height) lying on a frame."""
    wide, high = size
    boxes(name, [((wide, high, thick), (0, 0, thick / 2))], material, frame, bevel, parent)
    out = frame.to_3x3() @ Vector((0, 0, 1))
    rivets(name + ' rivets', [(frame @ (Vector(p) + Vector((0, 0, thick - 0.004))), out) for p in edge_spots(wide, high, pitch, inset)], rivet, radius, parent=parent)


def grille(name, size, frame, glow, metal, count=6, depth=0.1, parent=None, upright=True):
    """Fire behind a barred iron frame."""
    wide, high = size
    boxes(name + ' glow', [((wide, high, 0.02), (0, 0, 0.012))], glow, frame, parent=parent)
    t = min(0.12, 0.14 * min(wide, high) + 0.02)
    rim = [((wide + 2 * t, t, depth * 1.5), (0, s * (high + t) / 2, depth * 0.75)) for s in (-1, 1)]
    rim += [((t, high, depth * 1.5), (s * (wide + t) / 2, 0, depth * 0.75)) for s in (-1, 1)]
    boxes(name + ' rim', rim, metal, frame, 0.015, parent)
    span = wide if upright else high
    thin = span / count * 0.32
    at = [-span / 2 + span * (i + 0.5) / count for i in range(count)]
    slats = [((thin, high, depth), (p, 0, depth * 0.6)) if upright else ((wide, thin, depth), (0, p, depth * 0.6)) for p in at]
    boxes(name + ' bars', slats, metal, frame, parent=parent)


def window(name, size, frame, glow, metal, sill=None, cols=3, rows=3, parent=None):
    """A lit industrial window with glazing bars, and a stone lintel and sill."""
    wide, high = size
    boxes(name + ' light', [((wide, high, 0.04), (0, 0, 0.01))], glow, frame, parent=parent)
    grid = [((0.05, high, 0.07), (-wide / 2 + wide * i / cols, 0, 0.035)) for i in range(cols + 1)]
    grid += [((wide + 0.05, 0.05, 0.07), (0, -high / 2 + high * i / rows, 0.035)) for i in range(rows + 1)]
    boxes(name + ' bars', grid, metal, frame, parent=parent)
    if sill:
        boxes(name + ' sill', [((wide + 0.35, 0.18, 0.2), (0, -high / 2 - 0.1, 0.06)), ((wide + 0.4, 0.24, 0.16), (0, high / 2 + 0.13, 0.05))], sill, frame, 0.025, parent)


def tub(name, low, high, bottom, top, wall, material, parent=None, bevel=0.015):
    """An open bin. Low and high are its outer (x0, x1, y0, y1) at the bottom and the top."""
    bm = bmesh.new()

    def loop(rect, z, inset):
        x0, x1, y0, y1 = rect
        return [bm.verts.new((x, y, z)) for x, y in ((x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset))]

    loops = [loop(low, bottom, 0), loop(high, top, 0), loop(high, top, wall), loop(low, bottom + wall, wall)]
    bm.faces.new(loops[0])
    bm.faces.new(loops[3])
    for a, b in zip(loops, loops[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    kit._bevel(bm, bevel, 1)
    return kit._object(name, bm, material, parent)


def roofing(name, corner, along, down, material, pitch=0.42, rib=0.07, thick=0.05, parent=None):
    """A corrugated sheet from one corner, along the ridge and down the slope."""
    corner, along, down = Vector(corner), Vector(along), Vector(down)
    up = along.cross(down).normalized()
    if up.z < 0:
        up = -up
    count = max(1, round(along.length / pitch))
    outline = [((i + t) / count, h) for i in range(count) for t, h in ((0.0, 0), (0.5, 0), (0.62, rib), (0.88, rib))] + [(1.0, 0)]
    bm = bmesh.new()
    rows = [[bm.verts.new(corner + along * t + down * d + up * (h + lift)) for t, h in outline] for d, lift in ((0, 0), (1, 0), (1, -thick), (0, -thick))]
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for i in range(len(outline) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for i in (0, -1):
        bm.faces.new([r[i] for r in rows])
    return kit._object(name, bm, material, parent)


# ---------------------------------------------------------------- pipes, stacks, chain, girders


def stack(name, at, height, radius, material, band, parent, throat=None, bands=2, segments=28, taper=0.8):
    """A chimney with a flared collar, bands and a hollow mouth. Throat is the glow inside."""
    r, top = radius, radius * taper
    kit.lathe(name, [(0, r * 1.25), (height * 0.05, r * 1.25), (height * 0.07, r), (height * 0.86, top), (height * 0.88, top * 1.28), (height, top * 1.28), (height, top * 0.95), (height * 0.8, top * 0.85)], material, at=at, axis='Z', segments=segments, parent=parent)
    for i in range(bands):
        t = 0.2 + 0.55 * i / max(1, bands - 1)
        w = r + (top - r) * t
        kit.lathe(name + ' band', [(0, w), (0.01, w * 1.09), (height * 0.035 + 0.02, w * 1.09), (height * 0.035 + 0.03, w)], band, at=(at[0], at[1], at[2] + height * t), axis='Z', segments=segments, parent=parent)
    if throat:
        kit.lathe(name + ' throat', [(0, top * 0.93), (0.01, top * 0.93)], throat, at=(at[0], at[1], at[2] + height * 0.9), axis='Z', segments=segments, parent=parent)


def main(name, points, radius, material, flange, parent=None, smooth=True, collars=(0, -1)):
    """A pipe that passes through its points, with bolted flanges at some of them."""
    kit.pipe(name, kit.curve([tuple(q) for q in points], 6) if smooth else points, radius, material, parent=parent, smooth=False)
    pts = [Vector(p) for p in points]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=1.38, radius2=1.38, depth=0.5)
    places = []
    for i in collars:
        i %= len(pts)
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        places.append(Matrix.Translation(pts[i]) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4() @ Matrix.Scale(radius, 4))
    kit.stamp(name + ' flanges', bm, places, flange, f'flange {flange.name}', parent)


def sag(p, q, drop, count=9):
    """Points along a hanging chain or line between two ends."""
    a, b = Vector(p), Vector(q)
    return [a.lerp(b, i / (count - 1)) - Vector((0, 0, drop * (1 - (2 * i / (count - 1) - 1) ** 2))) for i in range(count)]


def chain(name, points, material, link=0.22, thick=0.03, parent=None):
    """Interlocking links along some points."""
    bm = bmesh.new()
    wide, half = link * 0.3, link * 0.36
    path = [(half + wide * math.cos(a), wide * math.sin(a), a) for a in (-math.pi / 2, 0, math.pi / 2)] + [(-half - wide * math.cos(a), -wide * math.sin(a), a + math.pi) for a in (-math.pi / 2, 0, math.pi / 2)]
    rings = [[bm.verts.new((x + thick * math.cos(a) * math.cos(b), y + thick * math.sin(a) * math.cos(b), thick * math.sin(b))) for b in (math.pi / 4 + math.pi / 2 * k for k in range(4))] for x, y, a in path]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    pts = [Vector(p) for p in points]
    places, gone, k = [], 0.0, 0
    for a, b in zip(pts, pts[1:]):
        d = b - a
        turn = Vector((1, 0, 0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        while gone <= d.length:
            places.append(Matrix.Translation(a + d * (gone / d.length)) @ turn @ Matrix.Rotation(math.pi / 2 * (k % 2) + 0.3, 4, 'X'))
            gone += link
            k += 1
        gone -= d.length
    places = places[len(places) // 2:] + places[:len(places) // 2]  # Paint is copied from a link in the open.
    return kit.stamp(name, bm, places, material, f'link {link} {thick} {material.name}', parent)


def truss(name, p, q, wide, high, material, bays=6, thick=0.05, ends=None, parent=None):
    """A laced box girder between two points at any slope. Ends shrinks it towards q, as a share."""
    p, q = Vector(p), Vector(q)
    ahead = (q - p).normalized()
    side = Vector((0, 0, 1)).cross(ahead)
    side = side.normalized() if side.length > 0.05 else Vector((0, 1, 0))
    up = ahead.cross(side)
    shrink = 1.0 if ends is None else ends

    def corner(t, k):
        s = 1 + (shrink - 1) * t
        return p.lerp(q, t) + side * (wide / 2 * s * (1 if k in (0, 3) else -1)) + up * (high / 2 * s * (1 if k < 2 else -1))

    chords = [(corner(0, k), corner(1, k)) for k in range(4)]
    lace = []
    for i in range(bays):
        t, u = i / bays, (i + 1) / bays
        for k in range(4):
            j = (k + 1) % 4
            lace.append((corner(t, k if i % 2 else j), corner(u, j if i % 2 else k)))
            lace.append((corner(u, k), corner(u, j)))
    lace += [(corner(0, k), corner(0, (k + 1) % 4)) for k in range(4)]
    bars(name, chords, thick, material, parent, sides=4)
    bars(name + ' lacing', lace, thick * 0.55, material, parent, sides=4)


def ladder(name, foot, head, material, across=(0, 1, 0), width=0.45, parent=None):
    p, q, w = Vector(foot), Vector(head), Vector(across).normalized() * width / 2
    count = max(2, round((q - p).length / 0.3))
    pairs = [(p + w * s, q + w * s) for s in (-1, 1)]
    pairs += [(p.lerp(q, (i + 0.5) / count) - w, p.lerp(q, (i + 0.5) / count) + w) for i in range(count)]
    return bars(name, pairs, 0.022, material, parent, sides=5)


def wheel(name, radius, width, at, axis, material, spokes=6, teeth=0, rim=0.13, parent=None):
    """A spoked flywheel, or a cog when it has teeth."""
    r = radius
    kit.lathe(name + ' rim', [(-width / 2, r * (1 - rim)), (-width / 2, r), (width / 2, r), (width / 2, r * (1 - rim))], material, at=at, axis=axis, segments=48, parent=parent, ring=True)
    kit.lathe(name + ' hub', [(-width * 0.75, r * 0.1), (-width * 0.7, r * 0.17), (width * 0.7, r * 0.17), (width * 0.75, r * 0.1)], material, at=at, axis=axis, segments=20, parent=parent)
    turn = {'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X'), 'Z': Matrix.Identity(4)}[axis]
    frame = Matrix.Translation(at) @ turn
    arms = []
    for i in range(spokes):
        a = math.tau * i / spokes
        arms.append(((r * 0.78, r * 0.09, width * 0.5), (r * 0.52 * math.cos(a), r * 0.52 * math.sin(a), 0), math.degrees(a)))
    boxes(name + ' spokes', arms, material, frame, 0.01, parent)
    if teeth:
        size = math.tau * r / teeth * 0.5
        boxes(name + ' teeth', [((size * 1.5, size, width * 0.9), ((r + size * 0.6) * math.cos(a), (r + size * 0.6) * math.sin(a), 0), math.degrees(a)) for a in (math.tau * i / teeth for i in range(teeth))], material, frame, size * 0.15, parent)


# ---------------------------------------------------------------- running gear


def gear(y, side, wheels, paint, parent, width=0.56, spacing=0.17):
    """One track: dished road wheels with a ring of nuts, and linked shoes round them all.

    Wheels are (x, z, radius), and the bottom ones need z = radius + 0.06. Side is the way out.
    """
    nuts = []
    for i, (x, z, r) in enumerate(wheels):
        w = width / 0.56
        hub = [(-0.2 * w, r * 0.9), (-0.17 * w, r), (0.17 * w, r), (0.2 * w, r * 0.9), (0.2 * w, r * 0.62), (0.13 * w, r * 0.54), (0.22 * w, r * 0.28), (0.26 * w, r * 0.2)]
        obj = kit.lathe(f'Wheel {i}', [(a * side, b) for a, b in hub], paint.dark, at=(x, y, z), axis='Y', segments=30, parent=parent)
        kit.repeats(obj, f'kharsa wheel {side}', 1)
        nuts += [(p, (0, side, 0)) for p, _ in ring_spots((x, y + side * 0.2 * w, z), r * 0.76, 8, 'Y')]
    rivets('Wheel nuts', nuts, paint.steel, 0.026, parent=parent)
    kit.track(wheels, y, paint.dark, parent, spacing=spacing, width=width)


def crawler(y, wheels, paint, parent, width=1.0, spacing=0.42, side=1):
    """A heavy crawler track: broad ribbed shoes on big wheels, cheap enough to use eight times."""
    for i, (x, z, r) in enumerate(wheels):
        w = width * 0.4
        obj = kit.lathe(f'Crawler wheel {i}', [(a * side, b * r) for a, b in ((-w, 0.95), (w * 0.9, 1.0), (w, 0.92), (w, 0.68), (w * 0.7, 0.6), (w * 1.15, 0.32), (w * 1.2, 0.2))], paint.dark, at=(x, y, z), axis='Y', segments=20, parent=parent)
        kit.repeats(obj, f'crawler wheel {side}', 1)
    bm = bmesh.new()
    for size, at in (((spacing * 0.9, width, 0.09), (0, 0, 0)), ((spacing * 0.2, width, 0.11), (spacing * 0.2, 0, -0.08))):
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)))
    places = [Matrix.Translation((x, y, z)) @ Matrix.Rotation(-a, 4, 'Y') for x, z, a in kit.belt([(x, z, r + 0.06) for x, z, r in wheels], spacing)]
    kit.stamp('Crawler shoes', bm, places, paint.dark, f'crawler {width} {spacing}', parent)


def headlamp(at, paint, parent, radius=0.13):
    """A forward-facing lamp in a steel bucket."""
    r = radius
    kit.lathe('Headlamp', [(-r, r * 0.5), (-r * 0.4, r * 0.95), (r * 0.5, r), (r * 0.55, r * 0.8)], paint.steel, at=at, segments=20, parent=parent)
    kit.lathe('Headlamp glass', [(0, r * 0.8), (0.015, r * 0.7)], paint.lamp, at=(at[0] + r * 0.52, at[1], at[2]), segments=20, parent=parent)


# ---------------------------------------------------------------- loads


def heap(name, low, high, bottom, rise, material, parent=None, seed=0, rough=0.16, cells=14, sharp=False):
    """A rounded mound filling the rectangle from low (x, y) to high (x, y). Sharp breaks it into lumps."""
    bm = bmesh.new()
    grid = []
    for i in range(cells + 1):
        line = []
        for j in range(cells + 1):
            u, v = i / cells, j / cells
            swell = max(0.0, (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)) ** 0.5
            x, y = low[0] + (high[0] - low[0]) * u, low[1] + (high[1] - low[1]) * v
            bump = noise.cell(Vector((x * 5.3, y * 5.3, seed * 5.1))) if sharp else noise.noise(Vector((x * 1.9, y * 1.9, seed * 5.1)))
            z = bottom + rise * swell + rough * bump * (0.3 + swell)
            line.append(bm.verts.new((x, y, z)))
        grid.append(line)
    for i in range(cells):
        for j in range(cells):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    return kit._object(name, bm, material, parent, smooth=False)


def crystals(name, low, high, bottom, rise, count, material, parent=None, seed=1, size=(0.12, 0.3)):
    """A load of halcite: blunt six-sided shards strewn over a mound."""
    heap(name + ' bed', low, high, bottom - 0.08, rise, material, parent, seed, cells=18, sharp=True)
    rng = random.Random(seed)
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.tau * i / 6), r * math.sin(math.tau * i / 6), h)) for i in range(6)] for r, h in ((0.3, -0.5), (0.42, 0.0), (0.36, 0.75))]
    for a, b in zip(rings, rings[1:]):
        for i in range(6):
            bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]))
    tip = bm.verts.new((0.08, 0.05, 1.25))
    for i in range(6):
        bm.faces.new((rings[2][i], rings[2][(i + 1) % 6], tip))
    places = []
    for _ in range(count):
        u, v = rng.uniform(0.05, 0.95), rng.uniform(0.05, 0.95)
        swell = max(0.0, (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)) ** 0.5
        at = (low[0] + (high[0] - low[0]) * u, low[1] + (high[1] - low[1]) * v, bottom + rise * swell)
        lean = Matrix.Rotation(rng.uniform(0, math.tau), 4, 'Z') @ Matrix.Rotation(rng.uniform(0.1, 1.25), 4, 'Y')
        places.append(Matrix.Translation(at) @ lean @ Matrix.Scale(rng.uniform(*size), 4))
    places.sort(key=lambda m: -m.translation.z)  # The first is the one that gets painted, so not a buried one.
    kit.stamp(name, bm, places, material, 'halcite shard', parent)


def scrap(name, low, high, bottom, rise, count, paint, parent=None, seed=1, size=1.0):
    """Broken plate, pipe, beams and cogs thrown on a mound."""
    heap(name + ' bed', low, high, bottom, rise * 0.8, paint.rust, parent, seed, rough=0.3)
    rng = random.Random(seed)
    for i in range(count):
        u, v = rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88)
        swell = ((1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)) ** 0.5
        at = (low[0] + (high[0] - low[0]) * u, low[1] + (high[1] - low[1]) * v, bottom + rise * swell)
        turn = (rng.uniform(-38, 38), rng.uniform(-38, 38), rng.uniform(0, 180))
        material = rng.choice((paint.rust, paint.steel, paint.burnt, paint.plate, paint.dark))
        kind = i % 5
        if kind == 0:
            kit.box(name + ' sheet', (rng.uniform(0.5, 0.9) * size, rng.uniform(0.35, 0.6) * size, 0.03), at, material, bevel=0.006, rot=turn, parent=parent)
        elif kind == 1:
            obj = kit.lathe(name + ' pipe', [(-0.4 * size, 0.07 * size), (0.4 * size, 0.07 * size), (0.4 * size, 0.055 * size), (-0.4 * size, 0.055 * size)], material, at=at, segments=12, parent=parent, ring=True)
            obj.rotation_euler = [math.radians(a) for a in turn]
        elif kind == 2:
            long = rng.uniform(0.7, 1.2) * size
            obj = boxes(name + ' beam', [((long, 0.16 * size, 0.025), (0, 0, s * 0.08 * size)) for s in (-1, 1)] + [((long, 0.025, 0.16 * size), (0, 0, 0))], material, parent=parent)
            obj.location, obj.rotation_euler = at, [math.radians(a) for a in turn]
        elif kind == 3:
            r = rng.uniform(0.16, 0.26) * size
            obj = boxes(name + ' cog', [((r * 0.45, r * 0.35, 0.07), (r * math.cos(a), r * math.sin(a), 0), math.degrees(a)) for a in (math.tau * k / 9 for k in range(9))], material, parent=parent)
            disc = kit.lathe(name + ' cog disc', [(-0.03, r * 0.3), (-0.03, r), (0.03, r), (0.03, r * 0.3)], material, axis='Z', segments=18, parent=parent, ring=True)
            for o in (obj, disc):
                o.location, o.rotation_euler = at, [math.radians(a) for a in turn]
        else:
            kit.box(name + ' block', [rng.uniform(0.18, 0.4) * size for _ in range(3)], at, material, bevel=0.02, rot=turn, parent=parent)
