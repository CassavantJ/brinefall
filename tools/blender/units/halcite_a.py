"""Halcite: a tall burst of pale charged crystal, the thing everyone came for."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery

TEXTURE = 1024

def build():
    return scenery.halcite(3)


if __name__ == '__main__':
    kit.preview(build, 'halcite_a')
