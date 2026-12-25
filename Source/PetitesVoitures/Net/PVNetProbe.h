#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "PVNetProbe.generated.h"

class APVCar;

/**
 * Mesure du prototype réseau, active avec -PVProbe.
 * « Saut » : écart entre la position affichée et celle qu'annonçait la vitesse de l'image précédente.
 * C'est ce que le joueur perçoit comme un à-coup de correction.
 */
UCLASS()
class UPVNetProbe : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	struct FTrack
	{
		FVector Location;
		FVector Velocity;
	};

	void Report();

	TMap<TWeakObjectPtr<APVCar>, FTrack> Tracks;
	TArray<float> OwnJumps;
	TArray<float> RemoteJumps;
	float Elapsed = 0.f;
	float SinceShot = 0.f;
};
