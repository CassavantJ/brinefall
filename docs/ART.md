# Making Brinefall's models

Every model is a Python file in `tools/blender/units/` that builds itself from `tools/blender/kit.py`.
Read `kit.py`, then `people.py`, then these finished examples before starting:

- `units/cutter.py`: the quality bar. A vehicle with a turret, a recoiling gun and spinning fans.
- `units/anvil.py`: tracks, rivets, panels.
- `units/foundry_gate.py`: the bar for buildings.
- `units/shiftworker.py`: a soldier made from `people.figure`.

## Rules

- **Original designs only.** Nothing may resemble a unit, building, badge or character from another
  game, film or real company. No lettering.
- One file per asset, named after its display name in lower case with underscores: "Slag Hauler" is
  `slag_hauler.py` (exported as `SlagHauler`). Each has a docstring saying what it is, a `build()`
  that returns its parts, and `if __name__ == '__main__': kit.preview(build, '<name>')`.
- Metres, +X forward, +Y left, Z up, standing on z = 0 at the origin.
- The first part is `kit.part('Hull')`. Everything that moves is another `kit.part` with a move
  (`aim`, `recoil`, `strike`, `spin`, `roll`, `step`, `knee`, `sway`, `bob`). Every part needs at
  least one mesh under it, and names must be unique. Pivots may only be shifted, never rotated.
- Anything with a weapon that isn't a soldier has a `Turret` part with `kit.aim()` when the gun can turn
  on its own. Without one the game turns the whole body to face the target. Guns recoil.
- **Walkers:** `step` on the upper leg and `knee` on the lower, same phase and rate. Phases for four legs:
  front left 0, front right 0.5, back left 0.5, back right 0. Six legs: alternate 0 and 0.5.
  Rate is 1 / (4 x leg length x sin(degrees)). `kit.preview` shows it mid-stride, so check that feet
  meet the ground.
- **Aircraft** are modelled round the origin at z = 0; the game lifts them.
- **Team colour** is `kit.painted(..., team=True)` or `kit.natural(..., team=True)`, on real panels, sails
  or shells, clearly visible from above: about a tenth of what you see from above.
- Glow: about 3 for windows and fire (keeps its colour), 9 for lamps. Small areas.
- Players look down from about 50 degrees, 30 to 150 metres away. The silhouette from above has to say
  what it is at a glance, so exaggerate the one feature that matters. Then add the mid-size detail:
  hatches, vents, rails, pipes, straps, seams, bolts. Avoid bare boxes, and avoid perfect symmetry.
- Buildings are always seen from **-X**: put doors, signs and the best face on that side, and make the
  roof interesting. Start with `kit.footing(size, material, hull)`; stay inside `size x 4` metres
  square, less about 0.3. Give each something that moves.
- Budget: 10 to 40 thousand triangles, 60 at most for the largest. Use `stamp` for many identical pieces.
- `TEXTURE = 1024` for soldiers and one-cell buildings. Leave it out otherwise.
- Do not edit `kit.py`, `people.py`, `export.py` or another faction's files. Put things that your faction shares
  (its materials, legs, trims) in `tools/blender/<faction>.py`.

## Size

Vehicle, beast and aircraft length is about its radius x 12.5: a radius of 0.6 is 7.5 m. Soldiers
are 1.82 m. Turrets and flak posts are one cell (4 m) and 4 to 6 m tall.

## Checking

    python -X utf8 tools/render.py preview <name> <name> ...

Three or four at a time takes about 20 seconds and prints the path of one contact sheet with each asset
close up (left) and from game height (right). Look at the sheet, fix what's wrong, and look again.
Open a single `art-out/<name>_close.png` only when the sheet isn't enough. Exporting is done centrally.

## Meridian Compact: teal and white

Island engineers. Racing-yacht hulls in white gelcoat, teal flashes, brushed alloy, dark glass, clean
curves. Everything on the ground hovers on a soft skirt with ducted fans. Share the skirt from `cutter.py`.

| Asset | Radius | What it is |
| --- | --- | --- |
| Dredger | 0.6 | Harvester. A broad raft with a suction boom and bucket wheel at the bow and an open hopper of pale crystal amidships. |
| Warden | soldier | Rifle infantry in a white float vest with a tall, narrow folding shield on the left arm. |
| Harpooner | soldier | A heavy tethered-dart launcher on the right shoulder, cable drum on the back. |
| Tern | 0.4 | Open two-seat skiff, long bow, one big fan, small gun on a hoop. |
| Lampship | 0.6 | A lighthouse lens as a weapon: a great ringed glass lens on a turntable with folding mirror petals. |
| Petrel | 0.6 | Drone tender: flat deck with six small drones sitting in circular nests, radar mast, twin light guns. |
| Gannet | 0.6 | Dive bomber: sharp white seabird shape, black wingtips, lift fans in the wings, one torpedo-like bomb. |
| Breakwater | 1.0 | Capital hovercraft: long, low, prow shaped like a sea wall with wave projectors, a two-gun turret and a glass bridge. |
| Harbour Hall | 4 cells | Headquarters: white sail-like roof shells round a glass hall, a slipway, a harbour light. |
| Tide Turbine | 2 | Generator: a large slow water turbine wheel in a white cradle, with cable drums. |
| Desalter | 3 | Refinery: three glass columns of glowing brine, a receiving apron for harvesters, coiled pipes. |
| Crew Quarters | 2 | Barracks: stacked white cabins like a ship's deckhouse, awnings, a small dock. |
| Slipway | 3 | Factory: a ramped hall open at -X under a curved gantry, a half-built hull inside. |
| Gull Deck | 3 | Airfield: a round landing deck on struts with lit markings and a control bubble. |
| Chart House | 3 | Tech building: a round glass chart room with a brass-and-white astrolabe turning above it. |
| Observatory | 3 | Top tech: a white slit dome with a great telescope that slowly turns. |
| Lens Post | 1 | Gun tower: a glass-lensed gun on a white mast. |
| Flare Mast | 1 | Anti-air: a cluster of flare tubes on a turntable mast. |

## Kharsa Foundries: ember orange and raw steel

Mining guilds. Riveted plate, brick, stacks, chains, heat-stained steel, furnace light through grilles.
Heavy and square-shouldered. Ground vehicles run on tracks (`kit.track`).

| Asset | Radius | What it is |
| --- | --- | --- |
| Slag Hauler | 0.6 | Harvester: a tracked ore wagon with a toothed scoop at the front and a high riveted hopper of pale crystal. |
| Rivetgun Team | soldier x2 | Two foundry hands with a tripod rivet cannon between them, one aiming, one feeding. One Hull; give both legs. |
| Hod | 0.5 | Salvage truck: short tracks, a jib crane, a magnet, and a bed of scrap. |
| Crucible | 0.6 | Slag thrower: a tilting ladle of molten slag on a tracked chassis, with a short wide nozzle. |
| Drop Forge | 0.7 | Siege mortar: a drop hammer frame made into a huge stubby mortar on tracks, spades at the back. |
| Bellows | 1.2 | Armoured airship gunship: a riveted gasbag ribbed with steel, a firebox gondola, side guns, two propellers. |
| Old Mother | 1.4 | A land-crawling furnace: a multi-track giant with a glowing maw, ram prow, stacks, a walkway and a crane. |
| Boiler House | 2 | Generator: a lying boiler under a gabled roof, big flywheel, one stack. |
| Smelter | 3 | Refinery: a blast furnace with a skip hoist, ladle, slag channel and a tipping bay for haulers. |
| Bunkhouse | 2 | Barracks: a long brick lodging with a steel mess door, washing lines, stove pipes. |
| Casting Yard | 3 | Factory: open-sided hall with an overhead crane carrying a tank hull, big doors at -X. |
| Balloon Shed | 3 | Airfield: a tall arched shed with a mooring mast and gas tanks. |
| Guild Office | 3 | Tech building: a heavy stone and steel hall with a clock-like pressure gauge and brass doors. |
| Great Furnace | 3 | Top tech: a towering furnace with a glowing throat, ringed walkways and hanging chains. |
| Slag Gun | 1 | Gun tower: a short heavy gun in a riveted drum on a brick stump. |
| Grapeshot Tower | 1 | Anti-air: a fan of wide barrels on a girder mast. |

## The Orchard: moss green and bone

Botanists whose machines are alive: laminated wood, resin, chitin plate, bone, seed silk, moss. Shapes grow
and curl; nothing is square. Use `natural`, `tube`, `blob`, `stamp` for leaves, thorns and scales. Amber or
green glow inside pods. Team colour on carapace, petals and silk.

| Asset | Radius | What it is |
| --- | --- | --- |
| Gatherer | 0.6 | Harvester: a six-legged beetle whose clear resin abdomen fills with pale crystal; scoop jaws. |
| Tender | soldier | A robed gardener in a woven seed-husk mask with a quill crossbow and glowing flasks. |
| Skitter | 0.3 | Fast pack hunter the size of a dog: six thin legs, blade forelimbs, a leaf-shaped back. |
| Thornback | 0.5 | Low four-legged beast with a raised fan of long quills across its back; the fan is the `Turret`. |
| Bramble | 0.6 | Living tank: a squat body of wound briar on four stump legs, one great thorn-firing bud on a stem as the `Turret`. |
| Sporecaster | 0.6 | Artillery: a walking pitcher plant with a tall ribbed throat and hanging spore sacs. |
| Burrower | 0.8 | Tunnelling carrier: a fat segmented grub in chitin plates with a spiral drill mouth, on many short legs. |
| Mothwing | 0.7 | Aircraft: a giant moth, furry body, broad patterned wings that beat (`sway` on X), spore glands. |
| Elder | 1.2 | A towering walking tree-colossus on four root legs, one huge club arm (`strike`), canopy and glowing heart. |
| Mother Tree | 4 cells | Headquarters: an immense hollow trunk with buttress roots, glowing doors, platforms and a canopy open enough to see in. |
| Rootwell | 2 | Generator: a ring of roots round a glowing green pool, with pulsing bulbs. |
| Press | 3 | Refinery: a great wooden screw press grown from living trunks, resin tanks of crystal. |
| Seedhouse | 2 | Barracks: a cluster of upright man-sized seed pods, one split open. |
| Brood Hollow | 3 | Factory: a ribbed burrow mouth facing -X under a chitin shell, eggs glowing within. |
| Moth Loft | 3 | Airfield: a tall woven silk loft hung between three bent trunks, with perches. |
| Grafting Shed | 3 | Tech building: a greenhouse of resin panes and branch ribs with strange growths inside. |
| Elder Grove | 3 | Top tech: a ring of standing trees with faces of bark round a floating glowing seed. |
| Thorn Post | 1 | Gun tower: a coiled vine with one big thorn bud that aims. |
| Quill Spire | 1 | Anti-air: a tall bone spire bristling with quills. |

## Boreal Signal: violet and gunmetal

Crews of polar listening stations. Slim walkers on long legs, dishes, horns, tuning forks, antenna masts,
frost on black metal. Violet panels and thin violet lights. Use `cover='e9eff4'` for snow and rime.

| Asset | Radius | What it is |
| --- | --- | --- |
| Sledger | 0.6 | Harvester: a four-legged walker carrying a slung ice-sledge hopper of pale crystal, with twin pick arms. |
| Listener | soldier | Parka, hood, big round ear dishes, long carbine. |
| Knocker | soldier | Heavy parka and a wide sound cannon like a drum slung at the hip. |
| Pathfinder | 0.4 | Light two-legged scout walker with backward knees, a sensor head and a small gun. |
| Strider | 0.6 | Main walker: two strong tall legs, a compact black hull, a tuning-fork pressure gun as the `Turret`. |
| Choir | 0.6 | Resonance battery: a four-legged platform with a rack of five graded horns like organ pipes. |
| Hush | 0.5 | Jammer: a slim four-legged walker under a wide umbrella of black mesh that slowly turns. |
| Whiteout | 0.7 | Aircraft: a dark swept wing with two frost tanks and four rotors, trailing nozzles. |
| Bell | 1.2 | A great tripod carrying an immense bronze-black bell with a striker (`strike`) and violet rings. |
| Listening Post | 4 cells | Headquarters: a cluster of drum-shaped polar huts on stilts round a huge steerable dish. |
| Thermal Tap | 2 | Generator: a drilled steam well with finned pipes and a turning rotor vent. |
| Ice Mill | 3 | Refinery: a conveyor up to a toothed crusher drum, crystal hoppers, snow heaps. |
| Dormitory | 2 | Barracks: insulated half-round huts with snow on top, warm windows, a ski rack. |
| Walker Bay | 3 | Factory: a tall gantry bay open at -X with a walker's legs hanging inside. |
| Wind Hangar | 3 | Airfield: a landing pad ringed by wind fences with a windsock and a low arched hangar. |
| Signal Room | 3 | Tech building: a black faceted building covered in small dishes with a sweeping radar. |
| Long Array | 3 | Top tech: a row of tall antenna rings that slowly rotate round a violet beam. |
| Resonator | 1 | Gun tower: a tuning fork gun on a three-legged stand. |
| Shrike Mast | 1 | Anti-air: a needle mast with four swivelling spike launchers. |

## The interface

The interface is part of the world: every console is a model in its faction's own materials, rendered straight on by
`tools/blender/hud.py`. Meridian has white hull plate, teal and brass; Kharsa riveted rust-red steel; the Orchard bark,
moss and small lights; Boreal black metal with violet strips, snow and icicles.

- **Consoles** hold the map, tide, credits, selection and building menu. Their openings show dark glass, drawn by the
  game, so words and numbers stay sharp at any size. The middle of the screen stays free.
- **Lettering**: Brinefall's own capitals, cut like plate steel, for names, headings and figures. Sentences, and names
  on small cards, use the plain face.
- **Colour**: the faction's colour marks what is chosen. Gold means waiting or asking, orange a warning or too
  expensive, red a loss, green mine or done. A colour never carries a message without words or a symbol.
- **Menus** are frosted glass over the live battle, in pale salt and teal, with a painting of the army it is about.
- **Movement** is short: hover 0.1 s, screens 0.3 s, announcements slide in and leave by themselves.
- Laid out on a height of 1080 units and scaled by the window's height. Checked at 16:9, 4:3 and 21:9.
