#include "Game/BrineLink.h"

#include "Common/TcpSocketBuilder.h"
#include "Game/BrineSave.h"
#include "IPAddress.h"
#include "Interfaces/IPv4/IPv4Address.h"
#include "Interfaces/IPv4/IPv4Endpoint.h"
#include "Serialization/BufferArchive.h"
#include "Serialization/MemoryReader.h"
#include "SocketSubsystem.h"
#include "Sockets.h"

namespace
{

constexpr uint32 kMagic = 0x42524E45;
constexpr int32 kLargest = 128 * 1024; // Bytes in one message. Anything longer isn't from this game.
constexpr int32 kCheckEvery = 100;     // Ticks between comparisons.
constexpr double kPatience = 8;        // Seconds to connect and say hello.

ISocketSubsystem* Net() { return ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM); }

FString Clean(const FString& Name)
{
	FString Out;
	for (const TCHAR C : Name)
		if (C >= 32 && C != 127 && Out.Len() < 20) Out += C;
	Out.TrimStartAndEndInline();
	return Out.IsEmpty() ? FString(TEXT("Player")) : Out;
}

void Drop(FSocket*& Socket)
{
	if (!Socket) return;
	Socket->Close();
	Net()->DestroySocket(Socket);
	Socket = nullptr;
}

} // namespace

bool FBrineLink::Host(const FString& Name, const FBrineSetup& NewSetup, bool bLocalOnly)
{
	Close();
	const FIPv4Endpoint At(bLocalOnly ? FIPv4Address::InternalLoopback : FIPv4Address::Any, Port);
	Listener = FTcpSocketBuilder(TEXT("Brinefall host")).AsNonBlocking().Listening(4).BoundToEndpoint(At).Build();
	UE_LOG(LogTemp, Display, TEXT("LogBrine link: %s"), Listener ? *FString::Printf(TEXT("hosting on port %d"), Listener->GetPortNo()) : *FString::Printf(TEXT("can't host, %s"), Net()->GetSocketError()));
	if (!Listener)
	{
		News = TEXT("Couldn't open the game to others. Is another copy already hosting?");
		return false;
	}
	Setup = NewSetup;
	Setup.Me = 0;
	Setup.Skill[0] = FBrineSetup::Person;
	MyName = Names[0] = Clean(Name);
	Is = EState::Lobby;
	return true;
}

bool FBrineLink::Join(const FString& Address, const FString& Name)
{
	Close();
	MyName = Clean(Name);
	const FAddressInfoResult Found = Net()->GetAddressInfo(*Address.TrimStartAndEnd(), nullptr, EAddressInfoFlags::Default, FNetworkProtocolTypes::IPv4, ESocketType::SOCKTYPE_Streaming);
	if (Found.ReturnCode != SE_NO_ERROR || Found.Results.IsEmpty())
	{
		News = TEXT("There's no computer at that address.");
		return false;
	}
	const TSharedRef<FInternetAddr> To = Found.Results[0].Address;
	To->SetPort(Port);
	FSocket* Socket = Net()->CreateSocket(NAME_Stream, TEXT("Brinefall guest"), To->GetProtocolType());
	if (!Socket) return false;
	Socket->SetNonBlocking(true);
	Socket->SetNoDelay(true);
	TUniquePtr<FPeer> Peer = MakeUnique<FPeer>();
	Peer->Socket = Socket;
	Peer->Since = FPlatformTime::Seconds();
	Socket->Connect(*To);
	FBufferArchive Body;
	uint32 Magic = kMagic;
	uint64 Rules = BrineSave::Rules();
	Body << Magic << Rules << MyName;
	Send(*Peer, EMessage::Hello, Body);
	Peers.Add(MoveTemp(Peer));
	Is = EState::Joining;
	return true;
}

void FBrineLink::Close()
{
	for (const TUniquePtr<FPeer>& Peer : Peers)
	{
		if (!Peer->bGone && Peer->Socket && Is != EState::Joining)
		{
			Send(*Peer, EMessage::Goodbye);
			int32 Sent = 0;
			Peer->Socket->Send(Peer->Out.GetData(), Peer->Out.Num(), Sent);
		}
		Drop(Peer->Socket);
	}
	Peers.Empty();
	Drop(Listener);
	Is = EState::Off;
	bStarted = bOutOfStep = false;
	Agreed = 0;
	Waiting.clear();
	WaitingLeft = 0;
	Turns.Empty();
	Hashes.Empty();
	for (FString& Name : Names) Name.Empty();
}

void FBrineLink::End(const FString& Why)
{
	Close();
	News = Why;
	UE_LOG(LogTemp, Display, TEXT("LogBrine link: closed. %s"), *Why);
}

// ---------------------------------------------------------------- carrying messages

void FBrineLink::Send(FPeer& Peer, EMessage Kind, const TArray<uint8>& Body)
{
	if (Peer.bGone) return;
	const uint32 Length = Body.Num() + 1;
	for (int32 i = 0; i < 4; ++i) Peer.Out.Add(static_cast<uint8>(Length >> i * 8));
	Peer.Out.Add(static_cast<uint8>(Kind));
	Peer.Out.Append(Body);
	// Somebody who has stopped listening for this long won't be back.
	if (Peer.Out.Num() > 4 * 1024 * 1024) Peer.bGone = true;
}

void FBrineLink::SendAll(EMessage Kind, const TArray<uint8>& Body)
{
	for (const TUniquePtr<FPeer>& Peer : Peers)
		if (Peer->Seat != INDEX_NONE) Send(*Peer, Kind, Body);
}

void FBrineLink::Pump(FPeer& Peer)
{
	// Unreal calls every socket connected for its first five seconds, so ask whether this one can carry anything yet.
	if (!Peer.bOpen) Peer.bOpen = Peer.Socket->Wait(ESocketWaitConditions::WaitForWrite, FTimespan::Zero());
	if (!Peer.bOpen)
	{
		Peer.bGone = Peer.Socket->GetConnectionState() == SCS_ConnectionError;
		if (Peer.bGone) UE_LOG(LogTemp, Display, TEXT("LogBrine link: couldn't connect"));
		return;
	}
	uint32 Ready = 0;
	uint8 Block[16384];
	// The amount for one frame is limited, so nobody can keep this busy for ever.
	for (int32 Round = 0; Round < 32 && !Peer.bGone; ++Round)
	{
		int32 Read = 0;
		if (!Peer.Socket->Recv(Block, sizeof(Block), Read))
		{
			UE_LOG(LogTemp, Display, TEXT("LogBrine link: the other side closed, %s"), Net()->GetSocketError());
			Peer.bGone = true;
			break;
		}
		if (Read <= 0) break;
		Peer.In.Append(Block, Read);
	}
	int32 From = 0;
	while (Peer.In.Num() - From >= 5)
	{
		const uint8* P = Peer.In.GetData() + From;
		const uint32 Length = P[0] | P[1] << 8 | P[2] << 16 | static_cast<uint32>(P[3]) << 24;
		if (Length < 1 || Length > kLargest)
		{
			Peer.bGone = true;
			break;
		}
		if (Peer.In.Num() - From < static_cast<int32>(Length) + 4) break;
		const TArray<uint8> Body(P + 5, Length - 1);
		const EMessage Kind = static_cast<EMessage>(P[4]);
		From += Length + 4;
		Receive(Peer, Kind, Body);
		if (Peer.bGone || Is == EState::Off) return;
	}
	Peer.In.RemoveAt(0, From);
	if (Peer.Out.Num() > 0)
	{
		int32 Sent = 0;
		if (Peer.Socket->Send(Peer.Out.GetData(), Peer.Out.Num(), Sent)) Peer.Out.RemoveAt(0, FMath::Max(0, Sent));
		else if (Net()->GetLastErrorCode() != SE_EWOULDBLOCK) Peer.bGone = true;
	}
}

void FBrineLink::Tick()
{
	if (Is == EState::Off) return;
	bool bCaller = false;
	while (Listener && Listener->HasPendingConnection(bCaller) && bCaller)
	{
		FSocket* Socket = Listener->Accept(TEXT("Brinefall guest"));
		if (!Socket) break;
		if (Is != EState::Lobby || Peers.Num() >= 6)
		{
			UE_LOG(LogTemp, Display, TEXT("LogBrine link: turned somebody away"));
			Drop(Socket);
			continue;
		}
		Socket->SetNonBlocking(true);
		Socket->SetNoDelay(true);
		TUniquePtr<FPeer> Peer = MakeUnique<FPeer>();
		Peer->Socket = Socket;
		Peer->Since = FPlatformTime::Seconds();
		Peers.Add(MoveTemp(Peer));
	}
	for (int32 i = 0; i < Peers.Num() && Is != EState::Off; ++i)
	{
		FPeer& Peer = *Peers[i];
		if (!Peer.bGone) Pump(Peer);
		if (Is == EState::Off) return;
		const bool bSilent = (Listener ? Peer.Seat == INDEX_NONE : Is == EState::Joining) && FPlatformTime::Seconds() - Peer.Since > kPatience;
		if (Peer.bGone || bSilent) Lose(Peer);
	}
	if (Is != EState::Off)
		Peers.RemoveAll([](const TUniquePtr<FPeer>& Peer) { return Peer->bGone && Peer->Socket == nullptr; });
}

void FBrineLink::Lose(FPeer& Peer)
{
	Peer.bGone = true;
	Drop(Peer.Socket);
	if (!Listener)
	{
		if (Is == EState::Playing)
		{
			// Without the host, computers play everybody else and the match goes on here.
			for (int32 i = 0; i < brine::kPlayers; ++i)
				if (i != Setup.Me && !Names[i].IsEmpty()) WaitingLeft |= 1 << i;
			News = TEXT("The host has left. Computers play on for the others.");
			UE_LOG(LogTemp, Display, TEXT("LogBrine link: the host is gone, with %d turns still to play"), Turns.Num());
			Is = EState::Off;
		}
		else End(Is == EState::Joining ? TEXT("Nobody answered. Check the address, and that the host's firewall lets the game through.") : TEXT("The host has closed the game."));
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("LogBrine link: seat %d is gone"), Peer.Seat);
	if (Peer.Seat == INDEX_NONE) return;
	News = Names[Peer.Seat] + (Is == EState::Playing ? TEXT(" has left. A computer takes over.") : TEXT(" has left."));
	Names[Peer.Seat].Empty();
	Setup.Skill[Peer.Seat] = 1;
	if (Is == EState::Playing) WaitingLeft |= 1 << Peer.Seat;
	else SendLobby();
}

// ---------------------------------------------------------------- what they say

void FBrineLink::SendLobby()
{
	FBufferArchive Body;
	BrineSave::Carry(Body, Setup);
	for (FString& Name : Names) Body << Name;
	SendAll(EMessage::Lobby, Body);
}

void FBrineLink::Receive(FPeer& Peer, EMessage Kind, const TArray<uint8>& Body)
{
	FMemoryReader Read(Body);
	Read.ArMaxSerializeSize = kLargest;
	if (Listener)
	{
		if (Kind == EMessage::Hello && Peer.Seat == INDEX_NONE)
		{
			uint32 Magic = 0;
			uint64 Rules = 0;
			FString Name;
			Read << Magic << Rules << Name;
			int32 Seat = INDEX_NONE;
			for (int32 i = 1; i < brine::kPlayers && Seat == INDEX_NONE; ++i)
				if (Names[i].IsEmpty()) Seat = i;
			FBufferArchive Answer;
			if (Read.IsError() || Magic != kMagic)
			{
				Peer.bGone = true;
				return;
			}
			if (Rules != BrineSave::Rules() || Seat == INDEX_NONE || Is != EState::Lobby)
			{
				FString Why = Rules != BrineSave::Rules() ? TEXT("The host has a different version of the game.") : TEXT("That game is full.");
				Answer << Why;
				Send(Peer, EMessage::Goodbye, Answer);
				int32 Sent = 0;
				Peer.Socket->Send(Peer.Out.GetData(), Peer.Out.Num(), Sent);
				Peer.bGone = true;
				return;
			}
			Peer.Seat = Seat;
			Names[Seat] = Clean(Name);
			Setup.Skill[Seat] = FBrineSetup::Person;
			Answer << Seat;
			Send(Peer, EMessage::Welcome, Answer);
			SendLobby();
			News = Names[Seat] + TEXT(" has joined.");
			UE_LOG(LogTemp, Display, TEXT("LogBrine link: somebody took seat %d"), Seat);
		}
		if (Peer.Seat == INDEX_NONE) return;
		if (Kind == EMessage::Faction && Is == EState::Lobby)
		{
			uint8 Faction = 0;
			Read << Faction;
			if (Read.IsError() || Faction >= static_cast<uint8>(brine::Faction::Count)) return;
			Setup.Factions[Peer.Seat] = static_cast<brine::Faction>(Faction);
			SendLobby();
		}
		if (Kind == EMessage::Order && Is == EState::Playing && Waiting.size() < 2000)
		{
			brine::Command Command;
			BrineSave::Carry(Read, Command);
			// Whatever they claim, they can only speak for their own seat.
			Command.player = static_cast<uint8>(Peer.Seat);
			if (!Read.IsError()) Waiting.push_back(MoveTemp(Command));
		}
		if (Kind == EMessage::Check)
		{
			int32 Tick = 0;
			uint64 Hash = 0;
			Read << Tick << Hash;
			const uint64* Mine = Hashes.Find(Tick);
			if (Mine && *Mine == Hash) ++Agreed;
			if (Mine && *Mine != Hash)
			{
				UE_LOG(LogTemp, Error, TEXT("LogBrine link: seat %d is out of step at tick %d"), Peer.Seat, Tick);
				bOutOfStep = true;
				Peer.bGone = true;
			}
		}
		if (Kind == EMessage::Goodbye) Peer.bGone = true;
		return;
	}
	switch (Kind)
	{
	case EMessage::Welcome:
		Read << Setup.Me;
		Setup.Me = FMath::Clamp(Setup.Me, 0, brine::kPlayers - 1);
		Is = EState::Lobby;
		break;
	case EMessage::Lobby:
	case EMessage::Start:
	{
		if (Is != EState::Lobby) break;
		const int32 Me = Setup.Me;
		BrineSave::Carry(Read, Setup);
		Setup.Me = Me;
		for (FString& Name : Names)
		{
			Read << Name;
			if (!Name.IsEmpty()) Name = Clean(Name);
		}
		if (Read.IsError())
		{
			Peer.bGone = true;
			break;
		}
		if (Kind == EMessage::Start)
		{
			Is = EState::Playing;
			bStarted = true;
		}
		break;
	}
	case EMessage::Turn:
	{
		FTurn Turn;
		int32 Count = 0;
		Read << Turn.Tick << Turn.Left << Count;
		for (int32 i = 0; i < Count && !Read.IsError(); ++i)
		{
			brine::Command Command;
			BrineSave::Carry(Read, Command);
			Turn.Orders.push_back(MoveTemp(Command));
		}
		if (Read.IsError()) Peer.bGone = true;
		else Turns.Add(MoveTemp(Turn));
		break;
	}
	case EMessage::Goodbye:
	{
		FString Why;
		if (Body.Num() > 0) Read << Why;
		if (Is == EState::Playing || Why.IsEmpty()) Peer.bGone = true;
		else End(Clean(Why).Len() > 0 ? Why.Left(120) : FString(TEXT("The host has closed the game.")));
		break;
	}
	default: break;
	}
}

// ---------------------------------------------------------------- the lobby

void FBrineLink::Change(const FBrineSetup& Wanted)
{
	if (!Listener || Is != EState::Lobby) return;
	for (int32 i = 0; i < brine::kPlayers; ++i)
	{
		if (i > 0 && !Names[i].IsEmpty()) continue;
		Setup.Factions[i] = Wanted.Factions[i];
		if (i > 0) Setup.Skill[i] = Wanted.Skill[i];
	}
	Setup.Seabed = Wanted.Seabed;
	SendLobby();
}

void FBrineLink::Choose(brine::Faction Faction)
{
	if (Is != EState::Lobby || Listener) return;
	FBufferArchive Body;
	uint8 Value = static_cast<uint8>(Faction);
	Body << Value;
	Send(*Peers[0], EMessage::Faction, Body);
}

void FBrineLink::Start()
{
	if (!Listener || Is != EState::Lobby) return;
	Setup.Seed = FMath::Rand();
	FBufferArchive Body;
	BrineSave::Carry(Body, Setup);
	for (FString& Name : Names) Body << Name;
	SendAll(EMessage::Start, Body);
	Is = EState::Playing;
	bStarted = true;
}

bool FBrineLink::TakeStart(FBrineSetup& Out)
{
	if (!std::exchange(bStarted, false)) return false;
	Out = Setup;
	return true;
}

// ---------------------------------------------------------------- playing

void FBrineLink::Drive(ABrineMatch& Match)
{
	// The match asks for each tick's orders here, and hands over what this player wants done.
	Match.Relay = [this](brine::Command Command) {
		if (Listener || Is != EState::Playing || Peers.IsEmpty())
		{
			Waiting.push_back(MoveTemp(Command));
			return;
		}
		FBufferArchive Body;
		BrineSave::Carry(Body, Command);
		Send(*Peers[0], EMessage::Order, Body);
	};
	Match.NextTurn = [this](int32 Tick, uint64 Hash, std::vector<brine::Command>& Orders, uint8& Left) { return NextTurn(Tick, Hash, Orders, Left); };
	Match.TurnsAhead = [this] { return Listener ? 0 : Turns.Num(); };
}

bool FBrineLink::NextTurn(int32 Tick, uint64 Hash, std::vector<brine::Command>& Orders, uint8& Left)
{
	const bool bGuest = !Listener && Is == EState::Playing;
	if (!bGuest && Turns.IsEmpty())
	{
		// The host decides, and so does a guest whose host has gone, once everything the host sent is played.
		Orders = std::exchange(Waiting, {});
		Left = std::exchange(WaitingLeft, 0);
		if (Listener)
		{
			if (Tick % kCheckEvery == 0)
			{
				Hashes.Add(Tick, Hash);
				Hashes.Remove(Tick - kCheckEvery * 60);
			}
			FBufferArchive Body;
			int32 Count = static_cast<int32>(Orders.size());
			Body << Tick << Left << Count;
			for (brine::Command& Command : Orders) BrineSave::Carry(Body, Command);
			SendAll(EMessage::Turn, Body);
		}
		return true;
	}
	if (Turns.IsEmpty() || Turns[0].Tick != Tick) return false;
	Orders = MoveTemp(Turns[0].Orders);
	Left = Turns[0].Left;
	Turns.RemoveAt(0);
	for (int32 i = 0; i < brine::kPlayers; ++i)
		if (Left & 1 << i)
		{
			News = Names[i] + TEXT(" has left. A computer takes over.");
			Names[i].Empty();
		}
	if (bGuest && Tick % kCheckEvery == 0)
	{
		FBufferArchive Body;
		Body << Tick << Hash;
		Send(*Peers[0], EMessage::Check, Body);
	}
	return true;
}
