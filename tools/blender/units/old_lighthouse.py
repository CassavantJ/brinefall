"""The light that stood on the shelf before the sea left, and drowned twice a day after it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.old_lighthouse()


if __name__ == '__main__':
    kit.preview(build, 'old_lighthouse')
