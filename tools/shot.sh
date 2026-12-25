#!/bin/sh
# Plays a computer match for a while, then saves pictures of it.
#   sh tools/shot.sh warp-seconds "tank,anvil,0.05;base,24,24,0.4" [more options]
# Watches the computers play each other unless told otherwise (-BrinePlay=0 to 3 plays a faction). Runs are silent. BRINE_AUDIO=-DeterministicAudio with the option -BrineRecord=30 records the sound instead of playing it.
cd "$(dirname "$0")/.." && mkdir -p art-out/shots
warp=$1; tour=$2; shift 2
game="/m/UnrealEngine/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe M:/GameDev/Brinefall/Brinefall/Brinefall.uproject -game"
[ -n "$BRINE_PACKED" ] && game=/m/GameDev/Brinefall/build/package/Windows/Brinefall/Binaries/Win64/Brinefall.exe
$game -windowed -ResX=${BRINE_X:-1600} -ResY=${BRINE_Y:-900} -unattended "-ini:Engine:[/Script/Engine.UserInterfaceSettings]:bAllowHighDpiWhenUnattended=True" -nosplash ${BRINE_AUDIO:--NoSound} -abslog="M:/GameDev/Brinefall/build/shot.log" -BrineWarp=$warp "-BrineTour=$tour" -BrineShots="M:/GameDev/Brinefall/art-out/shots" "$@" -BrinePlay=-1 > /dev/null 2>&1
grep -E "LogBrine|Fatal|Error:" build/shot.log | cut -c1-240 | sort -u | head -20
ls -la art-out/shots
