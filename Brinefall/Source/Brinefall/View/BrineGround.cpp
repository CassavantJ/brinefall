// The seabed and what lies on it: terrain, water, crystal, scenery, and what the player has seen of it.
#include "View/BrineMatch.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "RHI.h"

namespace
{

constexpr int32 kSide = brine::Map::kSize;
constexpr int32 kPicture = 256;

UStaticMesh* Model(const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Units/%s/%s_Hull.%s_Hull"), Name, Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); }

/** The same for a cell every time, so nothing jumps about. */
FRandomStream Dice(int32 X, int32 Y, int32 Salt) { return FRandomStream(X * 73856093 ^ Y * 19349663 ^ Salt * 83492791); }

void Upload(UTexture2D* Texture, int32 Size, int32 Bytes, const uint8* Pixels)
{
	const SIZE_T Length = static_cast<SIZE_T>(Size) * Size * Bytes;
	uint8* Copy = static_cast<uint8*>(FMemory::Malloc(Length));
	FMemory::Memcpy(Copy, Pixels, Length);
	auto* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, Size, Size);
	Texture->UpdateTextureRegions(0, 1, Region, Size * Bytes, Bytes, Copy, [](uint8* Data, const FUpdateTextureRegion2D* Regions) {
		FMemory::Free(Data);
		delete Regions;
	});
}

UTexture2D* Blank(int32 Size, EPixelFormat Format, bool bSrgb)
{
	UTexture2D* Texture = UTexture2D::CreateTransient(Size, Size, Format);
	Texture->SRGB = bSrgb;
	Texture->Filter = TF_Bilinear;
	Texture->AddressX = Texture->AddressY = TA_Clamp;
	Texture->NeverStream = true;
	Texture->UpdateResource();
	return Texture;
}

} // namespace

double ABrineMatch::GroundHeight(double X, double Y) const
{
	// Catmull-Rom through the cell centres.
	const double Px = X - 0.5;
	const double Py = Y - 0.5;
	const int32 Ix = FMath::FloorToInt32(Px);
	const int32 Iy = FMath::FloorToInt32(Py);
	const auto Weights = [](double T, double (&W)[4]) {
		W[0] = ((-0.5 * T + 1.0) * T - 0.5) * T;
		W[1] = (1.5 * T - 2.5) * T * T + 1.0;
		W[2] = ((-1.5 * T + 2.0) * T + 0.5) * T;
		W[3] = (0.5 * T - 0.5) * T * T;
	};
	double Wx[4];
	double Wy[4];
	Weights(Px - Ix, Wx);
	Weights(Py - Iy, Wy);
	double Height = 0;
	for (int32 J = 0; J < 4; ++J)
		for (int32 I = 0; I < 4; ++I)
			Height += Wx[I] * Wy[J] * Sim->map.at(FMath::Clamp(Ix + I - 1, 0, kSide - 1), FMath::Clamp(Iy + J - 1, 0, kSide - 1)).height.toDouble();
	return Height;
}

void ABrineMatch::BuildTerrain()
{
	const auto Lumps = [](double X, double Y) { return FMath::PerlinNoise2D(FVector2D(X * 0.9, Y * 0.9)) * 0.10 + FMath::PerlinNoise2D(FVector2D(X * 0.31 + 50, Y * 0.31)) * 0.16; };
	// Two sheets: the map itself in fine detail, and a coarse one that carries on past its edges.
	const auto Sheet = [&](int32 Section, double From, double To, int32 Side, bool bBeyond) {
		const double Step = (To - From) / (Side - 1); // In cells.
		TArray<double> Heights;
		Heights.SetNumUninitialized(Side * Side);
		for (int32 Y = 0; Y < Side; ++Y)
			for (int32 X = 0; X < Side; ++X)
			{
				const double Cx = From + X * Step;
				const double Cy = From + Y * Step;
				double Metres = GroundHeight(Cx, Cy) + Lumps(Cx, Cy);
				if (!bBeyond && (X == 0 || Y == 0 || X == Side - 1 || Y == Side - 1))
				{
					// Along the edge it follows the coarse sheet's straight lines, so the two meet without a gap.
					const double Ax = FMath::FloorToDouble(Cx);
					const double Ay = FMath::FloorToDouble(Cy);
					const double Bx = FMath::CeilToDouble(Cx);
					const double By = FMath::CeilToDouble(Cy);
					Metres = FMath::Lerp(GroundHeight(Ax, Ay) + Lumps(Ax, Ay), GroundHeight(Bx, By) + Lumps(Bx, By), FMath::Max(Cx - Ax, Cy - Ay));
				}
				if (bBeyond)
				{
					// Dunes rise outside the map and close the view.
					const double Out = FMath::Max3(0.0, FMath::Max(-Cx, Cx - kSide), FMath::Max(-Cy, Cy - kSide));
					const bool bInside = Cx > 0.01 && Cy > 0.01 && Cx < kSide - 0.01 && Cy < kSide - 0.01;
					Metres += Out > 0 ? FMath::Min(Out * 0.16, 5.0) * (0.75 + FMath::PerlinNoise2D(FVector2D(Cx * 0.07, Cy * 0.07))) : bInside ? -0.6 : 0.0;
				}
				Heights[Y * Side + X] = Metres * 100.0;
			}
		TArray<FVector> Points;
		TArray<FVector> Normals;
		TArray<FVector2D> Uvs;
		TArray<FLinearColor> Surfaces;
		TArray<FProcMeshTangent> Tangents;
		TArray<int32> Triangles;
		const auto At = [&](int32 X, int32 Y) { return Heights[FMath::Clamp(Y, 0, Side - 1) * Side + FMath::Clamp(X, 0, Side - 1)]; };
		for (int32 Y = 0; Y < Side; ++Y)
		{
			for (int32 X = 0; X < Side; ++X)
			{
				const double Height = At(X, Y);
				const FVector Normal = FVector(At(X - 1, Y) - At(X + 1, Y), At(X, Y - 1) - At(X, Y + 1), 2 * Step * CellSize).GetSafeNormal();
				const double Cx = From + X * Step;
				const double Cy = From + Y * Step;
				Points.Emplace(Cx * CellSize, Cy * CellSize, Height);
				Normals.Add(Normal);
				Uvs.Emplace(Cx * CellSize / 1200.0, Cy * CellSize / 1200.0);
				Tangents.Emplace(1, 0, 0);

				// Salt dries on the middle ground, mud lies in the channels, and cliffs show their rock.
				const double Drift = FMath::PerlinNoise2D(FVector2D(Cx * 0.13, Cy * 0.13)) + 0.5 * FMath::PerlinNoise2D(FVector2D(Cx * 0.42, Cy * 0.42 + 9));
				const double Metres = Height / 100.0;
				const double Salt = FMath::SmoothStep(-0.05, 0.35, Drift + 0.25 - FMath::Abs(Metres - 0.2) * 0.16);
				const double Mud = 1.0 - FMath::SmoothStep(-2.8, -1.2, Metres + Drift * 1.4);
				const double Rock = 1.0 - FMath::SmoothStep(0.80, 0.93, Normal.Z + Drift * 0.02);
				Surfaces.Emplace(static_cast<float>(Salt), static_cast<float>(Mud), static_cast<float>(Rock), 1.0f);
				if (X + 1 == Side || Y + 1 == Side) continue;
				if (bBeyond && Cx > 1 && Cy > 1 && Cx < kSide - 2 && Cy < kSide - 2) continue;
				const int32 I = Y * Side + X;
				Triangles.Append({I, I + Side, I + 1, I + 1, I + Side, I + Side + 1});
			}
		}
		Terrain->CreateMeshSection_LinearColor(Section, Points, Triangles, Normals, Uvs, Surfaces, Tangents, false, false);
		if (Seabed) Terrain->SetMaterial(Section, Seabed);
	};
	if (UMaterialInterface* Ground = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Ground/M_Seabed.M_Seabed"))) Seabed = UMaterialInstanceDynamic::Create(Ground, this);
	Sheet(0, 0, kSide, kSide * 4 + 1, false);
	Sheet(1, -48, kSide + 48, kSide + 96 + 1, true);

	Water->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
	if (UMaterialInterface* Sea = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Ground/M_Water.M_Water"))) {
		// Heights in metres, so the water knows how deep it is anywhere.
		constexpr int32 Fine = kSide * 2;
		UTexture2D* Depth = Blank(Fine, PF_R16F, false);
		TArray<FFloat16> Heights;
		Heights.Reserve(Fine * Fine);
		for (int32 Y = 0; Y < Fine; ++Y)
			for (int32 X = 0; X < Fine; ++X) Heights.Add(FFloat16(static_cast<float>(GroundHeight((X + 0.5) / 2, (Y + 0.5) / 2))));
		Upload(Depth, Fine, 2, reinterpret_cast<const uint8*>(Heights.GetData()));
		UMaterialInstanceDynamic* Wet = UMaterialInstanceDynamic::Create(Sea, this);
		Wet->SetTextureParameterValue(TEXT("Depth"), Depth);
		Water->SetMaterial(0, Wet);
	}
	Water->SetWorldScale3D(FVector(kSide * CellSize / 100.0 * 3, kSide * CellSize / 100.0 * 3, 1));
	Water->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	SightMap = Blank(kSide, PF_G8, false);
	MapPicture = Blank(kPicture, PF_B8G8R8A8, true);
	Chart.Survey(Sim->map, kPicture);
	if (UMaterialInterface* Fog = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Effects/M_Fog.M_Fog")))
	{
		UMaterialInstanceDynamic* Mine = UMaterialInstanceDynamic::Create(Fog, this);
		Mine->SetTextureParameterValue(TEXT("Sight"), SightMap);
		Mine->SetScalarParameterValue(TEXT("Across"), static_cast<float>(kSide * CellSize));
		Grade->Settings.WeightedBlendables.Array.Empty();
		Grade->Settings.AddBlendable(Mine, 1);
	}
}

void ABrineMatch::BuildScenery()
{
	Crystals.Reset();
	for (const TCHAR* Name : {TEXT("HalciteA"), TEXT("HalciteB"), TEXT("HalciteC")})
	{
		UStaticMesh* Mesh = Model(Name);
		if (!Mesh) Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
		Crystals.Add(NewInstances(Mesh));
	}
	CrystalsDue = 0;
	if (bShowroom) return;

	enum class EWhere : uint8 { Cliff, Dry, Low, Edge };
	struct FScatter
	{
		const TCHAR* Name;
		int32 Tries;
		float Small;
		float Large;
		EWhere Where;
		int32 Group = 0; // Smaller ones lying around each.
	};
	static const FScatter kScatter[] = {
		{TEXT("RockA"), 900, 0.7f, 1.7f, EWhere::Cliff}, {TEXT("RockB"), 900, 0.7f, 1.6f, EWhere::Cliff}, {TEXT("RockC"), 1100, 0.16f, 0.6f, EWhere::Dry, 4},
		{TEXT("RockB"), 900, 0.10f, 0.35f, EWhere::Dry, 5}, {TEXT("CoralA"), 260, 0.6f, 1.3f, EWhere::Cliff}, {TEXT("CoralB"), 520, 0.4f, 1.1f, EWhere::Low, 2},
		{TEXT("KelpA"), 900, 0.6f, 1.4f, EWhere::Low, 2}, {TEXT("ShipRibs"), 14, 0.8f, 1.1f, EWhere::Cliff}, {TEXT("Shipwreck"), 7, 0.9f, 1.1f, EWhere::Edge},
		{TEXT("RockA"), 260, 1.8f, 3.6f, EWhere::Edge}, {TEXT("Anchor"), 40, 0.8f, 1.1f, EWhere::Low}, {TEXT("CoralA"), 90, 1.2f, 2.4f, EWhere::Edge},
	};
	// Coral terraces have more of it, and the fleet's graveyard more wreckage.
	const auto Many = [&](const FScatter& Kind) {
		const FString Name = Kind.Name;
		const bool bCoral = Name.StartsWith(TEXT("Coral"));
		const bool bWreck = Name.StartsWith(TEXT("Ship")) || Name == TEXT("Anchor");
		if (Setup.Seabed == brine::Seabed::Steps && bCoral) return 3.5;
		if (Setup.Seabed == brine::Seabed::Fleet) return bWreck ? 3.0 : bCoral ? 0.5 : 1.0;
		if (Setup.Seabed == brine::Seabed::Narrows && Kind.Where == EWhere::Cliff) return 1.4;
		return 1.0;
	};
	for (const brine::Landmark& Mark : Sim->map.landmarks)
	{
		UStaticMesh* Mesh = Model(Mark.kind == brine::Landmark::Wreck ? TEXT("Shipwreck") : TEXT("OldLighthouse"));
		if (!Mesh) continue;
		const double X = Mark.at.x.toDouble();
		const double Y = Mark.at.y.toDouble();
		// A wreck looks a little different each time, but lies where the rules say it does.
		const bool bWreck = Mark.kind == brine::Landmark::Wreck;
		const int32 Flip = bWreck ? Dice(FMath::FloorToInt32(X), FMath::FloorToInt32(Y), 8).RandHelper(2) * 180 : 0;
		NewInstances(Mesh)->AddInstance(FTransform(FRotator(0, Mark.turns * 90 + Flip, 0), FVector(X * CellSize, Y * CellSize, GroundHeight(X, Y) * 100 - 20)), true);
	}
	FRandomStream Roll(static_cast<int32>(Setup.Seed) * 977 + 3);
	for (const FScatter& Kind : kScatter)
	{
		UStaticMesh* Mesh = Model(Kind.Name);
		if (!Mesh) continue;
		TArray<FTransform> Places;
		for (int32 i = 0; i < Kind.Tries * Many(Kind); ++i)
		{
			double X = Roll.FRandRange(0.0f, static_cast<float>(kSide));
			double Y = Roll.FRandRange(0.0f, static_cast<float>(kSide));
			const float Turn = Roll.FRandRange(0.0f, 360.0f);
			const float Size = Roll.FRandRange(Kind.Small, Kind.Large);
			const float Lean = Roll.FRandRange(-9.0f, 9.0f);
			if (Kind.Where == EWhere::Edge)
			{
				// Outside the map, where nothing needs to walk.
				const double Out = Roll.FRandRange(3.0f, 22.0f);
				switch (Roll.RandHelper(4))
				{
				case 0: X = -Out; break;
				case 1: X = kSide + Out; break;
				case 2: Y = -Out; break;
				default: Y = kSide + Out; break;
				}
			}
			else
			{
				const brine::Cell& Cell = Sim->map.at(FMath::FloorToInt32(X), FMath::FloorToInt32(Y));
				const double Height = Cell.height.toDouble();
				if (Cell.halciteMax > 0 || Cell.structure != 0 || (Kind.Where == EWhere::Cliff) != Cell.cliff) continue;
				if (Kind.Where == EWhere::Low && Height > -0.4) continue;
				if (Kind.Where == EWhere::Dry && Height < 0.5) continue;
				const bool bHome = std::any_of(std::begin(Sim->map.starts), std::end(Sim->map.starts), [&](brine::Vec S) { return FVector2D::Distance(FVector2D(S.x.toDouble(), S.y.toDouble()), FVector2D(X, Y)) < 12; });
				if (bHome && !Cell.cliff) continue;
				const bool bTaken = std::any_of(Sim->map.landmarks.begin(), Sim->map.landmarks.end(), [&](const brine::Landmark& L) { return FVector2D::Distance(FVector2D(L.at.x.toDouble(), L.at.y.toDouble()), FVector2D(X, Y)) < 8; });
				if (bTaken) continue;
			}
			const double Out = FMath::Max3(0.0, FMath::Max(-X, X - kSide), FMath::Max(-Y, Y - kSide));
			const double Ground = GroundHeight(X, Y) + (Out > 0 ? FMath::Min(Out * 0.16, 5.0) * (0.75 + FMath::PerlinNoise2D(FVector2D(X * 0.07, Y * 0.07))) : 0.0);
			Places.Add(FTransform(FRotator(Lean, Turn, Lean * 0.6f), FVector(X * CellSize, Y * CellSize, Ground * 100 - 12 * Size), FVector(Size)));
			for (int32 j = Kind.Group > 0 ? Roll.RandRange(0, Kind.Group) : 0; j > 0; --j)
			{
				const double Way = Roll.FRandRange(0.0f, UE_TWO_PI);
				const double Far = (0.5 + Roll.FRandRange(0.0f, 1.3f)) * FMath::Max(0.4f, Size);
				const double Gx = FMath::Clamp(X + FMath::Cos(Way) * Far, 0.0, kSide - 0.01);
				const double Gy = FMath::Clamp(Y + FMath::Sin(Way) * Far, 0.0, kSide - 0.01);
				const brine::Cell& Beside = Sim->map.at(FMath::FloorToInt32(Gx), FMath::FloorToInt32(Gy));
				if (Beside.halciteMax > 0 || Beside.cliff) continue;
				const float Less = Size * Roll.FRandRange(0.25f, 0.6f);
				Places.Add(FTransform(FRotator(Roll.FRandRange(-20.0f, 20.0f), Roll.FRandRange(0.0f, 360.0f), 0), FVector(Gx * CellSize, Gy * CellSize, GroundHeight(Gx, Gy) * 100 - 14 * Less), FVector(Less)));
			}
		}
		if (Places.IsEmpty()) continue;
		UInstancedStaticMeshComponent* Instances = NewInstances(Mesh);
		Instances->AddInstances(Places, false, true);
	}
}

void ABrineMatch::DrawCrystals()
{
	if (--CrystalsDue > 0) return;
	CrystalsDue = 20;
	TArray<FTransform> Places[3];
	for (int32 Y = 0; Y < kSide; ++Y)
	{
		for (int32 X = 0; X < kSide; ++X)
		{
			const brine::Cell& Cell = Sim->map.at(X, Y);
			if (Cell.halciteMax <= 0) continue;
			FRandomStream Roll = Dice(X, Y, 5);
			// Worked-out ground keeps a few stumps.
			const float Full = static_cast<float>(Cell.halcite) / Cell.halciteMax;
			const float Rich = FMath::Sqrt(FMath::Min(1.0f, Cell.halciteMax / 500.0f));
			const float Size = Rich * (0.18f + 0.82f * FMath::Pow(Full, 0.6f)) * Roll.FRandRange(0.8f, 1.2f);
			const double Px = X + Roll.FRandRange(0.25f, 0.75f);
			const double Py = Y + Roll.FRandRange(0.25f, 0.75f);
			Places[Roll.RandHelper(3)].Add(FTransform(FRotator(0, Roll.FRandRange(0.0f, 360.0f), 0), FVector(Px * CellSize, Py * CellSize, GroundHeight(Px, Py) * 100 - 6), FVector(Size)));
		}
	}
	for (int32 i = 0; i < Crystals.Num(); ++i)
	{
		if (Crystals[i]->GetInstanceCount() != Places[i].Num())
		{
			Crystals[i]->ClearInstances();
			Crystals[i]->AddInstances(Places[i], false, true);
		}
		else if (Places[i].Num() > 0) Crystals[i]->BatchUpdateInstancesTransforms(0, Places[i], true, true, true);
	}
}

int32 ABrineMatch::Sight(int32 X, int32 Y) const
{
	if (!brine::Map::inside(X, Y)) return 0;
	if (Setup.Me < 0) return 2;
	return Sim->sees(Setup.Me, {brine::Fix(X), brine::Fix(Y)}) ? 2 : Explored[Y * kSide + X] ? 1 : 0;
}

void ABrineMatch::UpdateSight(float DeltaSeconds)
{
	SightDue -= DeltaSeconds;
	if (SightDue > 0) return;
	const float Slide = static_cast<float>(FMath::Clamp((0.1 - SightDue) * 5, 0.0, 1.0));
	SightDue = 0.1;
	TArray<uint8> Bright;
	Bright.SetNumUninitialized(kSide * kSide);
	for (int32 Y = 0; Y < kSide; ++Y)
	{
		for (int32 X = 0; X < kSide; ++X)
		{
			const int32 I = Y * kSide + X;
			const int32 Now = Sight(X, Y);
			if (Now == 2) Explored[I] = 1;
			const float Want = Now == 2 ? 1.0f : Now == 1 ? 0.42f : 0.0f;
			SightNow[I] = FMath::FInterpConstantTo(SightNow[I], Want, Slide, 1);
			Bright[I] = static_cast<uint8>(SightNow[I] * 255);
		}
	}
	Upload(SightMap, kSide, 1, Bright.GetData());

	// The small map shows the ground as a chart, then darkens what the player doesn't know.
	TArray<FColor> Pixels;
	Chart.Draw(Sim->map, Sim->water.toDouble(), Pixels);
	for (int32 Py = 0; Py < kPicture; ++Py)
		for (int32 Px = 0; Px < kPicture; ++Px)
		{
			// Between cells, so that the edge of what's known is soft.
			const float X = FMath::Clamp(kSide - (Py + 0.5f) * kSide / kPicture - 0.5f, 0.0f, kSide - 1.001f);
			const float Y = FMath::Clamp((Px + 0.5f) * kSide / kPicture - 0.5f, 0.0f, kSide - 1.001f);
			const int32 I = static_cast<int32>(Y) * kSide + static_cast<int32>(X);
			const float Seen = FMath::Lerp(FMath::Lerp(SightNow[I], SightNow[I + 1], FMath::Frac(X)), FMath::Lerp(SightNow[I + kSide], SightNow[I + kSide + 1], FMath::Frac(X)), FMath::Frac(Y));
			FColor& C = Pixels[Py * kPicture + Px];
			const float Shown = 0.16f + 0.84f * Seen;
			C = FColor(static_cast<uint8>(C.R * Shown), static_cast<uint8>(C.G * Shown), static_cast<uint8>(C.B * Shown));
		}
	FBrineChart::Upload(MapPicture, kPicture, kPicture, 4, Pixels.GetData());
}
