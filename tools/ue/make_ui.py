"""Imports the interface's pictures and builds the materials that draw its panels, bars, gauges and shades.

    sh tools/ue/run.sh make_ui

The materials work out their own size in pixels, so one of them draws a sharp panel of any size. Their settings
live in Game/BrineHudDraw.cpp. The colour they are drawn with is the accent; its alpha is the opacity, or how full a bar is.
"""
import pathlib
import traceback

import unreal

SOURCE = pathlib.Path('M:/GameDev/Brinefall/art-out/ui')
REPORT = pathlib.Path('M:/GameDev/Brinefall/Brinefall/Saved/make_ui.txt')
FOLDER = '/Game/Art/Ui'
tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.EditorAssetLibrary
graph = unreal.MaterialEditingLibrary
out = unreal.MaterialProperty
kinds = unreal.MaterialSamplerType
FLOAT1, FLOAT3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3

# Size in pixels, the position in it, and the distance to an outline with cut corners (top left, top right, bottom right, bottom left).
OUTLINE = '''
float2 size = 1.0 / max(float2(length(float2(ddx(UV.x), ddy(UV.x))), length(float2(ddx(UV.y), ddy(UV.y)))), 1e-6);
float2 p = UV * size;
float2 h = size * 0.5;
float2 q = abs(p - h) - h;
float2 side = step(h, p);
float cut = lerp(lerp(Cuts.x, Cuts.y, side.x), lerp(Cuts.w, Cuts.z, side.x), side.y) * Scale;
float d = max(max(q.x, q.y), cut > 0 ? (q.x + q.y + cut) * 0.70711 : -1e5);
float grain = frac(sin(dot(floor(p), float2(12.9898, 78.233))) * 43758.5453) - 0.5;
'''

PANEL = OUTLINE + '''
if (Soft > 0)
{
	float fall = saturate(-d / (2 * Soft * Scale));
	Cover = fall * fall * (3 - 2 * fall) * Tint.a;
	return Tint.rgb;
}
float4 fill = lerp(Top, Bottom, UV.y);
fill.rgb += grain * Grain;
float glow = exp(d / max(GlowWide * Scale, 0.01)) * Glow;
fill.rgb += Tint.rgb * glow;
fill.a = saturate(fill.a + glow * 0.6);
fill.rgb += Tint.rgb * Gloss * pow(saturate(1 - UV.y * 1.9), 2);
float along = (p.x + p.y * 0.6) / (size.x + size.y * 0.6);
float beam = (along - frac(T * 0.4) * 1.9 + 0.35) * 8;
fill.rgb += Tint.rgb * Sheen * exp(-beam * beam);
fill.rgb += Tint.rgb * Hatch * step(0.5, frac((p.x + p.y) / (16 * Scale) - T * 0.35));
float width = LineWide * Scale;
float rim = saturate(d + width + 0.5) * LineAlpha * (1 - 0.5 * UV.y);
float mark = max(step(p.x, MarkLeft * Scale), step(size.y - p.y, MarkBottom * Scale));
float3 colour = lerp(fill.rgb, Tint.rgb, rim);
float solid = lerp(fill.a, 1, rim);
colour = lerp(colour, Tint.rgb, mark);
Cover = max(solid, mark) * saturate(0.5 - d) * Tint.a;
return colour;
'''

BAR = OUTLINE + '''
float edge = 1.0 * Scale;
float2 inner = (p - edge) / max(size - 2 * edge, 1);
float within = all(inner > 0) && all(inner < 1);
float on = saturate((Tint.a - inner.x) * size.x + 0.5) * within;
float gap = Step > 0 ? step(frac(inner.x * (size.x - 2 * edge) / (Step * Scale)), 1.3 / Step) * step(0.01, inner.x) : 0;
float3 full = Tint.rgb * lerp(1.15, 0.62, inner.y) + 0.22 * smoothstep(0.42, 0.0, inner.y) * Tint.rgb;
full += Tint.rgb * 0.9 * exp(-abs(inner.x - Tint.a) * size.x / (2.5 * Scale));
float3 none = Tint.rgb * 0.055 + 0.004;
float3 colour = lerp(none, full, on * (1 - gap * 0.72));
Cover = lerp(0.8, 1, on) * saturate(0.5 - d);
return within ? colour : float3(0.002, 0.004, 0.005);
'''

SWEEP = OUTLINE + '''
float2 c = UV * 2 - 1;
float turn = atan2(c.x, -c.y) / 6.2831853;
turn = turn < 0 ? turn + 1 : turn;
float left = saturate((turn - Tint.a) * 200);
float hand = exp(-abs(turn - Tint.a) * length(c) * size.x * 1.1 / Scale) * step(0.002, Tint.a);
Cover = max(left * 0.74, hand) * saturate(0.5 - d);
return lerp(float3(0.002, 0.008, 0.011), Tint.rgb, hand);
'''

# The coming tide, from now at the left. Levels holds how high the water stands, from 0 to 1.
TIDE = OUTLINE + '''
float x = p.x / Scale;
float level = Texture2DSampleLevel(Levels, LevelsSampler, float2(UV.x * 0.984 + 0.008, 0.5), 0).r;
float rough = smoothstep(0.02, 0.3, level);
float wave = (sin(x * 0.11 + T * 1.9) + sin(x * 0.047 - T * 1.2) + 0.6 * sin(x * 0.23 + T * 2.7)) * (0.35 + 1.1 * rough) * Scale;
float high = size.y * (1 - (0.13 + level * 0.76)) + wave;
float below = p.y - high;
float wet = saturate(below + 0.5);
float deep = saturate(below / (44 * Scale));
float3 water = lerp(float3(0.10, 0.60, 0.64), float3(0.004, 0.105, 0.17), pow(deep, 0.6));
float light = sin(x * 0.19 + p.y / Scale * 0.12 + T * 0.9) * sin(x * 0.071 - p.y / Scale * 0.2 - T * 0.7);
water += float3(0.10, 0.34, 0.33) * pow(saturate(light), 3) * (1 - deep);
water = lerp(water, water * float3(1.0, 1.25, 1.3) + 0.01, smoothstep(0.85, 1.0, level));
float3 air = lerp(float3(0.006, 0.014, 0.018), float3(0.060, 0.050, 0.034), UV.y * UV.y);
air += 0.05 * step(frac(x / Tick), 1.2 / Tick) * step(0.72, UV.y);
float3 colour = lerp(air, water, wet) + grain * 0.006;
colour += float3(0.62, 0.92, 0.92) * exp(-abs(below) / (0.9 * Scale)) * (0.35 + 0.65 * rough);
// Now.
colour = lerp(colour, Tint.rgb, saturate(1.5 - abs(p.x - 1.5 * Scale) / Scale));
colour += Tint.rgb * 0.35 * exp(-p.x / (9 * Scale));
Cover = saturate(0.5 - d) * Tint.a;
return colour;
'''

ART = OUTLINE + '''
float2 at = lerp(Rect.xy, Rect.zw, UV);
float3 c = Texture2DSample(Picture, PictureSampler, at).rgb;
c = lerp(dot(c, float3(0.3, 0.59, 0.11)).xxx, c, Colour);
float3 dark = float3(0.003, 0.010, 0.013);
c = lerp(c, dark, smoothstep(1 - FadeLow, 1, UV.y) * 0.97);
c = lerp(c, dark, (1 - smoothstep(0, FadeHigh, UV.y)) * 0.8);
c = lerp(c, dark, (1 - smoothstep(0, max(FadeLeft, 0.0001), UV.x)) * 0.97 * step(0.001, FadeLeft));
Cover = saturate(0.5 - d) * Tint.a * (1 - smoothstep(1 - max(FadeLow, 0.001) * 0.7, 1, UV.y) * step(0.002, FadeLow));
return c * Tint.rgb;
'''

SHADE = '''
float a = Flat;
a = 1 - (1 - a) * (1 - Left * pow(1 - smoothstep(0, LeftWide, UV.x), 1.15));
a = 1 - (1 - a) * (1 - Low * smoothstep(1 - LowHigh, 1, UV.y));
a = 1 - (1 - a) * (1 - High * (1 - smoothstep(0, HighHigh, UV.y)));
a = 1 - (1 - a) * (1 - Round * smoothstep(0.55, 1.35, length((UV - 0.5) * 2)));
float2 off = (UV - Spot.xy) * Spot.zw;
a = 1 - (1 - a) * (1 - SpotDark * exp(-dot(off, off)));
float grain = frac(sin(dot(floor(UV * 2048), float2(12.9898, 78.233))) * 43758.5453) - 0.5;
Cover = saturate(a + grain * 0.012) * Tint.a;
return Tint.rgb;
'''

# A strip that fades out at its ends, with a bright line along each side.
BEAM = '''
float x = Both > 0.5 ? 1 - abs(UV.x * 2 - 1) : 1 - UV.x;
float fade = smoothstep(0, 0.75, x);
float high = 1.0 / max(abs(ddy(UV.y)), 1e-6);
float line1 = saturate(1.5 - UV.y * high / Scale) + saturate(1.5 - (1 - UV.y) * high / Scale);
float body = lerp(1, 0.6, abs(UV.y * 2 - 1));
Cover = saturate(fade * (Body * body + line1 * Lines)) * Tint.a;
return lerp(Dark.rgb, Tint.rgb, saturate(Bright + line1 * Lines));
'''

MAP = OUTLINE + '''
float3 c = Texture2DSample(Picture, PictureSampler, UV).rgb;
c = pow(saturate(c), 0.94) * 1.18;
float2 cell = abs(frac(UV * 8 + 0.5) - 0.5) * size / 8;
c += float3(0.03, 0.05, 0.05) * saturate(1.0 - min(cell.x, cell.y) / Scale) * 0.55;
c *= 1 - 0.38 * smoothstep(-16 * Scale, 0, d);
Cover = saturate(0.5 - d) * Tint.a;
return c * Tint.rgb;
'''


def new_material(name):
    path = f'{FOLDER}/{name}'
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        graph.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('material_domain', unreal.MaterialDomain.MD_UI)
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    return mat


def node(mat, cls, **values):
    n = graph.create_material_expression(mat, cls, -600, 0)
    for key, value in values.items():
        n.set_editor_property(key, value)
    return n


def wire(a, pin, b, to):
    if not graph.connect_material_expressions(a, pin, b, to):
        raise RuntimeError(f'could not connect {to}')


def build(name, code, numbers=(), vectors=(), textures=()):
    """A material that is one piece of shader code, with these parameters."""
    mat = new_material(name)
    inputs = {'UV': (node(mat, unreal.MaterialExpressionTextureCoordinate), ''), 'T': (node(mat, unreal.MaterialExpressionTime), '')}
    colour = node(mat, unreal.MaterialExpressionVertexColor)
    both = node(mat, unreal.MaterialExpressionAppendVector)
    wire(colour, '', both, 'A')
    wire(colour, 'A', both, 'B')
    inputs['Tint'] = (both, '')
    for key in numbers:
        inputs[key] = (node(mat, unreal.MaterialExpressionScalarParameter, parameter_name=key, default_value=1.0 if key == 'Scale' else 0.0), '')
    for key in vectors:
        v = node(mat, unreal.MaterialExpressionVectorParameter, parameter_name=key, default_value=unreal.LinearColor(0, 0, 0, 0))
        four = node(mat, unreal.MaterialExpressionAppendVector)
        wire(v, '', four, 'A')
        wire(v, 'A', four, 'B')
        inputs[key] = (four, '')
    for key, picture, kind in textures:
        inputs[key] = (node(mat, unreal.MaterialExpressionTextureObjectParameter, parameter_name=key, texture=assets.load_asset(picture), sampler_type=kind), '')
    n = node(mat, unreal.MaterialExpressionCustom, code=code, output_type=FLOAT3)
    wires = []
    for key in inputs:
        w = unreal.CustomInput()
        w.set_editor_property('input_name', key)
        wires.append(w)
    n.set_editor_property('inputs', wires)
    cover = unreal.CustomOutput()
    cover.set_editor_property('output_name', 'Cover')
    cover.set_editor_property('output_type', FLOAT1)
    n.set_editor_property('additional_outputs', [cover])
    for key, (source, pin) in inputs.items():
        wire(source, pin, n, key)
    for pin, prop in (('return', out.MP_EMISSIVE_COLOR), ('Cover', out.MP_OPACITY)):
        if not graph.connect_material_property(n, pin, prop):
            raise RuntimeError(f'could not connect {pin}')
    graph.recompile_material(mat)
    assets.save_loaded_asset(mat)


def pictures():
    tasks = []
    for path in sorted(SOURCE.glob('[GEFBHTM]_*.png')):
        task = unreal.AssetImportTask()
        task.filename = str(path)
        task.destination_path = FOLDER
        task.destination_name = path.stem
        task.automated = task.replace_existing = True
        tasks.append(task)
    tools.import_asset_tasks(tasks)
    for task in tasks:
        tex = assets.load_asset(f'{FOLDER}/{task.destination_name}')
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        tex.set_editor_property('never_stream', True)
        tex.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
        assets.save_loaded_asset(tex)
    return len(tasks)


lines = []
try:
    lines.append(f'{pictures()} pictures')
    white = '/Engine/EngineResources/WhiteSquareTexture'
    colour = [('Picture', white, kinds.SAMPLERTYPE_COLOR)]
    build('M_Panel', PANEL, ('Scale', 'Soft', 'Grain', 'Glow', 'GlowWide', 'Gloss', 'Sheen', 'Hatch', 'LineWide', 'LineAlpha', 'MarkLeft', 'MarkBottom'), ('Cuts', 'Top', 'Bottom'))
    build('M_Bar', BAR, ('Scale', 'Step'), ('Cuts',))
    build('M_Sweep', SWEEP, ('Scale',), ('Cuts',))
    build('M_Tide', TIDE, ('Scale', 'Tick'), ('Cuts',), [('Levels', '/Game/Art/Effects/T_Smoke', kinds.SAMPLERTYPE_LINEAR_COLOR)])
    build('M_Art', ART, ('Scale', 'Colour', 'FadeLow', 'FadeHigh', 'FadeLeft'), ('Cuts', 'Rect'), colour)
    build('M_Shade', SHADE, ('Flat', 'Left', 'LeftWide', 'Low', 'LowHigh', 'High', 'HighHigh', 'Round', 'SpotDark'), ('Spot',))
    build('M_Beam', BEAM, ('Scale', 'Both', 'Body', 'Lines', 'Bright'), ('Dark',))
    build('M_Map', MAP, ('Scale',), ('Cuts',), colour)
    lines.append('8 materials')
except Exception:
    lines.append(traceback.format_exc())
REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
