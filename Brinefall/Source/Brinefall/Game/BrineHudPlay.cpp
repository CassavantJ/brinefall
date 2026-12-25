// The panels seen during a match.
#include "Engine/Texture2D.h"
#include "Game/BrineGame.h"
#include "Game/BrineHud.h"
#include "Game/BrineText.h"
#include "Materials/MaterialInstanceDynamic.h"

using brine::Id;
using brine::Role;
using namespace BrineInk;

namespace
{

constexpr int32 kAcross = 5;
/** How far ahead the tide gauge looks. */
constexpr int32 kTideSeconds = 282;

const FKey kCardKeys[] = {EKeys::Q, EKeys::W, EKeys::E, EKeys::R, EKeys::T, EKeys::Z, EKeys::X, EKeys::C, EKeys::V, EKeys::B};

FString ClockText(int32 Ticks)
{
	const int32 Seconds = FMath::DivideAndRoundUp(Ticks, brine::kTicksPerSecond);
	return FString::Printf(TEXT("%d:%02d"), Seconds / 60, Seconds % 60);
}

FLinearColor HealthColour(double Full) { return Full > 0.6 ? FLinearColor(0.16f, 0.78f, 0.34f) : Full > 0.3 ? FLinearColor(1.0f, 0.58f, 0.10f) : FLinearColor(1.0f, 0.14f, 0.07f); }

FVector2D CellOf(brine::Vec V) { return FVector2D(V.x.toDouble(), V.y.toDouble()); }

FString Piece(brine::Faction Side, const TCHAR* Name) { return FString::Printf(TEXT("/Game/Art/Ui/F_%s_%s"), BrineText::Short(Side), Name); }

/** Machinery is drawn with this much room round it, for its shadow. */
constexpr double kRim = 24;

} // namespace

/** Marks lying on the battlefield: health, orders, the selection box and the aim of a power. */
void SBrineHud::PaintField() const
{
	const int32 Base = Layer;
	const auto Health = [&](const FVector& At, double Wide, double Full, int32 Rank) {
		FVector2D On;
		if (!Project(At, On)) return;
		Gauge({On.X - Wide / 2, On.Y, Wide, 6}, Full, HealthColour(Full), Wide > 40 ? 9 : 0);
		if (Rank > 0) Chevrons(Rank, On.X - Wide / 2 - 9, On.Y + 3, 10);
	};
	const Id Under = Playing() && !bBoxing && !bHover ? PickAt(Mouse) : 0;
	for (const brine::Unit& U : Sim()->units)
	{
		if (!Selection.Contains(U.id) && U.id != Under) continue;
		FVector At;
		if (!Mode->Match->Shows(U) || !Mode->Match->Whereabouts(U.id, At)) continue;
		const double Radius = U.def->radius.toDouble() * ABrineMatch::CellSize;
		Health(At + FVector(Radius * 0.6, 0, 180 + Radius * 1.3), U.def->kind == brine::UnitClass::Infantry ? 28 : 50, static_cast<double>(U.health) / Sim()->maxHealth(U), U.rank());
	}
	for (const brine::Structure& S : Sim()->structures)
	{
		if ((!Selection.Contains(S.id) && S.id != Under) || !Mode->Match->Shows(S)) continue;
		const FVector At = Mode->Match->ToWorld(S.centre());
		const double Half = S.size() * ABrineMatch::CellSize * 0.5;
		Health(At + FVector(0, 0, Mode->Match->StructureHeight(S) + 90), 72 + S.size() * 18, static_cast<double>(S.health) / Sim()->maxHealth(S), 0);
		if (!Selection.Contains(S.id)) continue;
		// Brackets round its corners.
		for (int32 i = 0; i < 4; ++i)
		{
			const double Sx = i & 1 ? 1 : -1;
			const double Sy = i & 2 ? 1 : -1;
			FVector2D A;
			FVector2D B;
			FVector2D C;
			if (Project(At + FVector(Sx * Half * 0.65, Sy * Half, 20), A) && Project(At + FVector(Sx * Half, Sy * Half, 20), B) && Project(At + FVector(Sx * Half, Sy * Half * 0.65, 20), C))
				Lines({FVector2f(A), FVector2f(B), FVector2f(C)}, TeamColour(S.owner), 3);
		}
		FVector2D Start;
		FVector2D End;
		if (S.rallies && S.owner == Me() && Project(At, Start) && Project(Mode->Match->ToWorld(S.rally), End))
		{
			Lines({FVector2f(Start), FVector2f(End)}, Good.CopyWithNewOpacity(0.45f), 1.5f);
			++Layer;
			Symbol(TEXT("Flag"), End.X + 7, End.Y - 10, 26, Good);
			--Layer;
		}
	}
	for (const FPing& Mark : Marks)
	{
		const double Age = (Clock - Mark.At) / 0.55;
		FVector2D On;
		if (!Project(FVector(Mark.Cell.X * ABrineMatch::CellSize, Mark.Cell.Y * ABrineMatch::CellSize, Mode->Match->GroundHeight(Mark.Cell.X, Mark.Cell.Y) * 100), On)) continue;
		// Four arrows closing in.
		const float Out1 = static_cast<float>(11 + 24 * FMath::Square(1 - Age));
		for (int32 i = 0; i < 4; ++i)
		{
			const FVector2f Way(i == 0 ? 1.0f : i == 1 ? -1.0f : 0.0f, i == 2 ? 0.7f : i == 3 ? -0.7f : 0.0f);
			const FVector2f Across(Way.Y, -Way.X);
			const FVector2f Tip = FVector2f(On) + Way * Out1;
			Lines({Tip + Way * 9 + Across * 7, Tip, Tip + Way * 9 - Across * 7}, Mark.Colour.CopyWithNewOpacity(static_cast<float>(FMath::Min(1.0, (1 - Age) * 2.2))), 3);
		}
	}
	if (bBoxing && Playing())
	{
		const FArea Area{FMath::Min(PressedAt.X, Mouse.X), FMath::Min(PressedAt.Y, Mouse.Y), FMath::Abs(PressedAt.X - Mouse.X), FMath::Abs(PressedAt.Y - Mouse.Y)};
		Plate(Area, ESkin::Select, Side(Make()));
	}
	FVector2D Cell;
	if (Doing == EMode::Power && Playing() && GroundAt(Mouse, Cell))
	{
		const BrineText::FPower Power = BrineText::Power(Sim()->powerOf(Me()));
		for (const double Reach : {1.0, 0.94})
		{
			TArray<FVector2f> Ring;
			for (int32 i = 0; i <= 48; ++i)
			{
				const double A = UE_TWO_PI * i / 48;
				const double X = Cell.X + FMath::Cos(A) * Power.Radius * Reach;
				const double Y = Cell.Y + FMath::Sin(A) * Power.Radius * Reach;
				FVector2D On;
				if (Project(FVector(X * ABrineMatch::CellSize, Y * ABrineMatch::CellSize, Mode->Match->GroundHeight(X, Y) * 100 + 30), On)) Ring.Add(FVector2f(On));
			}
			Lines(Ring, Warn.CopyWithNewOpacity(Reach < 1 ? 0.35f : 1), Reach < 1 ? 1.5f : 3);
		}
	}
	const TCHAR* Hint = Doing == EMode::AttackMove ? TEXT("Attack where?") : Doing == EMode::Sell ? TEXT("Sell which building?") : Doing == EMode::Repair ? TEXT("Repair which building?") : Doing == EMode::Rally ? TEXT("Gather where?") : Doing == EMode::Place ? BrineText::Spot(PlacingAt) : nullptr;
	if (Hint && Playing())
	{
		const FLinearColor Ink = Doing == EMode::Place ? Warn : Gold;
		const double Wide = Measured(Hint, 10.5f, EFace::Label, 30) + 26;
		const FArea Chip{FMath::Min(Mouse.X + 22, Room.X - Wide - 8), FMath::Min(Mouse.Y + 22, Room.Y - 40), Wide, 30};
		Layer += 2;
		Plate(Chip, ESkin::Tip, Ink, 1, FVector4f(0, 0, 8, 0));
		++Layer;
		Write(Hint, Chip.X + 14, Chip.Mid().Y, 10.5f, Ink, 0, EFace::Label, 30);
	}
	Layer = Base;
}

/** The tide as water in a gauge that slides towards now. */
void SBrineHud::PaintTide() const
{
	const int32 Base = Layer;
	const double X = Room.X / 2 - 230;
	const FArea A{X + 16, 6, 428, 74};
	Block({X, 0, 460, 98});
	TArray<FColor> Levels;
	for (int32 i = 0; i < 256; ++i)
	{
		const brine::Tide At = brine::tideAt(Sim()->tick + i * brine::secs(kTideSeconds) / 256);
		const uint8 Level = static_cast<uint8>(FMath::Clamp((At.level.toDouble() + 6) / 7.5, 0.0, 1.0) * 255);
		Levels.Emplace(Level, Level, Level, 255);
	}
	if (!TideLevels)
	{
		TideLevels = FBrineChart::Blank(256, 1, PF_B8G8R8A8, false);
		Mode->Kept.Add(TideLevels);
	}
	FBrineChart::Upload(TideLevels, 256, 1, 4, Levels.GetData());
	const brine::Faction Mine = Make();
	Picture({A.X - 2, A.Y - 8, A.W + 4, A.H + 10}, Skinned(TEXT("Tide"), TEXT("M_Tide"), [&](UMaterialInstanceDynamic& M) {
		M.SetTextureParameterValue(TEXT("Levels"), TideLevels);
		M.SetScalarParameterValue(TEXT("Tick"), static_cast<float>(A.W * 30 / kTideSeconds));
		M.SetVectorParameterValue(TEXT("Cuts"), FLinearColor(0, 0, 44, 44));
	}), Bright);
	++Layer;
	Picture({X - kRim, -kRim, 512, 128}, Art(Piece(Mine, TEXT("Tide"))));
	++Layer;
	// Words can't be read off bright water.
	Box({A.X + 2, A.Y, A.W - 4, 35}, FLinearColor(0, 0.008f, 0.011f, 0.58f));
	++Layer;
	const brine::Tide Now = brine::tideAt(Sim()->tick);
	const TCHAR* Name = Now.phase == brine::TidePhase::Ebb ? TEXT("Low tide") : Now.phase == brine::TidePhase::Warning ? TEXT("Water rising") : Now.phase == brine::TidePhase::Flood ? TEXT("Flood") : TEXT("Draining");
	const TCHAR* Then = Now.phase == brine::TidePhase::Ebb ? TEXT("Water in") : Now.phase == brine::TidePhase::Flood ? TEXT("Drains in") : Now.phase == brine::TidePhase::Warning ? TEXT("Flood in") : TEXT("Dry in");
	const bool bSoon = Now.phase == brine::TidePhase::Warning || (Now.phase == brine::TidePhase::Ebb && Now.ticksLeft < brine::secs(20));
	const float Beat = bSoon ? 0.6f + 0.4f * static_cast<float>(FMath::Cos(Clock * 6)) : 1.0f;
	Outline = 2;
	Write(Name, A.X + 16, A.Y + 17, 14, bSoon ? FMath::Lerp(Bright, Warn, Beat).CopyWithNewOpacity(1) : Bright, 0, EFace::Title, 60);
	const double Wide = Write(ClockText(Now.ticksLeft), A.Right() - 16, A.Y + 19, 20, bSoon ? FMath::Lerp(Bright, Warn, Beat).CopyWithNewOpacity(1) : Bright, 1, EFace::Title, 20);
	Write(Then, A.Right() - 24 - Wide, A.Y + 18, 9.5f, FLinearColor(0.70f, 0.78f, 0.78f), 1, EFace::Label, 30);
	if (Mode->Match->Online() && Mode->Match->Stalled > 1) Write(TEXT("Waiting for the host"), Room.X / 2, 116, 12, Gold, 0.5f, EFace::Label, 40);
	else if (Mode->Match->Speed != 1) Write(FString::Printf(TEXT("Speed %g×"), Mode->Match->Speed), Room.X / 2, 116, 10.5f, Bright, 0.5f, EFace::Label, 40);
	Outline = 0;
	Layer = Base;
}

void SBrineHud::PaintMoney() const
{
	const int32 Base = Layer;
	const FArea A{Room.X - 440 + 16, 6, 402, 70};
	Block({Room.X - 440, 0, 440, 96});
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const brine::Player& P = Self();
	const FLinearColor Accent = Side(P.faction);
	Plate({A.X - 2, A.Y - 8, A.W + 4, A.H + 10}, ESkin::Glass, Accent, 1, FVector4f(0, 0, 0, 30));
	++Layer;
	Picture({Room.X - 440 - kRim, -kRim, 512, 128}, Art(Piece(P.faction, TEXT("Money"))));
	Layer += 2;
	const float Rush = FMath::Clamp(static_cast<float>(FMath::Abs(P.credits - Counted) / 150), 0.0f, 1.0f);
	Symbol(TEXT("Crystal"), A.X + 30, A.Y + 25, 30, Salt);
	Write(FText::AsNumber(FMath::RoundToInt32(Counted)).ToString(), A.X + 52, A.Y + 24, 24, FMath::Lerp(Bright, P.credits > Counted ? FLinearColor(0.55f, 1.0f, 0.95f) : Gold, Rush).CopyWithNewOpacity(1), 0, EFace::Title, 20);
	if (Mined.Num() > 1)
	{
		const double Minutes = FMath::Max(0.05, (Sim()->tick - Mined[0].X) / static_cast<double>(brine::secs(60)));
		Write(FString::Printf(TEXT("+%s a minute"), *FText::AsNumber(FMath::RoundToInt32((P.mined - Mined[0].Y) / Minutes / 10) * 10).ToString()), A.X + 54, A.Y + 54, 9.5f, Soft);
	}
	const double X = A.X + 214;
	if (!brine::factionDef(P.faction).usesCharge)
	{
		Symbol(TEXT("Wave"), X + 8, A.Y + 24, 20, Accent);
		Write(TEXT("Rooted"), X + 24, A.Y + 24, 12, Bright, 0, EFace::Title, 40);
		Write(TEXT("Needs no charge"), X, A.Y + 54, 9.5f, Soft);
	}
	else
	{
		const int32 Made = P.charge;
		const int32 Used = P.load;
		const bool bShort = Used > Made;
		const FLinearColor Ink = bShort ? FMath::Lerp(Bright, Bad, 0.7f + 0.3f * static_cast<float>(FMath::Cos(Clock * 5))).CopyWithNewOpacity(1) : Bright;
		Symbol(TEXT("Bolt"), X + 8, A.Y + 24, 22, bShort ? Bad : Gold);
		Write(FString::Printf(TEXT("%d / %d"), Used, Made), X + 24, A.Y + 24, 13, Ink, 0, EFace::Title, 20);
		if (bShort) Write(FString::Printf(TEXT("%d%%"), P.efficiency()), X + 126, A.Y + 53, 11, Warn, 1, EFace::Title);
		Gauge({X, A.Y + 48, bShort ? 80.0 : 126.0, 10}, static_cast<double>(Used) / FMath::Max(1, FMath::Max(Made, Used)), bShort ? Bad : Gold, 9);
		FTip Tip;
		Tip.Title = TEXT("Charge");
		Tip.Text = TEXT("What your buildings use, and what your generators make.");
		if (bShort) Tip.Need = FString::Printf(TEXT("%d short, so production runs at %d%% and defences stop"), Used - Made, P.efficiency());
		Hit({X - 6, A.Y + 4, 138, 62}, nullptr, Tip);
	}
	FTip Tip;
	Tip.Title = TEXT("Menu");
	Tip.Text = TEXT("Pause, save, settings and the list of keys.");
	Tip.Key = EKeys::Escape;
	Tool({A.Right() - 46, A.Y + 15, 40, 40}, TEXT("Gear"), false, [That](bool) { That->Show(EScreen::Pause); }, Tip);
	Layer = Base;
}

void SBrineHud::PaintMap() const
{
	const int32 Base = Layer;
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const FArea Map = MapArea();
	const double Top = Room.Y - 316;
	const bool bTools = Me() >= 0;
	Block({0, Top + 14, 322, 302});
	Buttons.Pop(); // Clicks on the map itself are for moving and ordering, so only its rim is blocked.
	Block({0, Top + 14, 322, 32});
	Block({270, Top + 46, 52, 270});
	Block({0, Top + 294, 322, 22});
	Block({0, Top + 46, 22, 250});
	if (UTexture2D* Texture = Mode->Match->MapPicture)
	{
		const FSlateBrush* Brush = Skinned(TEXT("Map"), TEXT("M_Map"), [](UMaterialInstanceDynamic& M) { M.SetVectorParameterValue(TEXT("Cuts"), FLinearColor(0, 26, 0, 0)); });
		if (const FSkinned* Skin = Skins.Find(TEXT("Map")); Skin && Skin->Material) Skin->Material->SetTextureParameterValue(TEXT("Picture"), Texture);
		Picture(Map, Brush);
	}
	const auto At = [&](const FVector2D& Cell) { return FVector2D(Map.X + Cell.Y / 128 * Map.W, Map.Y + (1 - Cell.X / 128) * Map.H); };
	++Layer;
	for (const brine::Structure& S : Sim()->structures)
	{
		if (!Mode->Match->Shows(S)) continue;
		const double Half = FMath::Max(2.6, S.size() * Map.W / 220);
		const FVector2D P = At(CellOf(S.centre()));
		Box({P.X - Half - 1, P.Y - Half - 1, Half * 2 + 2, Half * 2 + 2}, FLinearColor(0, 0, 0, 0.75f));
	}
	++Layer;
	for (const brine::Structure& S : Sim()->structures)
	{
		if (!Mode->Match->Shows(S)) continue;
		const double Half = FMath::Max(2.6, S.size() * Map.W / 220);
		const FVector2D P = At(CellOf(S.centre()));
		Box({P.X - Half, P.Y - Half, Half * 2, Half * 2}, TeamColour(S.owner));
	}
	for (const brine::Unit& U : Sim()->units)
	{
		if (!Mode->Match->Shows(U)) continue;
		const FVector2D P = At(CellOf(U.pos));
		Box({P.X - 1.6, P.Y - 1.6, 3.2, 3.2}, Selection.Contains(U.id) ? FLinearColor::White : FMath::Lerp(TeamColour(U.owner), FLinearColor::White, 0.18f));
	}
	++Layer;
	for (const FPing& P : Pings)
	{
		const double Age = FMath::Frac(Clock - P.At);
		Circle(At(P.Cell), 4 + 16 * (1 - Age), P.Colour.CopyWithNewOpacity(static_cast<float>(Age)), 2);
	}
	// What the camera sees.
	TArray<FVector2f> Corners;
	for (const FVector2D& Corner : {FVector2D(0, 0), FVector2D(Room.X, 0), FVector2D(Room.X, Room.Y), FVector2D(0, Room.Y), FVector2D(0, 0)})
	{
		FVector2D Cell;
		if (!GroundAt(Corner, Cell)) break;
		const FVector2D P = At(Cell);
		Corners.Emplace(FMath::Clamp(P.X, Map.X + 1, Map.Right() - 1), FMath::Clamp(P.Y, Map.Y + 1, Map.Low() - 1));
	}
	if (Corners.Num() == 5) Lines(Corners, FLinearColor(1, 1, 1, 0.85f), 1.6f);
	++Layer;
	Picture({-kRim, Top - kRim, 512, 512}, Art(Piece(Make(), TEXT("Map"))));
	Layer += 2;
	if (!bTools) { Layer = Base; return; }

	const auto Socket = [&](int32 Place, const TCHAR* Mark, const TCHAR* Title, const TCHAR* Text, FKey Key, bool bOn, TFunction<void(bool)> Click) {
		FTip Tip;
		Tip.Title = Title;
		Tip.Text = Text;
		Tip.Key = Key;
		Tool({279, Top + 113 + Place * 45.0, 35, 35}, Mark, bOn, MoveTemp(Click), Tip);
	};
	Socket(0, TEXT("Home"), TEXT("Go home"), TEXT("Moves the view to your base."), EKeys::H, false, [That](bool) { That->Camera()->LookAt(CellOf(That->Sim()->map.starts[That->Me()])); });
	Socket(1, TEXT("Alarm"), TEXT("Last alarm"), TEXT("Moves the view to where something last went wrong."), EKeys::SpaceBar, Clock - LastAlarm < 6 && FMath::Fmod(Clock, 0.6) < 0.3, [That](bool) { That->Camera()->LookAt(That->LastTrouble); });
	Socket(2, TEXT("Repair"), TEXT("Repair"), TEXT("Click a damaged building to mend it for credits. Hold Shift to pick several."), EKeys::K, Doing == EMode::Repair, [That](bool) { That->SetMode(That->Doing == EMode::Repair ? EMode::Normal : EMode::Repair); });
	Socket(3, TEXT("Sell"), TEXT("Sell"), TEXT("Click a building to take it down and get half its cost back."), EKeys::L, Doing == EMode::Sell, [That](bool) { That->SetMode(That->Doing == EMode::Sell ? EMode::Normal : EMode::Sell); });
	Layer = Base;
}

/** Who is in the match, and who still stands. */
void SBrineHud::PaintRoster() const
{
	const int32 Base = Layer;
	const double Wide = FMath::Min(136.0, (Room.X / 2 - 230 - 44) / 4);
	double X = 16;
	for (int32 i = 0; i < brine::kPlayers; ++i)
	{
		const brine::Player& P = Sim()->players[i];
		const int32 Fell = Mode->Match->FinalTicks()[i];
		if (!P.alive && Fell == 0) continue; // An empty seat.
		Layer = Base;
		const FArea A{X, 12, Wide - 6, 42};
		const FLinearColor Colour = P.alive ? Side(P.faction) : Dim;
		FTip Tip;
		Tip.Title = BrineText::Name(brine::factionDef(P.faction).name);
		Tip.Text = P.alive ? FString::Printf(TEXT("%s\n%s"), i == Me() ? TEXT("Your side") : *FString::Printf(TEXT("Played by: %s"), *SeatName(i)), *BrineText::Name(brine::factionDef(P.faction).blurb)) : FString::Printf(TEXT("Fell after %s"), *ClockText(Fell));
		Hit(A, nullptr, Tip);
		Plate(A, ESkin::Glass, Colour, 0.9f, FVector4f(0, 0, 12, 0));
		++Layer;
		Box({A.X, A.Y, 3, A.H}, Colour);
		Emblem(P.faction, A.X + 25, A.Mid().Y, 32, Colour);
		WriteIn(BrineText::Short(P.faction), A.X + 46, A.Y + 15, A.W - 52, 9.5f, P.alive ? Bright : Soft, 0, EFace::Title, 40);
		WriteIn(P.alive ? SeatName(i) : FString(TEXT("Out")), A.X + 46, A.Y + 30, A.W - 52, 8.5f, i == Me() ? Colour : Soft);
		if (!P.alive) Lines({FVector2f(A.X + 12, A.Low() - 9), FVector2f(A.X + 38, A.Y + 9)}, Soft, 2);
		X += Wide;
	}
	Layer = Base;
}

void SBrineHud::PaintNotes() const
{
	const int32 Base = Layer;
	double Y = 84;
	for (const FNote& Note : Notes)
	{
		const double Age = Clock - Note.At;
		const double In = 1 - FMath::Cube(1 - FMath::Clamp(Age / 0.3, 0.0, 1.0));
		Alpha = static_cast<float>(FMath::Clamp((7 - Age) / 1.2, 0.0, 1.0) * In);
		const double X = 16 - 60 * (1 - In);
		Beam({X, Y - 15, FMath::Max(300.0, Measured(Note.Text, 11.5f, EFace::Strong) + 150), 30}, Note.Colour, 0.9f, false, 0.12f, 0.05f);
		++Layer;
		Box({X, Y - 15, 4, 30}, Note.Colour);
		Write(Note.Text, X + 18, Y, 11.5f, FMath::Lerp(Note.Colour, FLinearColor::White, 0.45f), 0, EFace::Strong);
		Layer = Base;
		Y += 35;
	}
	Alpha = 1;
}

void SBrineHud::PaintHerald() const
{
	if (Heralds.IsEmpty() || Heralds[0].At <= 0) return;
	const FHerald& News = Heralds[0];
	const int32 Base = Layer;
	const float Age = static_cast<float>(Clock - News.At);
	const float In = FMath::InterpEaseOut(0.0f, 1.0f, FMath::Clamp(Age / 0.45f, 0.0f, 1.0f), 3.0f);
	Alpha = FMath::Clamp((4.2f - Age) / 0.6f, 0.0f, 1.0f) * In;
	const double Mid = Room.X / 2;
	const double Y = Room.Y * 0.225;
	const double Wide = FMath::Min(Room.X, 1180.0) * (0.55 + 0.45 * In);
	Beam({Mid - Wide / 2, Y - 50, Wide, 108}, News.Colour, 0.92f, true, 0.75f, 0.03f);
	++Layer;
	// The letters settle into place.
	WriteIn(News.Title, Mid, Y - 9, Wide * 0.7, 36, Bright, 0.5f, EFace::Title, static_cast<int32>(140 + 160 * (1 - In)));
	Write(News.Text, Mid, Y + 32, 13, FMath::Lerp(News.Colour, FLinearColor::White, 0.35f), 0.5f, EFace::Label, 60);
	Alpha = 1;
	Layer = Base;
}

/** Groups kept with Ctrl and a number, as tabs. */
void SBrineHud::PaintGroups(double Low) const
{
	const int32 Base = Layer;
	SBrineHud* That = const_cast<SBrineHud*>(this);
	int32 Count = 0;
	for (int32 i = 1; i < 10; ++i) Count += !Groups[i].IsEmpty();
	double X = Room.X / 2 - Count * 33;
	for (int32 i = 1; i < 10; ++i)
	{
		const brine::Unit* First = nullptr;
		int32 Left = 0;
		for (const Id Member : Groups[i])
			if (const brine::Unit* U = Sim()->unit(Member))
			{
				if (!First) First = U;
				++Left;
			}
		if (Groups[i].IsEmpty()) continue;
		Layer = Base;
		const FArea A{X, Low - 40, 62, 36};
		X += 66;
		if (!First) continue;
		FTip Tip;
		Tip.Title = FString::Printf(TEXT("Group %d"), i);
		Tip.Text = TEXT("Click to pick it up. Twice goes there.");
		const bool bHot = Hit(A, [That, i](bool) { That->UseGroup(i, false); }, Tip);
		const bool bOn = Selection == Groups[i];
		Plate(A, ESkin::Slot, Soft, 1, FVector4f(8, 8, 0, 0));
		++Layer;
		Plate(A, bOn ? ESkin::SlotOn : ESkin::SlotHot, Side(Make()), bOn ? 1 : Ease(KeyOf(A, 3), bHot ? 1 : 0), FVector4f(8, 8, 0, 0));
		Picture({A.X + 22, A.Y + 1, 34, 34}, IconOf(First->def->name));
		++Layer;
		Write(FString::FromInt(i), A.X + 8, A.Y + 12, 9, Bright, 0, EFace::Title);
		Write(FString::FromInt(Left), A.X + 8, A.Y + 26, 7.5f, Soft);
	}
	Layer = Base;
}

void SBrineHud::PaintSelection() const
{
	const float Up = Ease(0x5e1ec7, Selection.IsEmpty() ? 0 : 1, 16);
	const double Left = FMath::Clamp(Room.X / 2 - 330, 322.0, FMath::Max(322.0, Room.X - 452 - 660));
	const double Top = Room.Y - 176 + 190 * (1 - Up);
	PaintGroups(FMath::Min(Room.Y - 6, Top + 6));
	if (Selection.IsEmpty() || Up < 0.02f) return;
	const int32 Base = Layer;
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const FLinearColor Accent = Side(Make());
	const FArea A{Left + 22, Top + 34, 616, 128};
	Block({Left, Top + 16, 660, 170});
	Blur(A, 7);
	++Layer;
	Plate({A.X - 2, A.Y - 2, A.W + 4, A.H + 4}, ESkin::Glass, Accent, 1, FVector4f(30, 30, 0, 0));
	++Layer;
	Picture({Left - kRim, Top - kRim, 1024, 256}, Art(Piece(Make(), TEXT("Select"))));
	Layer += 2;
	const int32 Panel = Layer;

	const auto Order = [this](brine::CommandKind Kind, Id Target) {
		return TFunction<void(bool)>([this, Kind, Target](bool) {
			brine::Command Command;
			Command.kind = Kind;
			Command.target = Target;
			Mode->Match->Send(Command);
		});
	};
	// Orders sit in a small grid on the right.
	int32 Given = 0;
	const auto Give1 = [&](const TCHAR* Mark, const TCHAR* Title, const TCHAR* Text, FKey Key, bool bOn, TFunction<void(bool)> Click) {
		FTip Tip;
		Tip.Title = Title;
		Tip.Text = Text;
		Tip.Key = Key;
		const FArea B{A.Right() - 104 + (Given % 2) * 50.0, A.Y + 16 + (Given / 2) * 50.0, 46, 46};
		++Given;
		Tool(B, Mark, bOn, MoveTemp(Click), Tip);
		if (Key.IsValid())
		{
			Layer += 2;
			Write(Key.GetDisplayName().ToString(), B.X + 5, B.Y + 9, 7, Soft, 0, EFace::Strong);
			Layer -= 2;
		}
	};
	const auto Portrait = [&](brine::Faction Of, const char* Name) {
		const FArea P{A.X + 10, A.Y + 6, 116, 116};
		Plate(P, ESkin::Slot, Side(Of), 1, FVector4f(24, 0, 12, 0));
		++Layer;
		Emblem(Of, P.Mid().X, P.Mid().Y, 104, Side(Of).CopyWithNewOpacity(0.13f));
		++Layer;
		Picture(P.In(3), IconOf(Name));
		Layer = Panel;
	};
	const double X = A.X + 142;
	const double Wide = A.W - 142 - 124;
	const auto Life = [&](int32 Now, int32 Most) {
		const double Full = static_cast<double>(Now) / FMath::Max(1, Most);
		Gauge({X, A.Y + 48, Wide, 13}, Ease(0x11fe, static_cast<float>(Full), 12), HealthColour(Full), 12);
		Write(FString::Printf(TEXT("%d / %d"), Now, Most), X + Wide, A.Y + 26, 10, Soft, 1, EFace::Strong);
	};

	if (const brine::Structure* S = Sim()->structure(Selection[0]))
	{
		const brine::Faction Of = Sim()->players[S->owner].faction;
		const char* Name = brine::factionDef(Of).structures[static_cast<int32>(S->role)];
		Portrait(Of, Name);
		WriteIn(BrineText::Name(Name), X, A.Y + 24, Wide - 100, 17, Bright, 0, EFace::Title, 50);
		Life(S->health, Sim()->maxHealth(*S));
		if (!S->done()) Write(TEXT("Going up"), X, A.Y + 80, 11, Gold, 0, EFace::Label, 40);
		else Paragraph(BrineText::Building(S->role), X, A.Y + 70, Wide, 10.5f, Soft);
		if (S->owner == Me() && S->done())
		{
			Give1(TEXT("Repair"), S->mending ? TEXT("Repairing") : TEXT("Repair"), TEXT("Mends this building for credits. Click again to stop."), FKey(), S->mending, Order(brine::CommandKind::Repair, S->id));
			if (S->role != Role::Headquarters) Give1(TEXT("Sell"), TEXT("Sell"), TEXT("Takes the building down and returns half its cost."), FKey(), false, Order(brine::CommandKind::Sell, S->id));
			if (S->role == Role::Barracks || S->role == Role::Factory || S->role == Role::Airfield)
				Give1(TEXT("Flag"), TEXT("Gathering point"), TEXT("Click the ground to set where new units gather. A right-click on the ground does the same."), FKey(), Doing == EMode::Rally, [That](bool) { That->SetMode(EMode::Rally); });
		}
		Layer = Base;
		return;
	}
	const brine::Unit* First = Sim()->unit(Selection[0]);
	if (!First) { Layer = Base; return; }
	if (First->owner == Me())
	{
		Give1(TEXT("Attack"), TEXT("Attack-move"), TEXT("Go somewhere and fight everything on the way."), EKeys::A, Doing == EMode::AttackMove, [That](bool) { That->SetMode(EMode::AttackMove); });
		Give1(TEXT("Stop"), TEXT("Stop"), TEXT("Drop every order and hold here."), EKeys::S, false, [That](bool) { That->Give(brine::Order::Idle, FVector2D::ZeroVector, 0, false); });
		if (Selection.Num() == 1 && (First->def->traits & brine::Carries)) Give1(TEXT("Unload"), TEXT("Unload"), TEXT("Everyone gets out here."), EKeys::D, false, Order(brine::CommandKind::Unload, First->id));
		const FVector2D There = CellOf(First->pos);
		Give1(TEXT("Sight"), TEXT("Go there"), TEXT("Moves the view to them."), FKey(), false, [That, There](bool) { That->Camera()->LookAt(There); });
	}
	TMap<const brine::UnitDef*, TArray<Id>> Kinds;
	TMap<const brine::UnitDef*, double> Health;
	int32 Now = 0;
	int32 Most = 0;
	for (const Id Member : Selection)
		if (const brine::Unit* U = Sim()->unit(Member))
		{
			Kinds.FindOrAdd(U->def).Add(Member);
			Health.FindOrAdd(U->def) += static_cast<double>(U->health) / Sim()->maxHealth(*U);
			Now += U->health;
			Most += Sim()->maxHealth(*U);
		}
	Kinds.KeySort([](const brine::UnitDef& L, const brine::UnitDef& R) { return &L < &R; });
	const bool bAlone = Selection.Num() == 1;
	if (Kinds.Num() == 1)
	{
		// One unit, or several alike: what they are, and how they're doing together.
		const brine::UnitDef& Def = *First->def;
		Portrait(Def.faction, Def.name);
		if (!bAlone)
		{
			Layer += 3;
			Outline = 2;
			Write(FString::Printf(TEXT("%d"), Selection.Num()), A.X + 118, A.Y + 24, 19, Bright, 1, EFace::Title);
			Outline = 0;
			Layer = Panel;
		}
		const double Long = WriteIn(BrineText::Name(Def.name), X, A.Y + 24, Wide - 130, 17, Bright, 0, EFace::Title, 50);
		if (bAlone && First->rank() > 0) Chevrons(First->rank(), X + Long + 18, A.Y + 22, 15);
		Life(Now, Most);
		if (bAlone && First->silenced > 0) Write(TEXT("Silenced by a Hush"), X, A.Y + 78, 10.5f, Warn);
		else Paragraph(BrineText::Unit(Def), X, A.Y + 68, Wide, 10, Soft);
		double Sx = X;
		const auto Stat = [&](const TCHAR* Mark, const FString& Value, const TCHAR* Title, const TCHAR* Text) {
			Symbol(Mark, Sx + 9, A.Y + 111, 17, Accent);
			const double Took = Write(Value, Sx + 22, A.Y + 111, 10, Bright, 0, EFace::Label, 20);
			FTip Tip;
			Tip.Title = Title;
			Tip.Text = Text;
			Hit({Sx, A.Y + 100, Took + 24, 22}, nullptr, Tip);
			Sx += Took + 40;
		};
		if (bAlone && (Def.traits & brine::Harvests)) Stat(TEXT("Crystal"), FString::Printf(TEXT("%d / %d"), First->cargo, Def.load), TEXT("Halcite aboard"), TEXT("It goes home when it's full."));
		else if (bAlone && (Def.traits & brine::Carries)) Stat(TEXT("Infantry"), FString::Printf(TEXT("%d / 8"), Sim()->passengers(First->id)), TEXT("Soldiers aboard"), TEXT("Select infantry and right-click this to board."));
		else if (Def.weapon.damage > 0)
		{
			Stat(TEXT("Damage"), FString::FromInt(Def.weapon.damage), TEXT("Damage"), TEXT("What one shot does, before armour."));
			Stat(TEXT("Reach"), FString::Printf(TEXT("%.1f"), Sim()->rangeOf(*First).toDouble()), TEXT("Range"), Def.weapon.ground && Def.weapon.air ? TEXT("Hits ground and air.") : Def.weapon.air ? TEXT("Hits air only.") : TEXT("Hits ground only."));
		}
		Stat(TEXT("Speed"), FString::Printf(TEXT("%.1f"), Def.speed.toDouble()), TEXT("Speed"), TEXT("In cells a second."));
		static const TCHAR* const Hides[] = {TEXT("Unarmoured"), TEXT("Light"), TEXT("Plate"), TEXT("Airframe"), TEXT("Structure")};
		Stat(TEXT("Armour"), Hides[static_cast<int32>(Def.armour)], TEXT("Armour"), TEXT("Some weapons are made for this kind, and others hardly scratch it."));
		Layer = Base;
		return;
	}
	Write(FString::Printf(TEXT("%d units"), Selection.Num()), A.X + 34, A.Y + 15, 10.5f, Accent, 0, EFace::Title, 60);
	const double Space = A.W - 128;
	constexpr int32 Across = 9;
	if (Selection.Num() <= Across * 2)
	{
		// Few enough to show every one of them.
		int32 Place = 0;
		for (const auto& [Def, Ids] : Kinds)
			for (const Id Member : Ids)
			{
				const brine::Unit* U = Sim()->unit(Member);
				const double Step = Space / Across;
				const FArea Tile{A.X + 12 + (Place % Across) * Step, A.Y + 27 + (Place / Across) * 49.0, Step - 4, 45};
				++Place;
				Layer = Panel;
				FTip Tip;
				Tip.Title = BrineText::Name(Def->name);
				Tip.Text = FString::Printf(TEXT("%d / %d. Click to select only this one."), U->health, Sim()->maxHealth(*U));
				const bool bHot = Hit(Tile, [That, Member](bool) { That->Choose({Member}); }, Tip);
				const float Hot = Ease(KeyOf(Tile, 2), bHot ? 1 : 0, 18);
				Plate(Tile, ESkin::Slot, Soft);
				++Layer;
				Picture({Tile.Mid().X - 20, Tile.Y - 1, 40, 40}, IconOf(Def->name));
				Plate(Tile, ESkin::SlotHot, Accent, Hot);
				++Layer;
				if (U->rank() > 0) Chevrons(U->rank(), Tile.X + 9, Tile.Y + 10, 9);
				const double Full = static_cast<double>(U->health) / Sim()->maxHealth(*U);
				Gauge({Tile.X + 4, Tile.Low() - 8, Tile.W - 8, 5}, Full, HealthColour(Full), 6);
			}
		Layer = Base;
		return;
	}
	// More than that, one picture for each kind.
	const double Each = FMath::Min(98.0, Space / FMath::Max(1, Kinds.Num()));
	double Cx = A.X + 12;
	for (const auto& [Def, Ids] : Kinds)
	{
		Layer = Panel;
		const FArea Card{Cx, A.Y + 30, Each - 5, 90};
		Cx += Each;
		FTip Tip;
		Tip.Title = BrineText::Name(Def->name);
		Tip.Text = TEXT("Click to select only these.");
		const bool bHot = Hit(Card, [That, Ids = Ids](bool) { That->Choose(Ids); }, Tip);
		const float Hot = Ease(KeyOf(Card, 2), bHot ? 1 : 0, 18);
		Plate(Card, ESkin::Slot, Soft);
		++Layer;
		const double Size = FMath::Min(Card.W, 74.0);
		Picture({Card.Mid().X - Size / 2, Card.Y + 2, Size, Size}, IconOf(Def->name));
		Plate(Card, ESkin::SlotHot, Accent, Hot);
		++Layer;
		Outline = 2;
		Write(FString::FromInt(Ids.Num()), Card.Right() - 6, Card.Y + 14, 14, Bright, 1, EFace::Title);
		Outline = 0;
		const double Full = Health[Def] / Ids.Num();
		Gauge({Card.X + 5, Card.Low() - 13, Card.W - 10, 7}, Full, HealthColour(Full), 9);
	}
	Layer = Base;
}

TArray<SBrineHud::FCard> SBrineHud::Cards() const
{
	TArray<FCard> All;
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const brine::Player& P = Self();
	if (Tab == 0)
	{
		const brine::Structure* Rising = nullptr;
		for (const brine::Structure& S : Sim()->structures)
			if (S.owner == Me() && !S.done()) Rising = &S;
		static constexpr Role Menu[] = {Role::Generator, Role::Refinery, Role::Barracks, Role::Factory, Role::Station, Role::Turret, Role::FlakTurret, Role::Airfield, Role::Citadel};
		for (const Role Kind : Menu)
		{
			const brine::StructureDef& Def = brine::structureDef(Kind);
			// The Orchard has no use for charge, but its Rootwell still counts as the first step.
			FCard& Card = All.AddDefaulted_GetRef();
			const char* Name = brine::factionDef(P.faction).structures[static_cast<int32>(Kind)];
			Card.Name = BrineText::Name(Name);
			Card.Icon = IconOf(Name);
			Card.Cost = Sim()->structureCost(Me(), Kind);
			Card.Tip.Text = Kind == Role::Generator && !brine::factionDef(P.faction).usesCharge ? TEXT("The first root of the base. Other buildings grow from it.") : BrineText::Building(Kind);
			if (brine::factionDef(P.faction).usesCharge && Def.charge != 0) Card.Tip.Text += FString::Printf(TEXT("\n%s %d charge"), Def.charge > 0 ? TEXT("Makes") : TEXT("Uses"), FMath::Abs(Def.charge));
			Card.bLocked = Sim()->count(Me(), Def.needs, true) == 0;
			if (Card.bLocked) Card.Tip.Need = FString::Printf(TEXT("Needs %s first"), *BrineText::A(BrineText::Name(brine::factionDef(P.faction).structures[static_cast<int32>(Def.needs)])));
			if (Rising && Rising->role == Kind) Card.Progress = 1 - Rising->left / (Def.buildTicks * 100.0f);
			Card.bReady = Doing == EMode::Place && Placing == Kind;
			const bool bBusy = Rising != nullptr;
			const int32 Cost = Card.Cost;
			if (!Card.bLocked) Card.Click = [That, Kind, bBusy, Cost](bool) {
				if (bBusy) That->Say(TEXT("One building at a time"), BrineInk::Warn, TEXT("Denied"));
				else if (That->Self().credits < Cost) That->Say(TEXT("Not enough credits"), BrineInk::Warn, TEXT("Denied"));
				else
				{
					That->SetMode(EMode::Place);
					That->Placing = Kind;
				}
			};
		}
		return All;
	}
	const brine::UnitClass Kind = static_cast<brine::UnitClass>(Tab - 1);
	const brine::Queue& Queue = P.queues[Tab - 1];
	for (int32 i = 0; i < static_cast<int32>(brine::allUnits().size()); ++i)
	{
		const brine::UnitDef& Def = brine::allUnits()[i];
		if (Def.faction != P.faction || Def.kind != Kind) continue;
		FCard& Card = All.AddDefaulted_GetRef();
		Card.Name = BrineText::Name(Def.name);
		Card.Icon = IconOf(Def.name);
		Card.Cost = Sim()->unitCost(Me(), Def);
		Card.Tip.Text = BrineText::Unit(Def);
		Card.bLocked = !Sim()->canTrain(Me(), Def);
		if (Card.bLocked)
		{
			const Role From = Kind == brine::UnitClass::Infantry ? Role::Barracks : Kind == brine::UnitClass::Vehicle ? Role::Factory : Role::Airfield;
			const Role Missing = Sim()->count(Me(), From, true) == 0 ? From : Def.tier == 2 || Sim()->count(Me(), Role::Station, true) == 0 ? Role::Station : Role::Citadel;
			Card.Tip.Need = FString::Printf(TEXT("Needs %s first"), *BrineText::A(BrineText::Name(brine::factionDef(P.faction).structures[static_cast<int32>(Missing)])));
		}
		else Card.Tip.Text += TEXT("\nRight-click takes the last one off the queue.");
		for (const uint16 Item : Queue.items) Card.Waiting += Item == i;
		if (!Queue.items.empty() && Queue.items[0] == i) Card.Progress = FMath::Clamp(Queue.progress / (Def.buildTicks * 100.0f), 0.0f, 1.0f);
		const int32 Page = Tab - 1;
		if (!Card.bLocked) Card.Click = [That, i, Page](bool bRight) {
			brine::Command Command;
			Command.kind = bRight ? brine::CommandKind::Cancel : brine::CommandKind::Train;
			Command.what = bRight ? Page : i;
			That->Mode->Match->Send(Command);
			if (!bRight && That->Self().credits < That->Sim()->unitCost(That->Me(), brine::allUnits()[i])) That->Say(TEXT("Queued until there are enough credits"), BrineInk::Warn);
		};
	}
	return All;
}

void SBrineHud::PaintBuild() const
{
	const int32 Base = Layer;
	const double Left = Room.X - 452;
	const double Top = Room.Y - 340;
	const FArea A{Left + 22, Top + 52, 412, 268};
	const FLinearColor Accent = Side(Self().faction);
	SBrineHud* That = const_cast<SBrineHud*>(this);
	Block({Left, Top + 20, 452, 320});
	Blur(A, 7);
	++Layer;
	Plate({A.X - 2, A.Y - 2, A.W + 4, A.H + 4}, ESkin::Glass, Accent, 1, FVector4f(28, 0, 0, 0));
	++Layer;
	Picture({Left - kRim, Top - kRim, 512, 512}, Art(Piece(Self().faction, TEXT("Build"))));
	Layer += 2;
	static const TCHAR* const Pages[] = {TEXT("Buildings"), TEXT("Infantry"), TEXT("Vehicles"), TEXT("Aircraft")};
	static const TCHAR* const PageTexts[] = {TEXT("Put up one at a time, near your other buildings."), TEXT("Trained at your barracks."), TEXT("Built at your factory."), TEXT("Built at your airfield.")};
	static const FKey PageKeys[] = {EKeys::F1, EKeys::F2, EKeys::F3, EKeys::F4};
	Outline = 1;
	Write(Pages[Tab], Left + 358, Top + 34, 10, Bright, 0.5f, EFace::Title, 120);
	Outline = 0;
	const int32 Panel = Layer;
	for (int32 i = 0; i < 4; ++i)
	{
		Layer = Panel;
		const double Wide = (A.W - 30 - 9) / 4;
		const FArea T{A.X + 30 + i * (Wide + 3), A.Y + 5, Wide, 32};
		FTip Tip;
		Tip.Title = Pages[i];
		Tip.Text = PageTexts[i];
		Tip.Key = PageKeys[i];
		const bool bHot = Hit(T, [That, i](bool) { That->Tab = i; }, Tip);
		const float On = Ease(0x7ab0 + i, Tab == i ? 1 : 0, 16);
		const float Hot = Ease(0x7ac0 + i, bHot ? 1 : 0, 18);
		const FVector4f Cuts(7, 0, 0, 0);
		Plate(T, ESkin::Slot, Soft, 1, Cuts);
		++Layer;
		Plate(T, ESkin::SlotOn, Accent, On, Cuts);
		Plate(T, ESkin::SlotHot, Accent, Hot * (1 - On), Cuts);
		++Layer;
		Symbol(Pages[i], T.Mid().X, T.Mid().Y, 25, FMath::Lerp(FMath::Lerp(Soft, Bright, Hot), FLinearColor::White, On).CopyWithNewOpacity(1));
		const int32 Waiting = i == 0 ? 0 : static_cast<int32>(Self().queues[i - 1].items.size());
		if (Waiting > 0) Write(FString::FromInt(Waiting), T.Right() - 8, T.Y + 11, 9, Gold, 1, EFace::Title);
	}
	const TArray<FCard> All = Cards();
	for (int32 i = 0; i < kAcross * 2; ++i)
	{
		Layer = Panel;
		const FArea Slot{A.X + 3 + (i % kAcross) * 81.5, A.Y + 42 + (i / kAcross) * 80.0, 79, 77};
		if (!All.IsValidIndex(i))
		{
			Plate(Slot, ESkin::Slot, Soft, 0.55f);
			continue;
		}
		const FCard& Card = All[i];
		const bool bPoor = Card.Cost > Self().credits;
		FTip Tip = Card.Tip;
		Tip.Title = Card.Name;
		Tip.Cost = Card.Cost;
		Tip.Key = kCardKeys[i];
		const bool bHot = Hit(Slot, Card.Click, Tip) && !Card.bLocked;
		const float Hot = Ease(KeyOf(Slot, Tab), bHot ? 1 : 0, 18);
		Plate(Slot, ESkin::Slot, Card.bLocked ? Dim : Soft, Card.bLocked ? 0.7f : 1);
		++Layer;
		const double Grow = 2.5 * Hot;
		Picture({Slot.X + 7 - Grow, Slot.Y + 1 - Grow, 65 + Grow * 2, 65 + Grow * 2}, Card.Icon, Card.bLocked ? FLinearColor(0.10f, 0.12f, 0.125f, 0.75f) : bPoor ? FLinearColor(0.55f, 0.55f, 0.55f) : FLinearColor::White);
		++Layer;
		if (Card.Progress >= 0)
		{
			Sweep(Slot, Card.Progress, Accent);
			Plate(Slot, ESkin::Work, Accent);
			++Layer;
		}
		if (Card.bReady) Plate(Slot, ESkin::SlotOn, Gold);
		Plate(Slot, ESkin::SlotHot, Accent, Hot);
		++Layer;
		if (Card.bLocked) Symbol(TEXT("Lock"), Slot.Mid().X, Slot.Y + 33, 24, FLinearColor(0.30f, 0.36f, 0.365f));
		Outline = 1;
		Write(kCardKeys[i].GetDisplayName().ToString(), Slot.X + 5, Slot.Y + 9, 7.5f, Card.bLocked ? Dim : Soft, 0, EFace::Strong);
		if (!Card.bLocked) Write(FString::FromInt(Card.Cost), Slot.Right() - 5, Slot.Y + 9, 8.5f, bPoor ? Warn : Bright, 1, EFace::Strong);
		if (Card.Waiting > 0) Write(FString::Printf(TEXT("×%d"), Card.Waiting), Slot.X + 5, Slot.Y + 51, 13, Gold, 0, EFace::Title);
		if (Card.Progress >= 0) Write(FString::Printf(TEXT("%d%%"), FMath::FloorToInt32(Card.Progress * 100)), Slot.Mid().X, Slot.Y + 33, 12, Bright, 0.5f, EFace::Title);
		// These are too narrow for the display letters.
		WriteIn(Card.Name, Slot.Mid().X, Slot.Low() - 10, Slot.W - 6, 8.5f, Card.bLocked ? Dim * 1.6f : FMath::Lerp(FLinearColor(0.68f, 0.75f, 0.74f), FLinearColor::White, Hot).CopyWithNewOpacity(1), 0.5f);
		Outline = 0;
	}
	Layer = Panel;
	PaintPath({A.X + 3, A.Y + 205, A.W - 7, 60});
	Layer = Base;
}

/** The upgrade path, then the power it ends in. */
void SBrineHud::PaintPath(const FArea& Row) const
{
	const int32 Base = Layer;
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const brine::Player& P = Self();
	const FLinearColor Accent = Side(P.faction);
	const auto Named = [&](Role Kind) { return BrineText::Name(brine::factionDef(P.faction).structures[static_cast<int32>(Kind)]); };
	if (P.path < 0)
	{
		const bool bOpen = Sim()->count(Me(), Role::Station, true) > 0;
		FTip Tip;
		Tip.Title = TEXT("Upgrade path");
		Tip.Text = TEXT("Pick one of three. The other two are closed for the rest of the match.");
		Tip.Key = EKeys::P;
		if (!bOpen) Tip.Need = FString::Printf(TEXT("Needs %s first"), *BrineText::A(Named(Role::Station)));
		if (bOpen)
		{
			Push(Row, TEXT("Choose your upgrade path"), [That](bool) {
				That->bChoosing = true;
				That->ChoosingAt = That->Clock;
			}, EPush::Primary, TEXT("Path"), Tip);
			return;
		}
		Hit(Row, nullptr, Tip);
		Plate(Row, ESkin::Slot, Dim, 0.6f);
		++Layer;
		Symbol(TEXT("Lock"), Row.X + 32, Row.Mid().Y, 26, FLinearColor(0.25f, 0.30f, 0.305f));
		Write(TEXT("Upgrade paths"), Row.X + 58, Row.Y + 21, 11, Soft, 0, EFace::Title, 60);
		Write(FString::Printf(TEXT("Open with %s"), *BrineText::A(Named(Role::Station))), Row.X + 58, Row.Y + 41, 9.5f, Soft);
		Layer = Base;
		return;
	}
	const brine::PathDef& Path = brine::allPaths()[P.path];
	const bool bWhole = P.steps >= 3;
	const FArea Left{Row.X, Row.Y, bWhole ? 150.0 : Row.W, Row.H};
	const auto Pips = [&](double Right, double Y) {
		for (int32 i = 0; i < 3; ++i)
		{
			const FArea Pip{Right - 78 + i * 27.0, Y - 4, 24, 8};
			const double Done = i < P.steps ? 1 : i == P.steps && P.research > 0 ? 1 - P.research / static_cast<double>(brine::secs(40)) : 0;
			Box(Pip, Soft.CopyWithNewOpacity(0.22f));
			Gauge(Pip, Done, Accent, 0);
		}
	};
	if (bWhole)
	{
		FTip Tip;
		Tip.Title = BrineText::Name(Path.name);
		Tip.Text = BrineText::Name(Path.blurb);
		Hit(Left, nullptr, Tip);
		Plate(Left, ESkin::Slot, Accent);
		++Layer;
		WriteIn(BrineText::Name(Path.name), Left.X + 12, Left.Y + 21, Left.W - 20, 11, Bright, 0, EFace::Title, 40);
		Pips(Left.X + 90, Left.Y + 43);
		Layer = Base;
		const BrineText::FPower Power = BrineText::Power(Sim()->powerOf(Me()));
		const FArea Right{Row.X + 156, Row.Y, Row.W - 156, Row.H};
		FTip Use;
		Use.Title = Power.Name;
		Use.Text = Power.Text;
		Use.Key = EKeys::F;
		if (P.powerWait <= 0)
		{
			Push(Right, Power.Name, [That](bool) { That->UsePower(); }, EPush::Primary, nullptr, Use);
			return;
		}
		Hit(Right, nullptr, Use);
		Plate(Right, ESkin::Slot, Soft);
		++Layer;
		Write(Power.Name, Right.X + 14, Right.Y + 21, 11, Soft, 0, EFace::Title, 40);
		Write(ClockText(P.powerWait), Right.Right() - 12, Right.Y + 21, 12, Bright, 1, EFace::Title);
		Gauge({Right.X + 14, Right.Y + 38, Right.W - 26, 9}, 1 - P.powerWait / static_cast<double>(brine::kPowerWait), Gold, 9);
		Layer = Base;
		return;
	}
	const brine::PathStep& Step = Path.steps[P.steps];
	const bool bWaits = P.steps == 2 && Sim()->count(Me(), Role::Citadel, true) == 0;
	const bool bBusy = P.research > 0;
	FTip Tip;
	Tip.Title = BrineText::Name(Step.name);
	Tip.Text = BrineText::Step(Step);
	if (Step.power != brine::Power::None) Tip.Text += FString::Printf(TEXT("\nUnlocks %s. %s"), BrineText::Power(Step.power).Name, BrineText::Power(Step.power).Text);
	Tip.Key = EKeys::P;
	Tip.Cost = Step.cost;
	if (bWaits) Tip.Need = FString::Printf(TEXT("Needs %s first"), *BrineText::A(Named(Role::Citadel)));
	const bool bLive = !bBusy && !bWaits;
	const bool bHot = Hit(Left, bLive ? TFunction<void(bool)>([That, Cost = Step.cost](bool) {
		if (That->Self().credits < Cost)
		{
			That->Say(TEXT("Not enough credits"), Warn, TEXT("Denied"));
			return;
		}
		brine::Command Command;
		Command.kind = brine::CommandKind::Path;
		That->Mode->Match->Send(Command);
	}) : nullptr, Tip) && bLive;
	Plate(Left, ESkin::Slot, bLive ? Accent : Soft);
	++Layer;
	Plate(Left, ESkin::SlotHot, Accent, Ease(0x9a7b, bHot ? 1 : 0, 18));
	if (bBusy) Plate(Left, ESkin::Work, Accent);
	++Layer;
	WriteIn(FString::Printf(TEXT("%s, step %d of 3"), *BrineText::Name(Path.name), P.steps + 1), Left.X + 14, Left.Y + 18, Left.W - 120, 9, Soft, 0, EFace::Label, 30);
	WriteIn(BrineText::Name(Step.name), Left.X + 14, Left.Y + 40, Left.W - 140, 14, bWaits ? Soft : Bright, 0, EFace::Title, 50);
	Pips(Left.Right() - 12, Left.Y + 18);
	if (bBusy) Write(ClockText(P.research), Left.Right() - 14, Left.Y + 41, 13, Accent, 1, EFace::Title);
	else
	{
		const double Took = Write(FString::FromInt(Step.cost), Left.Right() - 14, Left.Y + 41, 13, Step.cost > P.credits ? Warn : Bright, 1, EFace::Title);
		Symbol(bWaits ? TEXT("Lock") : TEXT("Crystal"), Left.Right() - 26 - Took, Left.Y + 41, 17, bWaits ? Soft : Salt);
	}
	Layer = Base;
}

/** Explains whatever the pointer is on. */
void SBrineHud::PaintTip() const
{
	const FButton* Hot = nullptr;
	for (const FButton& B : Buttons)
		if (B.Area.Has(Mouse)) Hot = &B;
	if (!Hot || Hot->Tip.Title.IsEmpty() || bSliding) return;
	const int32 Base = Layer;
	const FTip Tip = Hot->Tip;
	const FArea Of = Hot->Area;
	const FString Cap = Tip.Key.IsValid() ? Tip.Key.GetDisplayName().ToString() : FString();
	const double Wide = 350;
	// Measured first by writing it unseen.
	Alpha = 0;
	const double Tall = Tip.Text.IsEmpty() ? 0 : Paragraph(Tip.Text, 0, 0, Wide - 36, 10.5f, Soft) + 6;
	const double More = Tip.Need.IsEmpty() ? 0 : Paragraph(Tip.Need, 0, 0, Wide - 62, 10.5f, Soft) + 8;
	Alpha = 1;
	const float In = Ease(KeyOf(Of, 0x71b), 1, 16);
	FArea A{FMath::Clamp(Of.Mid().X - Wide / 2, 12.0, Room.X - Wide - 12), 0, Wide, 44 + (Tip.Cost >= 0 ? 24 : 0) + Tall + More};
	// Beside or above a console, so that it never hides what is being chosen from.
	const bool bPlaying = Screen == EScreen::Play && !bChoosing;
	double Over = Of.Y;
	if (bPlaying && Of.Y > Room.Y - 340 && Of.X > Room.X - 452) Over = Room.Y - 340 + 22;
	else if (bPlaying && Of.Y > Room.Y - 176) Over = Room.Y - 176 + 22;
	A.Y = Of.Y > Room.Y / 2 ? Over - A.H - 12 + 8 * (1 - In) : Of.Low() + 12 - 8 * (1 - In);
	if (bPlaying && Of.Y > Room.Y - 316 && Of.X < 322)
	{
		A.X = 334 - 8 * (1 - In);
		A.Y = FMath::Min(Of.Mid().Y - A.H / 2, Room.Y - A.H - 12);
	}
	Alpha = In;
	Shadow(A);
	++Layer;
	const FLinearColor Accent = Me() >= 0 && Screen != EScreen::Setup ? Side(Make()) : Salt;
	Plate(A, ESkin::Tip, Accent);
	++Layer;
	double Y = A.Y + 23;
	WriteIn(Tip.Title, A.X + 18, Y, Wide - 40 - (Cap.IsEmpty() ? 0 : 60), 13, Bright, 0, EFace::Title, 40);
	if (!Cap.IsEmpty()) KeyCap(Cap, A.Right() - 14, Y, 1);
	Y += 19;
	if (Tip.Cost >= 0)
	{
		const bool bPoor = Me() >= 0 && Self().credits < Tip.Cost;
		Symbol(TEXT("Crystal"), A.X + 26, Y + 8, 16, Salt);
		Write(FText::AsNumber(Tip.Cost).ToString(), A.X + 39, Y + 8, 11.5f, bPoor ? Warn : Bright, 0, EFace::Title);
		Y += 24;
	}
	if (Tall > 0) Paragraph(Tip.Text, A.X + 18, Y, Wide - 36, 10.5f, FLinearColor(0.56f, 0.63f, 0.625f));
	if (More > 0)
	{
		Symbol(TEXT("Lock"), A.X + 27, Y + Tall + 11, 16, Warn);
		Paragraph(Tip.Need, A.X + 42, Y + Tall + 2, Wide - 62, 10.5f, Warn);
	}
	Alpha = 1;
	Layer = Base;
}

/** Three columns, one choice. */
void SBrineHud::PaintPaths() const
{
	const int32 Base = Layer;
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const brine::Faction Mine = Self().faction;
	const FLinearColor Accent = Side(Mine);
	const float In = FMath::InterpEaseOut(0.0f, 1.0f, FMath::Clamp(static_cast<float>((Clock - ChoosingAt) / 0.35), 0.0f, 1.0f), 3.0f);
	const FArea Whole{0, 0, Room.X, Room.Y};
	Block(Whole);
	Alpha = In;
	Blur(Whole, 14);
	++Layer;
	Shade(TEXT("Menu"), FLinearColor(0.001f, 0.004f, 0.006f), 1);
	Layer += 2;
	const double Wide = FMath::Min(450.0, (Room.X - 80) / 3);
	const double High = 590;
	const double Left = Room.X / 2 - Wide * 1.5;
	const double Top = Room.Y / 2 - High / 2 + 26;
	Badge(Mine, Room.X / 2, Top - 152, 104);
	Write(TEXT("Choose your path"), Room.X / 2, Top - 74, 30, Bright, 0.5f, EFace::Title, 160);
	Write(TEXT("The other two are closed for the rest of the match"), Room.X / 2, Top - 36, 12, Soft, 0.5f);
	const int32 Panel = Layer;
	int32 Column = 0;
	for (int32 i = 0; i < static_cast<int32>(brine::allPaths().size()); ++i)
	{
		const brine::PathDef& Path = brine::allPaths()[i];
		if (Path.faction != Mine) continue;
		Layer = Panel;
		const float Late = FMath::InterpEaseOut(0.0f, 1.0f, FMath::Clamp(static_cast<float>((Clock - ChoosingAt - 0.08 - Column * 0.07) / 0.35), 0.0f, 1.0f), 3.0f);
		Alpha = Late;
		const FArea C{Left + Column++ * Wide + 8, Top + 30 * (1 - Late), Wide - 16, High};
		const int32 Cost = Path.steps[0].cost;
		const bool bHot = Hit(C, [That, i, Cost](bool) {
			if (That->Self().credits < Cost)
			{
				That->Say(TEXT("Not enough credits for the first step"), Warn, TEXT("Denied"));
				That->bChoosing = false;
				return;
			}
			brine::Command Command;
			Command.kind = brine::CommandKind::Path;
			Command.what = i;
			That->Mode->Match->Send(Command);
			That->bChoosing = false;
		});
		const float Hot = Ease(0xc401 + Column, bHot ? 1 : 0, 14);
		Shadow(C);
		++Layer;
		Plate(C, ESkin::Sheet, Accent);
		++Layer;
		Plate(C, ESkin::PrimaryHot, Accent, Hot * 0.75f, FVector4f(22, 0, 22, 0));
		Emblem(Mine, C.Right() - 90, C.Y + 92, 190, Accent.CopyWithNewOpacity(0.05f + 0.07f * Hot));
		++Layer;
		WriteIn(BrineText::Name(Path.name), C.X + 28, C.Y + 46, C.W - 56, 21, Bright, 0, EFace::Title, 70);
		WriteIn(BrineText::Name(Path.blurb), C.X + 28, C.Y + 78, C.W - 50, 11, Soft);
		double Y = C.Y + 122;
		double Before = 0;
		for (int32 s = 0; s < 3; ++s)
		{
			const brine::PathStep& Step = Path.steps[s];
			const bool bEnds = Step.power != brine::Power::None;
			const FLinearColor Ink = bEnds ? Gold : Accent;
			const FVector2D Node(C.X + 46, Y + 14);
			if (s > 0) Box({Node.X - 1, Before + 20, 2, Node.Y - Before - 40}, Accent.CopyWithNewOpacity(0.45f));
			Before = Node.Y;
			Circle(Node, 17, Ink, 2.2f);
			if (bEnds) Symbol(TEXT("Bolt"), Node.X, Node.Y, 20, Ink);
			else Write(FString::FromInt(s + 1), Node.X, Node.Y, 13, Bright, 0.5f, EFace::Title);
			const double X = C.X + 80;
			WriteIn(BrineText::Name(Step.name), X, Y + 14, C.W - 190, 14, Bright, 0, EFace::Title, 40);
			const double Took = Write(FText::AsNumber(Step.cost).ToString(), C.Right() - 26, Y + 14, 11.5f, s == 0 && Self().credits < Step.cost ? Warn : Bright, 1, EFace::Label);
			Symbol(TEXT("Crystal"), C.Right() - 37 - Took, Y + 14, 15, Salt);
			Y += 36;
			Y += Paragraph(BrineText::Step(Step), X, Y, C.Right() - X - 24, 11, FLinearColor(0.58f, 0.65f, 0.645f));
			if (bEnds)
			{
				Y += 8;
				Write(TEXT("Signature power"), X, Y + 8, 9, Gold, 0, EFace::Label, 60);
				Y += 20;
				Y += Paragraph(BrineText::Power(Step.power).Text, X, Y, C.Right() - X - 24, 11, FLinearColor(0.80f, 0.72f, 0.58f));
			}
			Y += 30;
		}
		Write(TEXT("Take this path"), C.Mid().X, C.Low() - 32, 12, FMath::Lerp(Dim * 1.5f, FLinearColor::White, Hot).CopyWithNewOpacity(1), 0.5f, EFace::Title, 90);
	}
	Layer = Panel;
	Alpha = In;
	Push({Room.X / 2 - 90, Top + High + 26, 180, 42}, TEXT("Not yet"), [That](bool) { That->bChoosing = false; });
	Alpha = 1;
	Layer = Base;
}
