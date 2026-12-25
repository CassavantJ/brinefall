"""A broken freighter, aground since the sea left."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.shipwreck()


if __name__ == '__main__':
    kit.preview(build, 'shipwreck')
