#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"

#include "BrineSound.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundWave;

namespace brine
{
struct Weapon;
}

/** Everything the game can be heard doing: effects out on the field, the interface, the weather and the music. */
UCLASS()
class UBrineSound : public UActorComponent
{
	GENERATED_BODY()

public:
	UBrineSound();
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaSeconds, ELevelTick Kind, FActorComponentTickFunction* Function) override;

	/** Out on the field. A sound with numbered variations is asked for without its number. */
	void Play(const TCHAR* Name, const FVector& At, float Volume = 1, float Pitch = 1);
	/** Straight to the player's ears. */
	void Tell(const TCHAR* Name, float Volume = 1);
	void Fire(const brine::Weapon& Weapon, const FVector& At);
	void Hit(const brine::Weapon& Weapon, const FVector& At, bool bStructure);

	/** The game sets these every frame. */
	FVector Focus = FVector::ZeroVector; // What the camera looks at.
	double Distance = 5000;
	float Sea = 0; // How much of the map the water covers, 0 to 1.
	bool bQuiet = false; // At the title and while paused, the field falls silent.

	/** 0 to 1, kept between sessions. */
	float MusicVolume = 0.45f;
	float EffectVolume = 0.8f;
	void KeepVolumes() const;

private:
	enum ELoop { Calm, Battle, Flood, Wind, Waves, LoopCount };
	struct FFamily
	{
		FString Name;
		TArray<USoundWave*> Takes;
		int32 Last = -1;
		double Heard = -10;
	};
	FFamily& Family(const TCHAR* Name);
	USoundWave* Take(FFamily& Sounds, float Gap);

	TMap<FName, FFamily> Families;
	float Heat = 0; // How much fighting there has been lately.
	float Loudness[LoopCount] = {};
	double Clock = 0;
	float Recording = 0; // Seconds left of a test recording.
	TMap<FString, int32> Played;

	UPROPERTY() TArray<TObjectPtr<USoundWave>> Loaded;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Loops;
	UPROPERTY() TObjectPtr<USoundAttenuation> Field;
};
