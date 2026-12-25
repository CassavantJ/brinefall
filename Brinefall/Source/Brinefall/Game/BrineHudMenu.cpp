// Everything that isn't the match itself: title, setup, loading, pause, settings, the field guide and the result.
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Game/BrineGame.h"
#include "Game/BrineHud.h"
#include "Game/BrineLink.h"
#include "Game/BrineSave.h"
#include "Game/BrineText.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/PlatformMisc.h"
#include "View/BrineSound.h"
#include "Widgets/SWindow.h"

using namespace BrineInk;

namespace
{

const TCHAR* const kLogo = TEXT("/Game/Art/Ui/T_Logo");
const FLinearColor kDark(0.001f, 0.004f, 0.006f);
constexpr int32 kSides = static_cast<int32>(brine::Faction::Count);

FString ClockText(int32 Ticks)
{
	const int32 Seconds = Ticks / brine::kTicksPerSecond;
	return FString::Printf(TEXT("%d:%02d"), Seconds / 60, Seconds % 60);
}

/** Where the best of each painting is, for cutting a card out of it. */
double MiddleOf(brine::Faction Side)
{
	static constexpr double Middles[] = {0.45, 0.42, 0.52, 0.50};
	return Middles[FMath::Clamp(static_cast<int32>(Side), 0, 3)];
}

} // namespace

/** The battle behind a menu, out of focus. */
void SBrineHud::Backdrop() const
{
	const float Before = Alpha;
	Alpha = Entry(0);
	Blur({0, 0, Room.X, Room.Y}, 16);
	++Layer;
	Shade(TEXT("Menu"), kDark, 1);
	++Layer;
	Alpha = Before;
	Block({0, 0, Room.X, Room.Y});
}

void SBrineHud::PaintTitle() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Shade(TEXT("Title"), kDark, 1);
	Layer += 2;
	const float In = Entry(0);
	const double X = TitleLeft();
	Alpha = In;
	Picture({X - 26 - 30 * (1 - In), 118, 800, 200}, Art(kLogo));
	Write(TEXT("The sea is coming back. Take what you can carry."), X + 6, 344, 14, FLinearColor(0.50f, 0.58f, 0.575f));
	Alpha = 1;
	const FEntry Entries[] = {
		{TEXT("New match"), TEXT("Choose your army, your rivals and the ground you fight on."), [That](bool) { That->Show(EScreen::Setup); }},
		{TEXT("Play with others"), TEXT("Up to four people, at home or over the internet."), [That](bool) { That->Show(EScreen::Online); }},
		{TEXT("Load a match"), TEXT("Carry on where you left off."), [That](bool) { That->Show(EScreen::Load); }},
		{TEXT("Field guide"), TEXT("Every unit and building of the four factions."), [That](bool) { That->Show(EScreen::Guide); }},
		{TEXT("Watch this battle"), TEXT("Four computers are fighting behind this menu. Look around freely."), [That](bool) {
			That->Camera()->bDrift = false;
			That->Show(EScreen::Play);
		}},
		{TEXT("Settings"), TEXT("Sound, picture and controls."), [That](bool) { That->Show(EScreen::Settings); }},
		{TEXT("Quit"), TEXT("Back to the desktop."), [](bool) { FPlatformMisc::RequestExit(false); }},
	};
	const int32 On = Menu(X + 6, 450, 60, 23, Entries);
	if (On >= 0)
	{
		Alpha = Ease(0xde5c + On, 1, 10);
		Box({X + 6, 900, 34, 2}, Salt);
		Write(Entries[On].Text, X + 6, 922, 12.5f, FLinearColor(0.60f, 0.68f, 0.67f));
		Alpha = 1;
	}
	// What's going on back there.
	Alpha = Entry(9);
	const double Right = Room.X - 60;
	Write(BrineText::Seabeds[static_cast<int32>(Mode->Match->Setup.Seabed)][0], Right, Room.Y - 78, 13, Bright, 1, EFace::Title, 80);
	Write(TEXT("Live battle"), Right, Room.Y - 102, 9.5f, Salt, 1, EFace::Label, 100);
	for (int32 i = 0; i < brine::kPlayers; ++i) Emblem(Sim()->players[i].faction, Right - 14 - (3 - i) * 38, Room.Y - 46, 28, Sim()->players[i].alive ? Side(Sim()->players[i].faction) : Dim);
	Alpha = 1;
	Layer = Base;
}

/** One side of the match being set up. */
void SBrineHud::PaintSeat(const FArea& Whole, int32 Seat) const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	FBrineLink& Link = *Mode->Link;
	const bool bShared = Link.State() == FBrineLink::EState::Lobby;
	const bool bMayChange = !bShared || Link.Hosting();
	const FBrineSetup& Now = bShared ? Link.Setup : Next;
	const auto Alter = [That, bShared](TFunction<void(FBrineSetup&)> Do) {
		FBrineSetup Wanted = bShared ? That->Mode->Link->Setup : That->Next;
		Do(Wanted);
		if (bShared) That->Mode->Link->Change(Wanted);
		else That->Next = Wanted;
	};
	const bool bMine = Now.Me == Seat;
	const bool bPerson = bMine || Now.Skill[Seat] == FBrineSetup::Person;
	const bool bEmpty = !bPerson && Now.Skill[Seat] == FBrineSetup::Empty;
	const brine::Faction Faction = Now.Factions[Seat];
	const brine::FactionDef& Def = brine::factionDef(Faction);
	const FLinearColor Accent = bEmpty ? Dim : Side(Faction);

	const float In = Entry(1 + Seat);
	const float Before = Alpha;
	Alpha *= In;
	const FArea A{Whole.X, Whole.Y + 26 * (1 - In), Whole.W, Whole.H};
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, bMine ? Accent : Soft);
	++Layer;
	const double High = A.H * 0.56;
	// The painting fades to its new side when the faction changes.
	Scene({A.X + 1.5, A.Y + 1.5, A.W - 3, High}, Faction, MiddleOf(Faction), bEmpty ? 0.35f : Ease(0x5cea + Seat * 8 + static_cast<uint32>(Faction), 1, 7), bEmpty ? 0 : 1, FVector4f(21, 0, 0, 0), 0.5f, 0, 0.3f);
	++Layer;
	if (bMine) Plate(A, ESkin::ButtonOn, Accent, 0.55f, FVector4f(22, 0, 22, 0));
	++Layer;
	Symbol(bEmpty ? TEXT("Lock") : bPerson ? TEXT("Person") : TEXT("Computer"), A.X + 40, A.Y + 28, 20, bMine ? FLinearColor::White : Bright);
	FString Who = bMine ? FString(TEXT("You")) : FString::Printf(TEXT("Computer %d"), Seat + (Now.Me > Seat));
	if (bShared && bPerson && !bMine) Who = Link.Names[Seat];
	if (bEmpty) Who = TEXT("No one");
	Outline = 1;
	WriteIn(Who, A.X + 58, A.Y + 28, A.W - 80, 12, Bright, 0, bShared && bPerson && !bMine ? EFace::Strong : EFace::Title, 60);
	Outline = 0;
	Badge(Faction, A.X + 58, A.Y + High - 8, 88, bEmpty ? 0.25f : 1);
	WriteIn(BrineText::Name(Def.name), A.X + 108, A.Y + High - 6, A.W - 126, 16, bEmpty ? Dim * 1.6f : Bright, 0, EFace::Title, 50);
	Paragraph(BrineText::Name(Def.blurb), A.X + 24, A.Y + High + 42, A.W - 46, 10.5f, bEmpty ? Dim : FLinearColor(0.52f, 0.60f, 0.595f));

	const double Row = A.Low() - 118;
	const double Wide = (A.W - 48 - 18) / kSides;
	for (int32 F = 0; F < kSides; ++F)
	{
		const brine::Faction Other = static_cast<brine::Faction>(F);
		const FArea B{A.X + 24 + F * (Wide + 6), Row, Wide, 46};
		TFunction<void(bool)> Pick;
		if (bShared && bMine && !Link.Hosting()) Pick = [That, Other](bool) { That->Mode->Link->Choose(Other); };
		else if (!bEmpty && bMayChange && (bMine || !bPerson)) Pick = [Alter, Seat, Other](bool) { Alter([Seat, Other](FBrineSetup& S) { S.Factions[Seat] = Other; }); };
		const bool bLive = static_cast<bool>(Pick);
		const bool bOn = !bEmpty && Faction == Other;
		FTip Tip;
		Tip.Title = BrineText::Name(brine::factionDef(Other).name);
		Tip.Text = BrineText::Name(brine::factionDef(Other).blurb);
		const int32 Under = Layer;
		const bool bHot = Hit(B, MoveTemp(Pick), Tip) && bLive;
		const float Hot = Ease(KeyOf(B, 1), bHot ? 1 : 0, 18);
		Plate(B, ESkin::Slot, bLive ? Soft : Dim);
		++Layer;
		if (bOn) Plate(B, ESkin::SlotOn, Side(Other));
		Plate(B, ESkin::SlotHot, Side(Other), Hot);
		++Layer;
		Emblem(Other, B.Mid().X, B.Mid().Y, 34 + 3 * Hot, bOn ? FLinearColor::White : bEmpty ? Dim : FMath::Lerp(Side(Other) * 0.75f, FLinearColor::White, Hot * 0.6f).CopyWithNewOpacity(1));
		Layer = Under;
	}
	const FArea Skill{A.X + 24, A.Low() - 60, A.W - 48, 34};
	if (bPerson) Write(bMine ? TEXT("You lead this side") : TEXT("Has joined"), Skill.X + 2, Skill.Mid().Y, 11, bMine ? Accent : Soft, 0, EFace::Label, 40);
	else
	{
		static const TCHAR* const Skills[] = {TEXT("Easy"), TEXT("Normal"), TEXT("Hard"), TEXT("Empty")};
		static const int32 Values[] = {0, 1, 2, FBrineSetup::Empty};
		int32 On = 3;
		for (int32 i = 0; i < 3; ++i)
			if (Now.Skill[Seat] == Values[i]) On = i;
		Choice(Skill, Skills, On, bMayChange ? TFunction<void(int32)>([Alter, Seat](int32 i) { Alter([Seat, i](FBrineSetup& S) { S.Skill[Seat] = Values[i]; }); }) : nullptr);
	}
	Alpha = Before;
	Layer = Base;
}

void SBrineHud::PaintSetup() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	FBrineLink& Link = *Mode->Link;
	const bool bShared = Link.State() == FBrineLink::EState::Lobby;
	const bool bMayChange = !bShared || Link.Hosting();
	const FBrineSetup& Now = bShared ? Link.Setup : Next;
	Backdrop();
	const double Wide = FMath::Min(1560.0, Room.X - 72);
	const double Left = Room.X / 2 - Wide / 2;
	FString Line = TEXT("Up to four sides, all against all. Each has its own units, buildings and three upgrade paths.");
	if (bShared && Link.Hosting()) Line = FString::Printf(TEXT("Others join with your computer's address, on port %d. Seats without a person go to the computer."), FBrineLink::Port);
	else if (bShared) Line = TEXT("Choose your faction. The host starts the match.");
	Heading(bShared ? TEXT("Waiting for players") : TEXT("New match"), Trouble.IsEmpty() ? Line : Trouble, {Left, 74, Wide, 0});
	const double Each = (Wide - 3 * 18) / 4;
	for (int32 Seat = 0; Seat < brine::kPlayers; ++Seat) PaintSeat({Left + Seat * (Each + 18), 150, Each, 520}, Seat);

	// Where to fight.
	const int32 Panel = Layer;
	Alpha = Entry(5);
	Write(TEXT("Seabed"), Left + 2, 712, 11, Salt, 0, EFace::Label, 100);
	const double Side1 = 156;
	int32 Shown = static_cast<int32>(Now.Seabed);
	for (int32 i = 0; i < static_cast<int32>(brine::Seabed::Count); ++i)
	{
		Layer = Panel;
		const brine::Seabed Kind = static_cast<brine::Seabed>(i);
		const FArea T{Left + i * (Side1 + 14), 734, Side1, Side1};
		const bool bHot = Hit(T, bMayChange ? TFunction<void(bool)>([That, bShared, Kind](bool) {
			FBrineSetup Wanted = bShared ? That->Mode->Link->Setup : That->Next;
			Wanted.Seabed = Kind;
			if (bShared) That->Mode->Link->Change(Wanted);
			else That->Next = Wanted;
		}) : nullptr);
		if (bHot) Shown = i;
		const bool bOn = Now.Seabed == Kind;
		const float Hot = Ease(KeyOf(T, 1), bHot ? 1 : 0, 18);
		Shadow(T, 16, 0.6f);
		++Layer;
		Picture(T, Seabed(Kind), FLinearColor::White * (bOn ? 1.0f : 0.78f + 0.18f * Hot));
		++Layer;
		const FVector4f Cuts(0, 0, 14, 0);
		Plate(T, bOn ? ESkin::SlotOn : ESkin::SlotHot, bOn ? Salt : Soft, bOn ? 1 : 0.35f + 0.65f * Hot, Cuts);
	}
	Layer = Panel;
	const double X = Left + 5 * (Side1 + 14) + 20;
	const double End = Left + Wide;
	WriteIn(BrineText::Seabeds[Shown][0], X, 752, End - X, 18, Bright, 0, EFace::Title, 60);
	Paragraph(BrineText::Seabeds[Shown][1], X, 776, End - X, 12, FLinearColor(0.52f, 0.60f, 0.595f));
	Alpha = Entry(6);
	int32 Rivals = 0;
	for (int32 Seat = 0; Seat < brine::kPlayers; ++Seat) Rivals += Seat != Now.Me && Now.Skill[Seat] != FBrineSetup::Empty;
	Push({Left, 960, 190, 56}, bShared ? TEXT("Leave") : TEXT("Back"), [That](bool) { That->Back(); });
	const FArea Go{End - 380, 950, 380, 72};
	if (!bMayChange) Push(Go, TEXT("The host starts"), nullptr);
	else if (Rivals == 0) Push(Go, TEXT("Add an opponent"), nullptr);
	else Push(Go, TEXT("Start the match"), [That, bShared](bool) {
		if (bShared)
		{
			That->Mode->Link->Start();
			return;
		}
		That->Next.Seed = FMath::Rand();
		That->Curtain(&That->Next, 3.2f, [That] {
			That->Mode->NewMatch(That->Next);
			That->Show(EScreen::Play);
		});
	}, EPush::Primary);
	Alpha = 1;
	Layer = Base;
}

void SBrineHud::Field(const FArea& A, const TCHAR* Label, FString* Value) const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Write(Label, A.X + 2, A.Y - 16, 10, Soft, 0, EFace::Label, 50);
	const bool bHot = Hit(A, [That, Value](bool) { That->Typing = Value; });
	const bool bOn = Typing == Value;
	Plate(A, ESkin::Field, Soft);
	++Layer;
	Plate(A, ESkin::FieldOn, Salt, Ease(KeyOf(A, 1), bOn ? 1.0f : bHot ? 0.45f : 0.0f, 18));
	const double Wide = Write(*Value, A.X + 18, A.Mid().Y, 15, Bright);
	if (bOn && FMath::Fmod(Clock, 1.0) < 0.55) Box({A.X + 21 + Wide, A.Y + 13, 2, A.H - 26}, Salt);
	Layer = Base;
}

void SBrineHud::PaintOnline() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Backdrop();
	const FArea A{Room.X / 2 - 460, Room.Y / 2 - 200, 920, 376};
	Heading(TEXT("Play with others"), Trouble.IsEmpty() ? TEXT("One of you hosts. The rest join with that computer's address.") : *Trouble, {A.X, A.Y - 96, A.W, 0});
	Alpha = Entry(1);
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, Soft);
	++Layer;
	const bool bJoining = Mode->Link->State() == FBrineLink::EState::Joining;
	Field({A.X + 44, A.Y + 72, 400, 54}, TEXT("Your name"), &That->MyName);
	Field({A.X + 476, A.Y + 72, 400, 54}, TEXT("The host's address"), &That->Address);
	Push({A.X + 44, A.Y + 158, 400, 66}, TEXT("Host a game"), [That](bool) {
		That->Trouble.Empty();
		if (That->Mode->Link->Host(That->MyName, That->Next)) That->Show(EScreen::Setup);
	}, EPush::Primary, TEXT("Flag"));
	Push({A.X + 476, A.Y + 158, 400, 66}, bJoining ? TEXT("Connecting") : TEXT("Join"), bJoining ? nullptr : TFunction<void(bool)>([That](bool) {
		That->Trouble.Empty();
		That->Mode->Link->Join(That->Address, That->MyName);
	}), EPush::Plain, TEXT("Online"));
	Box({A.X + 44, A.Y + 258, A.W - 88, 1}, Dim);
	Paragraph(TEXT("On the same home network, the address is the one that Windows shows under network settings, such as 192.168.1.20. Over the internet, the host's router has to pass TCP port 47620 on to their computer. Windows may ask the host to let the game through its firewall."), A.X + 44, A.Y + 280, A.W - 88, 11.5f, FLinearColor(0.52f, 0.60f, 0.595f));
	Layer -= 2;
	Push({A.X, A.Low() + 30, 190, 56}, TEXT("Back"), [That](bool) { That->Back(); });
	Alpha = 1;
	Layer = Base;
}

void SBrineHud::PaintLoad() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Backdrop();
	const FArea A{Room.X / 2 - 460, Room.Y / 2 - 300, 920, 600};
	Heading(TEXT("Saved matches"), Saves.IsEmpty() ? TEXT("Nothing saved yet. Press Escape during a match to save it.") : TEXT("A long match takes a few seconds to load."), {A.X, A.Y - 96, A.W, 0});
	Alpha = Entry(1);
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, Soft);
	++Layer;
	const int32 Panel = Layer;
	if (Saves.IsEmpty())
	{
		Symbol(TEXT("Save"), A.Mid().X, A.Mid().Y - 20, 90, Dim);
		Write(TEXT("No saved matches"), A.Mid().X, A.Mid().Y + 56, 13, Soft, 0.5f, EFace::Title, 60);
	}
	for (int32 i = 0; i < FMath::Min(8, Saves.Num()); ++i)
	{
		Layer = Panel;
		const BrineSave::FEntry& Save = Saves[i];
		Alpha = Entry(2 + i);
		const FArea Row{A.X + 28, A.Y + 28 + i * 69.0, A.W - 56, 62};
		const bool bHot = Hit(Row, Save.bPlayable ? TFunction<void(bool)>([That, File = Save.File](bool) {
			That->Curtain(nullptr, 1.0f, [That, File] { That->Mode->Resume(File); });
		}) : nullptr) && Save.bPlayable;
		const float Hot = Ease(KeyOf(Row, 1), bHot ? 1 : 0, 18);
		Plate(Row, ESkin::Button, Save.bPlayable ? Soft : Dim, Save.bPlayable ? 1 : 0.5f);
		++Layer;
		Plate(Row, ESkin::ButtonHot, Salt, Hot);
		++Layer;
		Symbol(Save.bPlayable ? TEXT("Play") : TEXT("Lock"), Row.X + 36, Row.Mid().Y, 26, Save.bPlayable ? FMath::Lerp(Soft, Salt, Hot) : Dim);
		WriteIn(Save.Title, Row.X + 66, Row.Mid().Y, Row.W - 300, 14, Save.bPlayable ? Bright : Dim * 1.6f, 0, EFace::Strong);
		Write(Save.bPlayable ? Save.When.ToString(TEXT("%Y-%m-%d %H:%M")) : FString(TEXT("From another version")), Row.Right() - 22, Row.Mid().Y, 11.5f, Soft, 1);
	}
	Alpha = Entry(1);
	Layer = Panel;
	Push({A.X, A.Low() + 30, 190, 56}, TEXT("Back"), [That](bool) { That->Back(); });
	Alpha = 1;
	Layer = Base;
}

void SBrineHud::PaintPause() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Backdrop();
	const double X = FMath::Max(72.0, Room.X * 0.062);
	const bool bShared = Mode->Match->Online();
	Heading(bShared ? TEXT("The match goes on") : TEXT("Paused"), FString::Printf(TEXT("%s, %s in"), BrineText::Seabeds[static_cast<int32>(Mode->Match->Setup.Seabed)][0], *ClockText(Sim()->tick)), {X, 150, 700, 0});
	// What can't be undone is asked twice.
	const auto Sure = [That](int32 Which, TFunction<void()> Do) {
		return TFunction<void(bool)>([That, Which, Do](bool) {
			if (That->Asked == Which) Do();
			else That->Asked = Which;
		});
	};
	const auto Ask = [this](int32 Which, const TCHAR* Label) { return Asked == Which ? TEXT("Are you sure?") : Label; };
	TArray<FEntry> Entries;
	Entries.Add({TEXT("Carry on"), TEXT(""), [That](bool) { That->Show(EScreen::Play); }});
	Entries.Add({TEXT("Save the match"), TEXT("It will be in the list under Load a match."), [That](bool) {
		const bool bDone = BrineSave::Write(*That->Mode->Match, FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S")));
		That->Show(EScreen::Play);
		That->Say(bDone ? TEXT("The match is saved") : TEXT("The match couldn't be saved"), bDone ? Good : Bad, bDone ? TEXT("Finished") : TEXT("Denied"));
	}});
	Entries.Add({TEXT("Settings"), TEXT("Sound, picture and controls."), [That](bool) { That->Show(EScreen::Settings); }});
	Entries.Add({TEXT("Field guide"), TEXT("Every unit and building of the four factions."), [That](bool) { That->Show(EScreen::Guide); }});
	if (Me() >= 0 && Self().alive)
		Entries.Add({Ask(1, TEXT("Resign")), TEXT("Gives up the match. The others play on."), Sure(1, [That] {
			brine::Command Command;
			Command.kind = brine::CommandKind::Resign;
			That->Mode->Match->Send(Command);
			That->Show(EScreen::Play);
		})});
	Entries.Add({Ask(2, TEXT("Main menu")), TEXT("Leaves this match. Save it first if you want it back."), Sure(2, [That] { That->Curtain(nullptr, 0.8f, [That] { That->Mode->ShowTitle(); }); })});
	Entries.Add({Ask(3, TEXT("Quit the game")), TEXT("Leaves this match. Save it first if you want it back."), Sure(3, [] { FPlatformMisc::RequestExit(false); })});
	const int32 On = Menu(X + 6, 290, 60, 23, Entries);
	if (Entries.IsValidIndex(On)) Write(Entries[On].Text, X + 6, 290 + Entries.Num() * 60 + 26, 12.5f, FLinearColor(0.60f, 0.68f, 0.67f));

	struct FHelp
	{
		TArray<const TCHAR*> Caps;
		const TCHAR* Text;
	};
	static const FHelp Help[] = {
		{{TEXT("Left click"), TEXT("Drag")}, TEXT("Select")},
		{{TEXT("Double click")}, TEXT("Select all of that kind in view")},
		{{TEXT("Right click")}, TEXT("Move, attack, harvest, board")},
		{{TEXT("A"), TEXT("S")}, TEXT("Attack-move, stop")},
		{{TEXT("Ctrl"), TEXT("1 to 9")}, TEXT("Keep a group. The number brings it back")},
		{{TEXT("Arrows"), TEXT("Screen edge")}, TEXT("Move the view")},
		{{TEXT("Middle drag"), TEXT("Wheel")}, TEXT("Drag the view, zoom")},
		{{TEXT("H"), TEXT("Space")}, TEXT("Go home, go to the last alarm")},
		{{TEXT("F1 to F4")}, TEXT("Build pages")},
		{{TEXT("Q W E R T"), TEXT("Z X C V B")}, TEXT("Build what's on the page")},
		{{TEXT("K"), TEXT("L")}, TEXT("Repair or sell a building")},
		{{TEXT("P"), TEXT("F")}, TEXT("Upgrade path, signature power")},
		{{TEXT("+"), TEXT("-")}, TEXT("Game speed")},
	};
	Alpha = Entry(3);
	const double Wide = FMath::Min(700.0, Room.X - X - 620);
	const FArea A{Room.X - Wide - 72, 150, Wide, 90 + UE_ARRAY_COUNT(Help) * 48.0};
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, Soft);
	++Layer;
	Write(TEXT("Controls"), A.X + 34, A.Y + 40, 15, Bright, 0, EFace::Title, 80);
	double Y = A.Y + 90;
	for (const FHelp& Row : Help)
	{
		double Kx = A.X + 34;
		for (const TCHAR* Cap : Row.Caps)
		{
			Kx += KeyCap(Cap, Kx, Y) + 6;
		}
		WriteIn(Row.Text, A.X + 262, Y, A.W - 286, 11.5f, FLinearColor(0.60f, 0.68f, 0.67f));
		Y += 48;
	}
	Alpha = 1;
	Layer = Base;
}

void SBrineHud::PaintSettings() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Backdrop();
	const FArea A{Room.X / 2 - 460, Room.Y / 2 - 200, 920, 392};
	Heading(TEXT("Settings"), TEXT("Changes take effect at once."), {A.X, A.Y - 96, A.W, 0});
	Alpha = Entry(1);
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, Soft);
	++Layer;
	const double X = A.X + 44;
	const double Wide = A.W - 88;
	double Y = A.Y + 34;
	if (UBrineSound* Sound = Mode->Sound)
	{
		Slider(TEXT("Music"), {X, Y, Wide, 44}, Sound->MusicVolume, [Sound](float Value) {
			Sound->MusicVolume = Value;
			Sound->KeepVolumes();
		});
		Slider(TEXT("Effects"), {X, Y + 64, Wide, 44}, Sound->EffectVolume, [Sound](float Value) {
			Sound->EffectVolume = Value;
			Sound->KeepVolumes();
		});
	}
	Slider(TEXT("View speed"), {X, Y + 128, Wide, 44}, (GetBrineScroll() - 0.4f) / 1.6f, [](float Value) { SetBrineScroll(0.4f + Value * 1.6f); });
	Box({X, Y + 194, Wide, 1}, Dim);
	Y += 218;
	static const TCHAR* const Levels[] = {TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Best")};
	Write(TEXT("Picture"), X, Y + 22, 12, Bright, 0, EFace::Label, 40);
	Choice({X + 210, Y, Wide - 210, 44}, Levels, GetBrinePicture(), [](int32 i) { SetBrinePicture(i); });
	if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
	{
		const TSharedPtr<SWindow> Window = GEngine->GameViewport->GetWindow();
		const bool bFull = Window && Window->GetWindowMode() != EWindowMode::Windowed;
		static const TCHAR* const Windows[] = {TEXT("Full screen"), TEXT("In a window")};
		Write(TEXT("Window"), X, Y + 86, 12, Bright, 0, EFace::Label, 40);
		Choice({X + 210, Y + 64, Wide - 210, 44}, Windows, bFull ? 0 : 1, [Settings, bFull](int32 i) {
			if ((i == 0) == bFull) return;
			Settings->SetFullscreenMode(bFull ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
			// GetDesktopResolution remembers a size from before the game told Windows it can handle a scaled screen.
			FDisplayMetrics Now;
			FDisplayMetrics::RebuildDisplayMetrics(Now);
			const FIntPoint Whole(Now.PrimaryDisplayWidth, Now.PrimaryDisplayHeight);
			Settings->SetScreenResolution(bFull ? FIntPoint(Whole * 3 / 4) : Whole);
			Settings->ApplySettings(false);
		});
	}
	Layer -= 2;
	Push({A.X, A.Low() + 30, 190, 56}, TEXT("Back"), [That](bool) { That->Back(); });
	Alpha = 1;
	Layer = Base;
}

/** Every unit and building, with what it's good at. */
void SBrineHud::PaintGuide() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	Backdrop();
	const double Wide = FMath::Min(1560.0, Room.X - 72);
	const double Left = Room.X / 2 - Wide / 2;
	const brine::Faction Of = static_cast<brine::Faction>(GuideSide);
	const brine::FactionDef& Def = brine::factionDef(Of);
	const FLinearColor Accent = Side(Of);
	Heading(TEXT("Field guide"), BrineText::Name(Def.blurb), {Left, 74, Wide - 520, 0});
	const int32 Panel = Layer;
	for (int32 F = 0; F < kSides; ++F)
	{
		Layer = Panel;
		const brine::Faction Other = static_cast<brine::Faction>(F);
		const FArea T{Left + Wide - (kSides - F) * 124.0 + 6, 46, 118, 62};
		const bool bHot = Hit(T, [That, F](bool) {
			That->GuideSide = F;
			That->GuideItem = 0;
		});
		const float Hot = Ease(KeyOf(T, 1), bHot ? 1 : 0, 18);
		Plate(T, ESkin::Slot, Soft);
		++Layer;
		if (F == GuideSide) Plate(T, ESkin::SlotOn, Side(Other));
		Plate(T, ESkin::SlotHot, Side(Other), Hot);
		++Layer;
		Emblem(Other, T.Mid().X, T.Y + 24, 34, F == GuideSide ? FLinearColor::White : Side(Other));
		Write(BrineText::Short(Other), T.Mid().X, T.Low() - 11, 8.5f, F == GuideSide ? Bright : Soft, 0.5f, EFace::Label, 40);
	}
	// The list: nine units, then ten buildings.
	TArray<const brine::UnitDef*> Units;
	for (const brine::UnitDef& U : brine::allUnits())
		if (U.faction == Of) Units.Add(&U);
	const int32 Count = Units.Num() + static_cast<int32>(brine::Role::Count);
	const double Cell = FMath::Min(124.0, (Wide * 0.52 - 4 * 10) / 5);
	const auto Entry1 = [&](int32 i, double X, double Y, const char* Name) {
		Layer = Panel;
		const FArea C{X, Y, Cell, Cell};
		const bool bOn = GuideItem == i;
		const bool bHot = Hit(C, [That, i](bool) { That->GuideItem = i; });
		const float Hot = Ease(KeyOf(C, 1), bHot ? 1 : 0, 18);
		Alpha = Entry(1 + i / 5);
		Plate(C, ESkin::Slot, Soft);
		++Layer;
		Picture({C.X + 12 - 3 * Hot, C.Y + 2 - 3 * Hot, C.W - 24 + 6 * Hot, C.H - 24 + 6 * Hot}, IconOf(Name));
		++Layer;
		Plate(C, bOn ? ESkin::SlotOn : ESkin::SlotHot, Accent, bOn ? 1 : Hot);
		Outline = 1;
		WriteIn(BrineText::Name(Name), C.Mid().X, C.Low() - 12, C.W - 10, 8.5f, bOn ? Bright : FLinearColor(0.55f, 0.63f, 0.62f), 0.5f, EFace::Label, 10);
		Outline = 0;
	};
	double Y = 168;
	Write(TEXT("Units"), Left + 2, Y, 11, Accent, 0, EFace::Label, 100);
	Y += 20;
	for (int32 i = 0; i < Units.Num(); ++i) Entry1(i, Left + (i % 5) * (Cell + 10), Y + (i / 5) * (Cell + 10), Units[i]->name);
	Y += FMath::DivideAndRoundUp(Units.Num(), 5) * (Cell + 10) + 26;
	Layer = Panel;
	Alpha = 1;
	Write(TEXT("Buildings"), Left + 2, Y, 11, Accent, 0, EFace::Label, 100);
	Y += 20;
	for (int32 i = 0; i < static_cast<int32>(brine::Role::Count); ++i) Entry1(Units.Num() + i, Left + (i % 5) * (Cell + 10), Y + (i / 5) * (Cell + 10), Def.structures[i]);
	Layer = Panel;
	Alpha = 1;

	const double X = Left + 5 * (Cell + 10) + 26;
	const FArea A{X, 150, Left + Wide - X, 780};
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, Accent);
	++Layer;
	const int32 Pick = FMath::Clamp(GuideItem, 0, Count - 1);
	const float In = Ease(0x901de + GuideSide * 32 + Pick, 1, 9);
	const double Size = FMath::Min(400.0, A.W - 120);
	Emblem(Of, A.Mid().X, A.Y + Size / 2 + 20, Size * 0.95, Accent.CopyWithNewOpacity(0.07f));
	++Layer;
	const bool bUnit = Pick < Units.Num();
	const brine::Role Role = static_cast<brine::Role>(FMath::Max(0, Pick - Units.Num()));
	const char* Name = bUnit ? Units[Pick]->name : Def.structures[static_cast<int32>(Role)];
	Alpha = In;
	Picture({A.Mid().X - Size / 2 + 24 * (1 - In), A.Y + 14, Size, Size}, IconOf(Name));
	++Layer;
	double Ty = A.Y + Size + 34;
	WriteIn(BrineText::Name(Name), A.X + 36, Ty, A.W - 220, 25, Bright, 0, EFace::Title, 70);
	const int32 Cost = bUnit ? Units[Pick]->cost : brine::structureDef(Role).cost * Def.structureCost / 100;
	if (Role != brine::Role::Headquarters || bUnit)
	{
		const double Took = Write(FText::AsNumber(Cost).ToString(), A.Right() - 36, Ty, 17, Bright, 1, EFace::Title);
		Symbol(TEXT("Crystal"), A.Right() - 52 - Took, Ty, 22, Salt);
	}
	Ty += 30;
	Ty += Paragraph(bUnit ? BrineText::Unit(*Units[Pick]) : BrineText::Building(Role), A.X + 36, Ty, A.W - 72, 12.5f, FLinearColor(0.60f, 0.68f, 0.67f)) + 24;
	const auto Stat = [&](const TCHAR* Mark, const TCHAR* Label, const FString& Value, double Part) {
		Symbol(Mark, A.X + 46, Ty + 8, 20, Accent);
		Write(Label, A.X + 66, Ty + 8, 11, Soft, 0, EFace::Label, 30);
		Gauge({A.X + 190, Ty + 3, A.W - 330, 11}, Part * In, Accent, 9);
		Write(Value, A.Right() - 36, Ty + 8, 12, Bright, 1, EFace::Label, 20);
		Ty += 34;
	};
	const brine::Weapon& Weapon = bUnit ? Units[Pick]->weapon : brine::structureDef(Role).weapon;
	int32 MostHealth = 1;
	int32 MostDamage = 1;
	double MostSpeed = 1;
	for (const brine::UnitDef& U : brine::allUnits())
	{
		MostHealth = FMath::Max(MostHealth, U.health);
		MostDamage = FMath::Max(MostDamage, U.weapon.damage);
		MostSpeed = FMath::Max(MostSpeed, U.speed.toDouble());
	}
	const int32 Health = bUnit ? Units[Pick]->health : brine::structureDef(Role).health * Def.structureHealth / 100;
	// The strongest dwarf the rest, so the bars grow with the square root.
	Stat(TEXT("Armour"), TEXT("Health"), FText::AsNumber(Health).ToString(), FMath::Sqrt(FMath::Min(1.0, static_cast<double>(Health) / MostHealth)));
	if (Weapon.damage > 0)
	{
		Stat(TEXT("Damage"), TEXT("Damage"), FString::FromInt(Weapon.damage), FMath::Sqrt(FMath::Min(1.0, static_cast<double>(Weapon.damage) / MostDamage)));
		Stat(TEXT("Reach"), TEXT("Range"), FString::Printf(TEXT("%.1f"), Weapon.range.toDouble()), FMath::Min(1.0, Weapon.range.toDouble() / 16));
	}
	if (bUnit) Stat(TEXT("Speed"), TEXT("Speed"), FString::Printf(TEXT("%.1f"), Units[Pick]->speed.toDouble()), Units[Pick]->speed.toDouble() / MostSpeed);
	else if (Def.usesCharge && brine::structureDef(Role).charge != 0) Stat(TEXT("Bolt"), TEXT("Charge"), FString::Printf(TEXT("%+d"), brine::structureDef(Role).charge), FMath::Min(1.0, FMath::Abs(brine::structureDef(Role).charge) / 100.0));
	// What it is and where it comes from.
	static const TCHAR* const Kinds[] = {TEXT("Infantry"), TEXT("Vehicle"), TEXT("Aircraft")};
	static const TCHAR* const Hides[] = {TEXT("Unarmoured"), TEXT("Light armour"), TEXT("Plate armour"), TEXT("Airframe"), TEXT("Structure")};
	double Fy = A.Y + 38;
	const auto Fact = [&](const FString& Text, const FLinearColor& Colour) {
		Write(Text, A.X + 38, Fy, 10.5f, Colour, 0, EFace::Label, 30);
		Fy += 24;
	};
	if (bUnit)
	{
		const brine::UnitDef& Unit = *Units[Pick];
		static constexpr brine::Role Makers[] = {brine::Role::Barracks, brine::Role::Factory, brine::Role::Airfield};
		Fact(Kinds[static_cast<int32>(Unit.kind)], Accent);
		Fact(Hides[static_cast<int32>(Unit.armour)], Soft);
		Fact(BrineText::Name(Def.structures[static_cast<int32>(Makers[static_cast<int32>(Unit.kind)])]), Soft);
		if (Unit.tier > 1) Fact(FString::Printf(TEXT("Needs %s"), *BrineText::A(BrineText::Name(Def.structures[static_cast<int32>(Unit.tier > 2 ? brine::Role::Citadel : brine::Role::Station)]))), Warn);
	}
	else
	{
		const brine::StructureDef& Building = brine::structureDef(Role);
		Fact(TEXT("Building"), Accent);
		if (Building.needs != Role) Fact(FString::Printf(TEXT("Needs %s"), *BrineText::A(BrineText::Name(Def.structures[static_cast<int32>(Building.needs)]))), Warn);
	}
	// How well its weapon does against each kind of armour.
	if (Weapon.damage > 0)
	{
		static const TCHAR* const Foes[] = {TEXT("Infantry"), TEXT("Light"), TEXT("Plate"), TEXT("Aircraft"), TEXT("Buildings")};
		const double Fly = A.Low() - 92;
		Box({A.X + 36, Fly - 18, A.W - 72, 1}, Dim);
		Write(TEXT("Weapon against"), A.X + 38, Fly + 6, 10, Accent, 0, EFace::Label, 40);
		const double Gap = 14;
		const double Each = (A.W - 72 - Gap * 4) / 5;
		for (int32 i = 0; i < 5; ++i)
		{
			const bool bHits = i == 3 ? Weapon.air : Weapon.ground;
			const int32 Percent = bHits ? brine::versus(Weapon.warhead, static_cast<brine::Armour>(i)) : 0;
			const double Fx = A.X + 36 + i * (Each + Gap);
			Write(Foes[i], Fx, Fly + 32, 9.5f, Soft, 0, EFace::Label, 20);
			Write(bHits ? FString::Printf(TEXT("%d%%"), Percent) : FString(TEXT("No")), Fx + Each, Fly + 32, 10, bHits ? Bright : Soft, 1, EFace::Label, 10);
			Gauge({Fx, Fly + 46, Each, 8}, FMath::Min(1.0, Percent / 140.0) * In, Percent >= 95 ? Good : Percent >= 60 ? Gold : Warn, 0);
		}
	}
	Alpha = 1;
	Layer = Panel;
	Push({Left, 960, 190, 56}, TEXT("Back"), [That](bool) { That->Back(); });
	Layer = Base;
}

/** What each army was worth as the match went on. */
void SBrineHud::PaintGraph(const FArea& A) const
{
	const int32 Base = Layer;
	const TArray<ABrineMatch::FWorth>& Worth = Mode->Match->Worth;
	Write(TEXT("Army value"), A.X, A.Y + 8, 11, Salt, 0, EFace::Label, 60);
	const FArea Plot{A.X + 58, A.Y + 38, A.W - 58 - 128, A.H - 38 - 34};
	if (Worth.Num() < 3)
	{
		Write(TEXT("The match was too short to chart"), Plot.Mid().X, Plot.Mid().Y, 11, Soft, 0.5f);
		return;
	}
	int32 Most = 1;
	for (const ABrineMatch::FWorth& Now : Worth)
		for (const int32 Value : Now.Of) Most = FMath::Max(Most, Value);
	// Round figures up the side, three or four of them.
	int32 Step = 500;
	while (Most / Step > 3) Step *= Step % 1000 == 500 ? 2 : Most / (Step * 2) > 3 ? 5 : 2;
	const int32 Top = FMath::DivideAndRoundUp(Most, Step) * Step;
	const auto Place = [&](int32 i, int32 Value) { return FVector2f(Plot.X + Plot.W * i / (Worth.Num() - 1), Plot.Low() - Plot.H * Value / Top); };
	for (int32 Value = 0; Value <= Top; Value += Step)
	{
		const double Y = Place(0, Value).Y;
		Box({Plot.X, Y - 0.5, Plot.W, 1}, FLinearColor(0.5f, 0.6f, 0.6f, Value == 0 ? 0.35f : 0.13f));
		Write(FText::AsNumber(Value).ToString(), Plot.X - 10, Y, 9, Soft, 1);
	}
	const int32 Last = (Worth.Num() - 1) * 5;
	const int32 Minutes = FMath::Max(1, FMath::CeilToInt32(Last / 60.0 / 5));
	for (int32 Minute = 0; Minute * 60 <= Last; Minute += Minutes) Write(FString::Printf(TEXT("%d min"), Minute), Plot.X + Plot.W * Minute * 60 / Last, Plot.Low() + 17, 9, Soft, Minute == 0 ? 0 : 0.5f);
	++Layer;
	const float Shown = Ease(0x66a9, 1, 2.2f);
	const int32 Upto = FMath::Max(2, FMath::CeilToInt32(Worth.Num() * Shown));
	const int32 Thin = FMath::DivideAndRoundUp(Worth.Num(), 120);
	struct FLabel
	{
		int32 Seat;
		double Y;
	};
	TArray<FLabel> Labels;
	for (int32 Seat = 0; Seat < brine::kPlayers; ++Seat)
	{
		if (!Sim()->players[Seat].alive && Mode->Match->FinalTicks()[Seat] == 0) continue;
		TArray<FVector2f> Points;
		for (int32 i = 0; i < Upto; i += Thin) Points.Add(Place(i, Worth[i].Of[Seat]));
		Points.Add(Place(Upto - 1, Worth[Upto - 1].Of[Seat]));
		Lines(Points, TeamColour(Seat), 2);
		Labels.Add({Seat, Points.Last().Y});
	}
	// Names at the ends of the lines, pushed apart where they would touch.
	Labels.Sort([](const FLabel& L, const FLabel& R) { return L.Y < R.Y; });
	for (int32 i = 1; i < Labels.Num(); ++i) Labels[i].Y = FMath::Max(Labels[i].Y, Labels[i - 1].Y + 25);
	for (int32 i = Labels.Num() - 1; i >= 0; --i) Labels[i].Y = FMath::Min(Labels[i].Y, Plot.Low() - (Labels.Num() - 1 - i) * 25);
	const double End = Plot.X + Plot.W * (Upto - 1) / (Worth.Num() - 1);
	for (const FLabel& Label : Labels)
	{
		Emblem(Sim()->players[Label.Seat].faction, End + 22, Label.Y, 22, TeamColour(Label.Seat));
		Write(BrineText::Short(Sim()->players[Label.Seat].faction), End + 38, Label.Y, 9.5f, Bright, 0, EFace::Label, 20);
	}
	if (Plot.Has(Mouse) && Shown > 0.98f)
	{
		const int32 i = FMath::Clamp(FMath::RoundToInt32((Mouse.X - Plot.X) / Plot.W * (Worth.Num() - 1)), 0, Worth.Num() - 1);
		const double X = Place(i, 0).X;
		Box({X - 0.5, Plot.Y, 1, Plot.H}, Bright.CopyWithNewOpacity(0.5f));
		Layer += 2;
		const FArea Card{X + (X > Plot.Mid().X ? -178 : 14), Plot.Y + 4, 164, 32 + Labels.Num() * 23.0};
		Plate(Card, ESkin::Tip, Salt);
		++Layer;
		Write(FString::Printf(TEXT("%d:%02d"), i * 5 / 60, i * 5 % 60), Card.X + 14, Card.Y + 17, 10, Soft, 0, EFace::Label, 20);
		double Y = Card.Y + 40;
		for (const FLabel& Label : Labels)
		{
			Emblem(Sim()->players[Label.Seat].faction, Card.X + 22, Y, 18, TeamColour(Label.Seat));
			Write(BrineText::Short(Sim()->players[Label.Seat].faction), Card.X + 36, Y, 9, Soft, 0, EFace::Label, 20);
			Write(FText::AsNumber(Worth[i].Of[Label.Seat]).ToString(), Card.Right() - 14, Y, 10, Bright, 1, EFace::Label);
			Y += 23;
		}
	}
	Layer = Base;
}

void SBrineHud::PaintOver() const
{
	SBrineHud* That = const_cast<SBrineHud*>(this);
	const int32 Base = Layer;
	const int32 Winner = Sim()->winner();
	const bool bWatched = Me() < 0;
	const bool bWon = !bWatched && Winner == Me();
	if (!bOverHeard)
	{
		That->bOverHeard = true;
		Noise(bWatched || bWon ? TEXT("Victory") : TEXT("Defeat"));
	}
	Backdrop();
	const brine::Faction Shown = Sim()->players[bWatched ? FMath::Max(0, Winner) : Me()].faction;
	const FLinearColor Accent = bWatched || bWon ? Side(Shown) : Bad;
	const float In = Entry(1);
	Alpha = In;
	Scene({0, 0, Room.X, 560}, Shown, 0.5, 0.62f, bWatched || bWon ? 1.0f : 0.15f, FVector4f(0, 0, 0, 0), 0.9f);
	++Layer;
	const double Mid = Room.X / 2;
	Beam({Mid - 720, 168, 1440, 128}, Accent, 0.92f, true, 0.7f, 0.03f);
	++Layer;
	Badge(Shown, Mid, 118, 150);
	++Layer;
	const FString Title = bWatched ? BrineText::Name(brine::factionDef(Shown).name) : FString(bWon ? TEXT("Victory") : TEXT("Defeat"));
	WriteIn(Title, Mid, 226, 1100, 54, Bright, 0.5f, EFace::Title, static_cast<int32>(220 + 260 * (1 - In)));
	Write(bWatched ? TEXT("Holds the seabed") : bWon ? TEXT("The flats are yours") : TEXT("The tide has taken your base"), Mid, 276, 13, FMath::Lerp(Accent, FLinearColor::White, 0.4f), 0.5f, EFace::Label, 80);

	const double Wide = FMath::Min(1500.0, Room.X - 72);
	const FArea A{Mid - Wide / 2, 344, Wide, 540};
	Alpha = Entry(4);
	Shadow(A);
	++Layer;
	Plate(A, ESkin::Sheet, Soft);
	++Layer;
	const int32 Panel = Layer;
	const double Half = A.W * 0.55;
	static const TCHAR* const Heads[] = {TEXT("Halcite mined"), TEXT("Destroyed"), TEXT("Path"), TEXT("Lasted")};
	const double Columns[] = {A.X + Half * 0.33, A.X + Half * 0.52, A.X + Half * 0.68, A.X + Half - 16};
	for (int32 i = 0; i < 4; ++i) Write(Heads[i], Columns[i], A.Y + 38, 9.5f, Soft, i == 3 ? 1.0f : 0.0f, EFace::Label, 30);
	int32 MostMined = 1;
	int32 MostHit = 1;
	for (const brine::Player& P : Sim()->players)
	{
		MostMined = FMath::Max(MostMined, P.mined);
		MostHit = FMath::Max(MostHit, P.destroyed);
	}
	double Y = A.Y + 62;
	int32 Row = 0;
	for (int32 i = 0; i < brine::kPlayers; ++i)
	{
		const brine::Player& P = Sim()->players[i];
		const int32 Fell = Mode->Match->FinalTicks()[i];
		if (!P.alive && Fell == 0) continue; // An empty seat.
		Layer = Panel;
		const float Grow = Entry(6 + Row++ * 2);
		const FArea R{A.X + 20, Y, Half - 20, 100};
		Plate(R, ESkin::Slot, i == Me() ? Side(P.faction) : Dim, i == Me() ? 1 : 0.7f);
		++Layer;
		Box({R.X, R.Y, 4, R.H}, Side(P.faction));
		Badge(P.faction, R.X + 46, R.Mid().Y, 66, P.alive ? 1 : 0.4f);
		WriteIn(BrineText::Short(P.faction), R.X + 88, R.Y + 38, Columns[0] - R.X - 100, 13, P.alive ? Bright : Soft, 0, EFace::Title, 40);
		WriteIn(SeatName(i), R.X + 88, R.Y + 64, Columns[0] - R.X - 100, 10, Soft);
		const double Bar = Half * 0.145;
		Write(FText::AsNumber(FMath::RoundToInt32(P.mined * Grow)).ToString(), Columns[0], R.Y + 38, 13, Bright, 0, EFace::Label, 10);
		Gauge({Columns[0], R.Y + 58, Bar, 8}, Grow * P.mined / static_cast<double>(MostMined), Salt, 0);
		Write(FText::AsNumber(FMath::RoundToInt32(P.destroyed * Grow)).ToString(), Columns[1], R.Y + 38, 13, Bright, 0, EFace::Label, 10);
		Gauge({Columns[1], R.Y + 58, Bar * 0.9, 8}, Grow * P.destroyed / static_cast<double>(MostHit), Warn, 0);
		WriteIn(P.path >= 0 ? BrineText::Name(brine::allPaths()[P.path].name) : FString(TEXT("None")), Columns[2], R.Y + 38, Half * 0.17, 11.5f, Bright, 0, EFace::Label, 10);
		if (P.path >= 0) Write(FString::Printf(TEXT("%d of 3 steps"), P.steps), Columns[2], R.Y + 64, 9.5f, Soft);
		Write(P.alive ? FString(TEXT("Survived")) : ClockText(Fell), Columns[3], R.Y + 38, 11.5f, P.alive ? Good : Bright, 1, EFace::Label, 10);
		Y += 112;
	}
	Layer = Panel;
	PaintGraph({A.X + Half + 40, A.Y + 30, A.W - Half - 60, A.H - 60});
	Write(ClockText(Sim()->tick), A.Right() - 28, A.Y + 38, 13, Bright, 1, EFace::Title, 20);

	Alpha = Entry(7);
	Push({A.X, 930, 240, 60}, TEXT("Main menu"), [That](bool) { That->Curtain(nullptr, 0.8f, [That] { That->Mode->ShowTitle(); }); });
	if (Winner < 0) Push({A.X + 260, 930, 240, 60}, TEXT("Keep watching"), [That](bool) {
		That->bWatching = true;
		That->Show(EScreen::Play);
	});
	if (Me() >= 0 && !Mode->Match->Online()) Push({A.Right() - 340, 926, 340, 68}, TEXT("Play again"), [That](bool) {
		FBrineSetup Again = That->Mode->Match->Setup;
		Again.Seed = FMath::Rand();
		Again.Past.Reset();
		Again.ResumeTick = 0;
		for (int32 i = 0; i < brine::kPlayers; ++i)
			if (i != Again.Me && Again.Skill[i] == FBrineSetup::Person) Again.Skill[i] = 1;
		That->Next = Again;
		That->Curtain(&That->Next, 3.2f, [That] {
			That->Mode->NewMatch(That->Next);
			That->Show(EScreen::Play);
		});
	}, EPush::Primary);
	Alpha = 1;
	Layer = Base;
}

/** Covers everything while something slow happens. */
void SBrineHud::PaintCurtain() const
{
	static const TCHAR* const Hints[] = {
		TEXT("The gauge at the top shows the tide to come. The white line is how high the water will stand."),
		TEXT("New crystal lies bare every time the water leaves. Get your harvesters there first."),
		TEXT("Hold Ctrl and press a number to keep a group. Press the number twice to go to it."),
		TEXT("Attack-move with A, and your army fights everything it meets on the way."),
		TEXT("Buildings on low ground stop working while they're under water."),
		TEXT("Pick an upgrade path early. Its last step brings your signature power."),
		TEXT("Wrecks are worth something. Kharsa salvage trucks turn them into credits."),
		TEXT("Boreal walkers and Meridian hovercraft cross the flood. Tracks and boots don't."),
		TEXT("Right-click a card to take the last one off the queue."),
		TEXT("Units that have destroyed enough earn chevrons, and get better at it."),
	};
	const float Age = static_cast<float>(Clock - CurtainAt);
	Alpha = CurtainIs == ECurtain::Falling ? FMath::Clamp(Age / 0.35f, 0.0f, 1.0f) : CurtainIs == ECurtain::Rising ? 1 - FMath::SmoothStep(0.0f, 0.85f, Age) : 1;
	const FArea Whole{0, 0, Room.X, Room.Y};
	Block(Whole);
	if (CurtainIs == ECurtain::Rising) Buttons.Pop();
	const float Whole1 = Alpha;
	Box(Whole, FLinearColor(0.0015f, 0.005f, 0.007f));
	++Layer;
	const auto Working = [&](const FArea& A) {
		Box(A, Dim.CopyWithNewOpacity(0.5f));
		++Layer;
		const double At = FMath::Frac(Clock * 0.45);
		Beam({A.X + (A.W - 260) * At, A.Y - 1, 260, A.H + 2}, Salt, 1, true, 0, 1);
		--Layer;
	};
	if (CurtainSide == brine::Faction::Count)
	{
		Picture({Room.X / 2 - 400, Room.Y / 2 - 130, 800, 200}, Art(kLogo));
		Working({Room.X / 2 - 230, Room.Y / 2 + 110, 460, 3});
		Alpha = 1;
		return;
	}
	const FLinearColor Accent = Side(CurtainSide);
	// The painting creeps closer while it's up.
	const double Near = 1 + 0.018 * FMath::Min(6.0, Clock - CurtainFrom);
	Scene({Room.X / 2 * (1 - Near), Room.Y * 0.62 * (1 - Near), Room.X * Near, Room.Y * Near}, CurtainSide, 0.5, 1, 1, FVector4f(0, 0, 0, 0), 0.3f, 0, 0.01f);
	Layer += 2;
	Shade(TEXT("Curtain"), kDark, 1);
	++Layer;
	const float In = FMath::InterpEaseOut(0.0f, 1.0f, FMath::Clamp(static_cast<float>((Clock - CurtainFrom - 0.25) / 0.7), 0.0f, 1.0f), 3.0f);
	Alpha = Whole1 * In;
	const double X = 90 - 40 * (1 - In);
	const double Low = Room.Y - 250;
	Badge(CurtainSide, X + 80, Low + 24, 170);
	Write(BrineText::Name(brine::factionDef(CurtainSide).name), X + 186, Low, 46, Bright, 0, EFace::Title, 120);
	Write(BrineText::Name(brine::factionDef(CurtainSide).blurb), X + 190, Low + 52, 14, FMath::Lerp(Accent, FLinearColor::White, 0.45f));
	const FArea Chart{Room.X - 90 - 190, Room.Y - 330, 190, 190};
	Picture(Chart, Seabed(CurtainBed));
	++Layer;
	Plate(Chart, ESkin::SlotHot, Accent, 0.9f, FVector4f(0, 0, 14, 0));
	Write(BrineText::Seabeds[static_cast<int32>(CurtainBed)][0], Chart.Right(), Chart.Y - 26, 15, Bright, 1, EFace::Title, 70);
	Box({90, Room.Y - 112, Room.X - 180, 1}, Bright.CopyWithNewOpacity(0.16f));
	Write(Hints[CurtainHint % UE_ARRAY_COUNT(Hints)], 92, Room.Y - 80, 13, FLinearColor(0.62f, 0.70f, 0.69f));
	Alpha = Whole1;
	Working({0, Room.Y - 5, Room.X, 5});
	Alpha = 1;
}
