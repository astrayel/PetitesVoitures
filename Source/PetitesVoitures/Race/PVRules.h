#pragma once

#include "Race/PVRace.h"
#include "UObject/Object.h"
#include "PVRules.generated.h"

class APVCar;
class APVCircuit;
class APVFlag;
class APVGameMode;

/** Règles d'un mode de jeu, côté serveur seulement. La classe de base est la course classique. */
UCLASS()
class UPVRules : public UObject
{
	GENERATED_BODY()

public:
	static UPVRules* Create(APVGameMode& Mode, EPVMode Kind);

	virtual void Begin() {}
	/** Place de départ ; OutTotal est la progression initiale sur le circuit. */
	virtual FTransform GetSlot(int32 Slot, double& OutTotal) const;
	virtual void Enter(APVRacer& Racer, int32 Slot) {}
	/** À chaque image pendant la course, progression et tours déjà à jour. */
	virtual void Tick(float DeltaTime) {}
	virtual void Crash(APVCar& Car, APVCar* Other, const FVector& Impulse, const FVector& Point) {}
	/** Vrai si A est classé devant B. */
	virtual bool IsAhead(const APVRacer& A, const APVRacer& B) const;
	virtual bool IsOver() const;
	void UseItem(APVCar& Car);

protected:
	APVGameMode& GetMode() const;
	APVRace& GetRace() const;
	const APVCircuit& GetCircuit() const;
	TArray<APVRacer*> GetRacers(bool bActiveOnly) const;
	/** Sort un pilote de la course ; sa voiture reste en épave ou disparaît. */
	void Eliminate(APVRacer& Racer, bool bKeepWreck);
	void SpawnPickups(bool bSurprise);
	void DriveItems();
	/** Ordonne à un bot de rejoindre un point au lieu de suivre la piste. */
	static void Send(const APVRacer& Racer, const FVector& Goal);
};

/** Dernier en piste : le dernier du classement sort à intervalle régulier. */
UCLASS()
class UPVElimination : public UPVRules
{
	GENERATED_BODY()

public:
	virtual void Begin() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsAhead(const APVRacer& A, const APVRacer& B) const override;
	virtual bool IsOver() const override;
};

/** Destruction : les chocs abîment, surtout de côté et par l'arrière ; la dernière voiture roulante gagne. */
UCLASS()
class UPVDerby : public UPVElimination
{
	GENERATED_BODY()

public:
	virtual void Begin() override;
	virtual FTransform GetSlot(int32 Slot, double& OutTotal) const override;
	virtual void Tick(float DeltaTime) override;
	virtual void Crash(APVCar& Car, APVCar* Other, const FVector& Impulse, const FVector& Point) override;
	virtual bool IsAhead(const APVRacer& A, const APVRacer& B) const override;
};

/** Course avec objets à ramasser et à utiliser. */
UCLASS()
class UPVItemRace : public UPVRules
{
	GENERATED_BODY()

public:
	virtual void Begin() override { SpawnPickups(false); }
	virtual void Tick(float DeltaTime) override { DriveItems(); }
};

/** Course avec caisses surprises : l'effet, bon ou mauvais, est immédiat. */
UCLASS()
class UPVSurpriseRace : public UPVRules
{
	GENERATED_BODY()

public:
	virtual void Begin() override { SpawnPickups(true); }
};

/** Contre-la-montre : tours illimités, classés au meilleur tour. */
UCLASS()
class UPVTimeTrial : public UPVRules
{
	GENERATED_BODY()

public:
	virtual void Begin() override;
	virtual bool IsAhead(const APVRacer& A, const APVRacer& B) const override;
	virtual bool IsOver() const override { return false; }
};

/** Capture du drapeau : ramener celui de l'autre équipe à sa base, où le sien doit se trouver. */
UCLASS()
class UPVCaptureFlag : public UPVRules
{
	GENERATED_BODY()

public:
	virtual void Begin() override;
	virtual FTransform GetSlot(int32 Slot, double& OutTotal) const override;
	virtual void Enter(APVRacer& Racer, int32 Slot) override { Racer.Team = uint8(Slot % 2); }
	virtual void Tick(float DeltaTime) override;
	virtual void Crash(APVCar& Car, APVCar* Other, const FVector& Impulse, const FVector& Point) override;
	virtual bool IsAhead(const APVRacer& A, const APVRacer& B) const override;
	virtual bool IsOver() const override;

private:
	UPROPERTY() TObjectPtr<APVFlag> Flags[2];
};
