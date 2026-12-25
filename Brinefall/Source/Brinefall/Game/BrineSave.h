#pragma once

#include "CoreMinimal.h"
#include "View/BrineMatch.h"

/** Writes and reads matches. A saved match is its setup and every order given in it, played again quickly. */
namespace BrineSave
{

/** Works both ways, like Unreal's own archives. Reading never trusts what it reads. */
void Carry(FArchive& Ar, FBrineSetup& Setup);
void Carry(FArchive& Ar, brine::Command& Command);

/** A number that changes whenever the rules do, so that matches from another version are turned away. */
uint64 Rules();

struct FEntry
{
	FString File;
	FString Title;
	FDateTime When;
	bool bPlayable = false;
};
bool Write(const ABrineMatch& Match, const FString& Name);
/** Newest first. */
TArray<FEntry> List();
/** The setup carries everything needed to begin where the save left off. */
bool Read(const FString& File, FBrineSetup& Setup);

} // namespace BrineSave
