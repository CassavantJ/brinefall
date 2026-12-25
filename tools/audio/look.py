"""Pictures and numbers for sounds, for checking them without ears.

    M:/Blender/app/5.3/python/bin/python.exe tools/audio/look.py <audio folder> <name> ...     (no names: numbers for all)
"""
import pathlib
import struct
import sys
import wave
import zlib

import numpy as np


def read(path):
    with wave.open(str(path)) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, f.getnchannels()).astype(float) / 32768
        return x, f.getframerate()


folder, names = pathlib.Path(sys.argv[1]), sys.argv[2:]
rows = []
for path in sorted(folder.glob('*.wav')):
    x, rate = read(path)
    mono = x.mean(axis=1)
    if not names:
        f = np.abs(np.fft.rfft(mono)) ** 2
        hz = np.fft.rfftfreq(len(mono), 1 / rate)
        loud = np.sqrt(np.convolve(mono ** 2, np.ones(2400) / 2400, 'same'))
        share = [f[(hz >= a) & (hz < b)].sum() / f.sum() for a, b in ((0, 60), (60, 250), (250, 2000), (2000, 24000))]
        lasts = np.nonzero(loud > loud.max() * 0.01)[0]
        print(f'{path.stem:18s} {len(x) / rate:6.2f} s, heard {(lasts[-1] - lasts[0]) / rate:6.2f}, loudest {20 * np.log10(loud.max()):6.1f} dB, below 60 / 250 / 2000 Hz / above: ' + ' '.join(f'{s:4.0%}' for s in share) + f', jump at the loop {abs(mono[0] - mono[-1]):.3f}')
    elif path.stem in names:
        size, wide = 2048, 420
        starts = np.linspace(0, max(1, len(mono) - size), wide).astype(int)
        frames = np.stack([np.pad(mono[s:s + size], (0, max(0, size - len(mono[s:s + size])))) * np.hanning(size) for s in starts])
        power = 20 * np.log10(np.abs(np.fft.rfft(frames)) + 1e-6)
        bins = np.geomspace(1.5, size / 2 - 1, 180).astype(int)
        shade = np.clip((power[:, bins].T[::-1] - power.max() + 75) / 75, 0, 1)
        rows.append(np.pad(shade, 4, constant_values=0.5))
if rows:
    while len(rows) % 3:
        rows.append(np.zeros_like(rows[0]))
    page = (np.concatenate([np.concatenate(rows[i:i + 3], axis=1) for i in range(0, len(rows), 3)]) * 255).astype(np.uint8)
    h, w = page.shape
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    raw = b''.join(b'\0' + page[y].tobytes() for y in range(h))
    pathlib.Path(folder / 'look.png').write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
