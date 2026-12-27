#pragma once

#include "Camera/CameraActor.h"
#include "PVDirector.generated.h"

class APVCar;

/** Réalisateur local : recul sur la grille avant le départ, caméras de bord de piste, travelling autour d'une voiture. */
UCLASS()
class APVDirector : public ACameraActor
{
	GENERATED_BODY()

public:
	APVDirector();
	virtual void Tick(float DeltaTime) override;

	enum class EShot : uint8 { Intro, Trackside, Orbit };
	EShot Shot = EShot::Intro;
	/** Avancement du plan d'ouverture, de 0 à 1. */
	float Opening = 0.f;
	TWeakObjectPtr<APVCar> Subject;

private:
	/** Emplacement dégagé à côté de la piste, un peu devant la voiture. */
	bool FindPost(const FVector& Target, float Along);
	bool Sees(const FVector& From, const FVector& Target) const;
	void Aim(const FVector& From, const FVector& Target, float Fov);

	double Age = 0.;
	double LostSince = 0.;
	FVector Post = FVector::ZeroVector;
	bool bPosted = false;
};
