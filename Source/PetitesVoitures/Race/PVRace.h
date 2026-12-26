#pragma once

#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Vehicle/PVLoadout.h"
#include "PVRace.generated.h"

UENUM()
enum class EPVPhase : uint8 { Grid, Racing, Finished };

UENUM()
enum class EPVMode : uint8
{
	Race UMETA(DisplayName = "Course"),
	Count UMETA(Hidden)
};

/** Course en cours, vue par tous. Les instants sont en temps serveur (GetServerWorldTimeSeconds). */
UCLASS()
class APVRace : public AGameStateBase
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	bool IsRunning() const { return Phase != EPVPhase::Finished && StartTime > 0. && GetServerWorldTimeSeconds() >= StartTime; }

	UPROPERTY(Replicated) EPVPhase Phase = EPVPhase::Grid;
	/** Instant du départ ; 0 tant qu'il n'est pas fixé. */
	UPROPERTY(Replicated) double StartTime = 0.;
	UPROPERTY(Replicated) uint8 Laps = 3;
};

/** Résultats d'un pilote, humain ou bot. */
UCLASS()
class APVRacer : public APlayerState
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Serveur : franchissement de ligne, meilleur tour, arrivée. */
	void CompleteLaps(int32 Laps, const APVRace& Race);

	/** Tours terminés ; -1 avant de passer la ligne de départ. */
	UPROPERTY(Replicated) int8 Lap = -1;
	UPROPERTY(Replicated) uint8 Rank = 0;
	UPROPERTY(Replicated) float BestLap = 0.f;
	UPROPERTY(Replicated) float LastLap = 0.f;
	/** Durée totale ; 0 tant que la course n'est pas terminée. */
	UPROPERTY(Replicated) float FinishTime = 0.f;
	/** Distance parcourue, cm : ordonne le classement. */
	UPROPERTY(Replicated) float Travelled = 0.f;

	/** Serveur : choix reçu à la connexion. */
	FPVLoadout Loadout;

private:
	double LapStart = 0.;
};
