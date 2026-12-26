#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "PVTelemetry.generated.h"

class APVCar;

/** Mesures de la voiture du joueur local pendant une course, image par image, dans Saved/Telemetry : de quoi régler la conduite sur ses parties. */
UCLASS()
class UPVTelemetry : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual void Deinitialize() override;
	virtual TStatId GetStatId() const override;

	/** Choc ; Shock est le changement de vitesse, cm/s. Ignoré si Car n'est pas la voiture suivie. */
	void Hit(const APVCar& Car, const AActor* Other, const FVector& Shock, const FHitResult& Where);
	/** Le pilote signale un moment qui ne va pas. */
	void Mark(const APVCar& Car);
	bool IsJustMarked() const;

private:
	void Open(const APVCar& Car);
	void Flush();

	TWeakObjectPtr<const APVCar> Followed;
	FString File;
	FString Pending;
	double NextFlush = 0.;
	double MarkedAt = -10.;
};
