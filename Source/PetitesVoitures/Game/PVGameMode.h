#pragma once

#include "GameFramework/GameModeBase.h"
#include "PVGameMode.generated.h"

class APVCar;
class APVCircuit;
class UPVRules;

/** Partie sur un circuit ; les règles propres au mode sont dans UPVRules. Options d'URL : Circuit=<id>[,<id>...], Leg=<rang dans la liste>, Mode=<EPVMode>, Bots=<n>, Laps=<n>. */
UCLASS()
class APVGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APVGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void InitGameState() override;
	virtual void StartPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool PlayerCanRestart_Implementation(APlayerController* Player) override;
	virtual void RestartPlayer(AController* NewPlayer) override;
	virtual FString InitNewPlayer(APlayerController* Player, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal) override;
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& Transform) override;

	UPVRules& GetRules() const { return *Rules; }
	const APVCircuit& GetCircuit() const { return *Circuit; }
	/** Durée entre deux éliminations : à peu près un tour. */
	float GetCutPeriod() const;

private:
	void AddBots();
	/** Serveur : enchaîne les circuits de la liste, et revient à l'attente quand le dernier pilote est parti. */
	void KeepServing();
	/** Rouvre la partie `Step` circuits plus loin. */
	void Continue(int32 Step);
	void UpdateRanks();

	UPROPERTY() TObjectPtr<APVCircuit> Circuit;
	UPROPERTY() TObjectPtr<UPVRules> Rules;
	int32 NextGridSlot = 0;
	int32 Bots = 0;
	int32 Leg = 0;
	double FinishedAt = 0.;
	bool bLeaving = false;
};
