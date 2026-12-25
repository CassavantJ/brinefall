// The whole state of a match, and the step that advances it by one tick.
#pragma once

#include "Map.h"

namespace brine
{

using Id = uint32_t; // Units and structures share one count. 0 is nothing.
constexpr int kPlayers = 4;

enum class Order : uint8_t { Idle, Move, AttackMove, Attack, Harvest, Board };

struct Unit
{
	Id id = 0;
	const UnitDef* def = nullptr;
	uint8_t owner = 0;
	Order order = Order::Idle;
	Vec pos;
	Vec last;
	Vec goal;
	Angle facing = 0;
	Angle aim = 0;
	Angle want = 0;
	Id target = 0;
	int health = 0;
	int cooldown = 0;
	int settled = 0; // Ticks since it last moved.
	int stuck = 0;
	bool lost = false; // There's no way to where it's going.
	int cargo = 0;
	int destroyed = 0; // Value of everything it has destroyed.
	int slow = 0;
	int burn = 0;
	int stun = 0;
	int marked = 0;
	int shielded = 0;
	int mended = -1; // The last tick a healer reached it. Healers don't add up.
	int hidden = 0;
	int silenced = 0; // A jammer is close, so its special ability doesn't work.
	int loud = 0;   // Gives a hidden unit away after it fires.
	int guard = 0;  // Until it can shoot down another shell.
	int under = 0;  // Ticks left in a tunnel.
	Id aboard = 0;  // The carrier it's riding in.

	/** Whether it has an ability and nothing is keeping it from using it. */
	bool can(Trait trait) const { return (def->traits & trait) != 0 && silenced == 0; }
	int rank() const { return destroyed >= def->cost * 7 ? 2 : destroyed >= def->cost * 3 ? 1 : 0; }
};

struct Structure
{
	Id id = 0;
	Role role = Role::Headquarters;
	uint8_t owner = 0;
	int x = 0;
	int y = 0;
	int health = 0;
	int left = 0; // Work still to do before it's finished.
	int cooldown = 0;
	Id target = 0;
	Angle aim = 0;
	bool mending = false;
	bool rallies = false;
	Vec rally;

	bool done() const { return left <= 0; }
	int size() const { return structureDef(role).size; }
	Vec centre() const { return {Fix(x) + Fix::ratio(size(), 2), Fix(y) + Fix::ratio(size(), 2)}; }
};

struct Shot
{
	int due;
	Id source;
	Id target;
	Vec from;
	Vec at;
	const Weapon* weapon;
	int percent;
	uint8_t owner;
	bool blocked = false;
};

/** Ground under some lasting effect. */
enum class ZoneKind : uint8_t { Noon, Seawall, Tapping, Root, RedBloom, Wave, Frost, Cloud };

struct Zone
{
	ZoneKind kind;
	uint8_t owner;
	Vec at;
	Vec to; // The far end, for a river of slag.
	Fix radius;
	int from;
	int until;
};

/** Something worth showing or hearing. The rules never read these. */
enum class EventKind : uint8_t { Fire, Hit, Block, UnitLost, StructureLost, Placed, Finished, Trained, Upgraded, PowerReady, PowerUsed, PlayerOut };

struct Event
{
	EventKind kind;
	uint8_t owner = 0;
	Id source = 0;
	Id target = 0;
	Vec from;
	Vec at;
	const Weapon* weapon = nullptr;
	int what = 0; // Unit index, role or power, whichever fits the kind.
	int ticks = 0; // Flight time of a shot.
};

struct Wreck
{
	Vec pos;
	int worth;
	int until;
};

struct Queue
{
	std::vector<uint16_t> items; // Indexes into allUnits().
	int progress = 0;
	bool paid = false;
};

struct Player
{
	Faction faction = Faction::Meridian;
	bool alive = true;
	int credits = 0;
	int charge = 0;
	int load = 0;
	int path = -1; // Index into allPaths().
	int steps = 0;
	int research = 0; // Ticks left on the current step.
	Queue queues[3];  // One for each UnitClass.
	int bonus[11][6] = {};
	int mined = 0;
	int destroyed = 0;
	int powerWait = 0; // Ticks until the signature power is ready.
	int dash = 0;      // Ticks left of each power that covers everything a player owns.
	int heartwood = 0;
	int vanish = 0;

	int bonusFor(Stat stat, Who who) const { return bonus[static_cast<int>(stat)][static_cast<int>(who)]; }
	/** Percent of full speed that production runs at. */
	int efficiency() const { return load <= charge ? 100 : charge <= 0 ? 35 : 35 + 65 * charge / load; }
};

/** Whether a building may stand somewhere, or what is wrong with the spot. */
enum class Spot : uint8_t { Good, NoMaker, Edge, Crowded, Cliff, Field, Floods, Blocked, Far };

enum class CommandKind : uint8_t { Give, Build, Train, Cancel, Path, Sell, Power, Unload, Rally, Repair, Resign };

constexpr int kPowerWait = secs(210);

/** One thing a player asked for. Matches are replayed and kept in step online from these alone. */
struct Command
{
	uint8_t player = 0;
	CommandKind kind = CommandKind::Give;
	Order order = Order::Move;
	int what = 0; // Role, unit index or path index.
	Vec at;
	Id target = 0;
	std::vector<Id> units;
};

class World
{
public:
	/** Faction::Count leaves a seat empty. */
	World(uint64_t seed, const Faction (&factions)[kPlayers], Seabed seabed = Seabed::Channel);

	void step(const std::vector<Command>& commands);
	/** A fingerprint of the match. Two computers in step always agree on it. */
	uint64_t hash() const;

	Unit* unit(Id id);
	const Unit* unit(Id id) const { return const_cast<World*>(this)->unit(id); }
	Structure* structure(Id id);
	const Structure* structure(Id id) const { return const_cast<World*>(this)->structure(id); }

	int count(int player, Role role, bool finishedOnly) const;
	Spot spotFor(int player, Role role, int x, int y) const;
	bool canPlace(int player, Role role, int x, int y) const { return spotFor(player, role, x, y) == Spot::Good; }
	bool canTrain(int player, const UnitDef& def) const;
	bool sees(int player, Vec at) const;
	/** Whether a player knows a unit is there: in sight, and neither hidden, carried nor tunnelling. */
	bool spots(int player, const Unit& u) const;
	bool isHidden(const Unit& u) const;
	/** The signature power a player has unlocked, or None. */
	Power powerOf(int player) const;
	int passengers(Id carrier) const;
	/** Rootbed: ground near the Orchard's buildings, or seeded by a power or an Elder. */
	bool rooted(int player, Vec at) const;
	int structureCost(int player, Role role) const;
	int unitCost(int player, const UnitDef& def) const;
	int maxHealth(const Unit& u) const;
	int maxHealth(const Structure& s) const;
	Fix rangeOf(const Unit& u) const;
	/** The last player standing, or -1 while the match goes on. */
	int winner() const;

	int tick = 0;
	Rng rng;
	Map map;
	Fix water = kLowWater;
	Player players[kPlayers];
	std::vector<Unit> units;           // Always sorted by id.
	std::vector<Structure> structures; // Always sorted by id.
	std::vector<Shot> shots;
	std::vector<Wreck> wrecks;
	std::vector<Zone> zones;
	std::vector<Event> events; // From the latest step only.

	/** What each unit type cost and what it destroyed, for the score screen and for balance. */
	struct Tally
	{
		int built = 0;
		int drowned = 0;
		int64_t destroyed = 0;
	};
	std::vector<Tally> tally; // One for each of allUnits().

private:
	struct Flow
	{
		int cell = -1;
		int layer = 0;
		int version = -1;
		int used = 0;
		std::vector<uint16_t> cost;
	};
	struct Aim
	{
		bool found = false;
		Vec pos;
		Fix radius;
	};

	void apply(const Command& c);
	Id spawn(int player, const UnitDef& def, Vec at);
	Id place(int player, Role role, int x, int y, bool finished);
	void setCells(const Structure& s, uint16_t value);
	void refreshBonuses(Player& p);
	void produce();
	void updateVision();
	void sortIntoBuckets();
	void updateUnit(Unit& u);
	void updateHarvester(Unit& u);
	void updateStructure(Structure& s);
	void updateZones();
	void cast(int player, Vec at);
	void unload(Unit& carrier);
	void fire(const Shot& shot);
	void freeze(const Zone& z, bool solid);
	void travel(Unit& u, Vec goal);
	void spread();
	void upkeep();
	void land(const Shot& shot);
	void hurt(Unit& u, int amount, const Shot& shot);
	void hurt(Structure& s, int amount, const Shot& shot);
	void clearDead();
	Aim aimAt(Id id, int viewer) const;
	bool inZone(ZoneKind kind, int owner, Vec at) const;
	Id acquire(Vec pos, int owner, const Weapon& weapon, Fix reach) const;
	const Flow& flowTo(int x, int y, const UnitDef& def);
	bool clearLine(Vec a, Vec b, const UnitDef& def) const;
	template <typename F> void nearby(Vec at, Fix reach, F&& visit) const;

	Id nextId = 1;
	int version = 0;
	bool planHigh = false;
	std::vector<Flow> flows;
	std::vector<uint8_t> visible; // A bit for each player who sees a cell, and four more for who would notice something hidden.
	std::vector<uint16_t> bucketStart;
	std::vector<uint16_t> bucketItems;
};

} // namespace brine
