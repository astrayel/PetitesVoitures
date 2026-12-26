#pragma once

#include "Chaos/SimCallbackObject.h"
#include "Physics/NetworkPhysicsComponent.h"
#include "Vehicle/PVVehicleModel.h"
#include "PVCarSim.generated.h"

/** Commandes d'un pas physique, quantifiées sur 8 bits pour que client et serveur simulent la même valeur. */
USTRUCT()
struct FPVNetInput : public FNetworkPhysicsPayload
{
	GENERATED_BODY()

	UPROPERTY() int8 Steer = 0;
	UPROPERTY() int8 Throttle = 0;
	UPROPERTY() bool bHandbrake = false;
	UPROPERTY() bool bRight = false;

	static FPVNetInput FromControls(const FPVControls& Controls);
	FPVControls ToControls() const;
	void CopyControls(const FPVNetInput& From);

	virtual void InterpolateData(const FNetworkPhysicsPayload& MinData, const FNetworkPhysicsPayload& MaxData, float LerpAlpha) override;
	virtual void MergeData(const FNetworkPhysicsPayload& FromData) override;
	virtual void DecayData(float DecayAmount) override;
	virtual bool CompareData(const FNetworkPhysicsPayload& PredictedData) const override;
};

/** État interne du modèle, en plus de la position et des vitesses déjà répliquées par Chaos. */
USTRUCT()
struct FPVNetState : public FNetworkPhysicsPayload
{
	GENERATED_BODY()

	UPROPERTY() float Steer = 0.f;

	virtual void InterpolateData(const FNetworkPhysicsPayload& MinData, const FNetworkPhysicsPayload& MaxData, float LerpAlpha) override;
	virtual bool CompareData(const FNetworkPhysicsPayload& PredictedData) const override;
};

struct FPVCarSimInput : public Chaos::FSimCallbackInput
{
	FPVNetInput Controls;
	bool bLocallyControlled = false;
	/** Fiche à appliquer ; partagée et non modifiée, donc lisible depuis le thread physique. */
	TSharedPtr<const FPVChassis> Chassis;

	void Reset() { *this = FPVCarSimInput(); }
};

struct FPVCarSimOutput : public Chaos::FSimCallbackOutput
{
	float Steer = 0.f;
	float SuspensionLength[4] = {};
	float WheelSpeed[4] = {};
	float Load[4] = {};
	int32 GroundedWheels = 0;
	int32 ResimulatedSteps = 0;
	int32 AppliedInputs = 0;

	void Reset() { *this = FPVCarSimOutput(); }
};

/** Exécute le modèle de véhicule sur le thread physique, y compris pendant les resimulations. */
class FPVCarSim
	: public Chaos::TSimCallbackObject<FPVCarSimInput, FPVCarSimOutput, Chaos::ESimCallbackOptions::Presimulate | Chaos::ESimCallbackOptions::Rewind>
	, public TNetworkPhysicsInputState_Internal<FPVNetInput, FPVNetState>
{
public:
	/** À appeler sur le game thread juste après l'enregistrement, avant le premier pas physique. */
	void Setup(const FPVChassis& InChassis, const AActor& Car, Chaos::FPhysicsObjectHandle InBody);

	virtual void BuildInput_Internal(FPVNetInput& Input) const override;
	virtual void ValidateInput_Internal(FPVNetInput& Input) const override;
	virtual void ApplyInput_Internal(const FPVNetInput& Input) override;
	virtual void BuildState_Internal(FPVNetState& State) const override;
	virtual void ApplyState_Internal(const FPVNetState& State) override;

private:
	virtual void OnPreSimulate_Internal() override;
	virtual void OnPhysicsObjectUnregistered_Internal(Chaos::FConstPhysicsObjectHandle Object) override;

	bool IsResimulating() const;

	FPVChassis Chassis;
	const UWorld* World = nullptr;
	Chaos::FPhysicsObjectHandle Body = nullptr;
	FCollisionQueryParams TraceParams;
	FPVNetInput LocalInput;
	FPVNetInput CurrentInput;
	float SteerState = 0.f;
	int32 ResimulatedSteps = 0;
	int32 AppliedInputs = 0;
};
