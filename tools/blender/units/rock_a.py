"""A ledged crag of seabed stone."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.rock(5, (4.6, 4.0, 3.2), 'crag')


if __name__ == '__main__':
    kit.preview(build, 'rock_a')
