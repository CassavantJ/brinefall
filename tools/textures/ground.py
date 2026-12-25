"""Generates the seabed's surfaces from noise. Every texture repeats without a seam.

    python tools/textures/ground.py art-out/ground     (needs numpy; Blender's own Python has it)

Each surface covers 12 metres and makes two files:
  T_<Name>_C  colour, with height in alpha
  T_<Name>_N  normal x and y, then roughness, with ambient occlusion in alpha
"""
import multiprocessing
import pathlib
import struct
import sys
import zlib

import numpy as np

SIZE = 2048
METRES = 12.0


def noise(seed, slope, low=1, high=SIZE):
    """Fractal noise from 0 to 1. Slope sets how soft it is; low and high limit the detail."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(SIZE, 1 / SIZE)
    r = np.hypot(*np.meshgrid(f, f))
    r[0, 0] = 1
    shape = np.where((r >= low) & (r <= high), r ** -slope, 0)
    field = np.fft.ifft2(np.fft.fft2(rng.standard_normal((SIZE, SIZE))) * shape).real
    field = (field - field.mean()) / field.std()
    return np.clip(field / 5 + 0.5, 0, 1).astype(np.float32)


def cells(seed, count, bend=0.0, bend_seed=0):
    """Distance to the nearest cell border, and a random value for each cell."""
    rng = np.random.default_rng(seed)
    jitter = rng.random((count, count, 2))
    value = rng.random((count, count))
    v, u = np.mgrid[0:SIZE, 0:SIZE] / SIZE * count
    if bend:
        u = u + (noise(bend_seed + 1, 1.7, 2) - 0.5) * bend
        v = v + (noise(bend_seed + 2, 1.7, 2) - 0.5) * bend
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    first = np.full(u.shape, 9.0)
    second = first.copy()
    shade = np.zeros(u.shape)
    for dv in (-1, 0, 1):
        for du in (-1, 0, 1):
            cu, cv = (iu + du) % count, (iv + dv) % count
            d = np.hypot(iu + du + jitter[cv, cu, 0] - u, iv + dv + jitter[cv, cu, 1] - v)
            closer = d < first
            second = np.where(closer, first, np.minimum(second, d))
            shade = np.where(closer, value[cv, cu], shade)
            first = np.where(closer, d, first)
    return (second - first).astype(np.float32), shade.astype(np.float32)


def step(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    return np.asarray(a, np.float32) * (1 - t[..., None]) + np.asarray(b, np.float32) * t[..., None]


def colour(code):
    return np.array([int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def flat(code):
    return np.broadcast_to(colour(code), (SIZE, SIZE, 3))


def sand():
    broad, mid, grain = noise(1, 1.9, 2), noise(2, 1.4, 6), noise(3, 0.2, 200)
    v, u = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    # Whole numbers of waves across the tile, pushed about by noise so they fork and fade.
    phase = 2 * np.pi * (46 * v + 9 * u) + (broad - 0.5) * 34 + (mid - 0.5) * 7
    ripple = (0.5 + 0.5 * np.sin(phase)) ** 1.5 * step(noise(4, 1.8, 2), 0.36, 0.6)
    shells, _ = cells(5, 90)
    speck = step(noise(6, 0.6, 120), 0.77, 0.83)
    height = 0.55 * broad + 0.16 * ripple + 0.14 * mid + 0.03 * grain + 0.05 * speck
    c = blend(flat('8f7a5c'), flat('b39c78'), step(broad * 0.6 + mid * 0.4, 0.35, 0.65))
    c = blend(c, flat('6d5b44'), (1 - ripple) * 0.28 + (grain > 0.62) * 0.12)
    c = blend(c, flat('d9cfbc'), speck * 0.75)
    return c, height, 0.88 - 0.1 * ripple + 0.06 * (grain - 0.5), 0.05


def salt():
    broad, mid, grain = noise(11, 1.8, 2), noise(12, 1.2, 8), noise(13, 0.3, 160)
    big, tint = cells(14, 11, 1.1, 60)
    small, _ = cells(15, 46, 1.4, 70)
    # Drying crust buckles upwards along its cracks.
    ridge = np.exp(-(big / 0.075) ** 2) * (0.55 + 0.9 * mid)
    crack = np.exp(-(big / 0.014) ** 2)
    craze = np.exp(-(small / 0.05) ** 2) * step(noise(16, 1.6, 3), 0.45, 0.6)
    height = 0.3 * broad + 0.24 * ridge - 0.2 * crack - 0.05 * craze + 0.12 * mid + 0.035 * grain
    c = blend(flat('bdb3a2'), flat('dcd6ca'), step(mid * 0.5 + tint * 0.5, 0.25, 0.75))
    c = blend(c, flat('a08d72'), step(broad, 0.5, 0.72) * 0.6)
    c = blend(c, flat('efece4'), np.clip(ridge, 0, 1) * 0.75)
    c = blend(c, flat('5a4c3b'), np.clip(crack * 0.85 + craze * 0.35, 0, 1))
    return c, height, 0.74 + 0.18 * (mid - 0.5) - 0.14 * np.clip(ridge, 0, 1), 0.07


def mud():
    broad, mid, grain = noise(21, 2.0, 2), noise(22, 1.5, 6), noise(23, 0.5, 120)
    rills = 1 - np.abs(noise(24, 1.7, 3) * 2 - 1)
    rill = step(rills, 0.9, 0.995)
    height = 0.7 * broad + 0.18 * mid - 0.1 * rill + 0.02 * grain
    pool = 1 - step(height, 0.36, 0.41)
    height = np.maximum(height, 0.375)
    c = blend(flat('3c3227'), flat('5b4d3b'), step(mid * 0.5 + broad * 0.5, 0.35, 0.65))
    c = blend(c, flat('4a4a34'), step(noise(25, 1.6, 4), 0.56, 0.7) * 0.5)
    c = blend(c, flat('1f1a14'), np.clip(pool * 0.75 + rill * 0.4, 0, 1))
    return c, height, 0.42 + 0.22 * (mid - 0.5) - 0.36 * pool, 0.05


def rock():
    broad, mid, grain = noise(31, 2.1, 1), noise(32, 1.7, 4), noise(33, 0.7, 60)
    v = np.mgrid[0:SIZE, 0:SIZE][0] / SIZE
    # Beds of old sea floor: mostly level, each its own colour, worn back at the soft ones.
    layers = v * 11 + (broad - 0.5) * 1.6 + (mid - 0.5) * 0.45
    band = layers % 1
    rng = np.random.default_rng(34)
    which = np.floor(layers).astype(int) % 11
    tone = rng.random(11)[which].astype(np.float32)
    hard = (0.35 + 0.65 * rng.random(11))[which].astype(np.float32)
    shelf = step(band, 0, 0.16) * (1 - step(band, 0.8, 1)) * hard
    blocks, face = cells(35, 9, 0.5, 80)
    split = np.exp(-(blocks / 0.022) ** 2)
    height = 0.5 * shelf + 0.2 * face * hard + 0.25 * mid - 0.22 * split + 0.05 * grain
    c = blend(flat('75685a'), flat('ab9b82'), tone * 0.7 + mid * 0.3)
    c = blend(c, flat('3c342b'), np.clip(split * 0.75 + (1 - step(shelf, 0.05, 0.4)) * 0.45, 0, 1))
    c = blend(c, flat('cfc7b7'), step(broad * 0.5 + noise(37, 1.6, 4) * 0.5, 0.55, 0.66) * 0.5)
    return c, height, 0.86 + 0.12 * (mid - 0.5), 0.3


def write_png(path, pixels):
    data = (np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, n = data.shape
    raw = np.zeros((h, w * n + 1), np.uint8)
    raw[:, 1:] = data.reshape(h, -1)

    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))

    header = struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[n], 0, 0, 0)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(raw.tobytes(), 2)) + chunk(b'IEND', b''))


def make(job):
    name, out = job
    c, height, rough, depth = globals()[name]()
    height = (height - height.min()) / (height.max() - height.min())
    scale = depth * SIZE / METRES
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 * scale
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2 * scale
    long = np.sqrt(dx * dx + dy * dy + 1)
    nx, ny, nz = -dx / long, -dy / long, 1 / long
    around = sum(np.roll(height, s, a) for a in (0, 1) for s in (-24, -10, 10, 24)) / 8
    ao = np.clip(1 - np.clip(around - height, 0, 1) * depth * 22, 0.25, 1)
    title = name.title()
    write_png(out / f'T_{title}_C.png', np.dstack([c, height]))
    write_png(out / f'T_{title}_N.png', np.dstack([nx / 2 + 0.5, ny / 2 + 0.5, rough, ao]))
    seam = float(np.abs(height[0] - height[-1]).mean() / np.abs(np.diff(height, axis=0)).mean())
    # A lit preview, with two copies side by side to show the join.
    sun = np.array([-0.6, -0.45, 0.66])
    lit = np.clip(nx * sun[0] + ny * sun[1] + nz * sun[2], 0, 1)
    gloss = np.clip(nx * -0.33 + ny * -0.25 + nz * 0.91, 0, 1) ** (4 + 220 * (1 - rough) ** 2) * (1 - rough) ** 2
    shown = (c ** 2.2 * (lit * 1.5 + 0.25)[..., None] * ao[..., None] + gloss[..., None] * 0.9) ** (1 / 2.2)
    return name, seam, np.concatenate([shown, shown[:, :SIZE // 2]], 1)[::3, ::3]


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    with multiprocessing.Pool(4) as pool:
        done = pool.map(make, [(n, out) for n in ('sand', 'salt', 'mud', 'rock')])
    for name, seam, _ in done:
        print(f'{name}: step across the join is {seam:.2f} times a normal step')
    h = min(p.shape[0] for *_, p in done)
    shots = [p[:h] for *_, p in done]
    write_png(out / 'preview.png', np.concatenate([np.concatenate(shots[:2], 1), np.concatenate(shots[2:], 1)], 0))
