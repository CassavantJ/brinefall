// Pointing, selecting and ordering, and what the news of the match sets off. BrineHudDraw.cpp has the drawing tools.
#include "Game/BrineHud.h"

#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Fonts/CompositeFont.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/BrineGame.h"
#include "Game/BrineLink.h"
#include "Game/BrineText.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "View/BrineSound.h"

using brine::Id;
using brine::Role;

namespace
{

FVector2D CellOf(brine::Vec V) { return FVector2D(V.x.toDouble(), V.y.toDouble()); }
brine::Vec VecOf(const FVector2D& Cell) { return {brine::Fix::fromRaw(static_cast<int64>(Cell.X * 65536)), brine::Fix::fromRaw(static_cast<int64>(Cell.Y * 65536))}; }

} // namespace

void SBrineHud::Construct(const FArguments& Args)
{
	Mode = Args._Mode;
	Next.Me = 0;
	Next.Skill[0] = FBrineSetup::Person;
	const auto Load = [](const TCHAR* Name) {
		return MakeShared<const FStandaloneCompositeFont>(FName(Name), FPaths::ProjectContentDir() / TEXT("Ui") / Name + TEXT(".ttf"), EFontHinting::None, EFontLoadingPolicy::LazyLoad);
	};
	TitleFont = Load(TEXT("BrineDisplay-Bold"));
	LabelFont = Load(TEXT("BrineDisplay-Medium"));
}

void SBrineHud::SetPause()
{
	// Nobody can stop the clock for everybody else.
	if (Mode->Match && !Mode->Match->Online()) Mode->Match->bPaused = CurtainIs == ECurtain::Down || Screen == EScreen::Pause || ((Screen == EScreen::Settings || Screen == EScreen::Guide) && CameFrom == EScreen::Pause);
}

void SBrineHud::Show(EScreen Wanted)
{
	if ((Wanted == EScreen::Settings || Wanted == EScreen::Guide) && (Screen == EScreen::Title || Screen == EScreen::Pause)) CameFrom = Screen;
	if (Wanted != Screen && Wanted != EScreen::Play && CurtainIs == ECurtain::Up) Noise(TEXT("Open"), 0.5f);
	Screen = Wanted;
	ShownAt = Clock;
	Lit = -1;
	Asked = 0;
	SetMode(EMode::Normal);
	SetPause();
	Typing = nullptr;
	if (Wanted == EScreen::Load) Saves = BrineSave::List();
	if (Wanted == EScreen::Title || Wanted == EScreen::Play) Trouble.Empty();
	if (Wanted != EScreen::Play) bChoosing = false;
}

void SBrineHud::Back()
{
	if (Screen == EScreen::Settings || Screen == EScreen::Guide) Show(CameFrom);
	else
	{
		Mode->Link->Close();
		Show(EScreen::Title);
	}
}

void SBrineHud::Reset()
{
	Selection.Reset();
	for (TArray<Id>& Group : Groups) Group.Reset();
	Notes.Reset();
	Heralds.Reset();
	Pings.Reset();
	Marks.Reset();
	Mined.Reset();
	Sold.Reset();
	Tab = 0;
	LastAlarm = -100;
	FlashAt = -100;
	LastPhase = Sim() ? brine::tideAt(Sim()->tick).phase : brine::TidePhase::Ebb;
	bOverHeard = bWatching = false;
	if (Sim() && Me() >= 0)
	{
		LastTrouble = CellOf(Sim()->map.starts[Me()]);
		Counted = Self().credits;
	}
	SetMode(EMode::Normal);
}

void SBrineHud::Curtain(const FBrineSetup* Going, float Hold, TFunction<void()> Do)
{
	if (CurtainIs == ECurtain::Falling || bCurtainBusy) return;
	CurtainIs = Do ? ECurtain::Falling : ECurtain::Down;
	CurtainAt = Do ? Clock : -1;
	CurtainFrom = Clock;
	const bool bPlays = Going && Going->Me >= 0;
	CurtainSide = bPlays ? Going->Factions[Going->Me] : brine::Faction::Count;
	if (bPlays) CurtainBed = Going->Seabed;
	CurtainHold = Hold;
	CurtainDo = MoveTemp(Do);
	CurtainHint = FMath::Rand();
	if (bPlays) Noise(TEXT("Begin"), 0.9f);
}

const brine::World* SBrineHud::Sim() const { return Mode && Mode->Match ? Mode->Match->Sim.get() : nullptr; }
int32 SBrineHud::Me() const { return Mode && Mode->Match ? Mode->Match->Setup.Me : INDEX_NONE; }
FLinearColor SBrineHud::TeamColour(int32 Player) const { return BrineInk::Side(Sim()->players[Player].faction); }

FString SBrineHud::SeatName(int32 Seat) const
{
	if (Seat == Me()) return TEXT("You");
	const int32 Skill = Mode->Match->Setup.Skill[Seat];
	if (Skill == FBrineSetup::Person) return Mode->Link->Names[Seat].IsEmpty() ? FString(TEXT("Player")) : Mode->Link->Names[Seat];
	static const TCHAR* const Skills[] = {TEXT("Easy"), TEXT("Normal"), TEXT("Hard")};
	return Skills[FMath::Clamp(Skill, 0, 2)];
}

ABrineCamera* SBrineHud::Camera() const
{
	const APlayerController* Player = Mode->GetWorld()->GetFirstPlayerController();
	return Player ? Player->GetPawn<ABrineCamera>() : nullptr;
}

/** Our own pointers. Each stands in for one of the system's shapes. */
void SBrineHud::SetCursors()
{
	bCursors = true;
	struct FShape
	{
		EMouseCursor::Type Kind;
		const TCHAR* File;
		FVector2D Spot;
	};
	static const FShape Shapes[] = {
		{EMouseCursor::Default, TEXT("CursorArrow"), {0.08, 0.06}}, {EMouseCursor::Crosshairs, TEXT("CursorAttack"), {0.5, 0.5}}, {EMouseCursor::GrabHand, TEXT("CursorGo"), {0.5, 0.5}},
		{EMouseCursor::Hand, TEXT("CursorPick"), {0.5, 0.5}}, {EMouseCursor::EyeDropper, TEXT("CursorRepair"), {0.64, 0.35}}, {EMouseCursor::SlashedCircle, TEXT("CursorSell"), {0.5, 0.5}},
	};
	for (const FShape& Is : Shapes) GEngine->GameViewport->SetHardwareCursor(Is.Kind, FName(*(FString(TEXT("Ui/")) + Is.File)), Is.Spot);
}

// ---------------------------------------------------------------- pointing

bool SBrineHud::Project(const FVector& World, FVector2D& At) const
{
	const APlayerController* Player = Mode->GetWorld()->GetFirstPlayerController();
	if (!Player || !Player->ProjectWorldLocationToScreen(World, At, true)) return false;
	At /= Scale;
	return true;
}

/** Follows the line of sight down to the ground, or to the water lying on it. */
bool SBrineHud::GroundAt(const FVector2D& P, FVector2D& Cell) const
{
	const APlayerController* Player = Mode->GetWorld()->GetFirstPlayerController();
	FVector From;
	FVector Way;
	if (!Player || !Player->DeprojectScreenPositionToWorld(P.X * Scale, P.Y * Scale, From, Way) || Way.Z > -0.05) return false;
	const double Sea = Sim()->water.toDouble() * 100;
	const auto Above = [&](double T) {
		const FVector Q = From + Way * T;
		return Q.Z - FMath::Max(Sea, Mode->Match->GroundHeight(Q.X / ABrineMatch::CellSize, Q.Y / ABrineMatch::CellSize) * 100);
	};
	double T = FMath::Max(0.0, (From.Z - 1200) / -Way.Z);
	const double End = (From.Z + 1200) / -Way.Z;
	while (T < End && Above(T) > 0) T += 80;
	double Low = T - 80;
	for (int32 i = 0; i < 8; ++i) (Above((Low + T) / 2) > 0 ? Low : T) = (Low + T) / 2;
	const FVector Hit = From + Way * T;
	Cell = FVector2D(FMath::Clamp(Hit.X / ABrineMatch::CellSize, 0.0, 127.99), FMath::Clamp(Hit.Y / ABrineMatch::CellSize, 0.0, 127.99));
	return true;
}

Id SBrineHud::PickAt(const FVector2D& P) const
{
	Id Best = 0;
	double Nearest = 1.25;
	for (const brine::Unit& U : Sim()->units)
	{
		if (!Mode->Match->Shows(U)) continue;
		FVector At;
		FVector2D Middle;
		FVector2D Side;
		const double Wide = FMath::Max(0.32, U.def->radius.toDouble()) * ABrineMatch::CellSize * 1.25;
		if (!Mode->Match->Whereabouts(U.id, At) || !Project(At + FVector(0, 0, Wide * 0.4), Middle) || !Project(At + FVector(0, Wide, Wide * 0.4), Side)) continue;
		const double Far = FVector2D::Distance(P, Middle) / FMath::Max(12.0, FVector2D::Distance(Middle, Side));
		if (Far < Nearest)
		{
			Nearest = Far;
			Best = U.id;
		}
	}
	if (Best) return Best;

	// Buildings are tall, so look for the first one the line of sight runs into.
	const APlayerController* Player = Mode->GetWorld()->GetFirstPlayerController();
	FVector From;
	FVector Way;
	if (!Player || !Player->DeprojectScreenPositionToWorld(P.X * Scale, P.Y * Scale, From, Way) || Way.Z > -0.05) return 0;
	for (double T = FMath::Max(0.0, (From.Z - 2600) / -Way.Z); T < (From.Z + 700) / -Way.Z; T += 60)
	{
		const FVector Q = From + Way * T;
		const int32 X = FMath::FloorToInt32(Q.X / ABrineMatch::CellSize);
		const int32 Y = FMath::FloorToInt32(Q.Y / ABrineMatch::CellSize);
		if (!brine::Map::inside(X, Y)) continue;
		const double Ground = Mode->Match->GroundHeight(X + 0.5, Y + 0.5) * 100;
		if (const uint16 Here = Sim()->map.at(X, Y).structure)
			for (const brine::Structure& S : Sim()->structures)
				if (static_cast<uint16>(S.id) == Here && Mode->Match->Shows(S) && Q.Z < Ground + Mode->Match->StructureHeight(S) * 0.85) return S.id;
		if (Q.Z < Ground - 100) break;
	}
	return 0;
}

bool SBrineHud::MapCell(const FVector2D& P, FVector2D& Cell) const
{
	const FArea Map = MapArea();
	Cell = FVector2D((1 - (P.Y - Map.Y) / Map.H) * 128, (P.X - Map.X) / Map.W * 128);
	return Map.Has(P);
}

// ---------------------------------------------------------------- selecting

void SBrineHud::Choose(const TArray<Id>& Ids)
{
	const bool bNew = Ids != Selection;
	Selection = Ids;
	if (Mode->Match) Mode->Match->SetSelected(Selection);
	if (bNew && Sim() && Me() >= 0) Answer(0.45f);
}

bool SBrineHud::HasUnits() const
{
	return Selection.Num() > 0 && Sim()->unit(Selection[0]) && Sim()->unit(Selection[0])->owner == Me();
}

void SBrineHud::ClickField(const FVector2D& P, bool bAdd)
{
	const Id Hit = PickAt(P);
	const brine::Unit* U = Sim()->unit(Hit);
	if (bAdd && U && U->owner == Me() && (HasUnits() || Selection.IsEmpty()))
	{
		TArray<Id> Ids = Selection;
		if (Ids.Contains(Hit)) Ids.Remove(Hit);
		else Ids.Add(Hit);
		Choose(Ids);
	}
	else if (!bAdd || Hit) Choose(Hit ? TArray<Id>{Hit} : TArray<Id>());
	// Clicking a building opens the page it works on.
	if (const brine::Structure* S = Sim()->structure(Hit); S && S->owner == Me())
	{
		if (S->role == Role::Barracks) Tab = 1;
		if (S->role == Role::Factory) Tab = 2;
		if (S->role == Role::Airfield) Tab = 3;
		if (S->role == Role::Headquarters) Tab = 0;
	}
}

void SBrineHud::SelectBox(bool bAdd)
{
	const FArea Area{FMath::Min(PressedAt.X, Mouse.X), FMath::Min(PressedAt.Y, Mouse.Y), FMath::Abs(PressedAt.X - Mouse.X), FMath::Abs(PressedAt.Y - Mouse.Y)};
	TArray<Id> Fighters;
	TArray<Id> Others;
	for (const brine::Unit& U : Sim()->units)
	{
		FVector At;
		FVector2D On;
		if (U.owner != Me() || !Mode->Match->Whereabouts(U.id, At) || !Project(At + FVector(0, 0, 60), On) || !Area.Has(On)) continue;
		((U.def->traits & brine::Harvests) ? Others : Fighters).Add(U.id);
	}
	// Harvesters only come along when there's nothing else in the box.
	TArray<Id>& Found = Fighters.IsEmpty() ? Others : Fighters;
	if (bAdd && HasUnits())
		for (const Id Old : Selection) Found.AddUnique(Old);
	Choose(Found);
}

void SBrineHud::SelectLike(Id Like)
{
	const brine::Unit* Model = Sim()->unit(Like);
	if (!Model || Model->owner != Me()) return;
	TArray<Id> Found;
	const FArea Whole{0, 0, Room.X, Room.Y};
	for (const brine::Unit& U : Sim()->units)
	{
		FVector At;
		FVector2D On;
		if (U.owner == Me() && U.def == Model->def && Mode->Match->Whereabouts(U.id, At) && Project(At, On) && Whole.Has(On)) Found.Add(U.id);
	}
	Choose(Found);
}

void SBrineHud::UseGroup(int32 Number, bool bSet)
{
	if (bSet)
	{
		if (HasUnits()) Groups[Number] = Selection;
		return;
	}
	Groups[Number].RemoveAll([&](Id Member) { return !Sim()->unit(Member); });
	if (Groups[Number].IsEmpty()) return;
	Choose(Groups[Number]);
	// Twice in a row goes there.
	if (LastGroup == Number && Clock - LastGroupAt < 0.4)
		if (const brine::Unit* U = Sim()->unit(Selection[0])) Camera()->LookAt(CellOf(U->pos));
	LastGroup = Number;
	LastGroupAt = Clock;
}

// ---------------------------------------------------------------- ordering

void SBrineHud::SetMode(EMode Wanted)
{
	Doing = Wanted;
	if (Wanted != EMode::Place)
	{
		Placing = Role::Count;
		if (Mode->Match) Mode->Match->SetGhost(Role::Count, 0, 0, false);
	}
}

void SBrineHud::Give(brine::Order Order, const FVector2D& Cell, Id Target, bool bSpread)
{
	brine::Command Command;
	Command.order = Order;
	Command.target = Target;
	Command.at = VecOf(Cell);
	FVector2D Middle = FVector2D::ZeroVector;
	TArray<const brine::Unit*> Movers;
	for (const Id Member : Selection)
		if (const brine::Unit* U = Sim()->unit(Member))
		{
			Movers.Add(U);
			Middle += CellOf(U->pos);
		}
	if (Movers.IsEmpty()) return;
	if (!bSpread || Movers.Num() == 1)
	{
		for (const brine::Unit* U : Movers) Command.units.push_back(U->id);
		Mode->Match->Send(Command);
		return;
	}
	// A group keeps its shape, drawn in close enough to arrive together.
	Middle /= Movers.Num();
	const double Reach = 0.75 * FMath::Sqrt(static_cast<double>(Movers.Num())) + 0.4;
	double Widest = 0.01;
	for (const brine::Unit* U : Movers) Widest = FMath::Max(Widest, FVector2D::Distance(CellOf(U->pos), Middle));
	for (const brine::Unit* U : Movers)
	{
		FVector2D Slot = Cell + (CellOf(U->pos) - Middle) * FMath::Min(1.0, Reach / Widest);
		const int32 X = FMath::FloorToInt32(Slot.X);
		const int32 Y = FMath::FloorToInt32(Slot.Y);
		if (!brine::Map::inside(X, Y) || Sim()->map.at(X, Y).cliff || Sim()->map.at(X, Y).structure != 0) Slot = Cell;
		Command.at = VecOf(Slot);
		Command.units = {U->id};
		Mode->Match->Send(Command);
	}
}

void SBrineHud::OrderTo(const FVector2D& Cell, Id Target, bool bAttackMove)
{
	const FLinearColor Go = BrineInk::Good;
	const FLinearColor Harm = BrineInk::Bad;
	if (const brine::Structure* S = Selection.Num() == 1 ? Sim()->structure(Selection[0]) : nullptr; S && S->owner == Me())
	{
		if (S->role != Role::Barracks && S->role != Role::Factory && S->role != Role::Airfield) return;
		brine::Command Command;
		Command.kind = brine::CommandKind::Rally;
		Command.target = S->id;
		Command.at = VecOf(Cell);
		Mode->Match->Send(Command);
		Marks.Add({Cell, Go, Clock});
		return;
	}
	if (!HasUnits()) return;
	Answer(0.6f);
	const brine::Unit* U = Sim()->unit(Target);
	const brine::Structure* S = Sim()->structure(Target);
	const int32 Owner = U ? U->owner : S ? S->owner : INDEX_NONE;
	if (Owner != INDEX_NONE && Owner != Me())
	{
		Give(brine::Order::Attack, U ? CellOf(U->pos) : CellOf(S->centre()), Target, false);
		Marks.Add({U ? CellOf(U->pos) : CellOf(S->centre()), Harm, Clock});
		return;
	}
	if (U && (U->def->traits & brine::Carries) && !(Selection.Num() == 1 && Selection[0] == Target))
	{
		Give(brine::Order::Board, CellOf(U->pos), Target, false);
		Marks.Add({CellOf(U->pos), Go, Clock});
		return;
	}
	const bool bAttack = bAttackMove;
	const brine::Cell& Ground = Sim()->map.at(FMath::FloorToInt32(Cell.X), FMath::FloorToInt32(Cell.Y));
	const brine::Unit* First = Sim()->unit(Selection[0]);
	const bool bHarvest = !bAttack && First && (First->def->traits & brine::Harvests) && (Ground.halciteMax > 0 || (S && S->role == Role::Refinery));
	Give(bAttack ? brine::Order::AttackMove : bHarvest ? brine::Order::Harvest : brine::Order::Move, Cell, 0, !bHarvest);
	Marks.Add({Cell, bAttack ? Harm : Go, Clock});
}

void SBrineHud::Place(const FVector2D& P)
{
	FVector2D Cell;
	if (!GroundAt(P, Cell)) return;
	const int32 Size = brine::structureDef(Placing).size;
	const int32 X = FMath::RoundToInt32(Cell.X - Size / 2.0);
	const int32 Y = FMath::RoundToInt32(Cell.Y - Size / 2.0);
	const brine::Spot Is = Sim()->spotFor(Me(), Placing, X, Y);
	if (Is != brine::Spot::Good)
	{
		Say(BrineText::Spot(Is), BrineInk::Warn, TEXT("Denied"));
		return;
	}
	brine::Command Command;
	Command.kind = brine::CommandKind::Build;
	Command.what = static_cast<int>(Placing);
	Command.at = {brine::Fix(X), brine::Fix(Y)};
	Mode->Match->Send(Command);
	SetMode(EMode::Normal);
}

void SBrineHud::UsePower()
{
	const brine::Power Power = Sim()->powerOf(Me());
	if (Power == brine::Power::None || Self().powerWait > 0) return;
	if (BrineText::Power(Power).bAimed)
	{
		SetMode(EMode::Power);
		return;
	}
	brine::Command Command;
	Command.kind = brine::CommandKind::Power;
	Command.at = Sim()->map.starts[Me()];
	Mode->Match->Send(Command);
}

// ---------------------------------------------------------------- mouse and keys

FReply SBrineHud::OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	Mouse = Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition());
	PressedAt = Mouse;
	const FReply Caught = FReply::Handled().CaptureMouse(SharedThis(this)).SetUserFocus(SharedThis(this));
	if (CurtainIs == ECurtain::Falling || CurtainIs == ECurtain::Down) return Caught;
	const FKey Key = Event.GetEffectingButton();
	if (Key == EKeys::MiddleMouseButton)
	{
		bPanning = true;
		PannedFrom = Mouse;
		return Caught;
	}
	// The topmost button is the one drawn last.
	for (int32 i = Buttons.Num() - 1; i >= 0; --i)
	{
		if (!Buttons[i].Area.Has(Mouse)) continue;
		if (Buttons[i].Click)
		{
			Noise(TEXT("Click"), 0.5f);
			bSliding = Buttons[i].bSlides;
			TFunction<void(bool)>(Buttons[i].Click)(Key == EKeys::RightMouseButton);
		}
		return Caught;
	}
	if (Screen != EScreen::Play || !Sim()) return Caught;

	FVector2D Cell;
	if (MapCell(Mouse, Cell))
	{
		if (Me() < 0 || (Key == EKeys::LeftMouseButton && Doing == EMode::Normal))
		{
			bOnMap = true;
			Camera()->LookAt(Cell);
		}
		else if (Doing == EMode::Power)
		{
			brine::Command Command;
			Command.kind = brine::CommandKind::Power;
			Command.at = VecOf(Cell);
			Mode->Match->Send(Command);
			SetMode(EMode::Normal);
		}
		else
		{
			OrderTo(Cell, 0, Doing == EMode::AttackMove);
			SetMode(EMode::Normal);
		}
		return Caught;
	}
	if (Me() < 0) return Caught;

	if (Key == EKeys::RightMouseButton)
	{
		if (Doing != EMode::Normal) SetMode(EMode::Normal);
		else if (GroundAt(Mouse, Cell)) OrderTo(Cell, PickAt(Mouse), false);
		return Caught;
	}
	switch (Doing)
	{
	case EMode::Normal: bPressed = true; break;
	case EMode::AttackMove:
	case EMode::Rally:
		if (GroundAt(Mouse, Cell)) OrderTo(Cell, PickAt(Mouse), Doing == EMode::AttackMove);
		SetMode(EMode::Normal);
		break;
	case EMode::Place: Place(Mouse); break;
	case EMode::Power:
		if (GroundAt(Mouse, Cell))
		{
			brine::Command Command;
			Command.kind = brine::CommandKind::Power;
			Command.at = VecOf(Cell);
			Mode->Match->Send(Command);
			SetMode(EMode::Normal);
		}
		break;
	case EMode::Sell:
	case EMode::Repair:
		if (const brine::Structure* S = Sim()->structure(PickAt(Mouse)); S && S->owner == Me())
		{
			brine::Command Command;
			Command.kind = Doing == EMode::Sell ? brine::CommandKind::Sell : brine::CommandKind::Repair;
			Command.target = S->id;
			if (Command.kind == brine::CommandKind::Sell && S->role != Role::Headquarters) Sold.Add(S->id, Sim()->structureCost(Me(), S->role) / 2);
			Mode->Match->Send(Command);
		}
		if (!Event.IsShiftDown()) SetMode(EMode::Normal);
		break;
	}
	return Caught;
}

FReply SBrineHud::OnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event)
{
	Mouse = Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition());
	if (Event.GetEffectingButton() == EKeys::MiddleMouseButton) bPanning = false;
	if (Event.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		if (bPressed && Playing())
		{
			if (bBoxing) SelectBox(Event.IsShiftDown());
			else ClickField(Mouse, Event.IsShiftDown());
		}
		bPressed = bBoxing = bOnMap = bSliding = false;
	}
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SBrineHud::OnMouseButtonDoubleClick(const FGeometry& Geometry, const FPointerEvent& Event)
{
	const FReply Reply = OnMouseButtonDown(Geometry, Event);
	if (bPressed && Playing() && Event.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		if (const Id Hit = PickAt(Mouse); Sim()->unit(Hit))
		{
			SelectLike(Hit);
			bPressed = false;
		}
	}
	return Reply;
}

FReply SBrineHud::OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Listen >= 0 && Event.GetPointerIndex() != static_cast<uint32>(Listen)) return FReply::Handled();
	Mouse = Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition());
	if (bSliding)
	{
		for (int32 i = 0; i < Buttons.Num(); ++i)
			if (Buttons[i].bSlides && Buttons[i].Area.Has(PressedAt)) TFunction<void(bool)>(Buttons[i].Click)(false);
		return FReply::Handled();
	}
	if (!Sim() || !Camera()) return FReply::Handled();
	if (bPanning)
	{
		// The ground follows the hand.
		const double PerUnit = Camera()->Distance() * 2 * FMath::Tan(FMath::DegreesToRadians(19.0)) / Room.X / ABrineMatch::CellSize;
		const FVector2D Moved = Mouse - PannedFrom;
		Camera()->Slide(FVector2D(Moved.Y * 1.3, -Moved.X) * PerUnit);
		PannedFrom = Mouse;
	}
	FVector2D Cell;
	if (bOnMap)
	{
		MapCell(Mouse, Cell);
		Camera()->LookAt(Cell);
	}
	if (bPressed && FVector2D::Distance(Mouse, PressedAt) > 6) bBoxing = true;
	return FReply::Handled();
}

void SBrineHud::OnMouseLeave(const FPointerEvent& Event)
{
	if (Listen >= 0 && Event.GetPointerIndex() != static_cast<uint32>(Listen)) return;
	if (!HasMouseCapture()) Mouse = FVector2D(-1, -1);
}

FReply SBrineHud::OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Screen == EScreen::Play && Camera()) Camera()->ZoomBy(Event.GetWheelDelta() * -0.085f);
	return FReply::Handled();
}

FReply SBrineHud::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	Held.Add(Key);
	if (Event.IsRepeat() || CurtainIs == ECurtain::Falling || CurtainIs == ECurtain::Down) return FReply::Handled();
	if (Key == EKeys::Escape)
	{
		if (Typing) Typing = nullptr;
		else if (Screen == EScreen::Setup || Screen == EScreen::Online || Screen == EScreen::Load || Screen == EScreen::Settings || Screen == EScreen::Guide) Back();
		else if (Screen == EScreen::Pause) Show(EScreen::Play);
		else if (Screen == EScreen::Play)
		{
			if (bChoosing) bChoosing = false;
			else if (Doing != EMode::Normal) SetMode(EMode::Normal);
			else Show(EScreen::Pause);
		}
		return FReply::Handled();
	}
	if (Typing && (Key == EKeys::Enter || Key == EKeys::Tab)) Typing = nullptr;
	if ((Screen == EScreen::Title || Screen == EScreen::Pause) && MenuClicks.Num() > 0)
	{
		const int32 Way = Key == EKeys::Down ? 1 : Key == EKeys::Up ? -1 : 0;
		if (Way != 0)
		{
			Lit = Lit < 0 ? (Way > 0 ? 0 : MenuClicks.Num() - 1) : (Lit + Way + MenuClicks.Num()) % MenuClicks.Num();
			Mouse = FVector2D(-1, -1);
			Noise(TEXT("Hover"), 0.35f);
		}
		if ((Key == EKeys::Enter || Key == EKeys::SpaceBar) && MenuClicks.IsValidIndex(Lit))
		{
			Noise(TEXT("Click"), 0.5f);
			const TFunction<void(bool)> Do = MenuClicks[Lit];
			Do(false);
		}
	}
	if (Screen != EScreen::Play || !Sim()) return FReply::Handled();
	const bool bAlone = !Mode->Match->Online();
	if (bAlone && (Key == EKeys::Add || Key == EKeys::Equals)) Mode->Match->Speed = FMath::Min(4.0f, Mode->Match->Speed * 2);
	if (bAlone && (Key == EKeys::Subtract || Key == EKeys::Hyphen)) Mode->Match->Speed = FMath::Max(0.5f, Mode->Match->Speed / 2);
	if (Me() < 0) return FReply::Handled();

	static const FKey Digits[] = {EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine};
	for (int32 i = 0; i < 10; ++i)
		if (Key == Digits[i])
		{
			UseGroup(i, Event.IsControlDown());
			return FReply::Handled();
		}
	static const FKey Pages[] = {EKeys::F1, EKeys::F2, EKeys::F3, EKeys::F4};
	for (int32 i = 0; i < 4; ++i)
		if (Key == Pages[i]) Tab = i;
	for (int32 i = Buttons.Num() - 1; i >= 0; --i)
		if (Buttons[i].Tip.Key == Key && Buttons[i].Click)
		{
			Noise(TEXT("Click"), 0.3f);
			TFunction<void(bool)>(Buttons[i].Click)(Event.IsShiftDown());
			return FReply::Handled();
		}
	return FReply::Handled();
}

FReply SBrineHud::OnKeyChar(const FGeometry& Geometry, const FCharacterEvent& Event)
{
	if (!Typing) return FReply::Handled();
	const TCHAR C = Event.GetCharacter();
	if (C == 8) Typing->LeftChopInline(1);
	else if (C >= 32 && C != 127 && Typing->Len() < (Typing == &MyName ? 20 : 60)) *Typing += C;
	return FReply::Handled();
}

FReply SBrineHud::OnKeyUp(const FGeometry& Geometry, const FKeyEvent& Event)
{
	Held.Remove(Event.GetKey());
	return FReply::Handled();
}

FCursorReply SBrineHud::OnCursorQuery(const FGeometry& Geometry, const FPointerEvent& Event) const
{
	using namespace EMouseCursor;
	if (CurtainIs == ECurtain::Down) return FCursorReply::Cursor(None);
	if (!Playing()) return FCursorReply::Cursor(Default);
	if (bHover) return FCursorReply::Cursor(Default);
	switch (Doing)
	{
	case EMode::AttackMove:
	case EMode::Power: return FCursorReply::Cursor(Crosshairs);
	case EMode::Sell: return FCursorReply::Cursor(SlashedCircle);
	case EMode::Repair: return FCursorReply::Cursor(EyeDropper);
	case EMode::Place:
	case EMode::Rally: return FCursorReply::Cursor(GrabHand);
	default: break;
	}
	// What a click would do here.
	const Id Under = bBoxing ? 0 : PickAt(Mouse);
	const brine::Unit* U = Sim()->unit(Under);
	const brine::Structure* S = Sim()->structure(Under);
	const int32 Owner = U ? U->owner : S ? S->owner : INDEX_NONE;
	if (Owner != INDEX_NONE) return FCursorReply::Cursor(Owner != Me() && HasUnits() ? Crosshairs : Hand);
	return FCursorReply::Cursor(HasUnits() && !bBoxing ? GrabHand : Default);
}

void SBrineHud::Tick(const FGeometry& Geometry, const double Now, const float DeltaSeconds)
{
	Clock = Now;
	Delta = DeltaSeconds;
	if (!bCursors) SetCursors();
	if (CurtainAt < 0) CurtainAt = Clock; // Only now is the wait over.
	const double Drawn = Clock - CurtainAt;
	if (CurtainIs == ECurtain::Falling && Drawn > 0.45)
	{
		// The slow part has to wait until this picture is finished, and it takes a while, so the clock starts after it.
		CurtainIs = ECurtain::Down;
		bCurtainBusy = true;
		Mode->GetWorldTimerManager().SetTimerForNextTick([this] {
			const TFunction<void()> Do = MoveTemp(CurtainDo);
			if (Do) Do();
			bCurtainBusy = false;
			CurtainAt = -1;
			SetPause();
		});
	}
	else if (CurtainIs == ECurtain::Down && !bCurtainBusy && Drawn > CurtainHold)
	{
		CurtainIs = ECurtain::Rising;
		CurtainAt = ShownAt = Clock;
		SetPause();
		if (Screen == EScreen::Play && Me() >= 0 && Sim())
		{
			const brine::Tide Tide = brine::tideAt(Sim()->tick);
			const int32 Seconds = Tide.ticksLeft / brine::kTicksPerSecond;
			Announce(BrineText::Seabeds[static_cast<int32>(Mode->Match->Setup.Seabed)][0], Tide.phase == brine::TidePhase::Ebb ? FString::Printf(TEXT("The water comes back in %d:%02d"), Seconds / 60, Seconds % 60) : FString(TEXT("The water is up")), BrineInk::Side(Self().faction));
		}
	}
	else if (CurtainIs == ECurtain::Rising && Drawn > 0.9) CurtainIs = ECurtain::Up;
	Scale = Geometry.GetAccumulatedLayoutTransform().GetScale();
	Room = FVector2D(Geometry.GetLocalSize());
	FitBrinePicture(FMath::RoundToInt32(Room.Y * Scale));
	if (!Mode->Link->News.IsEmpty())
	{
		if (Screen == EScreen::Play || Screen == EScreen::Pause) Say(Mode->Link->News, BrineInk::Gold);
		else Trouble = Mode->Link->News;
		Mode->Link->News.Empty();
	}
	// A guest sees the lobby as soon as the host has let them in, and leaves it when the host does.
	const FBrineLink::EState Link = Mode->Link->State();
	if (Screen == EScreen::Online && Link == FBrineLink::EState::Lobby) Show(EScreen::Setup);
	if (Screen == EScreen::Setup && bLobby && Link == FBrineLink::EState::Off)
	{
		const FString Why = Trouble;
		Show(EScreen::Online);
		Trouble = Why;
	}
	bLobby = Link == FBrineLink::EState::Lobby;
	if (!Sim() || !Camera()) return;
	ReadNews();
	if (Me() >= 0)
	{
		// The figure runs after the real one, faster the further it is behind.
		const double Behind = Self().credits - Counted;
		Counted = FMath::Abs(Behind) < 1 ? Self().credits : Counted + Behind * (1 - FMath::Exp(-9.0 * DeltaSeconds));
		if (Mined.IsEmpty() || Sim()->tick - Mined.Last().X >= brine::secs(5)) Mined.Emplace(Sim()->tick, Self().mined);
		if (Mined.Num() > 13) Mined.RemoveAt(0);
	}
	while (!Heralds.IsEmpty() && Heralds[0].At > 0 && Now - Heralds[0].At > 4.2) Heralds.RemoveAt(0);
	if (!Heralds.IsEmpty() && Heralds[0].At <= 0) Heralds[0].At = Now;

	FVector2D Push = FVector2D::ZeroVector;
	if (Screen == EScreen::Play && CurtainIs != ECurtain::Down)
	{
		Push.X = (Held.Contains(EKeys::Up) ? 1 : 0) - (Held.Contains(EKeys::Down) ? 1 : 0);
		Push.Y = (Held.Contains(EKeys::Right) ? 1 : 0) - (Held.Contains(EKeys::Left) ? 1 : 0);
		const bool bInside = FSlateApplication::Get().IsActive() && Mouse.X >= 0 && Mouse.Y >= 0 && Mouse.X <= Room.X && Mouse.Y <= Room.Y;
		if (bInside && !bBoxing && !bPanning && !bOnMap)
		{
			if (Mouse.Y < 5) Push.X = 1;
			if (Mouse.Y > Room.Y - 5) Push.X = -1;
			if (Mouse.X < 5) Push.Y = -1;
			if (Mouse.X > Room.X - 5) Push.Y = 1;
		}
	}
	Camera()->Push = Push * GetBrineScroll();

	// Forget what's gone.
	if (Selection.RemoveAll([&](Id Member) {
			const brine::Unit* U = Sim()->unit(Member);
			const brine::Structure* S = Sim()->structure(Member);
			return !(U && Mode->Match->Shows(*U)) && !(S && Mode->Match->Shows(*S));
		}) > 0) Mode->Match->SetSelected(Selection);
	Notes.RemoveAll([&](const FNote& Note) { return Now - Note.At > 7; });
	Pings.RemoveAll([&](const FPing& P) { return Now - P.At > 4; });
	Marks.RemoveAll([&](const FPing& P) { return Now - P.At > 0.55; });

	if (Doing == EMode::Place && Playing())
	{
		FVector2D Cell;
		bool bOver = false;
		for (const FButton& B : Buttons) bOver |= B.Area.Has(Mouse);
		if (!bOver && GroundAt(Mouse, Cell))
		{
			const int32 Size = brine::structureDef(Placing).size;
			const int32 X = FMath::RoundToInt32(Cell.X - Size / 2.0);
			const int32 Y = FMath::RoundToInt32(Cell.Y - Size / 2.0);
			PlacingAt = Sim()->spotFor(Me(), Placing, X, Y);
			Mode->Match->SetGhost(Placing, X, Y, PlacingAt == brine::Spot::Good);
		}
		else
		{
			PlacingAt = brine::Spot::Good;
			Mode->Match->SetGhost(Role::Count, 0, 0, false);
		}
	}
	if (Screen == EScreen::Play && Me() >= 0 && ((!Self().alive && !bWatching) || Sim()->winner() >= 0) && CurtainIs == ECurtain::Up) Show(EScreen::Over);
	else if (Screen == EScreen::Play && Me() < 0 && Sim()->winner() >= 0) Show(EScreen::Over);
}

// ---------------------------------------------------------------- news

void SBrineHud::Noise(const TCHAR* Name, float Volume) const
{
	if (Mode && Mode->Sound) Mode->Sound->Tell(Name, Volume);
}

void SBrineHud::Answer(float Volume) const
{
	static const TCHAR* const kVoices[] = {TEXT("Meridian"), TEXT("Kharsa"), TEXT("Orchard"), TEXT("Boreal")};
	if (HasUnits()) Noise(kVoices[static_cast<int32>(Self().faction)], Volume);
}

void SBrineHud::Say(const FString& Text, const FLinearColor& Colour, const TCHAR* Chime)
{
	if (Notes.Num() > 0 && Notes.Last().Text == Text && Clock - Notes.Last().At < 3) return;
	if (Chime) Noise(Chime, 0.8f);
	Notes.Add({Text, Colour, Clock});
	if (Notes.Num() > 6) Notes.RemoveAt(0);
}

void SBrineHud::Announce(const FString& Title, const FString& Text, const FLinearColor& Colour, const TCHAR* Chime)
{
	if (Chime) Noise(Chime, 0.8f);
	Heralds.Add({Title, Text, Colour, 0});
	// Old news isn't worth waiting for.
	while (Heralds.Num() > 3) Heralds.RemoveAt(1);
}

void SBrineHud::Ping(const FVector2D& Cell, const FLinearColor& Colour)
{
	Pings.Add({Cell, Colour, Clock});
	if (Pings.Num() > 12) Pings.RemoveAt(0);
}

void SBrineHud::ReadNews()
{
	const TArray<brine::Event> News = MoveTemp(Mode->Match->News);
	Mode->Match->News.Reset();
	if (Screen != EScreen::Play) return;
	const FLinearColor Good = BrineInk::Good;
	const FLinearColor Bad = BrineInk::Bad;
	const auto Whose = [&](int32 Player) { return BrineText::Name(brine::factionDef(Sim()->players[Player].faction).name); };
	for (const brine::Event& E : News)
	{
		const bool bMine = E.owner == Me();
		const FVector2D At = CellOf(E.at);
		switch (E.kind)
		{
		case brine::EventKind::Hit:
		{
			if (bMine || Me() < 0) break;
			const brine::Structure* S = Sim()->structure(E.target);
			const brine::Unit* U = Sim()->unit(E.target);
			const bool bBase = S && S->owner == Me();
			const bool bHarvester = U && U->owner == Me() && (U->def->traits & brine::Harvests);
			if (!bBase && !bHarvester) break;
			LastTrouble = At;
			if (Clock - LastAlarm < 12) break;
			LastAlarm = Clock;
			Say(bBase ? TEXT("Our base is under attack") : TEXT("A harvester is under attack"), Bad, TEXT("Alarm"));
			Flash = Bad;
			FlashAt = Clock;
			Ping(At, Bad);
			break;
		}
		case brine::EventKind::Finished:
			if (bMine) Say(BrineText::Name(brine::factionDef(Self().faction).structures[E.what]) + TEXT(" is ready"), Good, TEXT("Finished"));
			break;
		case brine::EventKind::Trained:
			if (bMine && brine::allUnits()[E.what].tier == 3)
			{
				Announce(BrineText::Name(brine::allUnits()[E.what].name), TEXT("It has reached the field"), BrineInk::Gold, TEXT("Great"));
				Ping(At, Good);
			}
			else if (bMine) Noise(TEXT("Trained"), 0.4f);
			break;
		case brine::EventKind::Upgraded:
			if (bMine)
			{
				const brine::PathDef& Path = brine::allPaths()[Self().path];
				Announce(BrineText::Name(Path.steps[FMath::Max(0, E.what - 1)].name), E.what >= 3 ? BrineText::Name(Path.name) + TEXT(" is complete") : FString::Printf(TEXT("%s, step %d of 3"), *BrineText::Name(Path.name), FMath::Max(1, E.what)), BrineInk::Side(Self().faction), TEXT("Upgraded"));
			}
			break;
		case brine::EventKind::PowerReady:
			if (bMine) Say(FString(BrineText::Power(static_cast<brine::Power>(E.what)).Name) + TEXT(" is ready"), Good, TEXT("PowerReady"));
			break;
		case brine::EventKind::PowerUsed:
			Announce(BrineText::Power(static_cast<brine::Power>(E.what)).Name, BrineText::Power(static_cast<brine::Power>(E.what)).Warning, bMine ? Good : Bad, TEXT("PowerUsed"));
			if (static_cast<brine::Power>(E.what) != brine::Power::Vanish) Ping(At, bMine ? Good : Bad);
			break;
		case brine::EventKind::StructureLost:
			if (int32 Price = 0; bMine && Sold.RemoveAndCopyValue(E.source, Price)) Say(FString::Printf(TEXT("%s sold for %d"), *BrineText::Name(brine::factionDef(Self().faction).structures[E.what]), Price), Good, TEXT("Finished"));
			else if (bMine)
			{
				Say(TEXT("We lost our ") + BrineText::Name(brine::factionDef(Self().faction).structures[E.what]), Bad, TEXT("Lost"));
				Ping(At, Bad);
				LastTrouble = At;
			}
			break;
		case brine::EventKind::PlayerOut: Announce(Whose(E.owner), TEXT("Out of the match"), TeamColour(E.owner)); break;
		default: break;
		}
	}
	// The tide gives fair warning.
	const brine::TidePhase Phase = brine::tideAt(Sim()->tick).phase;
	if (Phase != LastPhase)
	{
		if (Phase == brine::TidePhase::Warning) 
		{
			Announce(TEXT("The tide is coming in"), TEXT("Get to high ground"), BrineInk::Sea, TEXT("Tide"));
			Flash = BrineInk::Sea;
			FlashAt = Clock + 0.8;
		}
		if (Phase == brine::TidePhase::Ebb) Say(TEXT("The flats are dry"), BrineInk::Gold, TEXT("Ebb"));
		LastPhase = Phase;
	}
}
