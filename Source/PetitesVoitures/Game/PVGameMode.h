#pragma once

#include "GameFramework/GameModeBase.h"
#include "PVGameMode.generated.h"

UCLASS()
class APVGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APVGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;
	virtual void RestartPlayer(AController* NewPlayer) override;

private:
	int32 NextGridSlot = 0;
};
