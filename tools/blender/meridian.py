"""What the Meridian Compact's assets share: gelcoat and alloy, skirts, ducted fans, wings, sails.

    p = meridian.paints()
    meridian.skirt(form, p.rubber, hull)
    fan = meridian.ducted_fan(p, 'Fan0', (-3, 1, 1.9), 0.62, hull)     a part to return from build()
"""
import math
import random
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import kit


def paints(fine=False, dust=1.0):
    """Every material the faction uses. Fine is for soldiers, whose edges would all chip otherwise.

    Dust scales the salt on low surfaces: 0 for aircraft, which are only modelled near the ground.
    """
    if fine:
        shell, team = gel('Gelcoat', 'c4c8c3', dust=0.35), gel('Team paint', '0f6f70', team=True)
    else:
        shell = kit.painted('Gelcoat', 'c9cdc8', bare='8f938f', rough=0.28, wear=0.12, dust_amount=0.3 * dust, dust_soft=0.3)
        team = kit.painted('Team paint', '0f6f70', bare='c2c6c2', rough=0.28, wear=0.16, dust_amount=0.2 * dust, team=True, dust_soft=0.3)
    return SimpleNamespace(
        shell=shell,
        team=team,
        alloy=kit.painted('Brushed alloy', '8d9294', bare='c4c8c8', rough=0.34, wear=0.3, dust_amount=0.2 * dust, metal_paint=0.9),
        brass=kit.painted('Brass', 'a67c36', bare='d9b468', rough=0.3, wear=0.3, dust_amount=0.12 * dust, metal_paint=0.92),
        rubber=kit.painted('Skirt', '1d2021', bare='2c2f30', rough=0.78, wear=0.1, dust_amount=0.55 * dust, dust_soft=0.35),
        dark=kit.painted('Fittings', '2a2f33', bare='6f7679', rough=0.45, wear=0.3, dust_amount=0.3 * dust),
        glass=gel('Glass', '0a1f25', rough=0.03, dust=0.12 * dust),
        lens=gel('Lens glass', '6db4b3', rough=0.03, dust=0.05 * dust),
        mirror=kit.painted('Mirror', 'aebfc4', bare='d5e2e4', rough=0.06, wear=0.0, dust_amount=0.05 * dust, metal_paint=0.95),
        crystal=kit.painted('Pale crystal', 'd9eaee', bare='f0fbff', rough=0.1, wear=0.0, dust_amount=0.03 * dust),
        glint=kit.glow('Crystal glint', 'a4e2ee', 1.5),
        teak=kit.natural('Teak', '8a6a48', '6c5036', scale=2.4, stretch=(1, 9, 9), rough=0.65, bump=0.3, depth=0.008),
        concrete=kit.natural('Quay stone', '9a9b95', '7d7f79', scale=1.1, rough=0.88, bump=0.35, dust_amount=0.6 * dust),
        grip=kit.painted('Deck grip', '6b7274', bare='8b9294', rough=0.8, wear=0.1, dust_amount=0.35 * dust),
        water=gel('Water', '0b4a52', rough=0.02, dust=0),
        lamp=kit.glow('Lamp', 'd8f4ff', 9),
        window=kit.glow('Cabin light', 'ffc27a', 2.4),
        brine=kit.glow('Brine', '2bd3bd', 2.6),
        beacon=kit.glow('Beacon', '2fe0d0', 12),
    )


def gel(name, colour, rough=0.32, dust=0.2, team=False):
    """Glossy paint that never chips, for pieces too small for painted(), which would wear them bare."""
    mat = bpy.data.materials.new(name)
    g = kit.Graph(mat)
    mat['team'] = team
    base = g.tree.nodes.new('ShaderNodeRGB')
    base.name = 'Paint'
    base.outputs[0].default_value = kit.rgb(colour)
    broad, fine = g.noise(5, stored=True), g.noise(45, 8, 0.7, stored=True)
    mixed = g.mix(g.math('MULTIPLY', g.ramp(broad, 0.35, 0.75), 0.16), base.outputs[0], (0, 0, 0, 1))
    mixed = g.mix(g.math('MULTIPLY', g.stored('each').outputs[2], 0.1), mixed, (0, 0, 0, 1))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.crevices(0.07), 0.25, 0.9), 0.75), mixed, kit.rgb('17130f'))
    height = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(height.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    low = g.math('SUBTRACT', 1.0, g.ramp(height.outputs['Z'], 0.05, 0.9))
    dusty = g.math('MULTIPLY', g.math('MULTIPLY', g.math('ADD', low, 0.08), g.ramp(fine, 0.25, 0.75)), dust)
    mixed = g.mix(dusty, mixed, kit.rgb('9c8a6d'))
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=mixed, Metallic=0.0, Roughness=g.math('ADD', rough, g.math('MULTIPLY', fine, 0.14)))
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


# ---------------------------------------------------------------- shapes


def pipe(name, points, radius, material, parent=None, smooth=True):
    """kit.pipe with only as many sides and steps as its thickness needs. Thin rails add up otherwise."""
    obj = kit.pipe(name, points, radius, material, parent=parent, smooth=smooth)
    obj.data.bevel_resolution = 1 if radius < 0.05 else 2 if radius < 0.12 else 4
    obj.data.resolution_u = 4 if radius < 0.12 else 7
    return obj


def frame(at, rot, parent):
    """A tilted or shifted corner to build in. It joins its parent's part, so never return it."""
    f = bpy.data.objects.new('Frame', None)
    bpy.context.scene.collection.objects.link(f)
    f.location = at
    f.rotation_euler = [math.radians(a) for a in rot]
    f.parent = parent
    return f


def stack(name, sections, material, at=(0, 0, 0), square=4.0, around=48, ring=False, parent=None):
    """An upright loft through (z, half length, half width[, shift along x]) sections.

    Deckhouses, funnels, hoppers. A ring joins the last section to the first, leaving it open.
    """
    bm = bmesh.new()
    rings = []
    for z, long, wide, *shift in sections:
        loop = []
        for i in range(around):
            a = math.tau * (i + 0.5) / around
            c, s = math.cos(a), math.sin(a)
            loop.append(bm.verts.new(((shift[0] if shift else 0) + long * math.copysign(abs(c) ** (2 / square), c), wide * math.copysign(abs(s) ** (2 / square), s), z)))
        rings.append(loop)
    for a, b in zip(rings, rings[1:] + rings[:1] if ring else rings[1:]):
        for i in range(around):
            j = (i + 1) % around
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if not ring:
        bm.faces.new(rings[0])
        bm.faces.new(reversed(rings[-1]))
    obj = kit._object(name, bm, material, parent)
    obj.location = at
    return obj


def sheet(name, rows, material, thick=0.06, parent=None):
    """A thickened surface through a grid of points: sails, petals, awnings, mudguards."""
    grid = [[Vector(p) for p in row] for row in rows]
    n, m = len(grid), len(grid[0])
    bm = bmesh.new()
    sides = []
    for sign in (1, -1):
        verts = []
        for i in range(n):
            line = []
            for j in range(m):
                du = grid[i][min(j + 1, m - 1)] - grid[i][max(j - 1, 0)]
                dv = grid[min(i + 1, n - 1)][j] - grid[max(i - 1, 0)][j]
                normal = du.cross(dv)
                if normal.length < 1e-7:  # Points that meet at a tip borrow the next row's normal.
                    k = i - 1 if i else 1
                    normal = (grid[k][min(j + 1, m - 1)] - grid[k][max(j - 1, 0)]).cross(dv)
                line.append(bm.verts.new(grid[i][j] + normal.normalized() * thick / 2 * sign))
            verts.append(line)
        sides.append(verts)
    top, low = sides
    for i in range(n - 1):
        for j in range(m - 1):
            bm.faces.new((top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]))
            bm.faces.new((low[i][j], low[i + 1][j], low[i + 1][j + 1], low[i][j + 1]))
    rim = [(0, j) for j in range(m)] + [(i, m - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((top[a[0]][a[1]], low[a[0]][a[1]], low[b[0]][b[1]], top[b[0]][b[1]]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return kit._object(name, bm, material, parent)


def wing(name, sections, material, upright=False, around=24, parent=None):
    """A streamlined fin through (span, leading x, trailing x, height, thickness) sections.

    It spans along Y, or along Z if upright, when height becomes the offset along Y.
    """
    bm = bmesh.new()
    rings = []
    for span, lead, trail, high, thick in sections:
        loop = []
        for i in range(around):
            a = math.tau * i / around
            t = (1 - math.cos(a)) / 2
            x = lead + (trail - lead) * t
            half = thick * 0.5 * (2.6 * math.sqrt(t) * (1 - t) + 0.06 * (1 - t))
            off = high + math.copysign(half, math.sin(a)) * (1 if abs(math.sin(a)) > 1e-6 else 0)
            loop.append(bm.verts.new((x, off, span) if upright else (x, span, off)))
        rings.append(loop)
    for a, b in zip(rings, rings[1:]):
        for i in range(around):
            j = (i + 1) % around
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(reversed(rings[-1]))
    return kit._object(name, bm, material, parent)


def carve(obj, *tools):
    """Cuts other shapes out of one: cockpits, hoppers, wing fans. The cut faces wear the tool's paint."""
    for tool in tools:
        tool.parent = None
        cut = obj.modifiers.new('Cut', 'BOOLEAN')
        cut.object = tool
        cut.operation = 'DIFFERENCE'
        cut.solver = 'EXACT'
        cut.material_mode = 'TRANSFER'
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        obj.modifiers.clear()
        obj.data = mesh
        bpy.data.objects.remove(tool)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(32))
    return obj


def arc(radius, start, stop, steps, squash=1.0, lift=0.0):
    """(height, radius) points round part of a circle, in degrees up from its waist: domes, for lathe."""
    out = []
    for i in range(steps + 1):
        a = math.radians(start + (stop - start) * i / steps)
        out.append((lift + radius * math.sin(a) * squash, max(radius * math.cos(a), 0.004)))
    return out


def ring(count, radius, z=0.0, start=0.0, sweep=360.0, centre=(0, 0)):
    """Matrices evenly round a circle, each with its own X pointing outward."""
    n = count if sweep >= 360 else count - 1
    out = []
    for i in range(count):
        a = math.radians(start + sweep * i / n)
        out.append(Matrix.Translation((centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a), z)) @ Matrix.Rotation(a, 4, 'Z'))
    return out


def place(at, rot=(0, 0, 0)):
    return Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


_boxes = [0]


def boxes(name, size, places, material, bevel=0.02, parent=None, segments=1):
    """One box at many matrices, as a single mesh: treads, mullions, slats, windows."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    kit._bevel(bm, bevel, segments)
    _boxes[0] += 1
    return kit.stamp(name, bm, places, material, f'{name} {_boxes[0]}', parent)


def rods(name, ends, radius, material, parent=None, segments=8):
    """Straight bars between pairs of points, as a single mesh."""
    bm = bmesh.new()
    for a, b in ends:
        a, b = Vector(a), Vector(b)
        d = b - a
        turn = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=d.length, matrix=Matrix.Translation((a + b) / 2) @ turn)
    return kit._object(name, bm, material, parent)


# ---------------------------------------------------------------- boats


def outline(form, out=0.0, steps=10):
    """The closed deck edge of a hull form, as (x, y) points, pushed outward a little."""
    middle = (form[0][0] + form[-1][0]) / 2
    grow = 1 + out / max(form[-1][0] - middle, 0.1)
    edge = [(middle + (x - middle) * grow, max(w + out, 0.05)) for x, w in kit.curve([(f[0], f[1]) for f in form], steps)]
    return [(x, -w) for x, w in edge] + [(x, w) for x, w in reversed(edge)]


def along(loop, count):
    """(x, y, degrees) evenly round a closed loop."""
    lengths = [math.dist(loop[i], loop[(i + 1) % len(loop)]) for i in range(len(loop))]
    total, found, i, run = sum(lengths), [], 0, 0.0
    for k in range(count):
        want = total * k / count
        while run + lengths[i] < want:
            run += lengths[i]
            i += 1
        a, b = loop[i], loop[(i + 1) % len(loop)]
        t = (want - run) / max(lengths[i], 1e-6)
        found.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
    return found


def skirt(form, material, parent, out=0.12, low=0.36, top=0.72, finger=0.105, square=3.2):
    """The soft cushion of any hull form: a rolled bag over a row of fingers that brush the ground."""
    middle = (form[0][0] + form[-1][0]) / 2
    grow = 1 + out / (form[-1][0] - middle)
    bag = kit.curve([(middle + (x - middle) * grow, w + out, low, top) for x, w, *_ in form], 5)
    # Round both ends over, so the bag never shows a flat cut.
    tuck = (top - low) * 0.32
    for end, way in ((0, -1), (-1, 1)):
        x, w, *_ = bag[end]
        for i in range(1, 5):
            a = math.pi / 2 * i / 4
            tip = (x + way * tuck * math.sin(a), max(w - tuck * 1.2 * (1 - math.cos(a)), w * 0.4), low + tuck * (1 - math.cos(a)), top - tuck * (1 - math.cos(a)))
            bag = bag + [tip] if way > 0 else [tip] + bag
    kit.loft('Bag', bag, material, square=square, around=32, parent=parent)
    loop = outline(form, out * 0.45, 12)
    round_ = sum(math.dist(loop[i], loop[i - 1]) for i in range(len(loop)))
    bm = bmesh.new()
    tall = low + 0.04
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=finger * 0.8, radius2=finger * 1.18, depth=tall)
    kit.stamp('Fingers', bm, [place((x, y, tall / 2 + 0.03), (0, 0, a)) for x, y, a in along(loop, round(round_ / (finger * 2.05)))], material, 'finger', parent)


def seam(name, form, x, material, parent, square=3.4, radius=0.007, reach=180):
    """A panel gap across a loft at one x, over its top. Form is what the loft was given, curved."""
    a, b = next(((p, q) for p, q in zip(form, form[1:]) if p[0] <= x <= q[0]), (form[-2], form[-1]))
    t = (x - a[0]) / max(b[0] - a[0], 1e-6)
    _, w, lo, hi = (p + (q - p) * t for p, q in zip(a[:4], b[:4]))
    points = []
    for i in range(25):
        r = math.radians(90 - reach / 2 + reach * i / 24)
        c, s = math.cos(r), math.sin(r)
        points.append((x, (w + 0.001) * math.copysign(abs(c) ** (2 / square), c), (lo + hi) / 2 + ((hi - lo) / 2 + 0.001) * math.copysign(abs(s) ** (2 / square), s)))
    return pipe(name, points, radius, material, parent=parent, smooth=False)


def rotor(name, radius, hub, count, material, parent, axis='X', chord=0.24, pitch=40, twist=22, thick=0.05, sweep=0.0, hand=1):
    """Twisted blades from a hub out to a radius, turning about X or Z. Chord is a share of the radius."""
    bm = bmesh.new()
    rings = []
    for i in range(6):
        t = i / 5
        r = hub * 0.7 + (radius - hub * 0.7) * t
        wide = chord * radius * (0.62 + 0.62 * math.sin(math.pi * (0.12 + 0.72 * t)))
        a = math.radians(pitch - twist * t) * hand
        loop = []
        for k in range(10):
            b = math.tau * k / 10
            y, x = wide / 2 * math.cos(b), thick * radius * (1 - 0.6 * t) / 2 * math.sin(b)
            loop.append(bm.verts.new((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a) + sweep * radius * t * t, r)))
        rings.append(loop)
    for p, q in zip(rings, rings[1:]):
        for k in range(10):
            bm.faces.new((p[k], p[(k + 1) % 10], q[(k + 1) % 10], q[k]))
    bm.faces.new(rings[0])
    bm.faces.new(reversed(rings[-1]))
    turn = Matrix.Rotation(-math.pi / 2, 4, 'Y') if axis == 'Z' else Matrix()
    _boxes[0] += 1
    return kit.stamp(name, bm, [turn @ Matrix.Rotation(math.tau * i / count, 4, 'X') for i in range(count)], material, f'{name} {_boxes[0]}', parent)


def ducted_fan(p, name, at, radius, parent, turns=7, axis='X', count=7, guard=True, long=1.0, band=True, body=None):
    """A shrouded fan. Returns the turning part, which build() must hand back."""
    k = radius / 0.6
    duct = [(-0.42 * long, 0.62), (-0.36 * long, 0.69), (0.1 * long, 0.72), (0.34 * long, 0.66), (0.36 * long, 0.6), (0.1 * long, 0.575), (-0.4 * long, 0.585)]
    kit.lathe('Duct', [(a * k, r * k) for a, r in duct], body or p.shell, at=at, axis=axis, segments=48, parent=parent, ring=True)
    if band:
        kit.lathe('Duct band', [(a * k * long, r * k) for a, r in ((-0.08, 0.7), (-0.05, 0.742), (0.08, 0.742), (0.11, 0.7))], p.team, at=at, axis=axis, segments=48, parent=parent, ring=True)
    fan = kit.part(name, at, parent, kit.spin(axis, turns))
    kit.lathe('Spinner', [(-0.3 * k, 0.05 * k), (-0.2 * k, 0.13 * k), (0.1 * k, 0.15 * k), (0.25 * k, 0.09 * k), (0.32 * k, 0.02 * k)], p.alloy, axis=axis, segments=24, parent=fan)
    rotor('Blades', radius * 0.95, 0.15 * k, count, p.dark, fan, axis=axis, hand=1 if turns > 0 else -1)
    if guard:
        x, y, z = at
        back = -0.4 * k * long
        bars = []
        for i in range(3):
            a = math.pi * i / 3 + 0.3
            c, s = radius * math.cos(a), radius * math.sin(a)
            bars.append((((x + back, y - c, z - s), (x + back, y + c, z + s)) if axis == 'X' else ((x - c, y - s, z - back), (x + c, y + s, z - back))))
        rods('Guard', bars, 0.014 * k, p.alloy, parent)
        for r in (0.3, 0.62):
            kit.lathe('Guard ring', [(back - 0.012 if axis == 'X' else -back - 0.012, r * radius - 0.012), (back + 0.012 if axis == 'X' else -back + 0.012, r * radius - 0.012), (back if axis == 'X' else -back, r * radius + 0.014)], p.alloy, at=at, axis=axis, segments=32, parent=parent, ring=True)
    return fan


def rail(p, points, parent, height=0.3, spacing=0.6, thick=0.013, name='Rail'):
    """A slim yacht rail. Points are on the deck."""
    pipe(name, [(x, y, z + height) for x, y, z in points], thick, p.alloy, parent=parent, smooth=False)
    pts = [Vector(q) for q in points]
    posts = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        posts += [a.lerp(b, i / n) for i in range(n)]
    rods(name + ' posts', [(q, q + Vector((0, 0, height))) for q in posts + pts[-1:]], thick * 0.85, p.alloy, parent, segments=6)


def hatch(p, at, size, parent, rot=(0, 0, 0), material=None):
    """A deck hatch with a dark gap round it, two hinges and a handle."""
    f = frame(at, rot, parent)
    a, b = size
    kit.box('Hatch gap', (a + 0.04, b + 0.04, 0.02), (0, 0, 0), p.dark, bevel=0.006, parent=f)
    kit.box('Hatch', (a, b, 0.045), (0, 0, 0.012), material or p.shell, bevel=0.014, parent=f)
    for side in (-1, 1):
        kit.box('Hinge', (0.06, 0.05, 0.03), (-a / 2, side * b * 0.3, 0.035), p.alloy, bevel=0.008, parent=f)
    kit.box('Handle', (0.03, 0.14, 0.025), (a * 0.36, 0, 0.045), p.alloy, bevel=0.008, parent=f)


def vents(p, at, count, wide, parent, pitch=0.12, rot=(0, 0, 0), tilt=28):
    """A bank of dark louvres on a deck, running along X."""
    f = frame(at, rot, parent)
    kit.box('Vent well', (count * pitch + 0.06, wide + 0.06, 0.02), (0, 0, 0), p.dark, bevel=0.006, parent=f)
    boxes('Louvres', (pitch * 0.72, wide, 0.02), [place(((i - (count - 1) / 2) * pitch, 0, 0.03), (0, tilt, 0)) for i in range(count)], p.alloy, bevel=0.005, parent=f)


def beacon(p, at, parent, size=0.05, material=None):
    kit.lathe('Marker base', [(0, size * 1.3), (size * 0.5, size * 1.2)], p.dark, at=at, axis='Z', segments=16, parent=parent)
    kit.lathe('Marker', [(size * 0.5, size), (size * 1.3, size), (size * 1.9, size * 0.5)], material or p.beacon, at=at, axis='Z', segments=16, parent=parent)


def radar(p, name, at, parent, wide=0.7, turns=0.4, post=0.4):
    """A yacht's open-array radar: a little drum, and a bar that turns on it. Returns the bar's part."""
    kit.lathe('Radar post', [(-post, wide * 0.05), (-0.1, wide * 0.05), (-0.09, wide * 0.17), (-0.03, wide * 0.17), (0, wide * 0.1)], p.shell, at=at, axis='Z', segments=24, parent=parent)
    bar = kit.part(name, at, parent, kit.spin('Z', turns))
    kit.box('Radar bar', (wide * 0.13, wide, wide * 0.11), (0, 0, wide * 0.09), p.shell, bevel=wide * 0.04, parent=bar)
    kit.box('Radar face', (wide * 0.02, wide * 0.9, wide * 0.06), (wide * 0.062, 0, wide * 0.09), p.dark, bevel=0, parent=bar)
    return bar


def crystals(name, low, high, count, p, parent, size=(0.12, 0.3), heap=0.3, seed=3):
    """A heap of loose pale crystal over a rectangle, some still charged and glowing. It is highest in the middle, by heap metres."""
    rng = random.Random(seed)
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.tau * i / 6), r * math.sin(math.tau * i / 6), z)) for i in range(6)] for r, z in ((0.2, -0.5), (0.3, -0.36), (0.27, 0.24))]
    tip = bm.verts.new((0.05, 0.02, 0.6))
    for a, b in zip(rings, rings[1:]):
        for i in range(6):
            bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]))
    bm.faces.new(rings[0])
    for i in range(6):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 6], tip))
    cx, cy = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
    a, b = (high[0] - low[0]) / 2, (high[1] - low[1]) / 2
    places = []
    for _ in range(count):
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        z = low[2] + heap * max(0.0, math.cos(u * 1.45) * math.cos(v * 1.45)) + rng.uniform(-0.03, 0.05)
        s = rng.uniform(*size)
        places.append(place((cx + u * a, cy + v * b, z), (rng.uniform(-75, 75), rng.uniform(-75, 75), rng.uniform(0, 360))) @ Matrix.Scale(s, 4))
    lit = max(1, count // 6)
    kit.stamp(name + ' glint', bm.copy(), places[:lit], p.glint, name + ' glint', parent)
    kit.stamp(name, bm, places[lit:], p.crystal, name, parent)
    kit.blob(name + ' bed', (a * 2.05, b * 2.05, heap * 2.0), (cx, cy, low[2] - 0.02), p.crystal, lumps=0.1, sharp=True, detail=3, parent=parent)


# ---------------------------------------------------------------- buildings


def ports(p, name, points, radius, normal, parent, lit=None):
    """Round windows in alloy rims, all facing the same way."""
    turn = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix().to_4x4()
    for label, r, depth, paint in (('rim', radius * 1.25, 0.05, p.alloy), ('pane', radius, 0.075, lit or p.window)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r * 0.94, depth=depth)
        kit.stamp(f'{name} {label}', bm, [Matrix.Translation(q) @ turn for q in points], paint, f'{name} {label}', parent)


def bollards(p, points, parent, size=0.14):
    bm = bmesh.new()
    for r1, r2, z, h in ((1, 0.8, 0.5, 1.0), (1.35, 1.35, 1.15, 0.35), (1.35, 0.7, 1.45, 0.25)):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r1 * size, radius2=r2 * size, depth=h * size, matrix=Matrix.Translation((0, 0, z * size)))
    _boxes[0] += 1
    kit.stamp('Bollards', bm, [Matrix.Translation(q) for q in points], p.dark, f'bollard {_boxes[0]}', parent)


def quay(p, size, parent, lift=0.3):
    """The usual foundation, edged in white, with fenders and bollards at the corners."""
    kit.footing(size, p.concrete, parent, lift=lift)
    half = size * 2 - 0.25
    stack('Quay edge', [(lift - 0.02, half, half), (lift + 0.07, half - 0.02, half - 0.02), (lift + 0.07, half - 0.22, half - 0.22), (lift - 0.02, half - 0.22, half - 0.22)], p.shell, square=30, around=64, ring=True, parent=parent)
    bollards(p, [(sx * (half - 0.45), sy * (half - 0.45), lift) for sx in (-1, 1) for sy in (-1, 1)], parent, size=0.1 + 0.015 * size)
    return half


def ladder(p, foot, head, parent, wide=0.4, spacing=0.3, thick=0.02):
    """Rungs between two rails that run from foot to head, set apart along Y."""
    a, b = Vector(foot), Vector(head)
    side = Vector((0, wide / 2, 0))
    n = max(2, round((b - a).length / spacing))
    ends = [(a + s, b + s) for s in (side, -side)] + [(a.lerp(b, i / n) - side, a.lerp(b, i / n) + side) for i in range(1, n)]
    rods('Ladder', ends, thick, p.alloy, parent, segments=6)


def stairs(p, foot, head, wide, parent, count=10, material=None):
    """Open treads climbing from foot to head, between two stringers, with handrails."""
    a, b = Vector(foot), Vector(head)
    d = b - a
    turn = math.degrees(math.atan2(d.y, d.x))
    flat = Vector((d.x, d.y, 0)).normalized()
    side = Vector((-flat.y, flat.x, 0)) * wide / 2
    run = Vector((d.x, d.y, 0)).length
    boxes('Treads', (run / count * 1.05, wide, 0.05), [place(a.lerp(b, (i + 0.5) / count), (0, 0, turn)) for i in range(count)], material or p.teak, bevel=0.012, parent=parent)
    up = Vector((0, 0, 0.85))
    rods('Stringers', [(a + s, b + s) for s in (side, -side)], 0.05, p.alloy, parent)
    rods('Stair rail', [(a + s + up, b + s + up) for s in (side, -side)] + [(a.lerp(b, i / 4) + s, a.lerp(b, i / 4) + s + up) for i in range(5) for s in (side, -side)], 0.022, p.alloy, parent)


# ---------------------------------------------------------------- whole assemblies


def boat(p, form, parent, square=3.4, stripe=(0.44, 0.7), seams=(), steps=6, **cushion):
    """Shell, side flash, skirt and panel gaps of a hover hull. Returns the shell's filled-in sections."""
    full = kit.curve(form, steps)
    kit.loft('Shell', full, p.shell, square=square, around=48, parent=parent)
    if stripe:
        kit.loft('Flash', kit.curve([(x, w + 0.016, lo + (hi - lo) * stripe[0], lo + (hi - lo) * stripe[1]) for x, w, lo, hi in form[1:-1]], steps), p.team, square=5, around=24, parent=parent)
    skirt(form, p.rubber, parent, **cushion)
    for x in seams:
        seam('Panel gap', full, x, p.dark, parent, square=square)
    return full


def deck(full, x):
    """The half width and top of a filled-in hull form at x."""
    a, b = next(((q, r) for q, r in zip(full, full[1:]) if q[0] <= x <= r[0]), (full[-2], full[-1]))
    t = (x - a[0]) / max(b[0] - a[0], 1e-6)
    return a[1] + (b[1] - a[1]) * t, a[3] + (b[3] - a[3]) * t


def melt(*objs):
    """Turns finished pieces back into one raw shape, so that stamp can repeat it."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    for obj in objs:
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh.transform(obj.matrix_world)
        bm.from_mesh(mesh)
        bpy.data.objects.remove(obj)
    return bm


def hose(name, points, radius, material, rib, parent, spacing=0.11):
    """A fat ribbed hose along a smooth path."""
    path = [Vector(q) for q in kit.curve(points, 10)]
    pipe(name, path, radius, material, parent=parent, smooth=False)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=radius * 1.14, radius2=radius * 1.14, depth=spacing * 0.42)
    places, run = [], 0.0
    for a, b in zip(path, path[1:]):
        d = b - a
        while run < d.length:
            places.append(Matrix.Translation(a + d.normalized() * run) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4())
            run += spacing
        run -= d.length
    _boxes[0] += 1
    kit.stamp(name + ' ribs', bm, places, rib, f'{name} {_boxes[0]}', parent)


def cab(p, at, size, parent, z=1.0, roof=None, square=3.2, lean=0.12):
    """A rounded glasshouse: gelcoat sill, wraparound dark glass with alloy pillars, overhanging roof."""
    a, b = size[0] / 2, size[1] / 2
    stack('Cab sill', [(0, a, b), (z * 0.36, a * 0.99, b * 0.99), (z * 0.4, a * 0.94, b * 0.94)], p.shell, at=at, square=square, parent=parent)
    stack('Cab glass', [(z * 0.38, a * 0.95, b * 0.95), (z * 0.86, a * 0.82, b * 0.84, -lean * a)], p.glass, at=at, square=square, parent=parent)
    stack('Cab roof', [(z * 0.84, a * 0.86, b * 0.88, -lean * a), (z * 0.88, a * 0.96, b * 0.96, -lean * a), (z * 0.95, a * 0.92, b * 0.92, -lean * a), (z, a * 0.7, b * 0.7, -lean * a)], roof or p.team, at=at, square=square, parent=parent)
    pillars = []
    for deg in (28, 62, 118, 152, 208, 242, 298, 332):
        r = math.radians(deg)
        c, s = (math.copysign(abs(f(r)) ** (2 / square), f(r)) for f in (math.cos, math.sin))
        pillars.append(((at[0] + a * 0.955 * c, at[1] + b * 0.955 * s, at[2] + z * 0.38), (at[0] + a * (0.825 * c - lean), at[1] + b * 0.845 * s, at[2] + z * 0.87)))
    rods('Cab pillars', pillars, 0.018, p.alloy, parent)


def sailor(p, at, parent, turn=0, reach=0.42, tone='7a5a48', lean=0.0):
    """Someone at the controls, from the hips up: life vest, white helmet, dark visor. They face +X at turn 0."""
    f = frame(at, (0, lean, turn), parent)
    skin = kit.natural('Skin', tone, tone, scale=5, rough=0.55, bump=0.05)
    cloth = kit.natural('Crew cloth', '27343a', '1c272c', scale=9, rough=0.9, bump=0.2, depth=0.005)
    kit.tube('Crew torso', [(0, 0, 0, 0.17), (0.01, 0, 0.3, 0.19), (0.0, 0, 0.5, 0.15), (0, 0, 0.58, 0.06)], cloth, around=18, flat=0.7, parent=f)
    kit.tube('Crew vest', [(0.005, 0, 0.12, 0.2), (0.015, 0, 0.32, 0.215), (0.005, 0, 0.47, 0.17)], p.team, around=18, steps=3, flat=0.74, parent=f)
    kit.blob('Crew head', (0.19, 0.16, 0.22), (0.02, 0, 0.7), skin, lumps=0.02, detail=3, parent=f)
    kit.blob('Crew helmet', (0.27, 0.23, 0.2), (0.0, 0, 0.77), p.shell, lumps=0, detail=3, parent=f)
    kit.box('Crew visor', (0.03, 0.15, 0.06), (0.118, 0, 0.72), p.glass, bevel=0.012, parent=f)
    for side in (-1, 1):
        kit.tube('Crew arm', [(0, side * 0.2, 0.46, 0.06), (0.1, side * 0.27, 0.24, 0.05), (reach, side * 0.13, 0.26, 0.04)], cloth, around=10, steps=5, parent=f)
        kit.blob('Crew glove', (0.09, 0.07, 0.07), (reach, side * 0.13, 0.26), p.dark, lumps=0, detail=2, parent=f)


def fly(build, name, lift=2.2, **options):
    """Previews an aircraft up in the air, where its belly shows. build() itself stays round the origin."""
    def lifted():
        parts = build()
        parts[0].location.z += lift
        return parts
    kit.preview(lifted, name, **options)


def coil(name, at, radius, rise, turns, thick, material, parent, axis='Z'):
    """A helix of pipe rising from a point."""
    points = []
    for i in range(round(turns * 14) + 1):
        a = math.tau * i / 14
        c, s, h = radius * math.cos(a), radius * math.sin(a), rise * i / (turns * 14)
        points.append((at[0] + (h if axis == 'X' else c), at[1] + (h if axis == 'Y' else s if axis == 'Z' else c), at[2] + (h if axis == 'Z' else s)))
    obj = pipe(name, points, thick, material, parent=parent)
    obj.data.bevel_resolution, obj.data.resolution_u = 1, 2
    return obj


def drum(p, at, radius, wide, parent, cable=None, axis='Y'):
    """A cable drum on a cradle: coloured flanges, a hub, and layers of cable."""
    x, y, z = at
    for side in (-1, 1):
        a = side * wide / 2
        where = (x, y + a, z) if axis == 'Y' else (x + a, y, z)
        kit.lathe('Drum flange', [(-0.05, radius * 0.94), (-0.03, radius), (0.03, radius), (0.05, radius * 0.94), (0.05, radius * 0.2), (-0.05, radius * 0.2)], p.team, at=where, axis=axis, segments=48, parent=parent, ring=True)
        kit.lathe('Drum hub', [(-0.1, radius * 0.24), (0.1, radius * 0.24)], p.alloy, at=where, axis=axis, segments=24, parent=parent)
        spots = []
        for i in range(8):
            t = math.tau * i / 8
            c, s = radius * 0.72 * math.cos(t), radius * 0.72 * math.sin(t)
            spots.append((x + c, y + a + side * 0.045, z + s) if axis == 'Y' else (x + a + side * 0.045, y + c, z + s))
        kit.bolts('Drum bolts', spots, p.alloy, radius=0.05, height=0.04, normal=(0, side, 0) if axis == 'Y' else (side, 0, 0), parent=parent)
    n = max(4, round(wide / 0.13))
    laps = [q for i in range(n) for q in ((-wide * 0.46 + wide * 0.92 * i / n, radius * 0.74), (-wide * 0.46 + wide * 0.92 * (i + 0.5) / n, radius * 0.8))]
    kit.lathe('Cable', laps, cable or p.rubber, at=at, axis=axis, segments=40, parent=parent)
    for side in (-1, 1):
        size = (radius * 0.4, wide * 1.15, 0.22) if axis == 'Y' else (wide * 1.15, radius * 0.4, 0.22)
        shift = (x + side * radius * 0.62, y, z - radius * 0.92) if axis == 'Y' else (x, y + side * radius * 0.62, z - radius * 0.92)
        kit.box('Drum chock', size, shift, p.alloy, bevel=0.04, parent=parent)


def lamppost(p, at, parent, tall=2.2, arm=(0.5, 0)):
    x, y, z = at
    pipe('Lamp post', [(x, y, z), (x, y, z + tall * 0.8), (x + arm[0] * 0.3, y + arm[1] * 0.3, z + tall), (x + arm[0], y + arm[1], z + tall)], 0.045, p.shell, parent=parent)
    kit.lathe('Lamp foot', [(0, 0.13), (0.12, 0.11), (0.3, 0.06)], p.alloy, at=at, axis='Z', segments=20, parent=parent)
    kit.lathe('Lamp shade', [(-0.06, 0.13), (0.0, 0.14), (0.06, 0.06)], p.shell, at=(x + arm[0], y + arm[1], z + tall), axis='Z', segments=20, parent=parent)
    kit.lathe('Lamp glass', [(-0.09, 0.09), (-0.055, 0.115)], p.lamp, at=(x + arm[0], y + arm[1], z + tall), axis='Z', segments=20, parent=parent)


def vest(p, body, puffs=4, thick=0.03, low=1.0, high=1.45):
    """Quilted buoyancy vest: stacked puffs, a high collar, a dark placket and two webbing straps."""
    points = []
    for i in range(puffs * 6 + 1):
        t = i / (puffs * 6)
        z = low + (high - low) * t
        base = 0.178 + 0.03 * math.sin(math.pi * min(1, t * 1.15)) - 0.012 * t
        points.append((0.005 + 0.012 * t, 0, z, base + thick * (0.35 + abs(math.sin(math.pi * t * puffs)) ** 0.6)))
    kit.tube('Vest', points, p.shell, around=36, steps=1, flat=0.78, parent=body)
    kit.tube('Collar', [(-0.02, 0, 1.45, 0.12), (-0.02, 0, 1.48, 0.15), (-0.015, 0, 1.55, 0.145), (-0.01, 0, 1.58, 0.1)], p.shell, around=28, flat=0.85, parent=body)
    kit.box('Placket', (0.02, 0.035, 0.4), (0.178, 0, 1.22), p.dark, bevel=0.006, rot=(0, 1, 0), parent=body)
    for z in (1.115, 1.335):
        kit.tube('Strap', [(0.008, 0, z - 0.014, 0.224 if z > 1.2 else 0.218), (0.008, 0, z + 0.014, 0.224 if z > 1.2 else 0.218)], p.team, around=36, steps=1, flat=0.78, parent=body)
        kit.box('Buckle', (0.018, 0.075, 0.042), (0.187, 0, z), p.alloy, bevel=0.006, parent=body)
