#!/bin/sh
# Plays a host and a guest against each other on this machine, without pictures.
#   sh tools/pair.sh host-seconds guest-seconds      when each of them leaves the match
cd "$(dirname "$0")/.." && mkdir -p build
sh tools/try.sh host -BrineHost=1 -BrineAuto -BrineQuitAt=$1 > build/pair-host.txt 2>&1 &
sleep 12
sh tools/try.sh guest -BrineJoin=127.0.0.1 -BrineAuto -BrineQuitAt=$2 > build/pair-guest.txt 2>&1 &
wait
cat build/pair-host.txt build/pair-guest.txt | cut -c31-
