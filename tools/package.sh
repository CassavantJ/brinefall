#!/bin/sh
# Makes the finished game, which runs without Unreal.
#   sh tools/package.sh test      a build that writes a log and takes the test robot, in build/package
#   sh tools/package.sh final     the game itself, in Play. Add "again" to reuse the files the last run prepared.
cd "$(dirname "$0")/.." && mkdir -p build
case $1 in
	test) config=Development; place=M:/GameDev/Brinefall/build/package;;
	final) config=Shipping; place=M:/GameDev/Brinefall/Play;;
	*) echo "test or final?"; exit 2;;
esac
cook=-cook; [ "$2" = again ] && cook=-skipcook
MSYS_NO_PATHCONV=1 /m/UnrealEngine/UE_5.8/Engine/Build/BatchFiles/RunUAT.bat BuildCookRun -project=M:/GameDev/Brinefall/Brinefall/Brinefall.uproject \
	-noP4 -utf8output -unattended -platform=Win64 -clientconfig=$config -build $cook -stage -pak -iostore -compressed -prereqs \
	-archive -archivedirectory=$place > build/package-$1.log 2>&1
code=$?
grep -E "Error:|error C|BUILD (SUCC|FAIL)|LogCook.*Warning" build/package-$1.log | cut -c1-220 | sort -u | head -20
echo "exit $code"
du -sh "$place" 2>/dev/null
