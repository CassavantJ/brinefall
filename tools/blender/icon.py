"""Renders an asset on nothing, for its build button.

    blender -b --factory-startup -P tools/blender/icon.py -- anvil M:/full/path/art-out/icons

The camera sits closer to the ground than the game's, where shapes are easiest to tell apart.
"""
import importlib
import math
import pathlib
import sys

import bpy
from mathutils import Vector

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here / 'units')]
import kit

# Buildings keep their best face on -X; everything else faces +X.
BUILDINGS = set("""
    harbour_hall tide_turbine desalter crew_quarters slipway gull_deck chart_house observatory lens_post flare_mast
    foundry_gate boiler_house smelter bunkhouse casting_yard balloon_shed guild_office great_furnace slag_gun grapeshot_tower
    mother_tree rootwell press seedhouse brood_hollow moth_loft grafting_shed elder_grove thorn_post quill_spire
    listening_post thermal_tap ice_mill dormitory walker_bay wind_hangar signal_room long_array resonator shrike_mast
""".split())


def sun(name, height, turn, strength, colour, soft):
    """Light from a compass direction, in degrees, the same way kit.shoot places its camera."""
    light = bpy.data.lights.new(name, 'SUN')
    light.energy, light.color, light.angle = strength, colour, soft
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    h, t = math.radians(height), math.radians(turn)
    obj.rotation_euler = Vector((math.cos(h) * math.cos(t), math.cos(h) * math.sin(t), math.sin(h))).to_track_quat('Z', 'Y').to_euler()


def main(unit, out):
    out.mkdir(parents=True, exist_ok=True)
    kit.reset()
    pivots = importlib.import_module(unit).build()
    parts = kit.finish(pivots)
    kit.pose(pivots)
    building = unit in BUILDINGS
    corners = [o.matrix_world @ v.co for o in parts.values() for v in o.data.vertices]
    if building:
        # The part of a base that lies below ground would only push everything up.
        corners = [c for c in corners if c.z > -0.05]
        floor = bpy.data.objects.new('Floor', bpy.data.meshes.new('Floor'))
        floor.data.from_pydata([(-90, -90, -0.05), (90, -90, -0.05), (90, 90, -0.05), (-90, 90, -0.05)], [], [(0, 1, 2, 3)])
        bpy.context.scene.collection.objects.link(floor)
        floor.is_holdout = True
    turn = 214 if building else -40
    height = 28 if building else 22

    # Fit what the camera sees, rather than a ball round everything.
    h, t = math.radians(height), math.radians(turn)
    away = Vector((math.cos(h) * math.cos(t), math.cos(h) * math.sin(t), math.sin(h)))
    right = Vector((-math.sin(t), math.cos(t), 0))
    up = away.cross(right)
    spans = [(min(c.dot(d) for c in corners), max(c.dot(d) for c in corners)) for d in (right, up, away)]
    middle = sum((d * (a + b) / 2 for d, (a, b) in zip((right, up, away), spans)), Vector())
    widest = max(b - a for a, b in spans[:2]) * 1.07 + 0.02
    lens = 120
    distance = widest * lens / 36 + (spans[2][1] - spans[2][0]) / 2

    world = bpy.data.worlds.new('Sky')
    bpy.context.scene.world = world
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    back.inputs[0].default_value = (0.62, 0.74, 0.9, 1)
    back.inputs[1].default_value = 0.8
    sun('Key', 42, turn - 48, 4.6, (1.0, 0.93, 0.82), 0.05)
    sun('Rim', 30, turn + 150, 3.0, (0.72, 0.85, 1.0), 0.3)
    bpy.context.scene.render.film_transparent = True
    bpy.context.scene.render.image_settings.color_mode = 'RGBA'
    name = unit.title().replace('_', '')
    kit.shoot(out / f'I_{name}.png', middle, distance, height, turn, lens=lens, size=(512, 512), samples=64)
    print('ICON', name)


if __name__ == '__main__':
    asset, folder = sys.argv[sys.argv.index('--') + 1:][:2]
    main(asset, pathlib.Path(folder).resolve())
