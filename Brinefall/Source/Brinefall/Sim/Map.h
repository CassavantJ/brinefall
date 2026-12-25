// The ground and the tide that covers part of it.
#pragma once

#include "Rules.h"

#include <vector>

namespace brine
{

enum class TidePhase : uint8_t { Ebb, Warning, Flood, Drain };

struct Tide
{
	TidePhase phase;
	int ticksLeft; // Until the next phase.
	Fix level;     // Height of the water in metres.
};

constexpr Fix kLowWater = Fix(-6);
constexpr Fix kHighWater = Fix::ratio(3, 2);
constexpr Fix kDeep = Fix(1);

Tide tideAt(int tick);
/** True once it's time to stop heading for low ground: from 20 seconds before the water moves until it leaves. */
bool floodComing(int tick);

/** The kinds of seabed to fight over. Each has endless variations, one to a seed. */
enum class Seabed : uint8_t { Channel, Fleet, Steps, Narrows, Lighthouse, Count };

/** Something large that stands in the way and never moves. */
struct Landmark
{
	enum Kind : uint8_t { Wreck, Tower } kind;
	Vec at;
	uint8_t turns; // Quarter turns from lying along x.
};

struct Cell
{
	Fix height; // Metres.
	int16_t halcite = 0;
	int16_t halciteMax = 0;
	bool cliff = false;
	bool frozen = false; // Solid ice, so the tide doesn't matter here.
	uint16_t structure = 0; // Id of the structure standing here, or 0.
};

class Map
{
public:
	static constexpr int kSize = 128;

	/** Four-player seabed, the same from every corner, on which tanks can reach every base at ebb. */
	void generate(uint64_t seed, Seabed kind = Seabed::Channel);

	static bool inside(int x, int y) { return x >= 0 && y >= 0 && x < kSize && y < kSize; }
	Cell& at(int x, int y) { return cells[static_cast<size_t>(y) * kSize + x]; }
	const Cell& at(int x, int y) const { return cells[static_cast<size_t>(y) * kSize + x]; }

	/** How fast something can cross a cell, in percent. 0 means it can't. */
	int speedPercent(int x, int y, Move move, bool climbs, Fix water) const;

	/** Exposes new halcite where the tide stood. Called once as the water leaves. */
	void regrow();

	std::vector<Cell> cells;
	Vec starts[4];
	std::vector<Landmark> landmarks;

private:
	void shape(uint64_t seed, Seabed kind);
	bool joined() const;
	void addField(int x, int y, int radius, int amount);
	/** Four of them, one to each quarter, blocking the cells they lie on. */
	void addWreck(int x, int y);
};

} // namespace brine
