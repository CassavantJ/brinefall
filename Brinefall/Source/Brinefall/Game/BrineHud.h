#pragma once

#include "CoreMinimal.h"
#include "Fonts/FontCache.h"
#include "Fonts/SlateFontInfo.h"
#include "Game/BrineSave.h"
#include "View/BrineMatch.h"
#include "Widgets/SLeafWidget.h"

class ABrineCamera;
class ABrineGameMode;
class UMaterialInstanceDynamic;

/** The colours of the interface. */
namespace BrineInk
{
const FLinearColor Bright(0.86f, 0.91f, 0.89f);
const FLinearColor Soft(0.42f, 0.50f, 0.50f);
const FLinearColor Dim(0.17f, 0.21f, 0.215f);
const FLinearColor Salt(0.30f, 0.80f, 0.80f);
const FLinearColor Sea(0.20f, 0.66f, 0.86f);
const FLinearColor Gold(1.0f, 0.66f, 0.22f);
const FLinearColor Warn(1.0f, 0.40f, 0.12f);
const FLinearColor Bad(1.0f, 0.16f, 0.08f);
const FLinearColor Good(0.32f, 0.90f, 0.50f);

/** Each faction's colour on a dark panel. These four stay apart for colour-blind people as well. */
FLinearColor Side(brine::Faction Faction);
} // namespace BrineInk

/**
 * Everything drawn over the match, and everything a person does to it. Panels are drawn anew every frame,
 * and each notes its buttons through Hit(), which remembers where they are for the next click.
 * Lengths are in units of 1/1080 of the screen's height.
 *
 * BrineHudDraw.cpp has the drawing tools, BrineHudPlay.cpp the panels of a match, BrineHudMenu.cpp the menus
 * and BrineHud.cpp what a person does with the mouse and keys.
 */
class SBrineHud : public SLeafWidget
{
public:
	enum class EScreen : uint8 { Title, Setup, Online, Load, Play, Pause, Over, Settings, Guide };

	SLATE_BEGIN_ARGS(SBrineHud) {}
		SLATE_ARGUMENT(ABrineGameMode*, Mode)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	void Show(EScreen Next);
	/** For the test robot, which must not be disturbed by the real mouse: the only pointer to listen to. */
	int32 Listen = -1;
	/** Forgets the last match. */
	void Reset();
	/** Covers the screen, does something slow, and uncovers it again. With a match, it shows that army and where it's going. With nothing to do, it covers at once. */
	void Curtain(const FBrineSetup* Going, float Hold, TFunction<void()> Do);
	/** Nothing to cover, for tests that start in a match. */
	void Lift()
	{
		CurtainIs = ECurtain::Up;
		SetPause();
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual void Tick(const FGeometry& Geometry, const double Now, const float DeltaSeconds) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual void OnMouseLeave(const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnKeyChar(const FGeometry& Geometry, const FCharacterEvent& Event) override;
	virtual FReply OnKeyUp(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual void OnFocusLost(const FFocusEvent& Event) override { Held.Reset(); }
	virtual FCursorReply OnCursorQuery(const FGeometry& Geometry, const FPointerEvent& Event) const override;

private:
	enum class EMode : uint8 { Normal, AttackMove, Place, Power, Sell, Repair, Rally };
	enum class ECurtain : uint8 { Up, Falling, Down, Rising };
	/** Body and Strong are for reading. Title and Label are the game's own lettering, which only has capitals. */
	enum class EFace : uint8 { Body, Strong, Title, Label };
	/** Ways to draw a panel. Hot and On are laid over the plain one. */
	enum class ESkin : uint8 { Shadow, Glass, Sheet, Tip, Slot, SlotHot, SlotOn, Button, ButtonHot, ButtonOn, Primary, PrimaryHot, Key, Field, FieldOn, Select, Work, Count };
	enum class EPush : uint8 { Plain, On, Primary };

	struct FArea
	{
		double X = 0, Y = 0, W = 0, H = 0;
		bool Has(const FVector2D& P) const { return P.X >= X && P.Y >= Y && P.X < X + W && P.Y < Y + H; }
		FArea In(double By) const { return {X + By, Y + By, W - By * 2, H - By * 2}; }
		double Right() const { return X + W; }
		double Low() const { return Y + H; }
		FVector2D Mid() const { return FVector2D(X + W / 2, Y + H / 2); }
		bool Same(const FArea& A) const { return FMath::Abs(X - A.X) + FMath::Abs(Y - A.Y) + FMath::Abs(W - A.W) + FMath::Abs(H - A.H) < 2; }
	};
	/** What the box beside the pointer says. */
	struct FTip
	{
		FString Title;
		FString Text;
		FString Need; // What's missing, in a warning colour.
		int32 Cost = -1;
		FKey Key;
	};
	struct FButton
	{
		FArea Area;
		TFunction<void(bool bRight)> Click; // None for a panel, which only stops clicks from reaching the ground.
		FTip Tip;
		bool bSlides = false; // Held down, it keeps following the pointer.
	};
	struct FNote
	{
		FString Text;
		FLinearColor Colour;
		double At;
	};
	struct FPing
	{
		FVector2D Cell;
		FLinearColor Colour;
		double At;
	};
	/** Large words across the middle, one after another. */
	struct FHerald
	{
		FString Title;
		FString Text;
		FLinearColor Colour;
		double At = 0;
	};
	/** What one button on the build panel stands for. */
	struct FCard
	{
		FString Name;
		FTip Tip;
		const FSlateBrush* Icon = nullptr;
		int32 Cost = 0;
		int32 Waiting = 0;
		float Progress = -1;
		bool bLocked = false;
		bool bReady = false;
		TFunction<void(bool bRight)> Click;
	};
	struct FEase
	{
		float Value = 0;
		double Seen = -10;
	};
	struct FSkinned
	{
		TObjectPtr<UMaterialInstanceDynamic> Material;
		TSharedPtr<FSlateBrush> Brush;
	};

	// Drawing. These only work inside OnPaint. Everything goes on Layer, and text on the one above it.
	void Box(const FArea& A, const FLinearColor& Colour) const;
	void Picture(const FArea& A, const FSlateBrush* Brush, const FLinearColor& Tint = FLinearColor::White) const;
	/** Cuts are how much of each corner is missing: top left, top right, bottom right, bottom left. */
	void Plate(const FArea& A, ESkin Skin, const FLinearColor& Accent, float Opacity = 1, const FVector4f& Cuts = FVector4f(-1, 0, 0, 0)) const;
	void Blur(const FArea& A, float Strength) const;
	void Shadow(const FArea& A, float Reach = 26, float Opacity = 0.7f) const;
	/** Draws text with its middle at Y. Align is 0 for left, 0.5 for centred and 1 for right. Returns its width. */
	double Write(const FString& Text, double X, double Y, float Size, const FLinearColor& Colour, float Align = 0, EFace Face = EFace::Body, int32 Spacing = 0) const;
	/** The same, drawn smaller if it has to be. */
	double WriteIn(const FString& Text, double X, double Y, double Width, float Size, const FLinearColor& Colour, float Align = 0, EFace Face = EFace::Body, int32 Spacing = 0) const;
	TSharedPtr<const FShapedGlyphSequence> Laid(const FString& Text, float Size, EFace Face, int32 Spacing, bool bEdge) const;
	double Measured(const FString& Text, float Size, EFace Face = EFace::Body, int32 Spacing = 0) const;
	/** Wraps text to a width, and returns the height it took. */
	double Paragraph(const FString& Text, double X, double Y, double Width, float Size, const FLinearColor& Colour) const;
	void Lines(const TArray<FVector2f>& Points, const FLinearColor& Colour, float Width = 1) const;
	void Circle(const FVector2D& At, double Radius, const FLinearColor& Colour, float Width, float From = 0, float To = 1) const;
	/** A bar with a mark every Step units, or none. */
	void Gauge(const FArea& A, double Full, const FLinearColor& Colour, float Step = 0) const;
	void Sweep(const FArea& A, double Done, const FLinearColor& Colour) const;
	void Beam(const FArea& A, const FLinearColor& Colour, float Opacity, bool bBoth, float Lines = 0.8f, float Bright = 0.12f) const;
	/** Darkens the picture towards its edges. */
	double TitleLeft() const { return FMath::Max(72.0, Room.X * 0.062); }
	void Shade(const TCHAR* Kind, const FLinearColor& Colour, float Opacity) const;
	/** The painting of a faction's army, filling an area. Middle is the part to keep, from 0 to 1. */
	void Scene(const FArea& A, brine::Faction Side, double Middle, float Opacity, float Colour = 1, const FVector4f& Cuts = FVector4f(0, 0, 0, 0), float FadeLow = 0.55f, float FadeLeft = 0, float FadeHigh = 0) const;
	void Symbol(const TCHAR* Name, double X, double Y, double Size, const FLinearColor& Colour) const;
	void Emblem(brine::Faction Side, double X, double Y, double Size, const FLinearColor& Colour) const;
	void Badge(brine::Faction Side, double X, double Y, double Size, float Opacity = 1) const;
	double KeyCap(const FString& Text, double X, double Y, float Align = 0) const;
	void Chevrons(int32 Rank, double X, double Y, double Size) const;
	const FSlateBrush* Art(const FString& Path) const;
	const FSlateBrush* IconOf(const char* Name) const;
	const FSlateBrush* Skinned(const FString& Key, const TCHAR* Parent, TFunctionRef<void(UMaterialInstanceDynamic&)> Dress) const;
	/** Moves towards a value from frame to frame, starting at 0 when it wasn't drawn just before. */
	float Ease(uint32 Key, float Target, float Rate = 14) const;
	static uint32 KeyOf(const FArea& A, uint32 Salt = 0);
	/** 0 to 1 as this screen opens, for the thing at this place in line. */
	float Entry(int32 Place) const;

	/** Notes something to click. Returns whether the pointer is on it. */
	bool Hit(const FArea& A, TFunction<void(bool)> Click, const FTip& Tip = FTip()) const;
	void Block(const FArea& A) const { Hit(A, nullptr); }
	bool Push(const FArea& A, const FString& Label, TFunction<void(bool)> Click, EPush Kind = EPush::Plain, const TCHAR* Mark = nullptr, const FTip& Tip = FTip()) const;
	/** A square button with a symbol on it. */
	bool Tool(const FArea& A, const TCHAR* Mark, bool bOn, TFunction<void(bool)> Click, const FTip& Tip) const;
	/** Choices side by side, of which one is on. */
	void Choice(const FArea& A, TConstArrayView<const TCHAR*> Labels, int32 On, TFunction<void(int32)> Pick) const;
	/** A list of large words to pick from. Returns the one that is lit. */
	struct FEntry
	{
		const TCHAR* Label;
		const TCHAR* Text;
		TFunction<void(bool)> Click;
	};
	int32 Menu(double X, double Y, double Step, float Size, TConstArrayView<FEntry> Entries) const;
	void Slider(const TCHAR* Label, const FArea& A, float Value, TFunction<void(float)> Set) const;
	void Heading(const FString& Title, const FString& Text, const FArea& A) const;

	void PaintField() const;
	void PaintTide() const;
	void PaintMoney() const;
	void PaintMap() const;
	void PaintRoster() const;
	void PaintSelection() const;
	void PaintGroups(double Low) const;
	void PaintBuild() const;
	void PaintPath(const FArea& Row) const;
	void PaintNotes() const;
	void PaintHerald() const;
	void PaintTip() const;
	void PaintPaths() const;
	void PaintTitle() const;
	void PaintSetup() const;
	void PaintSeat(const FArea& A, int32 Seat) const;
	void PaintOnline() const;
	void PaintLoad() const;
	void PaintSettings() const;
	void PaintGuide() const;
	void PaintPause() const;
	void PaintOver() const;
	void PaintGraph(const FArea& A) const;
	void PaintCurtain() const;
	void Backdrop() const;
	/** A line to type in. */
	void Field(const FArea& A, const TCHAR* Label, FString* Value) const;
	/** A small chart of a kind of seabed. */
	const FSlateBrush* Seabed(brine::Seabed Kind) const;

	// The match.
	const brine::World* Sim() const;
	int32 Me() const;
	const brine::Player& Self() const { return Sim()->players[Me()]; }
	bool Playing() const { return Screen == EScreen::Play && CurtainIs != ECurtain::Down && Sim() && Me() >= 0; }
	FLinearColor TeamColour(int32 Player) const;
	/** Whose machinery the panels are made of. */
	brine::Faction Make() const { return Me() >= 0 ? Self().faction : brine::Faction::Meridian; }
	FString SeatName(int32 Seat) const;
	ABrineCamera* Camera() const;
	TArray<FCard> Cards() const;
	void Say(const FString& Text, const FLinearColor& Colour = BrineInk::Bright, const TCHAR* Chime = nullptr);
	void Announce(const FString& Title, const FString& Text, const FLinearColor& Colour, const TCHAR* Chime = nullptr);
	void Noise(const TCHAR* Name, float Volume = 1) const;
	/** The selected units answer in their people's voice. */
	void Answer(float Volume) const;
	void Ping(const FVector2D& Cell, const FLinearColor& Colour);
	void ReadNews();
	/** Whether the match should stand still. */
	void SetPause();
	void Back();

	// Pointing and ordering.
	bool Project(const FVector& World, FVector2D& Out) const;
	bool GroundAt(const FVector2D& P, FVector2D& Cell) const;
	brine::Id PickAt(const FVector2D& P) const;
	FArea MapArea() const { return {22, Room.Y - 316 + 46, 248, 248}; }
	bool MapCell(const FVector2D& P, FVector2D& Cell) const;
	void ClickField(const FVector2D& P, bool bAdd);
	void SelectBox(bool bAdd);
	void SelectLike(brine::Id Like);
	void Choose(const TArray<brine::Id>& Ids);
	void OrderTo(const FVector2D& Cell, brine::Id Target, bool bAttackMove);
	void Give(brine::Order Order, const FVector2D& Cell, brine::Id Target, bool bSpread);
	void UseGroup(int32 Number, bool bSet);
	void Place(const FVector2D& P);
	void UsePower();
	bool HasUnits() const;
	void SetMode(EMode Next);
	void SetCursors();

	ABrineGameMode* Mode = nullptr;
	EScreen Screen = EScreen::Title;
	EScreen CameFrom = EScreen::Title; // Where the settings and the guide go back to.
	double ShownAt = 0;
	EMode Doing = EMode::Normal;
	brine::Role Placing = brine::Role::Count;
	/** What is wrong with the spot under the mouse while placing. */
	brine::Spot PlacingAt = brine::Spot::Good;
	TArray<brine::Id> Selection;
	TArray<brine::Id> Groups[10];
	int32 LastGroup = -1;
	double LastGroupAt = 0;
	int32 Tab = 0;
	bool bChoosing = false;
	double ChoosingAt = 0;
	TSet<FKey> Held;
	FVector2D Mouse = FVector2D(-1, -1);
	FVector2D PressedAt;
	bool bPressed = false;
	bool bBoxing = false;
	bool bPanning = false;
	bool bOnMap = false;
	bool bSliding = false;
	FVector2D PannedFrom;
	double Scale = 1;
	FVector2D Room = FVector2D(1920, 1080);
	TArray<FNote> Notes;
	TArray<FHerald> Heralds;
	TArray<FPing> Pings;
	TArray<FPing> Marks; // Where orders were given, shown on the ground.
	FLinearColor Flash = FLinearColor::Black; // Colours the edges of the screen for a moment.
	double FlashAt = -100;
	FVector2D LastTrouble = FVector2D(64, 64);
	/** What I have sold, and for how much, until it is gone. */
	TMap<brine::Id, int32> Sold;
	double LastAlarm = -100;
	brine::TidePhase LastPhase = brine::TidePhase::Ebb;
	bool bLobby = false;
	FString* Typing = nullptr;
	FString MyName = TEXT("Player");
	FString Address = TEXT("127.0.0.1");
	FString Trouble; // What went wrong, shown on the menu screens.
	TArray<BrineSave::FEntry> Saves;
	bool bOverHeard = false; // The result has been sounded.
	FBrineSetup Next;
	double Clock = 0;
	float Delta = 0;
	bool bCursors = false;
	/** Credits as shown, which run after the real ones, and how fast they come in. */
	double Counted = 0;
	TArray<FVector2D> Mined; // When, and how much there had been by then.
	int32 GuideSide = 0;
	int32 GuideItem = 0;
	int32 Asked = 0; // What has been clicked once and needs to be clicked again.
	bool bWatching = false; // Beaten, but staying to see who wins.
	mutable int32 Lit = -1; // The line of a menu the keys have picked.

	ECurtain CurtainIs = ECurtain::Down;
	brine::Faction CurtainSide = brine::Faction::Count;
	brine::Seabed CurtainBed = brine::Seabed::Channel;
	double CurtainAt = -1;
	double CurtainFrom = 0;
	float CurtainHold = 1.2f;
	bool bCurtainBusy = false;
	int32 CurtainHint = 0;
	TFunction<void()> CurtainDo;

	// Only valid while painting.
	mutable FSlateWindowElementList* Out = nullptr;
	mutable const FGeometry* Shape = nullptr;
	mutable int32 Layer = 0;
	mutable float Alpha = 1; // Everything drawn is this solid.
	mutable float Outline = 0; // Text gets a dark edge this wide, for reading it over the battlefield.
	mutable TArray<FButton> Buttons;
	mutable TArray<TFunction<void(bool)>> MenuClicks;
	mutable FArea Hover; // What the pointer was on when the last picture was drawn.
	mutable bool bHover = false;
	mutable FArea Sounded;

	// Kept from one picture to the next.
	mutable TMap<FString, TSharedPtr<FSlateBrush>> Icons;
	mutable TMap<FString, FSkinned> Skins;
	mutable TMap<uint32, FSkinned> Plates;
	mutable TMap<uint32, FEase> Eases;
	mutable double SkinScale = 0;
	mutable TMap<TPair<FString, uint32>, TSharedPtr<const FShapedGlyphSequence>> Words;
	mutable double WordScale = 0;
	mutable TObjectPtr<UTexture2D> TideLevels;
	mutable FSlateBrush MapBrush;
	TSharedPtr<const FCompositeFont> TitleFont;
	TSharedPtr<const FCompositeFont> LabelFont;
};
