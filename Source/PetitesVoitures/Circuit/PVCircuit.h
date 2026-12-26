#pragma once

#include "Circuit/PVCircuitData.h"
#include "GameFramework/Actor.h"
#include "Race/PVRoute.h"
#include "PVCircuit.generated.h"

class UStaticMeshComponent;

/** Le circuit de la partie. Seul son identifiant est répliqué : chaque machine construit le même décor fixe depuis le même fichier. */
UCLASS()
class APVCircuit : public AActor
{
	GENERATED_BODY()

public:
	APVCircuit();

	static APVCircuit* Get(const UWorld* World);
	/** Serveur : charge le circuit et crée ses objets physiques. */
	void Open(FName Id);

	FName GetId() const { return CircuitId; }
	const FPVRoute& GetRoute() const { return Route; }
	const FPVCircuitData& GetData() const { return Data; }
	/** Écart à la trajectoire au-delà duquel une voiture est hors piste, cm. */
	float GetTrackLimit() const;
	/** Place sur la grille : deux colonnes derrière la ligne. OutTotal est la progression initiale correspondante. */
	FTransform GetGridSlot(int32 Slot, double& OutTotal) const;

	/** Applique forme, matériau et échelle d'un élément ; rend sa transformation, base posée sur At. */
	static FTransform Dress(UStaticMeshComponent& Component, const FPVPiece& Piece);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UFUNCTION() void OnRep_Id();
	void Build();

	UPROPERTY(ReplicatedUsing = OnRep_Id) FName CircuitId;
	FPVCircuitData Data;
	FPVRoute Route;
};
