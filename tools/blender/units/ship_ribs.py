"""The ribs of a wooden trader."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.ship_ribs()


if __name__ == '__main__':
    kit.preview(build, 'ship_ribs')
