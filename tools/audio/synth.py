"""Small building blocks for making sound out of nothing: noise, tones, envelopes, filters and rooms.

Everything is a numpy array of samples at RATE, mono unless its name says otherwise.
"""
import pathlib
import wave

import numpy as np

RATE = 48000


def secs(t):
    return int(round(t * RATE))


def clock(length):
    return np.arange(secs(length)) / RATE


def noise(length, rng):
    return rng.standard_normal(secs(length))


def spectrum(x, curve):
    """Filters by multiplying each frequency by curve(hz). Fades nothing, so give it sound with a tail."""
    n = len(x)
    size = 1 << (2 * n - 1).bit_length()
    f = np.fft.rfft(x, size)
    f *= curve(np.fft.rfftfreq(size, 1 / RATE))
    return np.fft.irfft(f, size)[:n]


def low(x, hz, steep=2):
    return spectrum(x, lambda f: 1 / np.sqrt(1 + (f / hz) ** (2 * steep)))


def high(x, hz, steep=2):
    return spectrum(x, lambda f: 1 - 1 / np.sqrt(1 + (f / hz) ** (2 * steep)))


def band(x, hz, wide=0.5):
    """Lets through a bell-shaped band this many octaves wide on either side."""
    return spectrum(x, lambda f: np.exp(-0.5 * (np.log2(np.maximum(f, 1) / hz) / wide) ** 2))


def fall(length, tau, attack=0.001):
    t = clock(length)
    return np.minimum(t / attack, 1) * np.exp(-t / tau)


def swell(length, attack, release):
    t = clock(length)
    return np.sin(np.clip(np.minimum(t / attack, (length - t) / release), 0, 1) * np.pi / 2) ** 2


def sweep(length, start, end, tau):
    """A sine that drops (or climbs) from one pitch to another."""
    t = clock(length)
    return np.sin(2 * np.pi * np.cumsum(end + (start - end) * np.exp(-t / tau)) / RATE)


def tone(length, hz, partials, vibrato=0.0, rate=5.0, phase=0.0):
    """Adds up (multiple, loudness, tau) partials. A tau of 0 holds."""
    t = clock(length)
    turn = 2 * np.pi * hz * t + (vibrato * np.sin(2 * np.pi * rate * t) * hz / rate if vibrato else 0) + phase
    out = np.zeros(len(t))
    for multiple, loud, tau in partials:
        if hz * multiple < RATE * 0.45:
            out += loud * np.sin(turn * multiple + multiple * 1.3) * (np.exp(-t / tau) if tau else 1)
    return out


def ring(length, hz, seed, count=9, tau=0.6, spread=2.6):
    """Struck metal: partials that don't line up, higher ones dying sooner."""
    rng = np.random.default_rng(seed)
    out = np.zeros(secs(length))
    for i in range(count):
        multiple = 1 + i * spread * 0.37 + rng.uniform(-0.12, 0.12)
        out += tone(length, hz * multiple, [(1, 1 / (1 + 0.5 * i), tau / (1 + 0.45 * i))], phase=rng.uniform(0, 6))
    return out


def clip(x, drive=1.0):
    return np.tanh(x * drive) / np.tanh(drive)


def add(into, x, at=0.0, loud=1.0):
    i = secs(at)
    n = min(len(x), len(into) - i)
    if n > 0:
        into[i:i + n] += x[:n] * loud
    return into


def layer(length, *parts):
    """Mixes (sound, start, loudness) parts."""
    out = np.zeros(secs(length))
    for x, at, loud in parts:
        add(out, x, at, loud)
    return out


def room(length, tau, seed, dark=3000, early=0.02):
    """The echo of a place, as left and right impulse responses."""
    rng = np.random.default_rng(seed)
    sides = []
    for _ in range(2):
        x = noise(length, rng) * np.exp(-clock(length) / tau)
        x[:secs(early)] *= np.linspace(0, 1, secs(early))
        x = low(x, dark, 1)
        sides.append(x / np.sqrt(np.sum(x ** 2)))
    return np.stack(sides)


def convolve(x, y):
    n = len(x) + len(y) - 1
    size = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(y, size), size)[:n]


def wrap_reverb(stereo, impulse, wet):
    """Echoes that run off the end come back in at the start, so a loop has no seam."""
    n = stereo.shape[1]
    out = stereo.copy()
    for side in range(2):
        tail = np.zeros(n)
        m = min(n, impulse.shape[1])
        tail[:m] = impulse[side, :m]
        out[side] += wet * np.fft.irfft(np.fft.rfft(stereo[side]) * np.fft.rfft(tail), n)
    return out


def carry(x):
    """Moves weight from the rumble that small speakers drop into the range that everyone hears."""
    def curve(f):
        rumble = 1 / np.sqrt(1 + (42 / np.maximum(f, 1)) ** 6)
        return rumble * (1 - 0.5 / (1 + (f / 75) ** 4)) * (1 + 1.6 / (1 + (1100 / np.maximum(f, 1)) ** 2))
    return spectrum(x, curve)


def save(path, x, peak=0.89, loop=False):
    """Mono or stereo, 16 bits, with short fades so nothing clicks."""
    x = np.atleast_2d(np.asarray(x, dtype=np.float64))
    x = x - x.mean(axis=1, keepdims=True)
    if not loop:
        fade = min(secs(0.02), x.shape[1] // 4)
        x[:, -fade:] *= np.linspace(1, 0, fade)
        x[:, :secs(0.0008)] *= np.linspace(0, 1, secs(0.0008))
    x = x / max(np.abs(x).max(), 1e-9) * peak
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(x.shape[0])
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((x.T * 32767).round().astype('<i2').tobytes())
