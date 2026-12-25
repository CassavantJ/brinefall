"""Renders the game's name as salt-crusted steel with a tide line across it, and each faction's emblem as a cast badge.

    blender -b --factory-startup -P tools/blender/logo.py -- M:/full/path/art-out/ui [logo Meridian Kharsa Orchard Boreal]
"""
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here / 'units')]
import kit

root = here.parents[1]


def tidal_steel():
    """Bare steel above, stained dark and wet below a wandering line, with a crust of salt where the water stopped."""
    mat = bpy.data.materials.new('Tidal steel')
    g = kit.Graph(mat)
    where = g.tree.nodes.new('ShaderNodeSeparateXYZ')
    g.set(where.inputs[0], g.tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    broad, fine, grain = g.noise(1.1, 6), g.noise(9, 10, 0.72), g.noise(60, 4)
    brushed = g.noise(26, 5, 0.6, (0.06, 1, 1))
    raw = lambda op, a, b: _raw(g, op, a, b)
    level = raw('ADD', where.outputs['Z'], raw('ADD', raw('MULTIPLY', raw('SUBTRACT', broad, 0.5), 0.34), raw('MULTIPLY', raw('SUBTRACT', fine, 0.5), 0.16)))
    wet = g.math('SUBTRACT', 1.0, g.ramp(level, 0.27, 0.31))
    crust = g.math('MULTIPLY', g.ramp(level, 0.24, 0.32), g.math('SUBTRACT', 1.0, g.ramp(level, 0.33, 0.56)))
    salt = g.math('MULTIPLY', crust, g.ramp(g.math('ADD', g.math('MULTIPLY', fine, 0.8), g.math('MULTIPLY', grain, 0.3)), 0.44, 0.58))
    edge = g.ramp(g.math('ADD', g.math('MULTIPLY', g.edges(0.02), 5), g.math('MULTIPLY', fine, 0.5)), 0.44, 0.52)
    colour = g.mix(g.ramp(brushed, 0.3, 0.7), kit.rgb('e2ecec'), kit.rgb('b4c2c5'))
    colour = g.mix(g.math('MULTIPLY', g.ramp(broad, 0.45, 0.7), 0.5), colour, kit.rgb('8f9997'))
    colour = g.mix(wet, colour, g.mix(g.ramp(fine, 0.4, 0.65), kit.rgb('0c6f80'), kit.rgb('1893a0')))
    colour = g.mix(g.math('MULTIPLY', edge, 0.65), colour, kit.rgb('e8eeee'))
    colour = g.mix(salt, colour, kit.rgb('f4f6f3'))
    rough = g.math('ADD', g.math('MULTIPLY', brushed, 0.22), 0.2)
    rough = g.math('MAXIMUM', g.math('SUBTRACT', rough, g.math('MULTIPLY', wet, 0.2)), g.math('MULTIPLY', salt, 0.9))
    bump = g.node('ShaderNodeBump', Strength=0.55, Distance=0.02, Height=g.math('ADD', g.math('MULTIPLY', salt, 0.9), g.math('MULTIPLY', fine, 0.12)))
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=colour, Metallic=g.math('SUBTRACT', g.math('SUBTRACT', 0.62, g.math('MULTIPLY', wet, 0.42)), salt), Roughness=rough, Normal=bump.outputs[0])
    g.set(g.tree.nodes.new('ShaderNodeOutputMaterial').inputs[0], shader.outputs[0])
    return mat


def _raw(g, op, a, b):
    n = g.tree.nodes.new('ShaderNodeMath')
    n.operation = op
    g.set(n.inputs[0], a)
    g.set(n.inputs[1], b)
    return n.outputs[0]


def lamp(energy, colour, soft, way):
    light = bpy.data.lights.new('Sun', 'SUN')
    light.energy, light.color, light.angle = energy, colour, soft
    obj = bpy.data.objects.new('Sun', light)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = Vector(way).to_track_quat('Z', 'Y').to_euler()


def reflections():
    """A dark sky with a bright band, so metal has something to show."""
    world = bpy.data.worlds.new('Sky')
    bpy.context.scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    where = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(where.outputs['Generated'], split.inputs[0])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    tree.links.new(split.outputs['Z'], ramp.inputs[0])
    stops = [(0.0, (0.01, 0.03, 0.04, 1)), (0.44, (0.10, 0.22, 0.26, 1)), (0.53, (0.85, 0.95, 0.98, 1)), (0.68, (0.22, 0.32, 0.38, 1)), (1.0, (0.55, 0.68, 0.75, 1))]
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = stops[0]
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = stops[-1]
    for position, colour in stops[1:-1]:
        ramp.color_ramp.elements.new(position).color = colour
    back = tree.nodes.new('ShaderNodeBackground')
    back.inputs[1].default_value = 0.9
    tree.links.new(ramp.outputs[0], back.inputs[0])
    tree.links.new(back.outputs[0], tree.nodes.new('ShaderNodeOutputWorld').inputs[0])


def shoot(path, wide, middle, size, samples=160):
    scene = bpy.context.scene
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 110
    cam.location = Vector(middle) + Vector((0, -wide * 110 / 36, 0))
    cam.rotation_euler = (math.radians(90), 0, 0)
    kit.use_gpu()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def logo(out):
    kit.reset()
    text = bpy.data.curves.new('Name', 'FONT')
    text.body = 'BRINEFALL'
    text.font = bpy.data.fonts.load(str(root / 'Brinefall/Content/Ui/BrineDisplay-Bold.ttf'))
    text.align_x = 'CENTER'
    text.space_character = 1.06
    text.extrude, text.bevel_depth, text.offset, text.bevel_resolution = 0.075, 0.016, -0.016, 3
    text.materials.append(tidal_steel())
    obj = bpy.data.objects.new('Name', text)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    low, high = (Vector(f(c[i] for c in obj.bound_box) for i in range(3)) for f in (min, max))
    wide, tall = high.x - low.x, high.y - low.y
    # Halcite growing from the foot of the letters.
    import boreal
    p = boreal.paints()
    pivot = kit.part('Hull')
    rng = random.Random(5)
    for at, reach, count, big in ((0.1, 0.36, 30, 0.3), (0.485, 0.2, 14, 0.2), (0.865, 0.44, 34, 0.34)):
        x = low.x + wide * at
        boreal.crystals(f'Halcite {at}', (x - reach, -0.2, 0.05), (x + reach, -0.06, 0.09), count, p, pivot, size=(big * 0.35, big), seed=int(at * 100), heap=0.05)
    kit.finish([pivot])
    reflections()
    lamp(3.6, (1.0, 0.9, 0.76), 0.05, (-0.7, -0.5, 0.9))
    lamp(2.4, (0.35, 0.85, 0.95), 0.4, (0.9, -0.35, -0.5))
    print('LOGO', round(wide, 2), round(tall, 2))
    shoot(out / 'T_Logo.png', wide * 1.09, (0, 0, tall / 2 + 0.01), (2048, 512))


def heights(mask, reach):
    """How far each spot lies inside the shape, up to a reach, which makes an even bevel."""
    near = np.full(mask.shape, float(reach))
    solid = np.pad(mask, reach, constant_values=False)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            far = math.hypot(dx, dy)
            if far <= reach:
                away = ~solid[reach + dy:reach + dy + mask.shape[0], reach + dx:reach + dx + mask.shape[1]]
                near = np.where(away & (near > far), far, near)
    return np.where(mask, near, 0.0)


def soften(height, times=3):
    """Evens out the steps that come from drawing curves with square dots."""
    for _ in range(times):
        height = sum(np.roll(np.roll(height, dy, 0), dx, 1) * w for dy, dx, w in ((0, 0, 0.25), (1, 0, 0.125), (-1, 0, 0.125), (0, 1, 0.125), (0, -1, 0.125), (1, 1, 0.0625), (1, -1, 0.0625), (-1, 1, 0.0625), (-1, -1, 0.0625)))
    return height


METALS = {'Meridian': ('d9b468', '7b5a24', '0f5f62'), 'Kharsa': ('c26a3a', '4a2415', '2a2320'), 'Orchard': ('b9b46a', '3f5a1e', '2c2413'), 'Boreal': ('c4d2de', '56657a', '2c1c52')}


def badge(name, out):
    kit.reset()
    picture = bpy.data.images.load(str(root / f'art-out/ui/raw/E_{name}.png'))
    n = picture.size[0]
    alpha = np.array(picture.pixels[:]).reshape(n, n, 4)[::-1, :, 0]
    raised = soften(heights(alpha > 0.5, 16))
    yy, xx = np.mgrid[0:n, 0:n]
    far = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / (n / 2)
    # A shallow dish with a rolled rim, and the emblem standing in it.
    dish = np.clip((1.0 - far) / 0.02, 0, 1) * 12
    rim = np.clip(1 - np.abs(far - 0.965) / 0.03, 0, 1) ** 0.5 * 18
    height = (dish + np.maximum(rim, raised)) / n
    keep = far < 0.998
    index = np.full((n, n), -1)
    index[keep] = np.arange(keep.sum())
    points = np.stack([xx[keep] / n - 0.5, -height[keep], 0.5 - yy[keep] / n], 1)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    whole = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    faces = np.stack([a[whole], d[whole], c[whole], b[whole]], 1)
    mesh = bpy.data.meshes.new('Badge')
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.shade_smooth()
    lift = mesh.attributes.new('lift', 'FLOAT', 'POINT')
    lift.data.foreach_set('value', np.maximum(np.clip(rim / 10, 0, 1), np.clip(raised / 7, 0, 1))[keep].astype(np.float32))
    bright, worn, field = METALS[name]
    mat = bpy.data.materials.new('Cast metal')
    g = kit.Graph(mat)
    high = g.stored('lift').outputs[2]
    broad, fine = g.noise(6, 6), g.noise(40, 8, 0.7)
    metal = g.mix(g.ramp(g.math('ADD', g.math('MULTIPLY', broad, 0.5), g.math('MULTIPLY', fine, 0.5)), 0.4, 0.62), kit.rgb(bright), kit.rgb(worn))
    metal = g.mix(g.ramp(high, 0.85, 1.0), metal, g.mix(g.ramp(fine, 0.35, 0.6), kit.rgb(bright), metal))
    dark = g.mix(g.ramp(fine, 0.35, 0.7), kit.rgb(field), (0.004, 0.006, 0.007, 1))
    colour = g.mix(g.ramp(high, 0.1, 0.5), dark, metal)
    bump = g.node('ShaderNodeBump', Strength=0.35, Distance=0.004, Height=fine)
    shader = g.node('ShaderNodeBsdfPrincipled', Base_Color=colour, Metallic=g.math('ADD', g.math('MULTIPLY', high, 0.8), 0.15), Roughness=g.math('ADD', g.math('MULTIPLY', fine, 0.3), 0.2), Normal=bump.outputs[0])
    g.set(g.tree.nodes.new('ShaderNodeOutputMaterial').inputs[0], shader.outputs[0])
    mesh.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('Badge', mesh))
    reflections()
    lamp(3.4, (1.0, 0.92, 0.8), 0.08, (-0.6, -0.7, 0.8))
    shoot(out / f'B_{name}.png', 1.03, (0, 0, 0), (512, 512), 96)


if __name__ == '__main__':
    folder, *wanted = sys.argv[sys.argv.index('--') + 1:]
    folder = pathlib.Path(folder)
    for label in wanted or ['logo', *METALS]:
        logo(folder) if label == 'logo' else badge(label, folder)
