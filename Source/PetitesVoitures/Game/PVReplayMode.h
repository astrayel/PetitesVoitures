#pragma once

#include "GameFramework/GameModeBase.h"
#include "PVReplayMode.generated.h"

/** Cinéma : ouvre le circuit d'un film et le rejoue, avec l'affichage de course. Option d'URL : Film=<fichier>. */
UCLASS()
class APVReplayMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APVReplayMode();
	static void Open(const UObject* World, const FString& File);

	virtual void StartPlay() override;
	virtual void RestartPlayer(AController* NewPlayer) override {}
};
