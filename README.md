# Brinefall

**Real-time strategy on a drained seabed, where the tide comes back.**

![The title screen: a live battle behind the menu](docs/images/title.jpg)

The inland Sea of Oru drained in a single winter and left its bed crusted with halcite, a crystal that holds more charge
than any battery. Four peoples came down from the old shoreline to claim it. Then the water started coming back.

Brinefall is an original base-building strategy game for Windows, for one to four players, made in Unreal Engine 5.8.
Build a base, mine halcite, choose an upgrade path and break the other three sides, all while the ground you fight over
floods and drains.

## The tide

Every few minutes low ground goes under water. Tracks and infantry have to get out, hovercraft and tall walkers can keep
going, and fresh halcite lies bare when the water leaves. The clock at the top of the screen shows everyone when it's coming.

![The tide against the shore](docs/images/tide.jpg)

## Four factions

Each has its own 9 units, 10 buildings and three upgrade paths. You pick one path a match, and its last step unlocks a
signature power.

| | |
| --- | --- |
| ![A Meridian base](docs/images/meridian.jpg) | ![A Kharsa base](docs/images/kharsa.jpg) |
| **Meridian Compact.** Everything they drive hovers, so the tide is their road. Fast, long ranged and fragile. | **Kharsa Foundries.** Heavy armour on tracks, cheap crews, and profit from every wreck. |
| ![An Orchard base](docs/images/orchard.jpg) | ![A Boreal base](docs/images/boreal.jpg) |
| **The Orchard.** Living machines that need no power and heal on the rootbed they spread. | **Boreal Signal.** Walkers that wade any tide, with sound for a weapon and silence for cover. |

![An Orchard Elder and its pack bring down a Meridian hovercraft](docs/images/battle.jpg)

## Matches

- Up to four sides, all against all, in any mix of people and computer players (Easy, Normal or Hard).
- Five kinds of seabed, drawn anew every match and the same for every corner.
- Online play for up to four, saved matches, and a field guide to every unit and building.

| | |
| --- | --- |
| ![Setting up a match](docs/images/new-match.jpg) | ![The results screen](docs/images/results.jpg) |

## Controls

| Keys | What they do |
| --- | --- |
| Left click, drag | Select |
| Double click | Select all of that kind in view |
| Right click | Move, attack, harvest, board |
| A, S | Attack-move, stop |
| Ctrl + 1 to 9 | Keep a group. The number brings it back |
| Arrows, screen edge | Move the view |
| Middle drag, wheel | Drag the view, zoom |
| H, Space | Go home, go to the last alarm |
| F1 to F4 | Build pages |
| Q W E R T, Z X C V B | Build what's on the page |
| K, L | Repair or sell a building |
| P, F | Upgrade path, signature power |
| + and - | Game speed, when playing alone |

## Building it

There's no ready-made download yet. You need Windows, Unreal Engine 5.8, Visual Studio's C++ tools and
[Git LFS](https://git-lfs.com). The models, textures and sounds are about 1 GB.

```
git lfs install
git clone https://github.com/CassavantJ/brinefall.git
```

Then, in a Command Prompt, with your own folders in place of `C:\UE_5.8` and `C:\brinefall`:

```
"C:\UE_5.8\Engine\Build\BatchFiles\Build.bat" BrinefallEditor Win64 Development "-Project=C:\brinefall\Brinefall\Brinefall.uproject" -WaitMutex
"C:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "C:\brinefall\Brinefall\Brinefall.uproject" -game
```

The scripts in `tools` expect the project in `M:\GameDev\Brinefall`, Unreal in `M:\UnrealEngine\UE_5.8` and Blender in
`M:\Blender\app`. Change those paths before using them somewhere else.

To host an online match for people outside your home, forward TCP port 47620 to your PC.

## How it's made

- **Art:** every model and animation comes from the Python scripts in [tools/blender](tools/blender), one a model. The
  ground, sounds, music and lettering are made by other scripts in [tools](tools).
- **Rules:** the simulation is plain C++ without Unreal types, in fixed point at 20 ticks a second. The same orders always
  give the same match, which is what saves and online play rely on, and thousands of matches can run without graphics for
  balance.
- **Documents:** [the design](docs/GDD.md), [the look](docs/ART.md), and
  [what's been tested and what hasn't](docs/STATUS.md).

## Where it stands

Playable, and still early. Balance has only been measured between computer players, and online play has only been tried
with two copies on one PC.
