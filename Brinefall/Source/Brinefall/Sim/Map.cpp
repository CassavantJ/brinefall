#include "Map.h"

#include <algorithm>

namespace brine
{

namespace
{

constexpr int kPhaseTicks[] = {secs(150), secs(20), secs(70), secs(15)};
constexpr int kCycle = kPhaseTicks[0] + kPhaseTicks[1] + kPhaseTicks[2] + kPhaseTicks[3];

constexpr Fix ease(Fix t) { return t * t * (Fix(3) - Fix(2) * t); }
constexpr Fix lerp(Fix a, Fix b, Fix t) { return a + (b - a) * t; }

Fix lattice(uint64_t seed, int x, int y)
{
	Rng rng(seed + static_cast<uint64_t>(x + 4096) * 73856093ull + static_cast<uint64_t>(y + 4096) * 19349663ull);
	return Fix::fromRaw(rng.next() >> 16);
}

Fix noise(uint64_t seed, Fix x, Fix y)
{
	const int ix = x.floor();
	const int iy = y.floor();
	const Fix fx = ease(x - Fix(ix));
	const Fix fy = ease(y - Fix(iy));
	return lerp(lerp(lattice(seed, ix, iy), lattice(seed, ix + 1, iy), fx), lerp(lattice(seed, ix, iy + 1), lattice(seed, ix + 1, iy + 1), fx), fy);
}

Fix ground(uint64_t seed, int x, int y)
{
	Fix sum;
	Fix weight = Fix::ratio(1, 2);
	Fix scale = Fix::ratio(1, 22);
	for (int octave = 0; octave < 3; ++octave)
	{
		sum += noise(seed + octave * 977, Fix(x) * scale, Fix(y) * scale) * weight;
		weight *= Fix::ratio(1, 2);
		scale *= Fix(2);
	}
	return sum;
}

void quarterTurn(int& x, int& y)
{
	const int old = x;
	x = Map::kSize - 1 - y;
	y = old;
}

} // namespace

Tide tideAt(int tick)
{
	int t = tick % kCycle;
	int phase = 0;
	while (t >= kPhaseTicks[phase]) t -= kPhaseTicks[phase++];
	const Fix through = Fix::ratio(t, kPhaseTicks[phase]);
	Fix level = kLowWater;
	if (phase == 1) level = lerp(kLowWater, kHighWater, ease(through));
	if (phase == 2) level = kHighWater;
	if (phase == 3) level = lerp(kHighWater, kLowWater, ease(through));
	return {static_cast<TidePhase>(phase), kPhaseTicks[phase] - t, level};
}

bool floodComing(int tick)
{
	const Tide t = tideAt(tick);
	return t.phase == TidePhase::Warning || t.phase == TidePhase::Flood || (t.phase == TidePhase::Ebb && t.ticksLeft <= secs(20));
}

void Map::generate(uint64_t seed, Seabed kind)
{
	// Now and then the cliffs close a base in. Then the next variation is used instead.
	for (int again = 0; again < 20; ++again)
	{
		shape(seed + static_cast<uint64_t>(again) * 1000003, kind);
		if (joined()) return;
	}
}

bool Map::joined() const
{
	std::vector<char> seen(cells.size(), 0);
	std::vector<int> queue{starts[0].y.floor() * kSize + starts[0].x.floor()};
	seen[queue[0]] = 1;
	for (size_t i = 0; i < queue.size(); ++i)
	{
		const int x = queue[i] % kSize;
		const int y = queue[i] / kSize;
		for (const auto& [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}})
		{
			const int n = (y + dy) * kSize + x + dx;
			if (speedPercent(x + dx, y + dy, Move::Track, false, kLowWater) == 0 || seen[n]) continue;
			seen[n] = 1;
			queue.push_back(n);
		}
	}
	return std::all_of(std::begin(starts), std::end(starts), [&](Vec s) { return seen[s.y.floor() * kSize + s.x.floor()] != 0; });
}

void Map::shape(uint64_t seed, Seabed kind)
{
	cells.assign(static_cast<size_t>(kSize) * kSize, Cell{});
	landmarks.clear();
	// How much the ground rolls, how high it lies, and how much of it is ramp rather than cliff.
	struct Shape
	{
		Fix swing;
		Fix lift;
		Fix ramps;
	};
	static constexpr Shape kShapes[] = {
		{Fix(44), Fix::ratio(6, 5), Fix::ratio(41, 100)},
		{Fix(24), Fix::ratio(-1, 5), Fix::ratio(34, 100)},
		{Fix(36), Fix::ratio(4, 5), Fix::ratio(42, 100)},
		{Fix(34), Fix::ratio(1, 2), Fix::ratio(38, 100)},
		{Fix(30), Fix::ratio(4, 5), Fix::ratio(39, 100)},
	};
	const Shape& form = kShapes[static_cast<int>(kind)];
	// 1 at the first distance and beyond, 0 at the second.
	const auto fade = [](Fix at, Fix one, Fix none) { return ease(clamp((none - at) / (none - one), 0, 1)); };
	constexpr int kStart = 22;
	const Fix centre = Fix(kSize / 2);
	{
		int x = kStart;
		int y = kStart;
		for (Vec& start : starts)
		{
			start = {Fix(x), Fix(y)};
			// Bases sit on the corner between four cells, so this turns points rather than cells.
			const int old = x;
			x = kSize - y;
			y = old;
		}
	}

	for (int y = 0; y < kSize; ++y)
	{
		for (int x = 0; x < kSize; ++x)
		{
			// Averaging the four rotations makes every corner identical, with no seams.
			Fix sum;
			Fix slope;
			int rx = x;
			int ry = y;
			for (int turn = 0; turn < 4; ++turn)
			{
				sum += ground(seed, rx, ry);
				slope += ground(seed + 5003, rx, ry);
				quarterTurn(rx, ry);
			}
			Fix height = (sum / Fix(4) - Fix::ratio(7, 16)) * form.swing + form.lift;
			slope = slope / Fix(4);

			const Vec here{Fix(x) + Fix::ratio(1, 2), Fix(y) + Fix::ratio(1, 2)};
			const Fix out = length(here - Vec{centre, centre});
			// How far it is to the nearer of the two lines that quarter the map.
			const Fix side = fmin(fabs(here.x - centre), fabs(here.y - centre));
			const Fix along = fmax(fabs(here.x - centre), fabs(here.y - centre));
			Fix ramp = ease(clamp((slope - form.ramps) / Fix::ratio(4, 100), 0, 1));
			switch (kind)
			{
			case Seabed::Fleet:
				// Wide flats that nearly all drown.
				height -= fade(out, Fix(10), Fix(46));
				break;
			case Seabed::Steps:
				// Terraces that climb to a dry crown, with a straight way up from each side.
				height += fade(out, Fix(12), Fix(42)) * Fix(5);
				ramp = fmax(ramp, fade(side, Fix(3), Fix(6)));
				break;
			case Seabed::Narrows:
			{
				// Ridges wall the quarters off, but for two passes in each and the middle.
				const Fix gap = fmax(fade(out, Fix(9), Fix(14)), fmax(fade(fabs(along - Fix(25)), Fix(3), Fix(6)), fade(fabs(along - Fix(47)), Fix(4), Fix(7))));
				const Fix wander = (slope - Fix::ratio(7, 16)) * Fix(14);
				height += fade(fabs(side + wander), Fix(1), Fix(5)) * (Fix(1) - gap) * Fix(7);
				ramp = fmax(ramp, gap);
				break;
			}
			case Seabed::Lighthouse:
				// A dry rim round a deep basin, and one island in it with a causeway from each side.
				height += fade(Fix(100) - out, Fix(46), Fix(56)) * Fix(1);
				height = lerp(height, Fix(-3) + slope * Fix(2), fade(out, Fix(26), Fix(42)));
				height = lerp(height, Fix::ratio(9, 2), fade(out, Fix(7), Fix(19)));
				ramp = fmax(ramp, fade(side, Fix(3), Fix(6)));
				break;
			default:
				// The middle of the map is the old deep channel.
				height -= fade(out, Fix(0), Fix(44)) * Fix(3);
				break;
			}

			// Old shorelines: the bed steps down in cliffs, except where a second noise leaves ramps.
			const Fix shelf = height / Fix(3);
			const Fix base = Fix(shelf.floor());
			const Fix stepped = (base + ease(clamp((shelf - base - Fix::ratio(38, 100)) / Fix::ratio(24, 100), 0, 1))) * Fix(3);
			height = lerp(stepped, height, ramp);

			// Every player starts on a level shelf that never floods.
			for (const Vec& start : starts)
			{
				const Fix away = length(here - start);
				height = lerp(Fix(4), height, ease(clamp((away - Fix(12)) / Fix(12), 0, 1)));
			}
			at(x, y).height = clamp(height, Fix(-5), Fix(9));
		}
	}

	for (int y = 0; y < kSize; ++y)
	{
		for (int x = 0; x < kSize; ++x)
		{
			Fix steepest;
			for (const auto& [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}})
				if (inside(x + dx, y + dy)) steepest = fmax(steepest, fabs(at(x + dx, y + dy).height - at(x, y).height));
			at(x, y).cliff = steepest > tenths(11);
		}
	}

	std::vector<std::pair<int, int>> fields;
	if (kind == Seabed::Fleet)
	{
		// Hulls on open ground: the only cover there is.
		Rng roll(seed * 31 + 5);
		for (int n = 0, tries = 0; n < 4 && tries < 200; ++tries)
		{
			const int x = 14 + roll.below(kSize / 2 - 16);
			const int y = 14 + roll.below(kSize / 2 - 16);
			const Vec spot{Fix(x), Fix(y)};
			const bool taken = std::any_of(landmarks.begin(), landmarks.end(), [&](const Landmark& l) { return within(spot, l.at, Fix(15)); });
			if (taken || within(spot, starts[0], Fix(19)) || at(x, y).cliff || fabs(at(x + 5, y).height - at(x - 5, y).height) > Fix(2)) continue;
			addWreck(x, y);
			++n;
		}
	}
	if (kind == Seabed::Lighthouse)
	{
		landmarks.push_back({Landmark::Tower, {centre, centre}, 0});
		for (int y = kSize / 2 - 2; y < kSize / 2 + 2; ++y)
			for (int x = kSize / 2 - 2; x < kSize / 2 + 2; ++x) at(x, y).cliff = true;
	}

	// A safe field by each base, then two rich ones on the lowest ground in each quarter.
	addField(kStart + 9, kStart - 4, 3, 300);
	const auto remember = [&](int x, int y) {
		for (int turn = 0; turn < 4; ++turn)
		{
			fields.push_back({x, y});
			quarterTurn(x, y);
		}
	};
	remember(kStart + 9, kStart - 4);
	if (kind == Seabed::Steps || kind == Seabed::Lighthouse)
	{
		// The high ground in the middle holds a dry field that everyone wants.
		const int near = kSize / 2 - (kind == Seabed::Steps ? 5 : 6);
		addField(near, near, 3, 700);
		remember(near, near);
	}
	for (int n = 0; n < 2; ++n)
	{
		std::pair<int, int> best{-1, -1};
		for (int y = 8; y < kSize / 2; ++y)
		{
			for (int x = 8; x < kSize / 2; ++x)
			{
				const bool nearBase = within({Fix(x), Fix(y)}, starts[0], Fix(22));
				const bool crowded = std::any_of(fields.begin(), fields.end(), [&](const auto& f) { return within({Fix(x), Fix(y)}, {Fix(f.first), Fix(f.second)}, Fix(17)); });
				const bool middle = within({Fix(x), Fix(y)}, {centre, centre}, Fix(13));
				const bool blocked = std::any_of(landmarks.begin(), landmarks.end(), [&](const Landmark& l) { return within({Fix(x), Fix(y)}, l.at, Fix(10)); });
				if (nearBase || crowded || middle || blocked || at(x, y).cliff) continue;
				if (best.first < 0 || at(x, y).height < at(best.first, best.second).height) best = {x, y};
			}
		}
		if (best.first < 0) break;
		addField(best.first, best.second, 5, 600);
		remember(best.first, best.second);
	}
}

void Map::addWreck(int x, int y)
{
	for (int turn = 0; turn < 4; ++turn)
	{
		landmarks.push_back({Landmark::Wreck, {Fix(x) + Fix::ratio(1, 2), Fix(y) + Fix::ratio(1, 2)}, static_cast<uint8_t>(turn)});
		const int longX = turn % 2 == 0 ? 5 : 1;
		const int longY = turn % 2 == 0 ? 1 : 5;
		for (int dy = -longY; dy <= longY; ++dy)
			for (int dx = -longX; dx <= longX; ++dx)
				if (inside(x + dx, y + dy)) at(x + dx, y + dy).cliff = true;
		quarterTurn(x, y);
	}
}

void Map::addField(int x, int y, int radius, int amount)
{
	for (int turn = 0; turn < 4; ++turn)
	{
		for (int dy = -radius; dy <= radius; ++dy)
		{
			for (int dx = -radius; dx <= radius; ++dx)
			{
				const int d2 = dx * dx + dy * dy;
				if (d2 > radius * radius || !inside(x + dx, y + dy)) continue;
				Cell& cell = at(x + dx, y + dy);
				if (cell.cliff) continue;
				cell.halciteMax = std::max(cell.halciteMax, static_cast<int16_t>(amount * (2 * radius * radius - d2) / (2 * radius * radius)));
				cell.halcite = cell.halciteMax;
			}
		}
		quarterTurn(x, y);
	}
}

int Map::speedPercent(int x, int y, Move move, bool climbs, Fix water) const
{
	if (!inside(x, y)) return 0;
	if (move == Move::Air) return 100;
	const Cell& cell = at(x, y);
	if (cell.structure != 0) return 0;
	if (cell.cliff) return climbs ? 60 : 0;
	const Fix depth = cell.frozen ? Fix(0) : water - cell.height;
	if (depth <= Fix(0) || move == Move::Hover) return 100;
	if (move == Move::Walker) return depth > kDeep ? 65 : 85;
	return depth > kDeep ? 0 : 50;
}

void Map::regrow()
{
	for (Cell& cell : cells)
		if (cell.halciteMax > 0 && cell.height < kHighWater)
			cell.halcite = static_cast<int16_t>(std::min<int>(cell.halciteMax, cell.halcite + cell.halciteMax * 2 / 5));
}

} // namespace brine
