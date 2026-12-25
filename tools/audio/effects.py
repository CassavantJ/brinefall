"""Makes every sound effect in the game.

    M:/Blender/app/5.3/python/bin/python.exe tools/audio/effects.py M:/GameDev/Brinefall/art-out/audio     (needs numpy)

Names ending in a number are variations: the game picks one at random.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from synth import *

out = pathlib.Path(sys.argv[1])
made = []


def give(name, x, peak=0.89, loop=False):
    if not loop and np.ndim(x) == 1:
        x = carry(x)
    save(out / f'S_{name}.wav', x, peak, loop)
    made.append((name, np.atleast_2d(x).shape[1] / RATE))


def crackle(length, rate, rng, tau):
    """Falling grit and debris."""
    x = np.zeros(secs(length))
    at = 0.0
    while True:
        at += rng.exponential(1 / (rate * max(0.05, np.exp(-at / tau))))
        if at >= length - 0.05:
            return x
        size = rng.uniform(0.002, 0.012)
        add(x, noise(size * 4, rng) * fall(size * 4, size), at, rng.uniform(0.1, 1) ** 2 * np.exp(-at / tau))


def open_air(x, rng, wet=0.25, tau=0.5, dark=1800):
    """The way a shot rolls away over flat ground."""
    return layer(len(x) / RATE + tau * 3, (x, 0, 1), (convolve(x, room(tau * 3, tau, int(rng.integers(1e6)), dark)[0]), 0, wet))


def boom(size, rng):
    """An explosion. Size 0 is a grenade and 1 is a magazine going up."""
    length = 1.4 + 2.2 * size
    crack = high(noise(0.12, rng), 1500) * fall(0.12, 0.012)
    body = clip(low(noise(length, rng), 900 - 500 * size) * fall(length, 0.14 + 0.3 * size, 0.002) * 6, 2)
    sub = sweep(length, 120 - 45 * size, 34, 0.09 + 0.1 * size) * fall(length, 0.25 + 0.4 * size, 0.004)
    roll = low(noise(length, rng), 220) * swell(length, 0.12, length * 0.85) * 5
    grit = band(crackle(length, 90, rng, 0.35 + 0.5 * size), 2600, 1.0)
    return open_air(clip(layer(length, (crack, 0, 0.8), (body, 0, 1), (sub, 0, 1.5), (roll, 0.05, 0.35 * size), (grit, 0.08, 0.7)), 1.6), rng, 0.3, 0.35 + 0.5 * size)


def weapons():
    for i in range(1, 5):
        rng = np.random.default_rng(100 + i)
        shot = layer(0.4, (high(noise(0.05, rng), 1200) * fall(0.05, 0.006), 0, 1), (band(noise(0.2, rng), 700 * rng.uniform(0.9, 1.15), 0.8) * fall(0.2, 0.025), 0, 3), (sweep(0.15, 260, 90, 0.02) * fall(0.15, 0.03), 0, 0.9), (ring(0.12, 2900, i, 4, 0.03), 0.028, 0.10))
        give(f'Rifle{i}', open_air(clip(shot, 2), rng, 0.22, 0.25))
    for i in range(1, 4):
        rng = np.random.default_rng(130 + i)
        gun = layer(1.2, (high(noise(0.08, rng), 900) * fall(0.08, 0.01), 0, 1), (low(noise(0.8, rng), 1100) * fall(0.8, 0.07), 0, 4), (sweep(0.9, 150 * rng.uniform(0.94, 1.06), 42, 0.05) * fall(0.9, 0.16), 0, 1.7), (ring(0.8, 420, i, 7, 0.16), 0.05, 0.08))
        give(f'Cannon{i}', open_air(clip(gun, 2.4), rng, 0.3, 0.5))
    for i in range(1, 3):
        rng = np.random.default_rng(150 + i)
        thump = layer(1.3, (sweep(1.0, 210, 38, 0.045) * fall(1.0, 0.2), 0, 2), (low(noise(0.6, rng), 500) * fall(0.6, 0.09), 0, 4), (band(noise(0.9, rng), 480, 0.6) * swell(0.9, 0.05, 0.8) , 0.03, 0.5), (ring(1.2, 190, 5 + i, 8, 0.35), 0, 0.12))
        give(f'Mortar{i}', open_air(clip(thump, 2), rng, 0.3, 0.5))
        shell = layer(1.0, (band(noise(0.9, rng), 1500, 0.35) * swell(0.9, 0.08, 0.8), 0, 1), (sweep(0.9, 900, 420, 0.3) * swell(0.9, 0.1, 0.75), 0, 0.1), (low(noise(0.2, rng), 800) * fall(0.2, 0.03), 0, 3))
        give(f'Launch{i}', open_air(shell, rng, 0.2, 0.4))
        # Light: a capacitor whine that lets go.
        t = clock(0.9)
        beam = tone(0.9, 640 + 40 * i, [(1, 1, 0.3), (2.01, 0.6, 0.22), (3.02, 0.5, 0.16), (5.03, 0.35, 0.1), (8.1, 0.2, 0.06)]) * (1 + 0.5 * np.sin(2 * np.pi * 58 * t))
        give(f'Beam{i}', open_air(clip(layer(1.1, (beam, 0.02, 0.8), (high(noise(0.4, rng), 5000) * fall(0.4, 0.05), 0, 0.4), (sweep(0.5, 1900, 240, 0.05) * fall(0.5, 0.1), 0, 0.6)), 1.4), rng, 0.3, 0.6, 5000))
        # Slag: a roar with bubbles in it.
        t = clock(0.8)
        roar = low(noise(0.8, rng), 700) * swell(0.8, 0.06, 0.6) * (1 + 0.5 * np.sin(2 * np.pi * (17 + 5 * np.sin(t * 9)) * t))
        give(f'Slag{i}', layer(0.9, (roar, 0, 3), (band(noise(0.8, rng), 3200, 0.7) * swell(0.8, 0.05, 0.7), 0, 0.4), (band(crackle(0.8, 60, rng, 1), 900, 0.6), 0, 1.5)))
        # Quills: a wet snap and a flutter.
        t = clock(0.5)
        flutter = band(noise(0.5, rng), 2400, 0.4) * fall(0.5, 0.12) * (0.5 + 0.5 * np.sin(2 * np.pi * 62 * t))
        give(f'Quill{i}', open_air(layer(0.6, (sweep(0.12, 900, 180, 0.012) * fall(0.12, 0.022), 0, 1), (high(noise(0.03, rng), 2500) * fall(0.03, 0.004), 0, 0.8), (flutter, 0.02, 0.5)), rng, 0.15, 0.2))
        spit = layer(1.2, (sweep(0.5, 150, 330, 0.12) * swell(0.5, 0.03, 0.4), 0, 1), (band(noise(0.9, rng), 600, 0.7) * swell(0.9, 0.05, 0.8), 0.05, 1.2), (band(crackle(0.9, 50, rng, 0.6), 1400, 0.5), 0.1, 1.4))
        give(f'Spore{i}', open_air(spit, rng, 0.2, 0.3))
        # Sound itself: two notes a hair apart, beating.
        note = 98 * (1.0 if i == 1 else 1.122)
        wub = tone(1.3, note, [(1, 1, 0.45), (2, 0.8, 0.35), (3, 0.5, 0.25), (4.02, 0.35, 0.2), (6.03, 0.2, 0.12)]) + tone(1.3, note * 1.06, [(1, 0.8, 0.45), (2, 0.6, 0.3), (3.01, 0.4, 0.2)])
        give(f'Sonic{i}', open_air(clip(layer(1.4, (wub, 0, 1), (sweep(0.4, 420, 60, 0.04) * fall(0.4, 0.09), 0, 1.6), (high(noise(0.1, rng), 3000) * fall(0.1, 0.012), 0, 0.3)), 1.5), rng, 0.35, 0.8, 2500))
    for i in range(1, 4):
        rng = np.random.default_rng(170 + i)
        give(f'Ping{i}', layer(0.4, (ring(0.35, 1500 * rng.uniform(0.8, 1.3), i, 6, 0.06), 0, 0.4), (high(noise(0.03, rng), 2000) * fall(0.03, 0.004), 0, 1), (band(crackle(0.3, 60, rng, 0.1), 3000, 0.8), 0.01, 0.6)))
        give(f'Dirt{i}', layer(0.5, (low(noise(0.3, rng), 600) * fall(0.3, 0.04), 0, 3), (band(crackle(0.45, 130, rng, 0.12), 1800, 1), 0.01, 1)))


def blasts():
    for i in range(1, 4):
        give(f'BoomSmall{i}', boom(0.12, np.random.default_rng(200 + i)))
        give(f'BoomMiddle{i}', boom(0.5, np.random.default_rng(210 + i)))
    for i in range(1, 3):
        give(f'BoomLarge{i}', boom(1.0, np.random.default_rng(220 + i)))
        rng = np.random.default_rng(230 + i)
        fallen = boom(0.7, rng)
        rubble = layer(4.5, *[(low(noise(0.5, rng), rng.uniform(250, 900)) * fall(0.5, rng.uniform(0.04, 0.12)), at, rng.uniform(1, 3.5) * np.exp(-at / 1.6)) for at in np.sort(rng.uniform(0.2, 3.6, 34))], *[(ring(1.2, rng.uniform(140, 520), int(rng.integers(999)), 8, 0.35), at, 0.16) for at in rng.uniform(0.2, 2.2, 6)], (band(crackle(4.3, 120, rng, 1.4), 2200, 1.1), 0.1, 1.2))
        give(f'Collapse{i}', clip(layer(5, (fallen, 0, 1), (rubble, 0.15, 0.5)), 1.4))
    # A soldier going down is only a thud and some kit.
    for i in range(1, 3):
        rng = np.random.default_rng(240 + i)
        give(f'Fall{i}', layer(0.6, (low(noise(0.3, rng), 240) * fall(0.3, 0.05), 0, 4), (ring(0.3, 1100, i, 5, 0.05), 0.05, 0.12), (band(crackle(0.4, 40, rng, 0.2), 1500, 0.8), 0.04, 0.8)))


def bell(hz, length=1.6, tau=0.5, bright=1.0):
    return tone(length, hz, [(1, 1, tau), (2.0, 0.55 * bright, tau * 0.6), (3.01, 0.3 * bright, tau * 0.4), (4.17, 0.22 * bright, tau * 0.25), (6.8, 0.1 * bright, tau * 0.12)]) * np.minimum(clock(length) / 0.002, 1)


D, E, F, G, A, B, C = 293.66, 329.63, 349.23, 392.0, 440.0, 466.16, 523.25


def interface():
    rng = np.random.default_rng(300)
    hall = lambda x, wet=0.35: open_air(x, rng, wet, 0.6, 4500)
    give('Click', layer(0.09, (sweep(0.06, 1500, 700, 0.008) * fall(0.06, 0.01), 0, 1), (high(noise(0.01, rng), 3000) * fall(0.01, 0.002), 0, 0.4)), 0.5)
    give('Denied', layer(0.3, (tone(0.11, 185, [(1, 1, 0), (2, 0.5, 0), (3, 0.35, 0)]) * swell(0.11, 0.005, 0.03), 0, 1), (tone(0.13, 155, [(1, 1, 0), (2, 0.5, 0), (3, 0.35, 0)]) * swell(0.13, 0.005, 0.05), 0.13, 1)), 0.5)
    give('Placed', layer(0.9, (low(noise(0.4, rng), 420) * fall(0.4, 0.06), 0, 4), (sweep(0.4, 130, 48, 0.04) * fall(0.4, 0.12), 0, 1.5), (ring(0.8, 260, 3, 8, 0.2), 0.03, 0.2), (band(crackle(0.6, 80, rng, 0.2), 1800, 0.8), 0.05, 0.8)))
    give('Finished', hall(layer(1.8, (bell(D * 2), 0, 0.7), (bell(A * 2), 0.11, 0.8))), 0.7)
    give('Trained', hall(layer(1.0, (bell(A * 2, 0.9, 0.22), 0, 0.7))), 0.5)
    give('Great', hall(layer(3.2, *[(bell(n, 2.4, 0.9), 0.13 * i, 0.7) for i, n in enumerate((D, A, D * 2, F * 2, A * 2))], (tone(2.4, D / 2, [(k, 1 / k, 0) for k in range(1, 9)]) * swell(2.4, 0.3, 1.8), 0, 0.5))), 0.8)
    give('Upgraded', hall(layer(2.2, *[(bell(n, 1.8, 0.6), 0.09 * i, 0.7) for i, n in enumerate((D, G, A, D * 2))])), 0.75)
    give('PowerReady', hall(layer(2.4, (tone(1.8, D, [(1, 1, 0), (1.5, 0.7, 0), (2, 0.6, 0), (3, 0.3, 0)]) * swell(1.8, 0.7, 0.9), 0, 0.5), (bell(D * 4, 1.4, 0.5), 0.62, 0.6))), 0.75)
    # The menus: the pointer passing over something, a screen opening and a match being launched.
    soft = np.random.default_rng(310)
    give('Hover', layer(0.05, (sweep(0.03, 2600, 1900, 0.006) * fall(0.03, 0.006), 0, 1), (high(noise(0.006, soft), 5000) * fall(0.006, 0.001), 0, 0.15)), 0.22)
    give('Open', hall(layer(0.7, (band(noise(0.35, soft), 1500, 0.7) * swell(0.35, 0.16, 0.18), 0, 0.5), (tone(0.4, D * 2, [(1, 1, 0.12), (2, 0.3, 0.06)]) * swell(0.4, 0.01, 0.3), 0.1, 0.25)), 0.3), 0.32)
    give('Begin', hall(layer(3.6, (sweep(2.6, 92, 36, 0.12) * fall(2.6, 0.7), 0, 2.2), (low(noise(1.2, soft), 380) * fall(1.2, 0.18), 0, 3), (tone(3.0, D / 2, [(k, 1 / k ** 1.2, 0) for k in range(1, 10)]) * swell(3.0, 0.08, 2.4), 0.02, 0.35), (bell(D * 2, 2.4, 0.9), 0.05, 0.3)), 0.6), 0.8)
    t = clock(2.6)
    give('PowerUsed', hall(clip(layer(3.4, (sweep(2.6, 48, 110, 1.2) * swell(2.6, 0.9, 0.9), 0, 1.4), (band(noise(2.6, rng), 700, 0.9) * (t / 2.6) ** 2, 0, 1.4), (sweep(0.8, 150, 34, 0.08) * fall(0.8, 0.25), 2.55, 2.4), (low(noise(0.8, rng), 900) * fall(0.8, 0.12), 2.55, 4)), 1.5), 0.4))
    alarm = np.concatenate([tone(0.17, hz, [(1, 1, 0), (2, 0.6, 0), (3, 0.5, 0), (4, 0.25, 0)]) * swell(0.17, 0.008, 0.05) for hz in (A * 1.5, D * 1.5) * 3])
    give('Alarm', hall(alarm, 0.25), 0.7)
    give('Lost', hall(layer(2.4, (bell(A, 2, 0.7), 0, 0.8), (bell(F, 2, 0.7), 0.2, 0.8), (bell(D, 2.0, 0.8), 0.4, 0.9))), 0.75)
    # Two sirens on far-off poles, winding up out of step.
    def siren(top, start):
        t = clock(7.0)
        pitch = 180 + (top - 180) * np.sin(np.clip((t - start) / 5.6, 0, 1) * np.pi) ** 0.7
        turn = 2 * np.pi * np.cumsum(pitch) / RATE
        return sum(np.sin(turn * k) / k ** 1.3 for k in (1, 2, 3, 4, 5, 6)) * swell(7.0, 1.2, 1.6)
    give('Tide', open_air(low(layer(7.6, (siren(415, 0), 0, 1), (siren(392, 0.5), 0.35, 0.7)), 1900), rng, 1.1, 1.4, 1600), 0.8)
    give('Ebb', hall(layer(3.0, (bell(D, 2.6, 1.0), 0, 0.7), (bell(A, 2.4, 0.9), 0.24, 0.6), (bell(E * 2, 2.2, 0.8), 0.48, 0.5))), 0.7)
    # Each people answers in its own voice: a ship's bell, a hammer, a hollow log and a sonar.
    for i, k in enumerate((1.0, 1.122, 0.891), 1):
        give(f'Meridian{i}', hall(layer(0.9, (bell(A * 2 * k, 0.8, 0.2, 0.6), 0, 0.8), (bell(D * 4 * k, 0.6, 0.12, 0.4), 0.07, 0.5)), 0.2), 0.55)
        give(f'Kharsa{i}', hall(layer(0.7, (ring(0.6, 640 * k, 40 + i, 9, 0.12), 0, 0.5), (low(noise(0.08, rng), 1500) * fall(0.08, 0.012), 0, 2), (ring(0.5, 640 * k * 1.33, 50 + i, 7, 0.08), 0.11, 0.35)), 0.2), 0.55)
        log = lambda hz: tone(0.35, hz, [(1, 1, 0.05), (2.7, 0.4, 0.02), (5.1, 0.15, 0.01)])
        give(f'Orchard{i}', hall(layer(0.7, (log(330 * k), 0, 1), (log(440 * k), 0.09, 0.8), (band(noise(0.4, rng), 3400, 0.5) * swell(0.4, 0.08, 0.3), 0.05, 0.12)), 0.3), 0.55)
        give(f'Boreal{i}', hall(layer(1.4, (tone(1.2, 1180 * k, [(1, 1, 0.16), (2, 0.12, 0.07)]) * np.minimum(clock(1.2) / 0.012, 1), 0, 0.8)), 0.6), 0.5)
    chord = lambda notes, length: sum(tone(length, n, [(k, 1 / k ** 1.4, 0) for k in range(1, 11)], 0.004, 4.6 + i * 0.3) for i, n in enumerate(notes))
    drum = layer(1.6, (sweep(1.5, 130, 44, 0.05) * fall(1.5, 0.4), 0, 2), (low(noise(0.5, rng), 500) * fall(0.5, 0.06), 0, 3))
    give('Victory', hall(layer(8, (drum, 0, 0.7), (chord((D / 2, A / 2, D, F), 1.6) * swell(1.6, 0.05, 0.7), 0, 0.2), (chord((B / 2, F, B, D * 2), 1.6) * swell(1.6, 0.05, 0.7), 1.3, 0.2), (drum, 2.6, 0.9), (chord((D / 2, A / 2, D, 369.99, A, D * 2), 4.6) * swell(4.6, 0.08, 3.4), 2.6, 0.24), (bell(D * 4, 3, 1.2), 2.7, 0.5), (bell(A * 4, 3, 1.0), 2.95, 0.4)), 0.6))
    give('Defeat', hall(layer(8, (drum, 0, 0.8), (chord((D / 2, A / 2, D, F), 2.2) * swell(2.2, 0.2, 1.4), 0, 0.2), (chord((G / 2, B / 2, D, G), 2.2) * swell(2.2, 0.2, 1.4), 1.9, 0.18), (chord((D / 4, A / 4, D / 2, A / 2), 4.0) * swell(4.0, 0.3, 3.4), 3.8, 0.24), (drum, 3.8, 0.6)), 0.7))


def loop(length, fade, rng, build):
    """Makes a little too much and folds the end over the start."""
    x = build(length + fade, rng)
    n, m = secs(length), secs(fade)
    ramp = np.sin(np.linspace(0, np.pi / 2, m))
    head = x[..., :n].copy()
    head[..., :m] = head[..., :m] * ramp + x[..., n:n + m] * ramp[::-1]
    return head


def places():
    def gusts(length, rng, step):
        points = rng.uniform(0.25, 1, int(length / step) + 3)
        return np.interp(clock(length), np.arange(len(points)) * step, points)

    def wind(length, rng):
        return np.stack([low(noise(length, rng), 420) * gusts(length, rng, 2.4) * 2 + band(noise(length, rng), 900, 0.35) * gusts(length, rng, 1.7) ** 3 * 0.8 + high(noise(length, rng), 4000) * gusts(length, rng, 3.1) ** 3 * 0.05 for _ in range(2)])

    def sea(length, rng):
        return np.stack([low(noise(length, rng), 260) * (0.7 + gusts(length, rng, 3)) * 3 + band(noise(length, rng), 1100, 1.1) * gusts(length, rng, 1.3) ** 2 * 0.9 + high(noise(length, rng), 3500) * gusts(length, rng, 0.7) ** 3 * 0.25 for _ in range(2)])

    give('Wind', loop(24, 3, np.random.default_rng(400), wind), 0.7, True)
    give('Sea', loop(20, 3, np.random.default_rng(401), sea), 0.8, True)


for job in (weapons, blasts, interface, places):
    job()
print(len(made), 'sounds,', round(sum(s for _, s in made)), 'seconds')
