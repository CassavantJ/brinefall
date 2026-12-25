# Brinefall: where it stands

As of 24 December 2026. The design is in [GDD.md](GDD.md), the look in [ART.md](ART.md).

## What's there

- Four factions with 9 units and 10 buildings each (36 and 40 models, all made by `tools/blender`), three upgrade paths
  each, and twelve signature powers.
- The tide, five kinds of seabed drawn anew every match, fog of war, wrecks, ranks, carriers, tunnels, jamming.
- Matches for one to four people, with computer players at three levels in the other seats. No teams.
- Online play for up to four, saved matches, sound, music, settings, and a package that runs without Unreal.
- An interface of its own: a console for each faction modelled in Blender, its own typeface, symbols and cursors, and
  screens for the title, setup, loading, pause, settings, guide and results ([ART.md](ART.md), "The interface").

## Measured

| What | Result |
| --- | --- |
| Rule checks | 0 failed, including 720,000 broken orders that must do nothing |
| 480 matches between Normal computer players | 470 finished within 45 minutes, 27.0 minutes on average |
| Wins, Normal | Meridian 107, Kharsa 122, Orchard 122, Boreal 119 |
| Wins, 144 Hard matches | Meridian 26, Kharsa 29, Orchard 41, Boreal 35 (131 finished) |
| Wins, 96 Easy matches | Meridian 11, Kharsa 40, Orchard 12, Boreal 21 (84 finished) |
| Save and load | a match comes back with the same fingerprint |
| Online, two copies on one machine | fingerprints agreed 24 of 24 times; when either side left, the other played on |
| Speed, packaged, 3840x2160 on "Best" (drawn at 60%), full interface, 86 to 104 units, RTX 3090 | 53 to 77 frames a second |
| Speed, packaged, 2560x1440, full interface, 60 to 120 units, RTX 3090 | 84 to 108 frames a second at 80% ("Best"), 109 to 121 at 67%, 48 to 67 at 100% |

Played by the test robot, through real mouse and key handling, in the packaged game: starting a match from the menu,
placing buildings, training, box selection, moving, attack-move, saving, loading, opening a lobby. With the new
interface, in the development build: all of that, and selling, aiming a power, resigning, playing again, settings, and a
lobby with a guest on the same machine. The layout was looked at in 16:9, 4:3 and 21:9. In the packaged test copy at
3840x2160 with Windows at 150%: box selection, moving, the outline of a building, repairing, and changing between full
screen and a window. The finished game was started twice full screen and once straight into a match.

## Not tested

- Two real computers, a home network, or the internet (the host needs TCP port 47620 forwarded), or more than two
  people in one online match.
- A whole match played by a person. Balance is only known between computer players.
- Speed with the new interface and more than about 120 units. Other work came and went on the graphics card in most runs.
- Any graphics card other than an RTX 3090, and "Low" to "High" for speed.
- Sound by ear: levels and recordings were only checked by measurement.

## Known limits

- The slowest frame, 100 to 170 ms, comes in the first seconds of a match while the last textures load.
- 10 of the 480 Normal computer matches were still undecided after 45 minutes.
- Between Easy computer players Kharsa wins about half the matches.
- A side that has lost its last factory or refinery and has no money left can't come back; it plays on until it falls.
- Computer players know where rival buildings stand without scouting.

## Ideas for later

Teams, a campaign, more seabeds, replays (every save already holds all the orders), and a two-player ladder map.
