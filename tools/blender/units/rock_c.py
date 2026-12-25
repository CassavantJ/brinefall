"""A pile of dark, sea-worn boulders."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.rock(33, (3.6, 3.4, 2.4), 'pile')


if __name__ == '__main__':
    kit.preview(build, 'rock_c')
