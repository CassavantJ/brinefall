#include "Game/BrineSave.h"

#include "Game/BrineText.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/BufferArchive.h"
#include "Serialization/MemoryReader.h"
#include "Sim/Ai.h"

namespace
{

constexpr uint32 kKind = 0x42535631;

FString Folder() { return FPaths::ProjectSavedDir() / TEXT("SaveGames"); }

} // namespace

void BrineSave::Carry(FArchive& Ar, FBrineSetup& Setup)
{
	uint8 Seabed = static_cast<uint8>(Setup.Seabed);
	Ar << Setup.Seed << Seabed;
	if (Seabed >= static_cast<uint8>(brine::Seabed::Count)) Ar.SetError();
	else Setup.Seabed = static_cast<brine::Seabed>(Seabed);
	for (int32 i = 0; i < brine::kPlayers; ++i)
	{
		uint8 Faction = static_cast<uint8>(Setup.Factions[i]);
		Ar << Faction << Setup.Skill[i];
		if (Faction >= static_cast<uint8>(brine::Faction::Count) || Setup.Skill[i] < FBrineSetup::Empty || Setup.Skill[i] > 2)
		{
			Ar.SetError();
			return;
		}
		Setup.Factions[i] = static_cast<brine::Faction>(Faction);
	}
}

void BrineSave::Carry(FArchive& Ar, brine::Command& Command)
{
	uint8 Kind = static_cast<uint8>(Command.kind);
	uint8 Order = static_cast<uint8>(Command.order);
	int32 What = Command.what;
	int64 X = Command.at.x.raw;
	int64 Y = Command.at.y.raw;
	uint32 Target = Command.target;
	uint16 Count = static_cast<uint16>(FMath::Min<size_t>(Command.units.size(), 1000));
	Ar << Command.player << Kind << Order << What << X << Y << Target << Count;
	if (Ar.IsLoading())
	{
		if (Ar.IsError() || Count > 1000)
		{
			Ar.SetError();
			return;
		}
		Command.kind = static_cast<brine::CommandKind>(Kind);
		Command.order = static_cast<brine::Order>(Order);
		Command.what = What;
		Command.at = {brine::Fix::fromRaw(X), brine::Fix::fromRaw(Y)};
		Command.target = static_cast<brine::Id>(Target);
		Command.units.resize(Count);
	}
	for (int32 i = 0; i < Count && !Ar.IsError(); ++i)
	{
		uint32 Id = Command.units[i];
		Ar << Id;
		Command.units[i] = static_cast<brine::Id>(Id);
	}
}

uint64 BrineSave::Rules()
{
	static const uint64 Mark = [] {
		// Two minutes between computer players touches enough of the rules to notice a change in them.
		const brine::Faction Factions[] = {brine::Faction::Meridian, brine::Faction::Kharsa, brine::Faction::Orchard, brine::Faction::Boreal};
		uint64 Sum = 1;
		for (int32 Seabed = 0; Seabed < static_cast<int32>(brine::Seabed::Count); ++Seabed)
		{
			brine::World World(3, Factions, static_cast<brine::Seabed>(Seabed));
			std::vector<brine::Ai> Computers;
			for (int32 i = 0; i < brine::kPlayers; ++i) Computers.emplace_back(i, brine::Skill::Hard, 3);
			std::vector<brine::Command> Commands;
			for (int32 i = 0; i < brine::secs(120); ++i)
			{
				Commands.clear();
				for (brine::Ai& Computer : Computers) Computer.think(World, Commands);
				World.step(Commands);
			}
			Sum = Sum * 1099511628211ull ^ World.hash();
		}
		// Nobody sees the great units in two minutes, so their numbers count by themselves.
		for (const brine::UnitDef& Def : brine::allUnits())
			for (const int32 Number : {Def.cost, Def.health, Def.buildTicks, Def.speed.raw, Def.radius.raw, Def.weapon.damage, Def.weapon.cooldown, Def.weapon.range.raw})
				Sum = Sum * 1099511628211ull ^ static_cast<uint64>(Number);
		return Sum;
	}();
	return Mark;
}

bool BrineSave::Write(const ABrineMatch& Match, const FString& Name)
{
	FBufferArchive Out;
	uint32 Kind = kKind;
	uint64 Version = Rules();
	FBrineSetup Setup = Match.Setup;
	const int32 Seconds = Match.Sim->tick / brine::kTicksPerSecond;
	FString Title = FString::Printf(TEXT("%s, %s, %d:%02d"), Setup.Me >= 0 ? *BrineText::Name(brine::factionDef(Setup.Factions[Setup.Me]).name) : TEXT("Watching"), BrineText::Seabeds[static_cast<int32>(Setup.Seabed)][0], Seconds / 60, Seconds % 60);
	int32 Ticks = Match.Sim->tick;
	uint64 Hash = Match.Sim->hash();
	int32 Count = Match.Past.Num();
	Out << Kind << Version << Title;
	Carry(Out, Setup);
	Out << Setup.Me << Ticks << Hash << Count;
	for (const FBrinePast& Turn : Match.Past)
	{
		FBrinePast Copy = Turn;
		int32 Orders = static_cast<int32>(Copy.Orders.size());
		Out << Copy.Tick << Copy.Left << Orders;
		for (brine::Command& Command : Copy.Orders) Carry(Out, Command);
	}
	return FFileHelper::SaveArrayToFile(Out, *(Folder() / Name + TEXT(".brine")));
}

TArray<BrineSave::FEntry> BrineSave::List()
{
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(Folder() / TEXT("*.brine")), true, false);
	TArray<FEntry> Out;
	for (const FString& File : Files)
	{
		const FString Path = Folder() / File;
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Path, FILEREAD_Silent)) continue;
		FMemoryReader Ar(Bytes);
		uint32 Kind = 0;
		uint64 Version = 0;
		FEntry Entry;
		Ar << Kind << Version << Entry.Title;
		if (Ar.IsError() || Kind != kKind) continue;
		Entry.File = Path;
		Entry.When = IFileManager::Get().GetTimeStamp(*Path) + (FDateTime::Now() - FDateTime::UtcNow());
		Entry.bPlayable = Version == Rules();
		Out.Add(Entry);
	}
	Out.Sort([](const FEntry& A, const FEntry& B) { return A.When > B.When; });
	return Out;
}

bool BrineSave::Read(const FString& File, FBrineSetup& Setup)
{
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *File, FILEREAD_Silent)) return false;
	FMemoryReader Ar(Bytes);
	uint32 Kind = 0;
	uint64 Version = 0;
	FString Title;
	int32 Count = 0;
	Ar << Kind << Version << Title;
	if (Ar.IsError() || Kind != kKind || Version != Rules()) return false;
	Setup = FBrineSetup();
	Carry(Ar, Setup);
	Ar << Setup.Me << Setup.ResumeTick << Setup.ResumeHash << Count;
	if (Ar.IsError() || Setup.Me < INDEX_NONE || Setup.Me >= brine::kPlayers || Setup.ResumeTick < 0 || Setup.ResumeTick > brine::secs(60 * 60 * 10)) return false;
	for (int32 i = 0; i < Count && !Ar.IsError(); ++i)
	{
		FBrinePast Turn;
		int32 Orders = 0;
		Ar << Turn.Tick << Turn.Left << Orders;
		for (int32 j = 0; j < Orders && !Ar.IsError(); ++j)
		{
			brine::Command Command;
			Carry(Ar, Command);
			Turn.Orders.push_back(MoveTemp(Command));
		}
		Setup.Past.Add(MoveTemp(Turn));
	}
	return !Ar.IsError();
}
