"""Draws the interface's symbols, faction emblems and mouse pointers.

    python tools/ui/shapes.py          art-out/ui/G_*.png, E_*.png and Brinefall/Content/Ui/Cursor*.png, and a sheet

Everything is white on nothing, so the game can colour it. Positions run from 0 to 100, y downwards.
"""
import math
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

root = pathlib.Path(__file__).resolve().parents[2]
FINE = 8


class Sheet:
    def __init__(self, size):
        self.size, self.k = size, size * FINE / 100
        self.image = Image.new('L', (size * FINE, size * FINE), 0)
        self.draw = ImageDraw.Draw(self.image)

    def at(self, points):
        return [(x * self.k, y * self.k) for x, y in points]

    def poly(self, *points, ink=255):
        self.draw.polygon(self.at(points), fill=ink)
        return self

    def box(self, x0, y0, x1, y1, ink=255):
        return self.poly((x0, y0), (x1, y0), (x1, y1), (x0, y1), ink=ink)

    def disc(self, x, y, r, ink=255):
        self.draw.ellipse([v * self.k for v in (x - r, y - r, x + r, y + r)], fill=ink)
        return self

    def ring(self, x, y, r, wide, ink=255):
        """A circle whose line lies inside the radius."""
        return self.arc(x, y, r, wide, 0, 360, ink)

    def arc(self, x, y, r, wide, start, stop, ink=255):
        steps = max(8, int(abs(stop - start) / 2))
        turn = [math.radians(start + (stop - start) * i / steps) for i in range(steps + 1)]
        outer = [(x + r * math.cos(a), y + r * math.sin(a)) for a in turn]
        inner = [(x + (r - wide) * math.cos(a), y + (r - wide) * math.sin(a)) for a in reversed(turn)]
        return self.poly(*outer, *inner, ink=ink)

    def line(self, *points, wide=8, ink=255, round=False):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            long = math.hypot(x1 - x0, y1 - y0) or 1
            nx, ny = -(y1 - y0) / long * wide / 2, (x1 - x0) / long * wide / 2
            self.poly((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny), ink=ink)
        for x, y in points if round else points[1:-1]:
            self.disc(x, y, wide / 2, ink)
        return self

    def spun(self, count, draw, start=0):
        """Repeats a drawing round the middle."""
        for i in range(count):
            one = Sheet(self.size)
            draw(one)
            turned = one.image.rotate(-(start + 360 * i / count), resample=Image.BICUBIC)
            self.image = ImageChops.lighter(self.image, turned)
        self.draw = ImageDraw.Draw(self.image)
        return self

    def cut(self, other):
        self.image = ImageChops.subtract(self.image, other.image)
        self.draw = ImageDraw.Draw(self.image)
        return self

    def add(self, other):
        self.image = ImageChops.lighter(self.image, other.image)
        self.draw = ImageDraw.Draw(self.image)
        return self

    def mask(self):
        return self.image.resize((self.size, self.size), Image.LANCZOS)


GLYPHS = {}


def glyph(draw):
    GLYPHS[draw.__name__.title().replace('_', '')] = draw
    return draw


@glyph
def crystal(s):
    s.poly((50, 4), (72, 34), (60, 94), (40, 94), (28, 34)).poly((22, 44), (32, 62), (34, 94), (18, 94), (10, 64)).poly((78, 44), (90, 64), (82, 94), (66, 94), (68, 62))
    s.line((50, 4), (50, 94), wide=3.5, ink=0).line((28, 34), (50, 42), (72, 34), wide=3.5, ink=0)


@glyph
def bolt(s):
    s.poly((60, 3), (18, 56), (45, 56), (36, 97), (82, 40), (54, 40))


@glyph
def clock(s):
    s.ring(50, 50, 44, 9).line((50, 24), (50, 52), (68, 62), wide=8, round=True)


@glyph
def gear(s):
    s.spun(8, lambda q: q.poly((42, 4), (58, 4), (63, 26), (37, 26))).disc(50, 50, 34).disc(50, 50, 15, 0)


@glyph
def home(s):
    s.poly((50, 8), (94, 48), (82, 48), (82, 90), (60, 90), (60, 60), (40, 60), (40, 90), (18, 90), (18, 48), (6, 48))


@glyph
def alarm(s):
    s.poly((50, 6), (97, 92), (3, 92)).poly((45, 36), (55, 36), (53, 66), (47, 66), ink=0).disc(50, 77, 5.5, 0)


@glyph
def attack(s):
    s.ring(50, 50, 36, 8)
    for a in range(4):
        x, y = [(50, 2), (98, 50), (50, 98), (2, 50)][a]
        s.line((x, y), (50 + (x - 50) * 0.42, 50 + (y - 50) * 0.42), wide=8)
    s.disc(50, 50, 6)


@glyph
def stop(s):
    s.poly((32, 6), (68, 6), (94, 32), (94, 68), (68, 94), (32, 94), (6, 68), (6, 32)).box(32, 32, 68, 68, ink=0)


@glyph
def unload(s):
    s.line((10, 40), (10, 8), (90, 8), (90, 40), wide=9).poly((40, 28), (60, 28), (60, 60), (80, 60), (50, 94), (20, 60), (40, 60))


@glyph
def repair(s):
    s.line((22, 80), (62, 38), wide=17, round=True).disc(68, 31, 24).poly((66, 33), (76, -4), (106, 24), ink=0).disc(22, 80, 4.5, 0)


@glyph
def sell(s):
    s.ring(50, 50, 45, 8).line((66, 34), (58, 27), (42, 27), (34, 36), (40, 47), (60, 53), (66, 64), (58, 73), (42, 73), (34, 66), wide=8, round=True).line((50, 16), (50, 84), wide=7)


@glyph
def move(s):
    for y in (6, 34, 62):
        s.poly((50, y), (88, y + 32), (74, y + 32), (50, y + 13), (26, y + 32), (12, y + 32))


@glyph
def buildings(s):
    s.poly((6, 92), (6, 50), (28, 34), (28, 50), (50, 34), (50, 50), (66, 38), (66, 8), (84, 8), (94, 92))
    for x in (16, 34, 52, 70):
        s.box(x, 64, x + 9, 76, ink=0)


@glyph
def infantry(s):
    s.poly((30, 26), (36, 10), (64, 10), (70, 26), (76, 30), (24, 30)).poly((35, 34), (65, 34), (62, 46), (50, 52), (38, 46))
    s.poly((16, 94), (20, 64), (38, 55), (50, 62), (62, 55), (80, 64), (84, 94)).line((22, 92), (78, 60), wide=5, ink=0)


@glyph
def vehicles(s):
    s.poly((26, 30), (58, 30), (66, 46), (22, 46)).line((60, 37), (98, 32), wide=7)
    s.poly((6, 52), (84, 52), (92, 60), (80, 82), (18, 82), (4, 62))
    for x in (24, 42, 60, 77):
        s.disc(x, 68, 6, 0)


@glyph
def aircraft(s):
    s.poly((50, 4), (57, 20), (58, 40), (96, 62), (96, 72), (58, 62), (56, 80), (70, 90), (70, 96), (50, 91), (30, 96), (30, 90), (44, 80), (42, 62), (4, 72), (4, 62), (42, 40), (43, 20))


@glyph
def path(s):
    s.line((50, 96), (50, 62), (16, 34), (16, 24), wide=8).line((50, 62), (50, 24), wide=8).line((50, 62), (84, 34), (84, 24), wide=8)
    for x in (16, 50, 84):
        s.poly((x, 2), (x + 13, 16), (x, 30), (x - 13, 16))


@glyph
def lock(s):
    s.arc(50, 40, 27, 10, 180, 360).box(23, 40, 33, 52).box(67, 40, 77, 52).poly((14, 48), (86, 48), (86, 88), (80, 94), (20, 94), (14, 88)).disc(50, 67, 7, 0).box(47, 68, 53, 82, ink=0)


@glyph
def check(s):
    s.line((10, 52), (38, 80), (92, 20), wide=15)


@glyph
def fallen(s):
    s.line((14, 14), (86, 86), wide=16).line((86, 14), (14, 86), wide=16)


@glyph
def armour(s):
    s.poly((50, 4), (90, 18), (88, 54), (74, 78), (50, 96), (26, 78), (12, 54), (10, 18)).poly((50, 16), (50, 82), (34, 69), (23, 50), (21, 26), ink=0)


@glyph
def damage(s):
    points = []
    for i in range(20):
        r = 48 if i % 4 == 0 else 34 if i % 4 == 2 else 17
        a = math.tau * i / 20 - math.pi / 2
        points.append((50 + r * math.cos(a), 50 + r * math.sin(a)))
    s.poly(*points)


@glyph
def reach(s):
    s.arc(14, 86, 80, 8, -90, 0).arc(14, 86, 52, 7, -90, 0).disc(14, 86, 10).line((20, 80), (68, 32), wide=6).poly((82, 18), (76, 44), (56, 24))


@glyph
def speed(s):
    for x in (6, 34, 62):
        s.poly((x, 14), (x + 12, 14), (x + 36, 50), (x + 12, 86), (x, 86), (x + 22, 50))


@glyph
def sight(s):
    lens = Sheet(s.size)
    lens.disc(50, 88, 60)
    other = Sheet(s.size)
    other.disc(50, 12, 60)
    s.image = ImageChops.darker(lens.image, other.image)
    s.draw = ImageDraw.Draw(s.image)
    s.disc(50, 50, 17, 0).disc(50, 50, 10)


@glyph
def rank(s):
    s.poly((50, 22), (90, 54), (90, 78), (50, 46), (10, 78), (10, 54))


@glyph
def play(s):
    s.poly((22, 6), (88, 50), (22, 94))


@glyph
def online(s):
    s.ring(50, 50, 45, 7).line((5, 50), (95, 50), wide=6).line((50, 5), (50, 95), wide=6)
    for sign in (-1, 1):
        s.arc(50 - sign * 48, 50, 70, 6, -40 if sign > 0 else 140, 40 if sign > 0 else 220)


@glyph
def load(s):
    s.poly((8, 18), (40, 18), (48, 30), (92, 30), (92, 84), (8, 84)).poly((45, 38), (55, 38), (55, 56), (68, 56), (50, 75), (32, 56), (45, 56), ink=0)


@glyph
def save(s):
    s.poly((8, 8), (74, 8), (92, 26), (92, 92), (8, 92)).box(28, 8, 66, 34, ink=0).box(52, 12, 61, 30).box(22, 52, 78, 92, ink=0).box(30, 60, 70, 66).box(30, 74, 70, 80)


@glyph
def leave(s):
    s.line((52, 8), (12, 8), (12, 92), (52, 92), wide=9).poly((60, 22), (94, 50), (60, 78), (60, 58), (32, 58), (32, 42), (60, 42))


@glyph
def book(s):
    s.poly((50, 20), (34, 10), (4, 10), (4, 82), (34, 82), (50, 92), (66, 82), (96, 82), (96, 10), (66, 10)).line((50, 22), (50, 90), wide=5, ink=0)
    for y in (28, 42, 56):
        s.line((16, y), (38, y + 3), wide=5, ink=0).line((62, y + 3), (84, y), wide=5, ink=0)


@glyph
def left(s):
    s.poly((70, 6), (84, 20), (52, 50), (84, 80), (70, 94), (22, 50))


@glyph
def right(s):
    s.poly((30, 6), (16, 20), (48, 50), (16, 80), (30, 94), (78, 50))


@glyph
def wave(s):
    for y in (24, 50, 76):
        rows = [(x, y + 8 * math.sin(x / 100 * math.tau * 2)) for x in range(2, 99, 2)]
        s.line(*rows, wide=9, round=True)


@glyph
def person(s):
    s.disc(50, 28, 21).poly((10, 94), (14, 70), (32, 56), (68, 56), (86, 70), (90, 94))


@glyph
def computer(s):
    s.box(22, 22, 78, 78).box(34, 34, 66, 66, ink=0).box(42, 42, 58, 58)
    for p in (32, 50, 68):
        s.box(p - 4, 4, p + 4, 18).box(p - 4, 82, p + 4, 96).box(4, p - 4, 18, p + 4).box(82, p - 4, 96, p + 4)


@glyph
def crown(s):
    s.poly((8, 78), (4, 24), (30, 48), (50, 12), (70, 48), (96, 24), (92, 78)).box(10, 84, 90, 94)


@glyph
def flag(s):
    s.box(16, 4, 25, 96).poly((25, 8), (88, 8), (70, 30), (88, 52), (25, 52))


@glyph
def plus(s):
    s.box(42, 10, 58, 90).box(10, 42, 90, 58)


@glyph
def group(s):
    s.poly((50, 6), (90, 28), (90, 72), (50, 94), (10, 72), (10, 28)).poly((50, 20), (77, 35), (77, 65), (50, 80), (23, 65), (23, 35), ink=0).disc(50, 50, 13)


@glyph
def mouse(s):
    s.disc(50, 32, 28).disc(50, 68, 28).box(22, 32, 78, 68).disc(50, 32, 21, 0).disc(50, 68, 21, 0).box(29, 32, 71, 68, ink=0).box(46, 16, 54, 38).line((26, 48), (74, 48), wide=5)


@glyph
def sound(s):
    s.poly((6, 34), (24, 34), (50, 10), (50, 90), (24, 66), (6, 66)).arc(50, 50, 28, 8, -45, 45).arc(50, 50, 46, 8, -45, 45)


@glyph
def screen(s):
    s.box(4, 12, 96, 74).box(13, 21, 87, 65, ink=0).poly((38, 76), (62, 76), (68, 92), (32, 92))


@glyph
def finger(s):
    """A plain up arrow in a circle, for "ready"."""
    s.ring(50, 50, 45, 8).poly((50, 20), (76, 50), (60, 50), (60, 78), (40, 78), (40, 50), (24, 50))


# ---------------------------------------------------------------- emblems


def meridian(s):
    """A compass whose needle is a sail."""
    s.ring(50, 50, 48, 4.5)
    s.spun(24, lambda q: q.box(49.4, 6.5, 50.6, 11))
    s.spun(4, lambda q: q.poly((50, 13), (56, 44), (44, 44)), 45)
    s.spun(4, lambda q: q.poly((50, 1), (59, 41), (50, 50), (41, 41)))
    half = Sheet(s.size)
    half.spun(4, lambda q: q.poly((50.9, 8), (50.9, 47), (57.2, 40.4)))
    s.cut(half).disc(50, 50, 9, 0).disc(50, 50, 5.4)


def kharsa(s):
    """A gear with a furnace burning in it."""
    s.spun(12, lambda q: q.poly((44, 1), (56, 1), (58.5, 14), (41.5, 14))).disc(50, 50, 40).disc(50, 50, 31, 0)
    s.poly((50, 17), (60, 35), (66, 31), (71, 50), (69, 63), (60, 74), (40, 74), (31, 63), (29, 50), (36, 38), (40, 46), (45, 36))
    s.poly((50, 45), (57, 57), (58, 66), (54, 74), (46, 74), (42, 66), (43, 57), ink=0)
    s.box(27, 76, 73, 81)


def orchard(s):
    """A sprig growing inside a seed."""
    seed, inner = Sheet(s.size), Sheet(s.size)
    for sheet, r in ((seed, 58), (inner, 53)):
        a, b = Sheet(s.size), Sheet(s.size)
        a.disc(20, 50, r), b.disc(80, 50, r)
        sheet.image = ImageChops.darker(a.image, b.image)
    s.add(seed).cut(inner)
    s.poly((48, 92), (49, 14), (51, 14), (52, 92))
    for i, (y, long) in enumerate(((78, 21), (63, 25), (48, 24), (34, 17))):
        for sign in (-1, 1):
            leaf = [(50, y), (50 + sign * long * 0.42, y - long * 0.05), (50 + sign * long * 0.98, y - long * 0.62), (50 + sign * long * 0.72, y - long * 0.8), (50 + sign * long * 0.2, y - long * 0.62)]
            s.poly(*leaf)
            s.line((50 + sign * 3, y - 2.5), (50 + sign * long * 0.78, y - long * 0.6), wide=1.5, ink=0)
    s.disc(50, 12, 4)


def boreal(s):
    """A tuning fork, and the sound going out from it."""
    s.line((40, 18), (40, 47), wide=7).line((60, 18), (60, 47), wide=7).arc(50, 47, 13.5, 7, 0, 180).line((50, 58), (50, 84), wide=7).disc(50, 87, 6)
    for r, wide in ((25, 4), (35, 4), (47, 4.5)):
        s.arc(50, 40, r, wide, -48, 48).arc(50, 40, r, wide, 132, 228)
    s.spun(1, lambda q: q.poly((50, 0), (54, 7), (50, 14), (46, 7)))


EMBLEMS = {'Meridian': meridian, 'Kharsa': kharsa, 'Orchard': orchard, 'Boreal': boreal}


# ---------------------------------------------------------------- pointers


def pointer(name, draw, hot):
    """A pointer with a dark rim, so it shows on sand, salt and water alike."""
    s = Sheet(48)
    colour = draw(s)
    mask = s.image
    rim = mask.filter(ImageFilter.MaxFilter(23))
    soft = rim.filter(ImageFilter.GaussianBlur(9))
    # Unreal takes the one nearest to the screen's scaling in Windows.
    for scale in ('2', '1.5', '1.25', '1'):
        size = (int(48 * float(scale)),) * 2
        out = Image.new('RGBA', size, (0, 0, 0, 0))
        out.paste((2, 8, 10, 120), (0, 0), soft.resize(size, Image.LANCZOS))
        out.paste((4, 12, 14, 255), (0, 0), rim.resize(size, Image.LANCZOS))
        out.paste((*colour, 255), (0, 0), mask.resize(size, Image.LANCZOS))
        out.save(root / f"Brinefall/Content/Ui/Cursor{name}{'' if scale == '1' else f'@{scale}x'}.png")
    return out


SALT, RED, GREEN, BRASS = (226, 246, 244), (255, 92, 62), (130, 255, 190), (255, 196, 96)


def arrow(s):
    s.poly((8, 6), (8, 66), (23, 52), (36, 80), (48, 74), (35, 47), (56, 46)).poly((14, 20), (14, 51), (23, 42), (30, 41), (41, 40), ink=90)
    return SALT


def target(s):
    s.arc(50, 50, 32, 7, 15, 75).arc(50, 50, 32, 7, 105, 165).arc(50, 50, 32, 7, 195, 255).arc(50, 50, 32, 7, 285, 345)
    s.spun(4, lambda q: q.poly((50, 40), (44, 8), (56, 8))).disc(50, 50, 4)
    return RED


def go(s):
    s.spun(4, lambda q: q.poly((50, 36), (34, 14), (43, 14), (50, 23), (57, 14), (66, 14))).disc(50, 50, 5)
    return GREEN


def pick(s):
    for x, y in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        s.line((50 + 36 * x, 50 + 18 * y), (50 + 36 * x, 50 + 36 * y), (50 + 18 * x, 50 + 36 * y), wide=8)
    return SALT


def wrench(s):
    s.line((20, 82), (58, 42), wide=15, round=True).disc(64, 35, 21).poly((62, 37), (72, 2), (100, 28), ink=0)
    return BRASS


def coin(s):
    sell(s)
    small = s.image.resize((s.image.width * 3 // 4,) * 2)
    s.image = Image.new('L', s.image.size, 0)
    s.image.paste(small, (s.image.width // 8,) * 2)
    return BRASS


POINTERS = {'Arrow': (arrow, (8, 6)), 'Attack': (target, (50, 50)), 'Go': (go, (50, 50)), 'Pick': (pick, (50, 50)), 'Repair': (wrench, (64, 35)), 'Sell': (coin, (50, 50))}


def white(mask):
    """White everywhere, even where it can't be seen, so smaller copies have no dark edge."""
    out = Image.new('RGBA', mask.size, (255, 255, 255, 0))
    out.putalpha(mask)
    return out


if __name__ == '__main__':
    out = root / 'art-out/ui'
    out.mkdir(parents=True, exist_ok=True)
    (root / 'Brinefall/Content/Ui').mkdir(parents=True, exist_ok=True)
    page = Image.new('RGB', (1400, 1000), (8, 18, 22))
    x = y = 14
    for name, draw in GLYPHS.items():
        s = Sheet(128)
        draw(s)
        # A little room all round, or the smaller copies lose their edges.
        mask = Image.new('L', (128, 128), 0)
        mask.paste(s.image.resize((112, 112), Image.LANCZOS), (8, 8))
        white(mask).save(out / f'G_{name}.png')
        page.paste((214, 240, 238), (x, y), mask.resize((88, 88), Image.LANCZOS))
        page.paste((214, 240, 238), (x + 88, y + 60), mask.resize((24, 24), Image.LANCZOS))
        x += 122
        if x > 1290:
            x, y = 14, y + 102
    y += 110
    for i, (name, draw) in enumerate(EMBLEMS.items()):
        s = Sheet(512)
        draw(s)
        mask = Image.new('L', (512, 512), 0)
        mask.paste(s.image.resize((480, 480), Image.LANCZOS), (16, 16))
        white(mask).save(out / f'E_{name}.png')
        # A larger one with more room round it, for the cast badge.
        big = Image.new('L', (1024, 1024), 0)
        big.paste(s.image.resize((860, 860), Image.LANCZOS), (82, 82))
        (out / 'raw').mkdir(exist_ok=True)
        big.save(out / f'raw/E_{name}.png')
        page.paste((214, 240, 238), (14 + i * 270, y), mask.resize((250, 250), Image.LANCZOS))
    for i, (name, (draw, hot)) in enumerate(POINTERS.items()):
        cursor = pointer(name, draw, hot)
        page.paste((168, 148, 112), (1100 + (i % 3) * 90, y + (i // 3) * 90, 1180 + (i % 3) * 90, y + 80 + (i // 3) * 90))
        page.paste(cursor, (1116 + (i % 3) * 90, y + 16 + (i // 3) * 90), cursor)
    page.save(out / 'sheet.png')
    print(len(GLYPHS), 'symbols,', len(EMBLEMS), 'emblems,', len(POINTERS), 'pointers')
