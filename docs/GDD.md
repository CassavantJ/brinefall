# Brinefall: game design

An original real-time strategy game for one to four players, built in Unreal Engine 5.8 with every
model and animation made in Blender by the scripts in `tools/blender`. It belongs to the classic
base-building genre (build, harvest, tech up, crush the other side) but its world, factions, units,
art, maps, story, sound and music are its own. Nothing is taken from another game: no names, unit
designs, factions, maps, interface art, voice lines or music.

## 1. The world

The inland Sea of Oru drained in a single winter. Its bed turned out to be crusted with **halcite**,
a pale crystal that holds a charge better than any battery ever made. Four peoples from the old
shoreline came down to claim it. Then the sea started coming back, a few hours at a time.

Look: late-afternoon sun over salt pans, stranded ships, coral towers, kelp gone to straw, wet sand
that mirrors the sky. Photorealistic materials, real-world scale, restrained colour. Team colour
appears as painted panels and lamps, never as a tint over the whole model.

## 2. What makes it different: the tide

Every map has height. The tide runs on a clock that everyone can see.

| Phase | Length | What happens |
| --- | --- | --- |
| Ebb | 150 s | Low ground is dry. Everything can cross it. |
| Warning | 20 s | A siren sounds and water starts to rise at the edges. |
| Flood | 70 s | Low ground is under water. |
| Drain | 15 s | Water leaves. New halcite is exposed where it stood. |

- **Shallows** (under 1 m): infantry and tracks move at half speed, walkers at 85%.
- **Deep water** (over 1 m): only hover units, tall walkers and aircraft may enter. Ground units
  caught there stall and take damage until the water leaves or they reach a shore.
- Halcite regrows only on ground the tide has covered, so the richest fields are the riskiest.
- Structures can only be placed above the high-water line, and never on halcite.

This gives a match a pulse: raid across the flats at ebb, hold the ridges at flood.

## 3. Economy and base

- One resource, **halcite**, carried by harvesters to a refinery. One load is 500; Kharsa's slow
  haulers can't work through a flood, so theirs is 950. Every harvester stays with crystal it can reach, and tracked
  ones come home before the water does.
- **Charge** is power. Generators make it and buildings use it. Below 100% production slows and
  powered defences switch off.
- Bases grow outward: buildings go within 9 cells of another of your buildings.
- Wrecks of vehicles stay for 60 s. Kharsa's Hod turns them into halcite.
- Production runs in four parallel queues: structures, infantry, vehicles, aircraft.
- Units earn ranks (Seasoned at 3x their own cost destroyed, Veteran at 7x). Each rank adds 12%
  damage and takes 10% off what hits them, and Veterans repair themselves.

## 4. The factions

### Meridian Compact (teal and white)
Island engineers who lived by desalination. Hulls like racing yachts: moulded composite, glass,
brushed aluminium. **Everything they drive hovers**, so the tide is their road. Fragile, long
ranged, expensive.

| Unit | Role |
| --- | --- |
| Warden | Rifle infantry; its shield covers allies close by while it stands still |
| Harpooner | Anti-armour infantry; a tethered dart that slows its target |
| Tern | Fast scout skiff; marks targets so allies hit them harder |
| Cutter | Main hover tank |
| Lampship | Long-range focused-light gun; must stop and unfold its mirrors to fire |
| Petrel | Drone carrier; its drones shoot shells and missiles down |
| Gannet | Dive-bombing aircraft |
| Breakwater | Capital hovercraft; shields everything close by while it stands still |

Paths: **Open Water** (speed, faster reloading), **Clear Lens** (range, sight, damage),
**Safe Harbour** (health and self-repair for vehicles and buildings).

### Kharsa Foundries (ember orange and raw steel)
Mining guilds from the smelter cities on the southern cliffs. Riveted plate, tracks, exhaust,
heat-stained metal. Slow, tough, cheap to replace. **They recycle the battlefield.**

| Unit | Role |
| --- | --- |
| Shiftworker | The cheapest and quickest soldier in the game |
| Rivetgun Team | Two-person anti-armour gun; must set up |
| Hod | Salvage truck; turns wrecks into halcite |
| Anvil | Main battle tank; the toughest at its price |
| Crucible | Short-range slag thrower that leaves burning ground |
| Drop Forge | Siege mortar with a long minimum range |
| Bellows | Slow armoured balloon gunship |
| Old Mother | Land-crawling furnace that mends allies and crushes what it drives over |

Paths: **Night Shift** (cheap infantry, build speed), **Deep Furnace** (longer burning, damage),
**Plate and Rivet** (health, cheaper vehicles).

### The Orchard (moss green and bone)
Botanists who left the shore cities to grow their own. Machines of laminated living wood, resin,
chitin plate and seed silk. **No power grid**: buildings stand on **rootbed**, which spreads from
them and heals their units.

| Unit | Role |
| --- | --- |
| Tender | Infantry; heals allies close by |
| Thornback | Anti-armour beast that fires quills in a fan |
| Skitter | Fast pack hunter; weak alone, stronger in threes |
| Bramble | Living tank; must stand still and root itself before it fires |
| Sporecaster | Artillery whose clouds linger and block sight |
| Burrower | Tunnels between rootbeds carrying eight infantry |
| Mothwing | Aircraft that shrouds the ground beneath it |
| Elder | Towering walker; wades any tide, seeds rootbed as it goes |

Paths: **Wildfire Bloom** (build speed, cheap swarms), **Deep Root** (regeneration, health),
**Bitter Seed** (stronger spores, wider clouds).

### Boreal Signal (violet and gunmetal)
Crews of the polar listening stations. Slim walkers, antenna masts, frost on black metal. They
fight with **sound and silence**: pressure waves, jamming and decoys. Few units, all of them tricky.

| Unit | Role |
| --- | --- |
| Listener | Infantry; hears enemies through fog when still |
| Knocker | Anti-armour infantry; its pulse reaches aircraft too |
| Pathfinder | Light walker that climbs cliffs |
| Strider | Main walker; wades shallow and deep water |
| Choir | Resonance battery; three close together hit 20% harder |
| Hush | Jammer; within 24 m it hides allies and stops enemies' special abilities |
| Whiteout | Aircraft that lays a freezing fog |
| Bell | Great tripod whose toll stuns everything around it, friend and enemy |

Paths: **Resonance** (wider, harder waves), **Dead Air** (speed, sight, range), **Long Winter**
(longer slowing and stunning, health).

## 5. Tech and upgrade paths

Three tiers: Outpost, Station, Citadel. At Station a player chooses **one of three paths** and the
other two are locked for the match. Each path has three steps; the last unlocks a **signature
power** on a long timer that every player is warned about. Four factions with three paths each
means twelve different ways to play before counting the match-ups.

| Faction | Signature powers |
| --- | --- |
| Meridian | Slipstream (army-wide dash), Noon (a moving column of focused sun), Seawall (raises a barrier) |
| Kharsa | All Hands (free infantry wave), Tapping (molten river along a line), Scrap Titan (built from wrecks) |
| Orchard | Overgrowth (rootbed bursts anywhere seen), Heartwood (invulnerable buildings), Red Bloom (spore storm) |
| Boreal | Standing Wave (collapses buildings in a ring), Vanish (whole army unseen), Deep Frost (freezes water solid, making a bridge) |

## 6. Matches

- Always four seats, free for all, in any mix of people and computer players. There are no teams.
- Three computer difficulties. None gets extra money: a harder one thinks more often, expands
  further and reads the tide better. All of them know where rival buildings stand without scouting,
  which a person does not.
- Five kinds of seabed, each drawn anew from a seed and the same for every corner: **The Old
  Channel**, **Stranded Fleet**, **Coral Steps**, **The Narrows** and **Lighthouse Shelf**.
- Length: 26 minutes on average between Normal computer players.

## 7. How it is built

- `Source/Brinefall/Sim`: the whole game as plain C++ with no Unreal types. Fixed 20 ticks a second,
  integer and fixed-point maths, seeded random numbers, every player action a small command. The
  same inputs always give the same match, which makes replays, saves and lockstep online play
  possible and lets matches run headless for testing.
- `Source/Brinefall/View`: draws the simulation. Instanced Nanite meshes for units and buildings,
  with moving parts (turrets, tracks, legs, rotors) posed from the simulation each frame.
- `Source/Brinefall/Game`: match loop, camera, input, interface, sound, networking.
- `tools/blender`: Python that models, unwraps, textures, animates and exports every asset.
- `tools/ue`: Python that imports assets and builds materials and maps in the editor.
- `tools/simtest`: a small program that runs the simulation without Unreal, for tests and balance.

## 8. Milestones

1. **Rules**: simulation with tide, economy, building, combat, four factions, paths and computer
   players. Done when four computer players finish matches headless and the results are repeatable.
2. **Art pipeline**: Blender kit and materials, proven on one tank, one soldier and one building
   seen in Unreal at game distance, then the full rosters.
3. **Playable**: terrain, tide, camera, controls, interface. A person can win or lose a match.
4. **Feel**: effects, destruction, animation, sound, music, announcer.
5. **Together**: online lobby, saves, packaging, performance pass (60 fps at 1440p with 400 units).

Progress and test results are recorded in `docs/STATUS.md`. The exact numbers for every unit,
building and upgrade are in `Brinefall/Source/Brinefall/Sim/Rules.cpp`, which is the only place they
are kept.
