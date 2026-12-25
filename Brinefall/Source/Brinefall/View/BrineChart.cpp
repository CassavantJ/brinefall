#include "View/BrineChart.h"

#include "Engine/Texture2D.h"

UTexture2D* FBrineChart::Blank(int32 Wide, int32 High, EPixelFormat Format, bool bSrgb)
{
	UTexture2D* Texture = UTexture2D::CreateTransient(Wide, High, Format);
	Texture->SRGB = bSrgb;
	Texture->Filter = TF_Bilinear;
	Texture->AddressX = Texture->AddressY = TA_Clamp;
	Texture->NeverStream = true;
	Texture->UpdateResource();
	return Texture;
}

void FBrineChart::Upload(UTexture2D* Texture, int32 Wide, int32 High, int32 Bytes, const void* Pixels)
{
	const SIZE_T Length = static_cast<SIZE_T>(Wide) * High * Bytes;
	uint8* Copy = static_cast<uint8*>(FMemory::Malloc(Length));
	FMemory::Memcpy(Copy, Pixels, Length);
	auto* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, Wide, High);
	Texture->UpdateTextureRegions(0, 1, Region, Wide * Bytes, Bytes, Copy, [](uint8* Data, const FUpdateTextureRegion2D* Regions) {
		FMemory::Free(Data);
		delete Regions;
	});
}

void FBrineChart::Survey(const brine::Map& Map, int32 Size)
{
	constexpr int32 Cells = brine::Map::kSize;
	Side = Size;
	Ground.SetNumUninitialized(Size * Size);
	Height.SetNumUninitialized(Size * Size);
	Cell.SetNumUninitialized(Size * Size);
	const auto At = [&](int32 X, int32 Y) { return static_cast<float>(Map.at(FMath::Clamp(X, 0, Cells - 1), FMath::Clamp(Y, 0, Cells - 1)).height.toDouble()); };
	const auto Smooth = [&](float X, float Y) {
		X -= 0.5f;
		Y -= 0.5f;
		const int32 Ix = FMath::FloorToInt32(X);
		const int32 Iy = FMath::FloorToInt32(Y);
		return FMath::Lerp(FMath::Lerp(At(Ix, Iy), At(Ix + 1, Iy), X - Ix), FMath::Lerp(At(Ix, Iy + 1), At(Ix + 1, Iy + 1), X - Ix), Y - Iy);
	};
	const float Step = static_cast<float>(Cells) / Size;
	for (int32 Py = 0; Py < Size; ++Py)
		for (int32 Px = 0; Px < Size; ++Px)
		{
			const float X = Cells - (Py + 0.5f) * Step;
			const float Y = (Px + 0.5f) * Step;
			const int32 I = Py * Size + Px;
			Cell[I] = FMath::Clamp(static_cast<int32>(Y), 0, Cells - 1) * Cells + FMath::Clamp(static_cast<int32>(X), 0, Cells - 1);
			Height[I] = Smooth(X, Y);
			// Slopes facing the light are bright and the others dark.
			const float North = Smooth(X + 0.9f, Y) - Smooth(X - 0.9f, Y);
			const float East = Smooth(X, Y + 0.9f) - Smooth(X, Y - 0.9f);
			const float Lit = FMath::Clamp(1.0f + (-North * 0.75f + East * 0.75f) * 0.42f, 0.35f, 1.75f);
			const float High = FMath::Clamp((Height[I] + 3) / 7, 0.0f, 1.0f);
			const uint32 Mix = static_cast<uint32>(Px * 73856093) ^ static_cast<uint32>(Py * 19349663);
			const float Grain = 0.95f + 0.10f * ((Mix * 2654435761u >> 24) / 255.0f);
			FLinearColor C = High < 0.5f ? FMath::Lerp(FLinearColor(0.075f, 0.070f, 0.058f), FLinearColor(0.20f, 0.155f, 0.10f), High * 2) : FMath::Lerp(FLinearColor(0.20f, 0.155f, 0.10f), FLinearColor(0.47f, 0.385f, 0.27f), High * 2 - 1);
			if (Map.cells[Cell[I]].cliff) C = FMath::Lerp(C, FLinearColor(0.045f, 0.040f, 0.036f), 0.8f);
			C *= Lit * Grain;
			C.A = 1;
			Ground[I] = C;
		}
}

void FBrineChart::Draw(const brine::Map& Map, double Sea, TArray<FColor>& Pixels) const
{
	Pixels.SetNumUninitialized(Side * Side);
	for (int32 I = 0; I < Pixels.Num(); ++I)
	{
		const brine::Cell& Here = Map.cells[Cell[I]];
		FLinearColor C = Ground[I];
		if (Here.halcite > 40) C = FMath::Lerp(C, FLinearColor(0.25f, 0.72f, 0.80f), 0.45f + 0.4f * FMath::Min(1.0f, Here.halcite / 500.0f));
		const float Under = static_cast<float>(Sea) - Height[I];
		if (Under > 0)
		{
			const FLinearColor Water = Here.frozen ? FLinearColor(0.62f, 0.75f, 0.82f) : FMath::Lerp(FLinearColor(0.035f, 0.22f, 0.25f), FLinearColor(0.006f, 0.060f, 0.095f), FMath::Min(1.0f, Under / 4));
			C = FMath::Lerp(C, Water, FMath::Min(0.90f, 0.62f + Under * 0.12f));
			if (Under < 0.16f) C = FMath::Lerp(C, FLinearColor(0.45f, 0.72f, 0.72f), 0.55f);
		}
		Pixels[I] = C.ToFColor(true);
		Pixels[I].A = 255;
	}
}
