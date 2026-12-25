"""A lost anchor and its chain."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery

TEXTURE = 1024

def build():
    return scenery.anchor()


if __name__ == '__main__':
    kit.preview(build, 'anchor')
