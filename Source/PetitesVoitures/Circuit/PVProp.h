#pragma once

#include "Circuit/PVCircuitData.h"
#include "GameFramework/Actor.h"
#include "PVProp.generated.h"

/** Objet physique du circuit. Déplacé ou cassé, il le reste jusqu'à la fin de la partie. */
UCLASS()
class APVProp : public AActor
{
	GENERATED_BODY()

public:
	APVProp();
	static void Spawn(UWorld& World, const FPVPiece& Piece);

	virtual void PostInitializeComponents() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	bool IsBroken() const { return bBroken; }
	/** Identité stable de l'objet : sa place dans la fiche du circuit. */
	const FVector& GetKey() const { return Piece.At; }
	/** Relecture : place l'objet sans physique. */
	void Pose(const FTransform& Place, bool bNowBroken);
	void ResetPose();

private:
	UFUNCTION() void OnRep_Piece();
	UFUNCTION() void OnRep_Broken();
	UFUNCTION() void OnHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* OtherComponent, FVector Impulse, const FHitResult& Hit);

	UPROPERTY(ReplicatedUsing = OnRep_Piece) FPVPiece Piece;
	UPROPERTY(ReplicatedUsing = OnRep_Broken) bool bBroken = false;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
};
