#pragma once

#include "CoreMinimal.h"
#include "View/BrineMatch.h"

class FSocket;

/**
 * Connects up to four computers for one match.
 *
 * Every computer runs the whole simulation, so only orders travel. The host puts everybody's orders in
 * one sequence and sends it out twenty times a second, tick by tick; the others play exactly that.
 * When somebody drops out, the host says from which tick a computer player takes their seat.
 */
class FBrineLink
{
public:
	enum class EState : uint8 { Off, Joining, Lobby, Playing };
	static constexpr int32 Port = 47620;

	~FBrineLink() { Close(); }

	/** Local only is for testing on one machine: nothing outside it can connect. */
	bool Host(const FString& Name, const FBrineSetup& Setup, bool bLocalOnly = false);
	bool Join(const FString& Address, const FString& Name);
	void Close();
	/** Call every frame. */
	void Tick();

	/** The host's choices, for everybody to see. Seats that people hold stay theirs. */
	void Change(const FBrineSetup& Wanted);
	void Choose(brine::Faction Faction);
	void Start();
	/** Ready to begin, with Setup.Me set. True once. */
	bool TakeStart(FBrineSetup& Out);

	/** Gives a match its orders from here on. */
	void Drive(ABrineMatch& Match);

	EState State() const { return Is; }
	bool Hosting() const { return Listener != nullptr; }
	bool Active() const { return Is != EState::Off; }

	FBrineSetup Setup;
	FString Names[brine::kPlayers]; // Empty for a seat without a person.
	/** What went wrong or who left, for the interface to show and then empty. */
	FString News;
	/** The match fell out of step with the host's. That is a bug, so tests look for it. */
	bool bOutOfStep = false;
	/** How many times a guest's match was compared with this one and found the same. */
	int32 Agreed = 0;

private:
	enum class EMessage : uint8 { Hello, Welcome, Lobby, Faction, Start, Order, Turn, Check, Goodbye };
	struct FPeer
	{
		FSocket* Socket = nullptr;
		int32 Seat = INDEX_NONE; // On the host: which seat they have, once they've said hello.
		TArray<uint8> In;
		TArray<uint8> Out;
		double Since = 0;
		bool bOpen = false;
		bool bGone = false;
	};
	struct FTurn
	{
		int32 Tick = 0;
		uint8 Left = 0; // Seats that a computer takes over, one bit each.
		std::vector<brine::Command> Orders;
	};

	void Send(FPeer& Peer, EMessage Kind, const TArray<uint8>& Body = {});
	void SendAll(EMessage Kind, const TArray<uint8>& Body = {});
	void Receive(FPeer& Peer, EMessage Kind, const TArray<uint8>& Body);
	void Pump(FPeer& Peer);
	void Lose(FPeer& Peer);
	void SendLobby();
	void End(const FString& Why);
	bool NextTurn(int32 Tick, uint64 Hash, std::vector<brine::Command>& Orders, uint8& Left);

	EState Is = EState::Off;
	FSocket* Listener = nullptr;
	TArray<TUniquePtr<FPeer>> Peers; // The host has one for each guest; a guest has only the host.
	FString MyName;
	bool bStarted = false;
	std::vector<brine::Command> Waiting;
	uint8 WaitingLeft = 0;
	TArray<FTurn> Turns;
	TMap<int32, uint64> Hashes;
};
