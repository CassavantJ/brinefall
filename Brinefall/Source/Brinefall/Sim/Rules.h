// Every number that defines the game: factions, units, structures, weapons and upgrade paths.
// Distances are in cells (one cell is 4 metres) and times are in ticks (20 a second).
#pragma once

#include "Fix.h"

#include <span>

namespace brine
{

constexpr int kTicksPerSecond = 20;
constexpr int secs(int s) { return s * kTicksPerSecond; }
constexpr Fix tenths(int t) { return Fix::ratio(t, 10); }

enum class Faction : uint8_t { Meridian, Kharsa, Orchard, Boreal, Count };
enum class UnitClass : uint8_t { Infantry, Vehicle, Aircraft };
enum class Move : uint8_t { Foot, Track, Hover, Walker, Air };
enum class Armour : uint8_t { Flesh, Light, Plate, Air, Structure, Count };
enum class Warhead : uint8_t { Slug, Pierce, Blast, Heat, Beam, Quill, Spore, Sound, Count };

/** Damage in percent for a warhead against an armour. */
int versus(Warhead warhead, Armour armour);

enum Trait : uint32_t
{
	Harvests = 1 << 0,  // Carries halcite to a refinery.
	Salvages = 1 << 1,  // Turns wrecks into halcite.
	Heals = 1 << 2,     // Mends allies nearby.
	Marks = 1 << 3,     // Enemies it hits take more damage from everyone.
	Climbs = 1 << 4,    // Crosses cliffs.
	Jams = 1 << 5,      // Hides allies nearby and silences enemy abilities.
	SetsUp = 1 << 6,    // Must stand still and unfold before firing.
	Carries = 1 << 7,   // Holds eight infantry.
	Tunnels = 1 << 8,   // Travels between patches of rootbed.
	Listens = 1 << 9,   // Hears enemies through the fog while still.
	SeedsRoot = 1 << 10, // Leaves rootbed behind it.
	Intercepts = 1 << 11, // Shoots missiles and shells out of the air.
	Shields = 1 << 12,  // Protects allies behind it.
	Chorus = 1 << 13,   // Three close together strike as one.
	Rams = 1 << 14,     // Crushes walls and light vehicles.
	Shrouds = 1 << 15,  // Leaves cloud that blocks sight.
};

struct Weapon
{
	int damage = 0;
	int cooldown = 0;
	Fix range;
	Fix minRange;
	Fix splash;
	Warhead warhead = Warhead::Slug;
	int shellSpeed = 0; // Cells a second. 0 hits at once.
	bool ground = true;
	bool air = false;
	int slowTicks = 0;
	int burnTicks = 0;
	int stunTicks = 0;
};

struct UnitDef
{
	const char* id;
	const char* name;
	Faction faction;
	UnitClass kind;
	Move move;
	Armour armour;
	int tier; // 1 Outpost, 2 Station, 3 Citadel.
	int cost;
	int buildTicks;
	int health;
	Fix speed; // Cells a second.
	Fix radius;
	int turn; // Degrees a second.
	int sight;
	uint32_t traits;
	Weapon weapon;
	int load = 500; // Halcite a harvester carries home.
};

enum class Role : uint8_t { Headquarters, Generator, Refinery, Barracks, Factory, Airfield, Station, Citadel, Turret, FlakTurret, Count };

struct StructureDef
{
	Role role;
	int size; // Cells along each side.
	int cost;
	int buildTicks;
	int health;
	int charge; // Made if positive, used if negative.
	int sight;
	Role needs; // Itself when nothing is needed.
	Weapon weapon;
};

struct FactionDef
{
	const char* name;
	const char* blurb;
	uint32_t colour;
	bool usesCharge;
	int structureHealth; // Percent.
	int structureCost;   // Percent.
	const char* structures[static_cast<int>(Role::Count)];
};

enum class Stat : uint8_t { Speed, Damage, Range, Health, BuildTime, Cost, Regen, Sight, Cooldown, Splash, Effect };
enum class Who : uint8_t { All, Infantry, Vehicles, Aircraft, Structures, Harvesters };

struct Modifier
{
	Stat stat;
	Who who;
	int percent; // Added to 100. For Regen, tenths of a percent of full health a second.
};

enum class Power : uint8_t { None, Slipstream, Noon, Seawall, AllHands, Tapping, ScrapTitan, Overgrowth, Heartwood, RedBloom, StandingWave, Vanish, DeepFrost };

struct PathStep
{
	const char* name;
	int cost;
	Modifier effects[2];
	Power power;
};

struct PathDef
{
	Faction faction;
	const char* name;
	const char* blurb;
	PathStep steps[3];
};

std::span<const UnitDef> allUnits();
std::span<const PathDef> allPaths();
const FactionDef& factionDef(Faction faction);
const StructureDef& structureDef(Role role);

} // namespace brine
