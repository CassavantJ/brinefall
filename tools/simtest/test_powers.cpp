// Signature powers, carriers, hiding, repair and rally points, each in a small staged match.
#include "Test.h"
#include "World.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <string_view>

using namespace brine;

static World stage(Faction mine)
{
	Faction seats[kPlayers] = {mine, Faction::Meridian, Faction::Kharsa, Faction::Boreal};
	return World(11, seats);
}

static int unlock(World& w, Power power)
{
	for (int i = 0; i < static_cast<int>(allPaths().size()); ++i)
	{
		if (allPaths()[i].steps[2].power != power) continue;
		w.players[0].path = i;
		w.players[0].steps = 3;
		w.players[0].powerWait = 0;
		return i;
	}
	return -1;
}

static int unitIndex(std::string_view id)
{
	for (int i = 0; i < static_cast<int>(allUnits().size()); ++i)
		if (id == allUnits()[i].id) return i;
	return -1;
}

static void run(World& w, int ticks, std::vector<Command> first = {})
{
	w.step(first);
	for (int i = 1; i < ticks; ++i) w.step({});
}

/** Puts a copy of one unit straight into the match. */
static Id drop(World& w, int owner, std::string_view id, Vec at)
{
	Unit u = w.units.back();
	u = Unit{};
	u.id = w.units.back().id + 1000;
	u.def = &allUnits()[unitIndex(id)];
	u.owner = static_cast<uint8_t>(owner);
	u.pos = u.last = u.goal = at;
	u.health = w.maxHealth(u);
	w.units.push_back(u);
	return u.id;
}

static int health(const World& w, int player)
{
	int sum = 0;
	for (const Structure& s : w.structures) sum += s.owner == player ? s.health : 0;
	return sum;
}

void testPowers()
{
	int worked = 0;
	for (const PathDef& path : allPaths())
	{
		const Power power = path.steps[2].power;
		World w = stage(path.faction);
		unlock(w, power);
		const bool attacks = power == Power::Noon || power == Power::Tapping || power == Power::RedBloom || power == Power::StandingWave;
		const Vec at = attacks ? w.map.starts[1] : w.map.starts[0] + Vec{Fix(5), Fix(5)};
		const size_t before = w.units.size();
		const int theirs = health(w, 1);
		run(w, 1, {{.player = 0, .kind = CommandKind::Power, .at = at}});
		bool ok = w.players[0].powerWait > kPowerWait - 5;
		if (power == Power::Slipstream) ok = ok && w.players[0].dash > 0;
		if (power == Power::Heartwood) ok = ok && w.players[0].heartwood > 0;
		if (power == Power::Vanish) ok = ok && w.players[0].vanish > 0;
		if (power == Power::AllHands) ok = ok && w.units.size() == before + 13;
		if (power == Power::ScrapTitan) ok = ok && w.units.size() == before + 1;
		run(w, secs(15));
		if (attacks) ok = ok && health(w, 1) < theirs;
		if (!attacks) ok = ok && health(w, 1) == theirs;
		if (!ok) std::printf("      %s does not work\n", path.steps[2].name);
		worked += ok;
		const int wait = w.players[0].powerWait;
		run(w, 1, {{.player = 0, .kind = CommandKind::Power, .at = at}});
		check(w.players[0].powerWait == wait - 1, (std::string(path.steps[2].name) + " can't be used again straight away").c_str(), w.players[0].powerWait);
	}
	check(worked == 12, "every signature power does something", worked);

	{
		World w = stage(Faction::Boreal);
		unlock(w, Power::DeepFrost);
		// Deep ground, during the flood.
		Vec low;
		for (int y = 40; y < 88 && low == Vec{}; ++y)
			for (int x = 40; x < 88 && low == Vec{}; ++x)
				if (w.map.at(x, y).height < Fix(-1) && !w.map.at(x, y).cliff) low = {Fix(x), Fix(y)};
		run(w, secs(180));
		const auto open = [&] { return w.map.speedPercent(low.x.floor(), low.y.floor(), Move::Track, false, w.water) > 0; };
		const bool drowned = !open();
		run(w, 1, {{.player = 0, .kind = CommandKind::Power, .at = low}});
		const bool bridged = open();
		run(w, secs(51));
		check(drowned && bridged && w.zones.empty() && !w.map.at(low.x.floor(), low.y.floor()).frozen, "Deep Frost bridges the flood, then melts");
	}
	{
		World w = stage(Faction::Boreal);
		const Vec at = w.map.starts[1] + Vec{Fix(0), Fix(-8)};
		const Id scout = drop(w, 0, "pathfinder", at);
		run(w, 11);
		const bool seen = w.spots(1, *w.unit(scout));
		w.players[0].vanish = secs(60);
		w.unit(scout)->loud = 0; // It gives itself away for a moment whenever it fires.
		const bool gone = !w.spots(1, *w.unit(scout));
		check(seen && gone, "Vanish hides units from sight");
	}
	{
		World w = stage(Faction::Orchard);
		const Vec home = w.map.starts[0] + Vec{Fix(6), Fix(-2)};
		const Id carrier = drop(w, 0, "burrower", home);
		Command board{.player = 0, .kind = CommandKind::Give, .order = Order::Board, .at = home, .target = carrier};
		for (int i = 0; i < 10; ++i) board.units.push_back(drop(w, 0, "tender", home + Vec{Fix(2), Fix::ratio(i - 5, 2)}));
		run(w, secs(8), {board});
		const int aboard = w.passengers(carrier);
		run(w, secs(2), {{.player = 0, .kind = CommandKind::Give, .order = Order::Move, .at = home + Vec{Fix(0), Fix(3)}, .units = {carrier}}});
		run(w, 2, {{.player = 0, .kind = CommandKind::Unload, .target = carrier}});
		check(aboard == 8 && w.passengers(carrier) == 0, "a carrier takes eight and lets them out", aboard);

		// Between two patches of rootbed it goes underground.
		w.zones.push_back({ZoneKind::Root, 0, home + Vec{Fix(20), Fix(0)}, {}, Fix(6), w.tick, w.tick + secs(100)});
		Vec far = home + Vec{Fix(20), Fix(0)};
		run(w, 3, {{.player = 0, .kind = CommandKind::Give, .order = Order::Move, .at = far, .units = {carrier}}});
		const int under = w.unit(carrier)->under;
		run(w, secs(12));
		check(under > 0 && within(w.unit(carrier)->pos, far, Fix(2)), "a Burrower tunnels between patches of rootbed", under);
	}
	{
		World w = stage(Faction::Meridian);
		const Vec at = w.map.starts[0] + Vec{Fix(0), Fix(9)};
		const Id ours = drop(w, 0, "cutter", at);
		drop(w, 0, "petrel", at + Vec{Fix(2), Fix(0)});
		drop(w, 2, "anvil", at + Vec{Fix(0), Fix(5)});
		int blocked = 0;
		int landed = 0;
		for (int i = 0; i < secs(8); ++i)
		{
			w.step({});
			for (const Event& e : w.events)
			{
				blocked += e.kind == EventKind::Block && e.target == ours;
				landed += e.kind == EventKind::Hit && e.target == ours;
			}
		}
		check(blocked > 0, "a Petrel shoots shells down", blocked);
	}
	{
		// The same shield with and without an enemy jammer beside it.
		int covered[2] = {};
		for (const int jammers : {0, 1})
		{
			World w = stage(Faction::Meridian);
			const Vec at = w.map.starts[0] + Vec{Fix(6), Fix(6)};
			drop(w, 0, "breakwater", at);
			const Id friendly = drop(w, 0, "dredger", at + Vec{Fix(2), Fix(0)});
			if (jammers > 0) drop(w, 3, "hush", at + Vec{Fix(0), Fix(4)});
			for (Unit& u : w.units) if (u.id != friendly && u.owner == 3) u.health = 1000000;
			for (int i = 0; i < secs(6); ++i)
			{
				w.step({});
				if (i > secs(3) && w.unit(friendly) != nullptr) covered[jammers] += w.unit(friendly)->shielded > 0;
			}
		}
		check(covered[0] > secs(2) && covered[1] == 0, "a Hush silences the abilities of enemies around it", covered[1]);
	}
	{
		World w = stage(Faction::Kharsa);
		Structure& hq = w.structures[0];
		hq.health /= 2;
		const int hurt = hq.health;
		const int money = w.players[0].credits;
		run(w, secs(10), {{.player = 0, .kind = CommandKind::Repair, .target = hq.id}});
		check(w.structures[0].health > hurt && w.players[0].credits < money, "repair mends a building and costs money", w.structures[0].health - hurt);
		run(w, 2, {{.player = 0, .kind = CommandKind::Resign}});
		check(!w.players[0].alive && w.winner() == -1, "resigning leaves the match to the others");
	}
	for (const bool resign : {false, true})
	{
		World w = stage(Faction::Kharsa);
		w.players[0].credits = 10000;
		const Vec home = w.structures[0].centre();
		Command build{.player = 0, .kind = CommandKind::Build, .what = static_cast<int>(Role::Generator)};
		for (int d = -9; d <= 9 && build.at.x == Fix(0); ++d)
			if (const int x = home.x.floor() + d, y = home.y.floor() + 4; w.canPlace(0, Role::Generator, x, y)) build.at = {Fix(x), Fix(y)};
		run(w, secs(3), {build});
		const auto rising = std::find_if(w.structures.begin(), w.structures.end(), [](const Structure& s) { return s.owner == 0 && !s.done(); });
		const bool begun = rising != w.structures.end();
		const Id id = begun ? rising->id : 0;
		const int money = w.players[0].credits;
		const int half = w.structureCost(0, Role::Generator) / 2;
		if (resign)
		{
			run(w, 2, {{.player = 0, .kind = CommandKind::Resign}});
			check(begun && !w.players[0].alive, "a building that is still going up doesn't keep a resigned player in");
			continue;
		}
		const Command sell{.player = 0, .kind = CommandKind::Sell, .target = id};
		run(w, 1, {sell, sell});
		run(w, 1, {sell});
		check(begun && w.structure(id) == nullptr && w.players[0].credits == money + half, "a half-built building sells once", w.players[0].credits - money);
	}
}
