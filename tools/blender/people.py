"""A posed human figure for the infantry. Each faction dresses it differently.

    f = people.figure(skin, suit, boots)
    people.rifle(f.body, steel, wood)
    kit.box('Pack', ..., parent=f.body)
    return f.parts

The figure is 1.82 m tall and faces +X, with its left hand towards +Y. Dress the torso, head and
arms by parenting to f.body, and the legs by parenting to f.thighs[i] and f.shins[i], whose own
origins are the hip and the knee. Side 0 is the right leg (-Y) and side 1 the left.
"""
import math
from types import SimpleNamespace

import kit

HIP = 0.95
KNEE = 0.47

# Where the hands go: right hand, left hand, and how far each elbow drops.
HOLDS = {
    'rifle': ((0.2, -0.14, 1.2), (0.5, 0.05, 1.27)),
    'shoulder': ((0.2, -0.24, 1.42), (0.42, -0.1, 1.46)),
    'low': ((0.12, -0.27, 1.02), (0.42, -0.02, 1.0)),
    'staff': ((0.3, -0.26, 1.2), (0.1, 0.27, 0.98)),
}


def figure(skin, suit, boots, gloves=None, hold='rifle', bulk=1.0, stride=26, rate=0.62):
    """The bare figure: body, head, arms and two jointed legs. Bulk thickens the clothes."""
    body = kit.part('Hull')
    gloves = gloves or boots
    kit.tube('Torso', [(0.0, 0, 0.88, 0.15 * bulk), (0.0, 0, 1.0, 0.175 * bulk), (0.01, 0, 1.16, 0.165 * bulk), (0.02, 0, 1.33, 0.2 * bulk), (0.0, 0, 1.46, 0.17 * bulk), (-0.01, 0, 1.53, 0.075)], suit, around=28, flat=0.68, parent=body)
    kit.tube('Neck', [(-0.01, 0, 1.48, 0.062), (0.01, 0, 1.6, 0.058)], skin, parent=body)
    kit.blob('Head', (0.2, 0.165, 0.245), (0.02, 0, 1.69), skin, lumps=0.02, parent=body)
    kit.blob('Nose', (0.045, 0.034, 0.055), (0.125, 0, 1.675), skin, lumps=0, detail=2, parent=body)
    hands = HOLDS[hold]
    for side, hand in zip((-1, 1), hands):
        shoulder = (-0.01, side * 0.215 * (0.7 + 0.3 * bulk), 1.44)
        elbow = ((shoulder[0] + hand[0]) / 2 - 0.05, side * (0.3 + 0.03 * bulk), min(shoulder[2], hand[2]) - 0.05)
        kit.tube('Arm', [(*shoulder, 0.07 * bulk), (*elbow, 0.056 * bulk), (*hand, 0.04 * bulk)], suit, steps=8, parent=body)
        kit.blob('Shoulder', (0.17 * bulk, 0.16 * bulk, 0.17 * bulk), shoulder, suit, lumps=0.05, detail=3, parent=body)
        kit.blob('Hand', (0.095, 0.075, 0.085), hand, gloves, lumps=0.1, detail=3, parent=body)
    thighs, shins = [], []
    for i, side in enumerate((-1, 1)):
        thigh = kit.part(f'Thigh{i}', (0, side * 0.1, HIP), body, kit.step(stride, i * 0.5, rate))
        shin = kit.part(f'Shin{i}', (0.01, 0, KNEE - HIP), thigh, kit.knee(stride * 1.9, i * 0.5, rate))
        kit.tube('Thigh', [(0, 0, 0.04, 0.088 * bulk), (0.01, 0, -0.2, 0.085 * bulk), (0.01, 0, KNEE - HIP, 0.062 * bulk)], suit, parent=thigh)
        kit.tube('Shin', [(0, 0, 0.03, 0.062 * bulk), (-0.015, 0, -0.13, 0.062 * bulk), (0, 0, -0.38, 0.044 * bulk)], suit, parent=shin)
        kit.tube('Boot top', [(0, 0, -0.2, 0.062 * bulk), (0, 0, -0.42, 0.056)], boots, parent=shin)
        kit.loft('Boot', [(-0.075, 0.042, -0.47, -0.4), (0.0, 0.05, -0.47, -0.37), (0.1, 0.053, -0.47, -0.405), (0.17, 0.038, -0.465, -0.425)], boots, parent=shin, around=20)
        thighs.append(thigh)
        shins.append(shin)
    return SimpleNamespace(body=body, thighs=thighs, shins=shins, parts=[body, *thighs, *shins])


def helmet(body, material, brim=0.03, dome=1.0):
    """A plain round helmet over the head."""
    kit.lathe('Helmet', [(0.0, 0.118 + brim), (0.012, 0.12 + brim), (0.02, 0.122), (0.07, 0.115), (0.115 * dome, 0.08), (0.135 * dome, 0.03)], material, at=(0.005, 0, 1.7), axis='Z', parent=body)


def rifle(body, metal, stock, length=0.95, thick=1.0):
    """A long gun lying in the hands of the rifle hold."""
    x = 0.02
    y = -0.09
    gun = [
        kit.box('Receiver', (0.3, 0.045 * thick, 0.075 * thick), (x + 0.22, y, 1.27), metal, bevel=0.008, parent=body),
        kit.box('Stock', (0.26, 0.038 * thick, 0.1 * thick), (x - 0.04, y, 1.245), stock, bevel=0.012, rot=(0, 7, 0), parent=body),
        kit.lathe('Barrel', [(0, 0.017 * thick), (length - 0.35, 0.014 * thick), (length - 0.34, 0.021 * thick), (length - 0.28, 0.021 * thick)], metal, at=(x + 0.36, y, 1.285), segments=16, parent=body),
        kit.box('Handguard', (0.26, 0.044 * thick, 0.05 * thick), (x + 0.47, y, 1.272), stock, bevel=0.01, parent=body),
        kit.box('Magazine', (0.055, 0.03, 0.13), (x + 0.27, y, 1.19), metal, bevel=0.006, rot=(0, -10, 0), parent=body),
        kit.box('Sight', (0.09, 0.02, 0.035), (x + 0.22, y, 1.325), metal, bevel=0.005, parent=body),
    ]
    return gun


def belt_kit(body, leather, metal):
    """Belt, buckle and pouches."""
    kit.tube('Belt', [(0.0, 0, 0.985, 0.186), (0.0, 0, 1.03, 0.183)], leather, around=28, steps=1, flat=0.7, parent=body)
    kit.box('Buckle', (0.02, 0.06, 0.045), (0.13, 0, 1.01), metal, bevel=0.006, parent=body)
    for a in (-60, -28, 28, 60, 110, -110, 155, -155):
        r = math.radians(a)
        kit.box('Pouch', (0.045, 0.07, 0.085), (0.128 * math.cos(r), 0.186 * math.sin(r), 0.985), leather, bevel=0.012, rot=(0, 0, a * 0.8), parent=body)
