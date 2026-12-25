#include "View/BrineMatch.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "View/BrineEffects.h"
#include "View/BrineSound.h"

DEFINE_LOG_CATEGORY_STATIC(LogBrine, Log, All);

namespace
{

constexpr double kTickSeconds = 1.0 / brine::kTicksPerSecond;

/** A moving part of a model, and where it joins the part that carries it. */
struct FJoint
{
	const TCHAR* Asset;
	const TCHAR* Part;
	int32 Parent;
	FVector Offset;
	EMotion Kind;
	int32 Axis;
	float Amount;
	float Rate;
	float Phase;
};

const FJoint kJoints[] = {
#include "View/Joints.inl"
};

float Degrees(brine::Angle A) { return A * 360.0f / 65536.0f; }
double Cells(brine::Fix F) { return F.toDouble(); }

/** Models are true to life. Soldiers are drawn larger and vehicles smaller, so both read from above. */
double ScaleOf(const brine::UnitDef& Def) { return Def.kind == brine::UnitClass::Infantry ? 1.5 : 0.78; }

FString AssetName(const char* DisplayName) { return FString(ANSI_TO_TCHAR(DisplayName)).Replace(TEXT(" "), TEXT("")); }

/** Kicks out at once and eases back. */
float Kick(double Since)
{
	if (Since < 0 || Since > 0.55) return 0;
	return static_cast<float>(Since < 0.05 ? Since / 0.05 : FMath::Square(1 - (Since - 0.05) / 0.5));
}

} // namespace

ABrineMatch::ABrineMatch()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	// Low, warm sun from behind the player's left shoulder, so the sides that face the camera are lit.
	auto* Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(RootComponent);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetRelativeRotation(FRotator(-36, 58, 0));
	Sun->SetIntensity(8);
	Sun->SetLightColor(FLinearColor(1.0f, 0.95f, 0.88f)); // The air reddens it further.
	Sun->SetAtmosphereSunLight(true);

	auto* Air = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Air"));
	Air->SetupAttachment(RootComponent);

	auto* Sky = CreateDefaultSubobject<USkyLightComponent>(TEXT("Sky"));
	Sky->SetupAttachment(RootComponent);
	Sky->SetMobility(EComponentMobility::Movable);
	Sky->bRealTimeCapture = true;
	Sky->SetIntensity(7.0f);
	Sky->SetLightColor(FLinearColor(1.0f, 0.88f, 0.74f)); // Takes some of the blue out of the shadows.

	auto* Haze = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Haze"));
	Haze->SetupAttachment(RootComponent);
	Haze->SetFogDensity(0.004f);
	Haze->SetFogHeightFalloff(0.12f);

	Grade = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Grade"));
	Grade->SetupAttachment(RootComponent);
	Grade->bUnbound = true;
	FPostProcessSettings& Look = Grade->Settings;
	// A fixed exposure, so the picture doesn't pump as the camera passes over bright salt.
	Look.bOverride_AutoExposureMinBrightness = true;
	Look.bOverride_AutoExposureMaxBrightness = true;
	Look.AutoExposureMinBrightness = 0.4f;
	Look.AutoExposureMaxBrightness = 0.4f;
	Look.bOverride_AutoExposureBias = true;
	Look.AutoExposureBias = 0;
	FParse::Value(FCommandLine::Get(), TEXT("BrineExposure="), Look.AutoExposureBias);
	Look.bOverride_VignetteIntensity = true;
	Look.VignetteIntensity = 0.3f;
	Look.bOverride_BloomIntensity = true;
	Look.BloomIntensity = 0.5f;
	Look.bOverride_ColorContrast = true;
	Look.ColorContrast = FVector4(1.06, 1.06, 1.06, 1);
	Look.bOverride_ColorSaturation = true;
	Look.ColorSaturation = FVector4(1.0, 1.0, 1.0, 1);
	Look.bOverride_MotionBlurAmount = true;
	Look.MotionBlurAmount = 0.15f;

	Terrain = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Terrain"));
	Terrain->SetupAttachment(RootComponent);
	Water = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Water"));
	Water->SetupAttachment(RootComponent);
	Water->SetMobility(EComponentMobility::Movable);
	Water->SetCastShadow(false);
	Ghost = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ghost"));
	Ghost->SetupAttachment(RootComponent);
	Ghost->SetMobility(EComponentMobility::Movable);
	Ghost->SetCastShadow(false);
	Ghost->SetVisibility(false);
	Effects = CreateDefaultSubobject<UBrineEffects>(TEXT("Effects"));
}

void ABrineMatch::Begin(const FBrineSetup& NewSetup)
{
	Setup = NewSetup;
	int32 Warp = Setup.Warp;
	FParse::Value(FCommandLine::Get(), TEXT("BrineWarp="), Warp);
	bShowroom = FParse::Param(FCommandLine::Get(), TEXT("BrineShow"));

	int32 Kind = static_cast<int32>(Setup.Seabed);
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineMap="), Kind)) Setup.Seabed = static_cast<brine::Seabed>(FMath::Clamp(Kind, 0, static_cast<int32>(brine::Seabed::Count) - 1));
	brine::Faction Seats[brine::kPlayers];
	for (int32 i = 0; i < brine::kPlayers; ++i) Seats[i] = Setup.Skill[i] == FBrineSetup::Empty ? brine::Faction::Count : Setup.Factions[i];
	Sim = std::make_unique<brine::World>(Setup.Seed, Seats, Setup.Seabed);
	for (int32 i = 0; i < brine::kPlayers; ++i)
		if (Setup.Skill[i] >= 0) Computers.emplace_back(i, static_cast<brine::Skill>(Setup.Skill[i]), Setup.Seed);
	OutAt.Init(0, brine::kPlayers);
	SightNow.Init(0, brine::Map::kSize * brine::Map::kSize);
	Explored.Init(0, brine::Map::kSize * brine::Map::kSize);

	// For trying out the light without building again.
	float Strength = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineSky="), Strength)) FindComponentByClass<USkyLightComponent>()->SetIntensity(Strength);
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineSun="), Strength)) FindComponentByClass<UDirectionalLightComponent>()->SetIntensity(Strength);

	if (bShowroom)
	{
		// Every model on flat ground, for judging the art: buildings behind, units in front.
		brine::Cell Flat;
		Flat.height = brine::Fix(2);
		for (brine::Cell& C : Sim->map.cells) C = Flat;
		Sim->map.landmarks.clear();
		Sim->units.clear();
		Sim->structures.clear();
		Computers.clear();
		uint32 Id = 1;
		int32 Column[brine::kPlayers] = {};
		for (const brine::UnitDef& Def : brine::allUnits())
		{
			const int32 F = static_cast<int32>(Def.faction);
			brine::Unit U;
			U.id = Id++;
			U.def = &Def;
			U.owner = static_cast<uint8>(F);
			U.pos = U.last = U.goal = {brine::Fix(30 + F * 17), brine::Fix(20) + brine::tenths(45) * brine::Fix(Column[F]++)};
			U.health = Def.health;
			U.facing = brine::degrees(200);
			Sim->units.push_back(U);
		}
		for (int32 F = 0; F < brine::kPlayers; ++F)
		{
			int32 Y = 16;
			for (int32 R = 0; R < static_cast<int32>(brine::Role::Count); ++R)
			{
				brine::Structure S;
				S.id = Id++;
				S.role = static_cast<brine::Role>(R);
				S.owner = static_cast<uint8>(F);
				S.x = 35 + F * 17;
				S.y = Y;
				S.health = Sim->maxHealth(S);
				Sim->structures.push_back(S);
				Y += S.size() + 2;
			}
			Sim->players[F].faction = static_cast<brine::Faction>(F);
		}
	}

	BuildTerrain();
	BuildLooks();
	Effects->Prepare(this);
	for (int32 i = 0; i < Warp * brine::kTicksPerSecond && Sim->winner() < 0; ++i) StepSim();
	if (Setup.ResumeTick > 0)
	{
		const TArray<FBrinePast> Before = MoveTemp(Setup.Past);
		int32 Turn = 0;
		while (Sim->tick < Setup.ResumeTick)
		{
			if (Turn < Before.Num() && Before[Turn].Tick == Sim->tick)
			{
				Orders = Before[Turn].Orders;
				Replace(Before[Turn].Left);
				++Turn;
			}
			StepSim();
		}
		if (Sim->hash() != Setup.ResumeHash)
		{
			UE_LOG(LogBrine, Error, TEXT("The saved match didn't play out as it did before"));
		}
		else UE_LOG(LogBrine, Display, TEXT("The saved match is back at tick %d, exactly as it was"), Sim->tick);
		// People who aren't here any more are played by computers from now on.
		uint8 Missing = 0;
		for (int32 i = 0; i < brine::kPlayers; ++i)
			if (i != Setup.Me && Setup.Skill[i] == FBrineSetup::Person) Missing |= 1 << i;
		Replace(Missing);
		Setup.Past.Empty();
		Setup.ResumeTick = 0;
	}
	// For pictures and recordings of a battle: runs on until there is one this big.
	int32 Fight = 0;
	FParse::Value(FCommandLine::Get(), TEXT("BrineFight="), Fight);
	FVector2D Where;
	while (Fight > 0 && Sim->tick < 3000 * brine::kTicksPerSecond && Sim->winner() < 0 && Thickest(Where) < Fight)
		for (int32 i = 0; i < 10; ++i) StepSim();
	News.Reset();
	Effects->Clear();
	Husks.Reset();
	if (bShowroom) StepSim();
	BuildScenery();
	UpdateSight(10);
	UE_LOG(LogBrine, Display, TEXT("Match ready at %d s: %d units, %d structures"), Sim->tick / brine::kTicksPerSecond, static_cast<int32>(Sim->units.size()), static_cast<int32>(Sim->structures.size()));
}

void ABrineMatch::Send(brine::Command Command)
{
	if (Setup.Me < 0) return;
	Command.player = static_cast<uint8>(Setup.Me);
	if (Relay) Relay(MoveTemp(Command));
	else Orders.push_back(MoveTemp(Command));
}

void ABrineMatch::Replace(uint8 Seats)
{
	for (int32 i = 0; i < brine::kPlayers; ++i)
		if (Setup.Skill[i] != FBrineSetup::Person) Seats &= ~(1 << i);
	Seats &= ~Taken;
	if (Seats == 0) return;
	if (Past.IsEmpty() || Past.Last().Tick != Sim->tick) Past.Add({Sim->tick, 0, {}});
	Past.Last().Left |= Seats;
	for (int32 i = 0; i < brine::kPlayers; ++i)
		if (Seats & 1 << i)
		{
			// The setup keeps saying who began the match, so that a save starts the same way.
			Computers.emplace_back(i, brine::Skill::Normal, Setup.Seed);
			Taken |= 1 << i;
		}
}

bool ABrineMatch::StepSim()
{
	// For testing saves and play with others: a computer gives this seat's orders the way a person would.
	static const bool bAuto = FParse::Param(FCommandLine::Get(), TEXT("BrineAuto"));
	if (bAuto && Setup.Me >= 0 && Sim->tick != AutoTick && Sim->tick >= Setup.ResumeTick)
	{
		AutoTick = Sim->tick;
		if (!Auto) Auto = std::make_unique<brine::Ai>(Setup.Me, brine::Skill::Hard, 99);
		std::vector<brine::Command> Wishes;
		Auto->think(*Sim, Wishes);
		for (brine::Command& Wish : Wishes) Send(MoveTemp(Wish));
	}
	std::vector<brine::Command> Commands = std::exchange(Orders, {});
	if (NextTurn)
	{
		uint8 Left = 0;
		if (!NextTurn(Sim->tick, Sim->hash(), Commands, Left)) return false;
		Replace(Left);
	}
	if (!Commands.empty())
	{
		if (Past.IsEmpty() || Past.Last().Tick != Sim->tick) Past.Add({Sim->tick, 0, {}});
		Past.Last().Orders = Commands;
	}
	for (brine::Ai& Computer : Computers) Computer.think(*Sim, Commands);
	if (!bShowroom) Sim->step(Commands);
	Clock += kTickSeconds;
	for (const brine::Event& Event : Sim->events) Watch(Event);
	if (Sim->tick % brine::secs(5) == 0)
	{
		FWorth& Now = Worth.AddDefaulted_GetRef();
		for (const brine::Unit& U : Sim->units)
			if (U.def->weapon.damage > 0) Now.Of[U.owner] += U.def->cost;
	}

	// Units move between where they were and where they are, so 20 steps a second look smooth.
	TMap<uint32, FPose> Next;
	Next.Reserve(static_cast<int32>(Sim->units.size()));
	for (const brine::Unit& U : Sim->units)
	{
		if (U.aboard != 0 || U.under > 0) continue;
		const FPose* Old = Poses.Find(U.id);
		FPose Pose = Old ? *Old : FPose{};
		Pose.To = FVector2D(U.pos.x.toDouble(), U.pos.y.toDouble());
		Pose.YawTo = Degrees(U.facing);
		Pose.From = Old ? Old->To : Pose.To;
		Pose.YawFrom = Old ? Old->YawTo : Pose.YawTo;
		const float Went = static_cast<float>(FVector2D::Distance(Pose.From, Pose.To) * CellSize / 100.0 / ScaleOf(*U.def));
		// A model without a turret turns its whole body to shoot.
		const FLook& Look = UnitLooks[static_cast<int32>(U.def - brine::allUnits().data())];
		const bool bAiming = U.target != 0 && (Look.bAims || Went < 0.05f);
		if (!Look.bAims && bAiming) Pose.YawTo = Pose.YawFrom + FMath::Clamp(FMath::FindDeltaAngleDegrees(Pose.YawFrom, Degrees(U.aim)), -12.0f, 12.0f);
		const float Aim = bAiming ? Degrees(U.aim) : Pose.YawTo;
		Pose.AimFrom = Old ? Old->AimTo : Aim;
		Pose.AimTo = Pose.AimFrom + FMath::Clamp(FMath::FindDeltaAngleDegrees(Pose.AimFrom, Aim), -7.0f, 7.0f);
		Pose.WalkedFrom = Old ? Old->WalkedTo : 0;
		Pose.WalkedTo = Pose.WalkedFrom + Went;
		// Picks and scoops swing for as long as the load grows.
		if (U.cargo > Pose.Cargo && Clock - Pose.Fired > 0.9) Pose.Fired = Clock;
		Pose.Cargo = U.cargo;
		Next.Add(U.id, Pose);
	}
	Poses = MoveTemp(Next);
	for (const brine::Structure& S : Sim->structures)
	{
		if (brine::structureDef(S.role).weapon.damage == 0) continue;
		FPose& Pose = TowerPoses.FindOrAdd(S.id);
		Pose.AimFrom = Pose.AimTo;
		if (S.target != 0) Pose.AimTo += FMath::Clamp(FMath::FindDeltaAngleDegrees(Pose.AimTo, Degrees(S.aim)), -9.0f, 9.0f);
	}
	return true;
}

/** Turns something that happened into something to see. */
void ABrineMatch::Watch(const brine::Event& Event)
{
	News.Add(Event);
	if (News.Num() > 4000) News.RemoveAt(0, 2000);
	const FVector At = ToWorld(Event.at);
	const bool bSeen = Setup.Me < 0 || Sim->sees(Setup.Me, Event.at);
	const auto Lift = [&](brine::Id Id) {
		const brine::Unit* U = Sim->unit(Id);
		if (U && U->def->move == brine::Move::Air) return 1100.0;
		if (U) return UnitLooks[static_cast<int32>(U->def - brine::allUnits().data())].Height * 0.55;
		if (const brine::Structure* S = Sim->structure(Id)) return StructureHeight(*S) * 0.6;
		return 60.0;
	};
	if (Event.kind == brine::EventKind::PlayerOut) OutAt[Event.owner] = Sim->tick;
	switch (Event.kind)
	{
	case brine::EventKind::Fire:
	{
		if (FPose* Pose = Poses.Find(Event.source)) Pose->Fired = Clock;
		else if (Sim->structure(Event.source)) TowerPoses.FindOrAdd(Event.source).Fired = Clock;
		if (!bSeen && !(Setup.Me >= 0 && Sim->sees(Setup.Me, Event.from))) break;
		const brine::Unit* U = Sim->unit(Event.source);
		const double Reach = U ? Cells(U->def->radius) * CellSize * 1.05 : CellSize * 0.5;
		FVector From = ToWorld(Event.from) + FVector(0, 0, Lift(Event.source));
		const FVector To = At + FVector(0, 0, Lift(Event.target) * (Sim->structure(Event.target) ? 0.6 : 0.8));
		From += (To - From).GetSafeNormal2D() * Reach;
		Effects->Fire(From, To, *Event.weapon, static_cast<float>(Event.ticks * kTickSeconds), Event.what != 0);
		if (Sound) Sound->Fire(*Event.weapon, From);
		break;
	}
	case brine::EventKind::Hit:
		if (bSeen) Effects->Hit(At + FVector(0, 0, FMath::Min(Lift(Event.target) * 0.8, 1100.0)), At, *Event.weapon, Sim->structure(Event.target) != nullptr);
		if (bSeen && Sound) Sound->Hit(*Event.weapon, At, Sim->structure(Event.target) != nullptr);
		break;
	case brine::EventKind::UnitLost:
	{
		const FPose* Pose = Poses.Find(Event.source);
		const brine::UnitDef& Def = brine::allUnits()[Event.what];
		if (!Pose || !bSeen) break;
		FHusk Husk;
		Husk.Look = &UnitLooks[Event.what];
		Husk.Place = PlaceUnit(Def, *Pose, 1, Husk.Mood);
		Husk.Mood.Owner = Event.owner;
		Husk.Mood.Who = ++HuskCount | 0x80000000u;
		Husk.bBody = Def.kind == brine::UnitClass::Infantry && Def.move == brine::Move::Foot;
		Husk.bBuilding = false;
		Husk.Mood.Burnt = Husk.bBody ? 0.35f : 1;
		Husk.Mood.Toss = Husk.bBody ? -1 : 0;
		Husk.Since = Clock;
		Husk.Lasts = Husk.bBody ? 14 : 45;
		Husk.Fall = Def.move == brine::Move::Air ? Husk.Place.GetLocation().Z - At.Z : 0;
		Husks.Add(Husk);
		if (Sound) Sound->Play(Husk.bBody ? TEXT("Fall") : Def.cost >= 2000 ? TEXT("BoomLarge") : TEXT("BoomMiddle"), At, Husk.bBody ? 0.35f : 0.8f);
		if (Husk.bBody) Effects->Puff(Husk.Place.GetLocation(), 90, FLinearColor(0.32f, 0.27f, 0.2f), 3);
		else Effects->Blast(Husk.Place.GetLocation() + FVector(0, 0, 80), static_cast<float>(Cells(Def.radius) * CellSize * 2.4), Husk.Fall <= 0);
		break;
	}
	case brine::EventKind::StructureLost:
	{
		const int32 Size = brine::structureDef(static_cast<brine::Role>(Event.what)).size;
		if (!bSeen) break;
		FHusk Husk;
		Husk.Look = &StructureLooks[static_cast<int32>(Sim->players[Event.owner].faction) * static_cast<int32>(brine::Role::Count) + Event.what];
		Husk.Place = FTransform(At);
		Husk.Mood.Owner = Event.owner;
		Husk.Mood.Who = ++HuskCount | 0x80000000u;
		Husk.Mood.Burnt = 0.9f;
		Husk.bBody = false;
		Husk.bBuilding = true;
		Husk.Since = Clock;
		Husk.Lasts = 5;
		Husk.Fall = 0;
		Husks.Add(Husk);
		Effects->Collapse(At, static_cast<float>(Size * CellSize));
		if (Sound) Sound->Play(TEXT("Collapse"), At, 0.9f);
		break;
	}
	case brine::EventKind::Block: Effects->Hit(At + FVector(0, 0, 500), At, *Event.weapon, true); break;
	case brine::EventKind::Placed:
		if (bSeen && Sound) Sound->Play(TEXT("Placed"), At, 0.7f);
		Effects->Dust(At, static_cast<float>(brine::structureDef(static_cast<brine::Role>(Event.what)).size * CellSize * 0.6)); break;
	default: break;
	}
}

// ---------------------------------------------------------------- looking things up

FVector ABrineMatch::ToWorld(brine::Vec At) const
{
	const double X = At.x.toDouble();
	const double Y = At.y.toDouble();
	return FVector(X * CellSize, Y * CellSize, GroundHeight(X, Y) * 100.0);
}

bool ABrineMatch::Whereabouts(brine::Id Id, FVector& Out) const
{
	if (const FPose* Pose = Poses.Find(Id))
	{
		const brine::Unit* U = Sim->unit(Id);
		if (!U) return false;
		FMood Mood;
		Out = PlaceUnit(*U->def, *Pose, static_cast<float>(FMath::Clamp(Behind / kTickSeconds, 0.0, 1.0)), Mood).GetLocation();
		return true;
	}
	if (const brine::Structure* S = Sim->structure(Id))
	{
		Out = ToWorld(S->centre());
		return true;
	}
	return false;
}

bool ABrineMatch::Shows(const brine::Unit& U) const { return Setup.Me < 0 ? U.aboard == 0 && U.under == 0 : Sim->spots(Setup.Me, U); }
bool ABrineMatch::Shows(const brine::Structure& S) const { return Setup.Me < 0 || S.owner == Setup.Me || Known.Contains(S.id); }
double ABrineMatch::StructureHeight(const brine::Structure& S) const { return const_cast<ABrineMatch*>(this)->LookOf(S).Height; }

// ---------------------------------------------------------------- models

UInstancedStaticMeshComponent* ABrineMatch::NewInstances(UStaticMesh* Mesh, bool bShadow)
{
	auto* Instances = NewObject<UInstancedStaticMeshComponent>(this);
	Instances->SetStaticMesh(Mesh);
	Instances->SetMobility(EComponentMobility::Movable);
	Instances->NumCustomDataFloats = 4;
	Instances->SetHasPerInstancePrevTransforms(true);
	Instances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Instances->SetCastShadow(bShadow);
	Instances->SetupAttachment(RootComponent);
	Instances->RegisterComponent();
	return Instances;
}

/** Loads a model's parts, or leaves the look empty when it isn't made yet. */
void ABrineMatch::Fit(FLook& Look, const FString& Asset)
{
	FBox Bounds(ForceInit);
	TArray<FVector> Origins;
	for (const FJoint& Joint : kJoints)
	{
		if (Asset != Joint.Asset) continue;
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Units/%s/%s_%s.%s_%s"), Joint.Asset, Joint.Asset, Joint.Part, Joint.Asset, Joint.Part), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Mesh) break;
		FPart& Part = Look.Parts.AddDefaulted_GetRef();
		Part.Mesh = NewInstances(Mesh);
		Part.Offset = Joint.Offset;
		Part.Parent = Joint.Parent;
		Part.Kind = Joint.Kind;
		Part.Axis = Joint.Axis;
		Part.Amount = Joint.Amount;
		Part.Rate = Joint.Rate;
		Part.Phase = Joint.Phase;
		Look.bAims |= Joint.Kind == EMotion::Aim;
		Look.bWalks |= Joint.Kind == EMotion::Step;
		const FVector Origin = Joint.Offset + (Joint.Parent == INDEX_NONE ? FVector::ZeroVector : Origins[Joint.Parent]);
		Origins.Add(Origin);
		Bounds += Mesh->GetBoundingBox().ShiftBy(Origin);
	}
	if (Look.Parts.Num() > 0) Look.Height = Bounds.Max.Z;
}

void ABrineMatch::BuildLooks()
{
	UStaticMesh* Block = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	int32 Units = 0;
	int32 Buildings = 0;
	const auto Need = [&](FLook& Look, const char* Name, int32& Count) {
		Fit(Look, AssetName(Name));
		Count += Look.Parts.Num() > 0;
		if (Look.Parts.Num() > 0) return;
		// Plain blocks stand in for models that aren't made yet.
		Look.bBlock = true;
		Look.Parts.AddDefaulted_GetRef().Mesh = NewInstances(Block);
	};
	for (const brine::UnitDef& Def : brine::allUnits()) Need(UnitLooks.AddDefaulted_GetRef(), Def.name, Units);
	for (int32 F = 0; F < static_cast<int32>(brine::Faction::Count); ++F)
		for (const char* Name : brine::factionDef(static_cast<brine::Faction>(F)).structures) Need(StructureLooks.AddDefaulted_GetRef(), Name, Buildings);
	UE_LOG(LogBrine, Display, TEXT("%d of %d units and %d of %d buildings have models"), Units, UnitLooks.Num(), Buildings, StructureLooks.Num());

	Rings = NewInstances(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")), false);
	if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Effects/M_Ring.M_Ring"))) Rings->SetMaterial(0, Paint);
	if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Effects/M_Ghost.M_Ghost"))) GhostPaint = UMaterialInstanceDynamic::Create(Paint, this);
}

FTransform ABrineMatch::PlaceUnit(const brine::UnitDef& Def, const FPose& Pose, float Alpha, FMood& Mood) const
{
	const FVector2D Cell = FMath::Lerp(Pose.From, Pose.To, Alpha);
	const float Yaw = Pose.YawFrom + FMath::FindDeltaAngleDegrees(Pose.YawFrom, Pose.YawTo) * Alpha;
	const float Aim = Pose.AimFrom + FMath::FindDeltaAngleDegrees(Pose.AimFrom, Pose.AimTo) * Alpha;
	Mood.Turn = FMath::FindDeltaAngleDegrees(Yaw, Aim);
	Mood.Walked = FMath::Lerp(Pose.WalkedFrom, Pose.WalkedTo, Alpha);
	Mood.Clock = Clock + Alpha * kTickSeconds;
	Mood.Fired = Kick(Mood.Clock - Pose.Fired);

	// Sit on the slope, or ride on the water, or fly.
	double Height = GroundHeight(Cell.X, Cell.Y);
	FVector Up = FVector(GroundHeight(Cell.X - 0.6, Cell.Y) - GroundHeight(Cell.X + 0.6, Cell.Y), GroundHeight(Cell.X, Cell.Y - 0.6) - GroundHeight(Cell.X, Cell.Y + 0.6), 1.2 * CellSize / 100.0).GetSafeNormal();
	const double Sea = Sim->water.toDouble();
	const double Wobble = Mood.Clock * 1.7 + Pose.WalkedTo * 0.1 + Def.cost;
	if (Def.move == brine::Move::Foot || Def.move == brine::Move::Walker) Up = FVector::UpVector;
	if (Def.move == brine::Move::Hover)
	{
		if (Sea > Height)
		{
			Height = Sea;
			Up = FVector::UpVector;
		}
		Height += 0.05 * FMath::Sin(Wobble);
		Up = (Up + FVector(FMath::Sin(Wobble * 0.7), FMath::Cos(Wobble * 0.9), 0) * 0.012).GetSafeNormal();
	}
	if (Def.move == brine::Move::Air)
	{
		Height = FMath::Max(Height, Sea) + 11.0 + 0.4 * FMath::Sin(Wobble * 0.6);
		// Lean into a turn.
		const float Bank = FMath::FindDeltaAngleDegrees(Pose.YawFrom, Pose.YawTo) * 2.5f;
		Up = FRotator(0, Yaw, 0).RotateVector(FVector(0, FMath::Sin(FMath::DegreesToRadians(Bank)), 1)).GetSafeNormal();
	}
	if (Def.move == brine::Move::Walker || Def.kind == brine::UnitClass::Infantry) Height += 0.03 * FMath::Abs(FMath::Sin(Mood.Walked * 1.9));
	const FVector Forward = FRotator(0, Yaw, 0).Vector();
	return FTransform(FRotationMatrix::MakeFromZX(Up, Forward).ToQuat(), FVector(Cell.X * CellSize, Cell.Y * CellSize, Height * 100.0), FVector(ScaleOf(Def)));
}

/** Poses every part of one model and adds it to what will be drawn. */
void ABrineMatch::Draw(FLook& Look, const FTransform& Body, const FMood& Mood)
{
	const FLinearColor Team = FLinearColor(FColor(brine::factionDef(Sim->players[Mood.Owner].faction).colour | 0xFF000000u));
	const FVector4f Paint(Team.R, Team.G, Team.B, Mood.Burnt);
	Look.Who.Add(Mood.Who);
	TArray<FTransform, TInlineAllocator<24>> Joints;
	for (FPart& Part : Look.Parts)
	{
		float Angle = 0;
		FVector Shift = FVector::ZeroVector;
		const double Stride = UE_TWO_PI * (Mood.Walked * Part.Rate + Part.Phase);
		const double Beat = UE_TWO_PI * (Mood.Clock * Part.Rate + Part.Phase);
		switch (Part.Kind)
		{
		case EMotion::Still: break;
		case EMotion::Aim: Angle = Mood.Turn; break;
		case EMotion::Recoil: Shift.X = -Part.Amount * 100 * Mood.Fired; break;
		case EMotion::Strike: Angle = Part.Amount * Mood.Fired; break;
		case EMotion::Spin: Angle = Mood.Toss < 0 ? static_cast<float>(FMath::Fmod(Mood.Clock * Part.Amount, 1.0) * 360) : 0; break;
		case EMotion::Roll: Angle = FMath::RadiansToDegrees(Mood.Walked / FMath::Max(0.05f, Part.Amount)); break;
		case EMotion::Step: Angle = static_cast<float>(-Part.Amount * FMath::Sin(Stride)); break;
		case EMotion::Knee: Angle = static_cast<float>(Part.Amount * FMath::Max(0.0, FMath::Cos(Stride))); break;
		case EMotion::Sway: Angle = Mood.Toss < 0 ? static_cast<float>(Part.Amount * FMath::Sin(Beat)) : 0; break;
		case EMotion::Bob: Shift[Part.Axis] = Mood.Toss < 0 ? Part.Amount * 100 * FMath::Sin(Beat) * (Part.Axis == 1 ? -1 : 1) : 0; break;
		}
		if ((Part.Kind == EMotion::Step || Part.Kind == EMotion::Knee) && Mood.Walked == 0) Angle = 0;
		// Turns round X and Z are mirrored between Blender and Unreal. The turret's comes from the game.
		if (Part.Axis != 1 && Part.Kind != EMotion::Aim) Angle = -Angle;
		if (Part.Kind == EMotion::Aim && Mood.Toss >= 0)
		{
			// Destroyed: the turret leaps off, turns over once and lands beside the hull.
			const float T = FMath::Min(Mood.Toss, 1.1f);
			Shift = FVector(-130 * T, 90 * T, FMath::Max(-Part.Offset.Z + 40.0, 560 * T - 610 * T * T));
			Angle += 70 * T;
		}
		const FVector Axis = Part.Axis == 0 ? FVector::XAxisVector : Part.Axis == 1 ? FVector::YAxisVector : FVector::ZAxisVector;
		const FTransform Place = FTransform(FQuat(Axis, FMath::DegreesToRadians(Angle)), Part.Offset + Shift) * (Part.Parent == INDEX_NONE ? Body : Joints[Part.Parent]);
		Joints.Add(Place);
		Part.Places.Add(Place);
		Part.Paint.Add(Paint);
	}
}

void ABrineMatch::Flush(FLook& Look)
{
	// The renderer has to know where each thing was a frame ago, or everything that moves smears.
	const int32 Want = Look.Who.Num();
	TArray<int32> Old;
	Old.SetNumUninitialized(Want);
	const bool bSame = Look.Who == Look.WhoBefore;
	TMap<uint32, int32> Find;
	if (!bSame)
		for (int32 i = 0; i < Look.WhoBefore.Num(); ++i) Find.Add(Look.WhoBefore[i], i);
	for (int32 i = 0; i < Want; ++i)
	{
		const int32* Found = bSame ? nullptr : Find.Find(Look.Who[i]);
		Old[i] = bSame ? i : Found ? *Found : INDEX_NONE;
	}
	TArray<FTransform> Before;
	for (FPart& Part : Look.Parts)
	{
		UInstancedStaticMeshComponent* Mesh = Part.Mesh;
		while (Mesh->GetInstanceCount() > Want) Mesh->RemoveInstance(Mesh->GetInstanceCount() - 1);
		const int32 Short = Want - Mesh->GetInstanceCount();
		if (Short > 0) Mesh->AddInstances(TArray<FTransform>(Part.Places.GetData() + Want - Short, Short), false, true);
		bool bMoved = !bSame || Short != 0;
		Before.Reset(Want);
		for (int32 i = 0; i < Want; ++i)
		{
			Before.Add(Old[i] == INDEX_NONE ? Part.Places[i] : Part.PlacesBefore[Old[i]]);
			bMoved |= !Before[i].Equals(Part.Places[i], 0.001);
		}
		// Once more after it stops, so that it also stops in the renderer's memory.
		if (Want > 0 && (bMoved || Part.bMoved)) Mesh->BatchUpdateInstancesTransforms(0, Part.Places, Before, true, false, false);
		Part.bMoved = bMoved;
		for (int32 i = 0; i < Want; ++i)
			if (i >= Part.Painted.Num() || Part.Painted[i] != Part.Paint[i]) Mesh->SetCustomData(i, MakeArrayView(&Part.Paint[i].X, 4), false);
		Swap(Part.Painted, Part.Paint);
		Swap(Part.PlacesBefore, Part.Places);
		Part.Places.Reset();
		Part.Paint.Reset();
	}
	Swap(Look.WhoBefore, Look.Who);
	Look.Who.Reset();
}

void ABrineMatch::DrawUnits(float Alpha)
{
	const brine::UnitDef* First = brine::allUnits().data();
	TArray<FTransform> Circles;
	TArray<FLinearColor> Colours;
	for (const brine::Unit& U : Sim->units)
	{
		const FPose* Pose = Poses.Find(U.id);
		if (!Pose || !Shows(U)) continue;
		FLook& Look = UnitLooks[static_cast<int32>(U.def - First)];
		FMood Mood;
		Mood.Owner = U.owner;
		Mood.Who = U.id;
		FTransform Body = PlaceUnit(*U.def, *Pose, Alpha, Mood);
		if (bShowroom && Look.bWalks) Mood.Walked = static_cast<float>(Mood.Clock * 1.5);
		const float Health = static_cast<float>(U.health) / FMath::Max(1, Sim->maxHealth(U));
		Mood.Burnt = FMath::Clamp(0.55f - Health, 0.0f, 0.45f);
		if (Look.bBlock)
		{
			const double R = U.def->radius.toDouble() * CellSize * 0.016;
			Body = FTransform(FQuat::Identity, FVector(0, 0, R * 45), FVector(R * 1.3, R * 0.8, R * 0.9)) * Body;
		}
		Draw(Look, Body, Mood);
		if (Health < 0.35f && U.def->armour != brine::Armour::Flesh) Effects->Smoulder(Body.GetLocation() + FVector(0, 0, Look.Height * 0.5), Health < 0.2f, GetWorld()->GetDeltaSeconds());
		if (U.burn > 0) Effects->Smoulder(Body.GetLocation() + FVector(0, 0, 60), true, GetWorld()->GetDeltaSeconds() * 2);
		if (Selected.Contains(U.id))
		{
			const double Wide = U.def->radius.toDouble() * CellSize * 2.7 / 100;
			const FVector Foot(Body.GetLocation().X, Body.GetLocation().Y, FMath::Max(GroundHeight(Body.GetLocation().X / CellSize, Body.GetLocation().Y / CellSize), Sim->water.toDouble()) * 100 + 25);
			Circles.Add(FTransform(FQuat::Identity, Foot, FVector(Wide, Wide, 1)));
			Colours.Add(U.owner == Setup.Me ? FLinearColor(0.12f, 1.0f, 0.42f) : FLinearColor(1.0f, 0.12f, 0.05f));
		}
	}
	while (Rings->GetInstanceCount() > Circles.Num()) Rings->RemoveInstance(Rings->GetInstanceCount() - 1);
	while (Rings->GetInstanceCount() < Circles.Num()) Rings->AddInstance(FTransform::Identity, true);
	for (int32 i = 0; i < Circles.Num(); ++i) Rings->SetCustomData(i, MakeArrayView(&Colours[i].R, 4), false);
	if (Circles.Num() > 0) Rings->BatchUpdateInstancesTransforms(0, Circles, true, true, false);
}

void ABrineMatch::DrawStructures(float Alpha)
{
	for (const brine::Structure& S : Sim->structures)
	{
		if (Setup.Me >= 0 && S.owner != Setup.Me && !Known.Contains(S.id))
		{
			if (!Sim->sees(Setup.Me, S.centre())) continue;
			Known.Add(S.id);
		}
		FLook& Look = LookOf(S);
		FMood Mood;
		Mood.Owner = S.owner;
		Mood.Who = S.id;
		// Whatever moves in a building stops when the power runs short.
		Mood.Clock = S.done() ? Clock + Alpha * kTickSeconds : 0;
		if (const FPose* Pose = TowerPoses.Find(S.id))
		{
			Mood.Turn = Pose->AimFrom + FMath::FindDeltaAngleDegrees(Pose->AimFrom, Pose->AimTo) * Alpha;
			Mood.Fired = Kick(Clock + Alpha * kTickSeconds - Pose->Fired);
		}
		const float Health = static_cast<float>(S.health) / FMath::Max(1, Sim->maxHealth(S));
		const double Built = 1.0 - FMath::Clamp(S.left / (brine::structureDef(S.role).buildTicks * 100.0), 0.0, 1.0);
		FTransform Body(ToWorld(S.centre()) - FVector(0, 0, (1 - Built) * Look.Height * 1.05));
		if (Look.bBlock)
		{
			const double Tall = S.size() == 1 ? 3.0 : 3.5 + S.size();
			Body = FTransform(FQuat::Identity, Body.GetLocation() + FVector(0, 0, Tall * 50), FVector(S.size() * 3.6, S.size() * 3.6, Tall));
		}
		if (S.done()) Mood.Burnt = FMath::Clamp(0.6f - Health, 0.0f, 0.5f);
		Draw(Look, Body, Mood);
		const float Size = static_cast<float>(S.size() * CellSize);
		if (!S.done()) Effects->Building(ToWorld(S.centre()), Size, GetWorld()->GetDeltaSeconds());
		else if (Health < 0.5f)
		{
			// Each building burns at its own corner.
			const FVector Corner(((S.id * 37) % 100 / 100.0 - 0.5) * Size * 0.7, ((S.id * 71) % 100 / 100.0 - 0.5) * Size * 0.7, Look.Height * 0.55);
			Effects->Smoulder(ToWorld(S.centre()) + Corner, Health < 0.3f, GetWorld()->GetDeltaSeconds() * 2.5f);
		}
	}
}

void ABrineMatch::DrawHusks()
{
	for (FHusk& Husk : Husks)
	{
		const float Age = static_cast<float>(Clock - Husk.Since);
		FTransform Place = Husk.Place;
		FMood Mood = Husk.Mood;
		if (Husk.bBuilding)
		{
			// Down into its own dust, leaning as it goes.
			const float Fell = FMath::Square(FMath::Min(1.0f, Age / 2.6f));
			Place.AddToTranslation(FVector(0, 0, -Fell * Husk.Look->Height * 1.02));
			Place.SetRotation(FRotator(Fell * 7, 0, Fell * 5).Quaternion());
		}
		else if (Husk.bBody)
		{
			const float Fell = FMath::Min(1.0f, Age / 0.45f);
			Place.SetRotation(Place.GetRotation() * FQuat(FVector::YAxisVector, FMath::DegreesToRadians(86 * Fell * Fell)));
			Place.AddToTranslation(FVector(0, 0, 14 * Fell));
		}
		else if (Husk.Fall > 0)
		{
			const double Dropped = FMath::Min(Husk.Fall, 490.0 * Age * Age);
			Place.AddToTranslation(FVector(0, 0, -Dropped));
			Place.SetRotation(Place.GetRotation() * FRotator(-25 * FMath::Min(1.0f, Age), Age * 40, 18 * FMath::Min(1.0f, Age)).Quaternion());
			if (Dropped >= Husk.Fall)
			{
				Effects->Blast(Place.GetLocation(), 700, true);
				Husk.Place = Place;
				Husk.Fall = 0;
			}
			else Effects->Smoulder(Place.GetLocation(), true, GetWorld()->GetDeltaSeconds() * 4);
		}
		else
		{
			if (Mood.Toss >= 0) Mood.Toss = Age;
			if (Age < 16) Effects->Smoulder(Place.GetLocation() + FVector(0, 0, 90), Age < 9, GetWorld()->GetDeltaSeconds());
		}
		// Everything sinks into the mud at the end.
		const double Left = Husk.Lasts - Age;
		if (!Husk.bBuilding && Left < 4) Place.AddToTranslation(FVector(0, 0, -(4 - Left) * 60));
		Draw(*const_cast<FLook*>(Husk.Look), Place, Mood);
	}
	Husks.RemoveAll([&](const FHusk& Husk) { return Clock - Husk.Since > Husk.Lasts; });
}

void ABrineMatch::SetGhost(brine::Role Kind, int32 X, int32 Y, bool bAllowed)
{
	Ghost->SetVisibility(Kind != brine::Role::Count);
	if (Kind == brine::Role::Count || Setup.Me < 0) return;
	FLook& Look = StructureLooks[static_cast<int32>(Sim->players[Setup.Me].faction) * static_cast<int32>(brine::Role::Count) + static_cast<int32>(Kind)];
	const int32 Size = brine::structureDef(Kind).size;
	if (Ghost->GetStaticMesh() != Look.Parts[0].Mesh->GetStaticMesh()) Ghost->SetStaticMesh(Look.Parts[0].Mesh->GetStaticMesh());
	if (GhostPaint)
	{
		Ghost->SetMaterial(0, GhostPaint);
		GhostPaint->SetVectorParameterValue(TEXT("Colour"), bAllowed ? FLinearColor(0.15f, 0.9f, 0.55f) : FLinearColor(1.0f, 0.12f, 0.06f));
	}
	const double Cx = X + Size / 2.0;
	const double Cy = Y + Size / 2.0;
	Ghost->SetWorldTransform(FTransform(FQuat::Identity, FVector(Cx * CellSize, Cy * CellSize, GroundHeight(Cx, Cy) * 100 + 8), Look.bBlock ? FVector(Size * 3.6, Size * 3.6, 4) : FVector::OneVector));
}

int32 ABrineMatch::Thickest(FVector2D& At) const
{
	int32 Most = 0;
	for (const brine::Unit& U : Sim->units)
	{
		if (U.aboard != 0) continue;
		int32 Foes = 0;
		for (const brine::Unit& Other : Sim->units)
			Foes += Other.owner != U.owner && Other.aboard == 0 && FMath::Abs((Other.pos.x - U.pos.x).toDouble()) + FMath::Abs((Other.pos.y - U.pos.y).toDouble()) < 11;
		if (Foes <= Most) continue;
		Most = Foes;
		At = FVector2D(U.pos.x.toDouble(), U.pos.y.toDouble());
	}
	return Most;
}

FString ABrineMatch::Count() const
{
	int32 Instances = 0;
	int32 Meshes = 0;
	for (const TArray<FLook>* Looks : {&UnitLooks, &StructureLooks})
		for (const FLook& Look : *Looks)
			for (const FPart& Part : Look.Parts)
			{
				Instances += Part.Mesh->GetInstanceCount();
				Meshes += Part.Mesh->GetInstanceCount() > 0;
			}
	return FString::Printf(TEXT("%d instances of %d meshes, second %d, water at %.1f m, husks %d"), Instances, Meshes, Sim->tick / brine::kTicksPerSecond, Sim->water.toDouble(), Husks.Num());
}

void ABrineMatch::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Sim) return;
	if (!bPaused)
	{
		// A guest who falls behind the host hurries a little until they have caught up.
		const int32 Ahead = TurnsAhead ? TurnsAhead() : 0;
		const double Hurry = Ahead > 40 ? 4.0 : Ahead > 5 ? 1.0 + 0.08 * (Ahead - 5) : 1.0;
		Behind = FMath::Min(Behind + DeltaSeconds * Speed * Hurry, Ahead > 40 ? 1.0 : 0.25);
		Stalled += DeltaSeconds;
		while (Behind >= kTickSeconds)
		{
			if (Sim->winner() >= 0) Clock += kTickSeconds;
			else if (!StepSim())
			{
				Behind = kTickSeconds;
				break;
			}
			Stalled = 0;
			Behind -= kTickSeconds;
		}
	}
	const float Alpha = static_cast<float>(Behind / kTickSeconds);
	DrawUnits(Alpha);
	DrawStructures(Alpha);
	DrawHusks();
	for (FLook& Look : UnitLooks) Flush(Look);
	for (FLook& Look : StructureLooks) Flush(Look);
	DrawCrystals();
	UpdateSight(DeltaSeconds);
	for (const brine::Zone& Zone : Sim->zones) Effects->Zone(Zone, *this, bPaused ? 0 : DeltaSeconds);

	const double Sea = Sim->water.toDouble() * 100.0;
	Water->SetWorldLocation(FVector(brine::Map::kSize * CellSize / 2, brine::Map::kSize * CellSize / 2, Sea));
	if (Seabed)
	{
		// The ground stays dark for a while after the water has gone.
		const brine::Tide Tide = brine::tideAt(Sim->tick);
		const double Dried = Tide.phase == brine::TidePhase::Ebb ? 1.0 - Tide.ticksLeft / static_cast<double>(brine::secs(150)) : 0.0;
		const double Wet = Sim->tick < brine::secs(150) ? -150.0 : FMath::Lerp(170.0, -150.0, FMath::Min(1.0, Dried * 1.6));
		Seabed->SetScalarParameterValue(TEXT("WetLine"), static_cast<float>(FMath::Max(Wet, Sea + 15)));
	}
}
