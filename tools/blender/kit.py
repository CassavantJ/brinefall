"""Shared modelling, material and preview tools for every Brinefall asset.

Units are metres, +X is forward and Z is up, which matches how Unreal reads the exports.
"""
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- moving parts
#
# A part is a pivot that everything parented to it moves with. Its move says how the game drives it.
# Angles follow Blender: seen from the left side, positive Y turns tip the front down and swing a
# hanging leg backwards. Phases are in cycles, so 0.5 is the opposite foot.


def part(name, at=(0, 0, 0), parent=None, move=None):
    """A pivot for finish(). The first part of every asset is called Hull and has no parent."""
    pivot = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = at
    if parent:
        pivot.parent = parent
    if move:
        pivot['move'] = json.dumps(move)
    return pivot


def _move(kind, axis, amount, rate=0.0, phase=0.0):
    return {'kind': kind, 'axis': 'XYZ'.index(axis.upper()), 'amount': amount, 'rate': rate, 'phase': phase}


def aim():
    """Turns towards the target. Use it for turrets."""
    return _move('Aim', 'Z', 1)


def recoil(metres=0.3):
    """Kicks back along X when the unit fires, then eases home. Use it for guns, under a turret."""
    return _move('Recoil', 'X', metres)


def strike(axis, degrees):
    """Swings by some degrees when the unit fires: claws, hammers, throwing arms, bells."""
    return _move('Strike', axis, degrees)


def spin(axis, turns=2.0):
    """Turns for ever, in turns a second. Use it for fans, rotors, radars and flywheels."""
    return _move('Spin', axis, turns)


def roll(radius):
    """A wheel of this radius, turning about Y as the unit travels."""
    return _move('Roll', 'Y', radius)


def step(degrees=24, phase=0.0, rate=0.3, axis='Y'):
    """The upper leg: swings forward and back as the unit travels. Rate is strides a metre."""
    return _move('Step', axis, degrees, rate, phase)


def knee(degrees=40, phase=0.0, rate=0.3, axis='Y'):
    """The lower leg: folds while its upper leg swings forward. Give it that leg's phase and rate."""
    return _move('Knee', axis, degrees, rate, phase)


def sway(axis, degrees, rate=0.3, phase=0.0):
    """Rocks gently for ever, in cycles a second: branches, aerials, wings (fast and wide)."""
    return _move('Sway', axis, degrees, rate, phase)


def bob(metres, rate=0.5, phase=0.0, axis='Z'):
    """Slides to and fro for ever: pistons, pumps, floating things."""
    return _move('Bob', axis, metres, rate, phase)


def pose(pivots, walked=0.0, seconds=0.0, turn=0.0, fired=0.0):
    """Puts the parts where the game would. Fired goes from 1 at the shot to 0."""
    for pivot in pivots:
        if 'move' not in pivot:
            continue
        m = json.loads(pivot['move'])
        kind, axis, amount = m['kind'], m['axis'], m['amount']
        stride = math.tau * (walked * m['rate'] + m['phase'])
        clock = math.tau * (seconds * m['rate'] + m['phase'])
        angle = {
            'Aim': math.radians(turn),
            'Strike': math.radians(amount) * fired,
            'Spin': math.tau * amount * seconds,
            'Roll': walked / amount if kind == 'Roll' else 0,
            'Step': -math.radians(amount) * math.sin(stride),
            'Knee': math.radians(amount) * max(0.0, math.cos(stride)),
            'Sway': math.radians(amount) * math.sin(clock),
        }.get(kind)
        if angle is not None:
            pivot.rotation_euler[axis] = angle
        elif kind == 'Recoil':
            pivot.location.x -= amount * fired
        elif kind == 'Bob':
            pivot.location[axis] += amount * math.sin(clock)
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- shapes


def _object(name, bm, material, parent=None, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(32))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material:
        mesh.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


_groups = {}


def repeats(obj, group, copies):
    """Marks a mesh made of identical pieces, so they can all share one patch of texture."""
    mesh = obj.data
    each = len(mesh.polygons) // copies
    number = _groups.setdefault(group, [len(_groups) + 1, 0])
    mesh.attributes.new('group', 'INT', 'FACE').data.foreach_set('value', [number[0]] * len(mesh.polygons))
    mesh.attributes.new('copy', 'INT', 'FACE').data.foreach_set('value', [number[1] + i // each for i in range(len(mesh.polygons))])
    number[1] += copies
    return obj


def stamp(name, bm, places, material, group, parent=None):
    """Exact copies of one shape at each matrix, as a single mesh."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    points = [v.co.copy() for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([m @ p for m in places for p in points], [], [[i + k * len(points) for i in f] for k in range(len(places)) for f in faces])
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(32))
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return repeats(obj, group, len(places))


def _bevel(bm, width, segments=2):
    if width > 0:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(25)]
        bmesh.ops.bevel(bm, geom=edges, offset=width, segments=segments, profile=0.6, affect='EDGES', clamp_overlap=True)


def box(name, size, at, material, bevel=0.02, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    _bevel(bm, bevel)
    obj = _object(name, bm, material, parent)
    obj.location = at
    obj.rotation_euler = [math.radians(a) for a in rot]
    return obj


def prism(name, profile, width, material, y=0, bevel=0.03, taper=0, parent=None):
    """A side outline of (x, z) points, extruded across the vehicle. Taper narrows the top."""
    bm = bmesh.new()
    zs = [p[1] for p in profile]
    low, high = min(zs), max(zs)
    sides = []
    for side in (-1, 1):
        ring = []
        for x, z in profile:
            inset = taper * (z - low) / max(high - low, 1e-6)
            ring.append(bm.verts.new((x, y + side * (width / 2 - inset), z)))
        sides.append(ring)
    bm.faces.new(sides[0])
    bm.faces.new(reversed(sides[1]))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((sides[0][i], sides[1][i], sides[1][j], sides[0][j]))
    _bevel(bm, bevel)
    return _object(name, bm, material, parent)


def lathe(name, profile, material, at=(0, 0, 0), axis='X', segments=40, parent=None, ring=False):
    """Spins (distance along the axis, radius) points round an axis: barrels, wheels, stacks.

    A ring joins its last point back to its first, leaving a hole through the middle.
    """
    bm = bmesh.new()
    rings = []
    for along, radius in profile:
        loop = []
        for i in range(segments):
            a = math.tau * i / segments
            c, s = radius * math.cos(a), radius * math.sin(a)
            loop.append(bm.verts.new({'X': (along, c, s), 'Y': (c, along, s), 'Z': (c, s, along)}[axis]))
        rings.append(loop)
    for a, b in zip(rings, rings[1:] + rings[:1] if ring else rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if not ring:
        bm.faces.new(rings[0])
        bm.faces.new(reversed(rings[-1]))
    obj = _object(name, bm, material, parent)
    obj.location = at
    return obj


def loft(name, sections, material, y=0, square=2.6, around=40, parent=None):
    """A smooth hull through (x, half width, bottom, top) sections. Square 2 is round, 6 is boxy."""
    bm = bmesh.new()
    rings = []
    for x, wide, low, high in sections:
        ring = []
        for i in range(around):
            a = math.tau * (i + 0.5) / around
            c, s = math.cos(a), math.sin(a)
            ring.append(bm.verts.new((x, y + wide * math.copysign(abs(c) ** (2 / square), c), (low + high) / 2 + (high - low) / 2 * math.copysign(abs(s) ** (2 / square), s))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(around):
            j = (i + 1) % around
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(reversed(rings[-1]))
    return _object(name, bm, material, parent)


def curve(points, steps):
    """Fills in smoothly between rows of numbers, so a few key sections make a fair hull."""
    out = []
    for i in range(len(points) - 1):
        p0, p1, p2, p3 = (points[max(0, min(len(points) - 1, k))] for k in (i - 1, i, i + 1, i + 2))
        for s in range(steps):
            u = s / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(points[-1])]


def bolts(name, points, material, radius=0.035, height=0.022, normal=(0, 0, 1), parent=None):
    """Domed rivets at each point, all facing the same way, as one mesh."""
    bm = bmesh.new()
    turn = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=radius, radius2=radius * 0.62, depth=height)
    return stamp(name, bm, [Matrix.Translation(p) @ turn for p in points], material, f'bolt {material.name}', parent)


def pipe(name, points, radius, material, parent=None, smooth=True):
    """A cable, rail or hose through some points."""
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    spline = curve.splines.new('NURBS' if smooth else 'POLY')
    spline.points.add(len(points) - 1)
    for p, at in zip(spline.points, points):
        p.co = (*at, 1)
    if smooth:
        spline.use_endpoint_u = True
        spline.order_u = 3
    curve.materials.append(material)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def row(start, end, count):
    a, b = Vector(start), Vector(end)
    return [a.lerp(b, i / (count - 1)) for i in range(count)]


def belt(circles, spacing):
    """Evenly spaced (x, z, angle) points round the outside of some wheels: a track's path."""
    pts = []
    for cx, cz, r in circles:
        for i in range(72):
            a = math.tau * i / 72
            pts.append((round(cx + r * math.cos(a), 5), round(cz + r * math.sin(a), 5)))
    pts = sorted(set(pts))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    hull = half(pts) + half(reversed(pts))
    lengths = [math.dist(hull[i], hull[(i + 1) % len(hull)]) for i in range(len(hull))]
    total = sum(lengths)
    count = round(total / spacing)
    result, i, run = [], 0, 0.0
    for k in range(count):
        want = total * k / count
        while run + lengths[i] < want:
            run += lengths[i]
            i += 1
        a, b = hull[i], hull[(i + 1) % len(hull)]
        t = (want - run) / lengths[i]
        result.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.atan2(b[1] - a[1], b[0] - a[0])))
    return result


def tube(name, points, material, around=16, steps=6, flat=1.0, lumps=0.0, seed=0, parent=None):
    """A tapering limb through (x, y, z, radius) points: branches, tentacles, arms, bodies.

    Flat squashes it along X where it runs upright. Lumps roughen it, as a share of its radius.
    """
    from mathutils import noise

    path = curve(points, steps)
    bm = bmesh.new()
    side = None
    rings = []
    for i, (x, y, z, r) in enumerate(path):
        at = Vector((x, y, z))
        ahead = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        if side is None:
            side = ahead.cross(Vector((1, 0, 0)))
            if side.length < 0.1:
                side = ahead.cross(Vector((0, 1, 0)))
        side = (side - ahead * side.dot(ahead)).normalized()
        other = ahead.cross(side)
        ring = []
        for k in range(around):
            a = math.tau * k / around
            out = side * math.cos(a) + other * math.sin(a) * flat
            grow = 1 + lumps * noise.noise((at + out * r) * (0.9 / max(r, 0.02)) * 0.8 + Vector((seed, 0, 0))) if lumps else 1
            ring.append(bm.verts.new(at + out * max(r, 0.002) * grow))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(around):
            j = (k + 1) % around
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(reversed(rings[-1]))
    return _object(name, bm, material, parent)


def blob(name, size, at, material, lumps=0.15, scale=1.4, seed=0, detail=4, rot=(0, 0, 0), sharp=False, parent=None):
    """A lumpy ball stretched to a size: bodies, pods, boulders. Sharp makes broken facets."""
    from mathutils import noise

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=0.5)
    for v in bm.verts:
        p = v.co * 2 * scale + Vector((seed * 7.3, seed * 3.1, 0))
        n = noise.cell(p * 1.7) - 0.5 if sharp else noise.fractal(p, 0.9, 2.1, 4)
        v.co = Vector(a * b for a, b in zip(v.co * (1 + lumps * n), size))
    obj = _object(name, bm, material, parent)
    obj.location = at
    obj.rotation_euler = [math.radians(a) for a in rot]
    return obj


def lattice(name, foot, head, wide, narrow, material, bays=6, thick=0.05, parent=None):
    """A braced four-legged mast from foot to head, wide at the bottom and narrow at the top."""
    a, b = Vector(foot), Vector(head)
    bm = bmesh.new()

    def bar(p, q, r):
        d = q - p
        m = Matrix.Translation((p + q) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r, depth=d.length, matrix=m)

    def corner(t, k):
        w = (wide + (narrow - wide) * t) / 2
        return a.lerp(b, t) + Vector((w if k in (0, 3) else -w, w if k < 2 else -w, 0))

    for k in range(4):
        bar(corner(0, k), corner(1, k), thick)
        for i in range(bays):
            t, u = i / bays, (i + 1) / bays
            j = (k + 1) % 4
            bar(corner(t, k), corner(u, j), thick * 0.5)
            bar(corner(t, j), corner(u, k), thick * 0.5)
            bar(corner(u, k), corner(u, j), thick * 0.55)
    return _object(name, bm, material, parent)


def railing(name, points, material, height=0.9, spacing=0.9, thick=0.022, parent=None):
    """A handrail with posts along a path of floor points."""
    pts = [Vector(p) for p in points]
    for lift in (height, height * 0.55):
        pipe(name, [p + Vector((0, 0, lift)) for p in pts], thick, material, parent=parent, smooth=False)
    posts = []
    for p, q in zip(pts, pts[1:]):
        n = max(1, round((q - p).length / spacing))
        posts += [p.lerp(q, i / n) for i in range(n + 1)]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=thick, radius2=thick, depth=height, matrix=Matrix.Translation((0, 0, height / 2)))
    return stamp(name + ' posts', bm, [Matrix.Translation(p) for p in posts], material, f'post {name}', parent)


def clutter(name, low, high, count, material, tall=(0.15, 0.6), seed=1, parent=None):
    """Random boxes, ducts and drums over a rectangle: roof plant and yard stores. Low and high are opposite corners of its floor, at one height."""
    import random

    rng = random.Random(seed)
    for i in range(count):
        x, y = (rng.uniform(low[k], high[k]) for k in (0, 1))
        h = rng.uniform(*tall)
        if rng.random() < 0.7:
            box(f'{name} box', (rng.uniform(0.3, 1.1), rng.uniform(0.3, 1.1), h), (x, y, low[2] + h / 2), material, bevel=0.025, rot=(0, 0, rng.choice((0, 0, 90, 4))), parent=parent)
        else:
            r = rng.uniform(0.14, 0.34)
            lathe(f'{name} drum', [(0, r), (h * 0.9, r), (h, r * 0.7)], material, at=(x, y, low[2]), axis='Z', segments=24, parent=parent)


def footing(size, material, parent, lift=0.3, trim=0.25):
    """A building's base. It reaches below ground so that slopes never show a gap."""
    half = size * 2 - trim
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, lift / 2 - 1.1)) @ Matrix.Diagonal((half * 2, half * 2, lift + 2.2, 1)), verts=bm.verts)
    _bevel(bm, 0.12)
    return _object('Footing', bm, material, parent)


def track(circles, y, material, parent, spacing=0.17, width=0.56):
    """Linked track shoes round some (x, z, radius) wheels, as one mesh."""
    bm = bmesh.new()
    pins = width * 0.3
    for size, offset in (((0.15, width, 0.045), (0, 0, 0)), ((0.045, width, 0.05), (0, 0, -0.04)), ((0.06, 0.07, 0.1), (0, 0, 0.06)), ((0.19, 0.1, 0.035), (0, pins, 0.01)), ((0.19, 0.1, 0.035), (0, -pins, 0.01))):
        before = set(bm.verts)
        bmesh.ops.create_cube(bm, size=1)
        new = [v for v in bm.verts if v not in before]
        bmesh.ops.transform(bm, matrix=Matrix.Translation(offset) @ Matrix.Diagonal((*size, 1)), verts=new)
    places = [Matrix.Translation((x, y, z)) @ Matrix.Rotation(-a, 4, 'Y') for x, z, a in belt([(x, z, r + 0.05) for x, z, r in circles], spacing)]
    return stamp('Track', bm, places, material, f'shoe {width}', parent)


# ---------------------------------------------------------------- materials


class Graph:
    """A little shorthand for building shader nodes."""

    def __init__(self, material):
        material.use_nodes = True
        self.tree = material.node_tree
        self.tree.nodes.clear()

    def node(self, kind, **inputs):
        n = self.tree.nodes.new(kind)
        for key, value in inputs.items():
            self.set(n.inputs[key.replace('_', ' ')], value)
        return n

    def set(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def stored(self, name):
        """A value that finish() saved on the mesh, so it survives joining parts together."""
        n = self.tree.nodes.new('ShaderNodeAttribute')
        n.attribute_name = name
        return n

    def noise(self, scale, detail=6, rough=0.6, stretch=(1, 1, 1), stored=False):
        if stored:
            coords = self.stored('rest').outputs[1]
        else:
            coords = self.tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
        mapping = self.node('ShaderNodeMapping', Vector=coords, Scale=stretch)
        return self.node('ShaderNodeTexNoise', Vector=mapping.outputs[0], Scale=scale, Detail=detail, Roughness=rough).outputs[0]

    def ramp(self, value, low, high):
        """0 below low, 1 above high."""
        n = self.tree.nodes.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        for socket, v in zip(n.inputs, (value, low, high, 0.0, 1.0)):
            self.set(socket, v)
        return n.outputs[0]

    def math(self, op, a, b=0.0):
        n = self.tree.nodes.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = True
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        return n.outputs[0]

    def mix(self, factor, a, b):
        n = self.tree.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        self.set(n.inputs[0], factor)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def edges(self, radius):
        """Close to 1 on worn corners, where a rounded normal differs from the flat one."""
        soft = self.node('ShaderNodeBevel', Radius=radius)
        geometry = self.tree.nodes.new('ShaderNodeNewGeometry')
        dot = self.tree.nodes.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        self.set(dot.inputs[0], soft.outputs[0])
        self.set(dot.inputs[1], geometry.outputs['Normal'])
        return self.math('SUBTRACT', 1.0, dot.outputs['Value'])

    def crevices(self, distance):
        ao = self.node('ShaderNodeAmbientOcclusion', Distance=distance)
        ao.samples = 8
        return self.math('SUBTRACT', 1.0, ao.outputs['AO'])


def rgb(hex_colour):
    """sRGB hex to the linear colour that shaders expect."""
    parts = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts], 1.0)


def painted(name, paint, bare='6d6a66', rough=0.48, wear=0.5, dust='9c8a6d', dust_amount=0.5, metal_paint=0.0, team=False, dust_soft=0.0, cover=None, cover_amount=0.35):
    """Paint over steel: chipped at the corners, grimy in the gaps, dusty low down.

    Team paint is swapped for the player's colour in the game. Cover lies on top: snow, soot, moss.
    """
    mat = bpy.data.materials.new(name)
    g = Graph(mat)
    mat['team'] = team
    colour_node = g.tree.nodes.new('ShaderNodeRGB')
    colour_node.name = 'Paint'
    colour_node.outputs[0].default_value = rgb(paint)
    base = colour_node.outputs[0]
    broad, fine, grain = g.noise(1.3, stored=True), g.noise(9, 10, 0.72, stored=True), g.noise(70, 4, 0.6, stored=True)
    streaks = g.noise(7, 6, 0.65, (1, 1, 0.1), stored=True)
    each = g.stored('each').outputs[2]

    chips = g.ramp(g.math('ADD', g.math('MULTIPLY', g.edges(0.075), 6.0), g.math('MULTIPLY', fine, wear)), 0.42, 0.47)
    grime = g.math('MULTIPLY', g.ramp(g.crevices(0.35), 0.25, 0.85), 0.8)
    black = (0, 0, 0, 1)
    colour = g.mix(g.math('MULTIPLY', g.ramp(broad, 0.3, 0.75), 0.28), base, black)
    colour = g.mix(g.math('MULTIPLY', each, 0.16), colour, black)
    # Rain only leaves streaks where it can run down.
    facing = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(facing.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])
    steep = g.math('SUBTRACT', 1.0, g.ramp(g.math('ABSOLUTE', facing.outputs['Z']), 0.35, 0.8))
    colour = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(streaks, 0.5, 0.68), 0.6), steep), colour, rgb('33200f'))
    colour = g.mix(chips, colour, rgb(bare))
    colour = g.mix(grime, colour, rgb('17130f'))

    height = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(height.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    low = g.math('SUBTRACT', 1.0, g.ramp(height.outputs['Z'], 0.05, 1.25))
    dusty = g.math('MULTIPLY', g.math('MULTIPLY', g.math('ADD', low, 0.14), g.ramp(fine, 0.4 - dust_soft, 0.62 + dust_soft)), dust_amount)
    colour = g.mix(dusty, colour, rgb(dust))
    if cover:
        colour, lying = _cover(g, colour, cover, cover_amount, fine)
        dusty = g.math('MAXIMUM', dusty, lying)

    roughness = g.math('ADD', g.math('SUBTRACT', rough, g.math('MULTIPLY', chips, 0.12)), g.math('ADD', g.math('MULTIPLY', dusty, 0.4), g.math('MULTIPLY', fine, 0.12)))
    bump = g.node('ShaderNodeBump', Strength=0.3, Distance=0.012, Height=g.math('SUBTRACT', g.math('ADD', g.math('MULTIPLY', fine, 0.6), g.math('MULTIPLY', grain, 0.3)), g.math('MULTIPLY', chips, 0.35)))
    metallic = g.math('SUBTRACT', g.math('MAXIMUM', chips, metal_paint), g.math('MAXIMUM', dusty, grime))
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=colour, Metallic=metallic, Roughness=roughness, Normal=bump.outputs[0])
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


def _cover(g, colour, cover, amount, fine):
    """Snow, moss, soot or salt lying on whatever faces up."""
    facing = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(facing.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])
    lying = g.math('MULTIPLY', g.ramp(g.math('ADD', facing.outputs['Z'], g.math('MULTIPLY', fine, 0.7)), 1.45 - amount, 1.6 - amount), min(1.0, amount * 1.6))
    return g.mix(lying, colour, rgb(cover)), lying


def natural(name, colour, second, scale=2.0, stretch=(1, 1, 1), rough=0.7, bump=0.6, depth=0.03, dust='9c8a6d', dust_amount=0.3, cover=None, cover_amount=0.4, team=False):
    """Anything that isn't painted metal: wood, bark, chitin, stone, concrete, cloth, hide.

    It wanders between two colours. Stretch above 1 on an axis packs the pattern tighter along it,
    so (6, 6, 1) gives upright grain. Team swaps the first colour for the player's.
    """
    mat = bpy.data.materials.new(name)
    g = Graph(mat)
    mat['team'] = team
    base = g.tree.nodes.new('ShaderNodeRGB')
    base.name = 'Paint'
    base.outputs[0].default_value = rgb(colour)
    broad = g.noise(scale, 8, 0.65, stretch, stored=True)
    fine = g.noise(scale * 6, 10, 0.7, stretch, stored=True)
    each = g.stored('each').outputs[2]
    mixed = g.mix(g.ramp(g.math('ADD', g.math('MULTIPLY', broad, 0.65), g.math('MULTIPLY', fine, 0.35)), 0.38, 0.62), base.outputs[0], rgb(second))
    mixed = g.mix(g.math('MULTIPLY', each, 0.2), mixed, (0, 0, 0, 1))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.edges(0.05), 0.02, 0.12), 0.12), mixed, (0.6, 0.55, 0.48, 1))
    grime = g.math('MULTIPLY', g.ramp(g.crevices(0.4), 0.2, 0.9), 0.75)
    mixed = g.mix(grime, mixed, rgb('17130f'))
    height = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(height.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    low = g.math('SUBTRACT', 1.0, g.ramp(height.outputs['Z'], 0.0, 0.9))
    dusty = g.math('MULTIPLY', g.math('MULTIPLY', low, g.ramp(fine, 0.3, 0.7)), dust_amount)
    mixed = g.mix(dusty, mixed, rgb(dust))
    if cover:
        mixed, _ = _cover(g, mixed, cover, cover_amount, fine)
    height_map = g.math('ADD', g.math('MULTIPLY', broad, 0.5), g.math('MULTIPLY', fine, 0.5))
    normal = g.node('ShaderNodeBump', Strength=bump, Distance=depth, Height=height_map)
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=mixed, Metallic=0.0, Roughness=g.math('ADD', rough - 0.08, g.math('MULTIPLY', fine, 0.16)), Normal=normal.outputs[0])
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


def brick(name, colour, mortar='5d554c', long=0.5, high=0.17, rough=0.85, cover=None, cover_amount=0.35):
    """Coursed brick or block on upright faces that line up with X or Y."""
    mat = bpy.data.materials.new(name)
    g = Graph(mat)
    rest = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(rest.inputs[0], g.stored('rest').outputs[1])
    facing = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(facing.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])
    across = g.math('GREATER_THAN', g.math('ABSOLUTE', facing.outputs['X']), 0.7)
    pick = g.tree.nodes.new('ShaderNodeMix')
    g.set(pick.inputs[0], across)
    g.set(pick.inputs[2], rest.outputs['X'])
    g.set(pick.inputs[3], rest.outputs['Y'])
    flat = g.tree.nodes.new('ShaderNodeCombineXYZ')
    g.set(flat.inputs[0], pick.outputs[0])
    g.set(flat.inputs[1], rest.outputs['Z'])
    base = rgb(colour)
    courses = g.node('ShaderNodeTexBrick', Vector=flat.outputs[0], Color1=base, Color2=tuple(c * 0.62 for c in base[:3]) + (1,), Mortar=rgb(mortar), Scale=1.0, Mortar_Size=0.012, Brick_Width=long, Row_Height=high)
    broad, fine = g.noise(0.9, 8, stored=True), g.noise(12, 10, 0.7, stored=True)
    mixed = g.mix(g.math('MULTIPLY', g.ramp(broad, 0.3, 0.7), 0.7), courses.outputs[0], rgb('1d1713'))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.crevices(0.6), 0.2, 0.9), 0.7), mixed, rgb('14110e'))
    if cover:
        mixed, _ = _cover(g, mixed, cover, cover_amount, fine)
    bump = g.node('ShaderNodeBump', Strength=0.7, Distance=0.02, Height=g.math('SUBTRACT', g.math('MULTIPLY', fine, 0.4), courses.outputs[1]))
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=mixed, Roughness=rough, Normal=bump.outputs[0])
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


def glass(name='Glass', tint='071417'):
    return painted(name, tint, bare=tint, rough=0.05, wear=0.0, dust_amount=0.12)


def glow(name, colour, strength):
    """A light source. Around 3 keeps its colour for fire and windows, and 9 burns white for lamps. 15 at most."""
    mat = bpy.data.materials.new(name)
    g = Graph(mat)
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=rgb(colour), Emission_Color=rgb(colour), Emission_Strength=strength)
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


def seabed():
    """Cracked salt crust over damp sand, only for previews."""
    mat = bpy.data.materials.new('Seabed')
    g = Graph(mat)
    broad, fine = g.noise(0.22, 8), g.noise(9, 10, 0.7)
    coords = g.tree.nodes.new('ShaderNodeTexCoord')
    # Bend the grid the cracks grow on, so they wander instead of tiling like paving.
    bend = g.tree.nodes.new('ShaderNodeVectorMath')
    bend.operation = 'MULTIPLY_ADD'
    warp = g.node('ShaderNodeTexNoise', Vector=coords.outputs['Object'], Scale=0.7, Detail=5)
    for socket, v in zip(bend.inputs, (warp.outputs[1], (1.6, 1.6, 0), coords.outputs['Object'])):
        g.set(socket, v)
    cracks = []
    for scale, width in ((1.5, 0.03), (4.6, 0.045)):
        cells = g.node('ShaderNodeTexVoronoi', Vector=bend.outputs[0], Scale=scale)
        cells.feature = 'DISTANCE_TO_EDGE'
        cracks.append(g.math('SUBTRACT', 1.0, g.ramp(cells.outputs[0], 0.0, width)))
    wet = g.ramp(broad, 0.54, 0.64)
    crusty = g.math('SUBTRACT', 1.0, g.ramp(broad, 0.4, 0.55))
    crack = g.math('MULTIPLY', g.math('MAXIMUM', cracks[0], g.math('MULTIPLY', cracks[1], 0.5)), crusty)
    colour = g.mix(g.ramp(broad, 0.38, 0.52), rgb('c9bfae'), rgb('8b7a62'))
    colour = g.mix(wet, colour, rgb('40352a'))
    colour = g.mix(g.math('MULTIPLY', crack, 0.6), colour, rgb('54483a'))
    colour = g.mix(g.math('MULTIPLY', fine, 0.35), colour, rgb('5e503f'))
    rough = g.math('SUBTRACT', 0.92, g.math('MULTIPLY', wet, 0.72))
    bump = g.node('ShaderNodeBump', Strength=0.5, Distance=0.05, Height=g.math('SUBTRACT', fine, crack))
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=colour, Roughness=rough, Normal=bump.outputs[0])
    out = g.tree.nodes.new('ShaderNodeOutputMaterial')
    g.set(out.inputs[0], shader.outputs[0])
    return mat


# ---------------------------------------------------------------- joining


def finish(pivots):
    """Joins everything under each pivot into one mesh, sitting at that pivot.

    Paint follows each piece's own shape, so its position and a random shade are stored first.
    """
    import random

    bpy.context.view_layer.update()
    groups = {p.name: [] for p in pivots}
    for obj in list(bpy.data.objects):
        if obj.type not in ('MESH', 'CURVE') or obj.parent is None:
            continue
        owner = obj.parent
        while owner.name not in groups:
            owner = owner.parent
        groups[owner.name].append(obj)
    rng = random.Random(7)
    joined = {}
    for pivot in pivots:
        pieces = groups[pivot.name]
        depsgraph = bpy.context.evaluated_depsgraph_get()
        meshes = []
        for obj in pieces:
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
            paints = [slot.material for slot in obj.material_slots]
            mesh.materials.clear()
            for paint in paints:
                mesh.materials.append(paint)
            if obj.type == 'CURVE':
                mesh.shade_smooth()
            rest = mesh.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
            coords = [0.0] * (len(mesh.vertices) * 3)
            mesh.vertices.foreach_get('co', coords)
            rest.data.foreach_set('vector', coords)
            mesh.attributes.new('each', 'FLOAT', 'POINT').data.foreach_set('value', [rng.random()] * len(mesh.vertices))
            part = bpy.data.objects.new(obj.name, mesh)
            part.matrix_world = obj.matrix_world
            bpy.context.scene.collection.objects.link(part)
            meshes.append(part)
        target = bpy.data.objects.new(pivot.name + ' mesh', bpy.data.meshes.new(pivot.name))
        target.data.materials.append(meshes[0].data.materials[0])  # Or joining adds an empty slot.
        bpy.context.scene.collection.objects.link(target)
        target.matrix_world = pivot.matrix_world
        bpy.context.view_layer.update()
        with bpy.context.temp_override(active_object=target, object=target, selected_objects=[target, *meshes], selected_editable_objects=[target, *meshes]):
            bpy.ops.object.join()
        with bpy.context.temp_override(active_object=target, object=target, selected_objects=[target], selected_editable_objects=[target]):
            bpy.ops.object.material_slot_remove_unused()
        for obj in pieces:
            bpy.data.objects.remove(obj)
        joined[pivot.name] = target
    for pivot in pivots:
        joined[pivot.name].parent = pivot
        joined[pivot.name].matrix_parent_inverse.identity()
        joined[pivot.name].matrix_basis.identity()
    return joined


def use_gpu():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    bpy.context.scene.render.engine = 'CYCLES'
    bpy.context.scene.cycles.device = 'GPU'


# ---------------------------------------------------------------- previews


def studio(sun_height=24, sun_turn=-125):
    """Late-afternoon light on open seabed, the look the game is aiming for."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new('Sky')
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    sky = tree.nodes.new('ShaderNodeTexSky')
    kinds = [e.identifier for e in sky.bl_rna.properties['sky_type'].enum_items]
    sky.sky_type = next(k for k in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING') if k in kinds)
    sky.sun_elevation = math.radians(sun_height)
    sky.sun_rotation = math.radians(sun_turn)
    sky.sun_intensity = 0.6
    background = tree.nodes.new('ShaderNodeBackground')
    background.inputs[1].default_value = 0.16
    out = tree.nodes.new('ShaderNodeOutputWorld')
    tree.links.new(sky.outputs[0], background.inputs[0])
    tree.links.new(background.outputs[0], out.inputs[0])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=300)
    _object('Ground', bm, seabed(), smooth=False)


def shoot(path, target, distance, height_deg, turn_deg, lens=60, size=(1300, 815), samples=96):
    scene = bpy.context.scene
    use_gpu()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
        scene.collection.objects.link(cam)
        scene.camera = cam
    h, t = math.radians(height_deg), math.radians(turn_deg)
    away = Vector((math.cos(h) * math.cos(t), math.cos(h) * math.sin(t), math.sin(h)))
    cam.location = Vector(target) + away * distance
    cam.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def preview(build, name, turn=0, building=False):
    """Renders an asset close up and from game height into the folder given after --.

    Parts are posed mid-stride with the turret turned, to show how they move.
    Buildings are seen from -X, the side that faces the player.
    """
    import pathlib
    import sys

    out = pathlib.Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    reset()
    pivots = build()
    finish(pivots)
    strides = [json.loads(p['move'])['rate'] for p in pivots if 'move' in p and json.loads(p['move'])['kind'] == 'Step']
    pose(pivots, walked=0.12 / strides[0] if strides else 0, seconds=0.13, turn=turn)
    corners = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box]
    low, high = (Vector(f(c[k] for c in corners) for k in range(3)) for f in (min, max))
    low.z = max(low.z, 0)
    middle, reach = (low + high) / 2, (high - low).length / 2
    studio()
    print('FACES', name, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'SIZE', [round(v, 2) for v in high - low])
    shoot(out / f'{name}_close.png', middle, reach * 5.0, 20 if building else 16, 212 if building else -38, lens=66)
    shoot(out / f'{name}_game.png', middle, reach * 8.5, 52, 192 if building else -55, lens=90, size=(1100, 690), samples=64)
