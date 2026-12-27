#include "Vehicle/PVLoadout.h"

TConstArrayView<FPVHandling> FPVHandling::All()
{
	// Classique 99, choisie par Renaud : grandeurs documentées de Re-Volt (1 unité = 5 mm). Pesanteur 1,12 g, pneus à 1,5, caisse sans rebond,
	// inertie de roulis double de la nôtre, rotations freinées en vol. L'affinée allonge la pointe pour les longues pistes, tourne mieux à pleine
	// vitesse, mais adoucit ce qu'il trouvait brutal : couple, freinage et lacet à basse vitesse ; la première version reste là pour comparer.
	static const FPVHandling Handlings[] = {
		// nom                          pesanteur  pointe  moteur  frein  adhérence  lacet  volant  inertie  rebond  air
		{ TEXT("Classique 99"),           1.15f,   0.82f,  0.66f,  1.3f,  1.24f,     0.97f, 0.7f,   1.9f,    0.f,    3.f },
		{ TEXT("Classique 99, origine"),  1.12f,   0.72f,  0.70f,  1.45f, 1.15f,     1.10f, 0.65f,  1.8f,    0.f,    3.f } };
	return Handlings;
}

void FPVHandling::Apply(FPVChassis& Chassis) const
{
	Chassis.Gravity = Gravity;
	// Même enfoncement et même amortissement relatif sous une autre pesanteur.
	Chassis.SpringStiffness *= Gravity;
	Chassis.SpringDamping *= FMath::Sqrt(Gravity);
	Chassis.TopSpeed *= TopSpeed;
	Chassis.EngineForce *= Engine;
	Chassis.BrakeForce *= Brake;
	Chassis.GripFront *= Grip;
	Chassis.GripRear *= Grip;
	Chassis.TurnRate *= TurnRate;
	Chassis.SteerRate *= SteerRate;
	Chassis.Inertia = Inertia;
	Chassis.Bounce = Bounce;
	Chassis.AirDamping = AirDamping;
}

FString FPVLoadout::ToText() const
{
	return FString::Printf(TEXT("%s,%s,%s,%s,%s,%d,%d,%d,%d"), *Car.ToString(), Wheel.IsNone() ? TEXT("") : *Wheel.ToString(),
		*Paint.ToHex(), *Rim.ToHex(), *Glow.ToHex(), int32(Finish), Gearing, Stiffness, Balance);
}

FPVLoadout FPVLoadout::FromText(const FString& Text)
{
	FPVLoadout Out;
	TArray<FString> Parts;
	if (Text.Len() > 200 || Text.ParseIntoArray(Parts, TEXT(","), false) != 9)
	{
		return Out;
	}
	const auto Setting = [&](int32 i) { return int8(FMath::Clamp(FCString::Atoi(*Parts[i]), -5, 5)); };
	Out.Car = *Parts[0];
	Out.Wheel = *Parts[1];
	Out.Paint = FColor::FromHex(Parts[2]);
	Out.Rim = FColor::FromHex(Parts[3]);
	Out.Glow = FColor::FromHex(Parts[4]);
	Out.Finish = EPVFinish(FMath::Clamp(FCString::Atoi(*Parts[5]), 0, int32(EPVFinish::Chrome)));
	Out.Gearing = Setting(6);
	Out.Stiffness = Setting(7);
	Out.Balance = Setting(8);
	return Out;
}

FPVChassis FPVLoadout::Tune(const FPVChassis& Stock) const
{
	FPVChassis Out = Stock;
	Out.TopSpeed *= 1.f + 0.02f * Gearing;
	Out.EngineForce *= 1.f - 0.025f * Gearing;
	// L'amortissement suit la racine de la raideur : le taux d'amortissement reste celui de la fiche.
	Out.SpringStiffness *= 1.f + 0.06f * Stiffness;
	Out.SpringDamping *= FMath::Sqrt(1.f + 0.06f * Stiffness);
	Out.GripFront *= 1.f + 0.008f * Balance;
	Out.GripRear *= 1.f - 0.008f * Balance;
	return Out;
}

void FPVLoadout::Apply(EPVEffect Effect, FPVChassis& Chassis)
{
	const auto Scale = [&Chassis](float Engine, float Top, float Grip)
	{
		Chassis.EngineForce *= Engine;
		Chassis.TopSpeed *= Top;
		Chassis.GripFront *= Grip;
		Chassis.GripRear *= Grip;
	};
	switch (Effect)
	{
	case EPVEffect::Boost: Scale(1.5f, 1.5f, 1.15f); Chassis.Thrust = 2600.f; break;
	case EPVEffect::Grip: Scale(1.1f, 1.f, 1.35f); break;
	case EPVEffect::Slick: Scale(0.8f, 1.f, 0.3f); break;
	case EPVEffect::Slow: Scale(0.55f, 0.55f, 1.f); break;
	case EPVEffect::Mirror: Chassis.MaxSteer *= -1.f; break;
	case EPVEffect::Stunned: Scale(0.f, 1.f, 0.8f); break;
	default: break;
	}
}
