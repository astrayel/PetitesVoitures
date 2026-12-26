#pragma once

#include "GameFramework/PlayerController.h"
#include "PVPlayer.generated.h"

/** Joueur humain. Sans voiture (éliminé ou spectateur), il suit celle de son choix et en change avec la direction. */
UCLASS()
class APVPlayer : public APlayerController
{
	GENERATED_BODY()

public:
	virtual void PlayerTick(float DeltaTime) override;
};
