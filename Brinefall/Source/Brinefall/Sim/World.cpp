#include "World.h"

#include <algorithm>
#include <string_view>
#include <utility>

namespace brine
{

namespace
{

constexpr int N = Map::kSize;
constexpr int kBucket = 4;
constexpr int kBuckets = N / kBucket;
constexpr uint16_t kFar = 65535;
constexpr std::pair<int, int> kSteps[] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}};

Vec cellCentre(int x, int y) { return {Fix(x) + Fix::ratio(1, 2), Fix(y) + Fix::ratio(1, 2)}; }
int plus(int value, int percent) { return value * (100 + percent) / 100; }
Who whoIs(const UnitDef& d)
{
	if (d.traits & Harvests) return Who::Harvesters;
	return d.kind == UnitClass::Infantry ? Who::Infantry : d.kind == UnitClass::Vehicle ? Who::Vehicles : Who::Aircraft;
}

// What the lasting effects do, as if they were weapons.
constexpr Weapon kNoonRay{.damage = 40, .warhead = Warhead::Beam, .air = true};
constexpr Weapon kSlagRiver{.damage = 15, .warhead = Warhead::Heat, .burnTicks = secs(3)};
constexpr Weapon kSpores{.damage = 15, .warhead = Warhead::Spore, .air = true, .slowTicks = secs(2)};
constexpr Weapon kGreatWave{.damage = 1500, .warhead = Warhead::Sound, .stunTicks = secs(3)};
constexpr Weapon kGreatWaveEdge{.damage = 190, .warhead = Warhead::Sound, .air = true, .stunTicks = secs(3)};
constexpr Weapon kCrush{.damage = 90, .warhead = Warhead::Blast};
constexpr int kSeats = 8;

int layerOf(const UnitDef& d) { return d.traits & Climbs ? 3 : d.move == Move::Hover ? 1 : d.move == Move::Walker ? 2 : 0; }

} // namespace

World::World(uint64_t seed, const Faction (&factions)[kPlayers], Seabed seabed) : rng(seed * 7919 + 17)
{
	map.generate(seed, seabed);
	visible.assign(map.cells.size(), 0);
	tally.resize(allUnits().size());
	for (int p = 0; p < kPlayers; ++p)
	{
		players[p].faction = factions[p];
		if (factions[p] == Faction::Count)
		{
			players[p].faction = Faction::Meridian;
			players[p].alive = false;
			continue;
		}
		players[p].credits = 7000;
		const int sx = map.starts[p].x.floor();
		const int sy = map.starts[p].y.floor();
		place(p, Role::Headquarters, sx - 2, sy - 2, true);
		int scouts = 0;
		for (const UnitDef& d : allUnits())
		{
			if (d.faction != factions[p]) continue;
			if (d.traits & Harvests) spawn(p, d, cellCentre(sx + 4, sy));
			else if (d.kind == UnitClass::Infantry && scouts++ == 0)
				for (int i = 0; i < 4; ++i) spawn(p, d, cellCentre(sx - 2 + i, sy + 4));
		}
	}
	updateVision();
}

// ---------------------------------------------------------------- looking things up

Unit* World::unit(Id id)
{
	auto it = std::lower_bound(units.begin(), units.end(), id, [](const Unit& u, Id v) { return u.id < v; });
	return id != 0 && it != units.end() && it->id == id && it->health > 0 ? &*it : nullptr;
}

Structure* World::structure(Id id)
{
	auto it = std::lower_bound(structures.begin(), structures.end(), id, [](const Structure& s, Id v) { return s.id < v; });
	return id != 0 && it != structures.end() && it->id == id && it->health > 0 ? &*it : nullptr;
}

int World::count(int player, Role role, bool finishedOnly) const
{
	int n = 0;
	for (const Structure& s : structures) n += s.owner == player && s.role == role && (!finishedOnly || s.done());
	return n;
}

bool World::sees(int player, Vec at) const
{
	const int x = at.x.floor();
	const int y = at.y.floor();
	return Map::inside(x, y) && (visible[static_cast<size_t>(y) * N + x] >> player & 1) != 0;
}

bool World::isHidden(const Unit& u) const { return (u.hidden > 0 || players[u.owner].vanish > 0) && u.loud == 0; }

bool World::spots(int player, const Unit& u) const
{
	if (u.aboard != 0 || u.under > 0) return false;
	if (u.owner == player) return true;
	const size_t cell = static_cast<size_t>(u.pos.y.floor()) * N + u.pos.x.floor();
	return (visible[cell] >> (isHidden(u) ? player + 4 : player) & 1) != 0;
}

Power World::powerOf(int player) const
{
	const Player& p = players[player];
	return p.path >= 0 && p.steps >= 3 ? allPaths()[p.path].steps[2].power : Power::None;
}

int World::passengers(Id carrier) const
{
	return static_cast<int>(std::count_if(units.begin(), units.end(), [&](const Unit& u) { return u.aboard == carrier; }));
}

bool World::inZone(ZoneKind kind, int owner, Vec at) const
{
	return std::any_of(zones.begin(), zones.end(), [&](const Zone& z) { return z.kind == kind && z.owner == owner && within(z.at, at, z.radius); });
}

bool World::rooted(int player, Vec at) const
{
	if (players[player].faction != Faction::Orchard) return false;
	return inZone(ZoneKind::Root, player, at) || std::any_of(structures.begin(), structures.end(), [&](const Structure& s) { return s.owner == player && within(s.centre(), at, Fix(8)); });
}

int World::structureCost(int player, Role role) const { return structureDef(role).cost * factionDef(players[player].faction).structureCost / 100; }
int World::unitCost(int player, const UnitDef& def) const { return plus(def.cost, players[player].bonusFor(Stat::Cost, whoIs(def))); }
int World::maxHealth(const Unit& u) const { return plus(u.def->health, players[u.owner].bonusFor(Stat::Health, whoIs(*u.def))); }
int World::maxHealth(const Structure& s) const
{
	const Player& p = players[s.owner];
	return plus(structureDef(s.role).health * factionDef(p.faction).structureHealth / 100, p.bonusFor(Stat::Health, Who::Structures));
}
Fix World::rangeOf(const Unit& u) const { return u.def->weapon.range * Fix::ratio(100 + players[u.owner].bonusFor(Stat::Range, whoIs(*u.def)), 100); }

bool World::canTrain(int player, const UnitDef& def) const
{
	if (def.faction != players[player].faction) return false;
	const Role from = def.kind == UnitClass::Infantry ? Role::Barracks : def.kind == UnitClass::Vehicle ? Role::Factory : Role::Airfield;
	return count(player, from, true) > 0 && (def.tier < 2 || count(player, Role::Station, true) > 0) && (def.tier < 3 || count(player, Role::Citadel, true) > 0);
}

Spot World::spotFor(int player, Role role, int x, int y) const
{
	const StructureDef& def = structureDef(role);
	if (def.needs != role && count(player, def.needs, true) == 0) return Spot::NoMaker;
	for (int cy = y - 1; cy <= y + def.size; ++cy)
	{
		for (int cx = x - 1; cx <= x + def.size; ++cx)
		{
			if (!Map::inside(cx, cy)) return Spot::Edge;
			const Cell& c = map.at(cx, cy);
			if (c.structure != 0) return Spot::Crowded; // Leaves a lane between buildings.
			const bool edge = cx < x || cy < y || cx == x + def.size || cy == y + def.size;
			if (edge) continue;
			if (c.cliff) return Spot::Cliff;
			if (c.halciteMax > 0) return Spot::Field;
			if (c.height < kHighWater) return Spot::Floods;
		}
	}
	for (const Unit& u : units)
		if (u.def->move != Move::Air && u.pos.x >= Fix(x) && u.pos.y >= Fix(y) && u.pos.x < Fix(x + def.size) && u.pos.y < Fix(y + def.size)) return Spot::Blocked;
	const Vec centre{Fix(x) + Fix::ratio(def.size, 2), Fix(y) + Fix::ratio(def.size, 2)};
	const bool near = std::any_of(structures.begin(), structures.end(), [&](const Structure& s) { return s.owner == player && within(s.centre(), centre, Fix(9)); });
	return near ? Spot::Good : Spot::Far;
}

int World::winner() const
{
	int last = -1;
	for (int p = 0; p < kPlayers; ++p)
	{
		if (!players[p].alive) continue;
		if (last >= 0) return -1;
		last = p;
	}
	return last;
}

uint64_t World::hash() const
{
	uint64_t h = 1469598103934665603ull;
	const auto mix = [&](uint64_t v) { h = (h ^ v) * 1099511628211ull; };
	mix(tick);
	mix(rng.state);
	for (const Player& p : players) mix(static_cast<uint64_t>(p.credits) << 8 | p.steps);
	for (const Unit& u : units)
	{
		mix(u.id);
		mix(static_cast<uint32_t>(u.pos.x.raw));
		mix(static_cast<uint32_t>(u.pos.y.raw));
		mix(static_cast<uint32_t>(u.health) ^ static_cast<uint64_t>(u.facing) << 32);
	}
	for (const Structure& s : structures) mix(static_cast<uint64_t>(s.id) << 32 | static_cast<uint32_t>(s.health));
	return h;
}

// ---------------------------------------------------------------- commands and production

Id World::spawn(int player, const UnitDef& def, Vec at)
{
	Unit u;
	u.id = nextId++;
	u.def = &def;
	u.owner = static_cast<uint8_t>(player);
	u.pos = u.last = u.goal = at;
	u.health = maxHealth(u);
	if (def.traits & Harvests) u.order = Order::Harvest;
	units.push_back(u);
	++tally[&def - allUnits().data()].built;
	events.push_back({.kind = EventKind::Trained, .owner = u.owner, .source = u.id, .at = at, .what = static_cast<int>(&def - allUnits().data())});
	return u.id;
}

void World::setCells(const Structure& s, uint16_t value)
{
	for (int y = s.y; y < s.y + s.size(); ++y)
		for (int x = s.x; x < s.x + s.size(); ++x) map.at(x, y).structure = value;
	++version;
}

Id World::place(int player, Role role, int x, int y, bool finished)
{
	Structure s;
	s.id = nextId++;
	s.role = role;
	s.owner = static_cast<uint8_t>(player);
	s.x = x;
	s.y = y;
	s.left = finished ? 0 : structureDef(role).buildTicks * 100;
	s.health = finished ? maxHealth(s) : maxHealth(s) / 10;
	structures.push_back(s);
	setCells(s, static_cast<uint16_t>(s.id));
	events.push_back({.kind = finished ? EventKind::Finished : EventKind::Placed, .owner = s.owner, .source = s.id, .at = s.centre(), .what = static_cast<int>(role)});
	return s.id;
}

void World::refreshBonuses(Player& p)
{
	std::fill(&p.bonus[0][0], &p.bonus[0][0] + 11 * 6, 0);
	if (p.path < 0) return;
	for (int i = 0; i < p.steps; ++i)
	{
		for (const Modifier& m : allPaths()[p.path].steps[i].effects)
		{
			if (m.percent == 0) continue;
			int* row = p.bonus[static_cast<int>(m.stat)];
			for (int who = 1; who < 6; ++who)
				if (m.who == Who::All || static_cast<int>(m.who) == who || (m.who == Who::Vehicles && who == static_cast<int>(Who::Harvesters))) row[who] += m.percent;
		}
	}
}

/** Orders can come from another computer or an old file, so nothing about them is taken for granted. */
static bool sensible(const Command& c)
{
	if (c.player >= kPlayers || c.kind > CommandKind::Resign || c.order > Order::Board) return false;
	switch (c.kind)
	{
	case CommandKind::Build: return c.what >= 0 && c.what < static_cast<int>(Role::Count);
	case CommandKind::Train: return c.what >= 0 && c.what < static_cast<int>(allUnits().size());
	case CommandKind::Cancel: return c.what >= 0 && c.what < static_cast<int>(std::size(Player{}.queues));
	case CommandKind::Path: return c.what >= 0 && c.what < static_cast<int>(allPaths().size());
	default: return true;
	}
}

void World::apply(const Command& c)
{
	if (!sensible(c)) return;
	Player& p = players[c.player];
	if (!p.alive) return;
	switch (c.kind)
	{
	case CommandKind::Give:
		for (const Id id : c.units)
		{
			Unit* u = unit(id);
			if (u == nullptr || u->owner != c.player || u->aboard != 0 || u->under > 0) continue;
			u->order = c.order == Order::Harvest && !(u->def->traits & Harvests) ? Order::Idle : c.order;
			u->goal = {clamp(c.at.x, 0, Fix(N) - tenths(1)), clamp(c.at.y, 0, Fix(N) - tenths(1))};
			u->target = c.target;
			u->stuck = 0;
		}
		break;
	case CommandKind::Build:
	{
		const Role role = static_cast<Role>(c.what);
		const bool busy = std::any_of(structures.begin(), structures.end(), [&](const Structure& s) { return s.owner == c.player && !s.done(); });
		const int x = c.at.x.floor();
		const int y = c.at.y.floor();
		if (busy || role == Role::Headquarters || p.credits < structureCost(c.player, role) || !canPlace(c.player, role, x, y)) break;
		p.credits -= structureCost(c.player, role);
		place(c.player, role, x, y, false);
		break;
	}
	case CommandKind::Train:
	{
		const UnitDef& def = allUnits()[c.what];
		Queue& q = p.queues[static_cast<int>(def.kind)];
		if (canTrain(c.player, def) && q.items.size() < 12) q.items.push_back(static_cast<uint16_t>(c.what));
		break;
	}
	case CommandKind::Cancel:
	{
		Queue& q = p.queues[c.what];
		if (q.items.empty()) break;
		if (q.items.size() == 1)
		{
			if (q.paid) p.credits += unitCost(c.player, allUnits()[q.items[0]]);
			q.paid = false;
			q.progress = 0;
		}
		q.items.pop_back();
		break;
	}
	case CommandKind::Path:
	{
		if (p.research > 0 || p.steps >= 3 || count(c.player, Role::Station, true) == 0) break;
		if (p.steps == 2 && count(c.player, Role::Citadel, true) == 0) break;
		const int path = p.path < 0 ? c.what : p.path;
		if (allPaths()[path].faction != p.faction || p.credits < allPaths()[path].steps[p.steps].cost) break;
		p.credits -= allPaths()[path].steps[p.steps].cost;
		p.path = path;
		p.research = secs(40);
		break;
	}
	case CommandKind::Sell:
		if (Structure* s = structure(c.target); s != nullptr && s->owner == c.player && s->health > 0 && s->role != Role::Headquarters)
		{
			p.credits += structureCost(c.player, s->role) / 2;
			s->health = 0;
		}
		break;
	case CommandKind::Power: cast(c.player, c.at); break;
	case CommandKind::Unload:
		if (Unit* u = unit(c.target); u != nullptr && u->owner == c.player && u->under == 0) unload(*u);
		break;
	case CommandKind::Rally:
		if (Structure* s = structure(c.target); s != nullptr && s->owner == c.player)
		{
			s->rallies = Map::inside(c.at.x.floor(), c.at.y.floor());
			s->rally = c.at;
		}
		break;
	case CommandKind::Repair:
		if (Structure* s = structure(c.target); s != nullptr && s->owner == c.player && s->done()) s->mending = !s->mending;
		break;
	case CommandKind::Resign:
		for (Structure& s : structures)
			if (s.owner == c.player) s.health = 0;
		break;
	}
}

void World::produce()
{
	for (Player& p : players) p.charge = p.load = 0;
	for (const Structure& s : structures)
	{
		if (!s.done()) continue;
		const int charge = structureDef(s.role).charge;
		(charge > 0 ? players[s.owner].charge : players[s.owner].load) += charge > 0 ? charge : -charge;
	}
	for (int i = 0; i < kPlayers; ++i)
	{
		Player& p = players[i];
		if (!p.alive) continue;
		if (!factionDef(p.faction).usesCharge) p.load = 0;
		for (int* timer : {&p.dash, &p.heartwood, &p.vanish}) *timer = std::max(0, *timer - 1);
		if (p.powerWait > 0 && --p.powerWait == 0) events.push_back({.kind = EventKind::PowerReady, .owner = static_cast<uint8_t>(i), .what = static_cast<int>(powerOf(i))});
		if (p.research > 0 && --p.research == 0)
		{
			++p.steps;
			refreshBonuses(p);
			events.push_back({.kind = EventKind::Upgraded, .owner = static_cast<uint8_t>(i), .what = p.steps});
			if (p.steps == 3) p.powerWait = secs(20);
		}
		for (int kind = 0; kind < 3; ++kind)
		{
			Queue& q = p.queues[kind];
			if (q.items.empty()) continue;
			const UnitDef& def = allUnits()[q.items[0]];
			const Role from = kind == 0 ? Role::Barracks : kind == 1 ? Role::Factory : Role::Airfield;
			const int makers = count(i, from, true);
			if (makers == 0) continue;
			if (!q.paid)
			{
				const int cost = unitCost(i, def);
				if (p.credits < cost) continue;
				p.credits -= cost;
				q.paid = true;
			}
			q.progress += p.efficiency() * (100 + 40 * (makers - 1)) / 100;
			if (q.progress < plus(def.buildTicks, p.bonusFor(Stat::BuildTime, whoIs(def))) * 100) continue;

			// Out of the newest building of its kind, onto the nearest open ground.
			const Structure* maker = nullptr;
			for (const Structure& s : structures)
				if (s.owner == i && s.role == from && s.done()) maker = &s;
			// Doors face the middle of the map, so no corner has a longer walk to the fight.
			for (int ring = 1; ring < 7 && q.paid; ++ring)
			{
				int64_t best = INT64_MAX;
				Vec door;
				for (int y = maker->y - ring; y < maker->y + maker->size() + ring; ++y)
				{
					for (int x = maker->x - ring; x < maker->x + maker->size() + ring; ++x)
					{
						const Vec c = cellCentre(x, y);
						const int64_t d = lengthSquared(c - Vec{Fix(N / 2), Fix(N / 2)});
						if (d >= best || map.speedPercent(x, y, def.move, false, water) == 0) continue;
						best = d;
						door = c;
					}
				}
				if (best == INT64_MAX) continue;
				spawn(i, def, door);
				if (maker->rallies && !(def.traits & Harvests))
				{
					units.back().order = Order::AttackMove;
					units.back().goal = maker->rally;
				}
				q.paid = false;
			}
			if (q.paid) continue;
			q.progress = 0;
			q.items.erase(q.items.begin());
		}
	}
}

// ---------------------------------------------------------------- sight and neighbours

void World::updateVision()
{
	std::fill(visible.begin(), visible.end(), static_cast<uint8_t>(0));
	const auto reveal = [&](Vec at, int sight, int bit) {
		const int cx = at.x.floor();
		const int cy = at.y.floor();
		for (int y = std::max(0, cy - sight); y <= std::min(N - 1, cy + sight); ++y)
			for (int x = std::max(0, cx - sight); x <= std::min(N - 1, cx + sight); ++x)
				if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= sight * sight) visible[static_cast<size_t>(y) * N + x] |= static_cast<uint8_t>(1 << bit);
	};
	for (const Unit& u : units)
	{
		if (u.aboard != 0 || u.under > 0) continue;
		const bool listening = u.can(Listens) && u.settled > secs(2);
		reveal(u.pos, plus(u.def->sight, players[u.owner].bonusFor(Stat::Sight, whoIs(*u.def))) + (listening ? 5 : 0), u.owner);
		reveal(u.pos, listening ? 9 : 3, u.owner + 4);
	}
	for (const Structure& s : structures)
	{
		reveal(s.centre(), structureDef(s.role).sight, s.owner);
		reveal(s.centre(), 5, s.owner + 4);
	}
}

void World::sortIntoBuckets()
{
	const auto bucket = [](const Unit& u) { return u.pos.y.floor() / kBucket * kBuckets + u.pos.x.floor() / kBucket; };
	bucketStart.assign(kBuckets * kBuckets + 1, 0);
	bucketItems.resize(units.size());
	const auto outside = [](const Unit& u) { return u.aboard == 0 && u.under == 0; };
	for (const Unit& u : units)
		if (outside(u)) ++bucketStart[bucket(u) + 1];
	for (size_t i = 1; i < bucketStart.size(); ++i) bucketStart[i] = static_cast<uint16_t>(bucketStart[i] + bucketStart[i - 1]);
	std::vector<uint16_t> next(bucketStart.begin(), bucketStart.end() - 1);
	for (size_t i = 0; i < units.size(); ++i)
		if (outside(units[i])) bucketItems[next[bucket(units[i])]++] = static_cast<uint16_t>(i);
}

template <typename F> void World::nearby(Vec at, Fix reach, F&& visit) const
{
	const int x0 = std::max(0, (at.x - reach).floor() / kBucket);
	const int y0 = std::max(0, (at.y - reach).floor() / kBucket);
	const int x1 = std::min(kBuckets - 1, std::max(0, (at.x + reach).floor()) / kBucket);
	const int y1 = std::min(kBuckets - 1, std::max(0, (at.y + reach).floor()) / kBucket);
	for (int y = y0; y <= y1; ++y)
		for (int x = x0; x <= x1; ++x)
			for (int i = bucketStart[y * kBuckets + x]; i < bucketStart[y * kBuckets + x + 1]; ++i) visit(bucketItems[i]);
}

World::Aim World::aimAt(Id id, int viewer) const
{
	if (const Unit* u = unit(id)) return {spots(viewer, *u), u->pos, u->def->radius};
	if (const Structure* s = structure(id)) return {true, s->centre(), Fix::ratio(s->size(), 2)};
	return {};
}

Id World::acquire(Vec pos, int owner, const Weapon& weapon, Fix reach) const
{
	Id best = 0;
	int64_t bestDistance = squared(reach + Fix(1));
	nearby(pos, reach + Fix(1), [&](int i) {
		const Unit& u = units[i];
		if (u.owner == owner || u.health <= 0 || !(u.def->move == Move::Air ? weapon.air : weapon.ground)) return;
		const int64_t d = lengthSquared(u.pos - pos);
		if (d >= bestDistance || d < squared(weapon.minRange) || !within(u.pos, pos, reach + u.def->radius) || !spots(owner, u)) return;
		best = u.id;
		bestDistance = d;
	});
	if (best != 0 || !weapon.ground) return best;
	// Nothing moving to shoot at: guns first, then whatever building is closest.
	bool bestArmed = false;
	bestDistance = INT64_MAX;
	for (const Structure& s : structures)
	{
		if (s.owner == owner || s.health <= 0) continue;
		const Vec centre = s.centre();
		const int64_t d = lengthSquared(centre - pos);
		if (!within(centre, pos, reach + Fix::ratio(s.size(), 2)) || d < squared(weapon.minRange)) continue;
		const bool armed = structureDef(s.role).weapon.damage > 0;
		if (bestArmed && !armed) continue;
		if (d >= bestDistance && armed == bestArmed) continue;
		best = s.id;
		bestArmed = armed;
		bestDistance = d;
	}
	return best;
}

// ---------------------------------------------------------------- movement

/** The cost from every cell to one goal, shared by everything going there. */
const World::Flow& World::flowTo(int x, int y, const UnitDef& def)
{
	const int cell = y * N + x;
	const int layer = layerOf(def);
	Flow* slot = nullptr;
	for (Flow& f : flows)
	{
		if (f.cell == cell && f.layer == layer && f.version == version)
		{
			f.used = tick;
			return f;
		}
		if (slot == nullptr || f.used < slot->used) slot = &f;
	}
	if (flows.size() < 96) slot = &flows.emplace_back();
	slot->cell = cell;
	slot->layer = layer;
	slot->version = version;
	slot->used = tick;
	slot->cost.assign(static_cast<size_t>(N) * N, kFar);

	const bool climbs = (def.traits & Climbs) != 0;
	constexpr int kRing = 256;
	std::vector<int> ring[kRing];
	size_t waiting = 0;
	const auto push = [&](int c, int cost) {
		slot->cost[c] = static_cast<uint16_t>(cost);
		ring[cost % kRing].push_back(c);
		++waiting;
	};
	if (const Structure* s = structure(map.at(x, y).structure))
	{
		for (int cy = s->y; cy < s->y + s->size(); ++cy)
			for (int cx = s->x; cx < s->x + s->size(); ++cx) push(cy * N + cx, 0);
	}
	else push(cell, 0);

	const Fix plan = planHigh ? kHighWater : kLowWater;
	for (int cost = 0; waiting > 0 && cost < 60000; ++cost)
	{
		std::vector<int>& now = ring[cost % kRing];
		for (size_t i = 0; i < now.size(); ++i)
		{
			const int c = now[i];
			--waiting;
			if (slot->cost[c] != cost) continue;
			const int cx = c % N;
			const int cy = c / N;
			for (int k = 0; k < 8; ++k)
			{
				const int nx = cx + kSteps[k].first;
				const int ny = cy + kSteps[k].second;
				if (map.speedPercent(nx, ny, def.move, climbs, kLowWater) == 0) continue;
				if (k >= 4 && (map.speedPercent(nx, cy, def.move, climbs, kLowWater) == 0 || map.speedPercent(cx, ny, def.move, climbs, kLowWater) == 0)) continue;
				// Water that will be too deep is a last resort, not a wall, so nothing forgets the way out.
				const int speed = map.speedPercent(nx, ny, def.move, climbs, plan);
				const int next = cost + (k < 4 ? 10 : 14) * (speed == 0 ? 12 : 100) / (speed == 0 ? 1 : speed);
				if (next < slot->cost[ny * N + nx]) push(ny * N + nx, next);
			}
		}
		now.clear();
	}
	return *slot;
}

bool World::clearLine(Vec a, Vec b, const UnitDef& def) const
{
	const Vec d = b - a;
	const int samples = std::max(1, (length(d) * Fix(2)).floor() + 1);
	const Fix plan = planHigh ? kHighWater : kLowWater;
	for (int i = 1; i <= samples; ++i)
	{
		const Vec p = a + d * Fix::ratio(i, samples);
		if (map.speedPercent(p.x.floor(), p.y.floor(), def.move, (def.traits & Climbs) != 0, plan) == 0) return false;
	}
	return true;
}

void World::travel(Unit& u, Vec goal)
{
	const UnitDef& def = *u.def;
	if ((tick + u.id) % 4 == 0 || u.settled > 0)
	{
		Vec toward = goal;
		if (def.move != Move::Air && !(within(u.pos, goal, Fix(8)) && clearLine(u.pos, goal, def)))
		{
			const Flow& flow = flowTo(goal.x.floor(), goal.y.floor(), def);
			int x = u.pos.x.floor();
			int y = u.pos.y.floor();
			toward = u.pos;
			for (int ahead = 0; ahead < 4; ++ahead)
			{
				int bx = x;
				int by = y;
				int best = flow.cost[y * N + x];
				for (int k = 0; k < 8; ++k)
				{
					const int nx = x + kSteps[k].first;
					const int ny = y + kSteps[k].second;
					if (!Map::inside(nx, ny) || flow.cost[ny * N + nx] >= best) continue;
					if (k >= 4 && (flow.cost[y * N + nx] == kFar || flow.cost[ny * N + x] == kFar)) continue;
					best = flow.cost[ny * N + nx];
					bx = nx;
					by = ny;
				}
				if (bx == x && by == y) break;
				const Vec next = cellCentre(bx, by);
				if (ahead > 0 && !clearLine(u.pos, next, def)) break;
				x = bx;
				y = by;
				toward = next;
			}
		}
		u.lost = toward == u.pos;
		if (!u.lost) u.want = angleOf(toward - u.pos);
	}
	u.settled = 0;
	if (u.lost)
	{
		// There's no way there, so it stays where it is.
		if (u.order == Order::Move || u.order == Order::AttackMove) u.goal = u.pos;
		return;
	}

	const int turn = def.turn * 65536 / 360 / kTicksPerSecond;
	const int off = angleDelta(u.facing, u.want);
	u.facing = static_cast<Angle>(u.facing + std::clamp(off, -turn, turn));
	if (std::abs(off) > degrees(70)) return;

	const bool climbs = (def.traits & Climbs) != 0;
	const int ground = map.speedPercent(u.pos.x.floor(), u.pos.y.floor(), def.move, climbs, water);
	int percent = ground * (100 + players[u.owner].bonusFor(Stat::Speed, whoIs(def))) / 100;
	if (players[u.owner].dash > 0) percent = percent * 165 / 100;
	else if (u.slow > 0) percent = percent * 55 / 100;
	const Vec step = heading(u.facing) * (def.speed * Fix::ratio(percent, 100 * kTicksPerSecond));
	const auto open = [&](Vec p) { return map.speedPercent(p.x.floor(), p.y.floor(), def.move, climbs, water) > 0; };
	const Vec ahead = u.pos + step;
	if (open(ahead)) u.pos = ahead;
	else if (open({ahead.x, u.pos.y})) u.pos.x = ahead.x;
	else if (open({u.pos.x, ahead.y})) u.pos.y = ahead.y;
}

/** Pushes overlapping units apart. */
void World::spread()
{
	for (size_t i = 0; i < units.size(); ++i)
	{
		Unit& u = units[i];
		if (u.aboard != 0 || u.under > 0) continue;
		const bool flies = u.def->move == Move::Air;
		Vec push;
		nearby(u.pos, u.def->radius * Fix::ratio(5, 4) + tenths(18), [&](int j) {
			const Unit& o = units[j];
			if (static_cast<size_t>(j) == i || (o.def->move == Move::Air) != flies) return;
			// Vehicles are longer than they are wide, so they get a quarter more room.
			const bool small = u.def->kind == UnitClass::Infantry && o.def->kind == UnitClass::Infantry;
			const Fix gap = (u.def->radius + o.def->radius) * (small ? Fix(1) : Fix::ratio(5, 4));
			const Vec apart = u.pos - o.pos;
			if (lengthSquared(apart) >= squared(gap)) return;
			const Fix d = length(apart);
			const Vec way = d.raw < 64 ? heading(static_cast<Angle>(u.id * 9973)) : Vec{apart.x / d, apart.y / d};
			push = push + way * ((gap - d) * Fix::ratio(3, 10));
		});
		// Strong enough to hold back units that walk into a crowd, but never a jump.
		const Fix far = length(push);
		if (far > tenths(3)) push = push * (tenths(3) / far);
		const Vec to = u.pos + push;
		if (map.speedPercent(to.x.floor(), to.y.floor(), u.def->move, (u.def->traits & Climbs) != 0, water) > 0 && Map::inside(to.x.floor(), to.y.floor())) u.pos = to;
	}
}

// ---------------------------------------------------------------- units and structures

void World::updateHarvester(Unit& u)
{
	if (u.cargo < u.def->load)
	{
		// Leave the flats before the water comes, even with room to spare.
		Cell& here = map.at(u.pos.x.floor(), u.pos.y.floor());
		const bool safe = map.speedPercent(u.pos.x.floor(), u.pos.y.floor(), u.def->move, false, planHigh ? kHighWater : kLowWater) > 0;
		if (here.halcite > 0 && safe)
		{
			const int take = std::min({u.def->load / 100, u.def->load - u.cargo, static_cast<int>(here.halcite)});
			here.halcite = static_cast<int16_t>(here.halcite - take);
			u.cargo += take;
			++u.settled;
			return;
		}
		const int gx = u.goal.x.floor();
		const int gy = u.goal.y.floor();
		const Fix plan = planHigh ? kHighWater : kLowWater;
		Vec home = u.pos;
		bool based = false;
		for (const Structure& s : structures)
		{
			if (s.owner != u.owner || s.role != Role::Refinery) continue;
			home = s.centre();
			based = true;
		}
		// Dry crystal is no use to tracks if the way there floods. Wet ground costs a path so much that a short one stays dry.
		// Crystal with cliffs all round is no use to anybody.
		constexpr int kDryTrip = 450;
		const Flow* way = based ? &flowTo(home.x.floor(), home.y.floor(), *u.def) : nullptr;
		const int longest = planHigh && u.def->move == Move::Track ? kDryTrip : kFar;
		const auto reached = [&](int x, int y) { return way == nullptr || way->cost[y * N + x] < longest; };
		const bool good = map.at(gx, gy).halcite > 0 && map.speedPercent(gx, gy, u.def->move, false, plan) > 0 && reached(gx, gy);
		if (!good && (tick + u.id) % 10 == 0)
		{
			// The closest crystal, counting the way home as well.
			int64_t best = INT64_MAX;
			for (int y = 0; y < N; ++y)
			{
				for (int x = 0; x < N; ++x)
				{
					if (map.at(x, y).halcite < 20 || map.speedPercent(x, y, u.def->move, false, plan) == 0 || !reached(x, y)) continue;
					const Vec c = cellCentre(x, y);
					const int64_t d = lengthSquared(c - u.pos) + lengthSquared(c - home);
					if (d >= best) continue;
					best = d;
					u.goal = c;
				}
			}
		}
		if (good)
		{
			travel(u, u.goal);
			return;
		}
	}
	const Structure* closest = nullptr;
	for (const Structure& s : structures)
		if (s.owner == u.owner && s.role == Role::Refinery && s.done() && (closest == nullptr || lengthSquared(s.centre() - u.pos) < lengthSquared(closest->centre() - u.pos))) closest = &s;
	if (closest == nullptr) return;
	if (u.cargo == 0 && within(u.pos, closest->centre(), Fix(6))) return; // Nothing to fetch: wait clear of the dock.
	// Others push at a busy dock, which mustn't start the unloading over.
	if (!within(u.pos, closest->centre(), Fix(u.settled > 0 ? 4 : 3)))
	{
		travel(u, closest->centre());
		return;
	}
	if (++u.settled < 24) return;
	players[u.owner].credits += u.cargo;
	players[u.owner].mined += u.cargo;
	u.cargo = 0;
	u.settled = 0;
}

void World::updateUnit(Unit& u)
{
	for (int* timer : {&u.cooldown, &u.slow, &u.stun, &u.burn, &u.marked, &u.shielded, &u.hidden, &u.silenced, &u.loud, &u.guard}) *timer = std::max(0, *timer - 1);
	if (u.aboard != 0)
	{
		if (const Unit* ride = unit(u.aboard)) u.pos = u.last = u.goal = ride->pos;
		return;
	}
	if (u.under > 0)
	{
		if (--u.under == 0)
		{
			u.pos = u.last = u.goal;
			u.order = Order::Idle;
		}
		return;
	}
	if (u.stun > 0) return;
	if (u.order == Order::Board)
	{
		const Unit* ride = unit(u.target);
		if (ride == nullptr || ride->owner != u.owner || !(ride->def->traits & Carries) || u.def->kind != UnitClass::Infantry || passengers(ride->id) >= kSeats) u.order = Order::Idle;
		else if (ride->under == 0 && within(u.pos, ride->pos, ride->def->radius + Fix(1)))
		{
			u.aboard = ride->id;
			u.order = Order::Idle;
			u.target = 0;
		}
		else travel(u, ride->pos);
		return;
	}
	if ((u.def->traits & Tunnels) && u.order == Order::Move && !within(u.pos, u.goal, Fix(10)) && rooted(u.owner, u.pos) && rooted(u.owner, u.goal)
		&& map.speedPercent(u.goal.x.floor(), u.goal.y.floor(), u.def->move, false, water) > 0)
	{
		u.under = secs(1) + (length(u.goal - u.pos) * Fix(kTicksPerSecond) / (u.def->speed * Fix(3))).floor();
		return;
	}
	if (u.order == Order::Harvest)
	{
		updateHarvester(u);
		return;
	}

	const Weapon& w = u.def->weapon;
	bool hold = false;
	Aim aim;
	if (w.damage > 0)
	{
		Fix range = rangeOf(u);
		// Nobody shoots far from inside a cloud.
		if (std::any_of(zones.begin(), zones.end(), [&](const Zone& z) { return z.kind == ZoneKind::Cloud && z.owner != u.owner && within(z.at, u.pos, z.radius); })) range = fmin(range, Fix(3));
		if (u.order != Order::Attack && (tick + u.id) % 8 == 0) u.target = acquire(u.pos, u.owner, w, range + (u.order == Order::AttackMove ? Fix(2) : Fix(0)));
		aim = aimAt(u.target, u.owner);
		if (!aim.found)
		{
			u.target = 0;
			if (u.order == Order::Attack) u.order = Order::Idle;
		}
		else if (within(u.pos, aim.pos, range + aim.radius) && !within(u.pos, aim.pos, w.minRange))
		{
			hold = u.order != Order::Move;
			u.aim = angleOf(aim.pos - u.pos);
			const bool ready = !(u.def->traits & SetsUp) || u.settled >= secs(1);
			if (u.cooldown == 0 && ready)
			{
				const Player& p = players[u.owner];
				int percent = 100 + p.bonusFor(Stat::Damage, whoIs(*u.def)) + u.rank() * 12;
				if (u.can(Chorus))
				{
					int voices = 0;
					nearby(u.pos, Fix(4), [&](int i) { voices += units[i].owner == u.owner && units[i].def == u.def; });
					if (voices >= 3) percent += 20;
				}
				u.cooldown = plus(w.cooldown, p.bonusFor(Stat::Cooldown, whoIs(*u.def)));
				const int flight = w.shellSpeed == 0 ? 1 : 1 + (length(aim.pos - u.pos) * Fix(kTicksPerSecond) / Fix(w.shellSpeed)).floor();
				u.loud = secs(2);
				fire({tick + flight, u.id, u.target, u.pos, aim.pos, &w, percent, u.owner});
			}
		}
	}

	if (u.order == Order::Idle || hold)
	{
		++u.settled;
		u.stuck = 0;
		return;
	}
	u.stuck = within(u.pos, u.last, u.def->speed * Fix::ratio(1, 4 * kTicksPerSecond)) ? u.stuck + 1 : std::max(0, u.stuck - 2);
	u.last = u.pos;
	if (u.order != Order::Attack && (within(u.pos, u.goal, tenths(7)) || (u.stuck > 24 && within(u.pos, u.goal, Fix(6)))))
	{
		u.order = Order::Idle;
		return;
	}
	const bool chase = aim.found && u.order != Order::Move && (u.order == Order::Attack || clearLine(u.pos, aim.pos, *u.def));
	travel(u, chase ? aim.pos : u.goal);
}

void World::updateStructure(Structure& s)
{
	if (!s.done())
	{
		if (s.health <= 0) return; // Sold, given up or shot down: more work can't bring it back.
		const int work = players[s.owner].efficiency() * 100 / (100 + players[s.owner].bonusFor(Stat::BuildTime, Who::Structures));
		const int full = structureDef(s.role).buildTicks * 100;
		const int max = maxHealth(s);
		// Health rises with the work, so a half-built wall is half as strong.
		s.health += static_cast<int>(static_cast<int64_t>(max) * 9 / 10 * (full - std::max(0, s.left - work)) / full - static_cast<int64_t>(max) * 9 / 10 * (full - s.left) / full);
		s.left -= work;
		if (s.done()) events.push_back({.kind = EventKind::Finished, .owner = s.owner, .source = s.id, .at = s.centre(), .what = static_cast<int>(s.role)});
		return;
	}
	const Weapon& w = structureDef(s.role).weapon;
	const Player& p = players[s.owner];
	if (w.damage == 0 || p.efficiency() < 100) return;
	s.cooldown = std::max(0, s.cooldown - 1);
	const Fix range = w.range * Fix::ratio(100 + p.bonusFor(Stat::Range, Who::Structures), 100);
	if ((tick + s.id) % 6 == 0) s.target = acquire(s.centre(), s.owner, w, range);
	const Aim aim = aimAt(s.target, s.owner);
	if (!aim.found || !within(s.centre(), aim.pos, range + aim.radius)) return;
	s.aim = angleOf(aim.pos - s.centre());
	if (s.cooldown > 0) return;
	s.cooldown = w.cooldown;
	const int flight = 1 + (length(aim.pos - s.centre()) * Fix(kTicksPerSecond) / Fix(w.shellSpeed)).floor();
	fire({tick + flight, s.id, s.target, s.centre(), aim.pos, &w, 100 + p.bonusFor(Stat::Damage, Who::Structures), s.owner});
}

/** Sends a shot on its way, unless something near the target can shoot it down. */
void World::fire(const Shot& shot)
{
	shots.push_back(shot);
	if (shot.weapon->shellSpeed > 0)
	{
		nearby(shot.at, Fix(5), [&](int i) {
			Unit& u = units[i];
			if (shots.back().blocked || u.owner == shot.owner || !u.can(Intercepts) || u.guard > 0 || u.health <= 0 || !within(u.pos, shot.at, Fix(5))) return;
			u.guard = secs(1) + 10;
			shots.back().blocked = true;
		});
	}
	events.push_back({EventKind::Fire, shot.owner, shot.source, shot.target, shot.from, shot.at, shot.weapon, shots.back().blocked, shot.due - tick});
}

// ---------------------------------------------------------------- damage

void World::hurt(Unit& u, int amount, const Shot& shot)
{
	if (u.health <= 0) return;
	int dealt = amount * versus(shot.weapon->warhead, u.def->armour) / 100;
	if (u.marked > 0) dealt = dealt * 120 / 100;
	if (u.shielded > 0) dealt = dealt * 85 / 100;
	if (inZone(ZoneKind::Seawall, u.owner, u.pos)) dealt = dealt * 25 / 100;
	dealt = std::max(1, dealt * (100 - u.rank() * 10) / 100);
	u.health -= dealt;
	const int effect = 100 + players[shot.owner].bonusFor(Stat::Effect, Who::Vehicles);
	u.slow = std::max(u.slow, shot.weapon->slowTicks * effect / 100);
	u.burn = std::max(u.burn, shot.weapon->burnTicks * effect / 100);
	u.stun = std::max(u.stun, shot.weapon->stunTicks * effect / 100);
	Unit* by = unit(shot.source);
	if (by != nullptr && by->can(Marks)) u.marked = secs(4);
	if (u.health > 0) return;
	players[shot.owner].destroyed += u.def->cost;
	if (by != nullptr)
	{
		by->destroyed += u.def->cost;
		tally[by->def - allUnits().data()].destroyed += u.def->cost;
	}
	if (u.def->kind == UnitClass::Vehicle) wrecks.push_back({u.pos, u.def->cost, tick + secs(60)});
}

void World::hurt(Structure& s, int amount, const Shot& shot)
{
	if (s.health <= 0 || players[s.owner].heartwood > 0) return;
	const int shelter = inZone(ZoneKind::Seawall, s.owner, s.centre()) ? 25 : 100;
	s.health -= std::max(1, amount * versus(shot.weapon->warhead, Armour::Structure) / 100 * shelter / 100);
	if (s.health > 0) return;
	players[shot.owner].destroyed += structureDef(s.role).cost;
	if (Unit* by = unit(shot.source))
	{
		by->destroyed += structureDef(s.role).cost;
		tally[by->def - allUnits().data()].destroyed += structureDef(s.role).cost;
	}
}

void World::land(const Shot& shot)
{
	const int amount = shot.weapon->damage * shot.percent / 100;
	Unit* direct = unit(shot.target);
	Structure* building = structure(shot.target);
	// Shells aimed at something fast can miss it.
	const Vec at = direct != nullptr && within(direct->pos, shot.at, tenths(15)) ? direct->pos : shot.at;
	events.push_back({shot.blocked ? EventKind::Block : EventKind::Hit, shot.owner, shot.source, shot.target, shot.from, at, shot.weapon});
	if (shot.blocked) return;
	if (const Unit* by = unit(shot.source); by != nullptr && by->can(Shrouds) && !inZone(ZoneKind::Cloud, shot.owner, at)) zones.push_back({ZoneKind::Cloud, shot.owner, at, at, tenths(28), tick, tick + secs(8)});
	if (building != nullptr) hurt(*building, amount, shot);
	if (shot.weapon->splash == Fix(0))
	{
		if (direct != nullptr && within(direct->pos, shot.at, tenths(15))) hurt(*direct, amount, shot);
		return;
	}
	const Fix splash = shot.weapon->splash * Fix::ratio(100 + players[shot.owner].bonusFor(Stat::Splash, Who::Vehicles), 100);
	nearby(at, splash + Fix(2), [&](int i) {
		Unit& u = units[i];
		if (u.owner == shot.owner || !(u.def->move == Move::Air ? shot.weapon->air : shot.weapon->ground)) return;
		if (within(u.pos, at, splash / Fix(2) + u.def->radius)) hurt(u, amount, shot);
		else if (within(u.pos, at, splash + u.def->radius)) hurt(u, amount / 2, shot);
	});
}

// ---------------------------------------------------------------- signature powers

void World::cast(int player, Vec at)
{
	Player& p = players[player];
	const Power power = powerOf(player);
	const int x = at.x.floor();
	const int y = at.y.floor();
	if (power == Power::None || p.powerWait > 0 || !Map::inside(x, y)) return;
	const auto add = [&](ZoneKind kind, Fix radius, int ticks, Vec to) { zones.push_back({kind, static_cast<uint8_t>(player), at, to, radius, tick, tick + ticks}); };
	const auto arrive = [&](const char* id, int number) {
		const UnitDef* def = nullptr;
		for (const UnitDef& d : allUnits())
			if (std::string_view(d.id) == id) def = &d;
		for (int ring = 0; ring < 6 && number > 0; ++ring)
			for (int cy = y - ring; cy <= y + ring && number > 0; ++cy)
				for (int cx = x - ring; cx <= x + ring && number > 0; ++cx)
				{
					if (std::max(std::abs(cx - x), std::abs(cy - y)) != ring || map.speedPercent(cx, cy, def->move, false, water) == 0) continue;
					spawn(player, *def, cellCentre(cx, cy));
					--number;
				}
	};
	switch (power)
	{
	case Power::None: return;
	case Power::Slipstream: p.dash = secs(12); break;
	case Power::Noon: add(ZoneKind::Noon, tenths(22), secs(10), at); break;
	case Power::Seawall: add(ZoneKind::Seawall, Fix(8), secs(22), at); break;
	case Power::AllHands:
		if (!sees(player, at)) return;
		arrive("shiftworker", 10);
		arrive("rivetgun", 3);
		break;
	case Power::Tapping:
	{
		const Vec away = at - map.starts[player];
		const Fix far = fmax(Fix(1), length(away));
		add(ZoneKind::Tapping, tenths(15), secs(14), at + Vec{away.x / far, away.y / far} * Fix(13));
		break;
	}
	case Power::ScrapTitan:
	{
		if (!sees(player, at)) return;
		const size_t before = units.size();
		arrive("old_mother", 1);
		if (units.size() == before) return;
		Unit& titan = units.back();
		int scrap = 0;
		for (Wreck& w : wrecks)
			if (within(w.pos, at, Fix(9))) scrap += std::exchange(w.worth, 0);
		titan.health = std::min(titan.health, titan.health * 55 / 100 + scrap / 2);
		break;
	}
	case Power::Overgrowth:
		if (!sees(player, at)) return;
		add(ZoneKind::Root, Fix(8), secs(60), at);
		break;
	case Power::Heartwood:
		p.heartwood = secs(16);
		for (Structure& s : structures)
			if (s.owner == player && s.done() && s.health > 0) s.health = std::min(maxHealth(s), s.health + maxHealth(s) / 4);
		break;
	case Power::RedBloom: add(ZoneKind::RedBloom, Fix(6), secs(12), at); break;
	case Power::StandingWave: add(ZoneKind::Wave, Fix(6), secs(3), at); break;
	case Power::Vanish: p.vanish = secs(20); break;
	case Power::DeepFrost:
		add(ZoneKind::Frost, Fix(10), secs(50), at);
		freeze(zones.back(), true);
		break;
	}
	p.powerWait = kPowerWait;
	events.push_back({.kind = EventKind::PowerUsed, .owner = static_cast<uint8_t>(player), .at = at, .what = static_cast<int>(power)});
}

void World::freeze(const Zone& z, bool solid)
{
	const int reach = z.radius.floor();
	for (int y = z.at.y.floor() - reach; y <= z.at.y.floor() + reach; ++y)
		for (int x = z.at.x.floor() - reach; x <= z.at.x.floor() + reach; ++x)
			if (Map::inside(x, y) && within(cellCentre(x, y), z.at, z.radius)) map.at(x, y).frozen = solid;
	++version;
}

/** Four times a second. */
void World::updateZones()
{
	for (size_t i = 0; i < zones.size(); ++i)
	{
		Zone z = zones[i];
		const auto strike = [&](const Weapon& w, auto&& covers) {
			const Shot shot{tick, 0, 0, z.at, z.at, &w, 100, z.owner};
			for (Unit& u : units)
				if (u.owner != z.owner && u.aboard == 0 && u.under == 0 && (u.def->move != Move::Air || w.air) && covers(u.pos, u.def->radius)) hurt(u, w.damage, shot);
		};
		const auto topple = [&](const Weapon& w, auto&& covers) {
			const Shot shot{tick, 0, 0, z.at, z.at, &w, 100, z.owner};
			for (Structure& s : structures)
				if (s.owner != z.owner && covers(s.centre(), Fix::ratio(s.size(), 2))) hurt(s, w.damage, shot);
		};
		const auto round = [&](Vec at, Fix size) { return within(at, z.at, z.radius + size); };
		switch (z.kind)
		{
		case ZoneKind::Noon:
		{
			// The light creeps towards whatever is closest.
			int64_t best = squared(Fix(12));
			Vec to = z.at;
			for (const Unit& u : units)
				if (u.owner != z.owner && u.aboard == 0 && lengthSquared(u.pos - z.at) < best)
				{
					best = lengthSquared(u.pos - z.at);
					to = u.pos;
				}
			for (const Structure& s : structures)
				if (s.owner != z.owner && lengthSquared(s.centre() - z.at) < best)
				{
					best = lengthSquared(s.centre() - z.at);
					to = s.centre();
				}
			const Fix far = length(to - z.at);
			if (far > tenths(3)) z.at = zones[i].at = z.at + Vec{(to - z.at).x / far, (to - z.at).y / far} * tenths(3);
			strike(kNoonRay, round);
			topple(kNoonRay, round);
			break;
		}
		case ZoneKind::Tapping:
		{
			const Vec run = z.to - z.at;
			const Fix far = fmax(Fix(1), length(run));
			const Vec way{run.x / far, run.y / far};
			// It pours out from the near end over two seconds.
			const Fix reached = fmin(far, far * Fix::ratio(tick - z.from + 5, secs(2)));
			const auto river = [&](Vec at, Fix size) {
				const Vec d = at - z.at;
				const Fix along = clamp(d.x * way.x + d.y * way.y, 0, reached);
				return within(at, z.at + way * along, z.radius + size);
			};
			strike(kSlagRiver, river);
			topple(kSlagRiver, river);
			break;
		}
		case ZoneKind::RedBloom:
			strike(kSpores, round);
			topple(kSpores, round);
			break;
		case ZoneKind::Root:
		case ZoneKind::Frost:
			for (Unit& u : units)
				if (u.owner != z.owner && u.def->move != Move::Air && round(u.pos, 0)) u.slow = std::max(u.slow, 8);
			break;
		case ZoneKind::Wave:
			if (z.until > tick) break;
			strike(kGreatWaveEdge, round);
			topple(kGreatWave, round);
			break;
		case ZoneKind::Seawall:
		case ZoneKind::Cloud: break;
		}
		if (z.kind == ZoneKind::Frost && z.until <= tick) freeze(z, false);
	}
	std::erase_if(zones, [&](const Zone& z) { return z.until <= tick; });
	// Where two sheets of ice overlapped, the other one still holds.
	for (const Zone& z : zones)
		if (z.kind == ZoneKind::Frost && !map.at(z.at.x.floor(), z.at.y.floor()).frozen) freeze(z, true);
}

void World::unload(Unit& carrier)
{
	int seat = 0;
	for (Unit& u : units)
	{
		if (u.aboard != carrier.id) continue;
		u.aboard = 0;
		u.under = 0;
		for (int tries = 0; tries < 24; ++tries, ++seat)
		{
			const Vec at = carrier.pos + heading(static_cast<Angle>(seat * 8192)) * (carrier.def->radius + tenths(6 + seat / 8 * 7));
			if (map.speedPercent(at.x.floor(), at.y.floor(), u.def->move, false, water) == 0) continue;
			u.pos = at;
			++seat;
			break;
		}
		u.last = u.goal = u.pos;
		u.order = Order::Idle;
	}
}

/** Once a second: fire, drowning, mending, shields and salvage. */
void World::upkeep()
{
	for (Unit& u : units)
	{
		if (u.health <= 0) continue;
		const int max = maxHealth(u);
		if (u.burn > 0) u.health -= 9;
		const bool stranded = u.aboard == 0 && u.under == 0 && u.def->move != Move::Air && map.speedPercent(u.pos.x.floor(), u.pos.y.floor(), u.def->move, (u.def->traits & Climbs) != 0, water) == 0;
		if (stranded)
		{
			u.health -= std::max(2, max * 3 / 100);
			if (u.health <= 0) ++tally[u.def - allUnits().data()].drowned;
		}
		int mend = max * players[u.owner].bonusFor(Stat::Regen, whoIs(*u.def)) / 1000 + (u.rank() == 2 ? max / 100 : 0);
		if (rooted(u.owner, u.pos)) mend += std::max(1, max * (inZone(ZoneKind::Root, u.owner, u.pos) ? 20 : 8) / 1000);
		if (u.aboard != 0 || u.under > 0) continue;
		if (u.can(SeedsRoot) && !rooted(u.owner, u.pos)) zones.push_back({ZoneKind::Root, u.owner, u.pos, u.pos, Fix(4), tick, tick + secs(45)});
		if (u.def->traits & Rams)
		{
			const Shot crush{tick, u.id, 0, u.pos, u.pos, &kCrush, 100, u.owner};
			nearby(u.pos, u.def->radius + Fix(1), [&](int i) {
				Unit& o = units[i];
				if (o.owner == u.owner || o.def->move == Move::Air || o.def->armour == Armour::Plate || !within(o.pos, u.pos, u.def->radius + o.def->radius + tenths(3))) return;
				hurt(o, kCrush.damage, crush);
			});
		}
		if (u.def->traits & Jams) // Never silenced itself: two jammers would flicker each other on and off.
			nearby(u.pos, Fix(6), [&](int i) {
				if (within(units[i].pos, u.pos, Fix(6))) (units[i].owner == u.owner ? units[i].hidden : units[i].silenced) = secs(1) + 2;
			});
		if (u.health > 0) u.health = std::min(max, u.health + mend);
		if (u.can(Heals) || u.can(Shields))
			nearby(u.pos, Fix(4), [&](int i) {
				Unit& o = units[i];
				if (o.owner != u.owner || o.health <= 0 || o.id == u.id || !within(o.pos, u.pos, Fix(4))) return;
				if ((u.def->traits & Heals) && o.mended != tick)
				{
					o.mended = tick;
					o.health = std::min(maxHealth(o), o.health + 6);
				}
				if ((u.def->traits & Shields) && u.settled > secs(1)) o.shielded = secs(1) + 2;
			});
		if (u.can(Salvages))
			for (Wreck& w : wrecks)
				if (w.worth > 0 && within(w.pos, u.pos, Fix(2)))
				{
					const int take = std::min(60, w.worth);
					players[u.owner].credits += take / 2;
					w.worth -= take;
				}
	}
	for (Structure& s : structures)
	{
		const int regen = players[s.owner].bonusFor(Stat::Regen, Who::Structures);
		if (s.done() && s.health > 0 && regen > 0) s.health = std::min(maxHealth(s), s.health + maxHealth(s) * regen / 1000);
		if (!s.mending || s.health <= 0) continue;
		const int price = std::max(1, structureDef(s.role).cost / 130);
		if (s.health >= maxHealth(s)) s.mending = false;
		else if (players[s.owner].credits >= price)
		{
			players[s.owner].credits -= price;
			s.health = std::min(maxHealth(s), s.health + maxHealth(s) / 50);
		}
	}
	std::erase_if(wrecks, [&](const Wreck& w) { return w.worth <= 0 || w.until <= tick; });
}

void World::clearDead()
{
	for (Unit& u : units)
	{
		if (u.health > 0) continue;
		events.push_back({.kind = EventKind::UnitLost, .owner = u.owner, .source = u.id, .at = u.pos, .what = static_cast<int>(u.def - allUnits().data())});
		if (!(u.def->traits & Carries)) continue;
		for (Unit& o : units)
			if (o.aboard == u.id) o.health /= 2;
		unload(u);
	}
	std::erase_if(units, [](const Unit& u) { return u.health <= 0; });
	bool lost = false;
	for (const Structure& s : structures)
	{
		if (s.health > 0) continue;
		setCells(s, 0);
		events.push_back({.kind = EventKind::StructureLost, .owner = s.owner, .source = s.id, .at = s.centre(), .what = static_cast<int>(s.role)});
		lost = true;
	}
	if (!lost) return;
	std::erase_if(structures, [](const Structure& s) { return s.health <= 0; });
	for (int i = 0; i < kPlayers; ++i)
	{
		if (!players[i].alive || std::any_of(structures.begin(), structures.end(), [&](const Structure& s) { return s.owner == i; })) continue;
		players[i].alive = false;
		events.push_back({.kind = EventKind::PlayerOut, .owner = static_cast<uint8_t>(i)});
		std::erase_if(units, [&](const Unit& u) { return u.owner == i; });
	}
}

void World::step(const std::vector<Command>& commands)
{
	events.clear();
	for (const Command& c : commands) apply(c);
	const Tide tide = tideAt(tick);
	water = tide.level;
	const bool high = floodComing(tick);
	if (high != planHigh)
	{
		planHigh = high;
		++version;
	}
	if (tide.phase == TidePhase::Drain && tide.ticksLeft == 1) map.regrow();

	produce();
	if (tick % 10 == 0) updateVision();
	sortIntoBuckets();
	for (Unit& u : units) updateUnit(u);
	sortIntoBuckets();
	spread();
	sortIntoBuckets();
	for (Structure& s : structures) updateStructure(s);
	for (size_t i = 0; i < shots.size(); ++i)
		if (shots[i].due <= tick) land(shots[i]);
	std::erase_if(shots, [&](const Shot& s) { return s.due <= tick; });
	if (tick % 5 == 0) updateZones();
	if (tick % kTicksPerSecond == 0) upkeep();
	clearDead();
	++tick;
}

} // namespace brine
