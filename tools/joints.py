"""Writes how each model's parts join and move, from the exporter's sheets, for the game to read.

    python tools/joints.py
"""
import json
import pathlib

root = pathlib.Path(__file__).resolve().parents[1]
rows = []
for sheet in sorted((root / 'art-out/export').glob('*.json')):
    left = json.loads(sheet.read_text(encoding='utf-8'))['parts']
    names = []
    # Parents go first, whatever order the model listed them in.
    while left:
        part = next(p for p in left if p['parent'] is None or p['parent'] in names)
        left.remove(part)
        x, y, z = (round(v * 100, 2) for v in part['offset'])
        parent = names.index(part['parent']) if part['parent'] else -1
        names.append(part['part'])
        m = part.get('move') or {'kind': 'Still', 'axis': 0, 'amount': 0, 'rate': 0, 'phase': 0}
        # Unreal's y points the other way from Blender's.
        rows.append(f'\t{{TEXT("{sheet.stem}"), TEXT("{part["part"]}"), {parent}, FVector({x}, {-y + 0.0}, {z}), EMotion::{m["kind"]}, {m["axis"]}, {float(m["amount"])}f, {float(m["rate"])}f, {float(m["phase"])}f}},')
out = root / 'Brinefall/Source/Brinefall/View/Joints.inl'
text = '// Written by tools/joints.py from the exported models. Do not edit.\n' + '\n'.join(rows) + '\n'
if not out.exists() or out.read_text(encoding='utf-8') != text:
    out.write_text(text, encoding='utf-8', newline='\n')
print(len(rows), 'parts')
