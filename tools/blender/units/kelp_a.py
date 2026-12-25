"""Kelp lying where the tide left it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery

TEXTURE = 1024

def build():
    return scenery.kelp(2)


if __name__ == '__main__':
    kit.preview(build, 'kelp_a')
