#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "View/BrineMatch.h"

#include "BrineGame.generated.h"

class FBrineLink;
class FBrineRobot;

/** Picture quality from 0, low, to 3, best. Leaves the window as it is. */
void SetBrinePicture(int32 Level);
int32 GetBrinePicture();
/** Settles how finely to draw for a picture this many pixels high. Costs nothing while neither has changed. */
void FitBrinePicture(int32 High);
/** How fast the view moves, 1 being ordinary. */
void SetBrineScroll(float Speed);
float GetBrineScroll();
class SBrineHud;
class UBrineSound;
class UCameraComponent;

/** The player's eye: slides over the map, and tilts down as it pulls away. */
UCLASS()
class ABrineCamera : public APawn
{
	GENERATED_BODY()

public:
	ABrineCamera();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Which way to slide: x is up the screen, y is to the right. */
	FVector2D Push = FVector2D::ZeroVector;
	void ZoomBy(float Amount) { ZoomWanted = FMath::Clamp(ZoomWanted + Amount, 0.0f, 1.0f); }
	void LookAt(const FVector2D& Cell);
	/** Slides by a distance in cells. */
	void Slide(const FVector2D& Cells) { LookAt(FVector2D(Focus.X, Focus.Y) / ABrineMatch::CellSize + Cells); }
	double Distance() const { return FMath::Lerp(2200.0, 17000.0, static_cast<double>(Zoom)); }
	/** Drifts over the battle by itself, behind the title. */
	bool bDrift = false;

private:
	/** Where the title's camera stands for a turn round the focus. */
	FTransform SceneView(const FVector& At, float Turn) const;
	/** Whether an aircraft would fill the title's picture. */
	bool Blocked(const ABrineMatch& Match, const FTransform& View) const;
	void FollowTour(const ABrineMatch& Match, float DeltaSeconds);

	TArray<FString> Tour;
	float TourWait = 0;
	float Slowest = 0; // Frame times at this stop, for the log.
	float Watched = 0;
	int32 Frames = 0;
	bool bTourPlaced = false;
	bool bTourShot = false;
	FVector Focus = FVector(8800, 8800, 0);
	static constexpr float SceneLength = 14;
	float SceneLeft = 0;
	int32 SceneSeat = -1;
	FVector2D Scene = FVector2D(64, 64);
	FVector2D Glide = FVector2D::ZeroVector;
	float SceneTurn = 0;
	float SceneFar = 5000;
	float Zoom = 0.5f;
	float ZoomWanted = 0.5f;

	UPROPERTY() TObjectPtr<UCameraComponent> Eye;
};

UCLASS()
class ABrineGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ABrineGameMode();
	virtual void StartPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;

	/** Ends whatever is running and starts this instead. */
	void NewMatch(const FBrineSetup& Setup);
	/** Carries on with a saved match. */
	bool Resume(const FString& File);
	/** Computers playing each other, to look at behind the title. */
	void ShowTitle();

	UPROPERTY() TObjectPtr<ABrineMatch> Match;
	UPROPERTY() TObjectPtr<UBrineSound> Sound;
	/** The other players' computers. Never null while the game runs. */
	TSharedPtr<FBrineLink> Link;
	UPROPERTY() TArray<TObjectPtr<UObject>> Kept; // Pictures the interface draws, which nothing else holds on to.

private:
	TSharedPtr<SBrineHud> Hud;
	void RunTests();
	void MeasurePicture();
	bool bMeasured = false;
	TSharedPtr<FBrineRobot> Robot;
	int32 TestGuests = 0;
	int32 TestSave = 0;
	int32 TestQuit = 0;
};
