#!/bin/sh
# Runs editor scripts side by side and prints what each one reports.
#   sh tools/ue/run.sh import_units make_ground
cd "$(dirname "$0")/../.."
for script in "$@"; do
	rm -f "Brinefall/Saved/$script.txt"
	/m/UnrealEngine/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe M:/GameDev/Brinefall/Brinefall/Brinefall.uproject -run=pythonscript -script="M:/GameDev/Brinefall/tools/ue/$script.py" -unattended -nosplash -nopause -abslog="M:/GameDev/Brinefall/build/$script.log" > /dev/null 2>&1 &
done
wait
for script in "$@"; do
	echo "== $script"
	cat "Brinefall/Saved/$script.txt" 2>/dev/null || echo "no report"
	grep -E "Error:" "build/$script.log" | cut -c1-260 | sort -u | head -12
done
