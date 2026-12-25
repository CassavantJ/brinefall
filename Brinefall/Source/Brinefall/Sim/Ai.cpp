#include "Ai.h"

#include <algorithm>

namespace brine
{

void Ai::think(const World& world, std::vector<Command>& out)
{
	const int pace = skill == Skill::Easy ? 50 : skill == Skill::Normal ? 24 : 12;
	if (!world.players[me].alive || (world.tick + me * 3) % pace != 0) return;
	const bool ruined = rescue(world, out);
	build(world, out, ruined);
	if (!ruined) train(world, out);
	fight(world, out);
	usePower(world, out);
	for (const Structure& s : world.structures)
		if (s.owner == me && s.done() && !s.mending && s.health * 10 < world.maxHealth(s) * 7 && world.players[me].credits > 800 && !ruined) out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Repair, .target = s.id});
}

/** Nothing comes in without a harvester, so with none left the next one goes before everything else. True until it's paid for. */
bool Ai::rescue(const World& world, std::vector<Command>& out)
{
	const Player& p = world.players[me];
	if (world.count(me, Role::Refinery, true) == 0 || world.count(me, Role::Factory, true) == 0) return false;
	if (std::any_of(world.units.begin(), world.units.end(), [&](const Unit& u) { return u.owner == me && (u.def->traits & Harvests); })) return false;
	const std::span<const UnitDef> all = allUnits();
	const auto harvests = [&](const UnitDef& d) { return d.faction == p.faction && (d.traits & Harvests); };
	const auto hauler = std::find_if(all.begin(), all.end(), harvests);
	const Queue& q = p.queues[1];
	if (q.paid && harvests(all[q.items[0]])) return false;

	// A tank it can't pay for would hold up the line for good.
	const size_t kept = q.paid ? 1 : 0;
	if (q.items.size() <= kept || !harvests(all[q.items[kept]]))
	{
		for (size_t i = kept; i < q.items.size(); ++i) out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Cancel, .what = 1});
		out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Train, .what = static_cast<int>(hauler - all.begin())});
	}
	if (p.credits >= world.unitCost(me, *hauler)) return true;

	// Short of money, it sells what it can spare.
	for (const Role r : {Role::Refinery, Role::Factory, Role::Citadel, Role::Airfield, Role::Station, Role::FlakTurret, Role::Turret})
	{
		if ((r == Role::Refinery || r == Role::Factory) && world.count(me, r, true) < 2) continue;
		const auto spare = std::find_if(world.structures.begin(), world.structures.end(), [&](const Structure& s) { return s.owner == me && s.role == r && s.done(); });
		if (spare == world.structures.end()) continue;
		out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Sell, .target = spare->id});
		break;
	}
	return true;
}

void Ai::usePower(const World& world, std::vector<Command>& out)
{
	const Power power = world.powerOf(me);
	if (power == Power::None || world.players[me].powerWait > 0) return;
	const bool marching = world.tick - marched < secs(35);

	// Where the army is, counted from the unit closest to the enemy, and the richest thing they own.
	const Unit* front = nullptr;
	const Structure* prize = nullptr;
	if (victim >= 0)
	{
		const Vec there = world.map.starts[victim];
		for (const Unit& u : world.units)
			if (u.owner == me && !(u.def->traits & Harvests) && u.def->move != Move::Air && (front == nullptr || lengthSquared(u.pos - there) < lengthSquared(front->pos - there))) front = &u;
		for (const Structure& s : world.structures)
			if (s.owner == victim && (prize == nullptr || structureDef(s.role).cost > structureDef(prize->role).cost)) prize = &s;
	}
	Command c{.player = static_cast<uint8_t>(me), .kind = CommandKind::Power};
	switch (power)
	{
	case Power::Noon:
	case Power::Tapping:
	case Power::RedBloom:
	case Power::StandingWave:
		if (prize == nullptr) return;
		c.at = prize->centre();
		if (power == Power::Tapping) c.at = c.at + (world.map.starts[me] - c.at) * Fix::ratio(1, 12);
		break;
	case Power::Seawall:
	case Power::Heartwood:
		if (!besieged) return;
		c.at = world.map.starts[me];
		break;
	case Power::Slipstream:
	case Power::Vanish:
	case Power::AllHands:
	case Power::ScrapTitan:
	case Power::Overgrowth:
	case Power::DeepFrost:
		if (!marching || front == nullptr || within(front->pos, world.map.starts[me], Fix(25))) return;
		c.at = front->pos;
		break;
	case Power::None: return;
	}
	out.push_back(c);
}

void Ai::build(const World& world, std::vector<Command>& out, bool ruined)
{
	const Player& p = world.players[me];
	saving = 0;
	const auto have = [&](Role r) { return world.count(me, r, false); };
	const bool usesCharge = factionDef(p.faction).usesCharge;

	if (!ruined && world.count(me, Role::Station, true) > 0 && p.research == 0 && p.steps < 3)
	{
		int choice = p.path;
		if (choice < 0)
		{
			int pick = rng.below(3);
			for (int i = 0; i < static_cast<int>(allPaths().size()); ++i)
				if (allPaths()[i].faction == p.faction && pick-- == 0) choice = i;
		}
		if (p.credits > allPaths()[choice].steps[p.steps].cost + 400) out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Path, .what = choice});
	}

	if (std::any_of(world.structures.begin(), world.structures.end(), [&](const Structure& s) { return s.owner == me && !s.done(); })) return;

	const int towers = skill == Skill::Easy ? 1 : skill == Skill::Normal ? 2 : 3;
	Role want = Role::Count;
	if (have(Role::Generator) == 0 || (usesCharge && p.charge < p.load + 45)) want = Role::Generator;
	else if (have(Role::Refinery) == 0) want = Role::Refinery;
	else if (have(Role::Barracks) == 0) want = Role::Barracks;
	else if (have(Role::Factory) == 0) want = Role::Factory;
	else if (have(Role::Refinery) < 2) want = Role::Refinery;
	else if (have(Role::Turret) < towers) want = Role::Turret;
	else if (have(Role::Station) == 0) want = Role::Station;
	else if (have(Role::FlakTurret) < towers) want = Role::FlakTurret;
	else if (have(Role::Airfield) == 0) want = Role::Airfield;
	else if (have(Role::Citadel) == 0) want = Role::Citadel;
	else if (have(Role::Refinery) < 3 && skill != Skill::Easy) want = Role::Refinery;
	else if (have(Role::Factory) < 2 && p.credits > 4000) want = Role::Factory;
	else if (have(Role::Turret) < towers * 2 && p.credits > 3000) want = Role::Turret;
	if (want == Role::Count || (ruined && want != Role::Generator)) return;
	saving = world.structureCost(me, want);
	if (p.credits < saving) return;

	// Turrets go towards the middle of the map, refineries towards the nearest crystal, the rest close to home.
	const int cx = world.map.starts[me].x.floor();
	const int cy = world.map.starts[me].y.floor();
	Vec toward = world.map.starts[me];
	if (want == Role::Turret || want == Role::FlakTurret) toward = toward + (Vec{Fix(64), Fix(64)} - toward) * Fix::ratio(1, 5);
	if (want == Role::Refinery)
	{
		int64_t nearest = INT64_MAX;
		for (int y = 0; y < Map::kSize; ++y)
			for (int x = 0; x < Map::kSize; ++x)
			{
				const Vec c{Fix(x) + Fix::ratio(1, 2), Fix(y) + Fix::ratio(1, 2)};
				const int64_t d = lengthSquared(c - world.map.starts[me]);
				if (world.map.at(x, y).halciteMax == 0 || d >= nearest) continue;
				nearest = d;
				toward = c;
			}
	}
	const Fix half = Fix::ratio(structureDef(want).size, 2);
	int64_t best = INT64_MAX;
	int bx = -1;
	int by = -1;
	for (int y = cy - 16; y <= cy + 16; ++y)
	{
		for (int x = cx - 16; x <= cx + 16; ++x)
		{
			const int64_t d = lengthSquared(Vec{Fix(x) + half, Fix(y) + half} - toward) + (static_cast<int64_t>(rng.below(12)) << 32);
			if (d >= best || !world.canPlace(me, want, x, y)) continue;
			best = d;
			bx = x;
			by = y;
		}
	}
	if (bx >= 0) out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Build, .what = static_cast<int>(want), .at = {Fix(bx), Fix(by)}});
}

void Ai::train(const World& world, std::vector<Command>& out)
{
	const Player& p = world.players[me];
	int harvesters = 0;
	for (const Unit& u : world.units) harvesters += u.owner == me && (u.def->traits & Harvests);
	const int wanted = world.count(me, Role::Refinery, true) * (skill == Skill::Easy ? 1 : 2);
	int reserve = skill == Skill::Easy ? 1500 : world.count(me, Role::Station, false) == 0 ? 900 : 300;
	// With a fair army standing, put money aside for the next upgrade instead of more of the same.
	int army = 0;
	int worth[3] = {};
	for (const Unit& u : world.units)
	{
		if (u.owner != me || (u.def->traits & Harvests)) continue;
		army += u.def->cost;
		worth[static_cast<int>(u.def->kind)] += u.def->cost;
	}
	for (int kind = 0; kind < 3; ++kind)
		for (const uint16_t i : p.queues[kind].items) worth[kind] += allUnits()[i].traits & Harvests ? 0 : allUnits()[i].cost;
	const bool canStudy = world.count(me, Role::Station, true) > 0 && p.research == 0 && p.steps < 3 && (p.steps < 2 || world.count(me, Role::Citadel, true) > 0);
	if (canStudy && army > 3000 + p.steps * 1500) reserve = std::max(reserve, 1500 + p.steps * 1000 + 450);
	else if (army > 2500) reserve = std::max(reserve, saving + 150);

	// Once it can, it wants one great unit in the field, and saves for it as long as the army can hold.
	const UnitDef* great = nullptr;
	for (const UnitDef& d : allUnits())
		if (d.tier == 3 && world.canTrain(me, d)) great = &d;
	if (great != nullptr)
	{
		const bool has = std::any_of(world.units.begin(), world.units.end(), [&](const Unit& u) { return u.owner == me && u.def->tier == 3; }) ||
			std::any_of(p.queues[1].items.begin(), p.queues[1].items.end(), [&](uint16_t i) { return allUnits()[i].tier == 3; });
		if (has || army < 3500 || skill == Skill::Easy) great = nullptr;
		else reserve = std::max(reserve, world.unitCost(me, *great) + 100);
	}

	// Keep to a mix: infantry are cheap, and buying them on sight would leave nothing for tanks.
	constexpr int kShare[3] = {27, 58, 15};
	const bool makes[3] = {world.count(me, Role::Barracks, true) > 0, world.count(me, Role::Factory, true) > 0, world.count(me, Role::Airfield, true) > 0};
	int behind = -1;
	for (int kind = 0; kind < 3; ++kind)
		if (makes[kind] && (behind < 0 || worth[kind] * kShare[behind] < worth[behind] * kShare[kind])) behind = kind;

	const std::span<const UnitDef> all = allUnits();
	for (int kind = 0; kind < 3; ++kind)
	{
		if (p.queues[kind].items.size() >= 2) continue;
		const bool turn = kind == behind || p.credits > reserve + 3500;
		int options[16];
		int weights[16];
		int n = 0;
		int total = 0;
		for (int i = 0; i < static_cast<int>(all.size()); ++i)
		{
			const UnitDef& d = all[i];
			if (static_cast<int>(d.kind) != kind || !world.canTrain(me, d)) continue;
			int weight = d.weapon.damage > 0 ? 2 + d.tier * 2 : d.traits & Carries ? 0 : 1;
			if (!turn && !(d.traits & Harvests) && &d != great) continue;
			if (&d == great) weight = 60;
			if (d.traits & Harvests) weight = harvesters + static_cast<int>(std::count(p.queues[1].items.begin(), p.queues[1].items.end(), i)) < wanted ? 40 : 0;
			if (weight == 0 || p.credits < world.unitCost(me, d) + (d.traits & Harvests || &d == great ? 0 : reserve)) continue;
			options[n] = i;
			weights[n++] = weight;
			total += weight;
		}
		if (total == 0) continue;
		int roll = rng.below(total);
		int pick = 0;
		while (roll >= weights[pick]) roll -= weights[pick++];
		out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Train, .what = options[pick]});
	}
}

void Ai::fight(const World& world, std::vector<Command>& out)
{
	Command order{.player = static_cast<uint8_t>(me), .kind = CommandKind::Give, .order = Order::AttackMove};
	int strength = 0;
	bool wades = true;
	for (const Unit& u : world.units)
	{
		if (u.owner != me || (u.def->traits & Harvests)) continue;
		strength += u.def->cost;
		if (u.order != Order::Idle) continue;
		order.units.push_back(u.id);
		wades = wades && (u.def->move == Move::Hover || u.def->move == Move::Walker || u.def->move == Move::Air);
	}
	// Get everyone who can't swim off the flats in time.
	if (skill != Skill::Easy && floodComing(world.tick))
	{
		for (const Unit& u : world.units)
		{
			if (u.owner != me || (u.def->traits & Harvests) || u.order == Order::Move) continue;
			const int ux = u.pos.x.floor();
			const int uy = u.pos.y.floor();
			const bool climbs = (u.def->traits & Climbs) != 0;
			if (world.map.speedPercent(ux, uy, u.def->move, climbs, kHighWater) > 0) continue;
			int64_t closest = INT64_MAX;
			Vec dry = world.map.starts[me];
			for (int y = std::max(0, uy - 24); y < std::min(Map::kSize, uy + 25); ++y)
				for (int x = std::max(0, ux - 24); x < std::min(Map::kSize, ux + 25); ++x)
				{
					const Vec c{Fix(x) + Fix::ratio(1, 2), Fix(y) + Fix::ratio(1, 2)};
					const int64_t d = lengthSquared(c - u.pos);
					if (d >= closest || world.map.speedPercent(x, y, u.def->move, climbs, kHighWater) < 100) continue;
					closest = d;
					dry = c;
				}
			out.push_back({.player = static_cast<uint8_t>(me), .kind = CommandKind::Give, .order = Order::Move, .at = dry, .units = {u.id}});
		}
	}
	if (order.units.empty()) return;

	// Anyone inside the base comes first.
	besieged = false;
	for (const Unit& u : world.units)
	{
		if (u.owner == me || !world.sees(me, u.pos)) continue;
		for (const Structure& s : world.structures)
		{
			if (s.owner != me || !within(s.centre(), u.pos, Fix(11))) continue;
			besieged = true;
			order.at = u.pos;
			out.push_back(order);
			return;
		}
	}

	const int first = skill == Skill::Easy ? 4000 : skill == Skill::Normal ? 5500 : 6500;
	const int need = std::min(first + wave * 1500, 16000);
	const Tide tide = tideAt(world.tick);
	const bool tideAllows = wades || skill == Skill::Easy || (tide.phase == TidePhase::Ebb && tide.ticksLeft > secs(80));
	if (strength < need || !tideAllows) return;

	// Pick on whoever is weakest and closest, and stay with them until they're out.
	if (victim < 0 || !world.players[victim].alive)
	{
		int64_t best = INT64_MAX;
		for (int i = 0; i < kPlayers; ++i)
		{
			if (i == me || !world.players[i].alive) continue;
			int held = 0;
			for (const Structure& s : world.structures) held += s.owner == i;
			const int64_t score = length(world.map.starts[i] - world.map.starts[me]).floor() + held * 4 + rng.below(50);
			if (score >= best) continue;
			best = score;
			victim = i;
		}
	}
	if (victim < 0) return;
	const Structure* target = nullptr;
	for (const Structure& s : world.structures)
		if (s.owner == victim && (target == nullptr || lengthSquared(s.centre() - world.map.starts[me]) < lengthSquared(target->centre() - world.map.starts[me]))) target = &s;
	if (target == nullptr) return;
	order.at = target->centre();
	out.push_back(order);
	marched = world.tick;
	++wave;
}

} // namespace brine
