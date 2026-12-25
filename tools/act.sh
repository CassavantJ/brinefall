#!/bin/sh
# Plays the game by a list of mouse and key actions (see BrineRobot.h) and saves its pictures in art-out/shots.
#   sh tools/act.sh "wait,1;click,1290,730;shot,ghost;quit" [more options]
# BRINE_PACKED=1 plays the packaged test build (sh tools/package.sh test) instead.
cd "$(dirname "$0")/.." && mkdir -p art-out/shots
game="/m/UnrealEngine/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe M:/GameDev/Brinefall/Brinefall/Brinefall.uproject -game"
[ -n "$BRINE_PACKED" ] && game=/m/GameDev/Brinefall/build/package/Windows/Brinefall/Binaries/Win64/Brinefall.exe
act=$1; shift
timeout -k 5 ${BRINE_LIMIT:-300} $game -windowed -ResX=${BRINE_X:-1600} -ResY=${BRINE_Y:-900} -unattended "-ini:Engine:[/Script/Engine.UserInterfaceSettings]:bAllowHighDpiWhenUnattended=True" -nosplash -NoSound -abslog="M:/GameDev/Brinefall/build/act.log" "-BrineAct=$act" -BrineShots="M:/GameDev/Brinefall/art-out/shots" "$@" > /dev/null 2>&1
echo "exit $?"
grep -E "LogBrine|Fatal|Error:|Assertion" build/act.log | cut -c1-200 | sort -u | grep -v "robot: did wait" | tail -${BRINE_LINES:-12}
