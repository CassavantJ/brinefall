"""Imports the sounds and music that tools/audio makes.

    sh tools/ue/run.sh import_sounds
"""
import pathlib
import traceback

import unreal

SOURCE = pathlib.Path('M:/GameDev/Brinefall/art-out/audio')
REPORT = pathlib.Path('M:/GameDev/Brinefall/Brinefall/Saved/import_sounds.txt')
FOLDER = '/Game/Art/Audio'

lines = []
try:
    tasks = []
    for path in sorted(SOURCE.glob('*.wav')):
        task = unreal.AssetImportTask()
        task.filename = str(path)
        task.destination_path = FOLDER
        task.destination_name = path.stem
        task.automated = task.replace_existing = True
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    seconds = 0
    for task in tasks:
        wave = unreal.EditorAssetLibrary.load_asset(f'{FOLDER}/{task.destination_name}')
        loops = task.destination_name.startswith('M_') or task.destination_name in ('S_Wind', 'S_Sea')
        wave.set_editor_property('looping', loops)
        if loops:
            # Silent layers have to keep their place in the bar.
            wave.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
            wave.set_editor_property('compression_quality', 60)
        unreal.EditorAssetLibrary.save_loaded_asset(wave)
        seconds += wave.get_editor_property('duration')
    lines.append(f'{len(tasks)} sounds, {seconds:.0f} seconds: made')
except Exception:
    lines.append(traceback.format_exc())
REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
