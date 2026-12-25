#pragma once

#include "CoreMinimal.h"

/** Fiche physique d'un châssis. Unités Unreal : cm, kg, s. */
struct FPVChassis
{
	float Mass = 2.f;
	FVector HalfExtent = FVector(20.f, 9.f, 3.5f);
	FVector CenterOfMass = FVector(0.f, 0.f, -2.f);
	float HalfWheelBase = 14.f;
	float HalfTrack = 10.f;
	float WheelRadius = 4.2f;

	float SuspensionTravel = 3.f;
	float SpringStiffness = 400.f;
	float SpringDamping = 17.f;

	float EngineForce = 2600.f;
	float BrakeForce = 3200.f;
	float RollingDrag = 60.f;
	float TopSpeed = 1800.f;
	/** Part du couple envoyée à l'avant : 0 propulsion, 1 traction. */
	float FrontDrive = 0.4f;

	float GripFront = 1.5f;
	float GripRear = 1.45f;
	/** Fraction de l'adhérence conservée en glisse. */
	float SlideGrip = 0.75f;
	/** Hauteur d'application de la force latérale : 0 au sol, 1 au centre de masse. */
	float RollCompensation = 0.6f;

	float MaxSteer = 28.f;
	/** Fraction de braquage restante à vitesse maximale. */
	float HighSpeedSteer = 0.35f;
	float SteerRate = 8.f;

	/** Accélération angulaire en l'air et pour se remettre sur les roues, rad/s². */
	float AirControl = 12.f;
	float RightingAccel = 60.f;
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
