#include "View/BrineSound.h"

#include "AudioMixerBlueprintLibrary.h"
#include "Components/AudioComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Sim/Rules.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

namespace
{

const TCHAR* kLoopNames[] = {TEXT("M_Calm"), TEXT("M_Battle"), TEXT("M_Flood"), TEXT("S_Wind"), TEXT("S_Sea")};
const TCHAR* kSection = TEXT("Brinefall.Sound");

} // namespace

UBrineSound::UBrineSound()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bTickEvenWhenPaused = true;
}

void UBrineSound::BeginPlay()
{
	Super::BeginPlay();
	GConfig->GetFloat(kSection, TEXT("Music"), MusicVolume, GGameUserSettingsIni);
	GConfig->GetFloat(kSection, TEXT("Effects"), EffectVolume, GGameUserSettingsIni);

	Field = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& How = Field->Attenuation;
	How.bAttenuate = true;
	How.bSpatialize = true;
	How.SpatializationAlgorithm = ESoundSpatializationAlgorithm::SPATIALIZATION_Default;
	How.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	How.AttenuationShape = EAttenuationShape::Sphere;
	How.AttenuationShapeExtents = FVector(1400, 0, 0);
	How.FalloffDistance = 9000;
	How.dBAttenuationAtMax = -42;
	How.bAttenuateWithLPF = true;
	How.LPFRadiusMin = 2500;
	How.LPFRadiusMax = 10000;
	How.LPFFrequencyAtMax = 2200;

	// All three layers of the music start together and never stop, so they always line up.
	for (int32 i = 0; i < LoopCount; ++i)
	{
		USoundWave* Wave = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Art/Audio/%s.%s"), kLoopNames[i], kLoopNames[i]), nullptr, LOAD_NoWarn | LOAD_Quiet);
		UAudioComponent* Loop = nullptr;
		if (Wave)
		{
			Loaded.Add(Wave);
			Loop = NewObject<UAudioComponent>(GetOwner());
			Loop->bAutoDestroy = false;
			Loop->bAllowSpatialization = false;
			Loop->bIsUISound = true;
			Loop->bIsMusic = i <= Flood;
			Loop->Priority = 100;
			Loop->SetSound(Wave);
			Loop->RegisterComponent();
			Loop->SetVolumeMultiplier(0.001f);
			Loop->Play();
		}
		Loops.Add(Loop);
	}

	// For testing: writes what would be heard to Saved/BouncedWavFiles/mix.wav. With -DeterministicAudio nothing reaches the speakers.
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineRecord="), Recording))
	{
		if (IConsoleVariable* Muted = IConsoleManager::Get().FindConsoleVariable(TEXT("au.NeverMuteNonRealtimeAudioDevices"))) Muted->Set(1);
		FApp::SetUnfocusedVolumeMultiplier(1);
		UAudioMixerBlueprintLibrary::StartRecordingOutput(this, Recording);
	}
}

void UBrineSound::KeepVolumes() const
{
	GConfig->SetFloat(kSection, TEXT("Music"), MusicVolume, GGameUserSettingsIni);
	GConfig->SetFloat(kSection, TEXT("Effects"), EffectVolume, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

void UBrineSound::TickComponent(float DeltaSeconds, ELevelTick Kind, FActorComponentTickFunction* Function)
{
	Super::TickComponent(DeltaSeconds, Kind, Function);
	Clock += DeltaSeconds;
	Heat *= FMath::Exp(-DeltaSeconds / 7.0f);
	if (Recording > 0 && (Recording -= DeltaSeconds) <= 0)
	{
		UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, TEXT("mix"), FString());
		FString Counts;
		for (const TPair<FString, int32>& One : Played) Counts += FString::Printf(TEXT(" %s %d"), *One.Key, One.Value);
		UE_LOG(LogTemp, Display, TEXT("LogBrine sounds:%s"), *Counts);
		FPlatformMisc::RequestExit(false);
	}

	// The player listens from just above what they look at, and from further up when zoomed out.
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController()) Player->SetAudioListenerOverride(nullptr, Focus + FVector(0, 0, 300 + Distance * 0.3), FRotator::ZeroRotator);

	const float Fight = bQuiet ? 0 : FMath::SmoothStep(0.25f, 1.0f, Heat);
	const float Drowned = bQuiet ? 0 : FMath::SmoothStep(0.1f, 0.6f, Sea);
	const float Height = FMath::Clamp(static_cast<float>(Distance / 13000.0), 0.0f, 1.0f);
	const float Wanted[LoopCount] = {
		MusicVolume * (0.75f - 0.25f * Fight),
		MusicVolume * 0.8f * Fight,
		MusicVolume * 0.7f * Drowned,
		EffectVolume * (bQuiet ? 0.12f : 0.16f + 0.2f * Height),
		EffectVolume * 0.4f * Drowned,
	};
	for (int32 i = 0; i < LoopCount; ++i)
	{
		// The battle comes in quickly and leaves slowly.
		const float Speed = Wanted[i] > Loudness[i] ? 0.6f : 0.16f;
		Loudness[i] = FMath::FInterpConstantTo(Loudness[i], Wanted[i], DeltaSeconds, Speed);
		if (Loops[i]) Loops[i]->SetVolumeMultiplier(FMath::Max(0.001f, Loudness[i]));
	}
}

UBrineSound::FFamily& UBrineSound::Family(const TCHAR* Name)
{
	if (FFamily* Found = Families.Find(Name)) return *Found;
	FFamily& New = Families.Add(Name);
	New.Name = Name;
	const auto Load = [&](const FString& File) {
		USoundWave* Wave = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Art/Audio/S_%s.S_%s"), *File, *File), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Wave) return false;
		Loaded.Add(Wave);
		New.Takes.Add(Wave);
		return true;
	};
	if (!Load(Name))
		for (int32 i = 1; Load(FString::Printf(TEXT("%s%d"), Name, i)); ++i) {}
	if (New.Takes.IsEmpty()) UE_LOG(LogTemp, Warning, TEXT("LogBrine: there is no sound called %s"), Name);
	return New;
}

/** Picks a variation, never the same twice running, or none when it was heard only just now. */
USoundWave* UBrineSound::Take(FFamily& Sounds, float Gap)
{
	if (Sounds.Takes.IsEmpty() || Clock - Sounds.Heard < Gap) return nullptr;
	Sounds.Heard = Clock;
	if (Recording > 0) ++Played.FindOrAdd(Sounds.Name);
	const int32 Count = Sounds.Takes.Num();
	Sounds.Last = Count == 1 ? 0 : (Sounds.Last + 1 + FMath::RandHelper(Count - 1)) % Count;
	return Sounds.Takes[Sounds.Last];
}

void UBrineSound::Play(const TCHAR* Name, const FVector& At, float Volume, float Pitch)
{
	if (bQuiet || EffectVolume <= 0) return;
	if (FVector::Dist2D(At, Focus) > 11000) return;
	USoundWave* Wave = Take(Family(Name), 0.045f);
	if (Wave) UGameplayStatics::PlaySoundAtLocation(this, Wave, At, Volume * EffectVolume, Pitch * FMath::FRandRange(0.94f, 1.06f), 0, Field);
}

void UBrineSound::Tell(const TCHAR* Name, float Volume)
{
	USoundWave* Wave = Take(Family(Name), 0.06f);
	if (Wave) UGameplayStatics::PlaySound2D(this, Wave, Volume * EffectVolume, 1, 0, nullptr, nullptr, true);
}

void UBrineSound::Fire(const brine::Weapon& Weapon, const FVector& At)
{
	if (FVector::Dist2D(At, Focus) < 9000) Heat = FMath::Min(1.6f, Heat + 0.035f + Weapon.damage * 0.0004f);
	const bool bBig = Weapon.damage >= 90;
	switch (Weapon.warhead)
	{
	case brine::Warhead::Slug: Play(TEXT("Rifle"), At, 0.42f, Weapon.damage > 10 ? 0.85f : 1.05f); break;
	case brine::Warhead::Pierce: Play(Weapon.damage < 60 ? TEXT("Launch") : TEXT("Cannon"), At, 0.7f, bBig ? 0.85f : 1.0f); break;
	case brine::Warhead::Blast: Play(TEXT("Mortar"), At, 0.8f, bBig ? 0.85f : 1.1f); break;
	case brine::Warhead::Heat: Play(bBig ? TEXT("Mortar") : TEXT("Slag"), At, bBig ? 0.9f : 0.4f, bBig ? 0.75f : 1.0f); break;
	case brine::Warhead::Beam: Play(TEXT("Beam"), At, 0.6f); break;
	case brine::Warhead::Quill: Play(TEXT("Quill"), At, 0.5f, Weapon.damage > 30 ? 0.75f : 1.0f); break;
	case brine::Warhead::Spore: Play(TEXT("Spore"), At, 0.6f); break;
	case brine::Warhead::Sound: Play(TEXT("Sonic"), At, bBig ? 0.9f : 0.5f, bBig ? 0.7f : 1.15f); break;
	default: break;
	}
}

void UBrineSound::Hit(const brine::Weapon& Weapon, const FVector& At, bool bStructure)
{
	switch (Weapon.warhead)
	{
	case brine::Warhead::Slug:
	case brine::Warhead::Quill: Play(bStructure ? TEXT("Ping") : TEXT("Dirt"), At, 0.16f); break;
	case brine::Warhead::Pierce: Play(TEXT("BoomSmall"), At, 0.4f, 1.15f); break;
	case brine::Warhead::Blast:
	case brine::Warhead::Heat:
		if (Weapon.damage >= 90) Play(TEXT("BoomMiddle"), At, 0.7f);
		else if (Weapon.damage >= 40) Play(TEXT("BoomSmall"), At, 0.55f);
		else Play(TEXT("Dirt"), At, 0.15f);
		break;
	default: Play(TEXT("Dirt"), At, 0.14f, 0.8f); break;
	}
}
