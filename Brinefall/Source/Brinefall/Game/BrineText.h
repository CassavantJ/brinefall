// What the interface says about units, buildings and powers. The rules never read this.
#pragma once

#include "CoreMinimal.h"
#include "Sim/World.h"

namespace BrineText
{

/** In the order of brine::Seabed: a name, and what to expect. */
inline const TCHAR* const Seabeds[][2] = {
	{TEXT("The Old Channel"), TEXT("Rolling ground round a deep channel. The middle drowns with every tide.")},
	{TEXT("Stranded Fleet"), TEXT("Wide, rich flats. Nearly all of it floods, and dead ships are the only cover.")},
	{TEXT("Coral Steps"), TEXT("Terraces climb to a dry crown with a field that everyone wants.")},
	{TEXT("The Narrows"), TEXT("Ridges wall the bases off. A few passes decide everything.")},
	{TEXT("Lighthouse Shelf"), TEXT("A dry rim, a deep basin, and one island in the middle of it.")},
};

/** "Chart House" to "a Chart House", "Observatory" to "an Observatory". "Crew Quarters" stays as it is. */
inline FString A(const FString& Name)
{
	if (Name.EndsWith(TEXT("s")) && !Name.EndsWith(TEXT("ss"))) return Name;
	return (Name.Len() > 0 && FString(TEXT("AEIOUaeiou")).Contains(Name.Left(1)) ? TEXT("an ") : TEXT("a ")) + Name;
}

/** Why a building can't stand where the mouse is. */
inline const TCHAR* Spot(brine::Spot Is)
{
	switch (Is)
	{
	case brine::Spot::NoMaker: return TEXT("Its workshop is gone");
	case brine::Spot::Edge: return TEXT("Too close to the edge");
	case brine::Spot::Crowded: return TEXT("Leave a lane between buildings");
	case brine::Spot::Cliff: return TEXT("The ground is too steep");
	case brine::Spot::Field: return TEXT("There's halcite here");
	case brine::Spot::Floods: return TEXT("This ground floods");
	case brine::Spot::Blocked: return TEXT("Units are in the way");
	case brine::Spot::Far: return TEXT("Too far from your base");
	default: return nullptr;
	}
}

inline const TCHAR* Unit(const brine::UnitDef& Def)
{
	struct FLine
	{
		const char* Id;
		const TCHAR* Text;
	};
	static const FLine Lines[] = {
		{"dredger", TEXT("Harvester. Skims halcite from any ground, wet or dry.")},
		{"warden", TEXT("Rifle infantry. Good against soldiers and aircraft.")},
		{"harpooner", TEXT("Anti-armour infantry. Each dart slows what it hits.")},
		{"tern", TEXT("Fast scout skiff. Marks targets, so everyone hits them harder.")},
		{"cutter", TEXT("Main hover tank. Quick, long ranged and thin skinned.")},
		{"lampship", TEXT("Long-range light gun. Must stop and unfold before it fires.")},
		{"petrel", TEXT("Drone carrier. Shoots shells and missiles out of the air.")},
		{"gannet", TEXT("Dive bomber. One heavy strike, then a long climb.")},
		{"breakwater", TEXT("Capital hovercraft. Shields everything behind it.")},
		{"ore_hod", TEXT("Harvester. Slow, and armoured like a tank.")},
		{"shiftworker", TEXT("Cheap infantry. Best in a crowd.")},
		{"rivetgun", TEXT("Two-person anti-armour gun. Must stop and set up.")},
		{"hod", TEXT("Salvage truck. Turns wrecks into halcite.")},
		{"anvil", TEXT("Main battle tank. Slow, steady and hard to stop.")},
		{"crucible", TEXT("Pours burning slag at short range. What it hits keeps burning.")},
		{"drop_forge", TEXT("Siege mortar. Outranges defences, helpless up close.")},
		{"bellows", TEXT("Armoured balloon gunship. Slow and very tough.")},
		{"old_mother", TEXT("Land-crawling furnace. Mends allies and crushes light vehicles.")},
		{"gatherer", TEXT("Harvester. Wades shallow water on its long legs.")},
		{"tender", TEXT("Infantry. Heals the allies around it.")},
		{"skitter", TEXT("Fast pack hunter. Weak alone, deadly in numbers.")},
		{"thornback", TEXT("Anti-armour beast. Its quills reach aircraft too.")},
		{"bramble", TEXT("Living tank. Heals on rootbed.")},
		{"sporecaster", TEXT("Artillery. Its clouds linger and block sight.")},
		{"burrower", TEXT("Carries eight infantry. Tunnels between patches of rootbed.")},
		{"mothwing", TEXT("Aircraft. Sheds a cloud that hides the ground beneath it.")},
		{"elder", TEXT("Towering walker. Wades any tide and leaves rootbed behind it.")},
		{"sledger", TEXT("Harvester. Walks through deep water.")},
		{"listener", TEXT("Infantry. Hears enemies through the fog while it stands still.")},
		{"knocker", TEXT("Anti-armour infantry. Its pulse reaches aircraft too.")},
		{"pathfinder", TEXT("Light walker. Climbs cliffs.")},
		{"strider", TEXT("Main walker. Wades shallow and deep water.")},
		{"choir", TEXT("Resonance battery. Three close together strike as one.")},
		{"hush", TEXT("Jammer. Hides allies nearby and silences enemy abilities.")},
		{"whiteout", TEXT("Aircraft. Lays a freezing fog that slows and blinds.")},
		{"bell", TEXT("Great tripod. Its toll stuns everything close by, friends too.")},
	};
	for (const FLine& Line : Lines)
		if (FCStringAnsi::Strcmp(Line.Id, Def.id) == 0) return Line.Text;
	return TEXT("");
}

inline const TCHAR* Building(brine::Role Role)
{
	switch (Role)
	{
	case brine::Role::Headquarters: return TEXT("The heart of the base.");
	case brine::Role::Generator: return TEXT("Makes charge. Without enough, production slows and defences stop.");
	case brine::Role::Refinery: return TEXT("Turns halcite into credits, and comes with a harvester.");
	case brine::Role::Barracks: return TEXT("Trains infantry.");
	case brine::Role::Factory: return TEXT("Builds vehicles.");
	case brine::Role::Airfield: return TEXT("Builds aircraft.");
	case brine::Role::Station: return TEXT("Opens better units and the choice of an upgrade path.");
	case brine::Role::Citadel: return TEXT("Opens the capital unit and the last step of your path.");
	case brine::Role::Turret: return TEXT("Defence against ground units.");
	case brine::Role::FlakTurret: return TEXT("Defence against aircraft.");
	default: return TEXT("");
	}
}

struct FPower
{
	const TCHAR* Name;
	const TCHAR* Text;
	const TCHAR* Warning; // What everyone hears when it's used.
	bool bAimed;
	float Radius; // Cells, for the marker.
};

inline FPower Power(brine::Power Which)
{
	switch (Which)
	{
	case brine::Power::Slipstream: return {TEXT("Slipstream"), TEXT("Your whole army moves far faster for 12 seconds."), TEXT("A Meridian fleet is running fast"), false, 0};
	case brine::Power::Noon: return {TEXT("Noon"), TEXT("A column of focused sunlight burns whatever it touches."), TEXT("The sun is being focused"), true, 2.2f};
	case brine::Power::Seawall: return {TEXT("Seawall"), TEXT("Raises a wall of water that stops every shell for 22 seconds."), TEXT("A seawall has gone up"), true, 8};
	case brine::Power::AllHands: return {TEXT("All Hands"), TEXT("Ten Shiftworkers and three Rivetgun Teams arrive at once."), TEXT("Every Kharsa crew is on shift"), true, 3};
	case brine::Power::Tapping: return {TEXT("Tapping"), TEXT("Molten slag pours in a line away from your base."), TEXT("A Kharsa furnace has been tapped"), true, 2};
	case brine::Power::ScrapTitan: return {TEXT("Scrap Titan"), TEXT("Raises an Old Mother. Wrecks nearby make it stronger."), TEXT("Something is moving in the wreckage"), true, 9};
	case brine::Power::Overgrowth: return {TEXT("Overgrowth"), TEXT("Rootbed bursts from the ground anywhere you can see."), TEXT("The ground is growing"), true, 8};
	case brine::Power::Heartwood: return {TEXT("Heartwood"), TEXT("Your buildings mend and can't be harmed for 16 seconds."), TEXT("The Orchard has hardened"), false, 0};
	case brine::Power::RedBloom: return {TEXT("Red Bloom"), TEXT("A spore storm eats at everything inside it."), TEXT("A red bloom is opening"), true, 6};
	case brine::Power::StandingWave: return {TEXT("Standing Wave"), TEXT("Sound builds for three seconds, then brings buildings down."), TEXT("A standing wave is building"), true, 6};
	case brine::Power::Vanish: return {TEXT("Vanish"), TEXT("Your whole army can't be seen for 20 seconds."), TEXT("A Boreal army has gone silent"), false, 0};
	case brine::Power::DeepFrost: return {TEXT("Deep Frost"), TEXT("Freezes water solid for 50 seconds, and slows whoever is there."), TEXT("The water is freezing"), true, 10};
	default: return {TEXT(""), TEXT(""), TEXT(""), false, 0};
	}
}

/** Turns an upgrade's effects into words: "Vehicles: +14% health". */
inline FString Step(const brine::PathStep& Step)
{
	static const TCHAR* Whos[] = {TEXT("Everything"), TEXT("Infantry"), TEXT("Vehicles"), TEXT("Aircraft"), TEXT("Buildings"), TEXT("Harvesters")};
	static const TCHAR* Stats[] = {TEXT("speed"), TEXT("damage"), TEXT("range"), TEXT("health"), TEXT("build time"), TEXT("cost"), TEXT("self-repair"), TEXT("sight"), TEXT("reload time"), TEXT("blast size"), TEXT("burning and slowing")};
	FString Out;
	for (const brine::Modifier& M : Step.effects)
	{
		if (M.percent == 0) continue;
		if (!Out.IsEmpty()) Out += TEXT("\n");
		if (M.stat == brine::Stat::Regen) Out += FString::Printf(TEXT("%s: repairs itself"), Whos[static_cast<int32>(M.who)]);
		else Out += FString::Printf(TEXT("%s: %+d%% %s"), Whos[static_cast<int32>(M.who)], M.percent, Stats[static_cast<int32>(M.stat)]);
	}
	return Out;
}

/** What a faction is called when there's little room. */
inline const TCHAR* Short(brine::Faction Side)
{
	static const TCHAR* const Names[] = {TEXT("Meridian"), TEXT("Kharsa"), TEXT("Orchard"), TEXT("Boreal"), TEXT("")};
	return Names[FMath::Min(static_cast<int32>(Side), 4)];
}

inline FString Name(const char* Text) { return FString(ANSI_TO_TCHAR(Text)); }

} // namespace BrineText
