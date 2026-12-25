"""Runs Blender on several assets at once, without swamping the machine.

    python tools/render.py preview anvil cutter    art-out/<name>_close.png and _game.png, and a sheet of them all
    python tools/render.py export anvil cutter     textures and meshes in art-out/export
    python tools/render.py icon anvil cutter       its picture for the build buttons, in art-out/icons (or --stale)
    python tools/render.py export --stale          every asset whose file, or the exporter itself, is newer than its export

Slots are shared between every copy of this script, so any number can run together. Previews end
by printing the path of one contact sheet: look at that before opening single pictures.
"""
import concurrent.futures
import msvcrt
import os
import pathlib
import re
import subprocess
import sys
import time

root = pathlib.Path(__file__).resolve().parents[1]
BLENDER = 'M:/Blender/app/blender.exe'
SLOTS = {'preview': 4, 'export': 2, 'icon': 2}


def slot(kind):
    """Waits for a free slot. Windows lets go of it if this program dies."""
    while True:
        for i in range(SLOTS[kind]):
            f = open(root / f'build/{kind}-slot-{i}', 'a+')
            f.seek(0)
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                return f
            except OSError:
                f.close()
        time.sleep(0.4)


def run(kind, name):
    script = root / f'tools/blender/units/{name}.py'
    if not script.exists():
        return f'{name}: there is no {script}'
    args = {
        'preview': [str(script), '--', str(root / 'art-out')],
        'export': [str(root / 'tools/blender/export.py'), '--', name, str(root / 'art-out/export')],
        'icon': [str(root / 'tools/blender/icon.py'), '--', name, str(root / 'art-out/icons')],
    }[kind]
    with slot(kind):
        began = time.time()
        done = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = done.stdout + done.stderr
    (root / f'build/{kind}-{name}.txt').write_text(text, encoding='utf-8')
    if done.returncode or 'Traceback' in text:
        return f'{name} FAILED\n' + text[text.find('Traceback'):][:1800]
    facts = re.findall(r'^(?:FACES|EXPORTED|ICON).*', text, re.M)
    return f"{facts[0] if facts else name} ({time.time() - began:.0f} s)"


def sheet(names):
    from PIL import Image

    shots = [(root / f'art-out/{n}_close.png', root / f'art-out/{n}_game.png') for n in names]
    shots = [s for s in shots if s[0].exists() and s[1].exists()]
    if not shots:
        return
    wide, high = 640, 401
    page = Image.new('RGB', (wide * 2, high * len(shots)))
    for i, pair in enumerate(shots):
        for j, path in enumerate(pair):
            page.paste(Image.open(path).convert('RGB').resize((wide, high)), (j * wide, i * high))
    path = root / f'art-out/sheet-{names[0]}-{len(names)}.png'
    page.save(path)
    print('SHEET', path)


def stale(kind):
    tool = (root / f'tools/blender/{kind}.py').stat().st_mtime
    for script in sorted((root / 'tools/blender/units').glob('*.py')):
        name = script.stem.title().replace('_', '')
        made = root / (f'art-out/export/{name}.json' if kind == 'export' else f'art-out/icons/I_{name}.png')
        if kind == 'icon' and 'import scenery' in script.read_text(encoding='utf-8'):
            continue  # Nobody builds rocks.
        if not made.exists() or made.stat().st_mtime < max(script.stat().st_mtime, tool):
            yield script.stem


kind, *names = sys.argv[1:]
if names == ['--stale']:
    names = list(stale(kind))
(root / 'build').mkdir(exist_ok=True)
(root / 'art-out/export').mkdir(parents=True, exist_ok=True)
with concurrent.futures.ThreadPoolExecutor(SLOTS[kind]) as pool:
    for line in pool.map(lambda n: run(kind, n), names):
        print(line, flush=True)
if kind == 'preview':
    sheet(names)
