#include "Rules.h"

namespace brine
{

namespace
{

// Columns: Flesh, Light, Plate, Air, Structure.
constexpr int kVersus[static_cast<int>(Warhead::Count)][static_cast<int>(Armour::Count)] = {
	{100, 55, 22, 60, 20},  // Slug
	{35, 100, 100, 90, 60}, // Pierce
	{100, 75, 55, 25, 120}, // Blast
	{140, 85, 50, 20, 110}, // Heat
	{80, 100, 85, 70, 100}, // Beam
	{90, 95, 70, 100, 40},  // Quill
	{130, 60, 30, 40, 55},  // Spore
	{75, 85, 95, 80, 105},  // Sound
};

using enum UnitClass;
constexpr Faction ME = Faction::Meridian, KH = Faction::Kharsa, OR = Faction::Orchard, BO = Faction::Boreal;

constexpr UnitDef kUnits[] = {
	// Meridian Compact: everything they drive hovers.
	{"dredger", "Dredger", ME, Vehicle, Move::Hover, Armour::Light, 1, 1400, secs(20), 800, tenths(32), tenths(6), 160, 6, Harvests, {}},
	{"warden", "Warden", ME, Infantry, Move::Foot, Armour::Flesh, 1, 150, secs(5), 130, tenths(16), tenths(2), 720, 7, Shields, {.damage = 9, .cooldown = 9, .range = tenths(55), .warhead = Warhead::Slug, .air = true}},
	{"harpooner", "Harpooner", ME, Infantry, Move::Foot, Armour::Flesh, 1, 300, secs(8), 110, tenths(15), tenths(2), 720, 7, 0, {.damage = 44, .cooldown = secs(2), .range = 7, .warhead = Warhead::Pierce, .shellSpeed = 16, .air = true, .slowTicks = secs(2)}},
	{"tern", "Tern", ME, Vehicle, Move::Hover, Armour::Light, 1, 500, secs(9), 270, tenths(52), tenths(4), 300, 10, Marks, {.damage = 11, .cooldown = 5, .range = 5, .warhead = Warhead::Slug, .air = true}},
	{"cutter", "Cutter", ME, Vehicle, Move::Hover, Armour::Light, 1, 850, secs(13), 432, tenths(36), tenths(5), 200, 8, 0, {.damage = 62, .cooldown = 34, .range = tenths(68), .warhead = Warhead::Pierce, .shellSpeed = 26}},
	{"lampship", "Lampship", ME, Vehicle, Move::Hover, Armour::Light, 2, 1350, secs(20), 290, tenths(26), tenths(6), 140, 8, SetsUp, {.damage = 110, .cooldown = secs(3), .range = 11, .minRange = 2, .warhead = Warhead::Beam}},
	{"petrel", "Petrel", ME, Vehicle, Move::Hover, Armour::Light, 2, 1200, secs(18), 440, tenths(30), tenths(6), 160, 9, Intercepts, {.damage = 13, .cooldown = 6, .range = 8, .warhead = Warhead::Slug, .air = true}},
	{"gannet", "Gannet", ME, Aircraft, Move::Air, Armour::Air, 2, 1100, secs(17), 380, 9, tenths(6), 200, 9, 0, {.damage = 290, .cooldown = secs(9), .range = 3, .splash = tenths(12), .warhead = Warhead::Pierce, .shellSpeed = 14}},
	{"breakwater", "Breakwater", ME, Vehicle, Move::Hover, Armour::Plate, 3, 2600, secs(36), 1300, tenths(20), tenths(10), 80, 9, Shields, {.damage = 95, .cooldown = 38, .range = 9, .splash = tenths(8), .warhead = Warhead::Blast, .shellSpeed = 20}},

	// Kharsa Foundries: thick, slow and cheap to replace.
	{"ore_hod", "Slag Hauler", KH, Vehicle, Move::Track, Armour::Plate, 1, 1400, secs(20), 1100, tenths(28), tenths(6), 110, 6, Harvests, {}, 950}, // Can't work through a flood, so it carries nearly double.
	{"shiftworker", "Shiftworker", KH, Infantry, Move::Foot, Armour::Flesh, 1, 90, secs(3), 105, tenths(15), tenths(2), 720, 6, 0, {.damage = 9, .cooldown = 10, .range = tenths(48), .warhead = Warhead::Slug, .air = true}},
	{"rivetgun", "Rivetgun Team", KH, Infantry, Move::Foot, Armour::Flesh, 1, 280, secs(7), 160, tenths(13), tenths(3), 720, 6, SetsUp, {.damage = 23, .cooldown = 17, .range = 7, .warhead = Warhead::Pierce, .shellSpeed = 24, .air = true}},
	{"hod", "Hod", KH, Vehicle, Move::Track, Armour::Light, 1, 600, secs(10), 420, tenths(30), tenths(5), 160, 7, Salvages | Heals, {}},
	{"anvil", "Anvil", KH, Vehicle, Move::Track, Armour::Plate, 1, 900, secs(14), 800, tenths(28), tenths(6), 110, 7, 0, {.damage = 82, .cooldown = 40, .range = tenths(62), .warhead = Warhead::Pierce, .shellSpeed = 22}},
	{"crucible", "Crucible", KH, Vehicle, Move::Track, Armour::Plate, 2, 1000, secs(15), 740, tenths(31), tenths(6), 120, 7, 0, {.damage = 21, .cooldown = 6, .range = tenths(35), .splash = tenths(6), .warhead = Warhead::Heat, .shellSpeed = 9, .burnTicks = secs(4)}},
	{"drop_forge", "Drop Forge", KH, Vehicle, Move::Track, Armour::Light, 2, 1300, secs(20), 340, tenths(19), tenths(7), 70, 7, SetsUp, {.damage = 135, .cooldown = secs(5), .range = 14, .minRange = 5, .splash = tenths(16), .warhead = Warhead::Blast, .shellSpeed = 11}},
	{"bellows", "Bellows", KH, Aircraft, Move::Air, Armour::Air, 2, 1500, secs(23), 900, tenths(22), tenths(12), 60, 8, 0, {.damage = 46, .cooldown = 18, .range = tenths(65), .splash = tenths(7), .warhead = Warhead::Blast, .shellSpeed = 14, .air = true}},
	{"old_mother", "Old Mother", KH, Vehicle, Move::Track, Armour::Plate, 3, 3000, secs(42), 2300, tenths(13), tenths(14), 45, 8, Heals | Rams, {.damage = 140, .cooldown = 50, .range = 7, .splash = 1, .warhead = Warhead::Heat, .shellSpeed = 16, .burnTicks = secs(3)}},

	// The Orchard: living machines that mend on their own rootbed.
	{"gatherer", "Gatherer", OR, Vehicle, Move::Walker, Armour::Light, 1, 1300, secs(18), 760, tenths(27), tenths(6), 180, 6, Harvests, {}},
	{"tender", "Tender", OR, Infantry, Move::Foot, Armour::Flesh, 1, 190, secs(5), 122, tenths(17), tenths(2), 720, 7, Heals, {.damage = 10, .cooldown = 12, .range = 5, .warhead = Warhead::Quill, .shellSpeed = 18, .air = true}},
	{"skitter", "Skitter", OR, Infantry, Move::Foot, Armour::Light, 1, 160, secs(4), 180, tenths(40), tenths(3), 900, 7, Chorus, {.damage = 19, .cooldown = 14, .range = 1, .warhead = Warhead::Quill}},
	{"thornback", "Thornback", OR, Vehicle, Move::Foot, Armour::Light, 1, 700, secs(10), 400, tenths(26), tenths(5), 220, 7, 0, {.damage = 32, .cooldown = 26, .range = tenths(65), .splash = tenths(4), .warhead = Warhead::Quill, .shellSpeed = 20, .air = true}},
	{"bramble", "Bramble", OR, Vehicle, Move::Foot, Armour::Plate, 1, 860, secs(13), 650, tenths(23), tenths(6), 130, 7, SetsUp, {.damage = 54, .cooldown = 32, .range = tenths(70), .warhead = Warhead::Pierce, .shellSpeed = 22}},
	{"sporecaster", "Sporecaster", OR, Vehicle, Move::Foot, Armour::Light, 2, 1200, secs(18), 330, tenths(20), tenths(6), 90, 8, Shrouds, {.damage = 70, .cooldown = secs(4), .range = 13, .minRange = 4, .splash = 2, .warhead = Warhead::Spore, .shellSpeed = 10, .slowTicks = secs(3), .burnTicks = secs(4)}},
	{"burrower", "Burrower", OR, Vehicle, Move::Foot, Armour::Plate, 2, 900, secs(14), 700, tenths(24), tenths(8), 120, 6, Carries | Tunnels, {}},
	{"mothwing", "Mothwing", OR, Aircraft, Move::Air, Armour::Air, 2, 1000, secs(15), 300, tenths(62), tenths(7), 260, 10, Shrouds, {.damage = 26, .cooldown = 14, .range = 5, .splash = tenths(8), .warhead = Warhead::Spore, .shellSpeed = 12, .air = true, .slowTicks = secs(1)}},
	{"elder", "Elder", OR, Vehicle, Move::Walker, Armour::Plate, 3, 2800, secs(40), 1900, tenths(16), tenths(12), 70, 9, SeedsRoot | Rams, {.damage = 130, .cooldown = 34, .range = 3, .splash = tenths(15), .warhead = Warhead::Blast}},

	// Boreal Signal: few units, all of them tricky.
	{"sledger", "Sledger", BO, Vehicle, Move::Walker, Armour::Light, 1, 1350, secs(19), 780, tenths(28), tenths(6), 170, 6, Harvests, {}},
	{"listener", "Listener", BO, Infantry, Move::Foot, Armour::Flesh, 1, 160, secs(5), 120, tenths(17), tenths(2), 720, 8, Listens, {.damage = 13, .cooldown = 12, .range = 6, .warhead = Warhead::Slug, .air = true}},
	{"knocker", "Knocker", BO, Infantry, Move::Foot, Armour::Flesh, 1, 350, secs(8), 120, tenths(15), tenths(2), 720, 7, 0, {.damage = 42, .cooldown = 38, .range = 6, .warhead = Warhead::Sound, .air = true}},
	{"pathfinder", "Pathfinder", BO, Vehicle, Move::Walker, Armour::Light, 1, 450, secs(10), 275, tenths(42), tenths(4), 300, 10, Climbs, {.damage = 20, .cooldown = 9, .range = tenths(55), .warhead = Warhead::Slug, .air = true}},
	{"strider", "Strider", BO, Vehicle, Move::Walker, Armour::Plate, 1, 950, secs(16), 640, tenths(28), tenths(6), 170, 8, 0, {.damage = 63, .cooldown = 32, .range = tenths(66), .splash = tenths(4), .warhead = Warhead::Sound}},
	{"choir", "Choir", BO, Vehicle, Move::Walker, Armour::Light, 2, 1400, secs(19), 340, tenths(22), tenths(6), 110, 8, SetsUp | Chorus, {.damage = 90, .cooldown = secs(3), .range = 12, .minRange = 3, .splash = tenths(12), .warhead = Warhead::Sound, .shellSpeed = 18}},
	{"hush", "Hush", BO, Vehicle, Move::Walker, Armour::Light, 2, 1100, secs(17), 380, tenths(28), tenths(5), 180, 8, Jams, {}},
	{"whiteout", "Whiteout", BO, Aircraft, Move::Air, Armour::Air, 2, 1100, secs(17), 440, 7, tenths(7), 220, 9, Shrouds, {.damage = 85, .cooldown = secs(3), .range = 4, .splash = tenths(16), .warhead = Warhead::Sound, .shellSpeed = 12, .air = true, .slowTicks = secs(4)}},
	{"bell", "Bell", BO, Vehicle, Move::Walker, Armour::Plate, 3, 2900, secs(41), 1500, tenths(17), tenths(12), 60, 9, 0, {.damage = 120, .cooldown = secs(4), .range = 6, .splash = 4, .warhead = Warhead::Sound, .stunTicks = secs(1)}},
};

constexpr Weapon kTurretGun{.damage = 48, .cooldown = 24, .range = 8, .warhead = Warhead::Pierce, .shellSpeed = 26};
constexpr Weapon kFlakGun{.damage = 26, .cooldown = 10, .range = 9, .splash = tenths(8), .warhead = Warhead::Quill, .shellSpeed = 30, .ground = false, .air = true};

constexpr StructureDef kStructures[static_cast<int>(Role::Count)] = {
	{Role::Headquarters, 4, 2500, secs(60), 2500, 40, 9, Role::Headquarters, {}},
	{Role::Generator, 2, 600, secs(12), 650, 100, 4, Role::Headquarters, {}},
	{Role::Refinery, 3, 2000, secs(28), 1300, -40, 5, Role::Generator, {}},
	{Role::Barracks, 2, 500, secs(11), 780, -15, 5, Role::Generator, {}},
	{Role::Factory, 3, 2000, secs(28), 1380, -30, 5, Role::Refinery, {}},
	{Role::Airfield, 3, 1200, secs(20), 880, -35, 7, Role::Station, {}},
	{Role::Station, 3, 1500, secs(26), 960, -45, 8, Role::Factory, {}},
	{Role::Citadel, 3, 2500, secs(40), 1130, -80, 8, Role::Station, {}},
	{Role::Turret, 1, 700, secs(12), 700, -20, 8, Role::Barracks, kTurretGun},
	{Role::FlakTurret, 1, 800, secs(12), 650, -20, 9, Role::Barracks, kFlakGun},
};

constexpr FactionDef kFactions[static_cast<int>(Faction::Count)] = {
	{"Meridian Compact", "Everything hovers, so the tide is their road. Fast, long ranged and fragile.", 0x1E8C8A, true, 94, 104,
		{"Harbour Hall", "Tide Turbine", "Desalter", "Crew Quarters", "Slipway", "Gull Deck", "Chart House", "Observatory", "Lens Post", "Flare Mast"}},
	{"Kharsa Foundries", "Heavy armour on tracks, cheap crews, and profit from every wreck.", 0xC2541A, true, 106, 103,
		{"Foundry Gate", "Boiler House", "Smelter", "Bunkhouse", "Casting Yard", "Balloon Shed", "Guild Office", "Great Furnace", "Slag Gun", "Grapeshot Tower"}},
	{"The Orchard", "Living machines that need no charge and heal on the rootbed they spread.", 0x6E8F3A, false, 102, 106,
		{"Mother Tree", "Rootwell", "Press", "Seedhouse", "Brood Hollow", "Moth Loft", "Grafting Shed", "Elder Grove", "Thorn Post", "Quill Spire"}},
	{"Boreal Signal", "Walkers that wade any tide, with sound for a weapon and silence for cover.", 0x7A5BC0, true, 102, 100,
		{"Listening Post", "Thermal Tap", "Ice Mill", "Dormitory", "Walker Bay", "Wind Hangar", "Signal Room", "Long Array", "Resonator", "Shrike Mast"}},
};

constexpr PathDef kPaths[] = {
	{ME, "Open Water", "Hit first, hit the side, and be gone.", {
		{"Trimmed Hulls", 1500, {{Stat::Speed, Who::Vehicles, 15}, {Stat::Sight, Who::All, 10}}, Power::None},
		{"Raking Fire", 2500, {{Stat::Cooldown, Who::Vehicles, -12}, {Stat::Speed, Who::Aircraft, 15}}, Power::None},
		{"Slipstream", 3500, {{Stat::Damage, Who::All, 10}, {}}, Power::Slipstream}}},
	{ME, "Clear Lens", "Nothing on the flats is out of reach.", {
		{"Ground Glass", 1500, {{Stat::Range, Who::Vehicles, 10}, {Stat::Sight, Who::All, 20}}, Power::None},
		{"Second Mirror", 2500, {{Stat::Damage, Who::Vehicles, 14}, {}}, Power::None},
		{"Noon", 3500, {{Stat::Range, Who::Structures, 15}, {}}, Power::Noon}}},
	{ME, "Safe Harbour", "Build it once and keep it.", {
		{"Double Moorings", 1500, {{Stat::Health, Who::Structures, 25}, {Stat::Regen, Who::Structures, 4}}, Power::None},
		{"Foam Cores", 2500, {{Stat::Health, Who::Vehicles, 16}, {}}, Power::None},
		{"Seawall", 3500, {{Stat::Regen, Who::Vehicles, 5}, {}}, Power::Seawall}}},
	{KH, "Night Shift", "There is always another crew.", {
		{"Overtime", 1500, {{Stat::BuildTime, Who::Infantry, -30}, {Stat::Cost, Who::Infantry, -10}}, Power::None},
		{"Two Lines", 2500, {{Stat::BuildTime, Who::Vehicles, -22}, {Stat::Health, Who::Infantry, 15}}, Power::None},
		{"All Hands", 3500, {{Stat::Damage, Who::Infantry, 18}, {}}, Power::AllHands}}},
	{KH, "Deep Furnace", "Everything burns if you are patient.", {
		{"Hotter Slag", 1500, {{Stat::Effect, Who::All, 40}, {Stat::Splash, Who::Vehicles, 10}}, Power::None},
		{"Blast Draught", 2500, {{Stat::Damage, Who::Vehicles, 13}, {}}, Power::None},
		{"Tapping", 3500, {{Stat::Damage, Who::Structures, 20}, {}}, Power::Tapping}}},
	{KH, "Plate and Rivet", "Slow is fine. Stopped is not.", {
		{"Second Skin", 1500, {{Stat::Health, Who::Vehicles, 14}, {}}, Power::None},
		{"Scrap Bounty", 2500, {{Stat::Cost, Who::Vehicles, -10}, {Stat::Health, Who::Harvesters, 25}}, Power::None},
		{"Scrap Titan", 3500, {{Stat::Health, Who::Structures, 15}, {}}, Power::ScrapTitan}}},
	{OR, "Wildfire Bloom", "Grow faster than they can cut.", {
		{"Early Spring", 1500, {{Stat::BuildTime, Who::All, -14}, {Stat::Speed, Who::Infantry, 10}}, Power::None},
		{"Thick Litter", 2500, {{Stat::Cost, Who::Infantry, -20}, {Stat::Damage, Who::Infantry, 15}}, Power::None},
		{"Overgrowth", 3500, {{Stat::Speed, Who::Vehicles, 12}, {}}, Power::Overgrowth}}},
	{OR, "Deep Root", "Let them come to the trees.", {
		{"Sapwood", 1500, {{Stat::Regen, Who::All, 5}, {}}, Power::None},
		{"Ringed Bark", 2500, {{Stat::Health, Who::Vehicles, 13}, {Stat::Health, Who::Structures, 20}}, Power::None},
		{"Heartwood", 3500, {{Stat::Damage, Who::Structures, 25}, {}}, Power::Heartwood}}},
	{OR, "Bitter Seed", "The ground itself takes our side.", {
		{"Sour Pollen", 1500, {{Stat::Effect, Who::All, 35}, {}}, Power::None},
		{"Long Drift", 2500, {{Stat::Splash, Who::All, 20}, {Stat::Range, Who::Vehicles, 7}}, Power::None},
		{"Red Bloom", 3500, {{Stat::Damage, Who::All, 9}, {}}, Power::RedBloom}}},
	{BO, "Resonance", "Three voices are louder than nine.", {
		{"Tuning", 1500, {{Stat::Splash, Who::Vehicles, 20}, {Stat::Damage, Who::Infantry, 10}}, Power::None},
		{"Close Harmony", 2500, {{Stat::Damage, Who::Vehicles, 14}, {}}, Power::None},
		{"Standing Wave", 3500, {{Stat::Cooldown, Who::Vehicles, -8}, {}}, Power::StandingWave}}},
	{BO, "Dead Air", "What they cannot hear, they cannot fight.", {
		{"Soft Feet", 1500, {{Stat::Speed, Who::All, 10}, {Stat::Sight, Who::All, 15}}, Power::None},
		{"False Echo", 2500, {{Stat::Range, Who::Vehicles, 9}, {}}, Power::None},
		{"Vanish", 3500, {{Stat::Damage, Who::All, 9}, {}}, Power::Vanish}}},
	{BO, "Long Winter", "Cold makes everything brittle.", {
		{"Hoarfrost", 1500, {{Stat::Effect, Who::All, 40}, {}}, Power::None},
		{"Black Ice", 2500, {{Stat::Health, Who::Vehicles, 13}, {}}, Power::None},
		{"Deep Frost", 3500, {{Stat::Damage, Who::Vehicles, 9}, {}}, Power::DeepFrost}}},
};

} // namespace

int versus(Warhead warhead, Armour armour) { return kVersus[static_cast<int>(warhead)][static_cast<int>(armour)]; }
std::span<const UnitDef> allUnits() { return kUnits; }
std::span<const PathDef> allPaths() { return kPaths; }
const FactionDef& factionDef(Faction faction) { return kFactions[static_cast<int>(faction)]; }
const StructureDef& structureDef(Role role) { return kStructures[static_cast<int>(role)]; }

} // namespace brine
