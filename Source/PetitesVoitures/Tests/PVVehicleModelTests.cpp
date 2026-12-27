#include "Misc/AutomationTest.h"
#include "PVData.h"
#include "Vehicle/PVLoadout.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	/** Intégrateur minimal sur sol plan passant par l'origine, pour juger le modèle sans moteur physique. */
	struct FFlatRig
	{
		FPVChassis Chassis;
		FPVBodyState Body;
		FPVStepResult Last;
		float Steer = 0.f;
		FVector Normal = FVector::UpVector;

		/** Pitch : pente montante, en degrés. */
		explicit FFlatRig(float Height = 8.f, float Pitch = 0.f)
		{
			Body.Rotation = FRotator(Pitch, 0.f, 0.f).Quaternion();
			Normal = Body.Rotation.GetUpVector();
			Body.Position = Normal * Height;
		}

		void Run(const FPVControls& Controls, float Seconds, float Dt = 1.f / 60.f)
		{
			const FVector E = Chassis.HalfExtent * 2.f;
			const FVector Inertia = FVector(E.Y * E.Y + E.Z * E.Z, E.X * E.X + E.Z * E.Z, E.X * E.X + E.Y * E.Y) * (Chassis.Inertia * Chassis.Mass / 12.f);
			for (float T = 0.f; T < Seconds; T += Dt)
			{
				Last = PVVehicleModel::Step(Chassis, Body, Controls, Dt, Steer,
					[this](const FVector& Start, const FVector& End, FPVGroundHit& Hit)
					{
						const float From = Start | Normal, To = End | Normal;
						if (From < 0.f || To > 0.f) { return false; }
						const float Alpha = From / (From - To);
						Hit.Normal = Normal;
						Hit.Point = FMath::Lerp(Start, End, Alpha);
						Hit.Distance = (End - Start).Size() * Alpha;
						return true;
					});
				Body.Velocity += (Last.Force / Chassis.Mass + FVector(0, 0, -980)) * Dt;
				const FVector Local = Body.Rotation.UnrotateVector(Last.Torque) / Inertia;
				Body.AngularVelocity += (Body.Rotation.RotateVector(Local) + Last.AngularAccel) * Dt;
				Body.Position += Body.Velocity * Dt;
				const float Angle = Body.AngularVelocity.Size() * Dt;
				if (Angle > UE_SMALL_NUMBER)
				{
					Body.Rotation = (FQuat(Body.AngularVelocity.GetSafeNormal(), Angle) * Body.Rotation).GetNormalized();
				}
			}
		}

		float UpZ() const { return Body.Rotation.GetUpVector().Z; }
	};
}

#define PV_TEST(Name) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPV##Name##Test, "PetitesVoitures.Vehicle." #Name, \
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter) \
	bool FPV##Name##Test::RunTest(const FString&)

PV_TEST(SettlesOnSuspension)
{
	FFlatRig Rig;
	Rig.Run({}, 3.f);
	TestEqual(TEXT("quatre roues au sol"), Rig.Last.GroundedWheels, 4);
	TestTrue(TEXT("vitesse nulle"), Rig.Body.Velocity.Size() < 1.f);
	TestEqual(TEXT("portance égale au poids"), Rig.Last.Force.Z, 1960.0, 20.0);
	return true;
}

PV_TEST(AcceleratesAndBrakes)
{
	FFlatRig Rig;
	Rig.Run({}, 1.f);
	FPVControls Controls;
	Controls.Throttle = 1.f;
	Rig.Run(Controls, 4.f);
	const float Speed = Rig.Body.Velocity.X;
	TestTrue(TEXT("vitesse utile en 4 s"), Speed > 900.f && Speed < Rig.Chassis.TopSpeed);
	TestTrue(TEXT("reste à plat"), Rig.UpZ() > 0.97f);
	Controls.Throttle = -1.f;
	Rig.Run(Controls, 1.f);
	TestTrue(TEXT("freine"), Rig.Body.Velocity.X < Speed * 0.4f);
	return true;
}

/** Relevé dans une course : arrêtée sur la rampe à 22° du centre commercial, la voiture mettait cinq secondes à remonter. */
PV_TEST(ClimbsFromStandstill)
{
	for (const FPVHandling& Handling : FPVHandling::All())
	{
		float Speeds[2];
		for (int32 i = 0; i < 2; ++i)
		{
			FFlatRig Rig(7.f, i * 22.f);
			Rig.Chassis.EngineForce = 1500.f;
			Handling.Apply(Rig.Chassis);
			Rig.Run({ .Throttle = 1.f }, 1.f);
			Speeds[i] = Rig.Body.Velocity | Rig.Body.Rotation.GetForwardVector();
		}
		TestTrue(FString::Printf(TEXT("%s : %.0f cm/s en côte, %.0f à plat"), Handling.Name, Speeds[1], Speeds[0]), Speeds[1] > 0.6f * Speeds[0]);
	}
	return true;
}

PV_TEST(TurnsRightWithoutRolling)
{
	FFlatRig Rig;
	Rig.Run({}, 1.f);
	FPVControls Controls;
	Controls.Throttle = 1.f;
	Rig.Run(Controls, 2.f);
	Controls.Steer = 1.f;
	Controls.Throttle = 0.4f;
	float MinUp = 1.f;
	for (int32 i = 0; i < 60; ++i)
	{
		Rig.Run(Controls, 1.f / 60.f);
		MinUp = FMath::Min(MinUp, Rig.UpZ());
	}
	TestTrue(TEXT("braquage à droite = lacet positif"), Rig.Body.AngularVelocity.Z > 0.5f);
	TestTrue(TEXT("pas de tonneau"), MinUp > 0.9f);
	return true;
}

/** Un coup de volant bref corrige la trajectoire, il ne lance pas de tête-à-queue. */
PV_TEST(ForgivesATap)
{
	for (const float Speed : { 300.f, 600.f, 1000.f, 1500.f })
	{
		FFlatRig Rig;
		Rig.Run({}, 1.f);
		Rig.Body.Velocity.X = Speed;
		Rig.Run({ .Steer = 1.f, .Throttle = 0.4f }, 0.1f);
		Rig.Run({ .Throttle = 0.4f }, 0.4f);
		const float Heading = Rig.Body.Rotation.Rotator().Yaw;
		TestTrue(*FString::Printf(TEXT("cap %.1f° à %.0f cm/s"), Heading, Speed), Heading > 0.3f && Heading < 9.f);
		TestTrue(TEXT("lacet éteint"), FMath::Abs(Rig.Body.AngularVelocity.Z) < 0.2f);
	}
	return true;
}

/** Chaque conduite freine plus fort qu'elle n'accélère et tourne à toute vitesse ; les mesures vont au journal. */
PV_TEST(Handlings)
{
	for (const FPVHandling& Handling : FPVHandling::All())
	{
		const auto Launch = [&](float Speed)
		{
			FFlatRig Rig;
			Handling.Apply(Rig.Chassis);
			Rig.Run({}, 1.f);
			Rig.Body.Velocity.X = Speed;
			return Rig;
		};
		const auto Until = [](FFlatRig& Rig, const FPVControls& Controls, TFunctionRef<bool(float)> Done)
		{
			float Time = 0.f;
			while (!Done(Rig.Body.Velocity.X) && Time < 10.f) { Rig.Run(Controls, 1.f / 60.f); Time += 1.f / 60.f; }
			return Time;
		};
		FFlatRig Rig = Launch(0.f);
		const float Gain = Until(Rig, { .Throttle = 1.f }, [](float Speed) { return Speed >= 800.f; });
		Rig = Launch(800.f);
		const float Start = Rig.Body.Position.X;
		const float Stop = Until(Rig, { .Throttle = -1.f }, [](float Speed) { return Speed <= 30.f; });
		FString Text = FString::Printf(TEXT("%s : 0-8 m/s %.2f s, 8-0 %.2f s en %.0f cm"), Handling.Name, Gain, Stop, Rig.Body.Position.X - Start);
		TestTrue(*(Text + TEXT(" : freine plus fort")), Stop < Gain);
		for (const float Speed : { 400.f, 800.f, 1200.f })
		{
			Rig = Launch(Speed);
			Rig.Run({ .Steer = 1.f, .Throttle = 0.5f }, 1.f);
			Text += FString::Printf(TEXT(", %.0f° en 1 s à %.0f"), Rig.Body.Rotation.Rotator().Yaw, Speed / 100.f);
			TestTrue(TEXT("reste sur ses roues"), Rig.UpZ() > 0.9f);
		}
		AddInfo(Text);
	}
	return true;
}

PV_TEST(RightsItself)
{
	FFlatRig Rig(400.f);
	Rig.Body.Rotation = FQuat(FVector::ForwardVector, PI);
	FPVControls Controls;
	Controls.bRight = true;
	Rig.Run(Controls, 0.8f);
	TestTrue(TEXT("revient sur ses roues en l'air"), Rig.UpZ() > 0.8f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPVWheelSpeedTest, "PetitesVoitures.Vehicle.WheelSpeed",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)
bool FPVWheelSpeedTest::RunTest(const FString&)
{
	FFlatRig Rig;
	Rig.Run({}, 2.f);
	TestTrue(TEXT("Roue immobile à l'arrêt"), FMath::Abs(Rig.Last.WheelSpeed[0]) < 0.1f);
	Rig.Run({ .Throttle = 1.f }, 1.f);
	TestEqual(TEXT("Roulement sans glissement"), Rig.Last.WheelSpeed[2], float(Rig.Body.Velocity.X), 30.f);
	Rig.Run({ .bHandbrake = true }, 0.1f);
	TestEqual(TEXT("Roue arrière bloquée"), Rig.Last.WheelSpeed[2], 0.f);
	TestTrue(TEXT("Roue avant libre"), Rig.Last.WheelSpeed[0] > 100.f);
	return true;
}

/** Chaque voiture du catalogue tient sur sa suspension, avance et tourne sans se renverser. */
PV_TEST(Catalog)
{
	const TArray<FName> Ids = PVData::List(TEXT("Cars"));
	TestTrue(TEXT("Au moins 50 voitures"), Ids.Num() >= 50);
	for (const FName Id : Ids)
	{
		FPVCarData Data;
		if (!TestTrue(*(Id.ToString() + TEXT(" se charge")), PVData::Load(TEXT("Cars"), Id, Data)))
		{
			continue;
		}
		for (const int8 Extreme : { int8(-5), int8(5) })
		{
			FPVLoadout Loadout;
			Loadout.Gearing = Loadout.Stiffness = Loadout.Balance = Extreme;
			FFlatRig Rig;
			Rig.Chassis = Loadout.Tune(Data.Chassis);
			FPVControls Controls;
			Rig.Run(Controls, 1.f);
			Controls.Throttle = 1.f;
			Rig.Run(Controls, 3.f);
			TestTrue(*(Id.ToString() + TEXT(" avance")), Rig.Body.Velocity.Size() > 700.f);
			Controls.Steer = 1.f;
			Rig.Run(Controls, 2.f);
			TestTrue(*(Id.ToString() + TEXT(" reste sur ses roues")), Rig.UpZ() > 0.8f);
		}
	}

	FPVLoadout Choice;
	Choice.Car = TEXT("shark");
	Choice.Paint = FColor(12, 34, 56, 255);
	Choice.Gearing = 3;
	Choice.Balance = -2;
	TestEqual(TEXT("Aller-retour texte"), FPVLoadout::FromText(Choice.ToText()).ToText(), Choice.ToText());
	TestTrue(TEXT("Réglages reçus bornés"), FPVLoadout::FromText(TEXT("shark,,0,0,0,9,99,-99,0")).Gearing == 5);
	return true;
}

#endif
