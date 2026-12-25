"""Draws the program's icon and the picture shown while it starts. Needs PIL.

    python -X utf8 tools/make_brand.py [picture of a base for the start picture]
"""
import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / 'Brinefall'


def icon(size=1024):
    """A salt crystal standing in the returning water."""
    art = Image.new('RGBA', (size, size))
    draw = ImageDraw.Draw(art)
    s = size / 100
    draw.rounded_rectangle((3 * s, 3 * s, 97 * s, 97 * s), 20 * s, fill=(9, 28, 33, 255), outline=(66, 122, 124, 255), width=int(2 * s))
    top, bottom, left, right = (50, 13), (50, 88), (29, 36), (71, 36)
    low_left, low_right, middle = (35, 82), (65, 82), (50, 42)
    for corners, colour in (
        ((top, left, middle), (240, 252, 250)), ((top, middle, right), (176, 226, 224)),
        ((left, low_left, bottom, middle), (120, 196, 196)), ((middle, bottom, low_right, right), (62, 138, 144)),
    ):
        draw.polygon([(x * s, y * s) for x, y in corners], fill=colour + (255,))
    mask = Image.new('L', art.size)
    ImageDraw.Draw(mask).rounded_rectangle((5 * s, 5 * s, 95 * s, 95 * s), 18 * s, fill=255)
    for level, tall, shift, colour in ((63, 4.5, 0.4, (19, 120, 138, 205)), (74, 3.5, 2.6, (10, 74, 92, 235))):
        sea = Image.new('RGBA', art.size)
        edge = [(x * s, (level + tall * math.sin(x / 100 * math.tau * 1.5 + shift)) * s) for x in range(0, 101)]
        ImageDraw.Draw(sea).polygon(edge + [(size, size), (0, size)], fill=colour)
        ImageDraw.Draw(sea).line(edge, fill=(214, 246, 242, 255), width=int(1.6 * s))
        art = Image.composite(Image.alpha_composite(art, sea), art, mask)
    return art


def splash(picture, wide=960, tall=540):
    back = Image.open(picture).convert('RGB').resize((wide, tall), Image.LANCZOS)
    back = ImageEnhance.Brightness(back.filter(ImageFilter.GaussianBlur(1.2))).enhance(0.62)
    shade = Image.new('L', (wide, 1))
    shade.putdata([int(235 * max(0, 1 - x / wide * 1.35)) for x in range(wide)])
    back.paste((7, 20, 24), mask=shade.resize((wide, tall)))
    draw = ImageDraw.Draw(back)
    font = lambda size: ImageFont.truetype('M:/UnrealEngine/UE_5.8/Engine/Content/Slate/Fonts/Roboto-Bold.ttf', size)
    draw.text((56, 200), 'BRINEFALL', font=font(76), fill=(244, 252, 250))
    draw.line((60, 296, 470, 296), fill=(150, 222, 216), width=2)
    draw.text((60, 312), 'The sea is coming back. Take what you can carry.', font=font(17), fill=(178, 200, 200))
    return back


drawn = icon()
(GAME / 'Build/Windows').mkdir(parents=True, exist_ok=True)
drawn.save(GAME / 'Build/Windows/Application.ico', sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
drawn.resize((512, 512), Image.LANCZOS).save(ROOT / 'art-out/icon.png')
if len(sys.argv) > 1:
    (GAME / 'Content/Splash').mkdir(parents=True, exist_ok=True)
    splash(sys.argv[1]).save(GAME / 'Content/Splash/Splash.bmp')
