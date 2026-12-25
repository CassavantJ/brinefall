#!/bin/sh
# Runs the game without a picture, to test the rules inside Unreal. Prints what the game logged.
#   sh tools/try.sh name [options]      the log goes to build/try-name.log. Stops it after BRINE_LIMIT seconds (240).
cd "$(dirname "$0")/.." && mkdir -p build
name=$1; shift
timeout -k 5 ${BRINE_LIMIT:-240} /m/UnrealEngine/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe M:/GameDev/Brinefall/Brinefall/Brinefall.uproject -game -nullrhi -unattended -nosplash -NoSound -abslog="M:/GameDev/Brinefall/build/try-$name.log" "$@" > /dev/null 2>&1
echo "$name: exit $?"
grep -E "LogBrine|Fatal|Error:|Assertion" "build/try-$name.log" | cut -c1-240 | sort -u | head -20
