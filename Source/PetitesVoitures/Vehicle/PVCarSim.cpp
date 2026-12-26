#include "Vehicle/PVCarSim.h"

#include "Chaos/PhysicsObjectInternalInterface.h"
#include "PBDRigidsSolver.h"
#include "Physics/GenericPhysicsInterface.h"

FPVNetInput FPVNetInput::FromControls(const FPVControls& Controls)
{
	const auto Quantize = [](float Value) { return int8(FMath::RoundToInt(FMath::Clamp(Value, -1.f, 1.f) * 127.f)); };
	FPVNetInput Input;
	Input.Steer = Quantize(Controls.Steer);
	Input.Throttle = Quantize(Controls.Throttle);
	Input.bHandbrake = Controls.bHandbrake;
	Input.bRight = Controls.bRight;
	return Input;
}

FPVControls FPVNetInput::ToControls() const
{
	return { Steer / 127.f, Throttle / 127.f, bHandbrake, bRight };
}

void FPVNetInput::CopyControls(const FPVNetInput& From)
{
	Steer = From.Steer;
	Throttle = From.Throttle;
	bHandbrake = From.bHandbrake;
	bRight = From.bRight;
}

void FPVNetInput::InterpolateData(const FNetworkPhysicsPayload& MinData, const FNetworkPhysicsPayload& MaxData, float LerpAlpha)
{
	const FPVNetInput& Min = static_cast<const FPVNetInput&>(MinData);
	const FPVNetInput& Max = static_cast<const FPVNetInput&>(MaxData);
	CopyControls(LerpAlpha < 0.5f ? Min : Max);
	Steer = int8(FMath::RoundToInt(FMath::Lerp(float(Min.Steer), float(Max.Steer), LerpAlpha)));
	Throttle = int8(FMath::RoundToInt(FMath::Lerp(float(Min.Throttle), float(Max.Throttle), LerpAlpha)));
}

void FPVNetInput::MergeData(const FNetworkPhysicsPayload& FromData)
{
	const FPVNetInput& From = static_cast<const FPVNetInput&>(FromData);
	Steer = int8((int32(Steer) + From.Steer) / 2);
	Throttle = int8((int32(Throttle) + From.Throttle) / 2);
	bHandbrake |= From.bHandbrake;
	bRight |= From.bRight;
}

void FPVNetInput::DecayData(float DecayAmount)
{
	Steer = int8(FMath::RoundToInt(Steer * (1.f - DecayAmount)));
}

bool FPVNetInput::CompareData(const FNetworkPhysicsPayload& PredictedData) const
{
	const FPVNetInput& Other = static_cast<const FPVNetInput&>(PredictedData);
	return Steer == Other.Steer && Throttle == Other.Throttle && bHandbrake == Other.bHandbrake && bRight == Other.bRight;
}

void FPVNetState::InterpolateData(const FNetworkPhysicsPayload& MinData, const FNetworkPhysicsPayload& MaxData, float LerpAlpha)
{
	Steer = FMath::Lerp(static_cast<const FPVNetState&>(MinData).Steer, static_cast<const FPVNetState&>(MaxData).Steer, LerpAlpha);
}

bool FPVNetState::CompareData(const FNetworkPhysicsPayload& PredictedData) const
{
	return FMath::IsNearlyEqual(Steer, static_cast<const FPVNetState&>(PredictedData).Steer, 0.05f);
}

void FPVCarSim::Setup(const FPVChassis& InChassis, const AActor& Car, Chaos::FPhysicsObjectHandle InBody)
{
	Chassis = InChassis;
	World = Car.GetWorld();
	Body = InBody;
	TraceParams = FCollisionQueryParams(SCENE_QUERY_STAT(PVWheel), false, &Car);
}

bool FPVCarSim::IsResimulating() const
{
	const Chaos::FPBDRigidsSolver* RigidsSolver = static_cast<const Chaos::FPBDRigidsSolver*>(GetSolver());
	return RigidsSolver && RigidsSolver->GetEvolution() && RigidsSolver->GetEvolution()->IsResimming();
}

void FPVCarSim::OnPreSimulate_Internal()
{
	const bool bResimulating = IsResimulating();
	ResimulatedSteps += bResimulating;
	if (!bResimulating)
	{
		if (const FPVCarSimInput* Input = GetConsumerInput_Internal())
		{
			if (Input->bLocallyControlled)
			{
				LocalInput.CopyControls(Input->Controls);
				CurrentInput.CopyControls(LocalInput);
			}
			if (Input->Chassis)
			{
				Chassis = *Input->Chassis;
			}
		}
	}

	if (!Body)
	{
		return;
	}
	Chaos::FWritePhysicsObjectInterface_Internal Interface = Chaos::FPhysicsObjectInternalInterface::GetWrite();
	if (Interface.AreAllDisabled({ &Body, 1 }) || !Interface.GetRigidParticle(Body))
	{
		return;
	}

	FPVBodyState State;
	State.Position = Interface.GetX(Body);
	State.Rotation = Interface.GetR(Body);
	State.Velocity = Interface.GetV(Body);
	State.AngularVelocity = Interface.GetW(Body);

	const FPVStepResult Result = PVVehicleModel::Step(Chassis, State, CurrentInput.ToControls(), GetDeltaTime_Internal(), SteerState,
		[this](const FVector& Start, const FVector& End, FPVGroundHit& Out)
		{
			TArray<FHitResult> Hits;
			// Rayon nul : l'API bascule sur un simple lancer de rayon. Un départ dans la matière (voiture sur le toit) n'est pas un appui.
			if (!Chaos::Private::FGenericPhysicsInterface_Internal::SpherecastMulti(World, 0.f, Hits, Start, End, ECC_Vehicle, TraceParams, FCollisionResponseParams::DefaultResponseParam)
				|| !Hits.Last().bBlockingHit || Hits.Last().bStartPenetrating)
			{
				return false;
			}
			Out.Point = Hits.Last().ImpactPoint;
			Out.Normal = Hits.Last().ImpactNormal;
			Out.Distance = Hits.Last().Distance;
			return true;
		});

	Interface.WakeUp({ &Body, 1 });
	Interface.AddForce({ &Body, 1 }, Result.Force, false);
	Interface.AddTorque({ &Body, 1 }, Result.Torque, false, false);
	Interface.AddTorque({ &Body, 1 }, Result.AngularAccel, false, true);

	FPVCarSimOutput& Output = GetProducerOutputData_Internal();
	Output.Steer = SteerState;
	Output.GroundedWheels = Result.GroundedWheels;
	Output.ResimulatedSteps = ResimulatedSteps;
	Output.AppliedInputs = AppliedInputs;
	FMemory::Memcpy(Output.SuspensionLength, Result.SuspensionLength, sizeof(Output.SuspensionLength));
	FMemory::Memcpy(Output.Load, Result.Load, sizeof(Output.Load));
	FMemory::Memcpy(Output.WheelSpeed, Result.WheelSpeed, sizeof(Output.WheelSpeed));
}

void FPVCarSim::OnPhysicsObjectUnregistered_Internal(Chaos::FConstPhysicsObjectHandle Object)
{
	if (Object == Body)
	{
		Body = nullptr;
	}
}

void FPVCarSim::BuildInput_Internal(FPVNetInput& Input) const { Input.CopyControls(LocalInput); }
void FPVCarSim::ApplyInput_Internal(const FPVNetInput& Input) { CurrentInput.CopyControls(Input); ++AppliedInputs; }
void FPVCarSim::BuildState_Internal(FPVNetState& State) const { State.Steer = SteerState; }
void FPVCarSim::ApplyState_Internal(const FPVNetState& State) { SteerState = State.Steer; }

void FPVCarSim::ValidateInput_Internal(FPVNetInput& Input) const
{
	// Les champs int8 bornent déjà les commandes ; seul -128 sort de l'intervalle [-1, 1].
	Input.Steer = FMath::Max<int8>(Input.Steer, -127);
	Input.Throttle = FMath::Max<int8>(Input.Throttle, -127);
}
