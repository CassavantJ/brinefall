#!/bin/sh
# Brings every newly exported asset into Unreal, and rebuilds the game with their joints.
cd "$(dirname "$0")/.." && mkdir -p build
python -X utf8 tools/joints.py || exit 1
powershell -NoProfile -File tools/build.ps1 > build/ue.txt 2>&1 || { grep -E "error|Error" build/ue.txt | head; exit 1; }
sh tools/ue/run.sh import_units
