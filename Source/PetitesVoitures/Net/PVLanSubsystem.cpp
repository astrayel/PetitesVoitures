#include "Net/PVLanSubsystem.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "OnlineSessionSettings.h"
#include "OnlineSubsystem.h"
#include "OnlineSubsystemUtils.h"
#include "PetitesVoitures.h"

namespace
{
	constexpr int32 MaxPlayers = 8;
	const FName ServerNameKey(TEXT("PVNAME"));

	UPVLanSubsystem* GetLan(const UWorld* World)
	{
		const UGameInstance* Game = World ? World->GetGameInstance() : nullptr;
		return Game ? Game->GetSubsystem<UPVLanSubsystem>() : nullptr;
	}

	FAutoConsoleCommandWithWorld FindCommand(TEXT("pv.Lan.Find"), TEXT("Cherche les parties du LAN."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World) { if (UPVLanSubsystem* Lan = GetLan(World)) { Lan->Find(); } }));

	FAutoConsoleCommandWithWorldAndArgs JoinCommand(TEXT("pv.Lan.Join"), TEXT("Rejoint la partie n° <index> de la dernière recherche."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (UPVLanSubsystem* Lan = GetLan(World)) { Lan->Join(Args.IsEmpty() ? 0 : FCString::Atoi(*Args[0])); }
		}));
}

void UPVLanSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	WorldHandle = FWorldDelegates::OnWorldBeginPlay.AddUObject(this, &UPVLanSubsystem::Advertise);
}

void UPVLanSubsystem::Deinitialize()
{
	FWorldDelegates::OnWorldBeginPlay.Remove(WorldHandle);
	if (const IOnlineSessionPtr Sessions = GetSessions())
	{
		Sessions->ClearOnFindSessionsCompleteDelegate_Handle(FoundHandle);
		Sessions->ClearOnJoinSessionCompleteDelegate_Handle(JoinedHandle);
		Sessions->DestroySession(NAME_GameSession);
	}
	Super::Deinitialize();
}

IOnlineSessionPtr UPVLanSubsystem::GetSessions() const
{
	return Online::GetSessionInterface(GetWorld());
}

void UPVLanSubsystem::Advertise(UWorld* World)
{
	const IOnlineSessionPtr Sessions = GetSessions();
	const ENetMode Mode = World ? World->GetNetMode() : NM_Standalone;
	if (!Sessions || World != GetWorld() || (Mode != NM_DedicatedServer && Mode != NM_ListenServer) || Sessions->GetNamedSession(NAME_GameSession))
	{
		return;
	}
	FOnlineSessionSettings Settings;
	Settings.bIsLANMatch = true;
	Settings.bIsDedicated = Mode == NM_DedicatedServer;
	Settings.bShouldAdvertise = true;
	Settings.bAllowJoinInProgress = true;
	Settings.NumPublicConnections = MaxPlayers;
	Settings.Set(ServerNameKey, FString(FPlatformProcess::ComputerName()), EOnlineDataAdvertisementType::ViaOnlineService);
	const bool bCreated = Sessions->CreateSession(0, NAME_GameSession, Settings);
	UE_LOG(LogPV, Display, TEXT("PVLAN annonce=%d"), bCreated);
}

void UPVLanSubsystem::Find()
{
	const IOnlineSessionPtr Sessions = GetSessions();
	if (!Sessions)
	{
		return;
	}
	Search = MakeShared<FOnlineSessionSearch>();
	Search->bIsLanQuery = true;
	Search->MaxSearchResults = 32;
	Sessions->ClearOnFindSessionsCompleteDelegate_Handle(FoundHandle);
	FoundHandle = Sessions->AddOnFindSessionsCompleteDelegate_Handle(FOnFindSessionsCompleteDelegate::CreateUObject(this, &UPVLanSubsystem::OnFound));
	Sessions->FindSessions(0, Search.ToSharedRef());
}

const TArray<FOnlineSessionSearchResult>& UPVLanSubsystem::GetResults() const
{
	static const TArray<FOnlineSessionSearchResult> Empty;
	return Search ? Search->SearchResults : Empty;
}

void UPVLanSubsystem::OnFound(bool bSuccess)
{
	const TArray<FOnlineSessionSearchResult>& Results = GetResults();
	UE_LOG(LogPV, Display, TEXT("PVLAN trouvées=%d succès=%d"), Results.Num(), bSuccess);
	for (int32 i = 0; i < Results.Num(); ++i)
	{
		FString Name;
		Results[i].Session.SessionSettings.Get(ServerNameKey, Name);
		UE_LOG(LogPV, Display, TEXT("PVLAN #%d %s places=%d/%d"), i, *Name, Results[i].Session.NumOpenPublicConnections, MaxPlayers);
	}
}

bool UPVLanSubsystem::Join(int32 Index)
{
	const IOnlineSessionPtr Sessions = GetSessions();
	if (!Sessions || !GetResults().IsValidIndex(Index))
	{
		return false;
	}
	Sessions->ClearOnJoinSessionCompleteDelegate_Handle(JoinedHandle);
	JoinedHandle = Sessions->AddOnJoinSessionCompleteDelegate_Handle(FOnJoinSessionCompleteDelegate::CreateUObject(this, &UPVLanSubsystem::OnJoined));
	return Sessions->JoinSession(0, NAME_GameSession, GetResults()[Index]);
}

void UPVLanSubsystem::OnJoined(FName SessionName, EOnJoinSessionCompleteResult::Type Result)
{
	FString Address;
	APlayerController* Player = GetGameInstance()->GetFirstLocalPlayerController();
	if (Result == EOnJoinSessionCompleteResult::Success && Player && GetSessions()->GetResolvedConnectString(SessionName, Address))
	{
		Player->ClientTravel(Address, TRAVEL_Absolute);
	}
	else
	{
		UE_LOG(LogPV, Warning, TEXT("PVLAN connexion impossible (%d)"), int32(Result));
	}
}
