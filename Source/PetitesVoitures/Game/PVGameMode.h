#pragma once

#include "GameFramework/GameModeBase.h"
#include "PVGameMode.generated.h"

class APVCar;
class APVCircuit;

/** Course sur un circuit. Options d'URL : Circuit=<id>, Bots=<n>, Laps=<n>. */
UCLASS()
class APVGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APVGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void RestartPlayer(AController* NewPlayer) override;
	virtual FString InitNewPlayer(APlayerController* Player, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal) override;
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& Transform) override;

private:
	void AddBots();
	void UpdateRanks();

	UPROPERTY() TObjectPtr<APVCircuit> Circuit;
	int32 NextGridSlot = 0;
	int32 Bots = 0;
};
