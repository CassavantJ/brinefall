#include "View/BrineEffects.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "View/BrineMatch.h"

namespace
{

constexpr int32 kFloats = 6; // Colour, alpha, age from 0 to 1, and a random number.
constexpr int32 kMost = 6000;

// Smoke is rendered pale grey, and these multiply it.
const FLinearColor kFire(1.0f, 0.55f, 0.2f);
const FLinearColor kSootColour(0.16f, 0.15f, 0.14f, 0.85f);
const FLinearColor kDust(1.0f, 0.80f, 0.56f, 0.6f);

FLinearColor TintOf(brine::Warhead Warhead)
{
	switch (Warhead)
	{
	case brine::Warhead::Beam: return FLinearColor(0.75f, 0.95f, 1.0f);
	case brine::Warhead::Quill: return FLinearColor(0.75f, 0.9f, 0.45f);
	case brine::Warhead::Spore: return FLinearColor(0.45f, 0.62f, 0.12f);
	case brine::Warhead::Sound: return FLinearColor(0.62f, 0.45f, 1.0f);
	default: return FLinearColor(1.0f, 0.72f, 0.36f);
	}
}

} // namespace

UBrineEffects::UBrineEffects()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork; // After the camera has moved.
}

void UBrineEffects::Prepare(ABrineMatch* NewMatch)
{
	Match = NewMatch;
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UStaticMesh* Cylinder = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	const auto Make = [&](UStaticMesh* Mesh, const TCHAR* Material) {
		auto* Made = NewObject<UInstancedStaticMeshComponent>(Match);
		Made->SetStaticMesh(Mesh);
		Made->SetMobility(EComponentMobility::Movable);
		Made->NumCustomDataFloats = kFloats;
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->SetCastShadow(false);
		if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Art/Effects/%s.%s"), Material, Material))) Made->SetMaterial(0, Paint);
		Made->SetupAttachment(Match->GetRootComponent());
		Made->RegisterComponent();
		return Made;
	};
	for (const TCHAR* Name : {TEXT("MI_Blast"), TEXT("MI_Smoke"), TEXT("MI_Fire"), TEXT("M_Glow"), TEXT("M_Spark")}) Quads.Add(Make(Plane, Name));
	for (int32 i = 0; i < Quads.Num(); ++i) Quads[i]->SetTranslucentSortPriority(i == Smoke ? 1 : 2);
	Discs = Make(Plane, TEXT("M_Disc"));
	Columns = Make(Cylinder, TEXT("M_Column"));
	for (int32 i = 0; i < 14; ++i)
	{
		auto* Lamp = NewObject<UPointLightComponent>(Match);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetCastShadows(false);
		Lamp->SetAttenuationRadius(2600);
		Lamp->SetIntensity(0);
		Lamp->SetupAttachment(Match->GetRootComponent());
		Lamp->RegisterComponent();
		Lamps.Add(Lamp);
		LampState.AddDefaulted();
	}
}

void UBrineEffects::Clear()
{
	Sprites.Reset();
	Shells.Reset();
	for (UDecalComponent* Old : Scorches) Old->DestroyComponent();
	Scorches.Reset();
}

UBrineEffects::FSprite& UBrineEffects::Add(ESheet Sheet, const FVector& At, float Size, float Life, const FLinearColor& Colour)
{
	if (Sprites.Num() >= kMost) Sprites.RemoveAtSwap(0);
	FSprite& S = Sprites.AddDefaulted_GetRef();
	S.Sheet = Sheet;
	S.At = At;
	S.Size = Size;
	S.Life = Life;
	S.Colour = Colour;
	// Smoke and fire are lit from the real sun's side, so they may lean but not turn over.
	S.Angle = Sheet == Glow || Sheet == Spark ? 0 : Dice.FRandRange(-22.0f, 22.0f);
	return S;
}

void UBrineEffects::Flash(const FVector& At, float Power, const FLinearColor& Colour, float Life)
{
	NextLamp = (NextLamp + 1) % Lamps.Num();
	LampState[NextLamp] = {Life, Life, Power};
	Lamps[NextLamp]->SetWorldLocation(At);
	Lamps[NextLamp]->SetLightColor(Colour);
}

void UBrineEffects::Streak(const FVector& From, const FVector& To, float Width, float Life, const FLinearColor& Colour)
{
	FSprite& S = Add(Spark, (From + To) / 2, Width, Life, Colour);
	S.Along = To - From;
}

void UBrineEffects::Scorch(const FVector& At, float Size)
{
	UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Effects/M_Scorch.M_Scorch"));
	if (!Paint) return;
	UDecalComponent* Mark;
	if (Scorches.Num() < 90)
	{
		Mark = NewObject<UDecalComponent>(Match);
		Mark->SetDecalMaterial(Paint);
		Mark->SetFadeScreenSize(0.002f);
		Mark->SetupAttachment(Match->GetRootComponent());
		Mark->RegisterComponent();
		Scorches.Add(Mark);
	}
	else Mark = Scorches[NextScorch++ % Scorches.Num()];
	Mark->DecalSize = FVector(160, Size, Size);
	Mark->SetWorldLocationAndRotation(At, FRotator(-90, 0, Dice.FRandRange(0.0f, 360.0f)));
	Mark->MarkRenderStateDirty();
}

void UBrineEffects::Fire(const FVector& From, const FVector& To, const brine::Weapon& Weapon, float Seconds, bool bBlocked)
{
	const FVector Way = (To - From).GetSafeNormal();
	const float Heft = FMath::Clamp(Weapon.damage / 60.0f, 0.35f, 2.2f);
	const FLinearColor Tint = TintOf(Weapon.warhead);
	const auto Muzzle = [&](float Size, float Power) {
		FSprite& Burst = Add(Ball, From + Way * Size * 0.3f, Size, 0.11f, FLinearColor::White);
		Burst.Grow = Size * 3;
		Add(Glow, From, Size * 2.4f, 0.09f, Tint * 1.5f);
		Flash(From + FVector(0, 0, 60), Power, Tint, 0.12f);
		for (int32 i = 0; i < 3; ++i)
		{
			FSprite& Smog = Add(Smoke, From + Scatter(Size * 0.2f), Size * 0.6f, Dice.FRandRange(0.7f, 1.4f), FLinearColor(0.35f, 0.33f, 0.3f, 0.32f));
			Smog.Velocity = Way * Dice.FRandRange(120.0f, 420.0f) + Scatter(60);
			Smog.Grow = Size * 0.8f;
			Smog.Drag = 3;
		}
	};
	switch (Weapon.warhead)
	{
	case brine::Warhead::Slug:
	{
		// Every shot is a short burst.
		Streak(From + Way * Dice.FRandRange(0.0f, 200.0f), FMath::Lerp(From, To, Dice.FRandRange(0.35f, 0.9f)), 7, 0.07f, FLinearColor(1.0f, 0.8f, 0.45f) * 2.5f);
		Add(Glow, From, 90, 0.06f, FLinearColor(1.0f, 0.75f, 0.4f) * 1.6f);
		Add(Spark, To + Scatter(40), 40, 0.12f, FLinearColor(1.0f, 0.7f, 0.35f) * 2);
		if (Dice.FRand() < 0.4f) Puff(To, 45, kDust, 1);
		return;
	}
	case brine::Warhead::Beam:
		Streak(From, To, 26, 0.34f, Tint * 6);
		Streak(From, To, 90, 0.5f, Tint * 0.9f);
		Add(Glow, From, 420, 0.4f, Tint * 2);
		Add(Glow, To, 520, 0.45f, Tint * 3);
		Flash(To + FVector(0, 0, 100), 90000, Tint, 0.4f);
		return;
	case brine::Warhead::Sound:
	{
		// Rings racing down the line of fire.
		for (int32 i = 0; i < 7; ++i)
		{
			FSprite& Ring = Add(Glow, FMath::Lerp(From, To, i / 7.0), 60 + 26 * i * Heft, 0.16f + 0.05f * i, Tint * 0.55f);
			Ring.Velocity = Way * 900;
			Ring.Grow = 420;
		}
		Streak(From, To, 34 * Heft, 0.16f, Tint * 0.9f);
		Flash(From, 26000, Tint, 0.16f);
		return;
	}
	case brine::Warhead::Heat:
		// A pour of burning slag.
		for (int32 i = 0; i < 9; ++i)
		{
			const float T = Dice.FRand();
			FSprite& Lick = Add(Flame, FMath::Lerp(From, To, T * 0.4) + Scatter(20), 70 + T * 60, 0.32f + 0.25f * T, FLinearColor::White);
			Lick.Velocity = (To - From) * Dice.FRandRange(1.4f, 2.3f) + Scatter(90);
			Lick.Grow = 260;
			Lick.Drag = 0.8f;
		}
		Flash(FMath::Lerp(From, To, 0.6), 30000, kFire, 0.25f);
		return;
	case brine::Warhead::Blast: Muzzle(230 * Heft, 60000 * Heft); break;
	case brine::Warhead::Pierce: Muzzle(190 * FMath::Sqrt(Heft), 42000 * Heft); break;
	default: Puff(From, 60, Tint * 0.6f, 2); break;
	}
	FShell Shell{From, To, 0, FMath::Max(0.05f, Seconds), 0, 0, Weapon.warhead};
	const float Far = static_cast<float>(FVector::Dist(From, To));
	Shell.Arc = Weapon.minRange > brine::Fix(3) ? Far * 0.42f : Weapon.warhead == brine::Warhead::Pierce ? Far * 0.015f : Far * 0.08f;
	// Shot down a little before it arrives.
	if (bBlocked) Shell.To = FMath::Lerp(From, To, 0.8) + FVector(0, 0, 200);
	Shells.Add(Shell);
}

void UBrineEffects::Hit(const FVector& At, const FVector& Ground, const brine::Weapon& Weapon, bool bBuilding)
{
	const FLinearColor Tint = TintOf(Weapon.warhead);
	const float Wide = static_cast<float>(FMath::Max(0.55, Weapon.splash.toDouble()) * ABrineMatch::CellSize);
	switch (Weapon.warhead)
	{
	case brine::Warhead::Slug: return;
	case brine::Warhead::Heat:
		for (int32 i = 0; i < 2; ++i)
		{
			FSprite& Lick = Add(Flame, Ground + Scatter(120) + FVector(0, 0, 60), 150, Dice.FRandRange(0.5f, 1.0f), FLinearColor::White);
			Lick.Weight = -120;
		}
		return;
	case brine::Warhead::Spore:
		Puff(Ground + FVector(0, 0, 80), Wide * 0.8f, FLinearColor(0.34f, 0.42f, 0.1f, 0.5f), 9);
		return;
	case brine::Warhead::Sound:
		DiscPlaces.Add(FTransform(FQuat::Identity, Ground + FVector(0, 0, 30), FVector(Wide / 50)));
		DiscColours.Add(Tint * 1.2f);
		Dust(Ground, Wide * 0.7f);
		return;
	case brine::Warhead::Beam:
	case brine::Warhead::Quill: Puff(At, 90, Tint * 0.5f, 3); return;
	default: Blast(At, FMath::Clamp(static_cast<float>(Weapon.damage) * 3.2f, 120.0f, 620.0f), !bBuilding && Weapon.damage > 60);
	}
}

void UBrineEffects::Blast(const FVector& At, float Size, bool bScorch)
{
	const int32 Many = Size > 500 ? 10 : 5;
	for (int32 i = 0; i < Many; ++i)
	{
		FSprite& Flare = Add(Ball, At + Scatter(Size * 0.22f), Size * Dice.FRandRange(0.8f, 1.4f), Dice.FRandRange(0.9f, 1.7f), FLinearColor::White);
		Flare.Velocity = Scatter(Size * 0.9f) + FVector(0, 0, Size * 0.5f);
		Flare.Grow = Size * 0.9f;
		Flare.Drag = 2.5f;
		Flare.Spin = Dice.FRandRange(-50.0f, 50.0f);
	}
	for (int32 i = 0; i < Many; ++i)
	{
		FSprite& Cloud = Add(Smoke, At + Scatter(Size * 0.3f), Size * Dice.FRandRange(0.5f, 0.9f), Dice.FRandRange(1.6f, 3.6f), kSootColour);
		Cloud.Velocity = Scatter(Size * 0.5f) + FVector(40, 20, Size * 0.45f);
		Cloud.Grow = Size * 0.35f;
		Cloud.Drag = 1.2f;
		Cloud.Weight = -30;
		Cloud.Spin = Dice.FRandRange(-20.0f, 20.0f);
	}
	const int32 Sparks = Size > 500 ? 26 : 9;
	for (int32 i = 0; i < Sparks; ++i)
	{
		FSprite& Bit = Add(Spark, At, Dice.FRandRange(5.0f, 11.0f), Dice.FRandRange(0.5f, 1.3f), FLinearColor(1.0f, 0.6f, 0.25f) * 3);
		Bit.Velocity = Dice.GetUnitVector() * Size * Dice.FRandRange(1.2f, 3.4f);
		Bit.Velocity.Z = FMath::Abs(Bit.Velocity.Z) + Size * 0.8f;
		Bit.Weight = 980;
		Bit.Along = FVector(0, 0, 1); // Follows its own speed.
	}
	Add(Glow, At, Size * 3.2f, 0.16f, kFire * 2.2f);
	Flash(At + FVector(0, 0, Size * 0.3f), Size * 260, kFire, 0.45f);
	if (bScorch) Scorch(FVector(At.X, At.Y, Match->GroundHeight(At.X / ABrineMatch::CellSize, At.Y / ABrineMatch::CellSize) * 100), Size * 0.55f);
}

void UBrineEffects::Collapse(const FVector& At, float Size)
{
	Blast(At + FVector(0, 0, 200), Size * 0.75f, false);
	for (int32 i = 0; i < 4; ++i) Blast(At + FVector(Dice.FRandRange(-0.4f, 0.4f) * Size, Dice.FRandRange(-0.4f, 0.4f) * Size, Dice.FRandRange(60.0f, 420.0f)), Size * 0.35f, false);
	for (int32 i = 0; i < 26; ++i)
	{
		const FVector Out = FRotator(0, Dice.FRandRange(0.0f, 360.0f), 0).Vector();
		FSprite& Cloud = Add(Smoke, At + Out * Size * 0.4f + FVector(0, 0, 60), Size * Dice.FRandRange(0.35f, 0.6f), Dice.FRandRange(3.0f, 6.0f), FLinearColor(0.85f, 0.70f, 0.52f, 0.75f));
		Cloud.Velocity = Out * Size * Dice.FRandRange(0.3f, 0.8f) + FVector(0, 0, 80);
		Cloud.Grow = Size * 0.16f;
		Cloud.Drag = 1.1f;
	}
	Scorch(At, Size * 0.75f);
}

void UBrineEffects::Puff(const FVector& At, float Size, const FLinearColor& Colour, int32 Count)
{
	for (int32 i = 0; i < Count; ++i)
	{
		FLinearColor Shade = Colour;
		if (Shade.A >= 1) Shade.A = 0.45f;
		FSprite& Cloud = Add(Smoke, At + Scatter(Size * 0.5f), Size * Dice.FRandRange(0.6f, 1.1f), Dice.FRandRange(0.8f, 1.8f), Shade);
		Cloud.Velocity = Scatter(Size * 0.6f) + FVector(0, 0, Size * 0.3f);
		Cloud.Grow = Size * 0.7f;
		Cloud.Drag = 2;
	}
}

void UBrineEffects::Dust(const FVector& At, float Size)
{
	for (int32 i = 0; i < 12; ++i)
	{
		const FVector Out = FRotator(0, i * 30 + Dice.FRandRange(-12.0f, 12.0f), 0).Vector();
		FSprite& Cloud = Add(Smoke, At + Out * Size * 0.7f + FVector(0, 0, 20), Size * 0.45f, Dice.FRandRange(1.0f, 2.2f), kDust);
		Cloud.Velocity = Out * Size * 0.7f;
		Cloud.Grow = Size * 0.35f;
		Cloud.Drag = 2.2f;
	}
}

void UBrineEffects::Smoulder(const FVector& At, bool bFlames, float DeltaSeconds)
{
	if (Chance(5, DeltaSeconds))
	{
		FSprite& Cloud = Add(Smoke, At + Scatter(50), Dice.FRandRange(90.0f, 150.0f), Dice.FRandRange(2.2f, 4.2f), kSootColour);
		Cloud.Velocity = FVector(70, 35, 210) + Scatter(35);
		Cloud.Grow = 95;
		Cloud.Drag = 0.4f;
		Cloud.Spin = Dice.FRandRange(-22.0f, 22.0f);
	}
	if (bFlames && Chance(9, DeltaSeconds))
	{
		FSprite& Lick = Add(Flame, At + Scatter(45), Dice.FRandRange(90.0f, 170.0f), Dice.FRandRange(0.4f, 0.8f), FLinearColor::White);
		Lick.Velocity = FVector(20, 10, 160);
		Lick.Grow = 40;
	}
}

void UBrineEffects::Building(const FVector& At, float Size, float DeltaSeconds)
{
	if (Chance(14, DeltaSeconds))
	{
		const FVector Out = FRotator(0, Dice.FRandRange(0.0f, 360.0f), 0).Vector() * Size * 0.55f;
		FSprite& Cloud = Add(Smoke, At + Out + FVector(0, 0, 20), Size * 0.2f, Dice.FRandRange(1.0f, 2.0f), kDust);
		Cloud.Velocity = Out * 0.4f + FVector(0, 0, 60);
		Cloud.Grow = Size * 0.14f;
	}
	if (Chance(8, DeltaSeconds))
	{
		const FVector Spot = At + FVector(Dice.FRandRange(-0.45f, 0.45f) * Size, Dice.FRandRange(-0.45f, 0.45f) * Size, Dice.FRandRange(60.0f, 400.0f));
		Add(Glow, Spot, 130, 0.07f, FLinearColor(0.7f, 0.85f, 1.0f) * 2);
		for (int32 i = 0; i < 5; ++i)
		{
			FSprite& Bit = Add(Spark, Spot, 5, 0.5f, FLinearColor(1.0f, 0.75f, 0.4f) * 3);
			Bit.Velocity = Scatter(420) + FVector(0, 0, 200);
			Bit.Weight = 980;
			Bit.Along = FVector(0, 0, 1);
		}
	}
}

void UBrineEffects::Zone(const brine::Zone& Zone, const ABrineMatch& From, float DeltaSeconds)
{
	const FVector At = From.ToWorld(Zone.at);
	const float Wide = static_cast<float>(Zone.radius.toDouble() * ABrineMatch::CellSize);
	const double Now = GetWorld()->GetTimeSeconds();
	const auto Disc = [&](float Radius, const FLinearColor& Colour) {
		DiscPlaces.Add(FTransform(FQuat::Identity, At + FVector(0, 0, 35), FVector(Radius / 50)));
		DiscColours.Add(Colour);
	};
	const auto Spot = [&] { return At + FRotator(0, Dice.FRandRange(0.0f, 360.0f), 0).Vector() * Wide * FMath::Sqrt(Dice.FRand()); };
	switch (Zone.kind)
	{
	case brine::ZoneKind::Noon:
	{
		const FLinearColor Sunlight(1.0f, 0.93f, 0.72f);
		const float Pulse = 1 + 0.06f * static_cast<float>(FMath::Sin(Now * 23));
		ColumnPlaces.Add(FTransform(FQuat::Identity, At + FVector(0, 0, 9000), FVector(Wide / 62 * Pulse, Wide / 62 * Pulse, 180)));
		ColumnColours.Add(Sunlight * 5);
		Disc(Wide * 1.5f, Sunlight * 6);
		if (Chance(6, DeltaSeconds)) Flash(At + FVector(0, 0, 300), 260000, Sunlight, 0.3f);
		for (int32 i = 0; i < 2; ++i) Smoulder(Spot(), true, DeltaSeconds * 3);
		if (Chance(3, DeltaSeconds)) Scorch(At, Wide);
		break;
	}
	case brine::ZoneKind::Seawall:
	{
		Disc(Wide * 1.03f, FLinearColor(0.12f, 0.5f, 0.55f) * 0.8f);
		for (int32 i = 0; i < 4; ++i)
		{
			if (!Chance(45, DeltaSeconds)) continue;
			const FVector Out = FRotator(0, Dice.FRandRange(0.0f, 360.0f), 0).Vector();
			FSprite& Spray = Add(Smoke, At + Out * Wide + FVector(0, 0, 30), 170, 1.1f, FLinearColor(0.62f, 0.8f, 0.82f, 0.42f));
			Spray.Velocity = FVector(0, 0, 780) - Out * 60;
			Spray.Weight = 1000;
			Spray.Grow = 140;
		}
		break;
	}
	case brine::ZoneKind::Tapping:
	{
		const FVector End = From.ToWorld(Zone.to);
		const float Poured = FMath::Clamp((From.Sim->tick - Zone.from) / static_cast<float>(brine::secs(2)), 0.0f, 1.0f);
		const FVector Front = FMath::Lerp(At, End, Poured);
		const int32 Steps = FMath::Max(1, FMath::RoundToInt32(FVector::Dist(At, Front) / (Wide * 0.7f)));
		for (int32 i = 0; i <= Steps; ++i)
		{
			FVector P = FMath::Lerp(At, Front, static_cast<double>(i) / Steps);
			P.Z = From.GroundHeight(P.X / ABrineMatch::CellSize, P.Y / ABrineMatch::CellSize) * 100 + 30;
			DiscPlaces.Add(FTransform(FQuat::Identity, P, FVector(Wide / 42)));
			DiscColours.Add(FLinearColor(1.0f, 0.24f, 0.03f) * (5 + 1.5f * static_cast<float>(FMath::Sin(Now * 3 + i))));
			Smoulder(P + Scatter(Wide * 0.5f), true, DeltaSeconds * 0.8f);
		}
		if (Chance(5, DeltaSeconds)) Flash(FMath::Lerp(At, Front, Dice.FRand()) + FVector(0, 0, 200), 70000, kFire, 0.4f);
		break;
	}
	case brine::ZoneKind::Root:
		Disc(Wide * 1.1f, FLinearColor(0.10f, 0.22f, 0.03f) * 0.9f);
		if (Chance(5, DeltaSeconds))
		{
			FSprite& Seed = Add(Glow, Spot() + FVector(0, 0, 30), 26, 3, FLinearColor(0.6f, 0.9f, 0.3f));
			Seed.Velocity = FVector(20, 10, 60);
		}
		break;
	case brine::ZoneKind::RedBloom:
		Disc(Wide * 1.1f, FLinearColor(0.5f, 0.03f, 0.03f));
		for (int32 i = 0; i < 3; ++i)
			if (Chance(16, DeltaSeconds))
			{
				FSprite& Cloud = Add(Smoke, Spot() + FVector(0, 0, 80), 320, Dice.FRandRange(1.5f, 3.0f), FLinearColor(0.5f, 0.07f, 0.06f, 0.42f));
				Cloud.Velocity = Scatter(110) + FVector(0, 0, 60);
				Cloud.Grow = 130;
				Cloud.Spin = Dice.FRandRange(-40.0f, 40.0f);
			}
		break;
	case brine::ZoneKind::Wave:
	{
		// Rings draw in, faster and faster, until it breaks.
		const float Left = (Zone.until - From.Sim->tick) / static_cast<float>(Zone.until - Zone.from);
		const float Beat = FMath::Fmod((1 - Left) * (1 - Left) * 9, 1.0f);
		Disc(Wide * (1.2f - Beat), FLinearColor(0.55f, 0.35f, 1.0f) * (1 + 3 * (1 - Left)));
		Disc(Wide, FLinearColor(0.35f, 0.2f, 0.8f) * 0.8f);
		if (Left < 0.05f)
		{
			Blast(Spot() + FVector(0, 0, 150), Wide * 0.4f, true);
			Dust(At, Wide);
		}
		break;
	}
	case brine::ZoneKind::Frost:
		Disc(Wide * 1.12f, FLinearColor(0.75f, 0.9f, 1.0f) * 0.75f);
		if (Chance(26, DeltaSeconds))
		{
			FSprite& Flake = Add(Smoke, Spot() + FVector(0, 0, 60), 260, 2.6f, FLinearColor(0.8f, 0.88f, 0.95f, 0.2f));
			Flake.Velocity = FVector(130, 60, 10);
			Flake.Grow = 60;
		}
		break;
	case brine::ZoneKind::Cloud:
		if (Chance(13, DeltaSeconds))
		{
			const bool bFrosty = From.Sim->players[Zone.owner].faction == brine::Faction::Boreal;
			FSprite& Cloud = Add(Smoke, Spot() + FVector(0, 0, 90), Wide * 0.55f, Dice.FRandRange(2.0f, 3.4f), bFrosty ? FLinearColor(0.75f, 0.83f, 0.92f, 0.4f) : FLinearColor(0.36f, 0.42f, 0.14f, 0.45f));
			Cloud.Velocity = Scatter(50);
			Cloud.Grow = 50;
			Cloud.Spin = Dice.FRandRange(-15.0f, 15.0f);
		}
		break;
	}
}

void UBrineEffects::TickComponent(float DeltaSeconds, ELevelTick Kind, FActorComponentTickFunction* Function)
{
	Super::TickComponent(DeltaSeconds, Kind, Function);
	if (!Match || !Match->Sim) return;
	const float Step = Match->bPaused ? 0 : DeltaSeconds * Match->Speed;

	for (FShell& Shell : Shells)
	{
		Shell.Age += Step;
		const float T = FMath::Min(1.0f, Shell.Age / Shell.Life);
		const auto Along = [&](float U) { return FMath::Lerp(Shell.From, Shell.To, U) + FVector(0, 0, Shell.Arc * 4 * U * (1 - U)); };
		const FVector Here = Along(T);
		const FVector Before = Along(FMath::Max(0.0f, T - 0.04f / Shell.Life));
		const FLinearColor Tint = TintOf(Shell.Warhead);
		if (Shell.Warhead == brine::Warhead::Spore) Add(Smoke, Here, 70, 0.7f, FLinearColor(0.34f, 0.42f, 0.1f, 0.4f));
		else Streak(Before, Here, Shell.Warhead == brine::Warhead::Quill ? 9.0f : 15.0f, 0.03f, Tint * 3.5f);
		Shell.Due -= Step;
		if (Shell.Warhead == brine::Warhead::Blast && Shell.Due <= 0)
		{
			Shell.Due = 0.025f;
			FSprite& Trail = Add(Smoke, Here, 45, 0.9f, FLinearColor(0.4f, 0.38f, 0.35f, 0.3f));
			Trail.Grow = 70;
		}
	}
	Shells.RemoveAllSwap([](const FShell& S) { return S.Age >= S.Life; });

	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		FLamp& Lamp = LampState[i];
		Lamp.Left = FMath::Max(0.0f, Lamp.Left - Step);
		Lamps[i]->SetIntensity(Lamp.Power * FMath::Square(Lamp.Left / Lamp.Life));
		Lamps[i]->SetVisibility(Lamp.Left > 0);
	}

	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player || !Player->PlayerCameraManager) return;
	const FVector Eye = Player->PlayerCameraManager->GetCameraLocation();
	const FRotationMatrix View(Player->PlayerCameraManager->GetCameraRotation());
	const FVector Right = View.GetScaledAxis(EAxis::Y);
	const FVector Up = View.GetScaledAxis(EAxis::Z);
	const FVector Ahead = View.GetScaledAxis(EAxis::X);

	for (FSprite& S : Sprites)
	{
		S.Age += Step;
		S.Velocity *= FMath::Max(0.0f, 1 - S.Drag * Step);
		S.Velocity.Z -= S.Weight * Step;
		S.At += S.Velocity * Step;
		S.Size += S.Grow * Step;
		S.Angle += S.Spin * Step;
	}
	Sprites.RemoveAllSwap([](const FSprite& S) { return S.Age >= S.Life; });
	// Far ones first, so near smoke covers them.
	Sprites.Sort([&](const FSprite& A, const FSprite& B) { return FVector::DotProduct(A.At - Eye, Ahead) > FVector::DotProduct(B.At - Eye, Ahead); });

	TArray<FTransform> Places[Sheets];
	TArray<float> Data[Sheets];
	for (const FSprite& S : Sprites)
	{
		const float Life = S.Age / S.Life;
		FVector X;
		FVector Y;
		float Long = S.Size;
		if (S.Along.IsZero())
		{
			const float C = FMath::Cos(FMath::DegreesToRadians(S.Angle));
			const float N = FMath::Sin(FMath::DegreesToRadians(S.Angle));
			X = Right * C + Up * N;
			Y = Right * N - Up * C; // Pictures run downwards.
		}
		else
		{
			const FVector Run = S.Weight > 0 ? S.Velocity * 0.035 : S.Along;
			Long = FMath::Max(S.Size, static_cast<float>(Run.Size()));
			X = Run.GetSafeNormal();
			Y = FVector::CrossProduct(X, (S.At - Eye).GetSafeNormal()).GetSafeNormal();
		}
		Places[S.Sheet].Add(FTransform(FRotationMatrix::MakeFromXY(X, Y).ToQuat(), S.At, FVector(Long / 100, S.Size / 100, 1)));
		const float Fade = S.Sheet == Smoke ? FMath::Min(1.0f, Life * 8) * (1 - Life) : S.Sheet == Ball ? FMath::Min(1.0f, (1 - Life) * 3) : S.Sheet == Flame ? FMath::Sin(Life * UE_PI) : 1 - Life;
		Data[S.Sheet].Append({S.Colour.R, S.Colour.G, S.Colour.B, S.Colour.A * Fade, S.Sheet == Flame ? S.Age : Life, FMath::Frac(FMath::Abs(S.Angle) * 7.317f)});
	}
	const auto Show = [](UInstancedStaticMeshComponent* Mesh, const TArray<FTransform>& Where, const TArray<float>& Numbers) {
		while (Mesh->GetInstanceCount() > Where.Num()) Mesh->RemoveInstance(Mesh->GetInstanceCount() - 1);
		while (Mesh->GetInstanceCount() < Where.Num()) Mesh->AddInstance(FTransform::Identity, true);
		for (int32 i = 0; i < Where.Num(); ++i) Mesh->SetCustomData(i, MakeArrayView(&Numbers[i * kFloats], kFloats), false);
		if (Where.Num() > 0) Mesh->BatchUpdateInstancesTransforms(0, Where, true, true, true);
	};
	for (int32 i = 0; i < Sheets; ++i) Show(Quads[i], Places[i], Data[i]);
	const auto Flat = [&](UInstancedStaticMeshComponent* Mesh, TArray<FTransform>& Where, TArray<FLinearColor>& Colours) {
		TArray<float> Numbers;
		for (const FLinearColor& C : Colours) Numbers.Append({C.R, C.G, C.B, 1, 0, 0});
		Show(Mesh, Where, Numbers);
		Where.Reset();
		Colours.Reset();
	};
	Flat(Discs, DiscPlaces, DiscColours);
	Flat(Columns, ColumnPlaces, ColumnColours);
}
