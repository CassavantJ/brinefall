"""Imports the build buttons' pictures.

    sh tools/ue/run.sh import_icons
"""
import pathlib
import traceback

import unreal

SOURCE = pathlib.Path('M:/GameDev/Brinefall/art-out/icons')
REPORT = pathlib.Path('M:/GameDev/Brinefall/Brinefall/Saved/import_icons.txt')
FOLDER = '/Game/Art/Icons'

lines = []
try:
    tasks = []
    for path in sorted(SOURCE.glob('I_*.png')):
        task = unreal.AssetImportTask()
        task.filename = str(path)
        task.destination_path = FOLDER
        task.destination_name = path.stem
        task.automated = task.replace_existing = True
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for task in tasks:
        tex = unreal.EditorAssetLibrary.load_asset(f'{FOLDER}/{task.destination_name}')
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        tex.set_editor_property('never_stream', True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    lines.append(f'{len(tasks)} icons: made')
except Exception:
    lines.append(traceback.format_exc())
REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
