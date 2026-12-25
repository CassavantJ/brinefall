"""Stages each faction's army on the seabed for the menus and loading screens.

    blender -b --factory-startup -P tools/blender/hero.py -- kharsa M:/full/path/art-out/ui [width]

The picture is twice as wide as it is high. The middle third also has to work alone, as a tall card.
"""
import importlib
import math
import pathlib
import random
import sys

import bpy
from mathutils import Matrix, Vector

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here / 'units')]
import kit

# Each piece: unit, x to the right, y away from the eye, which way it faces (0 is to the right, -90 at the eye), size, turret.
# Then the sun (height, turn round from behind the scene), the haze's colour and thickness, and the eye's height.
SCENES = {
    'meridian': dict(
        cast=[('cutter', -2.6, 15.5, -62, 1, 22), ('breakwater', 3.4, 29, -66, 1.15, 0), ('cutter', 8.6, 19.5, -78, 1, -14), ('lampship', -11.5, 27, -52, 1, 10), ('petrel', 15.5, 32, -70, 1, 0),
              ('warden', -6.4, 11.5, -70, 1, 0), ('warden', -7.8, 12.6, -60, 1, 0), ('warden', 4.6, 11.8, -100, 1, 0), ('cutter', -20, 41, -60, 1, 0), ('cutter', 23, 46, -80, 1, 0)],
        flying=[('gannet', -9, 34, 9.6, -48, 14), ('gannet', 11, 43, 12.8, -62, -10)],
        set=[('shipwreck', 34, 88, 20, 1.2), ('ship_ribs', -34, 66, 75, 1.2), ('halcite_a', -14, 15, 0, 1), ('halcite_b', 13, 13, 40, 0.9)],
        sun=(15, 62), haze=('9cc6cf', 0.0026), eye=1.7, fill=1.0, exposure=-0.1),
    'kharsa': dict(
        cast=[('anvil', -1.4, 15, -68, 1, 16), ('old_mother', 3.2, 38, -78, 1.12, 0), ('anvil', 9.4, 21, -84, 1, -18), ('crucible', -11, 23.5, -56, 1, 8), ('anvil', -22, 38, -62, 1, 0), ('crucible', 23, 37, -80, 1, 0),
              ('shiftworker', 4.4, 10.8, -96, 1, 0), ('shiftworker', 5.7, 12, -88, 1, 0), ('shiftworker', -6.9, 11.4, -70, 1, 0), ('shiftworker', -8.2, 12.8, -66, 1, 0)],
        flying=[('bellows', -15, 62, 17, -60, 0)],
        set=[('shipwreck', -44, 96, -15, 1.2), ('anchor', 15, 17, 60, 1), ('rock_a', -17, 19, 0, 0.8), ('halcite_b', 17, 27, 0, 1)],
        sun=(8, 52), haze=('d9a878', 0.0055), eye=1.5, fill=2.4),
    'orchard': dict(
        cast=[('elder', 4.4, 37, -76, 1.05, 0), ('thornback', -2.4, 14.6, -62, 1, 0), ('bramble', 8.6, 20, -88, 1, 0), ('skitter', 3.4, 11.4, -98, 1, 0), ('skitter', -7.4, 12.2, -54, 1, 0), ('skitter', -10, 16, -60, 1, 0),
              ('bramble', -13.5, 27, -56, 1, 0), ('thornback', 19, 32, -84, 1, 0), ('tender', 5.6, 12.6, -90, 1, 0), ('elder', -31, 72, -60, 1, 0)],
        flying=[('mothwing', -12, 38, 11.5, -58, 12)],
        set=[('kelp_a', -5, 9.4, 0, 1), ('kelp_a', 10, 13, 50, 1.2), ('coral_a', 14, 18, 0, 1), ('coral_b', -16, 17, 0, 1), ('ship_ribs', 36, 62, 30, 1.2), ('coral_a', -24, 34, 60, 1.6)],
        sun=(14, 58), haze=('d6c99c', 0.0028), eye=1.5, fill=2.0, exposure=0.0),
    'boreal': dict(
        cast=[('strider', -1.8, 17, -66, 1, 10), ('bell', 6.4, 40, -78, 1.05, 0), ('strider', 9.6, 24, -84, 1, -8), ('pathfinder', -9.4, 18.6, -58, 1, 0), ('strider', -18, 36, -62, 1, 0), ('choir', 19, 32, -84, 1, 0),
              ('listener', 3.9, 11.6, -98, 1, 0), ('listener', -6, 11.6, -64, 1, 0), ('knocker', 5.4, 13, -92, 1, 0), ('strider', 28, 56, -80, 1, 0)],
        flying=[('whiteout', -13, 48, 14, -56, 8)],
        set=[('rock_a', -14, 14, 0, 0.9), ('rock_b', 15, 17, 0, 0.9), ('halcite_a', 11.5, 13, 0, 0.9), ('ship_ribs', -40, 74, -30, 1.3), ('shipwreck', 48, 98, 10, 1.1)],
        sun=(11, -34), haze=('b6c4dc', 0.0065), eye=1.6, fill=1.0),
}


def place(unit, x, y, turn, size=1.0, turret=0.0, z=0.0, roll=0.0, stride=0.12):
    """Builds a unit, freezes it mid-step, and stands it in the scene."""
    pivots = importlib.import_module(unit).build()
    parts = kit.finish(pivots)
    kit.pose(pivots, walked=stride, seconds=stride * 1.7, turn=turret)
    where = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(roll), 4, 'X') @ Matrix.Scale(size, 4)
    for obj in parts.values():
        world = where @ obj.matrix_world
        obj.parent = None
        obj.matrix_world = world
    for pivot in pivots:
        bpy.data.objects.remove(pivot)


def haze(colour, thick):
    """Sea mist, thickest near the ground."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 90, 24))
    box = bpy.context.object
    box.scale = (420, 260, 49)
    mat = bpy.data.materials.new('Haze')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    mist = tree.nodes.new('ShaderNodeVolumePrincipled')
    mist.inputs['Color'].default_value = kit.rgb(colour)
    mist.inputs['Anisotropy'].default_value = 0.45
    where = tree.nodes.new('ShaderNodeNewGeometry')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(where.outputs['Position'], split.inputs[0])
    ramp = tree.nodes.new('ShaderNodeMapRange')
    for socket, v in zip(ramp.inputs, (0, 0.0, 30.0, thick * 1.7, thick * 0.35)):
        socket.default_value = v
    tree.links.new(split.outputs['Z'], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], mist.inputs['Density'])
    tree.links.new(mist.outputs[0], tree.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
    box.data.materials.append(mat)


def main(side, folder, wide=2048):
    scene = SCENES[side]
    kit.reset()
    rng = random.Random(3)
    for unit, x, y, turn, size, turret in scene['cast']:
        place(unit, x, y, turn, size, turret, stride=rng.uniform(0.05, 1.6))
    for unit, x, y, z, turn, roll in scene['flying']:
        place(unit, x, y, turn, 1, 0, z, roll, rng.uniform(0, 1))
    for unit, x, y, turn, size in scene['set']:
        place(unit, x, y, turn, size)
    height, turn = scene['sun']
    kit.studio(height, turn)
    haze(*scene['haze'])
    # The sun stands behind them, so a softer light from the front keeps their faces readable.
    lamp = bpy.data.lights.new('Fill', 'SUN')
    lamp.energy, lamp.color, lamp.angle = scene.get('fill', 1.5), (1.0, 0.86, 0.7), 0.35
    obj = bpy.data.objects.new('Fill', lamp)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = Vector((-0.8, -0.9, 0.62)).to_track_quat('Z', 'Y').to_euler()
    kit.use_gpu()
    s = bpy.context.scene
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.location = (0, 0, scene['eye'])
    look = Vector((0.6, 24, 4.9)) - cam.location
    cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 30
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 16
    cam.data.dof.aperture_fstop = 1.4
    s.cycles.samples = 220 if wide > 1100 else 48
    s.cycles.use_denoising = True
    s.cycles.volume_bounces = 1
    s.render.resolution_x, s.render.resolution_y = wide, wide // 2
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - High Contrast'
    s.view_settings.exposure = scene.get('exposure', 0.3)
    s.render.filepath = str(pathlib.Path(folder) / f'H_{side.title()}.png')
    bpy.ops.render.render(write_still=True)
    print('HERO', side)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    main(args[0], args[1], int(args[2]) if len(args) > 2 else 2048)
