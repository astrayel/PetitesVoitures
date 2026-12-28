#pragma once

#include "GameFramework/Pawn.h"
#include "Race/PVRoute.h"
#include "Vehicle/PVLoadout.h"
#include "PVCar.generated.h"

class FPVCarSim;
class UAudioComponent;
class UBoxComponent;
class UInputMappingContext;
class UNetworkPhysicsComponent;
class UPhysicalMaterial;
class UPointLightComponent;
class USpringArmComponent;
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

	/** Voiture locale sans physique ni réseau, animée par Pose : relecture. */
	static APVCar* SpawnPuppet(UWorld& World, const FPVLoadout& Look, const FString& Name);
	void Pose(const FTransform& Place, const FVector& Velocity, float NewSteer, EPVEffect NewEffect, float DeltaTime);
	virtual FVector GetVelocity() const override { return bPuppet ? PuppetVelocity : Super::GetVelocity(); }
	/** Braquage des roues, -1 à 1. */
	float GetSteer() const { return Steer; }

	/** Serveur : voiture et réglages, avant la fin de l'apparition. */
	void SetLoadout(const FPVLoadout& Value) { Loadout = Value; }
	/** Durée passée au même endroit. */
	double GetStuckTime() const { return GetWorld()->GetTimeSeconds() - StuckSince; }
	const FColor& GetPaint() const { return Paint; }
	const FPVLoadout& GetLoadout() const { return Loadout; }
	/** Applique Loadout : carrosserie, roues, peinture, physique. */
	UFUNCTION() void Dress();

	/** Serveur : applique un effet passager, qui remplace le précédent. */
	void Affect(EPVEffect Value, float Seconds);
	EPVEffect GetEffect() const { return Effect; }
	/** Serveur : projette la voiture ; Spin en rad/s. Sans effet sous bouclier. */
	void Knock(const FVector& Velocity, float Spin);
	/** Serveur : bruitage entendu par tous à l'endroit de la voiture. */
	UFUNCTION(NetMulticast, Unreliable) void Announce(FName Sound);
	float GetMass() const { return Chassis.Mass; }
	/** Fiche physique : voiture, réglages, conduite de la course, effet en cours. */
	UFUNCTION() void UpdateChassis();
	const FPVControls& GetControls() const { return Sent; }
	float GetAskedSteer() const { return Controls.Steer; }
	const float* GetLoads() const { return Loads; }
	const float* GetSuspension() const { return Suspension; }
	void NextCamera() { ++CameraView; PlaceCamera(); }

	int32 GetGroundedWheels() const { return GroundedWheels; }
	int32 GetResimulatedSteps() const { return ResimulatedSteps; }
	/** Commandes reçues du réseau et appliquées ; doit croître sur le serveur pour chaque client. */
	int32 GetAppliedInputs() const { return AppliedInputs; }

	const FPVProgress& GetProgress() const { return Progress; }
	void ResetProgress(double Total) { Progress.Reset(Total); }
	/** Serveur : repose la voiture sur la trajectoire, à l'arrêt. */
	/** Tombée du circuit, ou restée trop longtemps à côté : le jeu la remet en piste. */
	bool IsLost();
	void Recover();

protected:
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void PlaceCamera();
	/** Tourne, braque et place les roues d'après WheelSpeed, Steer et Suspension. */
	void PlaceWheels(float DeltaTime);
	void UpdateSound();
	UFUNCTION() void OnHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* OtherComponent, FVector Impulse, const FHitResult& Hit);
	UFUNCTION(Server, Reliable) void ServerUseItem();
	void PushControls();
	void PullSimulation(float DeltaTime);
	/** Commandes du pilote : joueur, ou pilote automatique pour un bot et avec -PVAutoDrive. Neutres avant le départ. */
	FPVControls ReadControls();
	/** Le pilote demande, la voiture suit : rampes propres au clavier et au stick. */
	FPVControls Smooth(float DeltaTime);
	UFUNCTION(Server, Reliable) void ServerRecover();
	UFUNCTION(Server, Reliable) void ServerNextHandling();

	UPROPERTY(ReplicatedUsing = Dress) FPVLoadout Loadout;
	UPROPERTY(ReplicatedUsing = UpdateChassis) EPVEffect Effect = EPVEffect::None;
	double EffectEnd = 0.;
	FPVChassis Stock;
	FPVChassis Chassis;
	TSharedPtr<const FPVChassis> PendingChassis;
	/** Commandes demandées, puis envoyées à la simulation. */
	FPVControls Controls;
	FPVControls Sent;
	/** Vitesse des commandes en cours d'adoucissement, 1/s. */
	float SteerEase = 0.f;
	float ThrottleEase = 0.f;
	float KeySteer = 0.f;
	float StickSteer = 0.f;
	float Loads[4] = {};
	FPVCarSim* Sim = nullptr;
	float WheelSpeed[4] = {};
	float WheelAngle[4] = {};
	float Suspension[4] = {};
	float SuspensionShown = 0.f;
	float SteerShown = 0.f;
	bool bArms = false;
	int32 GroundedWheels = 0;
	int32 ResimulatedSteps = 0;
	int32 AppliedInputs = 0;
	bool bAutoDrive = false;
	/** Essai : le pilote automatique passe par des touches (tout ou rien) ou par un stick, comme un joueur. */
	FString AutoDevice;
	FVector StuckAt = FVector::ZeroVector;
	double StuckSince = 0.;
	double UprightAt = 0.;
	double StuckTotal = -UE_BIG_NUMBER;
	bool bLookBack = false;
	int32 CameraView = 0;
	FColor Paint;
	bool bModelledWheels = false;
	FPVAutopilot Autopilot;
	FPVProgress Progress;
	double OnTrackAt = 0.;
	double NextRecover = 0.;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Body;
	UPROPERTY() TObjectPtr<UPhysicalMaterial> Slippery;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Shell;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Wheels;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UNetworkPhysicsComponent> NetworkPhysics;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TObjectPtr<UAudioComponent> Motor;
	UPROPERTY() TObjectPtr<UAudioComponent> Skid;
	double NextCrashSound = 0.;
	bool bPuppet = false;
	FVector PuppetVelocity = FVector::ZeroVector;
	float Steer = 0.f;
};
