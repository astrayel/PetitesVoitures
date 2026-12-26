#pragma once

#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Race/PVItems.h"
#include "Vehicle/PVLoadout.h"
#include "PVRace.generated.h"

UENUM()
enum class EPVPhase : uint8 { Grid, Racing, Finished };

UENUM()
enum class EPVMode : uint8
{
	Race,
	Elimination,
	Items,
	Surprise,
	TimeTrial,
	Derby,
	Flag,
	Count
};

/** Modes joués dans une arène ouverte, sans suivre la piste. */
inline bool IsArenaMode(EPVMode Mode) { return Mode == EPVMode::Derby || Mode == EPVMode::Flag; }

/** Course en cours, vue par tous. Les instants sont en temps serveur (GetServerWorldTimeSeconds). */
UCLASS()
class APVRace : public AGameStateBase
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Serveur : conduite de toutes les voitures, indice dans FPVHandling::All. */
	void SetHandling(int32 Index);
	const FPVHandling& GetHandling() const { return FPVHandling::All()[FMath::Min<int32>(Handling, FPVHandling::All().Num() - 1)]; }
	int32 GetHandlingIndex() const { return Handling; }

	bool IsRunning() const { return Phase != EPVPhase::Finished && StartTime > 0. && GetServerWorldTimeSeconds() >= StartTime; }

	/** Les pilotes sortent un à un. */
	bool IsKnockout() const { return Mode == EPVMode::Elimination || Mode == EPVMode::Derby; }
	/** Secondes depuis le départ ; 0 avant. */
	double GetElapsed() const { return StartTime > 0. ? FMath::Max(0., GetServerWorldTimeSeconds() - StartTime) : 0.; }

	/** Local : la scène rejoue un film. */
	bool bReplay = false;
	UPROPERTY(Replicated) EPVMode Mode = EPVMode::Race;
	UPROPERTY(Replicated) EPVPhase Phase = EPVPhase::Grid;
	/** Instant du départ ; 0 tant qu'il n'est pas fixé. */
	UPROPERTY(Replicated) double StartTime = 0.;
	/** Tours à parcourir, ou points à marquer pour le drapeau. */
	UPROPERTY(Replicated) uint8 Laps = 3;
	/** Prochaine élimination ou fin de partie, en secondes depuis le départ ; 0 : aucune. */
	UPROPERTY(Replicated) float Deadline = 0.f;
	UPROPERTY(Replicated) uint8 RedScore = 0;
	UPROPERTY(Replicated) uint8 BlueScore = 0;

private:
	UFUNCTION() void RefreshCars();

	UPROPERTY(ReplicatedUsing = RefreshCars) uint8 Handling = 0;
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

	/** Éliminé : ne conduit plus. */
	UPROPERTY(Replicated) bool bOut = false;
	UPROPERTY(Replicated) EPVItem Item = EPVItem::None;
	/** Destruction : état de la voiture, %. */
	UPROPERTY(Replicated) float Health = 100.f;
	/** Voitures détruites ou drapeaux rapportés. */
	UPROPERTY(Replicated) uint8 Points = 0;
	/** Drapeau : 0 rouge, 1 bleu. */
	UPROPERTY(Replicated) uint8 Team = 0;

	/** Serveur : choix reçu à la connexion. */
	FPVLoadout Loadout;

private:
	double LapStart = 0.;
};
