"""Halcite: a low, wide burst."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery

TEXTURE = 1024

def build():
    return scenery.halcite(8, wide=1.7, tall=1.25, count=21)


if __name__ == '__main__':
    kit.preview(build, 'halcite_b')
