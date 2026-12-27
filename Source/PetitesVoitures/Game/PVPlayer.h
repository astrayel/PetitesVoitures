#pragma once

#include "Game/PVDirector.h"
#include "GameFramework/PlayerController.h"
#include "PVPlayer.generated.h"

class UPVReplay;
enum class EPVCommand : uint8;

/** Joueur humain. Choisit ce que montre l'écran : sa voiture, l'introduction, l'arrivée, un concurrent suivi ou un film. */
UCLASS()
class APVPlayer : public APlayerController
{
	GENERATED_BODY()

public:
	virtual void PlayerTick(float DeltaTime) override;

	/** Voiture à l'image, sujet de l'affichage de course. */
	APVCar* GetSubject() const { return Subject.Get(); }
	/** Le joueur regarde sans conduire : la direction change de voiture. */
	bool IsWatching() const { return bWatching; }

private:
	void Film(APVDirector::EShot Shot, APVCar* Car);
	/** Suit la voiture choisie au clavier ou à la manette. */
	void Watch();
	void DriveFilm(UPVReplay& Replay);
	bool Pressed(EPVCommand Command) const;

	UPROPERTY() TObjectPtr<APVDirector> Director;
	TWeakObjectPtr<APVCar> Subject;
	bool bWatching = false;
	/** Voiture suivie : 0 caméra embarquée, 1 bord de piste, 2 travelling. */
	int32 View = 0;
	double FinishedAt = 0.;
	/** Secondes avant le départ quand la voiture du joueur est arrivée : durée du plan d'ouverture. */
	double OpeningFrom = 0.;
	bool bFinishShown = false;
};
