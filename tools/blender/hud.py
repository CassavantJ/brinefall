"""Models the consoles that hold the interface, in the materials of each faction, and renders them seen straight on.

    blender -b --factory-startup -P tools/blender/hud.py -- kharsa M:/full/path/art-out/ui [map build ...]

Positions are the interface's own (1080 to the screen's height), from the piece's top left corner with y downwards.
Each picture shows its piece with a margin of 24, at two pixels to the unit. BrineHud's consoles use the same numbers.
The pieces stand upright in the scene, so that rain, dust, moss and snow lie where they would.
"""
import importlib
import math
import pathlib
import random
import sys

import bpy
from mathutils import Vector

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here / 'units'), str(here.parent / 'ui')]
import kit
from font import area, offset

U = 1 / 45  # Metres to a unit.
LIFT = 14.0  # High enough to stay out of the dust that lies near the ground.
MARGIN = 24

# Outline, opening, armour plates, light strips, and the edge that snow and moss can lie on.
PIECES = {
    'map': dict(
        canvas=(512, 512),
        outer=[(-14, 330), (-14, 16), (146, 16), (162, 32), (240, 32), (274, 66), (322, 106), (322, 330)],
        hole=[(22, 294), (22, 46), (244, 46), (270, 72), (270, 294)],
        plates=[[(-14, 21), (140, 21), (152, 33), (152, 39), (-14, 39)], [(-14, 301), (120, 301), (110, 330), (-14, 330)], [(246, 40), (268, 62), (276, 76), (276, 66), (252, 40)]],
        lights=[((168, 39.5), (232, 39.5))],
        sockets=[(279, 113 + i * 45, 35, 35) for i in range(4)],
        ledges=[((0, 16), (146, 16)), ((162, 32), (240, 32)), ((276, 68), (320, 104))],
    ),
    'build': dict(
        canvas=(512, 512),
        outer=[(4, 354), (4, 74), (42, 36), (244, 36), (262, 18), (470, 18), (470, 354)],
        hole=[(22, 320), (22, 80), (50, 52), (434, 52), (434, 320)],
        plates=[[(270, 24), (470, 24), (470, 45), (256, 45), (256, 38)], [(9, 200), (17, 192), (17, 120), (9, 112)], [(300, 327), (470, 327), (470, 354), (290, 354)]],
        lights=[((60, 44.5), (236, 44.5))],
        sockets=[],
        ledges=[((44, 36), (244, 36)), ((262, 18), (452, 18))],
    ),
    'select': dict(
        canvas=(1024, 256),
        outer=[(-4, 190), (-4, 62), (42, 16), (236, 16), (250, 25), (410, 25), (424, 16), (618, 16), (664, 62), (664, 190)],
        hole=[(22, 162), (22, 64), (52, 34), (608, 34), (638, 64), (638, 162)],
        plates=[[(48, 20), (228, 20), (236, 29), (39, 29)], [(612, 20), (432, 20), (424, 29), (621, 29)], [(230, 168), (430, 168), (440, 190), (220, 190)]],
        lights=[((262, 30), (398, 30))],
        sockets=[],
        ledges=[((44, 16), (236, 16)), ((250, 25), (410, 25)), ((424, 16), (616, 16))],
    ),
    'tide': dict(
        canvas=(512, 128),
        outer=[(-6, -14), (-6, 44), (46, 96), (190, 96), (200, 102), (260, 102), (270, 96), (414, 96), (466, 44), (466, -14)],
        hole=[(16, 6), (16, 36), (60, 80), (400, 80), (444, 36), (444, 6)],
        plates=[[(52, 86), (180, 86), (188, 91), (56, 91)], [(408, 86), (280, 86), (272, 91), (404, 91)]],
        lights=[((205, 91), (255, 91))],
        sockets=[],
        ledges=[],
    ),
    'money': dict(
        canvas=(512, 128),
        outer=[(-4, -14), (-4, 50), (40, 94), (200, 94), (210, 100), (450, 100), (450, -14)],
        hole=[(16, 6), (16, 42), (48, 76), (418, 76), (418, 6)],
        plates=[[(222, 82), (450, 82), (450, 95), (216, 95)]],
        lights=[((56, 85), (190, 85))],
        sockets=[],
        ledges=[],
    ),
}


def world(x, y, out=0.0):
    """Out is the height off the backing, towards the eye."""
    return Vector((x * U, -out * U, LIFT - y * U))


def grown(loop, by):
    """An outline moved outwards by some units."""
    a, b = offset(loop, True, abs(by))
    big, small = (a, b) if abs(area(a)) > abs(area(b)) else (b, a)
    return big if by > 0 else small


def slab(name, loops, low, high, material, bevel, parent):
    """A flat plate with holes, its edges rounded over."""
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '2D'
    curve.fill_mode = 'BOTH'
    curve.bevel_depth, curve.offset, curve.bevel_resolution = bevel * U, -bevel * U, 3
    curve.extrude = max(0.0001, (high - low) / 2 * U - bevel * U)
    for loop in loops:
        spline = curve.splines.new('POLY')
        spline.points.add(len(loop) - 1)
        spline.use_cyclic_u = True
        for p, (x, y) in zip(spline.points, loop):
            p.co = (x * U, -y * U, 0, 1)
    curve.materials.append(material)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(90), 0, 0)
    obj.location = (0, -(low + high) / 2 * U, LIFT)
    obj.parent = parent
    return obj


def along(loop, step, closed=True):
    """Evenly spaced points round an outline."""
    out = []
    pairs = list(zip(loop, loop[1:] + loop[:1])) if closed else list(zip(loop, loop[1:]))
    for (x0, y0), (x1, y1) in pairs:
        long = math.hypot(x1 - x0, y1 - y0)
        count = max(1, round(long / step))
        out += [(x0 + (x1 - x0) * (i + 0.5) / count, y0 + (y1 - y0) * (i + 0.5) / count) for i in range(count)]
    return out


def inside(p, loop):
    hit = False
    for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def frame(piece, skin, parent):
    """What every faction's console shares: backing, rims, plates, sockets, lights and rivets."""
    outer, hole = piece['outer'], piece['hole']
    slab('Backing', [outer, hole], 0, 7, skin['base'], 1.2, parent)
    slab('Rim', [outer, grown(outer, -4.5)], 3, skin.get('rim_high', 10.5), skin['rim'], 1.4, parent)
    slab('Lip', [grown(hole, 5.0), hole], 3, 11.5, skin['lip'], 1.5, parent)
    slab('Inner lip', [grown(hole, 1.6), grown(hole, -0.9)], 0, 8.5, skin['dark'], 0.5, parent)
    for loop in piece['plates']:
        slab('Plate', [loop], 5, 11, skin['plate'], 1.5, parent)
    for x, y, w, h in piece['sockets']:
        cut = 7
        shape = [(x + cut, y), (x + w, y), (x + w, y + h - cut), (x + w - cut, y + h), (x, y + h), (x, y + cut)]
        slab('Socket rim', [grown(shape, 3.0), shape], 4, 11, skin['lip'], 1.2, parent)
        slab('Socket floor', [shape], 0, 7.6, skin['dark'], 0.2, parent)
    for (x0, y0), (x1, y1) in piece['lights']:
        slab('Light bed', [[(x0 - 4, y0 - 3), (x1 + 4, y1 - 3), (x1 + 4, y1 + 3), (x0 - 4, y0 + 3)]], 4, 8.6, skin['dark'], 0.8, parent)
        slab('Light', [[(x0, y0 - 1.1), (x1, y1 - 1.1), (x1, y1 + 1.1), (x0, y0 + 1.1)]], 5, 9.6, skin['light'], 0.6, parent)
    if skin.get('rivet'):
        ring = grown(outer, -skin.get('rivet_in', 9.5))
        far = grown(hole, 7.5)
        spots = [p for p in along(ring, skin['rivet_gap']) if not inside(p, far) and not any(inside(p, grown(q, 1.5)) for q in piece['plates'])]
        spots = [p for p in spots if not any(x - 6 < p[0] < x + w + 6 and y - 6 < p[1] < y + h + 6 for x, y, w, h in piece['sockets'])]
        if spots:
            kit.bolts('Rivets', [world(x, y, 7.4) for x, y in spots], skin['rivet'], radius=1.9 * U, height=1.8 * U, normal=(0, -1, 0), parent=parent)
        ends = [q for loop in piece['plates'] for q in grown(loop, -4.2) if -2 < q[1] < 340]
        kit.bolts('Plate rivets', [world(x, y, 11.4) for x, y in ends], skin['rivet'], radius=1.35 * U, height=1.4 * U, normal=(0, -1, 0), parent=parent)


def meridian(piece, name, parent):
    p = importlib.import_module('meridian').paints(dust=0.25)
    navy = kit.painted('Hull', '1d3038', bare='6f7f84', rough=0.32, wear=0.2, dust_amount=0.05)
    frame(piece, dict(base=navy, rim=p.shell, lip=p.brass, dark=p.dark, plate=p.team, light=p.beacon, rivet=p.brass, rivet_gap=44), parent)
    # Brass handrails along the top, like a ship's bridge.
    for (x0, y0), (x1, y1) in piece['ledges']:
        if abs(y1 - y0) > 1 or x1 - x0 < 60:
            continue
        kit.pipe('Handrail', [world(x0 + 10, y0 + 9.4, 12.5), world(x1 - 10, y1 + 9.4, 12.5)], 1.15 * U, p.brass, parent, smooth=False)
        kit.bolts('Posts', [world(x0 + 10 + (x1 - x0 - 20) * i / 4, y0 + 9.4, 11.6) for i in range(5)], p.brass, radius=2.1 * U, height=3.2 * U, normal=(0, -1, 0), parent=parent)


def kharsa(piece, name, parent):
    k = importlib.import_module('kharsa')
    p = k.paints()
    iron = kit.painted('Console iron', '35302c', bare='6f675f', rough=0.55, wear=0.5, dust_amount=0.08, metal_paint=0.35)
    frame(piece, dict(base=iron, rim=p.rust, lip=p.steel, dark=p.soot, plate=p.team, light=p.ember, rivet=p.steel, rivet_gap=17, rim_high=11.5), parent)
    # A hot pipe along the top.
    for (x0, y0), (x1, y1) in piece['ledges']:
        if abs(y1 - y0) > 1 or x1 - x0 < 60:
            continue
        at = lambda x, y: tuple(world(x, y, 9.5))
        k.main('Pipe', [at(x0 + 6, y0 + 0.8), at((x0 + x1) / 2, y0 + 0.8), at(x1 - 7, y1 + 0.8)], 2.9 * U, p.brass, p.burnt, parent, smooth=False, collars=(0, 1, 2))


def orchard(piece, name, parent):
    o = importlib.import_module('orchard')
    p = o.paints(size=0.55)
    rng = random.Random(len(name) * 7)
    outer, hole = piece['outer'], piece['hole']
    slab('Backing', [outer, hole], 0, 6, p.husk, 1.5, parent)
    slab('Inner lip', [grown(hole, 3.4), grown(hole, -0.9)], 0, 8, p.bark, 1.0, parent)
    for loop in piece['plates']:
        slab('Plate', [loop], 4, 9.5, p.shell, 2.4, parent)

    def vine(label, loop, radius, material, wander, seed, out, lumps=0.22, flutes=0):
        path = []
        for i, (x, y) in enumerate(along(loop, 26)):
            path.append((*world(x + rng.uniform(-wander, wander), y + rng.uniform(-wander, wander), out + rng.uniform(-1, 1)), radius * U * rng.uniform(0.8, 1.2)))
        o.limb(label, path + path[:1], material, around=14, steps=5, lumps=lumps, seed=seed, flutes=flutes, groove=0.16, twist=0.5, parent=parent)

    vine('Bough', grown(outer, -3.5), 4.6, p.bark, 1.6, 3, 5.5, flutes=5)
    vine('Bough 2', grown(outer, -5.5), 2.6, p.wood, 3.0, 8, 9)
    vine('Vine', grown(hole, 3.2), 2.0, p.vine, 0.9, 5, 9)
    for (x0, y0), (x1, y1) in piece['lights']:
        count = max(3, round((x1 - x0) / 15))
        for i in range(count):
            x = x0 + (x1 - x0) * i / (count - 1)
            kit.blob('Bead', (4.6 * U,) * 3, world(x, y0, 8.5), p.lamp, lumps=0.1, seed=i, detail=2, parent=parent)
            o.hoop('Bead cup', world(x, y0, 7.6), (0, -1, 0), 2.7 * U, 0.9 * U, p.bark, count=12, parent=parent)
    for x, y, w, h in piece['sockets']:
        shape = [(x + 6, y), (x + w - 6, y), (x + w, y + 6), (x + w, y + h - 6), (x + w - 6, y + h), (x + 6, y + h), (x, y + h - 6), (x, y + 6)]
        slab('Socket floor', [shape], 0, 6.6, p.bare, 0.4, parent)
        vine('Socket', grown(shape, 1.4), 1.9, p.wood, 0.4, x + y, 8)
    # Moss and leaves on the ledges, thorns along the outside.
    moss, leaves, places = [], [], []
    for (x0, y0), (x1, y1) in piece['ledges']:
        count = round(math.hypot(x1 - x0, y1 - y0) / 11)
        for i in range(count):
            t = (i + rng.random()) / count
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if rng.random() < 0.7:
                moss.append(o.stand(world(x, y + 1.5, rng.uniform(4, 9)), (0, -0.4, 1), rng.uniform(0, 6), rng.uniform(5, 11) * U))
            if rng.random() < 0.5:
                leaves.append(o.lie(world(x, y + 2, rng.uniform(7, 11)), (rng.uniform(-1, 1), -0.7, rng.uniform(-0.6, 0.5)), (0, -1, 0.4), rng.uniform(10, 17) * U))
    if moss:
        o.stamp('Moss', o.tuft(2), moss, p.moss, parent)
        o.stamp('Leaves', o.leaf(0.5, 0.3, 0.3), leaves, p.leaf, parent)
    for x, y in along(grown(outer, -7), 47):
        if not inside((x, y), grown(hole, 6)):
            places.append(o.stand(world(x, y, 8), (rng.uniform(-0.7, 0.7), -1, rng.uniform(-0.3, 0.7)), rng.uniform(0, 6), rng.uniform(6, 9) * U))
    o.thorns('Thorns', places, p.thorn, parent)


def boreal(piece, name, parent):
    b = importlib.import_module('boreal')
    p = b.paints(frost=0.12)
    frame(piece, dict(base=p.plain, rim=p.grey, lip=p.steel, dark=p.dark, plate=p.team, light=p.glow, rivet=p.steel, rivet_gap=36), parent)
    rng = random.Random(4 + len(name))
    for (x0, y0), (x1, y1) in piece['ledges']:
        long = math.hypot(x1 - x0, y1 - y0)
        tilt = math.degrees(math.atan2(y1 - y0, x1 - x0))
        t = 0.0
        while t < 1:
            wide = rng.uniform(16, 44)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if rng.random() < 0.8:
                kit.blob('Snow', (wide * 1.5 * U, 15 * U, rng.uniform(5, 9) * U), world(x, y + 0.6, 5), p.snow, lumps=0.22, seed=rng.random() * 50, rot=(0, tilt, 0), parent=parent)
            t += wide / long
        spots = [world(x0 + (x1 - x0) * i / 30, y0 + (y1 - y0) * i / 30 + 4, 10.8) for i in range(31) if rng.random() < 0.5]
        if spots:
            b.icicles(spots, p, parent, size=(4 * U, 13 * U), seed=int(x0), thick=1.1 * U)


def light(name, energy, colour, soft, way):
    lamp = bpy.data.lights.new(name, 'SUN')
    lamp.energy, lamp.color, lamp.angle = energy, colour, soft
    obj = bpy.data.objects.new(name, lamp)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = Vector(way).to_track_quat('Z', 'Y').to_euler()


def render(path, canvas):
    scene = bpy.context.scene
    wide, high = canvas
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(canvas) * U
    middle = world(wide / 2 - MARGIN, high / 2 - MARGIN)
    cam.location = middle + Vector((0, -20, 0))
    cam.rotation_euler = (math.radians(90), 0, 0)
    sky = bpy.data.worlds.new('Sky')
    scene.world = sky
    sky.use_nodes = True
    back = next(n for n in sky.node_tree.nodes if n.type == 'BACKGROUND')
    back.inputs[0].default_value = (0.42, 0.56, 0.72, 1)
    back.inputs[1].default_value = 0.42
    light('Key', 4.2, (1.0, 0.92, 0.8), 0.06, (-0.55, -0.62, 0.85))
    light('Fill', 0.7, (0.6, 0.8, 1.0), 0.6, (0.9, -0.8, -0.1))
    kit.use_gpu()
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.resolution_x, scene.render.resolution_y = wide * 2, high * 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    side, folder, *wanted = sys.argv[sys.argv.index('--') + 1:]
    for label in wanted or PIECES:
        kit.reset()
        kit._groups.clear()
        hull = kit.part('Hull')
        {'meridian': meridian, 'kharsa': kharsa, 'orchard': orchard, 'boreal': boreal}[side](PIECES[label], label, hull)
        kit.finish([hull])
        render(pathlib.Path(folder) / f'raw/F_{side.title()}_{label.title()}.png', PIECES[label]['canvas'])
        print('CONSOLE', side, label)
