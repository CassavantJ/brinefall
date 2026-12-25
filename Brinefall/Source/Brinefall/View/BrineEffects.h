#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "Sim/World.h"

#include "BrineEffects.generated.h"

class ABrineMatch;
class UDecalComponent;
class UInstancedStaticMeshComponent;
class UPointLightComponent;

/** Fire, smoke, tracers, light and everything else that comes and goes. Draws in a handful of calls. */
UCLASS()
class UBrineEffects : public UActorComponent
{
	GENERATED_BODY()

public:
	UBrineEffects();
	void Prepare(ABrineMatch* NewMatch);
	void Clear();
	virtual void TickComponent(float DeltaSeconds, ELevelTick Kind, FActorComponentTickFunction* Function) override;

	void Fire(const FVector& From, const FVector& To, const brine::Weapon& Weapon, float Seconds, bool bBlocked);
	void Hit(const FVector& At, const FVector& Ground, const brine::Weapon& Weapon, bool bBuilding);
	/** An explosion about this wide, in centimetres. */
	void Blast(const FVector& At, float Size, bool bScorch);
	void Collapse(const FVector& At, float Size);
	void Puff(const FVector& At, float Size, const FLinearColor& Colour, int32 Count);
	void Dust(const FVector& At, float Size);
	/** Steady smoke, or fire, from something damaged. Call it every frame. */
	void Smoulder(const FVector& At, bool bFlames, float DeltaSeconds);
	void Building(const FVector& At, float Size, float DeltaSeconds);
	/** A lasting power or cloud. Call it every frame. */
	void Zone(const brine::Zone& Zone, const ABrineMatch& Match, float DeltaSeconds);

private:
	enum ESheet : uint8 { Ball, Smoke, Flame, Glow, Spark, Sheets };

	struct FSprite
	{
		FVector At = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		FVector Along = FVector::ZeroVector; // Stretches it this way instead of facing the camera squarely.
		FLinearColor Colour = FLinearColor::White;
		float Size = 100;
		float Grow = 0; // Centimetres a second.
		float Angle = 0;
		float Spin = 0;
		float Age = 0;
		float Life = 1;
		float Drag = 0;
		float Weight = 0; // Falls if positive, rises if negative.
		ESheet Sheet = Smoke;
	};
	/** A shell on its way. It arcs, trails and lands when the rules say it does. */
	struct FShell
	{
		FVector From;
		FVector To;
		float Age;
		float Life;
		float Arc;
		float Due;
		brine::Warhead Warhead;
	};
	struct FLamp
	{
		float Left = 0;
		float Life = 1;
		float Power = 0;
	};

	FSprite& Add(ESheet Sheet, const FVector& At, float Size, float Life, const FLinearColor& Colour);
	void Flash(const FVector& At, float Power, const FLinearColor& Colour, float Life);
	void Scorch(const FVector& At, float Size);
	void Streak(const FVector& From, const FVector& To, float Width, float Life, const FLinearColor& Colour);
	bool Chance(float PerSecond, float DeltaSeconds) { return Dice.FRand() < PerSecond * DeltaSeconds; }
	FVector Scatter(float Size) { return Dice.GetUnitVector() * Size * FMath::Sqrt(Dice.FRand()); }

	TArray<FSprite> Sprites;
	TArray<FShell> Shells;
	TArray<FLamp> LampState;
	FRandomStream Dice;
	int32 NextLamp = 0;
	int32 NextScorch = 0;

	UPROPERTY() TObjectPtr<ABrineMatch> Match;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Quads; // One for each sheet.
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Discs;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Columns;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps;
	UPROPERTY() TArray<TObjectPtr<UDecalComponent>> Scorches;
	TArray<FTransform> DiscPlaces;
	TArray<FLinearColor> DiscColours;
	TArray<FTransform> ColumnPlaces;
	TArray<FLinearColor> ColumnColours;
};
