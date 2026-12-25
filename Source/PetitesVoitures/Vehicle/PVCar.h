#pragma once

#include "GameFramework/Pawn.h"
#include "Race/PVRoute.h"
#include "Vehicle/PVLoadout.h"
#include "PVCar.generated.h"

class FPVCarSim;
class UBoxComponent;
class UInputAction;
class UInputMappingContext;
class UNetworkPhysicsComponent;
class UPointLightComponent;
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
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Serveur : voiture et réglages, avant la fin de l'apparition. */
	void SetLoadout(const FPVLoadout& Value) { Loadout = Value; }
	const FPVLoadout& GetLoadout() const { return Loadout; }
	/** Applique Loadout : carrosserie, roues, peinture, physique. */
	UFUNCTION() void Dress();

	int32 GetGroundedWheels() const { return GroundedWheels; }
	int32 GetResimulatedSteps() const { return ResimulatedSteps; }
	/** Commandes reçues du réseau et appliquées ; doit croître sur le serveur pour chaque client. */
	int32 GetAppliedInputs() const { return AppliedInputs; }

	const FPVProgress& GetProgress() const { return Progress; }
	void ResetProgress(double Total) { Progress.Reset(Total); }
	/** Serveur : repose la voiture sur la trajectoire, à l'arrêt. */
	void Recover();

protected:
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void PushControls();
	void PullSimulation(float DeltaTime);
	/** Commandes du pilote : joueur, ou pilote automatique pour un bot et avec -PVAutoDrive. Neutres avant le départ. */
	FPVControls ReadControls();
	UFUNCTION(Server, Reliable) void ServerRecover();

	UPROPERTY(ReplicatedUsing = Dress) FPVLoadout Loadout;
	FPVChassis Chassis;
	TSharedPtr<const FPVChassis> PendingChassis;
	FPVControls Controls;
	FPVCarSim* Sim = nullptr;
	float WheelSpeed[4] = {};
	float WheelAngle[4] = {};
	int32 GroundedWheels = 0;
	int32 ResimulatedSteps = 0;
	int32 AppliedInputs = 0;
	bool bAutoDrive = false;
	bool bModelledWheels = false;
	FPVAutopilot Autopilot;
	FPVProgress Progress;
	double NextRecover = 0.;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Shell;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Wheels;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UNetworkPhysicsComponent> NetworkPhysics;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TObjectPtr<UInputAction> SteerAction;
	UPROPERTY() TObjectPtr<UInputAction> ThrottleAction;
	UPROPERTY() TObjectPtr<UInputAction> HandbrakeAction;
	UPROPERTY() TObjectPtr<UInputAction> RightAction;
	UPROPERTY() TObjectPtr<UInputAction> RecoverAction;
};
