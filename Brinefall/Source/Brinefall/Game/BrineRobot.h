#pragma once

#include "CoreMinimal.h"

/**
 * Plays the game by a written list, for testing: it moves, clicks and types through Unreal's own input
 * handling, just like a person. Not part of the finished game.
 *
 *   -BrineAct="wait,2;click,1290,730;move,800,500;shot,ghost;drag,300,200,900,700;rclick,700,300;key,Escape;type,Ada;quit"
 *
 * Places are in the pixels of the game's window.
 */
class FBrineRobot
{
public:
	FBrineRobot();
	void Tick(float DeltaSeconds);
	bool Active() const { return !Steps.IsEmpty(); }
	static constexpr int32 Pointer = 7;

private:
	void Press(const FVector2D& At, FKey Button, bool bDown);
	void Move(const FVector2D& At);

	TArray<FString> Steps;
	float Wait = 1;
	int32 Part = 0; // How far a step with several moments in it has got.
	FVector2D Mouse = FVector2D(800, 450);
	TSet<FKey> Down;
};
