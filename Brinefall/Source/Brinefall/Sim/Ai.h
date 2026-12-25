// A computer player. It sees the match through the same commands a person would use.
#pragma once

#include "World.h"

namespace brine
{

enum class Skill : uint8_t { Easy, Normal, Hard };

class Ai
{
public:
	Ai(int player, Skill skill, uint64_t seed) : me(player), skill(skill), rng(seed * 31 + player * 1009 + 5) {}
	void think(const World& world, std::vector<Command>& out);

private:
	bool rescue(const World& world, std::vector<Command>& out);
	void build(const World& world, std::vector<Command>& out, bool ruined);
	void train(const World& world, std::vector<Command>& out);
	void fight(const World& world, std::vector<Command>& out);
	void usePower(const World& world, std::vector<Command>& out);

	int me;
	Skill skill;
	Rng rng;
	int wave = 0;
	int victim = -1;
	int saving = 0; // Price of the next building it wants.
	int marched = -10000; // When the last attack set off.
	bool besieged = false;
};

} // namespace brine
