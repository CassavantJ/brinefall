"""Bakes a unit's paint into textures and exports each moving part for Unreal.

    blender -b --factory-startup -P tools/blender/export.py -- anvil art-out/export

Writes <Name>_<Part>.fbx for each part, three textures shared by all of them, and <Name>.json
with where the parts join. Textures:
  <Name>_C  colour without team paint, and in alpha how much team paint shows
  <Name>_N  normals, the way up that Unreal expects
  <Name>_P  ambient occlusion, roughness, metal, and in alpha how much it glows
"""
import importlib
import json
import pathlib
import sys
import time

import bpy
import numpy as np

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here / 'units')]
import kit

SIZE = 2048  # Pixels along each side, unless the asset's file sets TEXTURE.


def unwrap(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        # Blender's own shapes come with a layer already, and Unreal reads whichever is first.
        while obj.data.uv_layers:
            obj.data.uv_layers.remove(obj.data.uv_layers[0])
        obj.data.uv_layers.new(name='UV')
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    copies = {}
    for obj in objects:
        mesh = obj.data
        tags = []
        for name in ('group', 'copy'):
            values = np.zeros(len(mesh.polygons), np.int32)
            if name in mesh.attributes:
                mesh.attributes[name].data.foreach_get('value', values)
            tags.append(values)
        copies[obj.name] = tags
        mesh.vertices.foreach_set('select', np.zeros(len(mesh.vertices), bool))
        mesh.edges.foreach_set('select', np.zeros(len(mesh.edges), bool))
        mesh.polygons.foreach_set('select', tags[1] == 0)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0025)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Copies borrow the first one's patch, one tile along so that they stay out of the bake.
    first = {}
    for wanted in (True, False):
        for obj in objects:
            uv = obj.data.uv_layers['UV'].uv
            coords = np.empty(len(uv) * 2, np.float32)
            uv.foreach_get('vector', coords)
            coords = coords.reshape(-1, 2)
            group, copy = copies[obj.name]
            starts = np.empty(len(obj.data.polygons), np.int32)
            totals = starts.copy()
            obj.data.polygons.foreach_get('loop_start', starts)
            obj.data.polygons.foreach_get('loop_total', totals)
            for key in {(int(g), int(c)) for g, c in zip(group, copy) if g > 0}:
                if (key[1] == 0) != wanted:
                    continue
                faces = np.nonzero((group == key[0]) & (copy == key[1]))[0]
                loops = np.concatenate([np.arange(starts[f], starts[f] + totals[f]) for f in faces])
                if wanted:
                    first[key[0]] = coords[loops].copy()
                else:
                    coords[loops] = first[key[0]] + (1, 0)
            uv.foreach_set('vector', coords.ravel())


class Baker:
    def __init__(self, materials):
        self.shaders = []
        for mat in materials:
            nodes = mat.node_tree.nodes
            principled = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
            output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
            emit = nodes.new('ShaderNodeEmission')
            target = nodes.new('ShaderNodeTexImage')
            nodes.active = target
            self.shaders.append((mat, principled, output, emit, target))

    def bake(self, kind, socket=None, samples=16):
        image = bpy.data.images.new('bake', SIZE, SIZE, alpha=True, float_buffer=True, is_data=True)
        for mat, principled, output, emit, target in self.shaders:
            links = mat.node_tree.links
            target.image = image
            if socket is None:
                links.new(principled.outputs[0], output.inputs[0])
                continue
            source = principled.inputs[socket]
            for link in list(emit.inputs[0].links):
                links.remove(link)
            if source.is_linked:
                links.new(source.links[0].from_socket, emit.inputs[0])
            else:
                v = source.default_value
                emit.inputs[0].default_value = (v, v, v, 1) if isinstance(v, float) else tuple(v)
            links.new(emit.outputs[0], output.inputs[0])
        bpy.context.scene.cycles.samples = samples
        extra = {'normal_space': 'TANGENT', 'normal_g': 'NEG_Y'} if kind == 'NORMAL' else {}
        started = time.time()
        bpy.ops.object.bake(type=kind, margin=3, use_clear=False, **extra)
        print(f'TIME {kind} {socket}: {time.time() - started:.1f} s')
        pixels = np.empty(SIZE * SIZE * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        return pixels.reshape(SIZE, SIZE, 4)

    def paint(self, value):
        for mat, *_ in self.shaders:
            if mat.get('team'):
                mat.node_tree.nodes['Paint'].outputs[0].default_value = (value, value, value, 1)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def save(path, rgb, alpha):
    image = bpy.data.images.new(path.stem, SIZE, SIZE, alpha=True, is_data=True)
    image.alpha_mode = 'CHANNEL_PACKED'
    image.pixels.foreach_set(np.clip(np.dstack([rgb, alpha]), 0, 1).astype(np.float32).ravel())
    image.file_format = 'PNG'
    image.save(filepath=str(path))


def main(unit, out):
    global SIZE
    began = time.time()
    out.mkdir(parents=True, exist_ok=True)
    kit.reset()
    module = importlib.import_module(unit)
    SIZE = getattr(module, 'TEXTURE', SIZE)
    pivots = module.build()
    parts = kit.finish(pivots)
    objects = list(parts.values())
    built = time.time()
    unwrap(objects)
    kit.use_gpu()
    laid = time.time()

    baker = Baker({m for o in objects for m in o.data.materials})
    baker.paint(0.0)
    dark = baker.bake('EMIT', 'Base Color')[..., :3]
    baker.paint(1.0)
    light = baker.bake('EMIT', 'Base Color')[..., :3]
    rough = baker.bake('EMIT', 'Roughness', 4)[..., 0]
    metal = baker.bake('EMIT', 'Metallic')[..., 0]
    glow = baker.bake('EMIT', 'Emission Strength', 1)[..., 0]
    normal = baker.bake('NORMAL')[..., :3]
    shade = baker.bake('AO', samples=48)[..., 0]
    baked = time.time()
    name = unit.title().replace('_', '')
    team = (light - dark).mean(axis=2)
    save(out / f'{name}_C.png', srgb(dark), team)
    save(out / f'{name}_N.png', normal, np.ones_like(team))
    save(out / f'{name}_P.png', np.dstack([shade, rough, metal]), glow / 15)

    joints = []
    for pivot in pivots:
        obj = parts[pivot.name]
        offset = [round(v, 4) for v in pivot.location]
        joints.append({'part': pivot.name, 'parent': pivot.parent.name if pivot.parent else None, 'offset': offset, 'move': json.loads(pivot['move']) if 'move' in pivot else None, 'triangles': sum(len(p.vertices) - 2 for p in obj.data.polygons)})
    for pivot in pivots:
        obj = parts[pivot.name]
        obj.parent = None
        obj.matrix_world.identity()
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        obj.name = f'{name}_{pivot.name}'
        obj.data.materials.clear()
        bpy.ops.export_scene.fbx(filepath=str(out / f'{name}_{pivot.name}.fbx'), use_selection=True, use_tspace=True, mesh_smooth_type='FACE', bake_anim=False)
    print(f'TIME build {built - began:.1f}, unwrap {laid - built:.1f}, bake {baked - laid:.1f}, save {time.time() - baked:.1f} s')
    (out / f'{name}.json').write_text(json.dumps({'unit': unit, 'parts': joints}, indent=1), encoding='utf-8')
    print('EXPORTED', name, json.dumps(joints), 'team paint covers %.1f%%' % (100 * (team > 0.3).mean()), 'normals average', normal[normal.sum(axis=2) > 0.1].mean(axis=0).round(3), 'in %.1f s' % (time.time() - began))


if __name__ == '__main__':
    unit, out = sys.argv[sys.argv.index('--') + 1:][:2]
    main(unit, pathlib.Path(out).resolve())
