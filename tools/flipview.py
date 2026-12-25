"""Shows the flipbooks as the game will: decoded, over sand, in one picture.

    python tools/flipview.py      writes art-out/effects/preview.png
"""
import pathlib

from PIL import Image, ImageChops

folder = pathlib.Path(__file__).resolve().parents[1] / 'art-out/effects'
SAND = (0.42, 0.33, 0.22)
page = Image.new('RGB', (512 * 3, 512))
for i, name in enumerate(('Blast', 'Smoke', 'Fire')):
    # One channel at a time: resizing them together divides colour by coverage.
    sheet = Image.merge('RGBA', [c.resize((1024, 1024)) for c in Image.open(folder / f'T_{name}.png').split()])
    # Every other frame of every other row is plenty.
    tiles = Image.new('RGBA', (512, 512))
    for row in range(4):
        for column in range(4):
            tiles.paste(sheet.crop((column * 256, row * 256, column * 256 + 128, row * 256 + 128)), (column * 128, row * 128))
    *light, cover = tiles.split()
    shown = []
    for channel, sand in zip(light, SAND):
        # Halved while adding, so bright fire doesn't clip before the gamma.
        fire = channel.point([min(255, round((v / 255) ** 2 * 8 * 127)) for v in range(256)])
        ground = cover.point([round((1 - v / 255) * sand * 127) for v in range(256)])
        shown.append(ImageChops.add(fire, ground).point([round(min(1, v / 127) ** (1 / 2.2) * 255) for v in range(256)]))
    page.paste(Image.merge('RGB', shown), (i * 512, 0))
page.save(folder / 'preview.png')
print(folder / 'preview.png')
