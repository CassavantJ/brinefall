"""Imports the flipbooks and builds the materials for effects, selection and the fog of war.

    sh tools/ue/run.sh make_effects
"""
import pathlib
import traceback

import unreal

SOURCE = pathlib.Path('M:/GameDev/Brinefall/art-out/effects')
REPORT = pathlib.Path('M:/GameDev/Brinefall/Brinefall/Saved/make_effects.txt')
FOLDER = '/Game/Art/Effects'
tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.EditorAssetLibrary
graph = unreal.MaterialEditingLibrary
out = unreal.MaterialProperty
kinds = unreal.MaterialSamplerType
FLOAT1, FLOAT2, FLOAT3, FLOAT4 = (getattr(unreal.CustomMaterialOutputType, f'CMOT_FLOAT{i}') for i in (1, 2, 3, 4))

# Blends from one frame to the next, so 64 pictures look like continuous motion.
FLIPBOOK = '''
float frame = saturate(Age) * 62.99;
if (Loops > 0.5) frame = frac(Age * 0.6 + Random) * 62.99;
float a = floor(frame), b = min(a + 1, 63);
float2 p = saturate(UV * 0.98 + 0.01);
float4 one = Texture2DSample(Sheet, SheetSampler, (p + float2(fmod(a, 8), floor(a / 8))) / 8);
float4 two = Texture2DSample(Sheet, SheetSampler, (p + float2(fmod(b, 8), floor(b / 8))) / 8);
float4 c = lerp(one, two, frame - a);
// Thins out towards the frame, so that the sprite's square never shows.
float2 side = min(p, 1 - p);
float rim = smoothstep(0, 0.16, side.x) * smoothstep(0, 0.16, side.y);
Cover = c.a * rim;
// Flames take their colour from their heat, deep orange to pale yellow. With the picture's own colours, dim
// red has nearly as much blue as green in it, and shows as pink. Smoke stays as it is.
float hot = saturate((c.r - c.b) * 5);
float heat = c.r * c.r;
float3 flame = heat * float3(1, lerp(0.26, 0.70, heat), lerp(0.015, 0.20, heat * heat));
return lerp(c.rgb * c.rgb, flame, hot) * 8 * rim;
'''

# Sees how far away the ground is behind a sprite, so smoke never ends in a hard line.
SOFT = 'return saturate((Behind - Here) / Reach);'

RING = '''
float2 p = UV * 2 - 1;
float r = length(p);
float band = smoothstep(0.80, 0.85, r) * (1 - smoothstep(0.93, 0.98, r));
// Broken in four, and turning slowly.
float a = atan2(p.y, p.x) + T * 0.35;
band *= smoothstep(0.05, 0.2, abs(sin(a * 2)));
return saturate(band + 0.16 * smoothstep(0.35, 0.85, r) * (1 - smoothstep(0.85, 0.9, r)));
'''

DISC = '''
float2 p = UV * 2 - 1;
float r = length(p);
float n = Texture2DSample(Noise, NoiseSampler, P.xy / 900 + T * 0.03).a;
return pow(saturate(1 - r), 0.7) * (0.45 + 0.9 * n) + 0.5 * smoothstep(0.86, 0.93, r) * (1 - smoothstep(0.95, 1.0, r));
'''

SCORCH = '''
float2 p = UV * 2 - 1;
float n = Texture2DSample(Noise, NoiseSampler, P.xy / 420).a;
float n2 = Texture2DSample(Noise, NoiseSampler, P.yx / 1300).a;
return saturate((1 - length(p) * (0.75 + 0.7 * n)) * 1.7) * (0.5 + 0.5 * n2) * 0.9;
'''

# Dims what the player can't see. Sight holds 0 for never, 0.42 for once and 1 for now.
FOG = '''
float2 uv = P.xy / Across;
float s = 0;
float2 texel = 1.0 / 128;
// A soft edge, from nine readings.
for (int i = -1; i <= 1; i++)
	for (int j = -1; j <= 1; j++)
		s += Texture2DSampleLevel(Sight, SightSampler, uv + float2(i, j) * texel * 0.7, 0).r / 9;
float outside = max(max(-uv.x, uv.x - 1), max(-uv.y, uv.y - 1));
s = lerp(s, 0.42, saturate(outside * 40));
float grey = dot(Scene, float3(0.3, 0.59, 0.11));
float3 seen = lerp(float3(grey, grey, grey) * float3(0.74, 0.88, 1.0), Scene, saturate(s * 1.6 - 0.45));
return seen * lerp(0.05, 1, smoothstep(0, 1, s));
'''


def new_material(name, **values):
    path = f'{FOLDER}/{name}'
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        graph.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    for key, value in values.items():
        mat.set_editor_property(key, value)
    return mat


def finish(mat):
    graph.recompile_material(mat)
    assets.save_loaded_asset(mat)
    return mat


def node(mat, cls, **values):
    n = graph.create_material_expression(mat, cls, -600, 0)
    for key, value in values.items():
        n.set_editor_property(key, value)
    return n


def wire(a, pin, b, to):
    if not graph.connect_material_expressions(a, pin, b, to):
        raise RuntimeError(f'could not connect {to}')


def attach(n, pin, prop):
    if not graph.connect_material_property(n, pin, prop):
        raise RuntimeError(f'could not connect {pin} to {prop}')


def custom(mat, code, kind, inputs, extra=()):
    n = node(mat, unreal.MaterialExpressionCustom, code=code, output_type=kind)
    wires = []
    for name in inputs:
        w = unreal.CustomInput()
        w.set_editor_property('input_name', name)
        wires.append(w)
    n.set_editor_property('inputs', wires)
    more = []
    for name, output in extra:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', name)
        o.set_editor_property('output_type', output)
        more.append(o)
    n.set_editor_property('additional_outputs', more)
    for name, source in inputs.items():
        wire(*(source if isinstance(source, tuple) else (source, '')), n, name)
    return n


def times(mat, a, a_pin, b, b_pin):
    n = node(mat, unreal.MaterialExpressionMultiply)
    wire(a, a_pin, n, 'A')
    wire(b, b_pin, n, 'B')
    return n


def data(mat, i):
    return node(mat, unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=1.0)


def tint(mat):
    return node(mat, unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=0, const_default_value=unreal.LinearColor(1, 1, 1, 1))


def number(mat, name, value):
    return node(mat, unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)


def uv(mat):
    return node(mat, unreal.MaterialExpressionTextureCoordinate)


def world(mat):
    return node(mat, unreal.MaterialExpressionWorldPosition)


def softness(mat, reach):
    return custom(mat, SOFT, FLOAT1, {
        'Behind': node(mat, unreal.MaterialExpressionSceneDepth),
        'Here': node(mat, unreal.MaterialExpressionPixelDepth),
        'Reach': node(mat, unreal.MaterialExpressionConstant, r=reach),
    })


def picture(name):
    path = SOURCE / f'{name}.png'
    task = unreal.AssetImportTask()
    task.filename = str(path)
    task.destination_path = FOLDER
    task.destination_name = name
    task.automated = task.replace_existing = task.save = True
    tools.import_asset_tasks([task])
    tex = assets.load_asset(f'{FOLDER}/{name}')
    tex.set_editor_property('srgb', False)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
    # Small copies would blend one frame into its neighbours.
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assets.save_loaded_asset(tex)
    return tex


GLOWING = dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, used_with_instanced_static_meshes=True)
OVER = dict(GLOWING, blend_mode=unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
LIGHT = dict(GLOWING, blend_mode=unreal.BlendMode.BLEND_ADDITIVE)


def flipbooks():
    sheets = {n: picture(f'T_{n}') for n in ('Blast', 'Smoke', 'Fire')}
    mat = new_material('M_Flipbook', **OVER)
    c = custom(mat, FLIPBOOK, FLOAT3, {
        'UV': uv(mat), 'Age': data(mat, 4), 'Random': data(mat, 5), 'Loops': number(mat, 'Loops', 0),
        'Sheet': node(mat, unreal.MaterialExpressionTextureObjectParameter, parameter_name='Sheet', texture=sheets['Smoke'], sampler_type=kinds.SAMPLERTYPE_LINEAR_COLOR),
    }, (('Cover', FLOAT1),))
    fade = times(mat, softness(mat, 110), '', data(mat, 3), '')
    lit = times(mat, times(mat, c, 'return', tint(mat), ''), '', times(mat, fade, '', number(mat, 'Bright', 1), ''), '')
    attach(lit, '', out.MP_EMISSIVE_COLOR)
    attach(times(mat, c, 'Cover', fade, ''), '', out.MP_OPACITY)
    finish(mat)
    for name, sheet, bright, loops in (('MI_Blast', 'Blast', 2.4, 0), ('MI_Smoke', 'Smoke', 2.2, 0), ('MI_Fire', 'Fire', 2.4, 1)):
        path = f'{FOLDER}/{name}'
        inst = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name, FOLDER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        graph.set_material_instance_parent(inst, mat)
        graph.set_material_instance_texture_parameter_value(inst, 'Sheet', sheets[sheet])
        graph.set_material_instance_scalar_parameter_value(inst, 'Bright', bright)
        graph.set_material_instance_scalar_parameter_value(inst, 'Loops', loops)
        assets.save_loaded_asset(inst)


def shapes():
    """Round glows and the long bright core of tracers and sparks."""
    for name, code in (('M_Glow', 'float r = length(UV * 2 - 1); return pow(saturate(1 - r), 2.6);'),
                       ('M_Spark', 'float2 p = abs(UV * 2 - 1); return pow(saturate(1 - p.y), 1.6) * saturate((1 - p.x) * 3);')):
        mat = new_material(name, **LIGHT)
        shape = custom(mat, code, FLOAT1, {'UV': uv(mat)})
        power = times(mat, times(mat, shape, '', data(mat, 3), ''), '', number(mat, 'Bright', 4), '')
        attach(times(mat, tint(mat), '', power, ''), '', out.MP_EMISSIVE_COLOR)
        finish(mat)


def noise(mat):
    return node(mat, unreal.MaterialExpressionTextureObject, texture=assets.load_asset('/Game/Art/Ground/T_Mud_C'), sampler_type=kinds.SAMPLERTYPE_COLOR)


def ground_marks():
    mat = new_material('M_Disc', **dict(LIGHT, disable_depth_test=False))
    shape = custom(mat, DISC, FLOAT1, {'UV': uv(mat), 'P': world(mat), 'T': node(mat, unreal.MaterialExpressionTime), 'Noise': noise(mat)})
    attach(times(mat, tint(mat), '', shape, ''), '', out.MP_EMISSIVE_COLOR)
    finish(mat)

    mat = new_material('M_Column', **LIGHT)
    edge = custom(mat, 'return pow(saturate(abs(dot(normalize(N.xy), normalize(V.xy)))), 1.5);', FLOAT1, {
        'N': node(mat, unreal.MaterialExpressionVertexNormalWS), 'V': node(mat, unreal.MaterialExpressionCameraVectorWS)})
    attach(times(mat, tint(mat), '', edge, ''), '', out.MP_EMISSIVE_COLOR)
    finish(mat)

    # Lies on the ground, behind whoever stands in it.
    mat = new_material('M_Ring', **dict(OVER, disable_depth_test=False))
    ring = custom(mat, RING, FLOAT1, {'UV': uv(mat), 'T': node(mat, unreal.MaterialExpressionTime)})
    attach(ring, '', out.MP_OPACITY)
    attach(times(mat, tint(mat), '', times(mat, ring, '', number(mat, 'Bright', 2.6), ''), ''), '', out.MP_EMISSIVE_COLOR)
    finish(mat)

    mat = new_material('M_Scorch', material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
    attach(custom(mat, SCORCH, FLOAT1, {'UV': uv(mat), 'P': world(mat), 'Noise': noise(mat)}), '', out.MP_OPACITY)
    attach(node(mat, unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0.012, 0.010, 0.009, 1)), '', out.MP_BASE_COLOR)
    attach(node(mat, unreal.MaterialExpressionConstant, r=0.95), '', out.MP_ROUGHNESS)
    finish(mat)

    mat = new_material('M_Ghost', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, used_with_nanite=False)
    colour = node(mat, unreal.MaterialExpressionVectorParameter, parameter_name='Colour', default_value=unreal.LinearColor(0.15, 0.9, 0.55, 1))
    rim = custom(mat, 'return 0.35 + 1.6 * pow(1 - saturate(dot(N, V)), 2) + 0.25 * step(0.86, frac(P.z / 60 - T * 0.4));', FLOAT1, {
        'N': node(mat, unreal.MaterialExpressionVertexNormalWS), 'V': node(mat, unreal.MaterialExpressionCameraVectorWS), 'P': world(mat), 'T': node(mat, unreal.MaterialExpressionTime)})
    attach(times(mat, colour, '', rim, ''), '', out.MP_EMISSIVE_COLOR)
    attach(node(mat, unreal.MaterialExpressionConstant, r=0.42), '', out.MP_OPACITY)
    finish(mat)


def fog():
    mat = new_material('M_Fog', material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_BLOOM)
    scene = node(mat, unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    n = custom(mat, FOG, FLOAT3, {
        'P': world(mat), 'Scene': (scene, 'Color'), 'Across': number(mat, 'Across', 51200),
        'Sight': node(mat, unreal.MaterialExpressionTextureObjectParameter, parameter_name='Sight', texture=assets.load_asset('/Engine/EngineResources/WhiteSquareTexture'), sampler_type=kinds.SAMPLERTYPE_COLOR),
    })
    attach(n, '', out.MP_EMISSIVE_COLOR)
    finish(mat)


lines = []
for job in (flipbooks, shapes, ground_marks, fog):
    try:
        job()
        lines.append(f'{job.__name__}: made')
    except Exception:
        lines.append(f'{job.__name__}: ' + traceback.format_exc())
REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
