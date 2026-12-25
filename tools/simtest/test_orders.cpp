// Orders can come from another computer, so a broken or hostile one must do nothing worse than be ignored.
#include "Ai.h"
#include "Test.h"
#include "World.h"

#include <algorithm>
#include <string_view>
#include <utility>
#include <vector>

using namespace brine;

namespace
{

uint32_t dice = 1;
int roll(int from, int to)
{
	dice = dice * 1664525u + 1013904223u;
	return from + static_cast<int>((dice >> 8) % static_cast<uint32_t>(to - from + 1));
}

Command nonsense(const World& w)
{
	Command c;
	const bool wild = roll(0, 3) == 0;
	c.player = static_cast<uint8_t>(wild ? roll(0, 255) : roll(0, 3));
	c.kind = static_cast<CommandKind>(wild ? roll(0, 255) : roll(0, 9)); // Resigning would only end it early.
	if (c.kind == CommandKind::Resign) c.kind = CommandKind::Give;
	c.order = static_cast<Order>(wild ? roll(0, 255) : roll(0, 5));
	c.what = wild ? roll(-2000000, 2000000) : roll(0, 40);
	c.at = wild ? Vec{Fix::fromRaw(roll(0, 0xffffff) * 256 - 0x7fffffff), Fix::fromRaw(roll(0, 0xffffff) * 256 - 0x7fffffff)} : Vec{Fix(roll(0, 127)), Fix(roll(0, 127))};
	const auto anything = [&]() -> Id {
		if (roll(0, 5) == 0) return static_cast<Id>(roll(0, 0xffffff));
		if (roll(0, 1) == 0 && !w.structures.empty()) return w.structures[roll(0, static_cast<int>(w.structures.size()) - 1)].id;
		return w.units.empty() ? 0 : w.units[roll(0, static_cast<int>(w.units.size()) - 1)].id;
	};
	c.target = anything();
	for (int i = roll(0, 12); i > 0; --i) c.units.push_back(anything());
	return c;
}

uint64_t storm(uint32_t seed, bool& sane, int& steps)
{
	dice = seed;
	const Faction all[] = {Faction::Meridian, Faction::Kharsa, Faction::Orchard, Faction::Boreal};
	World w(seed, all, static_cast<Seabed>(seed % 5));
	std::vector<Ai> computers;
	for (int i = 0; i < kPlayers; ++i) computers.emplace_back(i, Skill::Hard, seed);
	std::vector<Command> orders;
	for (steps = 0; steps < secs(600) && w.winner() < 0; ++steps)
	{
		orders.clear();
		for (Ai& a : computers) a.think(w, orders);
		for (int i = 0; i < 3; ++i) orders.push_back(nonsense(w));
		w.step(orders);
		for (const Player& p : w.players) sane &= p.credits >= 0 && p.steps >= 0 && p.steps <= 3;
		for (const Unit& u : w.units) sane &= Map::inside(u.pos.x.floor(), u.pos.y.floor()) && u.owner < kPlayers;
		for (const Structure& s : w.structures) sane &= Map::inside(s.x, s.y) && Map::inside(s.x + s.size() - 1, s.y + s.size() - 1);
	}
	return w.hash();
}

void testHaulers()
{
	const Faction seats[] = {Faction::Meridian, Faction::Kharsa, Faction::Orchard, Faction::Boreal};
	int drowned = 0;
	int stuck = 0;
	int marooned = 0;
	int strayed = 0;
	for (int bed = 0; bed < 5; ++bed)
	{
		World w(1000 + bed, seats, static_cast<Seabed>(bed));
		std::vector<Ai> computers;
		for (int i = 0; i < kPlayers; ++i) computers.emplace_back(i, Skill::Normal, 1000 + bed);
		std::vector<Command> orders;
		const auto play = [&](int until) {
			while (w.tick < until)
			{
				orders.clear();
				for (Ai& a : computers) a.think(w, orders);
				w.step(orders);
			}
		};

		// Open ground with cliffs all round it: nobody can drive there, so nobody should try.
		std::vector<uint8_t> seen(static_cast<size_t>(Map::kSize) * Map::kSize);
		std::vector<int> open{w.map.starts[1].y.floor() * Map::kSize + w.map.starts[1].x.floor() + 4};
		for (size_t i = 0; i < open.size(); ++i)
		{
			for (const auto [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}})
			{
				const int x = open[i] % Map::kSize + dx;
				const int y = open[i] / Map::kSize + dy;
				if (w.map.speedPercent(x, y, Move::Track, false, kLowWater) == 0 || seen[y * Map::kSize + x]) continue;
				seen[y * Map::kSize + x] = 1;
				open.push_back(y * Map::kSize + x);
			}
		}
		for (int c = 0; c < Map::kSize * Map::kSize && marooned <= bed; ++c)
		{
			const int x = c % Map::kSize;
			const int y = c / Map::kSize;
			if (seen[c] || w.map.speedPercent(x, y, Move::Track, false, kLowWater) == 0) continue;
			World aside = w;
			const auto hauler = std::find_if(aside.units.begin(), aside.units.end(), [](const Unit& u) { return u.owner == 1 && (u.def->traits & Harvests); });
			const Vec from = hauler->pos;
			const Id id = hauler->id;
			aside.step({{.player = 1, .kind = CommandKind::Give, .order = Order::Move, .at = {Fix(x), Fix(y)}, .units = {id}}});
			for (int i = 0; i < secs(20); ++i) aside.step({});
			strayed += !within(aside.unit(id)->pos, from, Fix(3));
			++marooned;
		}

		// Through the first flood and out the other side.
		play(secs(265));
		for (size_t i = 0; i < allUnits().size(); ++i)
			if (allUnits()[i].traits & Harvests) drowned += w.tally[i].drowned;

		// Broke, without a harvester, and two tanks it can't pay for ahead in the line.
		for (Unit& u : w.units)
			if (u.owner == 1 && (u.def->traits & Harvests)) u.health = 0;
		w.players[1].credits = 300;
		Queue& line = w.players[1].queues[1];
		line = {};
		for (size_t i = 0; i < allUnits().size(); ++i)
			if (std::string_view(allUnits()[i].id) == "anvil") line.items = {static_cast<uint16_t>(i), static_cast<uint16_t>(i)};
		const bool able = w.count(1, Role::Factory, true) > 0 && w.count(1, Role::Refinery, true) > 0;
		play(w.tick + secs(90));
		stuck += able && w.players[1].alive && std::none_of(w.units.begin(), w.units.end(), [](const Unit& u) { return u.owner == 1 && (u.def->traits & Harvests); });
	}
	check(marooned > 0 && strayed == 0, "a unit sent somewhere it can't reach stays where it is", marooned);
	check(drowned == 0, "harvesters keep out of the first flood", drowned);
	check(stuck == 0, "a computer player that is broke still replaces its last harvester", stuck);
}

} // namespace

void testOrders()
{
	testHaulers();
	bool sane = true;
	bool same = true;
	int total = 0;
	for (uint32_t seed = 1; seed <= 20; ++seed)
	{
		int steps = 0;
		const uint64_t first = storm(seed, sane, steps);
		total += steps;
		if (seed <= 5) same &= storm(seed, sane, steps) == first;
	}
	check(sane, "nonsense orders never break a match", total * 3.0);
	check(same, "and play out the same every time");

	// Nobody can command what belongs to somebody else.
	const Faction all[] = {Faction::Meridian, Faction::Kharsa, Faction::Orchard, Faction::Boreal};
	World w(5, all);
	Command c;
	c.player = 0;
	c.kind = CommandKind::Give;
	c.order = Order::Move;
	c.at = {Fix(64), Fix(64)};
	std::vector<Vec> before;
	for (const Unit& u : w.units)
		if (u.owner != 0)
		{
			c.units.push_back(u.id);
			before.push_back(u.goal);
		}
	const size_t buildings = w.structures.size();
	std::vector<Command> orders{c};
	for (const Structure& s : w.structures)
		if (s.owner != 0)
		{
			Command sell;
			sell.player = 0;
			sell.kind = CommandKind::Sell;
			sell.target = s.id;
			orders.push_back(sell);
		}
	w.step(orders);
	bool obeyed = false;
	for (const Id id : c.units)
		if (const Unit* u = w.unit(id)) obeyed |= u->goal.x == Fix(64) && u->goal.y == Fix(64);
	check(!obeyed && w.structures.size() == buildings, "one player can't command another's side", static_cast<double>(c.units.size()));
}
