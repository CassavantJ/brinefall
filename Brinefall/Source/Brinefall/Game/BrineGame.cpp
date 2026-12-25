#include "Game/BrineGame.h"

#include "Algo/Count.h"
#include "Async/Async.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/BrineHud.h"
#include "Game/BrineLink.h"
#include "Game/BrineRobot.h"
#include "Game/BrineSave.h"
#include "View/BrineSound.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "Scalability.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

/** The first time the game runs, chooses a picture quality that suits the computer. Not in StartPlay: the engine ignores new settings until it has started. */
void ABrineGameMode::MeasurePicture()
{
	bMeasured = true;
	bool bBefore = false;
	GConfig->GetBool(TEXT("Brinefall"), TEXT("Measured"), bBefore, GGameUserSettingsIni);
	if (bBefore || !FApp::CanEverRender()) return;
	const Scalability::FQualityLevels Found = Scalability::BenchmarkQualityLevels();
	SetBrinePicture(FMath::Clamp(Found.GetMinQualityLevel(), 0, 3));
	GConfig->SetBool(TEXT("Brinefall"), TEXT("Measured"), true, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	UE_LOG(LogTemp, Display, TEXT("LogBrine picture: found %d, now %d"), Found.GetMinQualityLevel(), GetBrinePicture());
}

int32 GetBrinePicture()
{
	// Every group has the same level. GetOverallScalabilityLevel would say "custom", as the resolution is our own.
	const UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
	return Settings ? Settings->GetViewDistanceQuality() : -1;
}

namespace
{
int32 FittedHigh = 0;
}

void SetBrinePicture(int32 Level)
{
	UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
	if (!Settings) return;
	Settings->SetOverallScalabilityLevel(Level);
	const int32 High = FittedHigh > 0 ? FittedHigh : Settings->GetDesktopResolution().Y;
	FittedHigh = 0;
	FitBrinePicture(High);
}

void FitBrinePicture(int32 High)
{
	UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
	if (!Settings || High <= 0 || High == FittedHigh) return;
	FittedHigh = High;
	// How finely it draws before sharpening to the full picture. Above this the eye gains little and speed drops a lot.
	static constexpr double Fine[] = {50, 60, 67, 80};
	// The finer the screen, the smaller the share that looks the same: 80% at 1440 lines is 60% at 2160.
	double Share = Fine[FMath::Clamp(GetBrinePicture(), 0, 3)] * FMath::Min(1.0, FMath::Pow(1440.0 / High, 0.7));
	FParse::Value(FCommandLine::Get(), TEXT("BrineFine="), Share);
	Settings->SetResolutionScaleValueEx(static_cast<float>(FMath::RoundToDouble(Share)));
	// ApplySettings would also put the window back to its saved size.
	Settings->ApplyNonResolutionSettings();
	Settings->SaveSettings();
	UE_LOG(LogTemp, Display, TEXT("LogBrine picture: level %d, %d lines, drawn at %.0f%%"), GetBrinePicture(), High, FMath::RoundToDouble(Share));
}

namespace
{
float ScrollSpeed = -1;
}

float GetBrineScroll()
{
	if (ScrollSpeed < 0)
	{
		ScrollSpeed = 1;
		GConfig->GetFloat(TEXT("Brinefall"), TEXT("Scroll"), ScrollSpeed, GGameUserSettingsIni);
		ScrollSpeed = FMath::Clamp(ScrollSpeed, 0.4f, 2.0f);
	}
	return ScrollSpeed;
}

void SetBrineScroll(float Speed)
{
	ScrollSpeed = FMath::Clamp(Speed, 0.4f, 2.0f);
	GConfig->SetFloat(TEXT("Brinefall"), TEXT("Scroll"), ScrollSpeed, GGameUserSettingsIni);
}

ABrineCamera::ABrineCamera()
{
	PrimaryActorTick.bCanEverTick = true;
	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	RootComponent = Eye;
	Eye->SetFieldOfView(38);
	Eye->bUsePawnControlRotation = false;
}

void ABrineCamera::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("BrineZoom="), ZoomWanted);
	Zoom = ZoomWanted;
	// A picture tour for checking the art: name,x,y,zoom or name,unit-id,zoom, split by semicolons. The unit "fight" is the thick of the battle.
	FString Stops;
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineTour="), Stops, false)) Stops.ParseIntoArray(Tour, TEXT(";"));
	if (!Tour.IsEmpty()) TourWait = 9;
	FParse::Value(FCommandLine::Get(), TEXT("BrineStay="), TourWait);
}

void ABrineCamera::LookAt(const FVector2D& Cell)
{
	constexpr double Edge = brine::Map::kSize;
	Focus.X = FMath::Clamp(Cell.X, 2.0, Edge - 2) * ABrineMatch::CellSize;
	Focus.Y = FMath::Clamp(Cell.Y, 2.0, Edge - 2) * ABrineMatch::CellSize;
}

void ABrineCamera::FollowTour(const ABrineMatch& Match, float DeltaSeconds)
{
	if (Tour.IsEmpty()) return;
	TArray<FString> Stop;
	Tour[0].ParseIntoArray(Stop, TEXT(","));
	if (!bTourPlaced && Stop.Num() >= 3)
	{
		bTourPlaced = true;
		FVector2D At(FCString::Atod(*Stop[1]), FCString::Atod(*Stop[2]));
		if (Stop.Num() == 3)
		{
			const brine::Unit* Found = nullptr;
			for (const brine::Unit& U : Match.Sim->units)
				if (Stop[1] == U.def->id && U.aboard == 0) Found = &U;
			if (Found) At = FVector2D(Found->pos.x.toDouble(), Found->pos.y.toDouble());
			else if (Stop[1] != TEXT("fight") || Match.Thickest(At) == 0) UE_LOG(LogTemp, Warning, TEXT("LogBrine tour: no %s alive"), *Stop[1]);
		}
		LookAt(At);
		Focus.Z = Match.GroundHeight(At.X, At.Y) * 100.0;
		Zoom = ZoomWanted = FCString::Atof(*Stop.Last());
	}
	Slowest = FMath::Max(Slowest, DeltaSeconds);
	Watched += DeltaSeconds;
	++Frames;
	if ((TourWait -= DeltaSeconds) > 0) return;
	if (!bTourShot)
	{
		FString Folder;
		FParse::Value(FCommandLine::Get(), TEXT("BrineShots="), Folder);
		UE_LOG(LogTemp, Display, TEXT("LogBrine speed %s: %.0f frames a second, slowest %.1f ms"), *Stop[0], Frames / FMath::Max(0.001f, Watched), Slowest * 1000);
		UE_LOG(LogTemp, Display, TEXT("LogBrine shot %s: camera %s, focus %s, %s"), *Stop[0], *GetActorLocation().ToCompactString(), *Focus.ToCompactString(), *Match.Count());
		FScreenshotRequest::RequestScreenshot(Folder / Stop[0] + TEXT(".png"), FParse::Param(FCommandLine::Get(), TEXT("BrineHud")), false);
		bTourShot = true;
		TourWait = 0.6f;
		return;
	}
	Tour.RemoveAt(0);
	bTourPlaced = bTourShot = false;
	Slowest = Watched = 0;
	Frames = 0;
	TourWait = 3;
	if (Tour.IsEmpty()) FPlatformMisc::RequestExit(false);
}

void ABrineCamera::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Zoom = FMath::FInterpTo(Zoom, ZoomWanted, DeltaSeconds, 9);
	if (bDrift)
	{
		// Cuts from one fight or base to the next, gliding slowly past each.
		const ABrineGameMode* Shown = GetWorld()->GetAuthGameMode<ABrineGameMode>();
		if (SceneLeft < SceneLength - 3 && SceneLeft > 0 && Shown && Shown->Match && Shown->Match->Sim && Blocked(*Shown->Match, GetActorTransform())) SceneLeft = 0;
		if ((SceneLeft -= DeltaSeconds) <= 0 && Shown && Shown->Match && Shown->Match->Sim)
		{
			SceneLeft = SceneLength;
			const brine::World& Sim = *Shown->Match->Sim;
			const bool bFight = Shown->Match->Thickest(Scene) >= 5;
			SceneTurn = FMath::FRandRange(-50.0f, 50.0f);
			SceneFar = FMath::FRandRange(4600.0f, 5800.0f);
			if (!bFight)
			{
				do SceneSeat = (SceneSeat + 1) % brine::kPlayers;
				while (!Sim.players[SceneSeat].alive && Sim.winner() < 0);
				const brine::Vec Home = Sim.map.starts[SceneSeat];
				Scene = FVector2D(Home.x.toDouble(), Home.y.toDouble());
				// Bases are seen from behind, with the rest of the seabed beyond them.
				SceneTurn = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(brine::Map::kSize / 2 - Scene.Y, brine::Map::kSize / 2 - Scene.X))) + FMath::FRandRange(-30.0f, 30.0f);
				SceneFar = FMath::FRandRange(6400.0f, 7600.0f);
			}
			const FVector At(Scene.X * ABrineMatch::CellSize, Scene.Y * ABrineMatch::CellSize, FMath::Max(Shown->Match->GroundHeight(Scene.X, Scene.Y), 0.0) * 100);
			const float Middle = SceneTurn;
			for (int32 Try = 1; Try <= 8 && Blocked(*Shown->Match, SceneView(At, SceneTurn)); ++Try) SceneTurn = Middle + (Try % 2 ? 1 : -1) * 18.0f * Try;
			Glide = FVector2D(0.12, 0.12) * (FMath::RandBool() ? 1 : -1);
			if (const APlayerController* Player = GetController<APlayerController>()) Player->PlayerCameraManager->StartCameraFade(1, 0, 1.1f, FLinearColor::Black);
		}
		LookAt(Scene + Glide * (SceneLength / 2 - SceneLeft));
	}
	else if (Tour.IsEmpty()) Slide(Push * Distance() * 0.8 * DeltaSeconds / ABrineMatch::CellSize);
	const ABrineGameMode* Mode = GetWorld()->GetAuthGameMode<ABrineGameMode>();
	if (Mode && Mode->Match && Mode->Match->Sim)
	{
		FollowTour(*Mode->Match, DeltaSeconds);
		const double Ground = FMath::Max(Mode->Match->GroundHeight(Focus.X / ABrineMatch::CellSize, Focus.Y / ABrineMatch::CellSize), 0.0) * 100.0;
		Focus.Z = FMath::FInterpTo(Focus.Z, Ground, static_cast<double>(DeltaSeconds), 3.0);
	}
	if (Mode && Mode->Match && Mode->Match->Sim)
	{
		Mode->Sound->Focus = Focus;
		Mode->Sound->Distance = Distance();
		const double Low = brine::kLowWater.toDouble();
		Mode->Sound->Sea = static_cast<float>((Mode->Match->Sim->water.toDouble() - Low) / (brine::kHighWater.toDouble() - Low));
		Mode->Sound->bQuiet = bDrift || Mode->Match->bPaused;
	}
	if (bDrift)
	{
		// Low and close, with the menu's side of the picture left free.
		SetActorTransform(SceneView(Focus, SceneTurn + (SceneLength / 2 - SceneLeft) * 0.8f));
		return;
	}
	const FRotator Look(FMath::Lerp(-38.0f, -56.0f, FMath::Sqrt(Zoom)), 0, 0);
	SetActorLocationAndRotation(Focus - Look.Vector() * Distance(), Look);
}

FTransform ABrineCamera::SceneView(const FVector& At, float Turn) const
{
	const FRotator Low(-19, Turn, 0);
	return FTransform(Low, At + FVector(0, 0, 250) - Low.Vector() * SceneFar - FRotationMatrix(Low).GetUnitAxis(EAxis::Y) * SceneFar * 0.13);
}

bool ABrineCamera::Blocked(const ABrineMatch& Match, const FTransform& View) const
{
	for (const brine::Unit& U : Match.Sim->units)
	{
		if (U.def->move != brine::Move::Air) continue;
		const FVector Off = View.InverseTransformPositionNoScale(Match.ToWorld(U.pos) + FVector(0, 0, 1100));
		if (Off.X > -600 && Off.X < SceneFar * 0.62 && FVector2D(Off.Y, Off.Z).Size() < 700 + FMath::Max(Off.X, 0.0) * 0.45) return true;
	}
	return false;
}

ABrineGameMode::ABrineGameMode()
{
	DefaultPawnClass = ABrineCamera::StaticClass();
	Sound = CreateDefaultSubobject<UBrineSound>(TEXT("Sound"));
	PrimaryActorTick.bCanEverTick = true;
}

void ABrineGameMode::StartPlay()
{
	Super::StartPlay();
	Link = MakeShared<FBrineLink>();
	Robot = MakeShared<FBrineRobot>();
	// Working this out takes a moment, so it's done before anybody asks for it.
	Async(EAsyncExecution::Thread, [] { BrineSave::Rules(); });
	FParse::Value(FCommandLine::Get(), TEXT("BrineSaveAt="), TestSave);
	FParse::Value(FCommandLine::Get(), TEXT("BrineQuitAt="), TestQuit);
	Hud = SNew(SBrineHud).Mode(this);
	if (Robot->Active()) Hud->Listen = FBrineRobot::Pointer;
	GetWorld()->GetGameViewport()->AddViewportWidgetContent(Hud.ToSharedRef(), 10);
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Player->SetShowMouseCursor(true);
		FInputModeUIOnly Input;
		Input.SetWidgetToFocus(Hud);
		Input.SetLockMouseToViewportBehavior(EMouseLockMode::LockInFullscreen);
		Player->SetInputMode(Input);
	}
	// Two copies on one machine, for testing: one hosts and starts once this many guests are in, the other joins.
	FString Address;
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineHost="), TestGuests))
	{
		Link->Host(TEXT("Host"), FBrineSetup(), true);
		Hud->Show(SBrineHud::EScreen::Setup);
		ShowTitle();
		return;
	}
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineJoin="), Address))
	{
		Link->Join(Address, TEXT("Guest"));
		ShowTitle();
		return;
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("BrineLoad")))
	{
		if (Resume(FPaths::ProjectSavedDir() / TEXT("SaveGames/test.brine"))) return;
		UE_LOG(LogTemp, Error, TEXT("LogBrine save: couldn't read it"));
	}
	// Straight into a match, for testing: a faction from 0 to 3, or -1 to watch.
	int32 Quick = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("BrinePlay="), Quick))
	{
		FBrineSetup Setup;
		if (Quick >= 0)
		{
			Setup.Me = 0;
			Setup.Skill[0] = FParse::Param(FCommandLine::Get(), TEXT("BrineHelp")) ? 1 : FBrineSetup::Person;
			Swap(Setup.Factions[0], Setup.Factions[Quick]);
		}
		NewMatch(Setup);
		// For pictures of the menus: 0 title, 1 setup, 2 online, 3 load, 4 play, 5 pause, 6 over, 7 settings, 8 field guide.
		int32 Screen = static_cast<int32>(SBrineHud::EScreen::Play);
		FParse::Value(FCommandLine::Get(), TEXT("BrineScreen="), Screen);
		Hud->Show(static_cast<SBrineHud::EScreen>(FMath::Clamp(Screen, 0, 8)));
		Hud->Lift();
	}
	else ShowTitle();
}

void ABrineGameMode::EndPlay(const EEndPlayReason::Type Why)
{
	if (Hud && GetWorld()->GetGameViewport()) GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Hud.ToSharedRef());
	Hud.Reset();
	Link->Close();
	Super::EndPlay(Why);
}

void ABrineGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bMeasured) MeasurePicture();
	Robot->Tick(DeltaSeconds);
	Link->Tick();
	if (TestSave > 0 || TestQuit > 0) RunTests();
	if (TestGuests > 0 && Link->State() == FBrineLink::EState::Lobby && Algo::CountIf(Link->Names, [](const FString& Name) { return !Name.IsEmpty(); }) > TestGuests) Link->Start();
	FBrineSetup Setup;
	if (Link->TakeStart(Setup))
	{
		NewMatch(Setup);
		Link->Drive(*Match);
		Hud->Show(SBrineHud::EScreen::Play);
		Hud->Curtain(&Setup, 1.6f, nullptr);
	}
}

void ABrineGameMode::RunTests()
{
	if (!Match || !Match->Sim || Match->Setup.Me < 0) return;
	const int32 Tick = Match->Sim->tick;
	if (TestSave > 0 && Tick >= brine::secs(TestSave))
	{
		TestSave = 0;
		UE_LOG(LogTemp, Display, TEXT("LogBrine save: %s at tick %d after %d turns with orders"), BrineSave::Write(*Match, TEXT("test")) ? TEXT("written") : TEXT("FAILED"), Tick, Match->Past.Num());
	}
	if (TestQuit > 0 && Tick >= brine::secs(TestQuit))
	{
		TestQuit = 0;
		int32 Given = 0;
		for (const FBrinePast& Turn : Match->Past) Given += static_cast<int32>(Turn.Orders.size());
		UE_LOG(LogTemp, Display, TEXT("LogBrine test: %d orders given"), Given);
		for (int32 i = 0; i < brine::kPlayers; ++i)
		{
			const auto Owned = [i](const auto& Thing) { return Thing.owner == i; };
			UE_LOG(LogTemp, Display, TEXT("LogBrine test: seat %d has %d units, %d buildings, mined %d"), i, static_cast<int32>(Algo::CountIf(Match->Sim->units, Owned)), static_cast<int32>(Algo::CountIf(Match->Sim->structures, Owned)), Match->Sim->players[i].mined);
		}
		UE_LOG(LogTemp, Display, TEXT("LogBrine test: ends at tick %d with %llx, %d turns with orders, link %s, agreed %d times"), Tick, Match->Sim->hash(), Match->Past.Num(), Link->bOutOfStep ? TEXT("OUT OF STEP") : TEXT("fine"), Link->Agreed);
		FPlatformMisc::RequestExit(false);
	}
}

bool ABrineGameMode::Resume(const FString& File)
{
	FBrineSetup Setup;
	if (!BrineSave::Read(File, Setup)) return false;
	NewMatch(Setup);
	Hud->Show(SBrineHud::EScreen::Play);
	return true;
}

void ABrineGameMode::NewMatch(const FBrineSetup& Setup)
{
	if (Match) Match->Destroy();
	Match = GetWorld()->SpawnActor<ABrineMatch>();
	Match->Begin(Setup);
	Match->Sound = Sound;
	if (Setup.Me >= 0) FParse::Value(FCommandLine::Get(), TEXT("BrineSpeed="), Match->Speed);
	if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
		if (ABrineCamera* Camera = Player->GetPawn<ABrineCamera>())
		{
			Camera->bDrift = false;
			if (Setup.Me >= 0) Camera->LookAt(FVector2D(Match->Sim->map.starts[Setup.Me].x.toDouble(), Match->Sim->map.starts[Setup.Me].y.toDouble()));
		}
	Hud->Reset();
}

void ABrineGameMode::ShowTitle()
{
	if (Link->State() == FBrineLink::EState::Playing) Link->Close();
	FBrineSetup Setup;
	Setup.Seed = FMath::Rand();
	Setup.Seabed = static_cast<brine::Seabed>(FMath::RandHelper(static_cast<int32>(brine::Seabed::Count)));
	Setup.Warp = 600; // Long enough for the first armies to meet.
	NewMatch(Setup);
	if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
		if (ABrineCamera* Camera = Player->GetPawn<ABrineCamera>()) Camera->bDrift = true;
	Hud->Show(SBrineHud::EScreen::Title);
}
