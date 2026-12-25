"""What the Boreal Signal's assets share: paints, struts, legs, dishes, horns, forks and snow.

    p = boreal.paints()
    leg = boreal.leg(0, hip, knee, foot, hull, p, phase=0.0)

Points are given in the space of the parent part unless it says otherwise.
"""
import math
import random
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit

RIME = 'e9eff4'


def rime(mat, amount=0.45, patch=1.3, hoar=0.035):
    """Lays patchy frost on whatever faces up, and a breath of it on everything else. Returns the paint.

    The kit's own cover is all or nothing on a level top. This one breaks into patches.
    """
    g = kit.Graph.__new__(kit.Graph)
    g.tree = mat.node_tree
    shader = next(n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    colour, rough = (shader.inputs[k].links[0].from_socket for k in ('Base Color', 'Roughness'))
    metal = shader.inputs['Metallic']
    facing = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(facing.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])
    broad, fine = g.noise(patch, 7, 0.62, stored=True), g.noise(14, 8, 0.75, stored=True)
    grain = g.math('ADD', g.math('MULTIPLY', broad, 0.72), g.math('MULTIPLY', fine, 0.28))
    edge = 0.72 - amount * 0.45
    lying = g.math('MULTIPLY', g.ramp(facing.outputs['Z'], 0.25, 0.75), g.ramp(grain, edge - 0.035, edge + 0.05))
    haze = g.math('MULTIPLY', g.ramp(grain, 0.42, 0.66), hoar)
    lying = g.math('MAXIMUM', g.math('MULTIPLY', lying, 0.94), haze)
    g.set(shader.inputs['Base Color'], g.mix(lying, colour, kit.rgb(RIME)))
    g.set(shader.inputs['Roughness'], g.math('MAXIMUM', rough, g.math('MULTIPLY', lying, 0.85)))
    if metal.links:
        g.set(metal, g.math('SUBTRACT', metal.links[0].from_socket, lying))
    return mat


def paints(frost=0.42, patch=1.3, small=False):
    """Fresh materials. Call it inside build(), because each preview starts from an empty file.

    Small is for soldiers' gear, whose pieces are too little for the kit's wide band of edge wear.
    """
    grit = dict(dust='aeb0b2', dust_amount=0.28)
    worn = '4c5663' if small else '8d97a3'
    return SimpleNamespace(
        black=rime(kit.painted('Black steel', '232b38', bare=worn, rough=0.42, wear=0.42, metal_paint=0.12, dust='aeb0b2', dust_amount=0.16), frost, patch),
        plain=rime(kit.painted('Black steel bare of frost', '222833', bare=worn, rough=0.4, wear=0.42, metal_paint=0.12, **grit), 0.0, patch, 0.02),
        grey=rime(kit.painted('Gunmetal', '56616f', bare='76818f' if small else 'aab4bf', rough=0.4, wear=0.4, metal_paint=0.3, **grit), frost * 0.9, patch),
        pale=rime(kit.painted('Pale enamel', '737e8c', bare='5a626c', rough=0.42, wear=0.3, **grit), frost * 0.7, patch),
        steel=kit.painted('Bright steel', '8b95a0', bare='c9d0d6', rough=0.28, wear=0.4, metal_paint=0.85, dust_amount=0.12),
        dark=kit.painted('Fittings', '15181e', bare='4b525b', rough=0.6, wear=0.3, **grit),
        rubber=kit.painted('Rubber', '101216', bare='1a1d21', rough=0.8, wear=0.05, **grit),
        team=rime(kit.painted('Team paint', '5a22b4', bare='6f3fc6' if small else 'b3b8c0', rough=0.36, wear=0.36, dust_amount=0.1, team=True), frost * 0.4, patch, 0.03),
        lagging=rime(kit.natural('Lagging', '848b94', '636a74', scale=3.5, rough=0.85, bump=0.5, depth=0.02, dust_amount=0.2), frost, patch),
        bronze=rime(kit.painted('Black bronze', '3a2f27', bare='a07a4c', rough=0.34, wear=0.5, metal_paint=0.85, dust_amount=0.1), frost * 0.7, patch, 0.05),
        concrete=rime(kit.natural('Cold concrete', '747a82', '596069', scale=1.1, rough=0.9, bump=0.5, dust='c8ccd0', dust_amount=0.4), 0.4, 0.45, 0.2),
        snow=kit.natural('Snow', 'eef3f8', 'd3dde8', scale=1.6, rough=0.8, bump=0.35, depth=0.04, dust_amount=0.0),
        crystal=kit.natural('Pale crystal', 'cbe3ec', '6fa9bf', scale=2.6, rough=0.16, bump=0.06, depth=0.01, dust_amount=0.0),
        glass=kit.glass('Dark glass', '0b0a16'),
        glow=kit.glow('Violet light', '8a48ff', 3.4),
        lamp=kit.glow('Lamp', 'dfd2ff', 9),
        warm=kit.glow('Warm window', 'ff8420', 1.9),
    )


# ---------------------------------------------------------------- shapes


def box(name, size, at, material, bevel=0.02, rot=(0, 0, 0), parent=None):
    """The kit's box with plain chamfers: a third of the triangles, and it suits cut steel."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    kit._bevel(bm, bevel, 1)
    obj = kit._object(name, bm, material, parent)
    obj.location = at
    obj.rotation_euler = [math.radians(a) for a in rot]
    return obj


def bolts(name, points, material, radius=0.035, height=0.022, normal=(0, 0, 1), parent=None):
    """The kit's rivets, six-sided and with no hidden face."""
    turn = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix().to_4x4()
    return kit.stamp(name, nub(radius, height), [Matrix.Translation(q) @ turn for q in points], material, f'nut {material.name}', parent)


def nub(radius, height):
    """One rivet, standing along Z, ready for kit.stamp."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=radius, radius2=radius * 0.66, depth=height)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < -height * 0.4], context='FACES_ONLY')
    return bm


def hose(name, points, radius, material, parent=None, smooth=True):
    """The kit's pipe with only as many sides and joints as show."""
    obj = kit.pipe(name, points, radius, material, parent=parent, smooth=smooth)
    obj.data.bevel_resolution = 3 if radius > 0.12 else 2 if radius > 0.045 else 1
    obj.data.resolution_u = obj.data.splines[0].resolution_u = 6 if radius > 0.12 else 4
    return obj


def mount(name, at, rot, parent):
    """A turned holder for a group of pieces inside one part. It isn't a part itself."""
    holder = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(holder)
    holder.location = at
    holder.rotation_euler = [math.radians(a) for a in rot]
    holder.parent = parent
    return holder


def _corners(wide, deep, cut):
    w, d = wide / 2, deep / 2
    c = min(w, d) * cut
    return [(w, d - c), (w - c, d), (c - w, d), (-w, d - c), (-w, c - d), (c - w, -d), (w - c, -d), (w, c - d)]


def _skin(name, rings, material, parent, bevel, closed=False, caps=True):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:] + rings[:1] if closed else rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if caps and not closed:
        bm.faces.new(rings[0])
        bm.faces.new(reversed(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    kit._bevel(bm, bevel, 1)
    return kit._object(name, bm, material, parent)


def limb(name, a, b, sections, material, parent, bevel=0.012, across=(0, 1, 0), cut=0.35):
    """A machined strut from a to b through (share of the way, width, depth, forward shift) sections.

    Width lies along `across`. Forward is +X on a hanging limb and up on one that points ahead.
    """
    a, b = Vector(a), Vector(b)
    ahead = (b - a).normalized()
    side = Vector(across)
    side = (side - ahead * side.dot(ahead)).normalized()
    front = ahead.cross(side)
    rings = []
    for t, wide, deep, *shift in sections:
        at = a.lerp(b, t) + front * (shift[0] if shift else 0)
        rings.append([at + side * u + front * v for u, v in _corners(wide, deep, cut)])
    return _skin(name, rings, material, parent, bevel)


def beam(name, a, b, wide, deep, material, parent, across=(0, 1, 0), bevel=0.012):
    """A plain girder of one thickness."""
    return limb(name, a, b, [(0, wide, deep), (1, wide, deep)], material, parent, bevel, across, cut=0.2)


def sweep(name, path, wide, deep, material, parent, up=(0, 0, 1), bevel=0.0, closed=False, cut=0.3, ends=(1, 1)):
    """A bar bent along a path. Depth lies along `up`. Ends thin or thicken the first and last points."""
    pts = [Vector(p) for p in path]
    up = Vector(up)
    rings = []
    for i, p in enumerate(pts):
        if closed:
            ahead = pts[(i + 1) % len(pts)] - pts[i - 1]
        else:
            ahead = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        ahead.normalize()
        side = up.cross(ahead).normalized()
        top = ahead.cross(side)
        k = ends[0] + (ends[1] - ends[0]) * i / max(1, len(pts) - 1)
        rings.append([p + side * u + top * v for u, v in _corners(wide * k, deep * k, cut)])
    return _skin(name, rings, material, parent, bevel, closed)


def facet(name, sections, material, parent, bevel=0.03, y=0):
    """The faction's hull: flat chamfered plates through (x, half width, bottom, top, top cut, bottom cut)."""
    rings = []
    for x, w, low, high, cut, *under in sections:
        c, u = min(cut, w * 0.9), min(under[0] if under else cut, w * 0.9)
        rise = (high - low) * 0.48
        rings.append([(x, y + s * a, z) for s, a, z in (
            (1, w, high - min(c, rise)), (1, w - c, high), (-1, w - c, high), (-1, w, high - min(c, rise)),
            (-1, w, low + min(u, rise)), (-1, w - u, low), (1, w - u, low), (1, w, low + min(u, rise)))])
    return _skin(name, rings, material, parent, bevel)


def spindle(name, a, b, profile, material, parent, segments=14):
    """A turned piece from a to b through (share of the way, radius) points."""
    a, b = Vector(a), Vector(b)
    d = b - a
    obj = kit.lathe(name, [(t * d.length, r) for t, r in profile], material, at=a, axis='Z', segments=segments, parent=parent)
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    return obj


def cloth(name, surface, material, parent, across=8, along=8, thick=0.02):
    """A thin panel with both faces, over a surface(u, v) that gives points."""
    pts = [[Vector(surface(i / across, j / along)) for i in range(across + 1)] for j in range(along + 1)]
    bm = bmesh.new()
    sheets = []
    for sign in (0.5, -0.5):
        sheet = []
        for j in range(along + 1):
            line = []
            for i in range(across + 1):
                du = pts[j][min(i + 1, across)] - pts[j][max(i - 1, 0)]
                dv = pts[min(j + 1, along)][i] - pts[max(j - 1, 0)][i]
                n = du.cross(dv)
                line.append(bm.verts.new(pts[j][i] + (n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))) * thick * sign))
            sheet.append(line)
        for j in range(along):
            for i in range(across):
                bm.faces.new((sheet[j][i], sheet[j][i + 1], sheet[j + 1][i + 1], sheet[j + 1][i]))
        sheets.append(sheet)
    a, b = sheets
    rim = [(0, i) for i in range(across)] + [(j, across) for j in range(along)] + [(along, i) for i in range(across, 0, -1)] + [(j, 0) for j in range(along, 0, -1)]
    for (j, i), (k, m) in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((a[j][i], a[k][m], b[k][m], b[j][i]))
    return kit._object(name, bm, material, parent)


def wing(name, stations, material, parent, around=18):
    """A wing through (y, front edge x, back edge x, z, thickness) stations. Returns its upper surface.

    The surface takes (share of the span, share of the chord, height above the skin) and gives a point.
    """
    foil = lambda c: 5 * (0.2969 * math.sqrt(max(c, 0)) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3 - 0.1015 * c ** 4) + 0.012
    shares = [0.5 - 0.5 * math.cos(math.pi * i / around) for i in range(around + 1)]
    rings = []
    for y, lead, trail, z, thick in stations:
        ring = [(lead + (trail - lead) * c, y, z + thick * foil(c)) for c in shares]
        rings.append(ring + [(lead + (trail - lead) * c, y, z - thick * 0.6 * foil(c)) for c in reversed(shares[1:-1])])
    _skin(name, rings, material, parent, 0)

    def surface(u, c, lift=0.0):
        t = u * (len(stations) - 1)
        i = min(int(t), len(stations) - 2)
        y, lead, trail, z, thick = (p + (q - p) * (t - i) for p, q in zip(stations[i], stations[i + 1]))
        return lead + (trail - lead) * c, y, z + thick * foil(c) + lift
    return surface


def rod(name, a, b, radius, material, parent, segments=12):
    return spindle(name, a, b, [(0, radius), (1, radius)], material, parent, segments)


def piston(a, b, r, p, parent, share=0.58):
    """A ram: a sleeve with collars, a bright rod and an eye at each end."""
    spindle('Ram sleeve', a, b, [(0.04, r * 0.7), (0.06, r), (share - 0.07, r), (share - 0.06, r * 1.22), (share, r * 1.22), (share + 0.01, r * 0.6)], p.plain, parent, 14)
    spindle('Ram rod', a, b, [(share - 0.02, r * 0.52), (0.97, r * 0.52)], p.steel, parent, 8)
    for q in (a, b):
        kit.lathe('Ram eye', [(-r * 0.9, r * 0.8), (-r * 0.8, r * 1.05), (r * 0.8, r * 1.05), (r * 0.9, r * 0.8)], p.grey, at=q, axis='Y', segments=12, parent=parent)


def drum(name, at, radius, wide, p, parent, axis='Y', studs=8, material=None, cap=None):
    """A joint: a fat bearing with a capped, bolted face on both ends."""
    h = wide / 2
    kit.lathe(name, [(-h, radius * 0.62), (-h * 0.98, radius * 0.9), (-h * 0.86, radius), (h * 0.86, radius), (h * 0.98, radius * 0.9), (h, radius * 0.62)], material or p.black, at=at, axis=axis, segments=24, parent=parent)
    kit.lathe(name + ' cap', [(-h * 1.1, radius * 0.3), (-h * 1.07, radius * 0.5), (h * 1.07, radius * 0.5), (h * 1.1, radius * 0.3)], cap or p.steel, at=at, axis=axis, segments=16, parent=parent)
    k = 'XYZ'.index(axis)
    for end in (-1, 1):
        points = []
        for i in range(studs):
            a = math.tau * (i + 0.5) / studs
            q = [radius * 0.74 * math.cos(a), radius * 0.74 * math.sin(a)]
            q.insert(k, end * h * 1.02)
            points.append(Vector(at) + Vector(q))
        bolts(name + ' bolts', points, p.steel, radius=radius * 0.09, height=radius * 0.1, normal=[end if i == k else 0 for i in range(3)], parent=parent)


# ---------------------------------------------------------------- legs


def rate(height, swing):
    return 1 / (4 * height * math.sin(math.radians(swing)))


def leg(i, hip, knee, foot, hull, p, phase=0.0, swing=20, fold=38, thick=0.3, back=False, pad=True, shield=True, size=1.0, high=None, still=False):
    """One walking leg through hip, knee and ankle, given in hull space. The foot reaches z = 0.

    `back` bends the knee the other way, like a wading bird's. `pad` gives a broad foot that stays
    level, as a part of its own; without it the leg ends in a domed spike. `high` is how far the hip is
    above the ground when the hull itself is a raised part. `still` makes a leg with no
    moving parts, for one that hangs in a workshop. Returns its parts.
    """
    hip, knee, foot = Vector(hip), Vector(knee), Vector(foot)
    r = rate(high or hip.z, swing)
    part = (lambda name, at, parent, move: mount(name, at, (0, 0, 0), parent)) if still else kit.part
    upper = part(f'Leg{i}', hip, hull, kit.step(swing, phase, r))
    lower = part(f'Shin{i}', knee - hip, upper, kit.knee(-fold if back else fold, phase, r))
    k, s = knee - hip, foot - knee
    out = 1 if hip.y >= 0 else -1
    t = thick
    bend = -1 if back else 1

    # The upper leg: a deep box beam, a ram behind it, a hose, and an armour plate in team colours.
    drum('Hip', (0, 0, 0), t * 0.92, t * 1.5, p, upper)
    limb('Thigh', (0, 0, 0), k, [(0.0, t * 0.9, t * 1.1), (0.16, t * 0.95, t * 1.5), (0.55, t * 0.8, t * 1.15), (0.9, t * 0.66, t * 0.85), (1.0, t * 0.6, t * 0.7)], p.black, upper, bevel=t * 0.06)
    along = k.normalized()
    front = along.cross((Vector((0, 1, 0)) - along * along.y).normalized())
    piston(tuple(k * 0.14 - front * bend * t * 1.05), tuple(k * 0.93 - front * bend * t * 0.62), t * 0.24, p, upper)
    hose('Hose', [k * 0.05 + Vector((0, out * t * 0.62, 0)) + front * t * 0.3, k * 0.35 + Vector((0, out * t * 0.95, 0)) + front * t * 0.1, k * 0.7 + Vector((0, out * t * 0.72, 0)) - front * t * 0.2, k * 0.99 + Vector((0, out * t * 0.5, 0))], t * 0.085, p.rubber, upper)
    if shield:
        limb('Thigh plate', k * 0.12 + front * bend * t * 0.62, k * 0.8 + front * bend * t * 0.4, [(0, t * 0.7, t * 0.18), (0.08, t * 1.12, t * 0.24, bend * t * 0.1), (0.6, t * 1.06, t * 0.24, bend * t * 0.1), (1, t * 0.55, t * 0.16)], p.team, upper, bevel=t * 0.04)
    bolts('Thigh bolts', [k * u + Vector((0, out * t * 0.42, 0)) for u in (0.3, 0.42, 0.54, 0.66)], p.steel, radius=t * 0.07, height=t * 0.07, normal=(0, out, 0), parent=upper)

    # The lower leg: a slimmer blade with a knee guard, a shock absorber and a thin light.
    drum('Knee', (0, 0, 0), t * 0.66, t * 1.12, p, lower, studs=6)
    limb('Shin', (0, 0, 0), s, [(0.0, t * 0.5, t * 0.7), (0.14, t * 0.58, t * 1.0), (0.5, t * 0.46, t * 0.72), (0.88, t * 0.38, t * 0.46), (1.0, t * 0.36, t * 0.4)], p.black, lower, bevel=t * 0.05)
    down = s.normalized()
    ahead = down.cross((Vector((0, 1, 0)) - down * down.y).normalized()) * bend
    limb('Knee guard', ahead * t * 0.72 - down * t * 0.62, ahead * t * 0.56 + down * t * 1.3, [(0, t * 0.5, t * 0.12, -bend * t * 0.1), (0.3, t * 0.98, t * 0.2, bend * t * 0.1), (0.62, t * 0.8, t * 0.18, bend * t * 0.05), (1, t * 0.36, t * 0.1)], p.grey, lower, bevel=t * 0.03)
    piston(tuple(s * 0.2 - ahead * t * 0.56), tuple(s * 0.86 - ahead * t * 0.34), t * 0.15, p, lower, share=0.5)
    for w in (-1, 1):
        limb('Shin light', s * 0.34 + Vector((0, w * t * 0.265, 0)), s * 0.68 + Vector((0, w * t * 0.225, 0)), [(0, t * 0.03, t * 0.09), (1, t * 0.03, t * 0.06)], p.glow, lower, bevel=0)
    for u in (0.3, 0.72):
        limb('Shin band', s * u, s * (u + 0.045), [(0, t * 0.62, t * (1.06 - u * 0.55)), (1, t * 0.62, t * (1.04 - u * 0.55))], p.grey, lower, bevel=t * 0.03)

    ankle = foot.z if not high else high - hip.z + foot.z
    if still:
        ankle = t * 1.05
    if not pad:
        kit.lathe('Peg', [(ankle * 0.35, t * 0.2), (-ankle * 0.1, t * 0.34), (-ankle * 0.45, t * 0.52), (-ankle * 0.72, t * 0.5), (-ankle * 0.94, t * 0.26), (-ankle, t * 0.08)], p.grey, at=s, axis='Z', segments=24, parent=lower)
        kit.lathe('Ankle', [(-t * 0.3, t * 0.2), (-t * 0.26, t * 0.3), (t * 0.26, t * 0.3), (t * 0.3, t * 0.2)], p.steel, at=s, axis='Y', segments=20, parent=lower)
        return [upper, lower]
    # Two joints in one place, undoing first the knee's turn and then the hip's, keep the foot level.
    joint = part(f'Ankle{i}', s, lower, kit.knee(fold if back else -fold, phase, r))
    sole = part(f'Foot{i}', (0, 0, 0), joint, kit.step(-swing, phase, r))
    drum('Ankle', (0, 0, 0), t * 0.46, t * 0.9, p, joint, studs=6)
    claw(sole, p, t * size, ankle)
    return [upper, lower, joint, sole]


def claw(sole, p, t, ankle):
    """A broad ice foot: a snowshoe plate, two thick toes and a heel, with crampon spikes."""
    floor = -ankle
    limb('Ankle block', (0, 0, t * 0.1), (0, 0, floor + t * 0.3), [(0, t * 0.6, t * 0.6), (0.4, t * 0.84, t * 1.0), (1, t * 1.3, t * 1.7)], p.black, sole, bevel=t * 0.05)
    kit.lathe('Snowshoe', [(floor + t * 0.03, t * 1.0), (floor + t * 0.06, t * 1.32), (floor + t * 0.2, t * 1.36), (floor + t * 0.27, t * 1.2), (floor + t * 0.3, t * 0.6)], p.grey, axis='Z', segments=12, parent=sole)
    for turn, long in ((19, 2.3), (-19, 2.3), (180, 1.75)):
        a = math.radians(turn)
        d = Vector((math.cos(a), math.sin(a), 0))
        across = Vector((-d.y, d.x, 0))
        tip = d * t * long
        limb('Toe', d * t * 0.3 + Vector((0, 0, floor + t * 0.46)), tip + Vector((0, 0, floor + t * 0.2)), [(0, t * 0.8, t * 0.6), (0.4, t * 0.98, t * 0.56), (0.85, t * 0.92, t * 0.4), (1, t * 0.7, t * 0.3)], p.black, sole, bevel=t * 0.05, across=across)
        limb('Toe plate', d * t * 0.8 + Vector((0, 0, floor + t * 0.72)), tip * 0.92 + Vector((0, 0, floor + t * 0.45)), [(0, t * 0.5, t * 0.08), (0.5, t * 0.66, t * 0.1), (1, t * 0.5, t * 0.07)], p.grey, sole, bevel=t * 0.02, across=across)
        for w in (-0.28, 0.28):
            spindle('Crampon', tip * 0.97 + across * t * w + Vector((0, 0, floor + t * 0.2)), tip * 1.08 + across * t * w + Vector((0, 0, floor)), [(0, t * 0.1), (0.6, t * 0.08), (1, t * 0.02)], p.steel, sole, 10)
    for w in (-1, 1):
        piston((t * 0.36, w * t * 0.42, -ankle * 0.2), (t * 1.15, w * t * 0.5, floor + t * 0.68), t * 0.1, p, sole)


# ---------------------------------------------------------------- listening gear


def dish(name, radius, p, parent, at=(0, 0, 0), rot=(0, 0, 0), deep=0.3, face=None, rim=None, ribs=12, feed=None, legs=3):
    """A panelled dish that looks along +X from its hub before it is turned. Returns its holder."""
    hub = mount(name, at, rot, parent)
    face, rim = face or p.pale, rim or p.team
    bowl = lambda r: deep * radius * (r / radius) ** 2
    t = radius * 0.03
    big = radius > 1.5
    sides, rounds = (56, 10) if big else (28, 5) if radius > 0.6 else (22, 4)
    inner = [(0, radius * 0.02)]
    for i in range(1, rounds + 1):
        r = radius * i / rounds
        inner.append((bowl(r), r))
        if big and i in (3, 6, 8) or not big and i == rounds - 2:
            inner += [(bowl(r) + t * 0.5, r + t * 0.1), (bowl(r) + t * 0.5, r + t * 0.6), (bowl(r), r + t * 0.7)]
    behind = 7 if big else 3
    kit.lathe(name + ' face', inner + [(bowl(radius) - t, radius)] + [(bowl(radius * i / (behind + 1)) - t * 1.6, radius * i / (behind + 1)) for i in range(behind, 0, -1)] + [(-t * 1.6, radius * 0.02)], face, segments=sides, parent=hub)
    x = bowl(radius)
    kit.lathe(name + ' rim', [(x - t * 2, radius * 0.985), (x - t * 2, radius * 1.03), (x + t, radius * 1.035), (x + t, radius * 0.985)], rim, segments=sides, parent=hub, ring=True)
    # Thin seams on the face and deep ribs behind.
    turns = [Matrix.Rotation(math.tau * i / ribs, 4, 'X') for i in range(ribs)]
    cuts = 8 if big else 3
    for front in (True, False):
        bm = bmesh.new()
        prior = None
        for i in range(cuts + 1):
            r = radius * (0.1 + 0.88 * i / cuts)
            w = t * (0.16 if front else 0.4)
            near = bowl(r) + (t * (0.3 if big else 1.0) if front else -t * 1.2)
            far = bowl(r) - t * 0.4 if front else bowl(r) - t * 1.6 - radius * 0.13 * (1.05 - i / cuts)
            ring = [bm.verts.new(q) for q in ((near, -w, r), (near, w, r), (far, w, r), (far, -w, r))]
            if prior:
                for a in range(3 if front else 4):
                    a = (a - 1) % 4 if front else a
                    bm.faces.new((prior[a], prior[(a + 1) % 4], ring[(a + 1) % 4], ring[a]))
            elif not front:
                bm.faces.new(ring)
            prior = ring
        if not front:
            bm.faces.new(prior)
        kit.stamp(name + (' seams' if front else ' ribs'), bm, turns, p.plain, f'{name} {front}', hub)
    kit.lathe(name + ' hub', [(-radius * 0.24, radius * 0.1), (-radius * 0.22, radius * 0.17), (-t, radius * 0.2)], p.black, segments=sides // 2, parent=hub)
    # The receiver, held at the focus.
    focus = radius * (1 / (4 * deep)) * 0.86
    for i in range(legs):
        a = math.tau * (i + 0.25) / legs
        r = radius * 0.86
        hose(name + ' strut', [(bowl(r), r * math.cos(a), r * math.sin(a)), (focus, radius * 0.05 * math.cos(a), radius * 0.05 * math.sin(a))], radius * 0.014 + 0.004, p.steel, parent=hub, smooth=False)
    kit.lathe(name + ' receiver', [(focus - radius * 0.14, radius * 0.08), (focus - radius * 0.06, radius * 0.05), (focus + radius * 0.04, radius * 0.06), (focus + radius * 0.12, radius * 0.045)], p.black, segments=12, parent=hub)
    kit.lathe(name + ' eye', [(focus - radius * 0.15, radius * 0.06), (focus - radius * 0.138, radius * 0.07)], feed or p.glow, segments=12, parent=hub)
    return hub


def horn(name, length, throat, mouth, p, parent, at=(0, 0, 0), rot=(0, 0, 0), skin=None, lip=None, bands=3, segments=40):
    """A flared horn whose throat sits at `at` and whose mouth faces +X before it is turned."""
    hub = mount(name, at, rot, parent)
    flare = lambda u: throat + (mouth - throat) * (0.32 * u + 0.68 * u ** 3.2)
    wall = mouth * 0.05
    steps = (0, 0.25, 0.5, 0.65, 0.78, 0.87, 0.94, 1)
    outer = [(length * u, flare(u) + wall) for u in steps]
    inner = [(length * u, max(flare(u), 0.01)) for u in steps[:1:-1]]
    kit.lathe(name + ' bell', outer + [(length + wall * 0.6, mouth + wall * 0.4)] + inner, skin or p.black, segments=segments, parent=hub)
    kit.lathe(name + ' lip', [(length * 0.86, flare(0.86) + wall), (length * 0.86, flare(0.86) + wall * 1.7), (length - wall, mouth + wall * 2), (length + wall, mouth + wall * 2.1), (length + wall, mouth + wall * 0.1), (length - wall, mouth * 0.97 + wall)], lip or p.team, segments=segments, parent=hub, ring=True)
    kit.lathe(name + ' mouth light', [(length * 0.8, flare(0.8) * 1.02), (length * 0.8, flare(0.8) * 0.93), (length * 0.815, flare(0.815) * 0.93), (length * 0.815, flare(0.815) * 1.02)], p.glow, segments=segments, parent=hub, ring=True)
    kit.lathe(name + ' plug', [(length * 0.4, flare(0.4) * 1.05), (length * 0.42, flare(0.4) * 0.5), (length * 0.62, flare(0.4) * 0.12)], p.plain, segments=14, parent=hub)
    for i in range(bands):
        u = 0.12 + 0.62 * i / max(1, bands - 1)
        r = flare(u) + wall
        kit.lathe(name + ' band', [(length * u - wall, r), (length * u - wall, r + wall * 1.1), (length * u + wall, r + wall * 1.3), (length * u + wall, r)], p.grey, segments=20, parent=hub, ring=True)
    kit.lathe(name + ' driver', [(-throat * 2.6, throat * 1.1), (-throat * 2.4, throat * 1.7), (-throat * 0.6, throat * 1.8), (-throat * 0.2, throat * 1.3), (length * 0.03, throat * 1.1)], p.plain, segments=16, parent=hub)
    for i in range(3):
        x = -throat * (2.2 - i * 0.6)
        kit.lathe(name + ' fin', [(x, throat * 1.6), (x, throat * 2.0), (x + throat * 0.22, throat * 2.0), (x + throat * 0.22, throat * 1.6)], p.grey, segments=16, parent=hub, ring=True)
    return hub


def fork(name, length, gap, thick, p, parent, at=(0, 0, 0), rot=(0, 0, 0), stem=0.8, metal=None, coil=True, rung=True):
    """A tuning fork lying flat with its tines along +X, open towards the front."""
    hub = mount(name, at, rot, parent)
    metal = metal or p.steel
    r = gap / 2
    bend = [(-r * math.cos(a) * 0.9, r * math.sin(a), 0) for a in [math.pi / 2 * (1 - i / 8) for i in range(17)]]
    path = [(length * u, r, 0) for u in (1, 0.8, 0.5, 0.2)] + bend + [(length * u, -r, 0) for u in (0.2, 0.5, 0.8, 1)]
    sweep(name + ' tines', path, thick, thick * 1.35, metal, hub, bevel=thick * 0.08)
    for side in (-1, 1):
        # Weights at the tips, and a light running down the inside of each tine.
        limb(name + ' weight', (length * 0.86, side * r, 0), (length * 1.02, side * r, 0), [(0, thick * 1.2, thick * 1.5), (0.1, thick * 1.5, thick * 1.85), (0.9, thick * 1.5, thick * 1.85), (1, thick * 1.1, thick * 1.4)], p.team, hub, bevel=thick * 0.08)
        limb(name + ' weight cap', (length * 1.0, side * r, 0), (length * 1.035, side * r, 0), [(0, thick * 1.0, thick * 1.2), (1, thick * 0.8, thick)], p.plain, hub, bevel=thick * 0.05)
        limb(name + ' tine light', (length * 0.12, side * (r - thick * 0.53), 0), (length * 0.82, side * (r - thick * 0.53), 0), [(0, thick * 0.1, thick * 0.3), (1, thick * 0.1, thick * 0.3)], p.glow, hub, bevel=0)
    kit.lathe(name + ' stem', [(-r * 0.9 - stem, thick * 0.6), (-r * 0.9 - stem * 0.95, thick * 0.75), (-r * 0.9 - stem * 0.1, thick * 0.75), (-r * 0.8, thick * 0.9), (-r * 0.6, thick * 0.6)], metal, segments=24, parent=hub)
    if coil:
        for i in range(4):
            x = -r * 0.9 - stem * (0.24 + 0.17 * i)
            kit.lathe(name + ' coil', [(x - stem * 0.05, thick * 0.7), (x - stem * 0.05, thick * 1.45), (x + stem * 0.05, thick * 1.45), (x + stem * 0.05, thick * 0.7)], p.plain if i % 2 else p.glow, segments=28, parent=hub, ring=True)
    if rung:
        kit.lathe(name + ' emitter', [(-r * 0.55, thick * 0.3), (0, thick * 0.34), (length * 0.18, thick * 0.2), (length * 0.24, thick * 0.05)], p.lamp, segments=16, parent=hub)
    return hub


def aerial(at, height, p, parent, thick=0.03, lean=0.05, discs=3, tip=True):
    """A whip aerial on a stack of insulators, with a small light on top."""
    x, y, z = at
    kit.lathe('Aerial foot', [(0, thick * 3)] + [q for i in range(discs) for q in ((thick * (1 + i * 2.6), thick * 1.6), (thick * (1.6 + i * 2.6), thick * 3.2), (thick * (2.6 + i * 2.6), thick * 3.0), (thick * (3.2 + i * 2.6), thick * 1.4))], p.grey, at=at, axis='Z', segments=12, parent=parent)
    hose('Aerial', [(x, y, z), (x - height * lean * 0.3, y, z + height * 0.5), (x - height * lean, y, z + height)], thick * 0.5, p.dark, parent=parent)
    if tip:
        kit.blob('Aerial tip', (thick * 3, thick * 3, thick * 4), (x - height * lean, y, z + height), p.glow, lumps=0, detail=1, parent=parent)


def louvres(at, size, count, p, parent, rot=(0, 0, 0), tilt=35):
    """A framed vent with slats, lying flat with its slats across X before it is turned."""
    hub = mount('Louvres', at, rot, parent)
    long, wide = size
    box('Vent well', (long, wide, 0.03), (0, 0, 0.0), p.dark, bevel=0, parent=hub)
    for s in (-1, 1):
        box('Vent frame', (long + 0.06, 0.05, 0.08), (0, s * wide / 2, 0.02), p.grey, bevel=0.012, parent=hub)
        box('Vent frame', (0.05, wide, 0.08), (s * long / 2, 0, 0.02), p.grey, bevel=0.012, parent=hub)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Diagonal((long / count * 0.95, wide * 0.96, 0.014, 1)), verts=bm.verts)
    kit.stamp('Slats', bm, [Matrix.Translation((-long / 2 + long * (i + 0.5) / count, 0, 0.035)) for i in range(count)], p.black, f'slat {long:.2f} {wide:.2f} {count}', hub)
    return hub


def hatch(at, radius, p, parent, rot=(0, 0, 0)):
    """A round hatch with a rim, a hinge and a wheel to turn it."""
    hub = mount('Hatch', at, rot, parent)
    kit.lathe('Hatch rim', [(-0.03, radius * 1.16), (radius * 0.12, radius * 1.16), (radius * 0.16, radius * 1.08)], p.grey, axis='Z', segments=32, parent=hub)
    kit.lathe('Hatch lid', [(0, radius), (radius * 0.2, radius), (radius * 0.28, radius * 0.88), (radius * 0.33, radius * 0.4)], p.black, axis='Z', segments=32, parent=hub)
    kit.lathe('Hatch wheel', [(radius * 0.42, radius * 0.42), (radius * 0.42, radius * 0.5), (radius * 0.49, radius * 0.5), (radius * 0.49, radius * 0.42)], p.steel, axis='Z', segments=24, parent=hub, ring=True)
    for a in (0, 60, 120):
        box('Hatch spoke', (radius * 0.88, radius * 0.06, radius * 0.05), (0, 0, radius * 0.45), p.steel, bevel=0, rot=(0, 0, a), parent=hub)
    box('Hatch hinge', (radius * 0.3, radius * 0.7, radius * 0.24), (-radius * 1.1, 0, radius * 0.14), p.steel, bevel=0.01, parent=hub)
    return hub


def ladder(foot, head, p, parent, wide=0.42, out=(-1, 0, 0), thick=0.022):
    """Rails and rungs from foot to head. Out points away from the wall."""
    a, b = Vector(foot), Vector(head)
    side = (b - a).normalized().cross(Vector(out)).normalized() * wide / 2
    for s in (-1, 1):
        hose('Ladder rail', [a + side * s, b + side * s], thick, p.steel, parent=parent, smooth=False)
    count = max(2, round((b - a).length / 0.3))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=thick * 0.8, radius2=thick * 0.8, depth=wide)
    turn = Vector((0, 0, 1)).rotation_difference(side.normalized()).to_matrix().to_4x4()
    kit.stamp('Rungs', bm, [Matrix.Translation(a.lerp(b, (i + 0.5) / count)) @ turn for i in range(count)], p.steel, f'rung {wide}', parent)


def wires(top, feet, p, parent, thick=0.014):
    """Guy wires from one point to several, with a turnbuckle low on each."""
    top = Vector(top)
    for foot in feet:
        foot = Vector(foot)
        hose('Guy wire', [top, foot], thick, p.dark, parent=parent, smooth=False)
        spindle('Turnbuckle', foot.lerp(top, 0.06), foot.lerp(top, 0.06) + (top - foot).normalized() * 0.3, [(0, thick), (0.2, thick * 2.6), (0.8, thick * 2.6), (1, thick)], p.steel, parent, 10)


def lamp_post(at, height, p, parent, lean=(-0.4, 0)):
    x, y, z = at
    hose('Lamp pole', [(x, y, z), (x, y, z + height), (x + lean[0], y + lean[1], z + height + 0.12)], 0.045, p.dark, parent=parent, smooth=False)
    kit.lathe('Lamp hood', [(0, 0.07), (0.02, 0.17), (0.09, 0.13), (0.14, 0.05)], p.black, at=(x + lean[0], y + lean[1], z + height + 0.06), axis='Z', segments=20, parent=parent)
    kit.lathe('Lamp bulb', [(-0.03, 0.1), (0.02, 0.13)], p.lamp, at=(x + lean[0], y + lean[1], z + height + 0.05), axis='Z', segments=18, parent=parent)


def vault(name, start, end, radius, wall, material, parent, thick=0.0, flat=1.0, bevel=0.0, around=26):
    """A round-roofed hall from start to end along its floor line: walls of this height, then an arch.

    Thick leaves it hollow and open at both ends. Flat below 1 lowers the arch.
    """
    a, b = Vector(start), Vector(end)
    side = Vector((0, 0, 1)).cross((b - a).normalized())

    def line(r):
        pts = [(r, 0.0)] if wall else []
        pts += [(r * math.cos(math.pi * i / around), wall + r * flat * math.sin(math.pi * i / around)) for i in range(around + 1)]
        return pts + ([(-r, 0.0)] if wall else [])

    outline = line(radius) + (line(radius - thick)[::-1] if thick else [])
    return _skin(name, [[q + side * u + Vector((0, 0, v)) for u, v in outline] for q in (a, b)], material, parent, bevel)


def finned(name, a, b, radius, p, parent, pipe=None, fins=None, spacing=0.14, reach=1.9):
    """A pipe wearing a row of cooling fins."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    rod(name, a, b, radius, pipe or p.steel, parent, 20)
    count = max(2, round((b - a).length * 0.86 / spacing))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=radius * reach, radius2=radius * reach, depth=spacing * 0.22)
    turn = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    kit.stamp(name + ' fins', bm, [Matrix.Translation(a.lerp(b, 0.07 + 0.86 * i / (count - 1))) @ turn for i in range(count)], fins or p.grey, f'fin {radius:.3f} {reach} {spacing}', parent)


def valve(at, radius, p, parent, axis='Z', wheel=None):
    """A hand wheel on a stubby stem."""
    hub = mount('Valve', at, {'Z': (0, 0, 0), 'X': (0, 90, 0), '-X': (0, -90, 0), 'Y': (-90, 0, 0)}[axis], parent)
    kit.lathe('Valve stem', [(-radius * 0.4, radius * 0.3), (0, radius * 0.24), (0.02, radius * 0.1), (radius * 0.8, radius * 0.1)], p.steel, axis='Z', segments=14, parent=hub)
    kit.lathe('Valve wheel', [(radius * 0.66, radius * 0.86), (radius * 0.66, radius), (radius * 0.8, radius), (radius * 0.8, radius * 0.86)], wheel or p.team, axis='Z', segments=24, parent=hub, ring=True)
    for a in (0, 60, 120):
        box('Valve spoke', (radius * 1.8, radius * 0.12, radius * 0.1), (0, 0, radius * 0.73), p.steel, bevel=0, rot=(0, 0, a), parent=hub)


# ---------------------------------------------------------------- crystal and snow


def crystals(name, low, high, count, p, parent, size=(0.25, 0.6), seed=1, heap=0.4, top=None):
    """A heap of pale brine crystals over a rectangle, piled higher in the middle."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.2, radius2=0.17, depth=0.8, matrix=Matrix.Translation((0, 0, 0.4)))
    top_ring = [v for v in bm.verts if v.co.z > 0.7]
    bm.verts.ensure_lookup_table()
    tip = bm.verts.new((0.03, 0.02, 1.0))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v in top_ring for v in f.verts)], context='FACES_ONLY')
    top_ring.sort(key=lambda v: math.atan2(v.co.y, v.co.x))
    for a, b in zip(top_ring, top_ring[1:] + top_ring[:1]):
        bm.faces.new((a, b, tip))
    places = []
    for _ in range(count):
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        at = Vector(((low[0] + high[0]) / 2 + u * (high[0] - low[0]) / 2, (low[1] + high[1]) / 2 + v * (high[1] - low[1]) / 2, low[2] + heap * max(0, 1 - 0.7 * (u * u + v * v)) - 0.12))
        k = rng.uniform(*size)
        places.append(Matrix.Translation(at) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(rng.uniform(0.1, 1.15), 4, 'X') @ Matrix.Diagonal((k * rng.uniform(0.7, 1.2), k * rng.uniform(0.7, 1.2), k, 1)))
    return kit.stamp(name, bm, places, p.crystal, f'crystal {name}', parent)


def snow(name, surface, p, parent, across=48, along=14, thick=0.14, cover=0.55, seed=0, rough=1.0, wrap=False, fade=(0.0, 0.0), material=None, sink=0.05):
    """Settled snow with a ragged edge, lying on a surface.

    `surface(u, v)` gives a point and the way up at it for u and v from 0 to 1. Cover is how much of
    it lies under snow. Fade thins it towards v = 0 and v = 1. Wrap joins u = 1 to u = 0. Its edges dive
    `sink` below the surface, which should be more than the height of any ribs.
    """
    count = across if wrap else across + 1
    grid = []
    for j in range(along + 1):
        v = j / along
        line = []
        for i in range(count):
            point, up = surface(i / across, v)
            point, up = Vector(point), Vector(up).normalized()
            n = 0.5 + 0.5 * noise.fractal(point * (0.45 / rough) + Vector((seed * 5.1, seed * 2.7, 0)), 0.8, 2.0, 4)
            lift = n + cover - 1.0
            for edge, reach in ((v, fade[0]), (1 - v, fade[1])):
                if reach:
                    lift -= max(0.0, 1 - edge / reach) * 0.9
            if not wrap:
                lift -= max(0.0, 1 - min(i, across - i) / (across * 0.08)) * 0.5
            k = max(0.0, min(1.0, lift / 0.32))
            k = 0.0 if not wrap and i in (0, across) else k * k * (3 - 2 * k)
            line.append((point + up * (thick * k * (0.75 + 0.5 * n) - sink * (1 - k) ** 3), k))
        grid.append(line)
    bm = bmesh.new()
    verts = [[bm.verts.new(q) for q, _ in line] for line in grid]
    for j in range(along):
        for i in range(across):
            a = (i + 1) % count if wrap else i + 1
            if max(grid[j][i][1], grid[j][a][1], grid[j + 1][a][1], grid[j + 1][i][1]) > 0:
                bm.faces.new((verts[j][i], verts[j][a], verts[j + 1][a], verts[j + 1][i]))
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
    if not bm.faces:
        bm.free()
        return None
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    return kit._object(name, bm, material or p.snow, parent)


def on_dome(at, radius, rise, edge=1.0):
    """A shallow round roof: v runs from the middle to the edge. Use wrap=True."""
    def surface(u, v):
        a, r = u * math.tau, radius * edge * max(v, 0.01)
        c, s = math.cos(a), math.sin(a)
        z = rise * (1 - (r / radius) ** 2)
        slope = 2 * rise * r / radius ** 2
        return (at[0] + r * c, at[1] + r * s, at[2] + z), (slope * c, slope * s, 1)
    return surface


def on_arch(start, end, radius, spread=70, flat=1.0):
    """A half-round roof lying from start to end, both on its axis. Spread is degrees each side of the top."""
    a, b = Vector(start), Vector(end)
    side = Vector((0, 0, 1)).cross((b - a).normalized())

    def surface(u, v):
        t = math.radians(spread * (2 * v - 1))
        up = side * math.sin(t) + Vector((0, 0, math.cos(t)))
        return a.lerp(b, u) + side * math.sin(t) * radius + Vector((0, 0, math.cos(t) * radius * flat)), up
    return surface


def on_flat(low, high, turn=0):
    """A flat rectangle between opposite corners, at the first one's height rising to the second's."""
    def surface(u, v):
        return (low[0] + (high[0] - low[0]) * u, low[1] + (high[1] - low[1]) * v, low[2] + (high[2] - low[2]) * u), (0, 0, 1)
    return surface


def heap(at, size, p, parent, seed=1, rot=0):
    """A drift or shovelled heap of snow, low and ragged at the edge."""
    x, y, z = at
    turn = math.radians(rot)
    bm = bmesh.new()
    rings, around = (9, 30) if max(size[:2]) > 1.6 else (6, 20)
    grid = []
    for j in range(rings + 1):
        line = []
        for i in range(around):
            a = math.tau * i / around
            reach = 1 + 0.2 * noise.fractal(Vector((math.cos(a) * 1.1 + seed * 3.7, math.sin(a) * 1.1, seed)), 0.9, 2.0, 2)
            r = j / rings
            q = Vector((math.cos(a) * r * reach * size[0] / 2, math.sin(a) * r * reach * size[1] / 2, 0))
            q.rotate(Matrix.Rotation(turn, 3, 'Z'))
            n = noise.fractal(q * 1.1 + Vector((seed * 2.1, 0, 0)), 0.9, 2.0, 3)
            up = size[2] * (0.5 + 0.5 * math.cos(math.pi * r)) ** 0.75 * (1 + 0.45 * n)
            line.append(bm.verts.new((x + q.x, y + q.y, z - 0.04 + up)))
        grid.append(line)
    for near, far in zip(grid, grid[1:]):
        for i in range(around):
            j = (i + 1) % around
            bm.faces.new((near[i], near[j], far[j], far[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    return kit._object('Snow heap', bm, p.snow, parent)


def icicles(points, p, parent, size=(0.15, 0.5), seed=2, thick=0.03):
    """Ice hanging from a row of points."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.1, radius2=1.0, depth=1, matrix=Matrix.Translation((0, 0, -0.5)))
    places = []
    for q in points:
        k = rng.uniform(*size)
        places.append(Matrix.Translation(q) @ Matrix.Diagonal((thick * rng.uniform(0.7, 1.4), thick * rng.uniform(0.7, 1.4), k, 1)))
    return kit.stamp('Icicles', bm, places, p.crystal, 'icicle', parent)


def ring_points(at, radius, count, z=0.0, start=0.0):
    return [(at[0] + radius * math.cos(math.tau * (i + start) / count), at[1] + radius * math.sin(math.tau * (i + start) / count), at[2] + z) for i in range(count)]


# ---------------------------------------------------------------- soldiers' clothes


def cloths():
    """Parka cloth, fur, skin, leather and cloth in the owner's colour."""
    cloth = rime(kit.natural('Parka cloth', '4b5563', '353e4a', scale=7, rough=0.92, bump=0.4, depth=0.01, dust='b4b8bd', dust_amount=0.4), 0.2, 6.0, 0.03)
    fur = kit.natural('Fur', 'f6f0e4', 'd2c8b8', scale=16, rough=0.95, bump=0.9, depth=0.02, dust_amount=0.1)
    skin = kit.natural('Skin', '9a705a', '7c5546', scale=5, rough=0.55, bump=0.1)
    leather = kit.natural('Leather', '22242a', '15171b', scale=8, rough=0.6, bump=0.4, depth=0.008, dust='b4b8bd', dust_amount=0.3)
    team = kit.natural('Team cloth', '5a22b4', '43198a', scale=8, rough=0.9, bump=0.4, depth=0.01, dust_amount=0.1, team=True)
    return cloth, fur, skin, leather, team


def tufts(name, ring, long, wide, material, parent, rows=4, seed=1):
    """Fur: little cones standing out from a ring of (point, way out) pairs."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=3, radius1=1.15, radius2=0, depth=1, matrix=Matrix.Translation((0, 0, 0.4)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    places = []
    for at, out in ring:
        for _ in range(rows):
            d = (Vector(out).normalized() + Vector([rng.uniform(-0.6, 0.6) for _ in range(3)])).normalized()
            k = long * rng.uniform(0.7, 1.3)
            places.append(Matrix.Translation(Vector(at)) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4() @ Matrix.Diagonal((wide, wide, k, 1)))
    return kit.stamp(name, bm, places, material, name, parent)


def trim(name, radius, flat, at, thick, fur, parent, sides=18):
    """The solid roll of fur that the tufts grow from, lying level round a hem."""
    kit.tube(name, [(at[0] + radius * flat * math.cos(a), at[1] + radius * math.sin(a), at[2], thick) for a in [math.tau * i / sides for i in range(sides + 1)]], fur, around=6, steps=1, lumps=0.25, parent=parent)


def parka(f, cloth, fur, team, p, bulk=1.0, long=0.36):
    """A quilted coat with a skirt split for walking, a furred hood, goggles and a breathing mask."""
    body = f.body
    kit.tube('Coat', [(0.0, 0, 0.9, 0.215 * bulk), (0.0, 0, 1.0, 0.2 * bulk), (0.01, 0, 1.16, 0.195 * bulk), (0.015, 0, 1.34, 0.222 * bulk), (0.0, 0, 1.46, 0.185 * bulk), (-0.01, 0, 1.54, 0.1)], cloth, around=32, flat=0.76, lumps=0.05, parent=body)
    for z, r in ((0.94, 0.215), (1.1, 0.207), (1.2, 0.209), (1.3, 0.226)):
        kit.tube('Quilting', [(0.01, 0, z - 0.007, r * bulk), (0.01, 0, z + 0.007, r * bulk)], p.dark, around=32, steps=1, flat=0.77, parent=body)
    box('Storm flap', (0.02, 0.085, 0.4), (0.176 * bulk, 0.015, 1.18), team, bevel=0.008, rot=(0, 3, 0), parent=body)
    for z in (1.05, 1.15, 1.25, 1.34):
        box('Toggle', (0.016, 0.055, 0.014), (0.19 * bulk, 0.015, z), p.steel, bevel=0.004, parent=body)
    for i, side in enumerate((-1, 1)):
        box('Chest pocket', (0.04, 0.1, 0.11), (0.155 * bulk, side * 0.105 * bulk, 1.26), cloth, bevel=0.014, rot=(0, 2, side * 18), parent=body)
        kit.tube('Coat skirt', [(0.0, 0, 0.03, 0.128 * bulk), (0.0, side * 0.012, -0.16, 0.14 * bulk), (0.0, side * 0.018, -long, 0.146 * bulk)], cloth, around=22, lumps=0.05, parent=f.thighs[i])
        hem = [((0.143 * bulk * math.cos(a), side * 0.018 + 0.143 * bulk * math.sin(a), -long + dz), (math.cos(a), math.sin(a), -0.7)) for dz in (0.015, -0.015) for a in [math.tau * k / 26 for k in range(26)]]
        trim('Hem roll', 0.14 * bulk, 1, (0, side * 0.018, -long), 0.022, fur, f.thighs[i])
        tufts('Hem', hem, 0.028, 0.008, fur, f.thighs[i], rows=5, seed=i)
        box('Thigh pocket', (0.13, 0.03, 0.13), (0.01, side * 0.142 * bulk, -0.18), cloth, bevel=0.012, parent=f.thighs[i])
        cuff = [((0.076 * bulk * math.cos(a) - 0.012, 0.076 * bulk * math.sin(a), -0.2 + dz), (math.cos(a), math.sin(a), -0.5)) for dz in (0.012, -0.012) for a in [math.tau * k / 18 for k in range(18)]]
        trim('Cuff roll', 0.072 * bulk, 1, (-0.012, 0, -0.2), 0.02, fur, f.shins[i], 14)
        tufts('Cuff', cuff, 0.024, 0.008, fur, f.shins[i], rows=5, seed=i + 4)
        box('Crampon frame', (0.25, 0.1, 0.018), (0.045, 0, -0.459), p.dark, bevel=0.006, parent=f.shins[i])
        box('Boot strap', (0.045, 0.116, 0.09), (0.05, 0, -0.42), p.dark, bevel=0.01, parent=f.shins[i])
    # The hood stands proud of the head, open at the front with a ruff round the face.
    kit.tube('Hood', [(-0.035, 0, 1.5, 0.15), (-0.045, 0, 1.6, 0.162), (-0.04, 0, 1.74, 0.158), (-0.03, 0, 1.83, 0.11), (-0.02, 0, 1.86, 0.03)], cloth, around=30, flat=0.95, lumps=0.05, parent=body)
    angles = [math.tau * i / 40 for i in range(40)]
    kit.tube('Ruff core', [(0.09 - 0.02 * math.sin(a), 0.122 * math.cos(a), 1.69 + 0.15 * math.sin(a), 0.03) for a in angles[::4] + [math.tau]], fur, around=10, steps=3, parent=body)
    tufts('Ruff', [((0.09 - 0.02 * math.sin(a), 0.124 * math.cos(a), 1.69 + 0.152 * math.sin(a)), (0.75, math.cos(a), math.sin(a))) for a in angles], 0.05, 0.0095, fur, body, rows=11)
    # Goggles with one thin light, and a mask with a filter each side.
    box('Goggle frame', (0.05, 0.17, 0.075), (0.118, 0, 1.718), p.steel, bevel=0.02, parent=body)
    box('Goggle glass', (0.03, 0.145, 0.052), (0.133, 0, 1.718), p.glass, bevel=0.013, parent=body)
    box('Goggle light', (0.006, 0.1, 0.008), (0.148, 0, 1.722), p.glow, bevel=0, parent=body)
    kit.blob('Mask', (0.12, 0.155, 0.12), (0.085, 0, 1.625), p.dark, lumps=0.05, detail=3, parent=body)
    kit.lathe('Mask valve', [(0, 0.028), (0.03, 0.028), (0.035, 0.018)], p.steel, at=(0.128, 0, 1.625), segments=18, parent=body)
    for side in (-1, 1):
        o = kit.lathe('Filter', [(0, 0.024), (0.045, 0.024), (0.05, 0.016)], p.grey, at=(0.1, side * 0.045, 1.6), segments=16, parent=body)
        o.rotation_euler.z = side * 0.7


def mantle(body, team, fur, wide=0.29):
    """A short cape over the shoulders, in the owner's colour, with a furred edge."""
    kit.tube('Mantle', [(-0.02, 0, 1.36, wide * 1.04), (-0.02, 0, 1.45, wide), (-0.02, 0, 1.52, wide * 0.8), (-0.025, 0, 1.57, 0.16), (-0.03, 0, 1.6, 0.13)], team, around=36, flat=0.72, lumps=0.06, parent=body)
    r = wide * 1.03
    tufts('Mantle edge', [((-0.02 + r * 0.72 * math.cos(a), r * math.sin(a), 1.365), (math.cos(a), math.sin(a), -0.8)) for a in [math.tau * i / 54 for i in range(54)]], 0.027, 0.008, fur, body, rows=6, seed=9)
    trim('Mantle roll', r * 0.985, 0.72, (-0.02, 0, 1.368), 0.02, fur, body, 26)
