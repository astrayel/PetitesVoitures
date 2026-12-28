#pragma once

#include "Interfaces/OnlineSessionInterface.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PVLanSubsystem.generated.h"

/** Annonce et découverte des parties sur le LAN (broadcast UDP). La connexion par IP directe reste « open <ip> ». */
UCLASS()
class UPVLanSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;

	/** Serveur : annonce la partie. Client autonome lancé avec -PVLanJoin : cherche une partie et la rejoint. */
	void AdvertiseOrFind();
	/** -PVBroadcast : spectateur sans pilote dont l'image est diffusée à une adresse web (Scripts/broadcast.ps1). */
	static bool IsBroadcast();
	/** -PVServer : l'exécutable du jeu, sans image ni joueur local, enchaîne les courses pour le LAN (Serveur.cmd du paquet). */
	static bool IsServer();
	/** Done est appelé à la fin de la recherche, réussie ou non. */
	void Find(TFunction<void()> Done = nullptr);
	bool Join(int32 Index);

	const TArray<FOnlineSessionSearchResult>& GetResults() const;
	/** Nom du serveur et places libres d'un résultat. */
	FText Describe(int32 Index) const;

private:
	IOnlineSessionPtr GetSessions() const;
	void OnFound(bool bSuccess);
	void OnJoined(FName SessionName, EOnJoinSessionCompleteResult::Type Result);

	TSharedPtr<FOnlineSessionSearch> Search;
	TFunction<void()> OnSearchDone;
	FDelegateHandle FoundHandle;
	FDelegateHandle JoinedHandle;
};
