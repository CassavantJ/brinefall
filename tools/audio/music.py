"""Composes and plays the game's music: one piece in three layers that always line up.

    M:/Blender/app/5.3/python/bin/python.exe tools/audio/music.py M:/GameDev/Brinefall/art-out/audio     (needs numpy)

M_Calm is always there. M_Battle comes in over it when shots are fired, and M_Flood when the tide is in.
All three are 32 bars of D minor at 88 beats a minute and loop without a seam.
"""
import functools
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from synth import *

BEAT = 60 / 88
BAR = 4 * BEAT
BARS = 32
TOTAL = secs(BARS * BAR)
NAMES = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}


def hz(name):
    return 440 * 2 ** ((NAMES[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)


# Two bars to a chord would drag, so there's one each, in four phrases of eight.
CHORDS = {
    'Dm': ('D2', 'A3', 'D4', 'F4'), 'Dm/C': ('C2', 'A3', 'D4', 'F4'), 'Bb': ('Bb1', 'Bb3', 'D4', 'F4'), 'Gm': ('G1', 'Bb3', 'D4', 'G4'),
    'F': ('F1', 'A3', 'C4', 'F4'), 'C': ('C2', 'G3', 'C4', 'E4'), 'Asus': ('A1', 'A3', 'D4', 'E4'), 'A': ('A1', 'A3', 'C#4', 'E4'), 'Eb': ('Eb2', 'G3', 'Bb3', 'Eb4'),
}
SONG = ('Dm Dm/C Bb Gm Dm F C Asus ' 'Gm Dm Bb C Gm Dm Eb A ' 'Dm Dm/C Bb Gm Dm F C A ' 'Bb C Dm Dm Bb C Asus A').split()
# (bar, beat, length in beats, note). A slow call that climbs, answers itself lower, and only resolves at the loop.
MELODY = [
    (0, 0, 3, 'A4'), (0, 3, 1, 'D5'), (1, 0, 3, 'C5'), (1, 3, 1, 'A4'), (2, 0, 4, 'Bb4'), (3, 0, 2, 'A4'), (3, 2, 2, 'G4'),
    (4, 0, 3, 'A4'), (4, 3, 1, 'D5'), (5, 0, 2, 'F5'), (5, 2, 2, 'E5'), (6, 0, 4, 'C5'), (7, 0, 4, 'D5'),
    (10, 0, 2, 'F4'), (10, 2, 2, 'D4'), (11, 0, 4, 'E4'), (14, 0, 3, 'G4'), (14, 3, 1, 'Bb4'), (15, 0, 4, 'A4'),
    (16, 0, 3, 'A4'), (16, 3, 1, 'D5'), (17, 0, 3, 'C5'), (17, 3, 1, 'D5'), (18, 0, 2, 'F5'), (18, 2, 2, 'D5'), (19, 0, 4, 'Bb4'),
    (20, 0, 3, 'A4'), (20, 3, 1, 'D5'), (21, 0, 2, 'A5'), (21, 2, 2, 'F5'), (22, 0, 3, 'G5'), (22, 3, 1, 'E5'), (23, 0, 4, 'C#5'),
    (24, 0, 2, 'D5'), (24, 2, 2, 'F5'), (25, 0, 2, 'E5'), (25, 2, 2, 'G5'), (26, 0, 6, 'A5'), (28, 0, 2, 'F5'), (28, 2, 2, 'D5'), (29, 0, 4, 'E5'), (30, 0, 4, 'D5'), (31, 0, 4, 'C#5'),
]


class Tape:
    """Stereo, and what runs off the end goes back to the start."""

    def __init__(self):
        self.sound = np.zeros((2, TOTAL))

    def put(self, x, at, loud=1.0, pan=0.0):
        i = secs(at) % TOTAL
        for side, share in enumerate((np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4))):
            rest = x * loud * share
            where = i
            while len(rest):
                n = min(len(rest), TOTAL - where)
                self.sound[side, where:where + n] += rest[:n]
                rest, where = rest[n:], 0

    def finish(self, name, echo, wet, peak, low_cut=34):
        x = np.stack([self._cut(s, low_cut) for s in self.sound])
        x = wrap_reverb(x, echo, wet)
        level = np.sqrt(np.mean(x ** 2))
        x = np.tanh(x / (level * 5.5)) * 5.5
        save(folder / f'{name}.wav', x, peak, loop=True)
        print(name, f'{TOTAL / RATE:.2f} s, rms {20 * np.log10(np.sqrt(np.mean((x / np.abs(x).max() * peak) ** 2))):.1f} dB')

    @staticmethod
    def _cut(x, low_cut):
        # Round the loop, so that filtering doesn't make a seam.
        f = np.fft.rfft(x)
        f *= 1 - 1 / np.sqrt(1 + (np.fft.rfftfreq(len(x), 1 / RATE) / low_cut) ** 6)
        return np.fft.irfft(f, len(x))


@functools.lru_cache(None)
def strings(pitch, length, bright=1.0, voices=3, attack=0.5, release=0.9):
    """A section of players, none of them quite together."""
    rng = np.random.default_rng(int(pitch * 100) + int(length * 10))
    out = np.zeros(secs(length))
    for _ in range(voices):
        hz_ = pitch * 2 ** (rng.normal(0, 5) / 1200)
        count = int(min(14, 7500 / hz_))
        out += tone(length, hz_, [(k, bright ** (k - 1) / k ** 1.15, 0) for k in range(1, count + 1)], 0.0035, rng.uniform(4.6, 5.6), rng.uniform(0, 6))
    return out / voices * swell(length, attack, release)


@functools.lru_cache(None)
def horn(pitch, length):
    """Soft brass that opens up as the note grows."""
    t = clock(length)
    out = np.zeros(len(t))
    turn = 2 * np.pi * pitch * t + 0.018 * np.sin(2 * np.pi * 5.1 * t) * np.clip(t - 0.4, 0, 1) * 4
    grow = np.clip(t / 0.35, 0, 1) * (0.75 + 0.25 * np.clip(t / 1.2, 0, 1))
    for k in range(1, 9):
        out += np.sin(turn * k + k) * np.exp(-0.42 * (k - 1) / np.maximum(grow, 0.15)) / k ** 0.4
    return out * swell(length, 0.12, 0.35)


@functools.lru_cache(None)
def glass(pitch, length=3.2):
    return tone(length, pitch, [(1, 1, 0.9), (2.0, 0.35, 0.6), (3.0, 0.2, 0.3), (5.4, 0.14, 0.12), (8.9, 0.06, 0.05)]) * np.minimum(clock(length) / 0.004, 1)


@functools.lru_cache(None)
def spiccato(pitch, accent):
    """A short bow stroke."""
    rng = np.random.default_rng(int(pitch * 10) + accent)
    x = sum(tone(0.32, pitch * 2 ** (rng.normal(0, 6) / 1200), [(k, 1 / k ** (0.95 if accent else 1.25), 0.16 / k ** 0.35) for k in range(1, 16)], phase=rng.uniform(0, 6)) for _ in range(3))
    return (x / 3 + band(noise(0.32, rng), 2800, 0.7) * fall(0.32, 0.012) * 0.25) * np.minimum(clock(0.32) / 0.006, 1) * np.minimum((0.32 - clock(0.32)) / 0.05, 1)


@functools.lru_cache(None)
def choir(pitch, length):
    """Voices on a dark 'oh': a bright tone pushed through a throat."""
    rng = np.random.default_rng(int(pitch * 7))
    out = np.zeros(secs(length))
    for _ in range(4):
        hz_ = pitch * 2 ** (rng.normal(0, 9) / 1200)
        out += tone(length, hz_, [(k, (np.exp(-((hz_ * k - 430) / 190) ** 2) + 0.55 * np.exp(-((hz_ * k - 820) / 230) ** 2) + 0.12 * np.exp(-((hz_ * k - 2500) / 500) ** 2) + 0.05 / k), 0) for k in range(1, int(3600 / hz_) + 1)], 0.006, rng.uniform(4.8, 5.9), rng.uniform(0, 6))
    return out / 4 * swell(length, 0.9, 1.0)


@functools.lru_cache(None)
def drum(kind, take):
    rng = np.random.default_rng(900 + take * 7 + len(kind))
    if kind == 'big':
        return clip(layer(1.8, (sweep(1.8, 118, 43, 0.045) * fall(1.8, 0.42, 0.002), 0, 1.6), (low(noise(0.3, rng), 700) * fall(0.3, 0.03), 0, 3)), 1.5)
    if kind == 'skin':
        return layer(0.7, (sweep(0.7, 210, 96, 0.03) * fall(0.7, 0.13, 0.002), 0, 1.1), (band(noise(0.2, rng), 900, 0.9) * fall(0.2, 0.02), 0, 2))
    if kind == 'iron':
        return ring(1.1, 530, 60 + take, 9, 0.22) * 0.4 + layer(1.1, (high(noise(0.05, rng), 2500) * fall(0.05, 0.006), 0, 0.5))
    return high(noise(0.12, rng), 5200) * fall(0.12, 0.014 if kind == 'tick' else 0.04)


def calm():
    tape = Tape()
    rng = np.random.default_rng(1)
    for bar, name in enumerate(SONG):
        root, *upper = CHORDS[name]
        at = bar * BAR
        tape.put(strings(hz(root), BAR + 0.9, 0.62, 2, 0.35, 1.1), at, 0.34)
        tape.put(tone(BAR + 0.6, hz(root), [(1, 1, 0), (2, 0.25, 0)]) * swell(BAR + 0.6, 0.3, 0.9), at, 0.26)
        for i, note in enumerate(upper):
            tape.put(strings(hz(note), BAR + 1.3, 0.72, 3, 0.8, 1.3), at, 0.12, (-0.55, 0.0, 0.55)[i])
        # Glass runs over the chord like light on water, and thins out to let the horn speak.
        steps = [upper[0], upper[2], upper[1], upper[2]]
        for k in range(8):
            if (bar // 8) % 2 == 0 and k % 2 and rng.random() < 0.55 or rng.random() < 0.12:
                continue
            tape.put(glass(hz(steps[k % 4]) * (2 if k < 4 else 4)), at + k * BEAT / 2 + rng.normal(0, 0.006), rng.uniform(0.05, 0.1), rng.uniform(-0.8, 0.8))
    for bar, beat, length, note in MELODY:
        tape.put(horn(hz(note) / 2, length * BEAT + 0.3), bar * BAR + beat * BEAT, 0.13, -0.15)
        if bar >= 16:
            tape.put(strings(hz(note), length * BEAT + 0.5, 0.7, 3, 0.25, 0.5), bar * BAR + beat * BEAT, 0.12, 0.25)
    tape.finish('M_Calm', room(3.2, 0.9, 5, 3400), 0.55, 0.8)


def battle():
    tape = Tape()
    rng = np.random.default_rng(2)
    run = (0, 0, 1, 0, 2, 0, 1, 0, 0, 0, 1, 0, 3, 2, 1, 0)
    for bar, name in enumerate(SONG):
        root, *upper = CHORDS[name]
        at = bar * BAR
        low_ = hz(root) * (2 if hz(root) < 52 else 1)
        ladder = (low_, low_ * 1.5 if name != 'Eb' else low_ * 1.5, low_ * 2, hz(upper[2]) / 2)
        for k, step in enumerate(run):
            accent = int(k % 4 == 0)
            tape.put(spiccato(ladder[step] * 2, accent), at + k * BEAT / 4 + rng.normal(0, 0.003), 0.62 if accent else 0.4, -0.35)
            if k % 2 == 0:
                tape.put(spiccato(ladder[step], accent), at + k * BEAT / 4, 0.4 if accent else 0.28, 0.3)
        # Drums: three against four in the first phrase of each pair, straight and heavier in the second.
        heavy = (bar // 8) % 2
        for k in ((0, 6, 10) if not heavy else (0, 4, 7, 10, 12)):
            tape.put(drum('big', k % 3), at + k * BEAT / 4, 0.42 if k == 0 else 0.28, 0.05)
        for k in ((3, 8, 11, 14, 15) if not heavy else (2, 3, 6, 8, 11, 14, 15)):
            tape.put(drum('skin', k % 4), at + k * BEAT / 4 + rng.normal(0, 0.004), rng.uniform(0.26, 0.42), rng.uniform(-0.6, 0.6))
        for k in range(16):
            tape.put(drum('tick', k), at + k * BEAT / 4, 0.2 if k % 4 == 2 else 0.09, 0.5)
        if bar % 2:
            tape.put(drum('iron', bar % 3), at + 3 * BEAT, 0.3, -0.5)
        if bar % 8 == 7:
            for k in range(8):
                tape.put(drum('big', k % 3), at + (2 + k / 4) * BEAT, 0.16 + 0.05 * k, 0)
        # Low brass leans on the changes.
        if bar % 2 == 0 or bar % 8 >= 6:
            for note, pan in ((root, 0.0), (upper[0], -0.3), (upper[1], 0.3)):
                pitch = hz(note) * (2 if hz(note) < 60 else 0.5 if hz(note) > 200 else 1)
                tape.put(horn(pitch, 1.5 * BEAT), at, 0.17, pan)
                tape.put(horn(pitch, 0.6 * BEAT), at + 2.5 * BEAT, 0.13, pan)
    tape.finish('M_Battle', room(1.8, 0.45, 6, 4000), 0.32, 0.85, 58)


def flood():
    tape = Tape()
    rng = np.random.default_rng(3)
    for bar, name in enumerate(SONG):
        root, *upper = CHORDS[name]
        at = bar * BAR
        deep = hz(root) * (1 if hz(root) > 48 else 2) / 1
        # A swell on every beat, like a hull working.
        for k in range(4):
            tape.put(tone(BEAT, deep, [(1, 1, 0), (2, 0.6, 0), (3, 0.35, 0), (4, 0.2, 0), (5, 0.1, 0)]) * swell(BEAT, 0.09, BEAT * 0.75), at + k * BEAT, 0.42 if k == 0 else 0.3)
        for i, note in enumerate(upper):
            tape.put(choir(hz(note), BAR + 1.2), at, 0.3, (-0.6, 0.0, 0.6)[i])
        tape.put(choir(hz(upper[0]) / 2, BAR + 1.2), at, 0.34, 0.1)
        # High strings shiver.
        top = hz(upper[2]) * 2
        shiver = strings(top, BAR + 0.6, 0.6, 3, 0.4, 0.6) * (0.55 + 0.45 * np.sin(2 * np.pi * clock(BAR + 0.6) * 16 / BAR * 2))
        tape.put(shiver, at, 0.07, 0.5 if bar % 2 else -0.5)
        if bar % 4 == 3:
            t = clock(BAR)
            for side in (-0.7, 0.7):
                tape.put(band(noise(BAR, rng), 900, 1.0) * (t / BAR) ** 3 * np.minimum((BAR - t) / 0.04, 1), at, 0.7, side)
        if bar % 4 == 0:
            tape.put(drum('big', 1), at, 0.7)
            tape.put(low(noise(4.0, rng), 300) * fall(4.0, 1.1, 0.01), at, 0.9)
    for bar, beat, length, note in MELODY:
        if 8 <= bar < 16 or bar >= 24:
            tape.put(horn(hz(note) / 2, length * BEAT + 0.3), bar * BAR + beat * BEAT, 0.2, 0.2)
    tape.finish('M_Flood', room(4.0, 1.2, 7, 2800), 0.5, 0.85)


folder = pathlib.Path(sys.argv[1])
if __name__ == '__main__':
    import multiprocessing

    jobs = [multiprocessing.Process(target=job) for job in (calm, battle, flood)]
    for job in jobs:
        job.start()
    for job in jobs:
        job.join()
    sys.exit(max(job.exitcode for job in jobs))
