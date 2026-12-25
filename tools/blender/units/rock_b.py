"""Tilted slabs of seabed stone."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.rock(21, (4.8, 3.6, 2.6), 'slabs')


if __name__ == '__main__':
    kit.preview(build, 'rock_b')
