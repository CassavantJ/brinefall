// Fixed-point numbers for the simulation. Floats can round differently from one processor to
// another, which would make online matches drift apart, so nothing in Sim/ uses them.
#pragma once

#include <compare>
#include <cstdint>

namespace brine
{

/** A number with 16 fractional bits: about -32768 to 32767 in steps of 1/65536. */
struct Fix
{
	int32_t raw = 0;

	constexpr Fix() = default;
	constexpr Fix(int value) : raw(value * 65536) {}

	static constexpr Fix fromRaw(int64_t raw)
	{
		Fix f;
		f.raw = static_cast<int32_t>(raw);
		return f;
	}
	/** num / den, for writing constants such as ratio(3, 4). */
	static constexpr Fix ratio(int64_t num, int64_t den) { return fromRaw(num * 65536 / den); }

	constexpr int floor() const { return raw >> 16; }
	constexpr int round() const { return (raw + 32768) >> 16; }
	/** For drawing and printing only. */
	constexpr double toDouble() const { return raw / 65536.0; }

	constexpr Fix operator-() const { return fromRaw(-static_cast<int64_t>(raw)); }
	constexpr Fix& operator+=(Fix b) { return *this = *this + b; }
	constexpr Fix& operator-=(Fix b) { return *this = *this - b; }
	constexpr Fix& operator*=(Fix b) { return *this = *this * b; }

	friend constexpr Fix operator+(Fix a, Fix b) { return fromRaw(static_cast<int64_t>(a.raw) + b.raw); }
	friend constexpr Fix operator-(Fix a, Fix b) { return fromRaw(static_cast<int64_t>(a.raw) - b.raw); }
	friend constexpr Fix operator*(Fix a, Fix b) { return fromRaw((static_cast<int64_t>(a.raw) * b.raw) >> 16); }
	friend constexpr Fix operator/(Fix a, Fix b) { return fromRaw(static_cast<int64_t>(a.raw) * 65536 / b.raw); }
	friend constexpr bool operator==(Fix a, Fix b) { return a.raw == b.raw; }
	friend constexpr auto operator<=>(Fix a, Fix b) { return a.raw <=> b.raw; }
};

constexpr Fix fmin(Fix a, Fix b) { return a < b ? a : b; }
constexpr Fix fmax(Fix a, Fix b) { return a > b ? a : b; }
constexpr Fix fabs(Fix a) { return a.raw < 0 ? -a : a; }
constexpr Fix clamp(Fix v, Fix lo, Fix hi) { return fmin(fmax(v, lo), hi); }

constexpr uint32_t isqrt(uint64_t v)
{
	uint64_t result = 0;
	uint64_t bit = 1ull << 62;
	while (bit > v) bit >>= 2;
	while (bit != 0)
	{
		if (v >= result + bit)
		{
			v -= result + bit;
			result = (result >> 1) + bit;
		}
		else
		{
			result >>= 1;
		}
		bit >>= 2;
	}
	return static_cast<uint32_t>(result);
}

constexpr Fix sqrt(Fix v) { return v.raw <= 0 ? Fix() : Fix::fromRaw(isqrt(static_cast<uint64_t>(v.raw) << 16)); }

/** An angle where 65536 is a full turn, so it wraps by itself. 0 points along +x, 16384 along +y. */
using Angle = uint16_t;

constexpr Angle degrees(int d) { return static_cast<Angle>(d * 65536 / 360); }

/** The shortest way round from a to b, negative for clockwise. */
constexpr int angleDelta(Angle a, Angle b) { return static_cast<int16_t>(static_cast<uint16_t>(b - a)); }

constexpr Fix sin(Angle a)
{
	const bool negative = a >= 32768;
	int64_t z = a & 32767;
	if (z > 16384) z = 32768 - z;
	z <<= 16; // The quarter turn as 0..1 with 30 fractional bits.
	const int64_t z2 = (z * z) >> 30;
	int64_t r = 85569706 - ((z2 * 5026953) >> 30);
	r = 693552313 - ((z2 * r) >> 30);
	r = 1686629713 - ((z2 * r) >> 30);
	r = (z * r) >> 30;
	const int64_t raw = (r + 8192) >> 14;
	return Fix::fromRaw(negative ? -raw : raw);
}

constexpr Fix cos(Angle a) { return sin(static_cast<Angle>(a + 16384)); }

struct Vec
{
	Fix x;
	Fix y;

	friend constexpr Vec operator+(Vec a, Vec b) { return {a.x + b.x, a.y + b.y}; }
	friend constexpr Vec operator-(Vec a, Vec b) { return {a.x - b.x, a.y - b.y}; }
	friend constexpr Vec operator*(Vec a, Fix s) { return {a.x * s, a.y * s}; }
	friend constexpr bool operator==(Vec a, Vec b) { return a.x == b.x && a.y == b.y; }
};

/** Squared length with 32 fractional bits. Compare it with squared() rather than taking roots. */
constexpr int64_t lengthSquared(Vec v)
{
	return static_cast<int64_t>(v.x.raw) * v.x.raw + static_cast<int64_t>(v.y.raw) * v.y.raw;
}
constexpr int64_t squared(Fix v) { return static_cast<int64_t>(v.raw) * v.raw; }
constexpr Fix length(Vec v) { return Fix::fromRaw(isqrt(static_cast<uint64_t>(lengthSquared(v)))); }
constexpr bool within(Vec a, Vec b, Fix range) { return lengthSquared(a - b) <= squared(range); }

constexpr Vec heading(Angle a) { return {cos(a), sin(a)}; }

/** The direction of a vector, good to about a quarter of a degree. */
constexpr Angle angleOf(Vec v)
{
	const int64_t ax = v.x.raw < 0 ? -static_cast<int64_t>(v.x.raw) : v.x.raw;
	const int64_t ay = v.y.raw < 0 ? -static_cast<int64_t>(v.y.raw) : v.y.raw;
	if (ax == 0 && ay == 0) return 0;
	const bool steep = ay > ax;
	const int64_t r = (steep ? ax : ay) * 65536 / (steep ? ay : ax);
	int64_t a = (r * (8192 + ((2847 * (65536 - r)) >> 16))) >> 16;
	if (steep) a = 16384 - a;
	if (v.x.raw < 0) a = 32768 - a;
	if (v.y.raw < 0) a = -a;
	return static_cast<Angle>(a);
}

/** Random numbers that every computer in a match draws in the same order. */
struct Rng
{
	uint64_t state = 1;

	explicit constexpr Rng(uint64_t seed = 1) : state(seed) {}

	constexpr uint32_t next()
	{
		state += 0x9E3779B97F4A7C15ull;
		uint64_t z = state;
		z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
		z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
		return static_cast<uint32_t>((z ^ (z >> 31)) >> 32);
	}
	/** 0 up to, but not including, n. */
	constexpr int below(int n) { return static_cast<int>((static_cast<uint64_t>(next()) * static_cast<uint32_t>(n)) >> 32); }
	constexpr Fix between(Fix lo, Fix hi) { return lo + Fix::fromRaw(static_cast<int64_t>(next() >> 16)) * (hi - lo); }
	constexpr bool chance(int percent) { return below(100) < percent; }
};

} // namespace brine
