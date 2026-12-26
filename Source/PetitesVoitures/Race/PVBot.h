#pragma once

#include "AIController.h"
#include "PVBot.generated.h"

/** Pilote géré par le serveur. La conduite est dans FPVAutopilot, appelée par la voiture. */
UCLASS()
class APVBot : public AAIController
{
	GENERATED_BODY()

public:
	APVBot() { bWantsPlayerState = true; }

	float Skill = 0.7f;
	/** Point à rejoindre en ligne droite, dans les modes d'arène. */
	TOptional<FVector> Goal;
	double UseItemAt = 0.;
};
