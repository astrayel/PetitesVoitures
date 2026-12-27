#pragma once

#include "CoreMinimal.h"
#include "PVVehicleModel.generated.h"

/** Fiche physique d'un châssis. Unités Unreal : cm, kg, s. La boîte de collision est la même pour toutes les voitures. */
USTRUCT()
struct FPVChassis
{
	GENERATED_BODY()

	UPROPERTY() float Mass = 2.f;
	UPROPERTY() FVector HalfExtent = FVector(20.f, 9.f, 3.5f);
	UPROPERTY() FVector CenterOfMass = FVector(0.f, 0.f, -2.f);
	UPROPERTY() float HalfWheelBase = 14.f;
	UPROPERTY() float HalfTrack = 10.f;
	UPROPERTY() float WheelRadius = 4.2f;

	UPROPERTY() float SuspensionTravel = 3.f;
	UPROPERTY() float SpringStiffness = 400.f;
	UPROPERTY() float SpringDamping = 17.f;
	/** Appui supplémentaire sur une piste qui se redresse, en fraction du poids : tient un looping lancé. */
	UPROPERTY() float Adhesion = 1.5f;

	UPROPERTY() float EngineForce = 2200.f;
	/** Poussée propre, hors adhérence des pneus, cm/s² : plaques et turbo. */
	UPROPERTY() float Thrust = 0.f;
	UPROPERTY() float BrakeForce = 2530.f;
	/** Retenue du moteur gaz relâchés, en fraction de sa force : lever le pied ralentit. */
	UPROPERTY() float EngineBrake = 0.3f;
	/** Part de la pente effacée quand les gaz la remontent. */
	UPROPERTY() float ClimbAssist = 0.7f;
	UPROPERTY() float RollingDrag = 60.f;
	UPROPERTY() float TopSpeed = 1800.f;
	/** Part du couple envoyée à l'avant : 0 propulsion, 1 traction. */
	UPROPERTY() float FrontDrive = 0.4f;

	UPROPERTY() float GripFront = 1.5f;
	UPROPERTY() float GripRear = 1.45f;
	/** Fraction de l'adhérence conservée en glisse. */
	UPROPERTY() float SlideGrip = 0.75f;
	/** Hauteur d'application de la force latérale : 0 au sol, 1 au centre de masse. */
	UPROPERTY() float RollCompensation = 0.6f;

	UPROPERTY() float MaxSteer = 28.f;
	/** Lacet demandé au plus, rad/s, et part de l'adhérence avant qu'un virage peut réclamer : ils bornent le braquage selon la vitesse. */
	UPROPERTY() float TurnRate = 3.1f;
	UPROPERTY() float TurnGrip = 0.9f;
	UPROPERTY() float SteerRate = 8.f;
	/** Amortissement du lacet que le braquage ne demande pas, 1/s ; réduit sous frein à main, pour déraper. */
	UPROPERTY() float Stability = 12.f;

	/** Accélération angulaire en l'air et pour se remettre sur les roues, rad/s². */
	UPROPERTY() float AirControl = 12.f;
	UPROPERTY() float RightingAccel = 60.f;

	/** Pesanteur ressentie, en g : le surplus est ajouté par le modèle, suivant la piste quand les roues la touchent. */
	UPROPERTY() float Gravity = 1.f;
	/** Inertie, en multiple de celle de la boîte pleine. */
	UPROPERTY() float Inertia = 1.f;
	/** Rebond contre les obstacles, 0 à 1. */
	UPROPERTY() float Bounce = 0.25f;
	/** Amortissement des rotations roues en l'air, 1/s. */
	UPROPERTY() float AirDamping = 0.f;

	/** Accélération latérale tenable et freinage, cm/s². */
	float GetCornering() const { return TurnGrip * FMath::Min(GripFront, GripRear) * 980.f * Gravity; }
	float GetBraking() const { return FMath::Min(BrakeForce / Mass, FMath::Min(GripFront, GripRear) * 980.f * Gravity); }
};

struct FPVControls
{
	float Steer = 0.f;
	float Throttle = 0.f;
	bool bHandbrake = false;
	bool bRight = false;
};

struct FPVBodyState
{
	FVector Position = FVector::ZeroVector;
	FQuat Rotation = FQuat::Identity;
	FVector Velocity = FVector::ZeroVector;
	FVector AngularVelocity = FVector::ZeroVector;
};

struct FPVGroundHit
{
	FVector Point = FVector::ZeroVector;
	FVector Normal = FVector::UpVector;
	float Distance = 0.f;
};

struct FPVStepResult
{
	FVector Force = FVector::ZeroVector;
	FVector Torque = FVector::ZeroVector;
	FVector AngularAccel = FVector::ZeroVector;
	float SuspensionLength[4] = {};
	/** Vitesse de la bande de roulement, cm/s : nulle roue bloquée, entraînée par les gaz roue en l'air. Visuel et son. */
	float WheelSpeed[4] = {};
	/** Appui de chaque roue, en fraction du quart du poids réel. */
	float Load[4] = {};
	int32 GroundedWheels = 0;
};

using FPVGroundTrace = TFunctionRef<bool(const FVector& Start, const FVector& End, FPVGroundHit& OutHit)>;

namespace PVVehicleModel
{
	/** Roues : AvG, AvD, ArG, ArD. Position du point d'ancrage dans le repère du châssis. */
	FVector WheelAnchor(const FPVChassis& Chassis, int32 Wheel);

	/**
	 * Forces d'un pas de simulation. Fonction pure hormis SteerState, seul état interne du modèle :
	 * il est répliqué, ce qui rend le pas rejouable à l'identique pendant une resimulation.
	 */
	FPVStepResult Step(const FPVChassis& Chassis, const FPVBodyState& Body, const FPVControls& Controls,
		float DeltaTime, float& SteerState, FPVGroundTrace Trace);
}
