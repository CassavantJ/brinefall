"""Brings exported units into the project: meshes, textures and one shared material.

    UnrealEditor-Cmd.exe Brinefall.uproject -run=pythonscript -script="tools/ue/import_units.py"

Reads every <Name>.json in art-out/export and writes a summary to Saved/import_units.txt. Assets that
haven't changed since their last import are left alone.
"""
import hashlib
import json
import pathlib
import traceback

import unreal

SOURCE = pathlib.Path('M:/GameDev/Brinefall/art-out/export')
REPORT = pathlib.Path('M:/GameDev/Brinefall/Brinefall/Saved/import_units.txt')
ART = '/Game/Art'
HOW = 'import 2: '  # Raise this when the importer itself changes, and everything is brought in again.
tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.EditorAssetLibrary
graph = unreal.MaterialEditingLibrary
lines = []


def bring(path, folder, options=None):
    task = unreal.AssetImportTask()
    task.filename = str(path)
    task.destination_path = folder
    task.destination_name = path.stem
    task.automated = True
    task.replace_existing = True
    task.save = True
    if options:
        task.options = options
    tools.import_asset_tasks([task])
    return assets.load_asset(f'{folder}/{path.stem}')


def texture(path, folder):
    tex = bring(path, folder)
    kind = path.stem[-1]
    tex.set_editor_property('srgb', kind == 'C')
    settings = unreal.TextureCompressionSettings
    tex.set_editor_property('compression_settings', settings.TC_NORMALMAP if kind == 'N' else settings.TC_BC7)
    assets.save_loaded_asset(tex)
    return tex


def mesh(path, folder):
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    data = ui.static_mesh_import_data
    data.combine_meshes = True
    data.generate_lightmap_u_vs = False
    data.auto_generate_collision = False
    # Unreal works the tangents out itself, because Blender leaves them out of meshes with many-sided faces.
    data.normal_generation_method = unreal.FBXNormalGenerationMethod.MIKK_T_SPACE
    data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    return bring(path, folder, ui)


# Burnt runs from 0 to 1. Paint goes first, in patches, then everything is soot with a few live embers.
UNIT = '''
float n = Texture2DSample(Noise, NoiseSampler, UV * 5).a;
float n2 = Texture2DSample(Noise, NoiseSampler, UV.yx * 17 + 0.3).a;
float k = saturate(Burnt * 1.9 - n * 0.9 + 0.12 * step(0.02, Burnt));
k = smoothstep(0.15, 0.75, k);
// Leaves came out of Blender darker than real ones.
float leaf = saturate((C.g - max(C.r, C.b)) / max(C.g, 0.004) * 2.5);
float3 c = C.rgb * (1 + leaf * 1.5) + Team * C.a;
float grey = dot(c, float3(0.3, 0.6, 0.1));
float3 soot = lerp(float3(0.016, 0.014, 0.012), float3(0.10, 0.045, 0.022), saturate(n2 * 1.6 - 0.75)) + grey * 0.05;
Rough = lerp(P.g, 0.92, k);
Metal = P.b * (1 - 0.85 * k);
float ember = saturate(Burnt * 3 - 2) * pow(saturate(n2 * 1.9 - 1.0), 3);
Light = c * P.a * Glow * (1 - k) + float3(1, 0.16, 0.02) * ember * 5;
// A little light of its own, so that dark models can still be read on their shaded side.
Light += (c + 0.012) * float3(0.85, 0.97, 1.1) * P.r * 0.3 * (1 - k);
return lerp(c, soot, k);
'''


def unit_material(samples):
    """Team colour and burning come from each instance, so one draw call can cover every player's tanks."""
    path = f'{ART}/Materials/M_Unit'
    mark = hashlib.md5(UNIT.encode()).hexdigest()
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        if assets.get_metadata_tag(mat, 'brine') == mark:
            return mat
        graph.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset('M_Unit', f'{ART}/Materials', unreal.Material, unreal.MaterialFactoryNew())
    for flag in ('used_with_instanced_static_meshes', 'used_with_nanite'):
        mat.set_editor_property(flag, True)
    kinds = unreal.MaterialSamplerType

    def node(cls, x, y, **values):
        n = graph.create_material_expression(mat, cls, x, y)
        for key, value in values.items():
            n.set_editor_property(key, value)
        return n

    maps = {}
    for i, (key, kind) in enumerate((('C', kinds.SAMPLERTYPE_COLOR), ('N', kinds.SAMPLERTYPE_NORMAL), ('P', kinds.SAMPLERTYPE_LINEAR_COLOR))):
        maps[key] = node(unreal.MaterialExpressionTextureSampleParameter2D, -900, i * 300, parameter_name=key, texture=samples[key], sampler_type=kind)
    inputs = {
        'C': (maps['C'], 'RGBA'), 'P': (maps['P'], 'RGBA'),
        'Team': (node(unreal.MaterialExpressionPerInstanceCustomData3Vector, -900, -300, data_index=0, const_default_value=unreal.LinearColor(0.38, 0.035, 0.004, 1)), ''),
        'Burnt': (node(unreal.MaterialExpressionPerInstanceCustomData, -900, -200, data_index=3, const_default_value=0.0), ''),
        'Glow': (node(unreal.MaterialExpressionScalarParameter, -900, 900, parameter_name='Glow', default_value=25.0), ''),
        'UV': (node(unreal.MaterialExpressionTextureCoordinate, -900, 1000), ''),
        'Noise': (node(unreal.MaterialExpressionTextureObject, -900, 1100, texture=assets.load_asset('/Game/Art/Ground/T_Mud_C'), sampler_type=kinds.SAMPLERTYPE_COLOR), ''),
    }
    wires, more = [], []
    for name in inputs:
        w = unreal.CustomInput()
        w.set_editor_property('input_name', name)
        wires.append(w)
    types = unreal.CustomMaterialOutputType
    for name, kind in (('Rough', types.CMOT_FLOAT1), ('Metal', types.CMOT_FLOAT1), ('Light', types.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', name)
        o.set_editor_property('output_type', kind)
        more.append(o)
    paint = node(unreal.MaterialExpressionCustom, -300, 0, code=UNIT, output_type=types.CMOT_FLOAT3, inputs=wires, additional_outputs=more)
    for name, (source, pin) in inputs.items():
        if not graph.connect_material_expressions(source, pin, paint, name):
            raise RuntimeError(f'could not connect {name}')
    out = unreal.MaterialProperty
    for source, pin, to in ((paint, 'return', out.MP_BASE_COLOR), (paint, 'Rough', out.MP_ROUGHNESS), (paint, 'Metal', out.MP_METALLIC), (paint, 'Light', out.MP_EMISSIVE_COLOR), (maps['N'], 'RGB', out.MP_NORMAL), (maps['P'], 'R', out.MP_AMBIENT_OCCLUSION)):
        if not graph.connect_material_property(source, pin, to):
            raise RuntimeError(f'could not connect {pin} to {to}')
    graph.recompile_material(mat)
    assets.set_metadata_tag(mat, 'brine', mark)
    assets.save_loaded_asset(mat)
    return mat


def main():
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    skipped = 0
    for sheet in sorted(SOURCE.glob('*.json')):
        name = sheet.stem
        folder = f'{ART}/Units/{name}'
        text = sheet.read_text(encoding='utf-8')
        info = json.loads(text)
        path = f'{folder}/MI_{name}'
        # Only the exporter writes these files, so their times say whether anything is new.
        mark = hashlib.md5((HOW + text + ''.join(str(f.stat().st_mtime_ns) for f in sorted(SOURCE.glob(f'{name}_*')))).encode()).hexdigest()
        if assets.does_asset_exist(path) and assets.get_metadata_tag(assets.load_asset(path), 'brine') == mark:
            skipped += 1
            continue
        textures = {k: texture(SOURCE / f'{name}_{k}.png', folder) for k in 'CNP'}
        parent = unit_material(textures)
        inst = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(f'MI_{name}', folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        graph.set_material_instance_parent(inst, parent)
        for k, tex in textures.items():
            graph.set_material_instance_texture_parameter_value(inst, k, tex)
        for part in info['parts']:
            m = mesh(SOURCE / f"{name}_{part['part']}.fbx", folder)
            nanite = m.get_editor_property('nanite_settings')
            nanite.enabled = True
            m.set_editor_property('nanite_settings', nanite)
            m.set_material(0, inst)
            assets.save_loaded_asset(m)
            box = m.get_bounding_box()
            size = [round(getattr(box.max, a) - getattr(box.min, a)) for a in 'xyz']
            lines.append(f"{name} {part['part']}: {part['triangles']} triangles, size in cm {size}, x from {box.min.x:.0f} to {box.max.x:.0f}")
        # Marked last, so an import that stops halfway is done again.
        assets.set_metadata_tag(inst, 'brine', mark)
        assets.save_loaded_asset(inst)
    lines.append(f'{skipped} unchanged')


try:
    main()
    lines.append('DONE')
except Exception:
    lines.append(traceback.format_exc())
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
