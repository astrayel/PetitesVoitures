#pragma once

#include "GameFramework/GameModeBase.h"
#include "PVMenuMode.generated.h"

class ACameraActor;
class APVCar;

/** Accueil : la voiture du joueur sur l'établi du garage, derrière les menus. */
UCLASS()
class APVMenuMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APVMenuMode();
	static void Open(const UObject* World);

	virtual void StartPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void RestartPlayer(AController* NewPlayer) override;

	/** Remplace la voiture exposée par celle des réglages. */
	void ShowCar();

private:
	UPROPERTY() TObjectPtr<APVCar> Car;
	UPROPERTY() TObjectPtr<ACameraActor> Camera;
};
