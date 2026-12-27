#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "PVNetProbe.generated.h"

class ACameraActor;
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
	static FString Percentiles(TArray<float>& Values);
	/** Caméra des captures : point suivant du circuit. */
	void NextView();
	/** Caméra des captures : suit de près la voiture du moment. */
	void FollowCar();
	bool TakeCamera(float Fov);

	TMap<TWeakObjectPtr<APVCar>, FTrack> Tracks;
	TArray<float> OwnJumps;
	TArray<float> RemoteJumps;
	float Elapsed = 0.f;
	/** Durées, ms : images, et part de la carte graphique. */
	TArray<float> FrameTimes;
	TArray<float> GpuTimes;
	float SinceShot = 0.f;
	UPROPERTY() TObjectPtr<ACameraActor> Tour;
	int32 View = 0;
};
