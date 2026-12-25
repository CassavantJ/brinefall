"""Dormitory, the Boreal Signal's barracks.

Two half-round insulated huts, back to back with a covered porch between, buried in snow to the eaves.
Warm windows, a rack of skis, a stove that never goes out.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import boreal
import kit


def hut(y, x0, x1, radius, p, hull, seed):
    """One hut, lying along X with its door at the low end."""
    floor = 0.55
    boreal.box('Hut floor', (x1 - x0 + 0.1, radius * 2.0, 0.26), ((x0 + x1) / 2, y, floor - 0.12), p.plain, bevel=0.03, parent=hull)
    for x in (x0 + 0.5, (x0 + x1) / 2, x1 - 0.5):
        for w in (-0.75, 0.75):
            boreal.box('Skid', (0.4, 0.3, 0.3), (x, y + w * radius, 0.38), p.grey, bevel=0.03, parent=hull)
    boreal.vault('Hut shell', (x0, y, floor), (x1, y, floor), radius, 0.35, p.lagging, hull)
    n = round((x1 - x0) / 0.62)
    for i in range(n + 1):
        x = x0 + 0.05 + (x1 - x0 - 0.1) * i / n
        ends = i in (0, n)
        boreal.vault('Hut rib', (x - 0.06, y, floor), (x + 0.06, y, floor), radius + (0.09 if ends else 0.045), 0.35, p.team if i in (0, 2, n) else p.black, hull, thick=0.12, bevel=0.01)
    # Straps along the shell, and dormer windows glowing on both flanks.
    for a in (28, 62, 118, 152):
        c, s = math.cos(math.radians(a)) * (radius + 0.03), math.sin(math.radians(a)) * (radius + 0.03)
        boreal.box('Batten', (x1 - x0, 0.07, 0.04), ((x0 + x1) / 2, y + c, floor + 0.35 + s), p.black, bevel=0.008, rot=(a - 90, 0, 0), parent=hull)
    for side in (-1, 1):
        for i in range(3):
            x = x0 + (x1 - x0) * (0.24 + 0.26 * i)
            boreal.limb('Dormer', (x, y + side * radius * 0.62, floor + 0.98), (x, y + side * (radius + 0.12), floor + 0.98), [(0, 0.72, 0.62), (1, 0.72, 0.62)], p.black, hull, across=(1, 0, 0), bevel=0.02)
            boreal.box('Dormer window', (0.5, 0.03, 0.38), (x, y + side * (radius + 0.125), floor + 0.98), p.warm, bevel=0.01, parent=hull)
            boreal.box('Window bar', (0.04, 0.05, 0.4), (x, y + side * (radius + 0.13), floor + 0.98), p.steel, bevel=0, parent=hull)
            boreal.box('Dormer roof', (0.88, 0.75, 0.06), (x, y + side * (radius - 0.12), floor + 1.33), p.team, bevel=0.015, rot=(side * -9, 0, 0), parent=hull)
    boreal.snow('Hut snow', boreal.on_arch((x0 + 0.1, y, floor + 0.35), (x1 - 0.1, y, floor + 0.35), radius + 0.11, 62), p, hull, across=46, along=26, thick=0.24, cover=0.84, seed=seed, fade=(0.25, 0.25), rough=0.8, sink=0.3)
    # The end wall with its door.
    boreal.vault('End wall', (x0 - 0.05, y, floor), (x0 + 0.05, y, floor), radius - 0.06, 0.35, p.black, hull)
    boreal.box('Door frame', (0.14, 1.0, 1.62), (x0 - 0.08, y, floor + 0.8), p.steel, bevel=0.025, parent=hull)
    boreal.box('Door', (0.12, 0.8, 1.45), (x0 - 0.12, y, floor + 0.76), p.team, bevel=0.03, parent=hull)
    boreal.box('Door light', (0.03, 0.34, 0.34), (x0 - 0.185, y, floor + 1.12), p.warm, bevel=0.01, parent=hull)
    boreal.valve((x0 - 0.18, y + 0.24, floor + 0.7), 0.1, p, hull, axis='-X', wheel=p.steel)
    for w in (-1, 1):
        kit.lathe('Porthole rim', [(-0.03, 0.17), (-0.03, 0.24), (0.04, 0.24), (0.04, 0.17)], p.steel, at=(x0 - 0.07, y + w * 0.95, floor + 1.05), segments=28, parent=hull, ring=True)
        kit.lathe('Porthole', [(-0.02, 0.18), (0.01, 0.18)], p.warm, at=(x0 - 0.07, y + w * 0.95, floor + 1.05), segments=24, parent=hull)
    boreal.box('Step', (0.5, 1.1, 0.16), (x0 - 0.36, y, 0.38), p.grey, bevel=0.025, parent=hull)
    boreal.box('Lamp', (0.16, 0.2, 0.08), (x0 - 0.18, y, floor + 1.74), p.lamp, bevel=0.02, parent=hull)
    boreal.box('Lamp hood', (0.34, 0.36, 0.05), (x0 - 0.2, y, floor + 1.82), p.plain, bevel=0.015, rot=(0, -10, 0), parent=hull)
    boreal.icicles([(x0 - 0.06, y + math.cos(a) * radius * 0.99, floor + 0.35 + math.sin(a) * radius * 0.99 - 0.06) for a in [math.pi * (0.1 + 0.8 * i / 15) for i in range(16)] if round(a * 10) % 3], p, hull, size=(0.1, 0.34), seed=seed)
    return floor + 0.35 + radius


def build():
    p = boreal.paints(patch=1.2)
    hull = kit.part('Hull')
    kit.footing(2, p.concrete, hull)
    top = hut(-1.85, -2.7, 3.3, 1.62, p, hull, 2)
    hut(1.85, -2.1, 3.4, 1.55, p, hull, 7)

    # A covered link between them, with a stove pipe and a roof vent that turns.
    boreal.facet('Link', [(0.2, 0.75, 0.4, 2.1, 0.25, 0.05), (2.6, 0.75, 0.4, 2.1, 0.25, 0.05)], p.black, hull)
    boreal.snow('Link snow', boreal.on_flat((0.1, -0.6, 2.1), (2.7, 0.6, 2.1)), p, hull, across=26, along=12, thick=0.2, cover=0.62, seed=9, fade=(0.1, 0.1))
    vent = kit.part('Vent', (2.35, -1.85, top + 0.62), hull, kit.spin('Z', 0.5))
    kit.lathe('Vent post', [(-0.75, 0.24), (-0.6, 0.2), (0, 0.18)], p.plain, at=(2.35, -1.85, top + 0.62), axis='Z', segments=24, parent=hull)
    kit.lathe('Vent cap', [(0.36, 0.38), (0.42, 0.36), (0.56, 0.16), (0.6, 0.04)], p.team, axis='Z', segments=30, parent=vent)
    kit.lathe('Vent base', [(0, 0.3), (0.05, 0.34), (0.08, 0.3)], p.steel, axis='Z', segments=30, parent=vent)
    for i in range(12):
        a = math.tau * i / 12
        boreal.box('Vent vane', (0.16, 0.02, 0.32), (0.29 * math.cos(a), 0.29 * math.sin(a), 0.22), p.steel, bevel=0, rot=(0, 0, math.degrees(a) + 50), parent=vent)
    for x, y, h in ((0.6, -1.5, 1.15), (2.6, 2.1, 1.35)):
        kit.lathe('Stove pipe', [(0, 0.2), (0.1, 0.12), (h, 0.11), (h + 0.02, 0.2), (h + 0.14, 0.2), (h + 0.26, 0.05)], p.plain, at=(x, y, top - 0.12), axis='Z', segments=22, parent=hull)
        kit.lathe('Pipe band', [(h * 0.55, 0.11), (h * 0.55, 0.15), (h * 0.55 + 0.08, 0.15), (h * 0.55 + 0.08, 0.11)], p.team, at=(x, y, top - 0.12), axis='Z', segments=22, parent=hull, ring=True)
    boreal.dish('Dish', 0.55, p, hull, at=(1.35, 1.75, top + 0.6), rot=(0, -32, 195), ribs=10)
    kit.lathe('Dish post', [(0, 0.16), (0.08, 0.06), (0.75, 0.05)], p.grey, at=(1.38, 1.76, top - 0.15), axis='Z', segments=16, parent=hull)
    boreal.aerial((3.0, 1.85, top - 0.05), 2.3, p, hull)

    # The ski rack beside the path: rails, pairs of skis with curled tips, and poles.
    rack = (-3.05, 0.02)
    for w in (-0.8, 0.8):
        boreal.rod('Rack post', (rack[0], rack[1] + w, 0.25), (rack[0] + 0.12, rack[1] + w, 1.75), 0.05, p.plain, hull)
        boreal.rod('Rack stay', (rack[0] + 0.62, rack[1] + w, 0.28), (rack[0] + 0.1, rack[1] + w, 1.45), 0.035, p.plain, hull)
    for z, dx in ((0.7, 0.03), (1.62, 0.11)):
        boreal.rod('Rack rail', (rack[0] + dx, rack[1] - 0.92, z), (rack[0] + dx, rack[1] + 0.92, z), 0.04, p.steel, hull)
    for i in range(7):
        y = rack[1] - 0.72 + i * 0.24 + (0.03 if i % 2 else -0.03)
        lean = 0.05 * ((i * 5) % 3 - 1)
        boreal.sweep('Ski', [(rack[0] - 0.3, y, 0.32), (rack[0] - 0.14, y + lean * 0.4, 1.2), (rack[0] + 0.02, y + lean, 2.1), (rack[0] + 0.02, y + lean, 2.25), (rack[0] - 0.07, y + lean, 2.38)], 0.03, 0.12, p.team if i % 4 < 2 else p.steel, hull, up=(0, 1, 0), bevel=0, ends=(1, 0.6))
        if i % 2:
            boreal.rod('Ski pole', (rack[0] - 0.26, y + 0.13, 0.32), (rack[0] + 0.02, y + 0.12, 1.85), 0.014, p.dark, hull, 8)
    # A sledge, boxes, lamps and shovelled banks either side of the paths.
    boreal.lamp_post((-3.35, 3.2, 0.28), 2.5, p, hull, lean=(0, -0.42))
    for w in (-0.24, 0.24):
        boreal.sweep('Sledge runner', [(-3.45, -3.1 + w, 0.36), (-2.5, -3.1 + w, 0.34), (-2.2, -3.1 + w, 0.42), (-2.08, -3.1 + w, 0.62)], 0.05, 0.04, p.steel, hull, bevel=0)
    for i, (x, y, w, d, h) in enumerate(((-2.2, 0.0, 1.0, 1.0, 0.4), (-2.9, 3.1, 1.2, 0.7, 0.35), (0.6, 3.3, 5.0, 0.75, 0.6), (0.5, -3.35, 5.0, 0.7, 0.6), (-1.0, 0.05, 2.0, 0.9, 0.6), (3.35, 0.1, 0.7, 2.2, 0.6), (-3.3, -0.98, 0.6, 0.5, 0.24))):
        boreal.heap((x, y, 0.28), (w, d, h), p, hull, seed=i + 21)
    boreal.box('Sledge bed', (0.95, 0.62, 0.05), (-2.85, -3.1, 0.55), p.lagging, bevel=0.01, parent=hull)
    boreal.box('Sledge load', (0.5, 0.44, 0.32), (-2.95, -3.1, 0.73), p.team, bevel=0.03, parent=hull)
    return hull, vent


if __name__ == '__main__':
    kit.preview(build, 'dormitory', building=True)
