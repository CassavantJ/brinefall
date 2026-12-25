#include "Map.h"
#include "Test.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <set>
#include <string>

using namespace brine;

static int reach(const Map& map, Move move, bool climbs, Fix water, bool (&found)[4])
{
	std::vector<char> seen(map.cells.size(), 0);
	std::vector<int> queue{map.starts[0].y.floor() * Map::kSize + map.starts[0].x.floor()};
	seen[queue[0]] = 1;
	for (size_t i = 0; i < queue.size(); ++i)
	{
		const int x = queue[i] % Map::kSize;
		const int y = queue[i] / Map::kSize;
		for (const auto& [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}})
		{
			const int n = (y + dy) * Map::kSize + x + dx;
			if (map.speedPercent(x + dx, y + dy, move, climbs, water) == 0 || seen[n]) continue;
			seen[n] = 1;
			queue.push_back(n);
		}
	}
	for (int i = 0; i < 4; ++i) found[i] = seen[map.starts[i].y.floor() * Map::kSize + map.starts[i].x.floor()] != 0;
	return static_cast<int>(queue.size());
}

static void testSeabed(Seabed kind, const char* name)
{
	int connected = 0;
	int split = 0;
	double flooded = 0;
	double cliffs = 0;
	double rich = 0;
	double safe = 0;
	double least = 1e9;
	bool symmetric = true;
	constexpr int kSeeds = 40;
	for (int seed = 1; seed <= kSeeds; ++seed)
	{
		Map map;
		map.generate(seed, kind);
		bool ebb[4];
		bool flood[4];
		reach(map, Move::Track, false, kLowWater, ebb);
		reach(map, Move::Track, false, kHighWater, flood);
		connected += ebb[1] && ebb[2] && ebb[3];
		split += !(flood[1] && flood[2] && flood[3]);
		double all = 0;
		for (const Cell& c : map.cells)
		{
			flooded += c.height < kHighWater;
			cliffs += c.cliff;
			(c.height < kHighWater ? rich : safe) += c.halcite;
			all += c.halcite;
		}
		least = std::min(least, all);
		for (int y = 0; y < Map::kSize; ++y)
			for (int x = 0; x < Map::kSize; ++x)
			{
				const Cell& here = map.at(x, y);
				const Cell& turned = map.at(Map::kSize - 1 - y, x);
				symmetric = symmetric && here.height == turned.height && here.halcite == turned.halcite && here.cliff == turned.cliff;
			}
	}
	const double cells = 1.0 * kSeeds * Map::kSize * Map::kSize;
	std::printf("      %s: %d of %d seeds are cut apart by the flood, %.0f%% floods, %.0f%% is cliff, halcite %.0f on flats and %.0f on dry ground, at least %.0f\n", name, split, kSeeds, 100 * flooded / cells, 100 * cliffs / cells, rich / kSeeds, safe / kSeeds, least);
	check(connected == kSeeds, "tanks can reach every base at ebb", connected);
	check(flooded / cells > 0.3 && flooded / cells < 0.85, "share of the map that floods", flooded / cells);
	check(cliffs / cells > 0.01 && cliffs / cells < 0.22, "share of the map that is cliff", cliffs / cells);
	check(symmetric, "every corner is the same");
	check(rich > safe * 1.3, "most halcite is on ground that floods", rich / (safe + 1));

	Map map;
	map.generate(7, kind);
	for (int y = 0; y < Map::kSize; y += 4)
	{
		std::string line = "      ";
		for (int x = 0; x < Map::kSize; x += 2)
		{
			const Cell& c = map.at(x, y);
			char mark = c.cliff ? '#' : c.halcite > 0 ? '*' : c.height < kHighWater ? '~' : '.';
			for (const Vec& s : map.starts)
				if (std::abs(s.x.floor() - x) < 2 && std::abs(s.y.floor() - y) < 3) mark = '@';
			line += mark;
		}
		std::puts(line.c_str());
	}
}

void testMap()
{
	testSeabed(Seabed::Channel, "The Old Channel");
	testSeabed(Seabed::Fleet, "Stranded Fleet");
	testSeabed(Seabed::Steps, "Coral Steps");
	testSeabed(Seabed::Narrows, "The Narrows");
	testSeabed(Seabed::Lighthouse, "Lighthouse Shelf");

	check(tideAt(0).phase == TidePhase::Ebb && tideAt(0).level == kLowWater, "matches start at ebb");
	check(tideAt(secs(180)).phase == TidePhase::Flood && tideAt(secs(180)).level == kHighWater, "the flood arrives after three minutes");
	check(tideAt(secs(255)).phase == TidePhase::Ebb, "and is gone by 4:15");
}

void testRules()
{
	std::set<std::string> ids;
	for (int f = 0; f < static_cast<int>(Faction::Count); ++f)
	{
		int count = 0;
		int harvesters = 0;
		int antiAir = 0;
		int capital = 0;
		int cost = 0;
		for (const UnitDef& u : allUnits())
		{
			if (static_cast<int>(u.faction) != f) continue;
			++count;
			cost += u.cost;
			harvesters += (u.traits & Harvests) != 0;
			antiAir += u.weapon.air;
			capital += u.tier == 3;
			ids.insert(u.id);
		}
		int paths = 0;
		int powers = 0;
		for (const PathDef& p : allPaths())
		{
			if (static_cast<int>(p.faction) != f) continue;
			++paths;
			powers += p.steps[2].power != Power::None;
		}
		const char* name = factionDef(static_cast<Faction>(f)).name;
		std::printf("      %-17s %d units (whole roster costs %d), %d paths, %d signature powers\n", name, count, cost, paths, powers);
		check(count == 9 && harvesters == 1 && antiAir >= 3 && capital == 1 && paths == 3 && powers == 3, name);
	}
	check(ids.size() == allUnits().size(), "every unit id is unique", static_cast<double>(ids.size()));
}
