"""Halcite: a few great shards."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery

TEXTURE = 1024

def build():
    return scenery.halcite(14, wide=1.25, tall=2.1, count=11)


if __name__ == '__main__':
    kit.preview(build, 'halcite_c')
