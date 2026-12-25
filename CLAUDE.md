# Brinefall

An original real-time strategy game for Windows, set on a drained seabed where the tide returns during every
match. Unreal Engine 5.8 (`M:/UnrealEngine/UE_5.8`), with every model, texture, animation and sound made by
scripts in this folder (Blender 5.3 at `M:/Blender/app`). The genre is classic base building; the world,
factions, units, names, art and sound are our own. **Never take a name, unit design, faction, map, interface,
voice line or piece of music from another game.**

- `docs/GDD.md`: the design. `docs/ART.md`: the look and the modelling rules. `docs/STATUS.md`: what works, what was
  measured, what is untested. Keep them true when something changes.

## Layout

- `Brinefall/Source/Brinefall/Sim`: the rules. Plain C++20 with no Unreal types, 20 ticks a second, 16.16 fixed
  point, seeded random numbers. **It must stay deterministic**: online play and saves replay orders and compare
  fingerprints. No floats, no clocks, no unordered containers, no pointers as keys. Numbers live in `Rules.cpp`.
- `.../View`: draws the simulation (instanced Nanite meshes, effects, ground, sound). Never changes it.
- `.../Game`: match flow, camera, interface (Slate, `BrineHud*.cpp`), online play (`BrineLink`), saves
  (`BrineSave`), and a test robot (`BrineRobot`).
- `tools/ui`: the display typeface, symbols and mouse pointers. `tools/blender/hud.py` models each faction's consoles,
  `logo.py` the title and badges, `hero.py` the faction paintings.
- `tools/blender`: one script a model. `tools/ue`: imports and materials. `tools/simtest`: rule checks and balance.

## Commands (from this folder, in Git Bash)

| What | How |
| --- | --- |
| Build | `powershell -NoProfile -ExecutionPolicy Bypass -File tools/build.ps1` |
| Rule checks | `powershell -NoProfile -ExecutionPolicy Bypass -File tools/simtest/build.ps1`, then `build/simtest/simtest.exe` |
| Balance | `build/simtest/simtest.exe matches 240` (about a minute) |
| Models | `python tools/render.py export anvil cutter`, or `--stale` for all that changed; then `sh tools/art.sh` |
| Materials | `sh tools/ue/run.sh make_ground make_effects import_units` |
| Interface art | `python tools/ui/shapes.py` or `font.py`, or the Blender scripts named above; `python tools/ui/finish.py`; then `sh tools/ue/run.sh make_ui` |
| Pictures | `sh tools/shot.sh 700 "a,fight,0.2;b,22,22,0.5" -BrineMap=2 -BrineFight=14` into `art-out/shots` |
| Play by script | `sh tools/act.sh "move,800,450;key,H;wait,2;click,1295,730;shot,a;quit" -BrinePlay=0` |
| Online on one machine | `sh tools/pair.sh host-seconds guest-seconds` |
| Package | `sh tools/package.sh test` (log and robot, in `build/package`) or `final` (in `Play`) |

Run the rule checks after any change in `Sim`, and the balance run after any change to numbers or abilities.

## Things that bite

- Flood pictures: the second flood runs from 425 to 495 seconds, so warp to 440.
- Models, sounds and icons are loaded by name, so the packager only finds them through `DirectoriesToAlwaysCook` in
  `Config/DefaultGame.ini`. A new top folder must be added there.
- Warnings are errors. A local may not share a member's name, and `UE_LOG` needs braces before an `else`.
- Instanced meshes need last frame's places (`ABrineMatch::Flush`), or anything moving smears.
- On a panel, draw everything one `Layer` above it, or the panel covers it.
- `FSlateDrawElement::MakeText` ignores letter spacing. Only shaped text (`Laid()` in `BrineHudDraw.cpp`) applies it.
- Skins of the interface's materials are made once for each key and size, so whatever changes while playing belongs in
  the key or in the colour. The typeface and pointers are plain files, not Unreal assets, in `Content/Ui`, staged by `DefaultGame.ini`.
- `UGameUserSettings::ApplySettings` also resizes the window. For picture quality use `ApplyNonResolutionSettings`.
- `bAllowHighDPIInGameMode` in `DefaultEngine.ini` must stay on, or Windows stretches a smaller picture on scaled
  screens. Test pictures don't show it, since they're taken before the stretching. Unreal also ignores it under
  `-unattended`, so `act.sh` and `shot.sh` pass `bAllowHighDpiWhenUnattended`. Keep that in any new test tool.
- A window larger than the screen quietly becomes 1920x1080. For 4K pictures add `-ForceRes`, and check a picture's size.
- `flowTo` hands out a reference that the next `flowTo` can move. Finish with one before asking for another.
