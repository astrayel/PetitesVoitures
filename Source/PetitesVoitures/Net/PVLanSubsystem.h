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
	void Find();
	bool Join(int32 Index);

	const TArray<FOnlineSessionSearchResult>& GetResults() const;

private:
	IOnlineSessionPtr GetSessions() const;
	void OnFound(bool bSuccess);
	void OnJoined(FName SessionName, EOnJoinSessionCompleteResult::Type Result);

	TSharedPtr<FOnlineSessionSearch> Search;
	FDelegateHandle FoundHandle;
	FDelegateHandle JoinedHandle;
};
