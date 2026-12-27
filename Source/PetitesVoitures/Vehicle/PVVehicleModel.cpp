#include "Vehicle/PVVehicleModel.h"

FVector PVVehicleModel::WheelAnchor(const FPVChassis& C, int32 Wheel)
{
	return FVector(Wheel < 2 ? C.HalfWheelBase : -C.HalfWheelBase, (Wheel & 1) ? C.HalfTrack : -C.HalfTrack, 0.f);
}

FPVStepResult PVVehicleModel::Step(const FPVChassis& C, const FPVBodyState& Body, const FPVControls& Controls,
	float DeltaTime, float& SteerState, FPVGroundTrace Trace)
{
	FPVStepResult Out;
	const FVector Up = Body.Rotation.GetUpVector();
	const FVector Forward = Body.Rotation.GetForwardVector();
	const FVector WorldCoM = Body.Position + Body.Rotation.RotateVector(C.CenterOfMass);
	const float ForwardSpeed = Body.Velocity | Forward;
	const float SpeedRatio = FMath::Clamp(FMath::Abs(ForwardSpeed) / C.TopSpeed, 0.f, 1.f);

	// Braquer prend du temps, surtout vite ; revenir droit ou contre-braquer est immédiat ou presque.
	const float Wanted = FMath::Clamp(Controls.Steer, -1.f, 1.f);
	const bool bTurningIn = Wanted * SteerState >= 0.f && FMath::Abs(Wanted) > FMath::Abs(SteerState);
	SteerState = FMath::FInterpConstantTo(SteerState, Wanted, DeltaTime, C.SteerRate * (bTurningIn ? FMath::Lerp(0.75f, 0.45f, SpeedRatio) : 1.f));
	// Un empattement de 28 cm vire bien plus sec que les pneus ne tiennent : le braquage s'arrête au virage tenable.
	// S'y ajoute l'angle de dérive quand on contre-braque.
	const float Rolling = FMath::Max(FMath::Abs(ForwardSpeed), 50.f);
	const float Turn = FMath::Min(C.TurnRate, C.GetCornering() / Rolling);
	const float Drift = FMath::Atan2(Body.Velocity | Body.Rotation.GetRightVector(), Rolling);
	const float Tenable = FMath::RadiansToDegrees(FMath::Atan(2.f * C.HalfWheelBase * Turn / Rolling) + FMath::Max(0.f, Drift * FMath::Sign(SteerState * C.MaxSteer)));
	const float SteerAngle = SteerState * FMath::Sign(C.MaxSteer) * FMath::Min(FMath::Abs(C.MaxSteer), Tenable);

	const float Throttle = FMath::Clamp(Controls.Throttle, -1.f, 1.f);
	const bool bBraking = Throttle * ForwardSpeed < 0.f && FMath::Abs(ForwardSpeed) > 30.f;
	const float QuarterMass = C.Mass * 0.25f;
	// Au-delà, un pas d'amortissement inverserait le roulis au lieu de l'éteindre : la caisse se mettrait à osciller puis à verser.
	const float RollInertia = C.Inertia * C.Mass / 3.f * (FMath::Square(C.HalfExtent.Y) + FMath::Square(C.HalfExtent.Z));
	const float Damping = FMath::Min(C.SpringDamping, 1.2f * RollInertia / (4.f * FMath::Square(C.HalfTrack) * DeltaTime));

	FVector Ground = FVector::ZeroVector;
	for (int32 Wheel = 0; Wheel < 4; ++Wheel)
	{
		const bool bFront = Wheel < 2;
		const FVector Anchor = Body.Position + Body.Rotation.RotateVector(WheelAnchor(C, Wheel));
		const FVector Start = Anchor + Up * C.WheelRadius;
		const float RayLength = 2.f * C.WheelRadius + C.SuspensionTravel;

		Out.SuspensionLength[Wheel] = C.SuspensionTravel;
		const bool bLocked = Controls.bHandbrake && !bFront;
		Out.WheelSpeed[Wheel] = bLocked ? 0.f : Throttle * C.TopSpeed;
		FPVGroundHit Hit;
		if (!Trace(Start, Start - Up * RayLength, Hit) || (Hit.Normal | Up) < 0.2f)
		{
			continue;
		}
		++Out.GroundedWheels;
		Ground += Hit.Normal;

		const float Length = FMath::Clamp(Hit.Distance - 2.f * C.WheelRadius, 0.f, C.SuspensionTravel);
		Out.SuspensionLength[Wheel] = Length;

		const FVector PointVelocity = Body.Velocity + (Body.AngularVelocity ^ (Hit.Point - WorldCoM));
		const float Load = FMath::Max(0.f, C.SpringStiffness * (C.SuspensionTravel - Length)
			- Damping * (PointVelocity | Hit.Normal));
		Out.Load[Wheel] = Load / (QuarterMass * 980.f);

		const FVector Heading = Body.Rotation.RotateVector(FRotator(0.f, bFront ? SteerAngle : 0.f, 0.f).Vector());
		const FVector Long = FVector::VectorPlaneProject(Heading, Hit.Normal).GetSafeNormal();
		const FVector Lat = Hit.Normal ^ Long;
		const float LongSpeed = PointVelocity | Long;
		const float LatSpeed = PointVelocity | Lat;
		Out.WheelSpeed[Wheel] = bLocked ? 0.f : LongSpeed;

		float LongForce = -C.RollingDrag * 0.25f * FMath::Clamp(LongSpeed / 50.f, -1.f, 1.f);
		const float StopForce = QuarterMass * FMath::Abs(LongSpeed) / DeltaTime;
		if (bLocked)
		{
			LongForce -= FMath::Sign(LongSpeed) * FMath::Min(C.BrakeForce * 0.5f, StopForce);
		}
		else if (bBraking)
		{
			LongForce -= FMath::Sign(LongSpeed) * FMath::Min(C.BrakeForce * 0.25f, StopForce);
		}
		else if (Throttle == 0.f && FMath::Abs(LongSpeed) < 15.f)
		{
			// Gaz relâchés, presque à l'arrêt : la voiture ne dérive plus, comme en latéral.
			LongForce = -LongSpeed * 0.5f * QuarterMass / DeltaTime;
		}
		else
		{
			const float DriveShare = 0.5f * (bFront ? C.FrontDrive : 1.f - C.FrontDrive);
			// Couple presque plein jusqu'à mi-vitesse, puis en baisse jusqu'à la vitesse de pointe.
			LongForce += C.EngineForce * DriveShare * Throttle * (1.f - SpeedRatio * SpeedRatio);
			LongForce -= FMath::Sign(LongSpeed) * FMath::Min(C.EngineForce * DriveShare * C.EngineBrake * (1.f - FMath::Abs(Throttle)), StopForce);
		}

		const float SlipAngle = FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(LatSpeed), FMath::Abs(LongSpeed) + 50.f));
		const float Slide = FMath::GetMappedRangeValueClamped(FVector2f(8.f, 25.f), FVector2f(1.f, C.SlideGrip), SlipAngle);
		const float HandbrakeGrip = bLocked ? 0.6f : 1.f;
		const float MaxGrip = (bFront ? C.GripFront : C.GripRear) * Slide * HandbrakeGrip * Load;

		// Au plus la moitié de l'impulsion d'annulation par pas : stable quel que soit DeltaTime.
		float LatForce = -LatSpeed * 0.5f * QuarterMass / DeltaTime;
		if (!bLocked)
		{
			// Tenir la trajectoire passe avant accélérer ou freiner : plein gaz en virage ne fait pas partir l'arrière.
			LatForce = FMath::Clamp(LatForce, -0.92f * MaxGrip, 0.92f * MaxGrip);
			const float Left = FMath::Sqrt(MaxGrip * MaxGrip - LatForce * LatForce);
			LongForce = FMath::Clamp(LongForce, -Left, Left);
		}
		const float Demand = FMath::Sqrt(LongForce * LongForce + LatForce * LatForce);
		if (Demand > MaxGrip)
		{
			const float Scale = MaxGrip / Demand;
			LongForce *= Scale;
			LatForce *= Scale;
		}

		const FVector Suspension = Hit.Normal * Load;
		const FVector Lateral = Lat * LatForce;
		const FVector Longitudinal = Long * LongForce;
		const FVector Arm = Hit.Point - WorldCoM;
		const FVector RaisedArm = Arm - Up * (Arm | Up) * C.RollCompensation;
		// Rien sur le plat ni à basse vitesse : une voiture arrêtée la tête en bas tombe.
		const float Steep = FMath::Clamp((0.8f - Hit.Normal.Z) * 2.f, 0.f, 1.f) * FMath::Clamp(FMath::Abs(ForwardSpeed) / 400.f - 0.5f, 0.f, 1.f);
		Out.Force += Suspension + Lateral + Longitudinal - Hit.Normal * (C.Adhesion * Steep * QuarterMass * 980.f);
		Out.Torque += (Arm ^ Suspension) + (RaisedArm ^ (Lateral + Longitudinal));
	}

	// Lancée, la voiture est plaquée sur la piste, même en looping ; à l'arrêt ou en l'air, elle tombe.
	const float Held = FMath::Clamp(FMath::Abs(ForwardSpeed) / 400.f - 0.5f, 0.f, 1.f);
	Out.Force -= FMath::Lerp(FVector::UpVector, Ground.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector), Held) * ((C.Gravity - 1.f) * 980.f * C.Mass);
	if (Out.GroundedWheels > 0)
	{
		Out.Force += Forward * (C.Thrust * C.Mass * FMath::Max(0.f, Throttle) * (1.f - SpeedRatio));
		// Les gaz effacent une part de la pente : une voiture arrêtée sur une rampe repart. Rien au-delà de 50°, réservé à l'élan.
		const FVector Slope = Ground.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector Climb = FVector::UpVector - Slope * Slope.Z;
		const float Climbing = FMath::Clamp((Climb | Forward) * Throttle * 10.f, 0.f, 1.f) * FMath::Clamp((Slope.Z - 0.64f) * 5.f, 0.f, 1.f);
		Out.Force += Climb * (C.ClimbAssist * Climbing * FMath::Lerp(C.Gravity, 1.f, Held) * 980.f * C.Mass * Out.GroundedWheels / 4.f);
		const float Yaw = Body.AngularVelocity | Up;
		// Plus l'arrière décroche, moins le lacet qui l'aggrave est admis : une glisse s'arrête d'elle-même vers 25°.
		const float Slipping = Controls.bHandbrake || Drift * SteerAngle > 0.f ? 0.f : FMath::Clamp((FMath::Abs(Drift) - 0.12f) / 0.3f, 0.f, 1.f);
		const float Asked = ForwardSpeed * FMath::Tan(FMath::DegreesToRadians(SteerAngle)) / (2.f * C.HalfWheelBase) * (1.f - Slipping);
		const float Excess = Yaw - FMath::Clamp(Yaw, FMath::Min(0.f, Asked), FMath::Max(0.f, Asked));
		Out.AngularAccel = Up * (-Excess * C.Stability * (Controls.bHandbrake ? 0.25f : 1.f) * Out.GroundedWheels / 4.f);
	}
	else
	{
		const FVector Right = Body.Rotation.GetRightVector();
		if (Controls.bRight)
		{
			// Couple vers la verticale, amorti ; l'axe avant sert de secours quand la voiture est exactement sur le toit.
			FVector Axis = Up ^ FVector::UpVector;
			Axis = Axis.IsNearlyZero(0.05f) ? Forward : Axis.GetSafeNormal();
			Out.AngularAccel = Axis * C.RightingAccel * (1.f - (Up | FVector::UpVector)) - Body.AngularVelocity * 6.f;
		}
		else
		{
			Out.AngularAccel = Right * -Throttle * C.AirControl * 0.5f + Up * SteerState * C.AirControl * 0.5f - Body.AngularVelocity * C.AirDamping;
		}
	}
	return Out;
}
