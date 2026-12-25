#pragma once

#include "GameFramework/Pawn.h"
#include "Vehicle/PVVehicleModel.h"
#include "PVCar.generated.h"

class FPVCarSim;
class UBoxComponent;
class UInputAction;
class UInputMappingContext;
class UNetworkPhysicsComponent;
class UStaticMeshComponent;

UCLASS()
class APVCar : public APawn
{
	GENERATED_BODY()

public:
	APVCar();

	virtual void Tick(float DeltaTime) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PawnClientRestart() override;

	int32 GetGroundedWheels() const { return GroundedWheels; }
	int32 GetResimulatedSteps() const { return ResimulatedSteps; }
	/** Commandes reçues du réseau et appliquées ; doit croître sur le serveur pour chaque client. */
	int32 GetAppliedInputs() const { return AppliedInputs; }

protected:
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void PushControls();
	void PullSimulation(float DeltaTime);
	/** Pilote automatique des tests réseau (-PVAutoDrive) : boucle serrée, à contresens une voiture sur deux. */
	FPVControls AutoDrive();

	FPVChassis Chassis;
	FPVControls Controls;
	FPVCarSim* Sim = nullptr;
	float WheelSpeed[4] = {};
	float WheelAngle[4] = {};
	int32 GroundedWheels = 0;
	int32 ResimulatedSteps = 0;
	int32 AppliedInputs = 0;
	bool bAutoDrive = false;
	double LastMoving = 0.;
	double ReverseUntil = 0.;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Shell;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Wheels;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UNetworkPhysicsComponent> NetworkPhysics;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TObjectPtr<UInputAction> SteerAction;
	UPROPERTY() TObjectPtr<UInputAction> ThrottleAction;
	UPROPERTY() TObjectPtr<UInputAction> HandbrakeAction;
	UPROPERTY() TObjectPtr<UInputAction> RightAction;
};
