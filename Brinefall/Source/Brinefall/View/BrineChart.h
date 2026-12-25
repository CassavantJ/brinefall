#pragma once

#include "CoreMinimal.h"
#include "Sim/World.h"

class UTexture2D;

/** Draws seabeds as charts, seen from above and lit from the north west. +X is up and +Y is to the right, the way the camera looks. */
class FBrineChart
{
public:
	/** Works out the shape of the ground once, which is the slow part. Size is in pixels along each side. */
	void Survey(const brine::Map& Map, int32 Size);
	/** Fills a picture with the ground, the crystal and the water at this height. */
	void Draw(const brine::Map& Map, double Sea, TArray<FColor>& Pixels) const;

	/** A picture that can be drawn on. */
	static UTexture2D* Blank(int32 Wide, int32 High, EPixelFormat Format, bool bSrgb);
	static void Upload(UTexture2D* Texture, int32 Wide, int32 High, int32 Bytes, const void* Pixels);

private:
	int32 Side = 0;
	TArray<FLinearColor> Ground;
	TArray<float> Height; // Metres.
	TArray<int32> Cell;   // Which cell each pixel lies in.
};
