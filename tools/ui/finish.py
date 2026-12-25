"""Lays a soft shadow under each rendered console, ready for import.

    python tools/ui/finish.py
"""
import pathlib

from PIL import Image, ImageChops, ImageFilter

folder = pathlib.Path(__file__).resolve().parents[2] / 'art-out/ui'
made = 0
for path in sorted((folder / 'raw').glob('F_*.png')):
    piece = Image.open(path).convert('RGBA')
    alpha = piece.getchannel('A')
    near = ImageChops.offset(alpha.filter(ImageFilter.GaussianBlur(7)), 2, 5).point(lambda v: v * 0.62)
    far = ImageChops.offset(alpha.filter(ImageFilter.GaussianBlur(20)), 0, 8).point(lambda v: v * 0.42)
    # Offsetting wraps round, so clear what came back in at the other side.
    for shade in (near, far):
        shade.paste(0, (0, 0, shade.width, 12))
    out = Image.new('RGBA', piece.size, (1, 3, 4, 0))
    out.putalpha(ImageChops.lighter(near, far))
    out.alpha_composite(piece)
    out.save(folder / path.name)
    made += 1
print(made, 'consoles')
