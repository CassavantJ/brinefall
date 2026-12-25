"""Simulates a puff of smoke or a fireball and lays its 64 frames out in one picture, 8 by 8.

    blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/blender/flipbook.py -- <blast|smoke|fire> M:/full/path/art-out/effects [quick]

Keep -t 1: at full size Blender 5.3's fluid solver crashes when it runs on several threads.

The game's camera and sun never turn, so the light is rendered in from their real angles.
Writes T_<Name>.png: the square root of colour / 8, already multiplied by coverage, and coverage in alpha.
"""
import math
import pathlib
import shutil
import struct
import sys
import zlib

import bpy
import mathutils
import numpy as np

kind, out = sys.argv[sys.argv.index('--') + 1:][:2]
quick = sys.argv[-1] == 'quick'
out = pathlib.Path(out)
work = out.parents[1] / 'build/flipbook' / kind
shutil.rmtree(work, ignore_errors=True)
(work / 'cache').mkdir(parents=True)
out.mkdir(parents=True, exist_ok=True)
SIDE = 8
PIXELS = 96 if quick else 256
RES = 48 if quick else 112
# How each one burns. Burst is in frames, push is the speed outwards, half is how much of the scene a frame shows.
LOOK = {
    'blast': dict(burst=8, fuel=2.2, density=1.0, push=4.2, rise=0.2, heat=0.9, swirl=0.25, radius=0.5, first=5, time=1.0, churn=3.6, thick=42, glow=15, half=2.35, up=0.45),
    'smoke': dict(burst=10, fuel=0.0, density=1.0, push=2.2, rise=0.08, heat=0.1, swirl=0.25, radius=0.62, first=8, time=0.9, churn=2.4, thick=30, glow=0, half=2.2, up=0.1),
    'fire': dict(burst=999, fuel=1.0, density=0.1, push=0.4, rise=0.4, heat=2.2, swirl=0.4, radius=0.5, first=24, time=1.3, churn=3.5, thick=2.5, glow=2.2, half=1.55, up=0.75),
}[kind]
FRAMES = SIDE * SIDE

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, LOOK['first'] + FRAMES
scene.render.fps = 24

bpy.ops.mesh.primitive_cube_add(size=5, location=(0, 0, 0.9))
box = bpy.context.object
box.modifiers.new('Fluid', 'FLUID').fluid_type = 'DOMAIN'
d = box.modifiers['Fluid'].domain_settings
d.domain_type = 'GAS'
d.resolution_max = RES
d.use_adaptive_domain = False
d.alpha, d.beta = LOOK['rise'], LOOK['heat']
d.vorticity = LOOK['swirl']
d.time_scale = LOOK['time']
d.burning_rate = 0.3 if kind == 'blast' else 0.62
d.flame_smoke = 1.3 if kind == 'blast' else 0.3
d.flame_vorticity = 0.7
d.use_dissolve_smoke = kind == 'fire'
d.dissolve_speed = 60
d.cache_type = 'ALL'
d.cache_directory = str(work / 'cache')
d.cache_frame_start, d.cache_frame_end = 1, scene.frame_end

# Several lumps rather than one ball, so the cloud never looks round.
rng = np.random.default_rng(4)
for i in range(6 if kind != 'fire' else 4):
    at = rng.normal(0, LOOK['radius'] * 0.55, 3) * ((1, 1, 0.8) if kind != 'fire' else (1, 1, 0.15))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=LOOK['radius'] * rng.uniform(0.45, 0.8), location=at + [0, 0, 0 if kind != 'fire' else -0.5])
    lump = bpy.context.object
    lump.hide_render = True
    lump.modifiers.new('Fluid', 'FLUID').fluid_type = 'FLOW'
    f = lump.modifiers['Fluid'].flow_settings
    f.flow_type = 'BOTH' if LOOK['fuel'] else 'SMOKE'
    f.flow_behavior = 'INFLOW'
    f.fuel_amount = LOOK['fuel']
    f.density = LOOK['density']
    f.use_initial_velocity = True
    f.velocity_factor = 0
    f.velocity_normal = LOOK['push'] * rng.uniform(0.6, 1.3)
    f.use_inflow = True
    f.keyframe_insert('use_inflow', frame=1)
    f.use_inflow = False
    f.keyframe_insert('use_inflow', frame=LOOK['burst'] + int(rng.integers(0, 3)))

bpy.ops.object.effector_add(type='TURBULENCE', location=(0.3, 0.2, 0))
churn = bpy.context.object.field
churn.strength, churn.size, churn.flow, churn.seed = LOOK['churn'], 0.7, 0, 5

mat = bpy.data.materials.new('Cloud')
mat.use_nodes = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
nodes.clear()


def add(name, **values):
    n = nodes.new(name)
    for k, v in values.items():
        setattr(n, k, v)
    return n


def times(a, b):
    n = add('ShaderNodeMath', operation='MULTIPLY')
    links.new(a, n.inputs[0])
    n.inputs[1].default_value = b
    return n.outputs[0]


volume = add('ShaderNodeVolumePrincipled')
volume.inputs['Color'].default_value = (0.42, 0.40, 0.38, 1) if kind == 'blast' else (0.86, 0.86, 0.86, 1)
volume.inputs['Anisotropy'].default_value = 0.25
density = add('ShaderNodeAttribute', attribute_name='density')
flame = add('ShaderNodeAttribute', attribute_name='flame')
links.new(times(density.outputs['Fac'], LOOK['thick']), volume.inputs['Density'])
ramp = add('ShaderNodeValToRGB')
stops = ramp.color_ramp.elements
stops[0].position, stops[0].color = 0.04, (0, 0, 0, 1)
stops[1].position, stops[1].color = 1.0, (1.0, 0.62, 0.24, 1)
for at, colour in ((0.18, (0.35, 0.028, 0.003, 1)), (0.45, (1.0, 0.17, 0.02, 1)), (0.75, (1.0, 0.36, 0.07, 1))):
    stops.new(at).color = colour
links.new(flame.outputs['Fac'], ramp.inputs['Fac'])
links.new(ramp.outputs['Color'], volume.inputs['Emission Color'])
links.new(times(flame.outputs['Fac'], LOOK['glow']), volume.inputs['Emission Strength'])
links.new(volume.outputs[0], add('ShaderNodeOutputMaterial').inputs['Volume'])
box.data.materials.append(mat)

# Unreal's y points the other way.
pitch, yaw = math.radians(-36), math.radians(58)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy, sun.data.color, sun.data.angle = 4.2, (1.0, 0.90, 0.77), 0.02
toward = mathutils.Vector((math.cos(pitch) * math.cos(yaw), -math.cos(pitch) * math.sin(yaw), math.sin(pitch)))
sun.rotation_euler = toward.to_track_quat('-Z', 'Y').to_euler()
scene.collection.objects.link(sun)
world = bpy.data.worlds.new('Sky')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.52, 0.66, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.75

look = mathutils.Vector((math.cos(math.radians(50)), 0, -math.sin(math.radians(50))))
cam = bpy.data.objects.new('Eye', bpy.data.cameras.new('Eye'))
cam.data.type, cam.data.ortho_scale = 'ORTHO', LOOK['half'] * 2
cam.location = mathutils.Vector((0, 0, LOOK['up'])) - look * 12
cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
scene.collection.objects.link(cam)
scene.camera = cam

with bpy.context.temp_override(object=box, active_object=box, selected_objects=[box]):
    print('BAKE', bpy.ops.fluid.bake_all())

scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == 'OPTIX'
scene.cycles.device = 'GPU'
scene.cycles.samples = 32 if quick else 96
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 3
scene.render.use_persistent_data = True
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = PIXELS
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Raw'

page = np.zeros((SIDE * PIXELS, SIDE * PIXELS, 4), np.float32)
for i in range(FRAMES):
    scene.frame_set(LOOK['first'] + i)
    scene.render.filepath = str(work / f'{i:02}.exr')
    bpy.ops.render.render(write_still=True)
    shot = bpy.data.images.load(scene.render.filepath)
    shot.colorspace_settings.name = 'Non-Color'
    tile = np.array(shot.pixels[:], np.float32).reshape(PIXELS, PIXELS, 4)
    bpy.data.images.remove(shot)
    # Fade the rim, so no frame shows its square.
    v, u = np.mgrid[0:PIXELS, 0:PIXELS] / (PIXELS - 1) * 2 - 1
    tile *= (1 - np.clip((np.hypot(u, v) - 0.82) / 0.16, 0, 1) ** 2)[..., None]
    row, column = SIDE - 1 - i // SIDE, i % SIDE
    page[row * PIXELS:(row + 1) * PIXELS, column * PIXELS:(column + 1) * PIXELS] = tile

page[..., :3] = np.sqrt(np.clip(page[..., :3] / 8, 0, 1))
# Written by hand, because Blender's own PNG writer divides colour by coverage.
rows = np.flipud((np.clip(page, 0, 1) * 255 + 0.5).astype(np.uint8))
raw = b''.join(b'\0' + row.tobytes() for row in rows)


def chunk(name, data):
    return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))


made = out / f'T_{kind.title()}.png'
made.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', *rows.shape[1::-1], 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
print('SHEET', made, 'brightest', float(page[..., :3].max()), 'thickest', float(page[..., 3].max()))
