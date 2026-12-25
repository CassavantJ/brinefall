"""Dead antler coral with brain corals at its foot."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
import scenery


def build():
    return scenery.antler_coral(4)


if __name__ == '__main__':
    kit.preview(build, 'coral_a')
