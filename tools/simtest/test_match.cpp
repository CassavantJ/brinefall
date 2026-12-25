// Whole matches between four computer players, spread over the processor's cores.
#include "Ai.h"
#include "Test.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <thread>

using namespace brine;

struct Result
{
	Faction winner = Faction::Count;
	int seat = -1;
	int ticks = 0;
	int mined = 0;
	int mostUnits = 0;
	int steps = 0;
	uint64_t hash = 0;
	double seconds = 0;
	int paths[12] = {};
	int unspent[4] = {};
	std::vector<World::Tally> tally;
};

Skill skillInMatches = Skill::Normal;

static Result play(uint64_t seed, int seating, int limit)
{
	// Every one of the 24 ways to seat the factions, so nobody always has the same neighbours.
	Faction factions[kPlayers] = {Faction::Meridian, Faction::Kharsa, Faction::Orchard, Faction::Boreal};
	for (int i = 0; i < seating % 24; ++i) std::next_permutation(factions, factions + kPlayers);
	const auto begin = std::chrono::steady_clock::now();
	World world(seed, factions, static_cast<Seabed>(seed % static_cast<uint64_t>(Seabed::Count)));
	std::vector<Ai> ais;
	for (int i = 0; i < kPlayers; ++i) ais.emplace_back(i, skillInMatches, seed);
	Result r;
	std::vector<Command> commands;
	while (world.winner() < 0 && world.tick < limit)
	{
		commands.clear();
		for (Ai& ai : ais) ai.think(world, commands);
		world.step(commands);
		r.mostUnits = std::max(r.mostUnits, static_cast<int>(world.units.size()));
	}
	r.ticks = world.tick;
	r.hash = world.hash();
	r.seat = world.winner();
	if (r.seat >= 0) r.winner = world.players[r.seat].faction;
	for (const Player& p : world.players)
	{
		r.mined += p.mined;
		r.steps += p.steps;
		if (p.path >= 0) ++r.paths[p.path];
		r.unspent[static_cast<int>(p.faction)] = p.credits;
	}
	r.tally = world.tally;
	r.seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - begin).count();
	return r;
}

void testMatches(int matches)
{
	std::vector<Result> results(matches + 1);
	std::atomic<int> next{0};
	std::vector<std::thread> threads;
	const int workers = std::max(1u, std::thread::hardware_concurrency() / 2);
	for (int t = 0; t < workers; ++t)
		threads.emplace_back([&] {
			// The last slot plays the first match again, to prove it comes out the same.
			for (int i = next++; i <= matches; i = next++) results[i] = play(1 + i % matches, i % matches, secs(60 * 45));
		});
	for (std::thread& t : threads) t.join();

	int wins[4] = {};
	int seats[4] = {};
	int finished = 0;
	double minutes = 0;
	double mined = 0;
	double steps = 0;
	double slowest = 0;
	int most = 0;
	for (int i = 0; i < matches; ++i)
	{
		const Result& r = results[i];
		mined += r.mined / 4.0 / matches;
		steps += r.steps / 4.0 / matches;
		slowest = std::max(slowest, r.seconds / r.ticks * 1000);
		most = std::max(most, r.mostUnits);
		if (r.seat < 0) continue;
		++finished;
		minutes += r.ticks / 1200.0;
		++wins[static_cast<int>(r.winner)];
		++seats[r.seat];
	}
	static const char* const kSeabeds[] = {"The Old Channel", "Stranded Fleet", "Coral Steps", "The Narrows", "Lighthouse Shelf"};
	for (int s = 0; s < 5; ++s)
	{
		int count = 0;
		int ended = 0;
		double ticks = 0;
		double dug = 0;
		for (int m = s; m < matches; m += 5)
		{
			// Seeds start at 1 and pick the seabed, so match 0 is on the second kind.
			const Result& r = results[m];
			++count;
			ended += r.seat >= 0;
			ticks += r.ticks;
			dug += r.mined / 4.0;
		}
		std::printf("      %-17s %d matches, %d finished, %.1f minutes on average with the unfinished, %.0f mined each\n", kSeabeds[(s + 1) % 5], count, ended, ticks / std::max(1, count) / secs(60), dug / std::max(1, count));
	}
	std::printf("      %d matches: %d finished, %.1f minutes on average, up to %d units, %.3f ms a tick at worst\n", matches, finished, minutes / std::max(1, finished), most, slowest);
	std::printf("      each player mined %.0f and took %.1f upgrade steps on average\n", mined, steps);
	for (int f = 0; f < 4; ++f) std::printf("      %-17s %d wins    (corner %d: %d wins)\n", factionDef(static_cast<Faction>(f)).name, wins[f], f + 1, seats[f]);
	std::printf("\n      Value destroyed for every 100 credits spent on it:\n");
	for (size_t i = 0; i < allUnits().size(); ++i)
	{
		double built = 0;
		double destroyed = 0;
		for (int m = 0; m < matches; ++m)
		{
			built += results[m].tally[i].built;
			destroyed += static_cast<double>(results[m].tally[i].destroyed);
		}
		const UnitDef& d = allUnits()[i];
		if (d.weapon.damage > 0) std::printf("      %-14s %5.0f  (%.1f built a match)%s", d.name, 100 * destroyed / std::max(1.0, built * d.cost), built / matches, i % 9 == 8 ? "\n\n" : i % 3 == 2 ? "\n" : "");
	}
	for (int f = 0; f < 4; ++f)
	{
		double built = 0;
		double drowned = 0;
		double haulers = 0;
		double haulersLost = 0;
		double unspent = 0;
		for (int m = 0; m < matches; ++m)
		{
			unspent += results[m].unspent[f];
			for (int i = f * 9; i < f * 9 + 9; ++i)
			{
				const bool hauler = (allUnits()[i].traits & Harvests) != 0;
				(hauler ? haulers : built) += results[m].tally[i].built;
				(hauler ? haulersLost : drowned) += results[m].tally[i].drowned;
			}
		}
		std::printf("      %-17s built %.0f units (%.1f drowned) and %.1f harvesters (%.1f drowned), %.0f credits unspent\n", factionDef(static_cast<Faction>(f)).name, built / matches, drowned / matches, haulers / matches, haulersLost / matches, unspent / matches);
	}
	std::printf("      Paths chosen:");
	for (int i = 0; i < 12; ++i)
	{
		int chosen = 0;
		for (int m = 0; m < matches; ++m) chosen += results[m].paths[i];
		std::printf(" %s %d%s", allPaths()[i].name, chosen, i < 11 ? "," : "\n");
	}
	check(steps > 1, "computer players take their upgrade paths", steps);
	check(results[0].hash == results[matches].hash && results[0].ticks == results[matches].ticks, "the same match plays out identically twice");
	check(finished >= matches * 8 / 10, "matches reach a winner", finished);
	check(slowest < 5, "a tick fits easily in its 50 ms", slowest);
}
