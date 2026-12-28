#pragma once

#include "Components/BoxComponent.h"
#include "CoreMinimal.h"
#include "PVChassisBox.generated.h"

/** Boîte du châssis, relevée devant et derrière comme un traîneau : le nez passe une pente que les roues, en retrait, n'ont pas encore atteinte. Garde la masse et l'inertie de la boîte pleine. */
UCLASS()
class UPVChassisBox : public UBoxComponent
{
	GENERATED_BODY()

public:
	virtual void UpdateBodySetup() override;
};
