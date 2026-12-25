"""Seedhouse, the Orchard's barracks.

A clutch of upright pods, each big enough to sleep a gardener. The one at the front has ripened and
split, and the silk is still hanging out of it.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mathutils import Vector

import kit
import orchard


def build():
    o = orchard.paints(size=1.3)
    husk = orchard.skin('Pod husk', '7d6a3a', '46351e', 1.3, (1, 1, 0.35), rough=0.55, bump=0.8, depth=0.03, bands=1.4, cracks=0.4, crack_scale=7, dust=0.3, size=1.2)
    young = orchard.skin('Young pod', '65702f', '39411b', 1.3, (1, 1, 0.35), rough=0.5, bump=0.8, depth=0.03, bands=1.4, cracks=0.4, crack_scale=7, dust=0.3, size=1.2)
    hull = kit.part('Hull')
    ground = orchard.bed(2, o, hull, seed=12, height=0.42, roots=8, inner=2.2)

    # The old pod in the middle, and its children round it. Some of them breathe.
    parts = [hull]
    grove = [(0.75, 0.1, 5.1, 1.15, 0, husk), (-0.35, 2.35, 3.5, 0.85, 7, young), (-0.2, -2.4, 3.8, 0.88, 7, husk), (1.55, 2.3, 3.0, 0.78, 10, husk), (1.75, -2.05, 3.3, 0.8, 9, young), (2.75, 0.35, 3.1, 0.78, 10, young), (-1.95, -1.65, 2.5, 0.66, 10, young), (-1.85, 1.75, 2.3, 0.62, 12, husk)]
    for i, (x, y, high, fat, lean, paint) in enumerate(grove):
        owner, at = hull, (x, y, 0.25)
        if i in (1, 2, 5, 7):
            owner = kit.part(f'Pod{i}', at, hull, kit.sway('XY'[i % 2], 1.8, 0.17, i * 0.21))
            parts.append(owner)
            at = (0, 0, 0)
        away = Vector((x - 0.4, y, 0)).normalized() * math.tan(math.radians(lean)) if lean else Vector((0, 0, 0))
        pod(o, owner, at, high, fat, away, paint, i)
    ripe(o, hull, husk, (-2.05, 0.05, 0.35))

    # Runners that join them up.
    for i, (x, y, high, fat, *_rest) in enumerate(grove[1:]):
        orchard.limb('Runner', orchard.root((0.75 + 0.3 * (x - 0.75), 0.1 + 0.3 * y, 1.3), (x, y, 0.35), 0.2, seed=i, hump=0.35, tip=0.13), o.bark, around=8, steps=4, flutes=3, seed=i, parent=hull)
    orchard.undergrowth(ground, o, hull, seed=2, ferns=4, tufts=16, caps=6, clear=2.7, size=0.42, keep=lambda p: not (p.x < -2 and abs(p.y) < 1))
    return orchard.grown(parts)


def pod(o, parent, at, high, fat, lean, paint, seed):
    """One closed pod: ribs, lit seams between them, coloured sepals and a curled stalk."""
    x, y, z = at
    keys = [(0.0, 0.55), (0.12, 0.88), (0.36, 1.0), (0.62, 0.86), (0.83, 0.5), (0.95, 0.2), (1.0, 0.09)]
    path = [(x + lean.x * high * t * t, y + lean.y * high * t * t, z + high * t, fat * r) for t, r in keys]
    ribs = 6
    orchard.limb('Pod', path, paint, around=24, steps=3, flutes=ribs, groove=0.09, lumps=0.05, seed=seed, parent=parent)
    fine, spikes = kit.curve(path, 3), []
    for k in range(ribs):
        # Seams sit where the ribs dip. Limbs start their count from the +Y side of an upright path.
        a = math.tau * (k + 0.5) / ribs
        seam, ridge = [], []
        for j in range(1, len(fine) - 2, 3):
            px, py, pz, r = fine[j]
            seam.append((px + math.sin(a) * r * 0.9, py + math.cos(a) * r * 0.9, pz, 0.055 * fat ** 0.5))
            b = a + math.pi / ribs
            ridge.append((px + math.sin(b) * r * 1.07, py + math.cos(b) * r * 1.07, pz, 0.075 * fat ** 0.5 * (1.2 - j / len(fine))))
        orchard.limb('Seam', seam, o.amber if seed % 2 else o.sap, around=4, steps=2, lumps=0, parent=parent)
        orchard.limb('Pod rib', ridge, o.wood, around=4, steps=2, lumps=0.05, parent=parent)
        for px, py, pz, r in ridge[1:-1:2]:
            spikes.append(orchard.stand((px, py, pz), (math.sin(b), math.cos(b), 0.5), size=0.3 * fat))
    orchard.thorns('Pod thorns', spikes, o.thorn, parent)
    orchard.stamp('Sepals', orchard.petal(width=0.75, cup=0.4, curl=0.45), [orchard.lie((x + math.cos(a) * fat * 0.72, y + math.sin(a) * fat * 0.72, z + 0.05), (math.cos(a), math.sin(a), 0.75), (-math.cos(a), -math.sin(a), 1.2), high * 0.27) for a in (math.tau * (k + 0.3) / 5 for k in range(5))], o.leaf, parent)
    tip = Vector(path[-1][:3])
    orchard.stamp('Cap', orchard.petal(width=0.8, cup=-0.35, curl=0.7, along=5), orchard.ring(6, 0.03, tip.z + 0.1, -30, fat * 1.25, turn=seed * 0.2, at=(tip.x, tip.y)), o.petal if seed % 3 != 1 else o.leaf, parent)
    orchard.limb('Stalk', [(tip.x, tip.y, tip.z - 0.1, 0.11), (tip.x + 0.03, tip.y, tip.z + 0.35, 0.08), (tip.x + 0.2, tip.y + 0.1, tip.z + 0.62, 0.06), (tip.x + 0.36, tip.y + 0.12, tip.z + 0.5, 0.03)], o.vine, around=7, steps=4, parent=parent)


def ripe(o, hull, paint, at):
    """The open pod: three shells folded back from a lit hollow, trailing silk."""
    x, y, z = at
    high = 3.7
    glow = [(x + 0.35, y, z + high * t, 0.62 * r) for t, r in ((0.05, 0.5), (0.25, 0.95), (0.5, 0.9), (0.72, 0.5), (0.85, 0.1))]
    orchard.limb('Hollow', glow, o.amber, around=18, steps=4, lumps=0.1, parent=hull)
    for k, (a, open_, long) in enumerate(((0, 0.05, 1.0), (math.radians(118), 0.55, 0.94), (math.radians(-118), 0.62, 0.9))):
        c, s = math.cos(a), math.sin(a)

        def shell(u, v, grow=1.0, c=c, s=s, open_=open_, long=long):
            # A third of the pod's skin, leaning outwards more towards its tip.
            r = 0.98 * max(0.02, math.sin(math.pi * min(0.985, 0.17 + 0.815 * u))) ** 0.75 * grow
            t = v * 1.02
            out = r * math.cos(t) + open_ * 1.75 * u ** 1.7 - 0.12
            across = r * math.sin(t)
            return x + 0.25 + c * out - s * across, y + s * out + c * across, z + high * long * (u - 0.16 * open_ * u * u)

        orchard.sheet('Shell', shell, paint, 12, 10, 0.1, parent=hull)
        orchard.sheet('Shell lining', lambda u, v, f=shell: f(0.03 + 0.93 * u, v * 0.93, 0.9), o.flesh, 10, 8, 0.03, parent=hull)
        for side in (-1, 1):
            orchard.limb('Shell edge', [(*shell(u, side), 0.075) for u in (0.02, 0.25, 0.5, 0.75, 1)], o.bone, around=7, steps=4, parent=hull)
        orchard.limb('Shell rib', [(*shell(u, 0, 1.06), 0.09 - 0.05 * u) for u in (0.02, 0.25, 0.5, 0.75, 1)], o.wood, around=7, steps=4, parent=hull)
        for w in range(4):
            v = -0.7 + w * 0.46
            p, q = Vector(shell(0.72, v, 0.86)), Vector((x + 0.2, y, z + 0.6 + 0.25 * w))
            orchard.limb('Silk strand', [(*p, 0.02), (*(p.lerp(q, 0.5) - Vector((0, 0, 0.35))), 0.028), (*q, 0.02)], o.silk, around=5, steps=4, lumps=0, parent=hull)
    def drape(u, v):
        return x - 0.45 - 1.35 * u, y + (0.42 + 0.35 * u) * v + 0.12 * math.sin(u * 5), z + 0.75 * (1 - u) ** 2 + 0.06 * math.cos(v * 8) * u + 0.02

    orchard.sheet('Spilled silk', drape, o.sail, 14, 14, 0.05, parent=hull)
    orchard.stamp('Ripe sepals', orchard.petal(width=0.8, cup=0.3, curl=0.6), [orchard.lie((x + 0.2 + math.cos(a) * 0.6, y + math.sin(a) * 0.6, z + 0.12), (math.cos(a), math.sin(a), 0.42), (0, 0, 1), 1.35) for a in (0.5, 1.6, -1.6, -0.5, 2.5, -2.5)], o.petal, hull)


if __name__ == '__main__':
    kit.preview(build, 'seedhouse', building=True)
