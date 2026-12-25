"""What everything in the Orchard grows from: living materials, limbs, plates, leaves and legs.

    o = orchard.paints(size=1.0)       # materials; about 0.35 for soldiers, 1 for beasts, 2.2 for buildings
    trunk = orchard.limb('Trunk', [(0, 0, 0, 0.6), (0.2, 0, 2, 0.4)], o.bark, flutes=5, parent=hull)
    orchard.stamp('Thorns', orchard.thorn(), orchard.scatter(trunk, 40), o.thorn, hull)

Limbs, sheets and stamps save where each point sits along the growth, in an attribute called
'grain', so bark runs along a bent branch and veins follow a leaf. Anything else uses its own shape.
"""
import math
import random
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit

TEAM = '6e8f3a'


# ---------------------------------------------------------------- materials


class Skin(kit.Graph):
    """The kit's graph, plus vectors and arithmetic that isn't clamped to 0..1."""

    def raw(self, op, a, b=0.0):
        n = self.tree.nodes.new('ShaderNodeMath')
        n.operation = op
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        return n.outputs[0]

    def vector(self, op, a, b=None, scale=None):
        n = self.tree.nodes.new('ShaderNodeVectorMath')
        n.operation = op
        self.set(n.inputs[0], a)
        if b is not None:
            self.set(n.inputs[1], b)
        if scale is not None:
            self.set(n.inputs['Scale'], scale)
        return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs['Vector']

    def where(self):
        """The point along the growth, or in the piece's own shape where there is no grain."""
        grain, rest = self.stored('grain').outputs[1], self.stored('rest').outputs[1]
        n = self.tree.nodes.new('ShaderNodeMix')
        n.data_type = 'VECTOR'
        self.set(n.inputs[0], self.raw('GREATER_THAN', self.vector('LENGTH', grain), 0.00001))
        self.set(n.inputs[4], rest)
        self.set(n.inputs[5], grain)
        return n.outputs[1]

    def split(self, vector):
        n = self.tree.nodes.new('ShaderNodeSeparateXYZ')
        self.set(n.inputs[0], vector)
        return n.outputs

    def fuzz(self, at, scale, detail=6, rough=0.6, stretch=(1, 1, 1)):
        return self.node('ShaderNodeTexNoise', Vector=self.vector('MULTIPLY', at, stretch), Scale=scale, Detail=detail, Roughness=rough).outputs[0]

    def cells(self, at, scale, stretch=(1, 1, 1), bend=0.25):
        """Distance to the nearest gap between irregular plates, 0 in the gap."""
        spread = self.vector('MULTIPLY', at, stretch)
        warp = self.node('ShaderNodeTexNoise', Vector=spread, Scale=scale * 1.3, Detail=3).outputs[1]
        bent = self.vector('ADD', spread, self.vector('SCALE', self.vector('SUBTRACT', warp, (0.5, 0.5, 0.5)), scale=bend * 2 / scale))
        n = self.node('ShaderNodeTexVoronoi', Vector=bent, Scale=scale)
        n.feature = 'DISTANCE_TO_EDGE'
        return n.outputs[0]

    def facing_up(self):
        return self.split(self.tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])[2]

    def close(self, colour, rough, height, bump, depth, glow=None):
        normal = self.node('ShaderNodeBump', Strength=bump, Distance=depth, Height=height)
        shader = self.node('ShaderNodeBsdfPrincipled', Base_Color=colour, Metallic=0.0, Roughness=rough, Normal=normal.outputs[0])
        if glow is not None:
            self.set(shader.inputs['Emission Color'], colour)
            self.set(shader.inputs['Emission Strength'], glow)
        out = self.tree.nodes.new('ShaderNodeOutputMaterial')
        self.set(out.inputs[0], shader.outputs[0])


def skin(name, colour, second, scale=1.5, grain=(1, 1, 1), rough=0.6, bump=0.6, depth=0.03, cracks=0.0, crack_scale=3.0, crack_width=0.1, bands=0.0, axis=2, moss=0.0, moss_colour='55642a', dust=0.25, grime='15110b', team=False, size=1.0):
    """Bark, chitin, bone and hide. Cracks split it into plates, bands ring it along an axis
    (2 is along a limb), moss settles on top. Team swaps the first colour for the player's."""
    mat = bpy.data.materials.new(name)
    g = Skin(mat)
    mat['team'] = team
    base = g.tree.nodes.new('ShaderNodeRGB')
    base.name = 'Paint'
    base.outputs[0].default_value = kit.rgb(colour)
    at = g.where()
    broad = g.fuzz(at, scale / size, 6, 0.62, grain)
    fine = g.fuzz(at, scale * 7 / size, 8, 0.7, grain)
    mixed = g.mix(g.ramp(g.math('ADD', g.math('MULTIPLY', broad, 0.65), g.math('MULTIPLY', fine, 0.35)), 0.4, 0.6), base.outputs[0], kit.rgb(second))
    mixed = g.mix(g.math('MULTIPLY', g.stored('each').outputs[2], 0.22), mixed, (0, 0, 0, 1))
    height = g.math('ADD', g.math('MULTIPLY', broad, 0.3), g.math('MULTIPLY', fine, 0.35))
    if bands:
        along = g.raw('ADD', g.raw('MULTIPLY', g.split(at)[axis], bands / size), g.raw('MULTIPLY', broad, 0.7))
        ring = g.raw('ADD', g.raw('MULTIPLY', g.raw('SINE', g.raw('MULTIPLY', along, math.tau)), 0.5), 0.5)
        groove = g.math('SUBTRACT', 1.0, g.ramp(ring, 0.0, 0.25))
        mixed = g.mix(g.math('MULTIPLY', groove, 0.45), mixed, kit.rgb(grime))
        height = g.math('SUBTRACT', g.math('ADD', height, 0.2), g.math('MULTIPLY', groove, 0.3))
    rim = g.ramp(g.stored('rim').outputs[2], 0.78, 1.0)  # The edge of a plate, where it is thickest and dirtiest.
    mixed = g.mix(g.math('MULTIPLY', rim, 0.6), mixed, kit.rgb(grime))
    if cracks:
        gap = g.math('SUBTRACT', 1.0, g.ramp(g.cells(at, crack_scale / size, grain), 0.0, crack_width))
        gap = g.math('MULTIPLY', gap, g.math('ADD', 0.35, g.math('MULTIPLY', g.ramp(broad, 0.38, 0.58), 0.65)))  # Deep in places, nearly healed in others.
        mixed = g.mix(g.math('MULTIPLY', gap, min(1.0, cracks)), mixed, kit.rgb(grime))
        height = g.math('SUBTRACT', g.math('ADD', height, 0.25), g.math('MULTIPLY', gap, 0.6 * cracks))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.edges(0.05 * size), 0.02, 0.12), 0.16), mixed, (0.62, 0.55, 0.42, 1))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.crevices(0.35 * size), 0.22, 0.9), 0.8), mixed, kit.rgb(grime))
    low = g.math('SUBTRACT', 1.0, g.ramp(g.split(g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'])[2], 0.0, 0.8 * size))
    mixed = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', low, g.ramp(fine, 0.3, 0.7)), dust), mixed, kit.rgb('9c8a6d'))
    roughness = g.math('ADD', rough - 0.08, g.math('MULTIPLY', fine, 0.16))
    if moss:
        clumps = g.fuzz(at, 2.2 / size, 5, 0.7)
        tufts = g.fuzz(at, 13 / size, 6, 0.7)
        lying = g.ramp(g.raw('ADD', g.raw('MULTIPLY', g.facing_up(), 0.55), clumps), 1.12 - moss * 0.5, 1.2 - moss * 0.5)
        green = g.mix(g.ramp(tufts, 0.35, 0.65), kit.rgb('283312'), kit.rgb(moss_colour))
        mixed = g.mix(lying, mixed, green)
        height = g.math('ADD', height, g.math('MULTIPLY', lying, g.math('MULTIPLY', tufts, 0.7)))
        roughness = g.math('MAXIMUM', roughness, g.math('MULTIPLY', lying, 0.95))
    g.close(mixed, roughness, height, bump, depth * size)
    return mat


def leafy(name, colour, second, tip=None, veins=7, rough=0.5, vein_colour='a9b26a', team=False, tip_from=0.55, vein_strength=0.38):
    """Leaves and petals, for shapes whose grain runs from 0 to 1 along X with the midrib at y = 0."""
    mat = bpy.data.materials.new(name)
    g = Skin(mat)
    mat['team'] = team
    base = g.tree.nodes.new('ShaderNodeRGB')
    base.name = 'Paint'
    base.outputs[0].default_value = kit.rgb(colour)
    at = g.where()
    x, y, _ = g.split(at)
    away = g.raw('ABSOLUTE', y)
    broad, fine = g.fuzz(at, 3, 5), g.fuzz(at, 26, 5, 0.7)
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.math('ADD', g.math('MULTIPLY', broad, 0.6), g.math('MULTIPLY', fine, 0.4)), 0.38, 0.64), 0.75), base.outputs[0], kit.rgb(second))
    if tip:
        mixed = g.mix(g.ramp(g.raw('ADD', x, g.raw('MULTIPLY', broad, 0.3)), tip_from + 0.1, 1.15), mixed, kit.rgb(tip))
    slant = g.raw('FRACT', g.raw('MULTIPLY', g.raw('SUBTRACT', x, g.raw('MULTIPLY', away, 0.9)), veins))
    side = g.math('SUBTRACT', 1.0, g.ramp(g.raw('ABSOLUTE', g.raw('SUBTRACT', slant, 0.5)), 0.015, 0.09))
    rib = g.math('SUBTRACT', 1.0, g.ramp(away, 0.008, 0.03))
    vein = g.math('MAXIMUM', g.math('MULTIPLY', side, 0.55), rib)
    mixed = g.mix(g.math('MULTIPLY', vein, vein_strength), mixed, kit.rgb(vein_colour))
    mixed = g.mix(g.math('MULTIPLY', g.stored('each').outputs[2], 0.2), mixed, (0, 0, 0, 1))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.crevices(0.3), 0.3, 0.95), 0.7), mixed, kit.rgb('10140a'))
    g.close(mixed, g.math('ADD', rough - 0.06, g.math('MULTIPLY', fine, 0.16)), g.math('ADD', g.math('MULTIPLY', vein, 0.6), g.math('MULTIPLY', fine, 0.3)), 0.5, 0.012)
    return mat


def brew(name, colour, second, strength=3.0, scale=1.5, rough=0.12, low=0.15, veins=0.0, size=1.0):
    """Something lit from inside: resin, sap pools, pods. It glows brightest where it shows the first colour.
    Veins is how many cells a metre to divide it into, like a dragonfly's wing."""
    mat = bpy.data.materials.new(name)
    g = Skin(mat)
    at = g.where()
    swirl = g.cells(at, scale * 1.6 / size, bend=0.7)
    cloud = g.fuzz(at, scale / size, 6, 0.62)
    bright = g.math('MULTIPLY', g.ramp(cloud, 0.28, 0.7), g.math('ADD', 0.7, g.math('MULTIPLY', g.ramp(swirl, 0.0, 0.5), 0.3)))
    mixed = g.mix(bright, kit.rgb(second), kit.rgb(colour))
    mixed = g.mix(g.math('MULTIPLY', g.ramp(g.crevices(0.25 * size), 0.3, 0.95), 0.6), mixed, kit.rgb('1a0f06'))
    if veins:
        line = g.math('SUBTRACT', 1.0, g.ramp(g.cells(at, veins / size, bend=0.1), 0.02, 0.075))
        mixed = g.mix(line, mixed, kit.rgb('2a1a0c'))
        bright = g.math('MULTIPLY', bright, g.math('SUBTRACT', 1.0, line))
        cloud = g.math('ADD', g.math('MULTIPLY', cloud, 0.4), g.math('MULTIPLY', line, 0.6))
    # Kept as a plain product, because the graph's own arithmetic stops at 1.
    g.close(mixed, rough, cloud, 0.25, 0.03 * size, g.raw('MULTIPLY', g.raw('ADD', g.raw('MULTIPLY', bright, 1 - low), low), strength))
    return mat


def paints(size=1.0, team=TEAM):
    """Every shared material. Size stretches the pattern to suit what it grows on. Only the used ones are exported."""
    s = size
    along = (1, 1, 0.17)
    return SimpleNamespace(
        bark=skin('Bark', '614c38', '32251a', 2.2, along, rough=0.85, bump=0.9, depth=0.05, cracks=0.85, crack_scale=7.5, crack_width=0.12, moss=0.5, size=s),
        bare=skin('Bare bark', '77604a', '45342a', 1.6, along, rough=0.8, bump=0.9, depth=0.045, cracks=0.8, crack_scale=6.0, crack_width=0.12, size=s),
        briar=skin('Briar', '5d4a35', '33291c', 1.8, (1, 1, 0.2), rough=0.7, bump=0.8, depth=0.035, cracks=0.6, crack_scale=7.0, moss=0.22, size=s),
        vine=skin('Green vine', '56622d', '30391a', 2.8, (1, 1, 0.12), rough=0.55, bump=0.8, depth=0.03, bands=2.2, cracks=0.3, crack_scale=8.0, size=s),
        wood=skin('Heartwood', '7a5836', '432d1b', 2.4, (1, 1, 0.1), rough=0.58, bump=0.8, depth=0.02, cracks=0.35, crack_scale=8.0, crack_width=0.08, size=s),
        chitin=skin('Chitin', '5b4a2b', '2b2314', 1.6, rough=0.5, bump=0.4, depth=0.016, bands=2.6, axis=0, dust=0.3, size=s),
        husk=skin('Husk', '735a34', '35291a', 2.0, (1, 1, 0.45), rough=0.5, bump=0.5, depth=0.014, bands=3.4, dust=0.25, size=s),  # Chitin, for limbs and round bodies.
        shell=skin('Team chitin', team, '39401c', 1.6, rough=0.46, bump=0.4, depth=0.016, bands=3.2, axis=0, dust=0.12, team=True, size=s),
        bone=skin('Bone', 'c9b994', '8d7450', 2.0, (1, 1, 0.3), rough=0.5, bump=0.45, depth=0.016, cracks=0.22, crack_scale=7.0, crack_width=0.05, grime='33230f', size=s),
        hide=skin('Hide', '6f6a45', '45402a', 2.4, rough=0.68, bump=0.7, depth=0.03, cracks=0.45, crack_scale=11.0, crack_width=0.12, size=s),
        flesh=skin('Inner flesh', '7a3f33', '4a2320', 2.4, (1, 1, 0.3), rough=0.35, bump=0.6, depth=0.02, bands=2.5, size=s),
        moss=skin('Moss', '55632a', '27320f', 5.0, rough=0.95, bump=1.0, depth=0.08, cracks=0.5, crack_scale=16.0, crack_width=0.25, dust=0.1, grime='11160a', size=0.8),
        soil=skin('Rootbed', '5a4a33', '2f2618', 0.9, rough=0.95, bump=1.0, depth=0.07, cracks=0.35, crack_scale=3.0, crack_width=0.2, moss=0.42, dust=0.6, size=s),
        earth=skin('Trodden earth', '5b4a34', '3a2d1e', 1.6, rough=0.95, bump=0.8, depth=0.04, dust=0.6, size=s),
        silk=skin('Silk', 'c4b896', '8f8160', 1.4, (1, 6, 1), rough=0.55, bump=0.5, depth=0.012, dust=0.1, grime='4a3d28', size=s),
        sail=skin('Team silk', team, '465a26', 1.0, (1, 6, 1), rough=0.55, bump=0.5, depth=0.012, dust=0.1, team=True, size=s),
        leaf=leafy('Leaf', '58702a', '34491a', tip='7d7a35'),
        foliage=leafy('Foliage', '5c5f26', '333b18', tip='8a6a2c', vein_colour='9c9a5a'),  # Browner than the team's green, so blossom shows.
        petal=leafy('Team petal', team, '34421a', tip='8f8a5c', veins=9, rough=0.45, vein_colour='c2c795', team=True, tip_from=0.92, vein_strength=0.22),
        thorn=leafy('Thorn', 'cdbb92', '9a8358', tip='3a1a12', veins=0.01, rough=0.35, vein_colour='cdbb92', tip_from=0.4),
        crystal=skin('Pale crystal', 'd4e8ea', '9fc3c9', 2.5, rough=0.12, bump=0.25, depth=0.01, dust=0.05, grime='4f6a72', size=s),
        resin=brew('Resin', 'd9720c', '6e2a06', 0.9, 1.6, low=0.2, size=s),
        amber=brew('Amber glow', 'f0900c', '8a3a04', 1.3, 2.0, low=0.3, size=s),
        sap=brew('Sap glow', '86d828', '17500f', 1.9, 1.5, low=0.22, size=s),
        lamp=kit.glow('Glow bead', 'd8ff8a', 6),
    )


# ---------------------------------------------------------------- growing things


def _grow(obj, points):
    flat = [c for p in points for c in p]
    obj.data.attributes.new('grain', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', flat)
    return obj


def _soft(obj, angle=60):
    """The kit creases anything past 32 degrees, which facets lumpy growth."""
    obj.data.set_sharp_from_angle(angle=math.radians(angle))
    return obj


def limb(name, points, material, around=14, steps=6, flutes=0, groove=0.12, twist=0.0, lumps=0.14, seed=0, flat=1.0, mouth=0.0, parent=None):
    """A branch, root, leg or body through (x, y, z, radius) points, with rounded ends.

    Mouth hollows out the far end to that depth.
    Flutes are long ridges, as deep as groove (a share of the radius, or a function of how far along
    from 0 to 1), turning by twist cycles a metre.
    """
    path = kit.curve(points, steps)
    middle = max(0.02, sum(p[3] for p in path) / len(path))
    shift = Vector((seed * 5.3, seed * 2.9, seed * 1.7))
    bm = bmesh.new()
    side, rings, grain, run, last = None, [], [], 0.0, None
    for i, (x, y, z, r) in enumerate(path):
        at = Vector((x, y, z))
        run += (at - last).length if last else 0.0
        last = at
        ahead = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        if side is None:
            side = ahead.cross(Vector((1, 0, 0)))
            if side.length < 0.1:
                side = ahead.cross(Vector((0, 1, 0)))
        side = (side - ahead * side.dot(ahead)).normalized()
        other = ahead.cross(side)
        ring = []
        cut = groove(i / (len(path) - 1)) if callable(groove) else groove
        for k in range(around):
            a = math.tau * k / around
            out = side * math.cos(a) + other * math.sin(a) * flat
            grow = 1 + cut * math.cos(flutes * a + math.tau * twist * run) if flutes else 1.0
            grow += lumps * noise.fractal(at / (middle * 2.6) + out * 0.55 + shift, 0.8, 2.0, 3)
            ring.append(bm.verts.new(at + out * max(r, 0.003) * grow))
            turn = a + (math.tau * twist * run / flutes if flutes else 0)
            grain.append((middle * math.cos(turn) + 0.001, middle * math.sin(turn), run + 0.01))
        rings.append((ring, at, ahead, max(r, 0.003)))
    for (a, *_), (b, *_) in zip(rings, rings[1:]):
        for k in range(around):
            j = (k + 1) % around
            bm.faces.new((a[k], a[j], b[j], b[k]))
    cap = 0.45
    if mouth:
        ring, at, ahead, r = rings[-1]
        for deep, thin in ((0.0, 0.86), (0.35, 0.8), (1.0, 0.62)):
            inner = [bm.verts.new(at + (v.co - at) * thin - ahead * mouth * deep) for v in ring]
            grain += [(middle * math.cos(math.tau * k / around) + 0.001, middle * math.sin(math.tau * k / around), run + mouth * deep) for k in range(around)]
            for k in range(around):
                j = (k + 1) % around
                bm.faces.new((rings[-1][0][k], rings[-1][0][j], inner[j], inner[k]))
            rings.append((inner, at - ahead * mouth * deep, ahead, r * thin))
        cap = 0.0
    for (ring, at, ahead, r), way, s in ((rings[0], -0.45, 0.01), (rings[-1], cap, run)):
        tip = bm.verts.new(at + ahead * way * r)
        grain.append((0.001, 0, s + 0.01))
        for k in range(around):
            bm.faces.new((ring[k], ring[(k + 1) % around], tip))
    return _soft(_grow(kit._object(name, bm, material, parent), grain))


def hoop(name, at, normal, radius, fat, material, around=8, count=24, flutes=0, squash=1.0, swell=0.0, lumps=0.1, seed=0, parent=None):
    """A ring of growth facing along normal: lips, ribs, bindings. Squash narrows it sideways, swell varies its girth."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    side = up.cross(n).normalized()
    up = n.cross(side)
    points = []
    for i in range(count + 1):
        a = math.tau * i / count
        p = Vector(at) + (side * math.cos(a) * squash + up * math.sin(a)) * radius
        points.append((*p, fat * (1 + swell * math.sin(a * 3 + seed))))
    return limb(name, points, material, around=around, steps=1, flutes=flutes, lumps=lumps, seed=seed, parent=parent)


def sheet(name, shape, material, along=12, across=10, thick=0.04, unit=False, parent=None):
    """A curved skin through shape(u, v) points, u from 0 to 1 and v from -1 to 1: plates, petals, sails, wings.

    Thick may be a function of (u, v). Unit stores the grain that leafy() wants.
    """
    bm, grain = _sheet(shape, along, across, thick, unit)
    return _soft(_grow(kit._object(name, bm, material, parent), grain), 50)


def _sheet(shape, along, across, thick, unit=True):
    p = [[Vector(shape(i / along, 2 * j / across - 1)) for j in range(across + 1)] for i in range(along + 1)]
    length = sum((p[i + 1][across // 2] - p[i][across // 2]).length for i in range(along))
    wide = max(sum((row[j + 1] - row[j]).length for j in range(across)) for row in p) / 2
    bm = bmesh.new()
    faces, grain = [], []
    for way in (1, -1):
        grid = []
        for i in range(along + 1):
            line = []
            for j in range(across + 1):
                du = p[min(i + 1, along)][j] - p[max(i - 1, 0)][j]
                dv = p[i][min(j + 1, across)] - p[i][max(j - 1, 0)]
                n = du.cross(dv)
                n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
                u, v = i / along, 2 * j / across - 1
                t = thick(u, v) if callable(thick) else thick
                line.append(bm.verts.new(p[i][j] + n * way * t / 2))
                grain.append((u + 0.001, v / 2, 0) if unit else (u * length + 0.001, v * wide, 0.001))
            grid.append(line)
        faces.append(grid)
    top, under = faces
    for i in range(along):
        for j in range(across):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((under[i][j], under[i][j + 1], under[i + 1][j + 1], under[i + 1][j]))
    rim = [(i, 0) for i in range(along)] + [(along, j) for j in range(across)] + [(i, across) for i in range(along, 0, -1)] + [(0, j) for j in range(across, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((top[a[0]][a[1]], top[b[0]][b[1]], under[b[0]][b[1]], under[a[0]][a[1]]))
    return bm, grain


def plate(name, at, length, width, height, material, rot=(0, 0, 0), ridges=0, ridge=0.04, keel=0.0, blunt=2.6, lip=0.25, thick=0.05, wobble=0.03, seed=0, along=12, across=12, parent=None):
    """A domed scale of armour lying along X, thickest at a rolled rim. Ridges run its length."""
    shift = Vector((seed * 3.7, seed * 1.3, 0))

    def shape(u, v):
        u = (1 - math.cos(math.pi * u)) / 2  # Closer together at the ends, for a round outline.
        t = abs(2 * u - 1)
        w = max(0.05, (1 - min(t, 0.9995) ** blunt) ** (1 / blunt))
        dome = max(0.0, 1 - abs(v) ** 2.3) ** 0.7 * w ** 0.6
        edge = lip * height * max(0.0, abs(v) - 0.8) / 0.2 * w
        z = height * dome + edge + keel * height * max(0.0, 1 - abs(v) * 5) * w
        if ridges:
            z += ridge * math.cos(math.pi * ridges * v) * w * (1 - v * v)
        p = Vector((length * (0.5 - u), v * w * width / 2, z))
        return p + Vector((0, 0, wobble * noise.fractal(p * (2.4 / max(length, 0.1)) * 1.6 + shift, 0.8, 2.0, 3)))

    obj = sheet(name, shape, material, along, across, lambda u, v: thick * (1 + 0.8 * abs(v) ** 6), parent=parent)
    edge = [max(abs(2 * j / across - 1), abs(math.cos(math.pi * i / along))) ** 2 for _ in range(2) for i in range(along + 1) for j in range(across + 1)]
    obj.data.attributes.new('rim', 'FLOAT', 'POINT').data.foreach_set('value', edge)
    obj.location = at
    obj.rotation_euler = [math.radians(a) for a in rot]
    return obj


def stamp(name, bm, places, material, parent=None):
    """The kit's stamp, keeping each copy's own grain. The best lit copy goes first, since all of them borrow its texture."""
    if not places:
        bm.free()
        return None
    bm.verts.index_update()
    points = [tuple(v.co) for v in bm.verts]
    layer = bm.verts.layers.float_vector.get('grain')
    grain = [tuple(v[layer]) if layer else (v.co.x + 0.001, v.co.y, v.co.z) for v in bm.verts]
    places = sorted(places, key=lambda m: -m.translation.z)
    key = f'{material.name} {len(points)} {sum(abs(c) for p in points for c in p):.4f}'
    obj = kit.stamp(name, bm, places, material, key, parent)
    return _grow(obj, grain * len(places))


def _lens(shape, along, across):
    """A closed two-sided skin whose faces share one edge, for small leaves."""
    bm = bmesh.new()
    p = [[Vector(shape(i / along, 2 * j / across - 1)) for j in range(across + 1)] for i in range(along + 1)]
    top = [[bm.verts.new(q) for q in row] for row in p]
    under = [[top[i][j] if j in (0, across) or i in (0, along) else bm.verts.new(p[i][j] - Vector((0, 0, 0.02))) for j in range(across + 1)] for i in range(along + 1)]
    for i in range(along):
        for j in range(across):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            if under[i][j] is not top[i][j] or under[i + 1][j + 1] is not top[i + 1][j + 1] or under[i + 1][j] is not top[i + 1][j] or under[i][j + 1] is not top[i][j + 1]:
                bm.faces.new((under[i][j], under[i][j + 1], under[i + 1][j + 1], under[i + 1][j]))
    return bm


def leaf(width=0.4, fold=0.3, droop=0.25, along=5, fat=0.42):
    """A leaf one metre long from the origin along +X, face up. Fat is where it is widest."""
    power = math.log(0.5) / math.log(fat)

    def shape(u, v):
        w = width / 2 * max(0.02, math.sin(math.pi * min(0.995, max(0.02, u)) ** power))
        return u, v * w, fold * abs(v) * w - droop * u * u + 0.12 * u

    return _lens(shape, along, 2)


def spray(leaves=6, width=0.42, seed=0):
    """A twig about a metre long along +X with leaves on both sides, for filling out a canopy."""
    rng = random.Random(seed)
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new('grain')
    for i in range(leaves):
        t = (i + 0.5) / leaves
        side = 1 if i % 2 else -1
        last = i == leaves - 1
        way = Vector((1, 0, 0)) if last else Vector((0.75, side * 0.95, rng.uniform(-0.1, 0.35)))
        spot = lie((t * 0.62, 0, 0.1 * math.sin(t * 3)), way, (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1), rng.uniform(0.44, 0.6))
        part = leaf(width, along=2)
        part.verts.index_update()
        new = []
        for v in part.verts:
            n = bm.verts.new(spot @ v.co)
            n[layer] = (v.co.x + 0.001, v.co.y, v.co.z)
            new.append(n)
        for f in part.faces:
            bm.faces.new([new[v.index] for v in f.verts])
        part.free()
    return bm


def canopy(name, clumps, material, parent, count=18, size=1.0, seed=0, core=None):
    """Balls of foliage at (x, y, z, radius) points, thickest on top. Core is a dark material that fills their middles."""
    rng = random.Random(seed)
    places = []
    for x, y, z, r in clumps:
        if core:
            kit.blob(f'{name} core', (r * 1.35, r * 1.35, r * 0.95), (x, y, z), core, lumps=0.5, scale=1.2, seed=x + y, detail=2, parent=parent)
        for i in range(count):
            high = 1 - 1.55 * (i + 0.5) / count  # Evenly round a sphere, leaving the underside bare.
            a = i * 2.39996 + rng.uniform(-0.2, 0.2)
            flat = math.sqrt(1 - high * high)
            out = Vector((flat * math.cos(a), flat * math.sin(a), high))
            way = out + Vector((math.cos(a), math.sin(a), -0.35)) * 0.6
            places.append(lie(Vector((x, y, z)) + Vector((out.x, out.y, out.z * 0.75)) * r * rng.uniform(0.5, 0.72), way, out + Vector((0, 0, 0.6)), size * rng.uniform(0.8, 1.2)))
    return stamp(name, spray(seed=3), places, material, parent)


def petal(width=0.7, cup=0.35, curl=0.3, along=6):
    """A broad petal one metre long along +X, cupped upwards and curling over at the tip."""
    def shape(u, v):
        w = width / 2 * max(0.05, math.sin(math.pi * min(0.98, 0.12 + 0.86 * u) ** 1.25)) ** 0.7
        return u, v * w, cup * v * v * w + 0.35 * math.sin(u * 1.9) - curl * max(0.0, u - 0.55) ** 2 * 4

    return _lens(shape, along, 4)


def thorn(bend=0.25, fat=0.15, around=6, steps=3):
    """A hooked thorn one metre tall, standing on the origin along +Z and leaning to +X. Its grain runs up it."""
    bm = bmesh.new()
    rings = []
    for i in range(steps):
        t = i / steps
        r = fat * (1 - t) ** 0.8 * (1.5 if i == 0 else 1)
        rings.append([bm.verts.new((bend * t * t + r * math.cos(math.tau * k / around), r * math.sin(math.tau * k / around), t)) for k in range(around)])
    tip = bm.verts.new((bend, 0, 1))
    for a, b in zip(rings, rings[1:]):
        for k in range(around):
            bm.faces.new((a[k], a[(k + 1) % around], b[(k + 1) % around], b[k]))
    for k in range(around):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % around], tip))
    bm.faces.new(reversed(rings[0]))
    return bm


def thorns(name, places, material, parent=None, bend=0.25, fat=0.15):
    """Thorns coloured from root to tip. The leafy pattern reads X, so their grain is turned on its side."""
    obj = stamp(name, thorn(bend, fat), places, material, parent)
    if obj:
        data = obj.data.attributes['grain'].data
        flat = [0.0] * (len(data) * 3)
        data.foreach_get('vector', flat)
        turned = []
        for i in range(0, len(flat), 3):
            turned += (flat[i + 2] + 0.001, 0.2 + flat[i + 1], flat[i])
        data.foreach_set('vector', turned)
    return obj


def tuft(seed=0):
    """A low cushion of moss about a metre across."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    for v in bm.verts:
        v.co *= 1 + 0.45 * noise.noise(Vector((v.co.x, v.co.y, 0)) * 4.5 + Vector((seed, 0, 0)))
        v.co.z = max(v.co.z * 0.38, -0.12)
    return bm


def fern(fronds=5, pairs=4, seed=0):
    """A fern about two metres across, growing up from the origin."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for f in range(fronds):
        turn = Matrix.Rotation(math.tau * f / fronds + rng.uniform(-0.25, 0.25), 4, 'Z') @ Matrix.Scale(rng.uniform(0.8, 1.1), 4)
        rise = rng.uniform(0.5, 0.75)

        def stem(t):
            return Vector((t, 0, rise * math.sin(t * 2.5)))

        for i in range(pairs + 1):
            t = 0.16 + 0.8 * i / pairs
            size = 0.3 * math.sin(math.pi * min(0.97, t) ** 0.8) + 0.07
            ahead = (stem(t + 0.02) - stem(t)).normalized()
            for side in ((-1, 1) if i < pairs else (0,)):
                out = (ahead * 0.45 + Vector((0, side, -0.18))).normalized() if side else ahead
                across = out.cross(Vector((0, 0, 1))).normalized() * size * 0.17
                root = stem(t)
                q = [bm.verts.new(turn @ p) for p in (root, root + out * size * 0.45 + across, root + out * size, root + out * size * 0.45 - across)]
                low = bm.verts.new(turn @ (root + out * size * 0.45 - Vector((0, 0, 0.012))))
                bm.faces.new(q)
                for a, b in zip(q, q[1:] + q[:1]):
                    bm.faces.new((b, a, low))
    return bm


def mushroom(cap=0.5, tall=0.6):
    """A toadstool on +Z, about a metre tall."""
    bm = bmesh.new()
    profile = [(0.09, 0), (0.06, tall * 0.5), (0.07, tall), (cap * 0.9, tall - 0.06), (cap, tall), (cap * 0.8, tall + 0.18), (cap * 0.4, tall + 0.3)]
    n = 9
    rings = [[bm.verts.new((r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z)) for k in range(n)] for r, z in profile]
    top = bm.verts.new((0, 0, tall + 0.33))
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    for k in range(n):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % n], top))
    bm.faces.new(reversed(rings[0]))
    return bm


def crystal(sides=6):
    """A pointed crystal one metre tall on +Z."""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.tau * k / sides), r * math.sin(math.tau * k / sides), z)) for k in range(sides)] for r, z in ((0.13, -0.1), (0.2, 0.35), (0.17, 0.74))]
    tip = bm.verts.new((0.03, 0.02, 1))
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    bm.faces.new(reversed(rings[0]))
    return bm


# ---------------------------------------------------------------- where things go


def stand(at, normal=(0, 0, 1), turn=0.0, size=1.0):
    """A stamp's place standing along a direction, turned about it by some radians."""
    scale = Matrix.Diagonal((*(size if hasattr(size, '__len__') else (size,) * 3), 1))
    return Matrix.Translation(at) @ Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix().to_4x4() @ Matrix.Rotation(turn, 4, 'Z') @ scale


def lie(at, ahead, up=(0, 0, 1), size=1.0):
    """A stamp's place pointing its +X ahead with its face towards up."""
    x = Vector(ahead).normalized()
    y = Vector(up).cross(x)
    y = y.normalized() if y.length > 1e-4 else Vector((0, 1, 0))
    z = x.cross(y)
    scale = Matrix.Diagonal((*(size if hasattr(size, '__len__') else (size,) * 3), 1))
    return Matrix.Translation(at) @ Matrix((x, y, z)).transposed().to_4x4() @ scale


def scatter(obj, count, seed=0, keep=None, size=(0.8, 1.2), ahead=None, lift=0.3, gap=0.0, sink=0.0):
    """Random places on a mesh's skin, as many as fit. Keep(point, normal) says where they may grow.

    They stand along the skin, or lie towards ahead (a direction, or a function of the point) raised by lift.
    """
    rng = random.Random(seed)
    turn = obj.matrix_basis
    spots = []
    faces = obj.data.polygons
    heavy = [f.area for f in faces]
    for f in rng.choices(faces, heavy, k=count * 12):
        at, normal = turn @ f.center, (turn.to_3x3() @ f.normal).normalized()
        if keep and not keep(at, normal) or gap and any((at - s.translation).length < gap for s in spots):
            continue
        big = rng.uniform(*size)
        at = at - normal * sink * big
        if ahead is None:
            spots.append(stand(at, normal, rng.uniform(0, math.tau), big))
        else:
            way = Vector(ahead(at) if callable(ahead) else ahead)
            way = way - normal * way.dot(normal)
            if way.length < 1e-3:
                continue
            way = way.normalized() + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0)) + normal * lift
            spots.append(lie(at, way, normal, big))
        if len(spots) == count:
            break
    return spots


def ring(count, radius, z=0.0, tilt=0.0, size=1.0, turn=0.0, at=(0, 0)):
    """Places round a circle with +X pointing outwards, raised by tilt degrees."""
    out = []
    for i in range(count):
        a = math.tau * (i + turn) / count
        t = math.radians(tilt)
        flat = Vector((math.cos(a), math.sin(a), 0))
        out.append(lie(Vector((at[0], at[1], z)) + flat * radius, flat * math.cos(t) + Vector((0, 0, math.sin(t))), Vector((0, 0, math.cos(t))) - flat * math.sin(t), size))
    return out


def winding(points, turns, gap, radius, phase=0.0, end=None, steps=8):
    """Points for a vine that climbs round a limb's (x, y, z, radius) points."""
    path = kit.curve(points, steps)
    side, out = None, []
    for i, (x, y, z, r) in enumerate(path):
        t = i / (len(path) - 1)
        ahead = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        if side is None:
            side = ahead.cross(Vector((1, 0, 0)))
            if side.length < 0.1:
                side = ahead.cross(Vector((0, 1, 0)))
        side = (side - ahead * side.dot(ahead)).normalized()
        a = math.tau * (turns * t + phase)
        at = Vector((x, y, z)) + (side * math.cos(a) + ahead.cross(side) * math.sin(a)) * (r + gap)
        out.append((*at, radius + ((end if end is not None else radius * 0.5) - radius) * t))
    return out


def root(start, end, radius, seed=0, hump=0.35, tip=0.03, bends=4, wander=0.25):
    """Points for a root that arches out of something and dives into the ground."""
    rng = random.Random(seed)
    a, b = Vector(start), Vector(end)
    along = b - a
    side = Vector((-along.y, along.x, 0)).normalized()
    out = []
    for i in range(bends + 1):
        t = i / bends
        p = a.lerp(b, t) + side * (rng.uniform(-wander, wander) * math.sin(math.pi * t))
        p.z = a.z + (b.z - a.z) * (t ** 0.55) + hump * math.sin(math.pi * t) * (1 if i % 2 else 0.6)
        out.append((*p, radius + (tip - radius) * t ** 0.8))
    return out


# ---------------------------------------------------------------- legs and ground


def leg(number, hip, knee, foot, parent, phase=0.0, degrees=20, fold=34, axis='Y', ground=0.0):
    """Two pivots for one leg, from points in the parent's space: the upper limb steps, the lower folds.

    Returns the pivots, the knee as seen from the hip and the foot as seen from the knee. Splayed legs
    look best folding on X, which lifts the foot out sideways.
    """
    hip, knee, foot = Vector(hip), Vector(knee), Vector(foot)
    rate = 1 / (4 * (hip.z - ground) * math.sin(math.radians(degrees)))
    if axis == 'X':
        fold = math.copysign(fold, foot.y)
    upper = kit.part(f'Upper{number}', hip, parent, kit.step(degrees, phase, rate))
    lower = kit.part(f'Lower{number}', knee - hip, upper, kit.knee(fold, phase, rate, axis))
    return SimpleNamespace(upper=upper, lower=lower, knee=knee - hip, foot=foot - knee, out=Vector((foot.x - hip.x, foot.y - hip.y, 0)).normalized())


def toes(at, out, material, parent, count=5, long=0.5, radius=0.12, spread=250, seed=0, drop=0.16):
    """Root toes round a foot, pressing into the ground."""
    heading = math.atan2(out[1], out[0])
    for i in range(count):
        a = heading + math.radians(spread) * (i / (count - 1) - 0.5) if spread < 360 else heading + math.tau * i / count
        far = long * (0.8 + 0.35 * ((i * 7 + seed * 3) % 5) / 5)
        x, y = math.cos(a), math.sin(a)
        limb('Toe', [(at[0] + x * 0.02, at[1] + y * 0.02, at[2] + drop * 1.5, radius * 1.15), (at[0] + x * far * 0.45, at[1] + y * far * 0.45, at[2] + drop * 0.95, radius), (at[0] + x * far, at[1] + y * far, at[2] + radius * 0.3, radius * 0.4)], material, around=8, steps=3, seed=seed + i, parent=parent)


def insect_leg(number, hip, knee, foot, paints, parent, phase=0.0, fat=0.2, degrees=20, fold=26, spines=5, claw=0.3, material=None):
    """A chitin leg: a thick thigh rising to the knee, and a spined shin down to a pair of claws."""
    l = leg(number, hip, knee, foot, parent, phase, degrees, fold, 'X')
    k, d = l.knee, l.foot
    skin_ = material or paints.husk
    limb('Thigh', [(0, 0, 0, fat * 0.75), (k.x * 0.3, k.y * 0.3, k.z * 0.45, fat * 1.15), (k.x * 0.75, k.y * 0.75, k.z * 0.92, fat * 0.8), (k.x, k.y, k.z, fat * 0.62)], skin_, around=10, steps=4, flutes=3, groove=0.12, lumps=0.05, seed=number, parent=l.upper)
    kit.blob('Knee', (fat * 1.7,) * 3, k, paints.bone, lumps=0.1, detail=2, parent=l.upper)
    shin = [(0, 0, 0, fat * 0.62), (d.x * 0.35 + l.out.x * fat, d.y * 0.35 + l.out.y * fat, d.z * 0.3, fat * 0.66), (d.x * 0.8, d.y * 0.8, d.z * 0.72, fat * 0.36), (d.x, d.y, d.z + fat * 0.3, fat * 0.24)]
    limb('Shin', shin, skin_, around=9, steps=4, flutes=3, groove=0.14, lumps=0.05, seed=number + 7, parent=l.lower)
    out = l.out
    if spines:
        path = kit.curve(shin, 6)
        spots = []
        for i in range(spines):
            x, y, z, r = path[3 + round(i * (len(path) - 8) / max(1, spines - 1))]
            spots.append(stand((x + out.x * r * 0.7, y + out.y * r * 0.7, z), (out.x, out.y, -0.7), size=fat * (1.5 - 0.12 * i)))
        thorns('Spines', spots, paints.thorn, l.lower)
    for turn in (-32, 32):
        w = Matrix.Rotation(math.radians(turn), 3, 'Z') @ out
        limb('Claw', [(d.x, d.y, d.z + fat * 0.35, fat * 0.26), (d.x + w.x * claw * 0.6, d.y + w.y * claw * 0.6, d.z + fat * 0.42, fat * 0.18), (d.x + w.x * claw, d.y + w.y * claw, d.z + 0.01, 0.01)], paints.bone, around=7, steps=3, parent=l.lower)
    return l


def thorn_bud(paints, turret, gun, x=0.0, z=1.3, size=1.0):
    """The bud that holds a great thorn, about 4.7 m long in all, facing +X. Gun must sit at (x + 1.45 * size, 0, z) under the turret."""
    before = set(bpy.data.objects)

    def sepal(a, back, long, wide, flare, material):
        def shape(u, v):
            swell = 0.84 * math.sin(math.pi * min(1, 0.2 + 0.62 * u)) ** 0.8 + flare * max(0, u - 0.62) ** 2 * 6
            half = wide * max(0.015, math.sin(math.pi * min(0.998, 0.14 + 0.86 * u ** 0.85)) ** 0.8)
            turn = a + v * half * 0.95
            r = swell + 0.05 - 0.05 * abs(v) + 0.02 * math.cos(v * 9)
            return x + back + long * u, r * math.cos(turn), z + r * math.sin(turn)

        sheet('Sepal', shape, material, 14, 8, 0.045, parent=turret)

    limb('Bud', [(x + a, 0, z + b, r) for a, b, r in ((-0.95, -0.1, 0.12), (-0.7, -0.06, 0.5), (-0.15, 0, 0.78), (0.55, 0.02, 0.7), (1.1, 0, 0.5), (1.3, 0, 0.44))], paints.hide, around=24, flutes=8, groove=0.05, lumps=0.05, parent=turret)
    kit.lathe('Throat', [(0, 0.4), (0.05, 0.36)], paints.sap, at=(x + 1.4, 0, z), parent=turret)
    for layer, (back, long, wide, flare) in enumerate(((-0.85, 1.9, 0.62, 0.12), (-0.4, 2.1, 0.66, 0.3))):
        for k in range(5):
            sepal(math.tau * (k + 0.5 * layer) / 5, back, long, wide, flare, paints.shell if layer else paints.vine)
    hoop('Lip', (x + 1.36, 0, z), (1, 0, 0), 0.44, 0.085, paints.flesh, around=8, count=20, parent=turret)
    limb('Great thorn', [(-0.5, 0, 0, 0.3), (0.1, 0, 0, 0.29), (0.8, 0, 0.03, 0.2), (1.6, 0, 0.02, 0.1), (2.2, 0, -0.04, 0.012)], paints.bone, around=14, flutes=5, groove=0.12, twist=0.35, lumps=0.05, parent=gun)
    thorns('Barbs', [stand((0.35 + k * 0.3, 0.21 * math.cos(k * 2.4) * (1 - k * 0.13), 0.21 * math.sin(k * 2.4) * (1 - k * 0.13)), (-0.7, math.cos(k * 2.4), math.sin(k * 2.4)), size=0.24) for k in range(5)], paints.thorn, gun)
    middle = Vector((x, 0, z))
    for obj in set(bpy.data.objects) - before:
        obj.data.transform(Matrix.Scale(size, 4))
        obj.location = obj.location * size + (middle * (1 - size) if obj.parent == turret else Vector())


def blossoms(name, clumps, paints, parent, each=3, size=0.9, seed=0, petals=5, out=1.15):
    """Flowers in the owner's colour standing proud of a canopy, mostly on top where players see them."""
    rng = random.Random(seed)
    places = []
    for x, y, z, r in clumps:
        for k in range(each):
            a, t = k * 2.39996 + rng.uniform(0, 1) + x, 0.25 + 0.6 * (k + 0.5) / each
            up = Vector((math.cos(a) * t, math.sin(a) * t, math.sqrt(1 - t * t)))
            centre = Vector((x, y, z)) + Vector((up.x, up.y, up.z * 0.8)) * r * out
            side = up.cross(Vector((0.3, 0.9, 0.2))).normalized()
            for p in range(petals):
                b = math.tau * p / petals
                places.append(lie(centre, side * math.cos(b) + up.cross(side) * math.sin(b) + up * 0.4, up, size * rng.uniform(0.9, 1.1)))
            kit.blob('Blossom heart', (size * 0.3,) * 3, centre + up * size * 0.12, paints.amber, lumps=0, detail=1, parent=parent)
    return stamp(name, petal(width=0.85, along=3), places, paints.petal, parent)


def lantern(at, paints, parent, size=0.5, cord=0.6, glow=None):
    """A glowing seed pod hanging from a cord whose top is at a point."""
    x, y, z = at
    limb('Cord', [(x, y, z, size * 0.07), (x + size * 0.1, y, z - cord * 0.6, size * 0.06), (x, y, z - cord, size * 0.08)], paints.vine, around=4, steps=2, lumps=0, parent=parent)
    limb('Lantern', [(x, y, z - cord, size * 0.1), (x, y, z - cord - size * 0.3, size * 0.34), (x, y, z - cord - size * 0.85, size * 0.4), (x, y, z - cord - size * 1.3, size * 0.04)], glow or paints.amber, around=9, steps=2, flutes=3, groove=0.08, lumps=0, parent=parent)
    stamp('Lantern cap', leaf(width=0.6, droop=0.9, along=3), ring(4, 0.02, z - cord, -25, size * 0.75, at=(x, y)), paints.vine, parent)


def knothole(at, normal, radius, paints, parent, glow=None, squash=0.85, fat=0.3):
    """A round lit window with a swollen bark rim."""
    at, n = Vector(at), Vector(normal).normalized()
    pane = kit.blob('Window', (radius * 0.5, radius * 2 * squash, radius * 2), at, glow or paints.amber, lumps=0.03, detail=2, parent=parent)
    pane.rotation_euler = n.to_track_quat('X', 'Z').to_euler()
    hoop('Window rim', at + n * radius * 0.12, n, radius * 1.08, radius * fat, paints.bark, around=7, count=14, squash=squash, swell=0.2, seed=at.z + at.y, parent=parent)


def deck(start, end, inner, outer, z, paints, parent, at=(0, 0), rail=True, material=None, posts=0.9):
    """A crescent platform round a trunk between two angles in degrees, on brackets, with a twig rail."""
    a0, a1 = math.radians(start), math.radians(end)

    def floor(u, v):
        a = a0 + (a1 - a0) * u
        r = inner + (outer - inner) * (v + 1) / 2 * (0.25 + 0.75 * math.sin(math.pi * min(0.999, max(0.001, u))) ** 0.45)
        return at[0] + r * math.cos(a), at[1] + r * math.sin(a), z + 0.03 * math.sin(a * 23)

    long = abs(a1 - a0) * outer
    n = max(10, round(long / 0.45))
    sheet('Deck', floor, material or paints.wood, n, 4, 0.2, parent=parent)
    lip = [Vector(floor(i / 14, 1)) for i in range(15)]
    limb('Deck lip', [(*p, 0.13) for p in lip], paints.bark, around=7, steps=2, flutes=3, parent=parent)
    for i in range(1, 14, 3):
        p = lip[i]
        a = a0 + (a1 - a0) * i / 14
        limb('Bracket', [(at[0] + inner * 0.96 * math.cos(a), at[1] + inner * 0.96 * math.sin(a), z - 1.5, 0.24), (at[0] + (inner + 0.35) * math.cos(a), at[1] + (inner + 0.35) * math.sin(a), z - 0.6, 0.17), (p.x * 0.97 + at[0] * 0.03, p.y * 0.97 + at[1] * 0.03, z - 0.1, 0.1)], paints.bark, around=7, steps=4, flutes=3, seed=i, parent=parent)
    if rail:
        for high, thick in ((posts, 0.05), (posts * 0.55, 0.035)):
            limb('Rail', [(p.x, p.y, p.z + high * (1 + 0.06 * math.sin(i * 2.1)), thick) for i, p in enumerate(lip)], paints.bare, around=4, steps=1, parent=parent)
        for i in range(0, 15, 2):
            p = lip[i]
            limb('Rail post', [(p.x, p.y, p.z, 0.06), (p.x, p.y, p.z + posts * 1.12, 0.045)], paints.bare, around=5, steps=1, lumps=0.3, seed=i, parent=parent)


def banner(top, wide, long, out, paints, parent, wave=0.12, tails=2, material=None):
    """A hanging cloth of coloured silk below a point, facing out, ending in points."""
    top, n = Vector(top), Vector((out[0], out[1], 0)).normalized()
    side = Vector((-n.y, n.x, 0))

    def cloth(u, v):
        end = 1 - 0.16 * abs(math.sin(math.pi * tails * (v + 1) / 2)) if tails else 1
        return top + side * v * wide / 2 * (1 - 0.12 * u) - Vector((0, 0, long * u * end)) + n * (wave * math.sin(u * 5 + v * 2) * u + 0.05 * math.cos(v * 9))

    obj = sheet('Banner', cloth, material or paints.sail, 10, 10, 0.05, parent=parent)
    limb('Banner pole', [(*(top - side * wide * 0.58), 0.07), (*(top + n * 0.05), 0.08), (*(top + side * wide * 0.58), 0.07)], paints.bare, around=6, steps=3, parent=parent)
    return obj


def heap(at, size, count, paints, parent, seed=0, big=(0.5, 1.0)):
    """A mound of pale crystal filling a hopper."""
    rng = random.Random(seed)
    kit.blob('Crystal bed', (size[0], size[1], size[2]), at, paints.crystal, lumps=0.25, detail=3, sharp=True, parent=parent)
    places = []
    for _ in range(count):
        a, t = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0, 0.9))
        p = Vector((math.cos(a) * t * size[0] / 2, math.sin(a) * t * size[1] / 2, math.sqrt(1 - t * t) * size[2] / 2 * 0.8))
        way = Vector((p.x / size[0], p.y / size[1], 0.45)) + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
        places.append(stand(Vector(at) + p, way, rng.uniform(0, 6), rng.uniform(*big)))
    stamp('Crystals', crystal(), places, paints.crystal, parent)


def bed(size, paints, hull, seed=0, height=0.32, roots=9, inner=1.4, bare=None):
    """Living ground under a building: the kit's footing hidden in a mossy mound with roots running out of it."""
    kit.footing(size, paints.soil, hull, lift=0.05, trim=size * 0.72)  # Wholly under the mound.
    half = size * 2 - 0.15
    rng = random.Random(seed)
    shift = Vector((seed * 3.3, 1.7, 0))

    def reach(a):
        c, s = abs(math.cos(a)), abs(math.sin(a))
        squarish = 1 / (c ** 2.7 + s ** 2.7) ** (1 / 2.7)
        return half * min(1.0 / max(c, s), squarish * (0.95 + 0.11 * noise.fractal(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, seed)), 0.8, 2.0, 3)))

    bm = bmesh.new()
    around, rows = 72, 9
    rings = []
    for i in range(1, rows + 2):
        line = []
        for k in range(around):
            a = math.tau * k / around
            t = min(1.0, i / rows)
            p = Vector((math.cos(a), math.sin(a), 0)) * reach(a) * t ** 0.8
            swell = noise.fractal(p * (1.2 / size ** 0.5) + shift, 0.8, 2.0, 3)
            p.z = height * (1 - t ** 5) * (1 + 0.55 * swell) if i <= rows else -2.0
            line.append(bm.verts.new(p))
        rings.append(line)
    top = bm.verts.new((0, 0, height))
    for k in range(around):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % around], top))
        for a, b in zip(rings, rings[1:]):
            bm.faces.new((a[k], b[k], b[(k + 1) % around], a[(k + 1) % around]))
    ground = _soft(kit._object('Rootbed', bm, paints.soil, hull))
    for i in range(roots):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / roots
        far = reach(a) * rng.uniform(0.88, 0.98)
        r = rng.uniform(0.13, 0.24) * size ** 0.5 * 0.75
        c, s = math.cos(a), math.sin(a)
        limb('Bed root', root((c * inner, s * inner, height + 0.25), (c * far, s * far, -0.12), r, seed=seed * 11 + i, hump=0.18, tip=r * 0.35, bends=5, wander=0.5), bare or paints.bark, around=7, steps=3, seed=i, parent=hull)
    return ground


def undergrowth(ground, paints, hull, seed=0, ferns=8, tufts=26, caps=9, clear=2.0, size=0.45, keep=None):
    """Ferns, moss and glowing toadstools over the bed, leaving a clear circle in the middle."""
    def grows(at, normal):
        return normal.z > 0.7 and at.xy.length > clear and at.z > 0.12 and (keep is None or keep(at))

    stamp('Ferns', fern(seed=2), scatter(ground, ferns, seed + 1, grows, (size * 0.8, size * 1.35), gap=size * 1.6), paints.leaf, hull)
    stamp('Moss tufts', tuft(), scatter(ground, tufts, seed + 2, grows, (size * 0.8, size * 1.9), gap=size * 0.6), paints.moss, hull)
    stamp('Toadstools', mushroom(), scatter(ground, caps, seed + 3, grows, (size * 0.6, size * 1.2), gap=size * 0.5), paints.bone, hull)


def grown(parts, factor=1.0):
    """Call this last. Scales the whole asset, with its joints, patterns and how far its parts travel,
    and lists where its triangles went in build/preview-<name>.txt."""
    import json

    tally = {}
    for obj in list(bpy.data.objects):
        obj.location *= factor
        if obj.type in ('MESH', 'CURVE'):
            obj.data.transform(Matrix.Scale(factor, 4))
            if obj.type == 'CURVE':
                obj.data.bevel_depth *= factor
            else:
                tally[obj.name.split('.')[0]] = tally.get(obj.name.split('.')[0], 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
        elif 'move' in obj:
            m = json.loads(obj['move'])
            if m['kind'] in ('Recoil', 'Bob', 'Roll'):
                m['amount'] *= factor
            if m['kind'] in ('Step', 'Knee'):
                m['rate'] /= factor
            obj['move'] = json.dumps(m)
    print('TRIS', sum(tally.values()))
    print('TALLY', sorted(tally.items(), key=lambda t: -t[1]))
    return tuple(parts)
