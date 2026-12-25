"""Imports the seabed textures and builds the ground and water materials.

    UnrealEditor-Cmd.exe Brinefall.uproject -run=pythonscript -script="tools/ue/make_ground.py"
"""
import pathlib
import traceback

import unreal

SOURCE = pathlib.Path('M:/GameDev/Brinefall/art-out/ground')
REPORT = pathlib.Path('M:/GameDev/Brinefall/Brinefall/Saved/make_ground.txt')
FOLDER = '/Game/Art/Ground'
tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.EditorAssetLibrary
graph = unreal.MaterialEditingLibrary
out = unreal.MaterialProperty
FLOAT1, FLOAT2, FLOAT3 = (getattr(unreal.CustomMaterialOutputType, f'CMOT_FLOAT{i}') for i in (1, 2, 3))

# Heights decide which surface wins where two meet, so sand settles into cracks instead of fading over them.
SEABED = '''
float2 uv = P.xy / 1200;
float2 far = P.yx / 5300;
// Two readings, turned and scaled apart and swapped in broad patches, so that no pattern shows up twice in a row.
float2 other = float2(0.819 * uv.x - 0.574 * uv.y, 0.574 * uv.x + 0.819 * uv.y) * 0.71 + 0.37;
float swap = smoothstep(0.32, 0.62, Texture2DSample(SandC, SandCSampler, P.xy / 7900 + 0.2).a);
#define BOTH(T, S) lerp(Texture2DSample(T, S, uv), Texture2DSample(T, S, other), swap)
float4 c0 = BOTH(SandC, SandCSampler), n0 = BOTH(SandN, SandNSampler);
float4 c1 = BOTH(SaltC, SaltCSampler), n1 = BOTH(SaltN, SaltNSampler);
float4 c2 = BOTH(MudC, MudCSampler), n2 = BOTH(MudN, MudNSampler);
// Pools only gather in some places, so the dark spots in the mud don't line up in rows.
float pool = 1 - smoothstep(0.0, 0.2, c2.a);
float gather = smoothstep(0.5, 0.72, Texture2DSample(SandC, SandCSampler, P.yx / 3100 + 0.6).a);
c2.rgb = lerp(c2.rgb, float3(0.098, 0.074, 0.049) * (0.85 + 0.5 * c0.a), pool * (1 - 0.75 * gather));
n2.b = lerp(n2.b, 0.55, pool * (1 - gather));
// Rock is laid on from three sides, so it never smears down a slope.
float3 face = pow(abs(N), 5);
face /= dot(face, 1);
#define ROUND(T, S) (Texture2DSample(T, S, float2(P.y, -P.z) / 900) * face.x + Texture2DSample(T, S, float2(P.x, -P.z) / 900) * face.y + Texture2DSample(T, S, P.xy / 900) * face.z)
float4 c3 = ROUND(RockC, RockCSampler), n3 = ROUND(RockN, RockNSampler);
float4 w = float4((1 - V.r) * (1 - V.g) * (1 - V.b), V.r * (1 - V.g) * (1 - V.b), V.g * (1 - V.b), V.b);
float4 h = w + float4(c0.a, c1.a, c2.a, c3.a) * 0.45 * step(0.01, w);
float top = max(max(h.x, h.y), max(h.z, h.w)) - 0.16;
w = max(h - top, 0);
w /= dot(w, 1);
float3 c = c0.rgb * w.x + c1.rgb * w.y + (c2.rgb * 1.25 + 0.018) * w.z + c3.rgb * w.w;
float4 n = n0 * w.x + n1 * w.y + n2 * w.z + n3 * w.w;
// A second, much larger reading of the sand hides the repeat from high up.
c *= 0.84 + 0.36 * Texture2DSample(SandC, SandCSampler, far).a;
float wet = saturate((WetLine - P.z) / 45);
c *= lerp(1, 0.66, wet);
Rough = lerp(n.b, min(n.b, 0.22 + 0.3 * n.b), wet);
Shade = n.a;
float2 xy = (n.rg * 2 - 1) * lerp(1, 0.6, wet);
Bumps = float3(xy, sqrt(saturate(1 - dot(xy, xy))));
return c;
'''

WAVES = '''
float2 slope = 0;
float2 p = P.xy / 100;
float2 dirs[6] = {float2(0.9, 0.44), float2(0.55, -0.83), float2(-0.3, 0.95), float2(0.99, -0.1), float2(-0.72, -0.69), float2(0.2, 0.98)};
float sizes[6] = {7.3, 4.1, 2.3, 1.27, 0.71, 0.43};
for (int i = 0; i < 6; i++)
{
	float k = 6.2832 / sizes[i];
	p += slope * 0.35;
	slope += dirs[i] * cos(dot(dirs[i], p) * k + T * sqrt(9.8 * k)) * 0.038;
}
return normalize(float3(-slope, 1));
'''


# Clear at the edge, where foam laps over the sand, and deep teal further out. The game hands over the height of the ground.
SEA = '''
float2 cell = P.xy / 400;
float2 off = max(0, max(-cell, cell - 128));
float ground = Texture2DSampleLevel(Depth, DepthSampler, saturate(cell / 128), 0).r + min(max(off.x, off.y) * 0.16, 5);
float d = P.z / 100 - ground;
float n = Texture2DSample(Noise, NoiseSampler, P.xy / 2300 + T * 0.006).a;
float m = Texture2DSample(Noise, NoiseSampler, P.yx / 870 - T * 0.012).a;
// Long lines of foam run up the shore, broken up by the noise.
float lap = 0.5 + 0.5 * sin(d * 8 + T * 1.1 + n * 6);
float foam = (1 - smoothstep(0.1, 1.1, d)) * smoothstep(0.55, 0.95, lap * 0.6 + m * 0.65);
foam = max(foam, (1 - smoothstep(0.02, 0.22, d)) * smoothstep(0.15, 0.55, m + n * 0.3));
foam = max(foam, 0.5 * smoothstep(0.66, 0.8, n * 0.55 + m * 0.5) * smoothstep(1.0, 2.5, d));
foam = saturate(foam);
float deep = 1 - exp(-max(d, 0) * 0.5);
Cover = max(deep * 0.72, foam * 0.9);
Rough = lerp(0.07, 0.75, foam);
float3 body = lerp(float3(0.09, 0.24, 0.21), float3(0.012, 0.085, 0.10), deep) * (0.8 + 0.4 * n);
return lerp(body, 0.72, foam);
'''


def texture(path):
    task = unreal.AssetImportTask()
    task.filename = str(path)
    task.destination_path = FOLDER
    task.destination_name = path.stem
    task.automated = task.replace_existing = task.save = True
    tools.import_asset_tasks([task])
    tex = assets.load_asset(f'{FOLDER}/{path.stem}')
    tex.set_editor_property('srgb', path.stem.endswith('_C'))
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
    assets.save_loaded_asset(tex)
    return tex


def new_material(name):
    path = f'{FOLDER}/{name}'
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        graph.delete_all_material_expressions(mat)
        return mat
    return tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())


def node(mat, cls, x, y, **values):
    n = graph.create_material_expression(mat, cls, x, y)
    for key, value in values.items():
        n.set_editor_property(key, value)
    return n


def custom(mat, code, kind, inputs, extra=()):
    n = node(mat, unreal.MaterialExpressionCustom, -300, 0, code=code, output_type=kind)
    wires = []
    for name in inputs:
        wire = unreal.CustomInput()
        wire.set_editor_property('input_name', name)
        wires.append(wire)
    n.set_editor_property('inputs', wires)
    more = []
    for name, output in extra:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', name)
        o.set_editor_property('output_type', output)
        more.append(o)
    n.set_editor_property('additional_outputs', more)
    for name, (source, pin) in inputs.items():
        if not graph.connect_material_expressions(source, pin, n, name):
            raise RuntimeError(f'could not connect {name}')
    return n


def attach(n, pin, prop):
    if not graph.connect_material_property(n, pin, prop):
        raise RuntimeError(f'could not connect {pin} to {prop}')


def seabed():
    mat = new_material('M_Seabed')
    inputs = {
        'P': (node(mat, unreal.MaterialExpressionWorldPosition, -900, -300), ''),
        'V': (node(mat, unreal.MaterialExpressionVertexColor, -900, -200), ''),
        'N': (node(mat, unreal.MaterialExpressionVertexNormalWS, -900, -400), ''),
        'WetLine': (node(mat, unreal.MaterialExpressionScalarParameter, -900, -100, parameter_name='WetLine', default_value=-150.0), ''),
    }
    for i, layer in enumerate(('Sand', 'Salt', 'Mud', 'Rock')):
        for j, kind in enumerate('CN'):
            tex = texture(SOURCE / f'T_{layer}_{kind}.png')
            sampler = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if kind == 'C' else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
            inputs[layer + kind] = (node(mat, unreal.MaterialExpressionTextureObject, -900, i * 200 + j * 100, texture=tex, sampler_type=sampler), '')
    n = custom(mat, SEABED, FLOAT3, inputs, (('Bumps', FLOAT3), ('Rough', FLOAT1), ('Shade', FLOAT1)))
    attach(n, 'return', out.MP_BASE_COLOR)
    attach(n, 'Bumps', out.MP_NORMAL)
    attach(n, 'Rough', out.MP_ROUGHNESS)
    attach(n, 'Shade', out.MP_AMBIENT_OCCLUSION)
    graph.recompile_material(mat)
    assets.save_loaded_asset(mat)


def water():
    mat = new_material('M_Water')
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
    waves = custom(mat, WAVES, FLOAT3, {
        'P': (node(mat, unreal.MaterialExpressionWorldPosition, -900, 0), ''),
        'T': (node(mat, unreal.MaterialExpressionTime, -900, 100), ''),
    })
    attach(waves, '', out.MP_NORMAL)
    sea = custom(mat, SEA, FLOAT3, {
        'P': (node(mat, unreal.MaterialExpressionWorldPosition, -900, 500), ''),
        'T': (node(mat, unreal.MaterialExpressionTime, -900, 600), ''),
        'Depth': (node(mat, unreal.MaterialExpressionTextureObjectParameter, -900, 700, parameter_name='Depth', texture=assets.load_asset('/Engine/EngineResources/Black'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ''),
        'Noise': (node(mat, unreal.MaterialExpressionTextureObject, -900, 800, texture=assets.load_asset(f'{FOLDER}/T_Mud_C'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ''),
    }, (('Rough', FLOAT1), ('Cover', FLOAT1)))
    attach(sea, 'return', out.MP_BASE_COLOR)
    attach(sea, 'Rough', out.MP_ROUGHNESS)
    attach(sea, 'Cover', out.MP_OPACITY)
    attach(node(mat, unreal.MaterialExpressionConstant, -300, 260, r=0.5), '', out.MP_SPECULAR)
    body = node(mat, unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 0, 400)
    # Per centimetre: clear enough to see the seabed through the first metre or two.
    for pin, value in (('ScatteringCoefficients', (0.0006, 0.0022, 0.0021)), ('AbsorptionCoefficients', (0.0062, 0.0014, 0.0013))):
        c = node(mat, unreal.MaterialExpressionConstant3Vector, -300, 400, constant=unreal.LinearColor(*value, 1))
        if not graph.connect_material_expressions(c, '', body, pin):
            raise RuntimeError(f'could not connect {pin}')
    graph.recompile_material(mat)
    assets.save_loaded_asset(mat)


lines = []
for job in (seabed, water):
    try:
        job()
        lines.append(f'{job.__name__}: made')
    except Exception:
        lines.append(f'{job.__name__}: ' + traceback.format_exc())
REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
