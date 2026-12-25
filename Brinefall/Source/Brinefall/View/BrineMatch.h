#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Sim/Ai.h"
#include "View/BrineChart.h"

#include <memory>

#include "BrineMatch.generated.h"

class UBrineEffects;
class UBrineSound;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UProceduralMeshComponent;
class UStaticMeshComponent;
class UTexture2D;

/** Who plays, as what, and where. */
/** What people ordered on one tick, and which seats computers took over then. */
struct FBrinePast
{
	int32 Tick = 0;
	uint8 Left = 0;
	std::vector<brine::Command> Orders;
};

struct FBrineSetup
{
	static constexpr int32 Person = -1;
	static constexpr int32 Empty = -2;

	uint64 Seed = 7;
	brine::Seabed Seabed = brine::Seabed::Channel;
	brine::Faction Factions[brine::kPlayers] = {brine::Faction::Meridian, brine::Faction::Kharsa, brine::Faction::Orchard, brine::Faction::Boreal};
	int32 Skill[brine::kPlayers] = {1, 1, 1, 1}; // A brine::Skill, Person or Empty.
	int32 Me = INDEX_NONE; // The seat this computer plays, or none to watch.
	int32 Warp = 0;        // Seconds to play before the first picture.
	// For carrying on with a saved match: everything that was ordered in it, and where it had got to.
	TArray<FBrinePast> Past;
	int32 ResumeTick = 0;
	uint64 ResumeHash = 0;
};

/** How a part of a model is driven. The names match kit.py, which explains each one. */
enum class EMotion : uint8 { Still, Aim, Recoil, Strike, Spin, Roll, Step, Knee, Sway, Bob };

/** Runs one match and draws it. The simulation decides everything; this only shows it. */
UCLASS()
class ABrineMatch : public AActor
{
	GENERATED_BODY()

public:
	ABrineMatch();

	/** Builds the ground and the players. Call it once, straight after spawning. */
	void Begin(const FBrineSetup& NewSetup);
	virtual void Tick(float DeltaSeconds) override;

	/** Asks for something on behalf of the person playing. It happens on the next step. */
	void Send(brine::Command Command);

	/** Unreal centimetres for a place on the map, on the ground or on the water. */
	FVector ToWorld(brine::Vec At) const;
	/** Ground height in metres, smoothed between cells. X and Y are in cells. */
	double GroundHeight(double X, double Y) const;
	/** Where a unit is drawn right now, which is smoother than where the rules have it. */
	bool Whereabouts(brine::Id Id, FVector& Out) const;
	/** Whether the person playing may know about these. */
	bool Shows(const brine::Unit& U) const;
	bool Shows(const brine::Structure& S) const;
	/** 0 never seen, 1 seen before, 2 in sight. */
	int32 Sight(int32 X, int32 Y) const;
	double StructureHeight(const brine::Structure& S) const;

	/** How much is being drawn, for the log. */
	FString Count() const;
	/** Where the most units are close to their enemies, in cells. Returns how many enemies that is. */
	int32 Thickest(FVector2D& At) const;

	/** Draws a building that isn't there yet, for placing it. Role::Count shows none. */
	void SetGhost(brine::Role Kind, int32 X, int32 Y, bool bAllowed);
	void SetSelected(const TArray<brine::Id>& Ids) { Selected = Ids; }
	const TArray<int32>& FinalTicks() const { return OutAt; }
	/** What everybody's army was worth, taken every five seconds. */
	struct FWorth
	{
		int32 Of[brine::kPlayers] = {};
	};
	TArray<FWorth> Worth;

	std::unique_ptr<brine::World> Sim;
	FBrineSetup Setup;
	/** Every order so far, for saving. */
	TArray<FBrinePast> Past;
	/** For playing with others. Orders go out through Relay, and each tick waits until NextTurn knows what everybody ordered. */
	TFunction<void(brine::Command)> Relay;
	TFunction<bool(int32 Tick, uint64 Hash, std::vector<brine::Command>& Orders, uint8& Left)> NextTurn;
	TFunction<int32()> TurnsAhead;
	bool Online() const { return static_cast<bool>(NextTurn); }
	/** How long this has been waiting to hear from the host, in seconds. */
	float Stalled = 0;
	float Speed = 1;
	bool bPaused = false;
	/** Everything that happened since the interface last looked. It empties this. */
	TArray<brine::Event> News;

	static constexpr double CellSize = 400.0;

	UPROPERTY() TObjectPtr<UTexture2D> MapPicture;
	/** The game's own, so that music carries on from one match to the next. */
	UPROPERTY() TObjectPtr<UBrineSound> Sound;

private:
	/** One moving piece of a model, drawn for every copy of that model at once. */
	struct FPart
	{
		TObjectPtr<UInstancedStaticMeshComponent> Mesh;
		FVector Offset = FVector::ZeroVector;
		int32 Parent = INDEX_NONE;
		EMotion Kind = EMotion::Still;
		int32 Axis = 0;
		float Amount = 0;
		float Rate = 0;
		float Phase = 0;
		TArray<FTransform> Places;
		TArray<FTransform> PlacesBefore;
		bool bMoved = false;
		TArray<FVector4f> Paint; // Team colour, and how burnt it is.
		TArray<FVector4f> Painted;
	};
	struct FLook
	{
		TArray<FPart> Parts;
		TArray<uint32> Who; // Whose copy each instance is, in order.
		TArray<uint32> WhoBefore;
		double Height = 300; // Centimetres, for sinking and rising.
		bool bAims = false;
		bool bWalks = false;
		bool bBlock = false;
	};
	struct FPose
	{
		FVector2D From = FVector2D::ZeroVector;
		FVector2D To = FVector2D::ZeroVector;
		float YawFrom = 0;
		float YawTo = 0;
		float AimFrom = 0;
		float AimTo = 0;
		float WalkedFrom = 0; // Metres.
		float WalkedTo = 0;
		double Fired = -100;
		int32 Cargo = 0;
	};
	/** What a model needs to know to pose itself. */
	struct FMood
	{
		float Turn = 0; // Of the turret, from the hull, in degrees.
		float Walked = 0;
		double Clock = 0;
		float Fired = 0;
		float Burnt = 0;
		float Toss = -1; // Seconds since the turret blew off.
		int32 Owner = 0;
		uint32 Who = 0;
	};
	/** Something destroyed, still lying there. */
	struct FHusk
	{
		const FLook* Look;
		FTransform Place;
		FMood Mood;
		double Since;
		double Lasts;
		bool bBody;
		bool bBuilding;
		double Fall;
	};

	bool StepSim();
	/** Computers play these seats from here on, one bit to each. */
	void Replace(uint8 Seats);
	uint8 Taken = 0;
	std::unique_ptr<brine::Ai> Auto;
	int32 AutoTick = -1;
	void Watch(const brine::Event& Event);
	void BuildTerrain();
	void BuildScenery();
	void BuildLooks();
	void Fit(FLook& Look, const FString& Asset);
	FLook& LookOf(const brine::Structure& S) { return StructureLooks[static_cast<int32>(Sim->players[S.owner].faction) * static_cast<int32>(brine::Role::Count) + static_cast<int32>(S.role)]; }
	FTransform PlaceUnit(const brine::UnitDef& Def, const FPose& Pose, float Alpha, FMood& Mood) const;
	void Draw(FLook& Look, const FTransform& Body, const FMood& Mood);
	void DrawUnits(float Alpha);
	void DrawStructures(float Alpha);
	void DrawHusks();
	void DrawCrystals();
	void UpdateSight(float DeltaSeconds);
	void Flush(FLook& Look);
	UInstancedStaticMeshComponent* NewInstances(UStaticMesh* Mesh, bool bShadow = true);

	std::vector<brine::Ai> Computers;
	std::vector<brine::Command> Orders;
	TArray<FLook> UnitLooks;      // One for each of brine::allUnits().
	TArray<FLook> StructureLooks; // One for each role of each faction.
	TMap<uint32, FPose> Poses;
	TMap<uint32, FPose> TowerPoses;
	TArray<FHusk> Husks;
	uint32 HuskCount = 0;
	TArray<brine::Id> Selected;
	TSet<uint32> Known; // Enemy buildings seen at least once.
	TArray<float> SightNow; // For each cell, sliding towards what it should be.
	TArray<uint8> Explored;
	double Clock = 0;
	double Behind = 0;
	double SightDue = 0;
	bool bShowroom = false;
	int32 CrystalsDue = 0;
	FBrineChart Chart;
	TArray<int32> OutAt; // When each player was knocked out, or 0.

	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Terrain;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Water;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ghost;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GhostPaint;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Seabed;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Rings;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Crystals;
	UPROPERTY() TObjectPtr<UTexture2D> SightMap;
	UPROPERTY() TObjectPtr<class UPostProcessComponent> Grade;
	UPROPERTY() TObjectPtr<UBrineEffects> Effects;
};
