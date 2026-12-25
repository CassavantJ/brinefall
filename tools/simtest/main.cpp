// Runs the simulation without Unreal: checks first, then (as they arrive) whole matches.
#include "Fix.h"
#include "Ai.h"
#include "Test.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

using namespace brine;

static int failures = 0;

void check(bool ok, const char* what, double value)
{
	if (!ok) ++failures;
	std::printf("%s  %s (%.6f)\n", ok ? "ok  " : "FAIL", what, value);
}

static void testMaths()
{
	const double tau = 6.283185307179586;
	double worstSin = 0;
	double worstAngle = 0;
	for (int a = 0; a < 65536; ++a)
	{
		const Angle angle = static_cast<Angle>(a);
		worstSin = std::fmax(worstSin, std::fabs(brine::sin(angle).toDouble() - std::sin(a * tau / 65536)));
		const Vec far = heading(angle) * Fix(40);
		worstAngle = std::fmax(worstAngle, std::fabs(angleDelta(angle, angleOf(far)) * 360.0 / 65536));
	}
	check(worstSin < 0.0002, "sine error", worstSin);
	check(worstAngle < 0.3, "direction error in degrees", worstAngle);

	double worstRoot = 0;
	for (int i = 1; i < 30000; i += 7)
		worstRoot = std::fmax(worstRoot, std::fabs(brine::sqrt(Fix(i)).toDouble() - std::sqrt(static_cast<double>(i))));
	check(worstRoot < 0.0001, "square root error", worstRoot);

	const Vec corner{Fix(200), Fix(200)};
	check(std::fabs(length(corner).toDouble() - 282.842712) < 0.001, "length across a whole map", length(corner).toDouble());
	check(Fix::ratio(-3, 2).floor() == -2, "negative numbers round down", Fix::ratio(-3, 2).floor());

	Rng a(42);
	Rng b(42);
	bool same = true;
	double sum = 0;
	for (int i = 0; i < 100000; ++i)
	{
		const int v = a.below(1000);
		same = same && v == b.below(1000) && v >= 0 && v < 1000;
		sum += v;
	}
	check(same, "the same seed gives the same numbers");
	check(std::fabs(sum / 100000 - 499.5) < 4, "random numbers are evenly spread", sum / 100000);
}

extern brine::Skill skillInMatches;

/** With no arguments, the quick checks. "matches 192" plays that many matches instead, with "easy" or "hard" after it if wanted. */
int main(int argc, char** argv)
{
	if (argc > 2 && std::strcmp(argv[1], "matches") == 0)
	{
		if (argc > 3) skillInMatches = std::strcmp(argv[3], "easy") == 0 ? brine::Skill::Easy : brine::Skill::Hard;
		testMatches(std::atoi(argv[2]));
	}
	else
	{
		testMaths();
		testRules();
		testMap();
		testPowers();
		testOrders();
	}
	std::printf("%d failed\n", failures);
	return failures == 0 ? 0 : 1;
}
