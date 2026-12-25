#include "Game/BrineRobot.h"

#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"
#include "Widgets/SWindow.h"

FBrineRobot::FBrineRobot()
{
#if !UE_BUILD_SHIPPING
	FString Text;
	if (FParse::Value(FCommandLine::Get(), TEXT("BrineAct="), Text, false)) Text.ParseIntoArray(Steps, TEXT(";"));
#endif
}

void FBrineRobot::Move(const FVector2D& At)
{
	const TSharedPtr<SWindow> Window = GEngine->GameViewport->GetWindow();
	if (!Window) return;
	const FVector2D Origin(Window->GetClientRectInScreen().GetTopLeft());
	FSlateApplication::Get().ProcessMouseMoveEvent(FPointerEvent(0, Pointer, Origin + At, Origin + Mouse, Down, EKeys::Invalid, 0, FModifierKeysState()));
	Mouse = At;
}

void FBrineRobot::Press(const FVector2D& At, FKey Button, bool bDown)
{
	Move(At);
	const TSharedPtr<SWindow> Window = GEngine->GameViewport->GetWindow();
	if (!Window) return;
	const FVector2D Spot = FVector2D(Window->GetClientRectInScreen().GetTopLeft()) + At;
	if (bDown) Down.Add(Button);
	else Down.Remove(Button);
	const FPointerEvent Event(0, Pointer, Spot, Spot, Down, Button, 0, FModifierKeysState());
	if (bDown) FSlateApplication::Get().ProcessMouseButtonDownEvent(nullptr, Event);
	else FSlateApplication::Get().ProcessMouseButtonUpEvent(Event);
}

void FBrineRobot::Tick(float DeltaSeconds)
{
	if (Steps.IsEmpty() || (Wait -= DeltaSeconds) > 0) return;
	Wait = 0.12f;
	TArray<FString> Words;
	Steps[0].ParseIntoArray(Words, TEXT(","));
	const FString What = Words.IsEmpty() ? FString() : Words[0];
	const auto Number = [&](int32 i) { return Words.IsValidIndex(i) ? FCString::Atod(*Words[i]) : 0.0; };
	const FVector2D At(Number(1), Number(2));
	int32 Parts = 1;
	if (What == TEXT("wait")) Wait = static_cast<float>(Number(1));
	else if (What == TEXT("move")) Move(At);
	else if (What == TEXT("click") || What == TEXT("rclick"))
	{
		Parts = 2;
		Press(At, What == TEXT("click") ? EKeys::LeftMouseButton : EKeys::RightMouseButton, Part == 0);
	}
	else if (What == TEXT("drag"))
	{
		Parts = 6;
		const FVector2D To(Number(3), Number(4));
		if (Part == 0) Press(At, EKeys::LeftMouseButton, true);
		else if (Part < 5) Move(FMath::Lerp(At, To, Part / 4.0));
		else Press(To, EKeys::LeftMouseButton, false);
	}
	else if (What == TEXT("key"))
	{
		Parts = 2;
		FString Name = Words[1];
		const bool bCtrl = Name.RemoveFromStart(TEXT("Ctrl+"));
		const FKey Key(*Name);
		const FKeyEvent Event(Key, FModifierKeysState(false, false, bCtrl, bCtrl, false, false, false, false, false), 0, false, 0, 0);
		if (Part == 0) FSlateApplication::Get().ProcessKeyDownEvent(Event);
		else FSlateApplication::Get().ProcessKeyUpEvent(Event);
	}
	else if (What == TEXT("type"))
	{
		for (const TCHAR C : Words[1]) FSlateApplication::Get().ProcessKeyCharEvent(FCharacterEvent(C, FModifierKeysState(), 0, false));
	}
	else if (What == TEXT("shot"))
	{
		FString Folder;
		FParse::Value(FCommandLine::Get(), TEXT("BrineShots="), Folder);
		FScreenshotRequest::RequestScreenshot(Folder / Words[1] + TEXT(".png"), true, false);
		Wait = 0.5f;
	}
	else if (What == TEXT("quit")) FPlatformMisc::RequestExit(false);
	else UE_LOG(LogTemp, Error, TEXT("LogBrine robot: what is %s?"), *Steps[0]);
	if (++Part < Parts) return;
	Part = 0;
	UE_LOG(LogTemp, Display, TEXT("LogBrine robot: did %s"), *Steps[0]);
	Steps.RemoveAt(0);
}
