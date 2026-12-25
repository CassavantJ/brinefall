"""Draws the game's own display typeface and writes it as two TrueType files.

    python tools/ui/font.py            Brinefall/Content/Ui/BrineDisplay-Bold.ttf and -Medium.ttf, and a specimen

Every letter is a few pen strokes along a grid, with corners cut like plate steel. Only capitals, figures and
common signs: small letters show as capitals. Lengths are in thousandths of the type size.
"""
import math
import pathlib
import struct
import sys

root = pathlib.Path(__file__).resolve().parents[2]
CAP = 700


def offset(points, closed, half):
    """The two edges of a pen stroke through some points, mitred at the corners."""
    n = len(points)
    left, right = [], []
    for i, (x, y) in enumerate(points):
        before = points[(i - 1) % n] if closed or i > 0 else None
        after = points[(i + 1) % n] if closed or i < n - 1 else None

        def normal(a, b):
            dx, dy = b[0] - a[0], b[1] - a[1]
            long = math.hypot(dx, dy)
            return -dy / long, dx / long

        if before and after:
            (ax, ay), (bx, by) = normal(before, (x, y)), normal((x, y), after)
            mx, my = ax + bx, ay + by
            scale = 2 / (mx * mx + my * my) if mx or my else 1
            nx, ny = mx * scale, my * scale
        else:
            nx, ny = normal(before, (x, y)) if before else normal((x, y), after)
        left.append((x + nx * half, y + ny * half))
        right.append((x - nx * half, y - ny * half))
    return left, right


def area(loop):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1])) / 2


def clockwise(loop, wanted=True):
    return loop if (area(loop) < 0) == wanted else loop[::-1]


class Pen:
    """Collects outlines for one letter. W is the stroke, r the letter's right edge."""

    def __init__(self, weight):
        self.w, self.h, self.loops = weight, weight / 2, []

    def line(self, *points):
        left, right = offset(points, False, self.h)
        self.loops.append(clockwise(left + right[::-1]))

    def ring(self, *points):
        left, right = offset(points, True, self.h)
        outer, inner = (left, right) if abs(area(left)) > abs(area(right)) else (right, left)
        self.loops += [clockwise(outer), clockwise(inner, False)]

    def block(self, x0, y0, x1, y1):
        self.loops.append(clockwise([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))

    def slant(self, x0, y0, x1, y1, wide=None):
        """A slope whose ends are cut level, like the legs of an A."""
        wide = wide or self.w * math.hypot(x1 - x0, y1 - y0) / abs(y1 - y0)
        self.loops.append(clockwise([(x0, y0), (x0 + wide, y0), (x1 + wide, y1), (x1, y1)]))

    def shape(self, *points):
        self.loops.append(clockwise(list(points)))


def letters(w):
    """Returns {character: (advance, outlines)}."""
    h, top, mid = w / 2, CAP - w / 2, CAP / 2
    out = {}
    gap = 46 if w > 100 else 54  # Space at each side.

    def glyph(char, wide, draw, left=gap, right=gap):
        pen = Pen(w)
        draw(pen, h, wide - h)
        out[char] = (wide + left + right, [[(x + left, y) for x, y in loop] for loop in pen.loops])

    c = 120  # How much of a corner is cut away, along the stroke's middle.
    s = 78

    def a(p, l, r):
        run = w * 1.12
        wide = r + h
        flat = w * 0.62
        p.slant(0, 0, wide / 2 - run / 2 - flat / 2 + 6, CAP, run)
        p.slant(wide - run, 0, wide / 2 - run / 2 + flat / 2 - 6, CAP, run)
        p.block(wide * 0.2, 150, wide * 0.8, 150 + w * 0.86)
    glyph('A', 640, a, 14, 14)

    def b(p, l, r):
        p.ring((l, h), (r - s, h), (r, h + s), (r, mid - s + 10), (r - s, mid + 10), (l, mid + 10))
        p.ring((l, mid + 10), (r - s - 26, mid + 10), (r - 26, mid + s + 10), (r - 26, top - s), (r - 26 - s, top), (l, top))
    glyph('B', 560, b)
    glyph('C', 540, lambda p, l, r: p.line((r + h, h), (l + c, h), (l, h + c), (l, top - c), (l + c, top), (r + h, top)), right=26)
    glyph('D', 580, lambda p, l, r: p.ring((l, h), (r - c, h), (r, h + c), (r, top - c), (r - c, top), (l, top)))

    def e(p, l, r):
        p.line((r + h, h), (l, h), (l, top), (r + h, top))
        p.block(l, mid - h * 0.92, r - 16, mid + h * 0.92)
    glyph('E', 490, e, right=28)

    def f(p, l, r):
        p.line((l, 0), (l, top), (r + h, top))
        p.block(l, mid - h * 0.92 - 16, r - 10, mid + h * 0.92 - 16)
    glyph('F', 480, f, right=20)

    def g(p, l, r):
        p.line((r + h, top), (l + c, top), (l, top - c), (l, h + c), (l + c, h), (r, h), (r, mid - 6), (r - 170, mid - 6))
    glyph('G', 580, g)

    def hh(p, l, r):
        p.block(0, 0, w, CAP), p.block(r - h, 0, r + h, CAP), p.block(l, mid - h, r, mid + h)
    glyph('H', 590, hh)
    glyph('I', w, lambda p, l, r: p.block(0, 0, w, CAP))
    glyph('J', 430, lambda p, l, r: p.line((-h + l, h), (r - c + 20, h), (r, h + c - 20), (r, CAP)), left=20)

    def k(p, l, r):
        p.block(0, 0, w, CAP)
        run = w * 1.28
        p.slant(r + h - run, 0, l + h + 34, mid + 40, run)
        p.slant(l + h - 10, mid - 70, r + h - run - 10, CAP, run)
    glyph('K', 580, k, right=10)
    glyph('L', 470, lambda p, l, r: p.line((l, CAP), (l, h), (r + h, h)), right=20)

    def m(p, l, r):
        wide = r + h
        p.block(0, 0, w, CAP), p.block(wide - w, 0, wide, CAP)
        p.shape((0, CAP), (w * 1.12, CAP), (wide / 2 + w * 0.30, 200), (wide / 2 - w * 0.30, 200), (w * 0.5, CAP - w * 0.9))
        p.shape((wide, CAP), (wide - w * 1.12, CAP), (wide / 2 - w * 0.30, 200), (wide / 2 + w * 0.30, 200), (wide - w * 0.5, CAP - w * 0.9))
    glyph('M', 730, m)

    def n(p, l, r):
        wide = r + h
        p.block(0, 0, w, CAP), p.block(wide - w, 0, wide, CAP)
        p.shape((0, CAP), (w * 1.18, CAP), (wide, 0), (wide - w * 1.18, 0))
    glyph('N', 610, n)
    ring = ((h, h + c), (h + c, h))
    glyph('O', 610, lambda p, l, r: p.ring((l + c, h), (r - c, h), (r, h + c), (r, top - c), (r - c, top), (l + c, top), (l, top - c), (l, h + c)))

    def pp(p, l, r):
        p.block(0, 0, w, CAP)
        p.ring((l, mid - 60), (r - s, mid - 60), (r, mid - 60 + s), (r, top - s), (r - s, top), (l, top))
    glyph('P', 550, pp, right=26)

    def q(p, l, r):
        p.ring((l + c, h), (r - c, h), (r, h + c), (r, top - c), (r - c, top), (l + c, top), (l, top - c), (l, h + c))
        p.slant(r + h - w * 0.9, -96, r - 210, 190, w * 1.25)
    glyph('Q', 610, q)

    def rr(p, l, r):
        pp(p, l, r - 8)
        run = w * 1.24
        p.slant(r + h - run + 12, 0, r - 250, mid - 60, run)
    glyph('R', 570, rr, right=24)

    def ss(p, l, r):
        p.line((-h + l, h), (r - s, h), (r, h + s), (r, mid - s), (r - s, mid), (l + s, mid), (l, mid + s), (l, top - s), (l + s, top), (r + h - 14, top))
    glyph('S', 540, ss, left=36, right=36)

    def t(p, l, r):
        p.block(0, CAP - w, r + h, CAP), p.block((r + h) / 2 - h, 0, (r + h) / 2 + h, CAP - h)
    glyph('T', 540, t, 14, 14)
    glyph('U', 590, lambda p, l, r: p.line((l, CAP), (l, h + c), (l + c, h), (r - c, h), (r, h + c), (r, CAP)))

    def v(p, l, r):
        run, wide, flat = w * 1.12, r + h, w * 0.62
        p.slant(wide / 2 - run / 2 - flat / 2 + 6, 0, 0, CAP, run)
        p.slant(wide / 2 - run / 2 + flat / 2 - 6, 0, wide - run, CAP, run)
    glyph('V', 630, v, 14, 14)

    def ww(p, l, r):
        run, wide = w * 1.05, r + h
        q1, q3 = wide * 0.27, wide * 0.73
        p.slant(q1 - run / 2, 0, 0, CAP, run), p.slant(q1 - run / 2, 0, wide / 2 - run / 2, CAP - 90, run)
        p.slant(q3 - run / 2, 0, wide / 2 - run / 2, CAP - 90, run), p.slant(q3 - run / 2, 0, wide - run, CAP, run)
    glyph('W', 880, ww, 14, 14)

    def x(p, l, r):
        run, wide = w * 1.26, r + h
        p.slant(0, 0, wide - run, CAP, run), p.slant(wide - run, 0, 0, CAP, run)
    glyph('X', 600, x, 16, 16)

    def y(p, l, r):
        run, wide = w * 1.2, r + h
        p.block(wide / 2 - h, 0, wide / 2 + h, 300)
        p.slant(wide / 2 - run / 2 - 6, 262, 0, CAP, run), p.slant(wide / 2 - run / 2 + 6, 262, wide - run, CAP, run)
    glyph('Y', 600, y, 10, 10)

    def z(p, l, r):
        run, wide = w * 1.36, r + h
        p.block(0, 0, wide, w), p.block(0, CAP - w, wide, CAP), p.slant(0, w * 0.5, wide - run, CAP - w * 0.5, run)
    glyph('Z', 540, z, 34, 34)

    # Figures all take the same room, so counters don't shake as they run.
    fig, side = 510, 40
    figure = lambda char, draw: glyph(char, fig, draw, side, side)
    figure('0', lambda p, l, r: p.ring((l + s, h), (r - s, h), (r, h + s), (r, top - s), (r - s, top), (l + s, top), (l, top - s), (l, h + s)))

    def one(p, l, r):
        p.block(fig / 2 - h + 24, 0, fig / 2 + h + 24, CAP)
        p.shape((fig / 2 - h + 26, CAP), (fig / 2 - h - 130, CAP - 130), (fig / 2 - h - 130, CAP - 130 - w * 1.05), (fig / 2 + 24, CAP - w * 0.95))
    figure('1', one)
    figure('2', lambda p, l, r: p.line((l - h + 8, top), (r - s, top), (r, top - s), (r, mid + s), (r - s, mid), (l + s, mid), (l, mid - s), (l, h), (r + h, h)))

    def three(p, l, r):
        p.line((l - h + 8, h), (r - s, h), (r, h + s), (r, mid - s + 6), (r - s + 6, mid), (r, mid + s - 6), (r, top - s), (r - s, top), (l - h + 8, top))
        p.block(l + 70, mid - h * 0.92, r - s + 20, mid + h * 0.92)
    figure('3', three)

    def four(p, l, r):
        p.block(r - h - 60, 0, r + h - 60, CAP)
        p.line((l + 128, CAP), (l, mid - 40), (l, 190), (r + h + 6, 190))
    figure('4', four)
    figure('5', lambda p, l, r: p.line((r + h - 8, top), (l, top), (l, mid + 26), (r - s, mid + 26), (r, mid + 26 - s), (r, h + s), (r - s, h), (l - h, h)))

    def six(p, l, r):
        p.ring((l + s, h), (r - s, h), (r, h + s), (r, mid + 26 - s), (r - s, mid + 26), (l, mid + 26), (l, h + s))
        p.line((l, mid), (l, top - s), (l + s, top), (r + h - 14, top))
    figure('6', six)
    figure('7', lambda p, l, r: p.line((l - h, top), (r, top), (r, top - 130), (l + 120, 0)))

    def eight(p, l, r):
        p.ring((l + s, h), (r - s, h), (r, h + s), (r, mid - s), (r - s, mid), (l + s, mid), (l, mid - s), (l, h + s))
        k2 = 12
        p.ring((l + s + k2, mid), (r - s - k2, mid), (r - k2, mid + s), (r - k2, top - s), (r - s - k2, top), (l + s + k2, top), (l + k2, top - s), (l + k2, mid + s))
    figure('8', eight)

    def nine(p, l, r):
        p.ring((l + s, mid - 26), (r, mid - 26), (r, top - s), (r - s, top), (l + s, top), (l, top - s), (l, mid - 26 + s))
        p.line((r, mid), (r, h + s), (r - s, h), (l - h + 14, h))
    figure('9', nine)

    dot = w * 1.06
    small = dict(left=30, right=30)
    glyph('.', dot, lambda p, l, r: p.block(0, 0, dot, dot), **small)
    glyph(':', dot, lambda p, l, r: (p.block(0, 96, dot, 96 + dot), p.block(0, 420, dot, 420 + dot)), 36, 36)
    comma = lambda p, y: p.shape((0, y + dot), (dot, y + dot), (dot, y), (dot * 0.42, y - 110), (0, y - 110), (dot * 0.3, y))
    glyph(',', dot, lambda p, l, r: comma(p, 0), **small)
    glyph("'", dot * 0.9, lambda p, l, r: p.shape((0, CAP), (dot * 0.9, CAP), (dot * 0.72, CAP - 230), (dot * 0.18, CAP - 230)), **small)
    out['\u2019'] = out["'"]
    glyph('!', dot, lambda p, l, r: (p.block(0, 0, dot, dot), p.shape((0, CAP), (dot, CAP), (dot * 0.86, 200), (dot * 0.14, 200))), **small)

    def ask(p, l, r):
        p.line((l - h + 4, top), (r - s, top), (r, top - s), (r, mid + s + 20), (r - s, mid + 20), (r - 160, mid + 20), (r - 160, 196))
        p.block(r - 160 - dot / 2, 0, r - 160 + dot / 2, dot)
    glyph('?', 460, ask, 30, 30)
    glyph('-', 300, lambda p, l, r: p.block(0, mid - h * 0.9, 300, mid + h * 0.9), 40, 40)
    glyph('+', 440, lambda p, l, r: (p.block(0, mid - h * 0.9, 440, mid + h * 0.9), p.block(220 - h * 0.9, mid - 220, 220 + h * 0.9, mid + 220)), 40, 40)
    glyph('/', 380, lambda p, l, r: p.slant(0, -40, 380 - w * 1.15, CAP + 40, w * 1.15), 16, 16)
    glyph('(', 250, lambda p, l, r: p.line((r + h, -40), (l, 130), (l, CAP - 130), (r + h, CAP + 40)), 40, 10)
    glyph(')', 250, lambda p, l, r: p.line((l - h, -40), (r, 130), (r, CAP - 130), (l - h, CAP + 40)), 10, 40)

    def percent(p, l, r):
        thin = Pen(w * 0.74)
        k3 = w * 0.37
        for x0, y0 in ((0, CAP - 330), (430, 0)):
            thin.ring((x0 + k3 + 40, y0 + k3), (x0 + 250 - k3 - 40, y0 + k3), (x0 + 250 - k3, y0 + k3 + 40), (x0 + 250 - k3, y0 + 330 - k3 - 40), (x0 + 250 - k3 - 40, y0 + 330 - k3), (x0 + k3 + 40, y0 + 330 - k3), (x0 + k3, y0 + 330 - k3 - 40), (x0 + k3, y0 + k3 + 40))
        thin.slant(130, 0, 550 - w * 0.86, CAP, w * 0.86)
        p.loops += thin.loops
    glyph('%', 680, percent, 34, 34)

    def ampersand(p, l, r):
        p.line((r + h, 60), (l + 60, top - 150), (l + 60, top - 40), (l + 100, top), (r - 150, top), (r - 110, top - 40), (r - 110, mid + 70), (l, mid - 90), (l, h + s), (l + s, h), (r - 160, h), (r - 10, mid - 40))
    glyph('&', 620, ampersand, 36, 30)
    glyph('\u00b7', dot, lambda p, l, r: p.block(0, mid - dot / 2, dot, mid + dot / 2), 60, 60)
    glyph('\u00d7', 380, lambda p, l, r: (p.slant(0, 160, 380 - w * 1.4, 540, w * 1.4), p.slant(380 - w * 1.4, 160, 0, 540, w * 1.4)), 40, 40)
    out[' '] = (250, [])
    return out


# ---------------------------------------------------------------- the file


def table_glyph(loops):
    if not loops:
        return b'', (0, 0, 0, 0), 0
    loops = [[(round(x), round(y)) for x, y in loop] for loop in loops]
    points = [p for loop in loops for p in loop]
    box = (min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points))
    ends, count = [], -1
    for loop in loops:
        count += len(loop)
        ends.append(count)
    data = struct.pack('>hhhhh', len(loops), *box) + struct.pack(f'>{len(ends)}H', *ends) + struct.pack('>H', 0)
    data += bytes([1]) * len(points)  # Every point is on the outline, and every step takes two bytes.
    for axis in (0, 1):
        last = 0
        for p in points:
            data += struct.pack('>h', p[axis] - last)
            last = p[axis]
    return data + b'\0' * (-len(data) % 4), box, len(points)


def write(path, family, style, weight, stroke):
    drawn = letters(stroke)
    for char in list(drawn):
        if 'A' <= char <= 'Z':
            drawn[char.lower()] = drawn[char]
    chars = sorted(drawn)
    blank = Pen(60)
    blank.ring((30, 30), (370, 30), (370, 670), (30, 670))
    shapes = [(460, blank.loops)] + [drawn[c] for c in chars]
    glyf, loca, metrics, boxes, most, loops = b'', [0], [], [], 0, 0
    for advance, outline in shapes:
        data, box, points = table_glyph(outline)
        glyf += data
        loca.append(len(glyf))
        metrics.append((round(advance), box[0]))
        boxes.append(box)
        most, loops = max(most, points), max(loops, len(outline))
    count = len(shapes)
    whole = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    ascent, descent = 860, -190

    # Characters to letters: one segment for each run of neighbours.
    codes = [(ord(c), i + 1) for i, c in enumerate(chars)]
    runs = []
    for code, index in codes:
        if runs and code == runs[-1][1] + 1 and index - code == runs[-1][2]:
            runs[-1][1] = code
        else:
            runs.append([code, code, index - code])
    runs.append([0xFFFF, 0xFFFF, 1])
    n = len(runs)
    power = 2 ** int(math.log2(n))
    sub = struct.pack('>HHHHHHH', 4, 16 + 8 * n, 0, n * 2, power * 2, int(math.log2(power)), n * 2 - power * 2)
    sub += b''.join(struct.pack('>H', r[1]) for r in runs) + b'\0\0' + b''.join(struct.pack('>H', r[0]) for r in runs)
    sub += b''.join(struct.pack('>H', r[2] & 0xFFFF) for r in runs) + b'\0\0' * n
    cmap = struct.pack('>HHHHL', 0, 1, 3, 1, 12) + sub

    names = {0: 'Made for Brinefall', 1: f'{family} {style}', 2: 'Regular', 3: f'{family}-{style}', 4: f'{family} {style}', 5: 'Version 1.0', 6: f'{family}-{style}'.replace(' ', '')}
    text, records = b'', b''
    for key, value in names.items():
        raw = value.encode('utf-16-be')
        records += struct.pack('>HHHHHH', 3, 1, 0x409, key, len(raw), len(text))
        text += raw
    name = struct.pack('>HHH', 0, len(names), 6 + 12 * len(names)) + records + text

    average = round(sum(m[0] for m in metrics) / count)
    os2 = struct.pack('>HhHHHhhhhhhhhhhh', 4, average, weight, 5, 0, 650, 600, 0, 75, 650, 600, 0, 350, 50, 260, 0)
    os2 += bytes(10) + struct.pack('>LLLL', 3, 0, 0, 0) + b'BRIN' + struct.pack('>HHHhhhHH', 0x40, min(c for c, _ in codes), max(c for c, _ in codes), ascent, descent, 0, 900, 220)
    os2 += struct.pack('>LLhhHHH', 1, 0, 500, CAP, 0, 32, 1)
    tables = {
        b'OS/2': os2, b'cmap': cmap, b'glyf': glyf,
        b'head': struct.pack('>LLLLHHQQhhhhHHhhh', 0x10000, 0x10000, 0, 0x5F0F3CF5, 3, 1000, 3600000000, 3600000000, *whole, 0, 8, 2, 1, 0),
        b'hhea': struct.pack('>LhhhHhhhhhhhhhhhH', 0x10000, ascent, descent, 0, max(m[0] for m in metrics), 0, 0, whole[2], 1, 0, 0, 0, 0, 0, 0, 0, count),
        b'hmtx': b''.join(struct.pack('>Hh', *m) for m in metrics), b'loca': struct.pack(f'>{count + 1}L', *loca),
        b'maxp': struct.pack('>LHHHHHHHHHHHHHH', 0x10000, count, most, loops, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
        b'name': name, b'post': struct.pack('>LLhhLLLLL', 0x30000, 0, -75, 50, 0, 0, 0, 0, 0),
    }

    def total(data):
        data += b'\0' * (-len(data) % 4)
        return sum(struct.unpack(f'>{len(data) // 4}L', data)) & 0xFFFFFFFF

    power = 2 ** int(math.log2(len(tables)))
    head = struct.pack('>LHHHH', 0x10000, len(tables), power * 16, int(math.log2(power)), (len(tables) - power) * 16)
    place, index, body = 12 + 16 * len(tables), b'', b''
    for tag, data in sorted(tables.items()):
        index += tag + struct.pack('>LLL', total(data), place + len(body), len(data))
        body += data + b'\0' * (-len(data) % 4)
    whole_file = bytearray(head + index + body)
    at = whole_file.index(tables[b'head']) + 8
    whole_file[at:at + 4] = struct.pack('>L', (0xB1B0AFBA - total(bytes(whole_file))) & 0xFFFFFFFF)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(whole_file)
    return path


def specimen(paths):
    from PIL import Image, ImageDraw, ImageFont

    page = Image.new('RGB', (1500, 900), (8, 16, 20))
    draw = ImageDraw.Draw(page)
    y = 20
    for path in paths:
        for text, size in (('BRINEFALL', 150), ('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 58), ("0123456789 .,:'!?-+/()%& \u00b7 \u00d7", 58), ('Meridian Compact  Kharsa Foundries  12:45  6,400', 34), ('SKIRMISH  VICTORY  FLOOD INCOMING  UPGRADE', 24)):
            draw.text((24, y), text, font=ImageFont.truetype(str(path), size), fill=(222, 236, 236))
            y += int(size * 1.2)
        y += 26
    (root / 'art-out/ui').mkdir(parents=True, exist_ok=True)
    page.save(root / 'art-out/ui/specimen.png')


if __name__ == '__main__':
    folder = root / 'Brinefall/Content/Ui'
    made = [write(folder / 'BrineDisplay-Bold.ttf', 'Brine Display', 'Bold', 700, 128), write(folder / 'BrineDisplay-Medium.ttf', 'Brine Display', 'Medium', 500, 88)]
    specimen(made)
    print(*[f'{p.name} {p.stat().st_size} bytes' for p in made])
