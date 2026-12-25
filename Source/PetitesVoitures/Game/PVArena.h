#pragma once

#include "GameFramework/Actor.h"
#include "PVArena.generated.h"

/** Arène grise du prototype réseau : 20 x 20 m, murs, tremplins et bosses, construite en code. */
UCLASS()
class APVArena : public AActor
{
	GENERATED_BODY()

public:
	APVArena();
};
