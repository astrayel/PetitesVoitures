#include "Race/PVRoute.h"

/** Pente (30 degrés) au-delà de laquelle un tronçon est un looping ou une rampe de lancement. */
static constexpr double LaunchSlope = 0.5;

void FPVRoute::Build(const TArray<FVector>& Control)
{
	Points.Reset();
	Length = 0.f;
	const int32 Count = Control.Num();
	if (Count < 3)
	{
		return;
	}

	TArray<FVector> Dense;
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector& P0 = Control[(i + Count - 1) % Count];
		const FVector& P1 = Control[i];
		const FVector& P2 = Control[(i + 1) % Count];
		const FVector& P3 = Control[(i + 2) % Count];
		constexpr int32 Samples = 32;
		for (int32 s = 0; s < Samples; ++s)
		{
			Dense.Add(FMath::CubicInterp(P1, (P2 - P0) * 0.5, P2, (P3 - P1) * 0.5, double(s) / Samples));
		}
	}

	// Rééchantillonnage à pas constant : une distance devient un simple indice.
	double Total = 0.;
	for (int32 i = 0; i < Dense.Num(); ++i)
	{
		Total += FVector::Dist(Dense[i], Dense[(i + 1) % Dense.Num()]);
	}
	const int32 Steps = FMath::Max(3, FMath::RoundToInt32(Total / Step));
	double Walked = 0.;
	for (int32 i = 0; i < Dense.Num(); ++i)
	{
		const FVector& A = Dense[i];
		const FVector& B = Dense[(i + 1) % Dense.Num()];
		const double Segment = FVector::Dist(A, B);
		while (Points.Num() < Steps && Points.Num() * Total / Steps <= Walked + Segment)
		{
			Points.Add(FMath::Lerp(A, B, Segment > 0. ? (Points.Num() * Total / Steps - Walked) / Segment : 0.));
		}
		Walked += Segment;
	}
	Length = float(Total);
}

FVector FPVRoute::At(float Distance) const
{
	const float Index = FMath::Wrap(Distance, 0.f, Length) / Length * Points.Num();
	const int32 Low = FMath::FloorToInt32(Index);
	return FMath::Lerp(Points[Low % Points.Num()], Points[(Low + 1) % Points.Num()], Index - Low);
}

FVector FPVRoute::Direction(float Distance) const
{
	return (At(Distance + Step) - At(Distance - Step)).GetSafeNormal();
}

float FPVRoute::Locate(const FVector& Location, float Hint, float Window) const
{
	float Best = Hint;
	double BestDistance = TNumericLimits<double>::Max();
	const float Fine = Step * 0.25f;
	for (float Offset = -Window; Offset <= Window; Offset += Fine)
	{
		const double Distance = FVector::DistSquared(At(Hint + Offset), Location);
		if (Distance < BestDistance)
		{
			BestDistance = Distance;
			Best = Hint + Offset;
		}
	}
	return FMath::Wrap(Best, 0.f, Length);
}

bool FPVRoute::IsSteep(float Distance, float Margin) const
{
	return FMath::Abs(Direction(Distance).Z) > LaunchSlope || (Margin > 0.f && (IsSteep(Distance - Margin) || IsSteep(Distance + Margin)));
}

float FPVRoute::Restart(float Distance) const
{
	// Looping ou rampe : il faut huit mètres de lancée, plaque d'accélération comprise.
	constexpr float RunUp = 800.f;
	float Flat = 0.f;
	for (float Back = Distance + RunUp; Back > Distance - Length; Back -= Step)
	{
		Flat = IsSteep(Back) ? 0.f : Flat + Step;
		if (Flat >= RunUp + 2.f * Step)
		{
			return Back + Step;
		}
	}
	return Distance;
}

float FPVRoute::Delta(float From, float To) const
{
	return FMath::Wrap(To - From, -Length * 0.5f, Length * 0.5f);
}

void FPVProgress::Update(const FPVRoute& Route, const FVector& Location)
{
	const float Before = float(FMath::Fmod(Total, double(Route.GetLength())));
	const float Now = Route.Locate(Location, Before, 150.f);
	Total += Route.Delta(Before, Now);
	Offset = float(FVector::Dist(Route.At(Now), Location));
}

/** Le braquage permis diminue avec la vitesse : il en faut une plus grande part pour le même écart. */
static float Aim(float Angle, float Speed)
{
	return FMath::Clamp(Angle * (2.f + Speed / 300.f), -1.f, 1.f);
}

FPVControls FPVAutopilot::Drive(const FPVRoute& Route, const FPVProgress& Progress, const FPVChassis& Chassis, const FTransform& Car, float Speed, double Now, float Skill)
{
	const float Here = float(Progress.Total);
	// Dans un looping, viser court : au-delà d'un quart de tour, le point visé repasse derrière la voiture.
	const bool bLooping = Route.IsSteep(Here, 80.f);
	const float Aimed = Here + (bLooping ? 80.f : 50.f + Speed * 0.22f);
	// Au départ chacun garde son couloir, puis rejoint la trajectoire en 10 m : sinon les deux files se percutent dès le feu vert.
	const FVector Right = (FVector::UpVector ^ Route.Direction(Here)).GetSafeNormal();
	const double Lane = ((Car.GetLocation() - Route.At(Here)) | Right) * FMath::GetMappedRangeValueClamped(FVector2D(100., 1000.), FVector2D(1., 0.), Progress.Total);
	const FVector Local = Car.InverseTransformPosition(Route.At(Aimed) + Right * FMath::Clamp(Lane, -55., 55.));

	// Vitesse admissible du virage le plus serré dans la distance de freinage : v² = adhérence x rayon.
	const float Grip = Chassis.GetCornering() * FMath::Lerp(0.36f, 0.68f, Skill);
	const float Braking = Chassis.GetBraking() * 0.7f;
	float Allowed = Chassis.TopSpeed * FMath::Lerp(0.5f, 1.f, Skill);
	bool bLaunch = false;
	for (float Ahead = 0.f; Ahead < 100.f + Speed * 0.6f; Ahead += 40.f)
	{
		// Une bosse, un looping se passent à fond : seuls comptent les virages qui les précèdent.
		bLaunch = Route.IsSteep(Here + Ahead);
		if (bLaunch) { break; }
		const double Turn = FMath::Asin(FMath::Min(1., FMath::Abs((Route.Direction(Here + Ahead) ^ Route.Direction(Here + Ahead + 60.f)).Z)));
		const float Corner = FMath::Sqrt(Grip * 60.f / FMath::Max(float(Turn), 0.02f));
		// En descente, la pesanteur se retranche du freinage.
		const float Slowing = FMath::Max(Braking + 980.f * FMath::Min(float(Route.Direction(Here + Ahead * 0.5f).Z), 0.f), 0.f);
		Allowed = FMath::Min(Allowed, FMath::Sqrt(Corner * Corner + 2.f * Slowing * Ahead));
	}
	if (!bLaunch)
	{
		// Même loi pour l'arc qui ramène à la trajectoire : une voiture au large lève le pied au lieu de tirer droit.
		Allowed = FMath::Min(Allowed, FMath::Max(200.f, FMath::Sqrt(Grip * float(Local.SizeSquared2D() / FMath::Max(2. * FMath::Abs(Local.Y), 1.)))));
	}

	FPVControls Out;
	Out.Steer = Aim(float(FMath::Atan2(Local.Y, Local.X)), Speed);
	Out.Throttle = FMath::Clamp((Allowed - Speed) / 80.f, -1.f, 1.f);
	Unstick(Out, Car, Speed, Now);
	return Out;
}

FPVControls FPVAutopilot::Reach(const FVector& Goal, const FTransform& Car, float Speed, double Now)
{
	const FVector Local = Car.InverseTransformPosition(Goal);
	const float Angle = float(FMath::Atan2(Local.Y, Local.X));
	FPVControls Out;
	Out.Steer = Aim(Angle, Speed);
	const float Distance = float(Local.Size2D());
	if (Distance < 130.f && FMath::Abs(Angle) > 1.1f)
	{
		// Cible à l'intérieur du cercle de braquage : reculer en contre-braquant.
		Out.Steer = -Out.Steer;
		Out.Throttle = -0.7f;
	}
	else
	{
		// D'autant plus lent qu'il faut tourner et que la cible est proche.
		const float Allowed = FMath::Abs(Angle) < 0.3f ? 1800.f : FMath::Max(220.f, Distance * 1.2f * (1.f - FMath::Abs(Angle) / PI));
		Out.Throttle = FMath::Clamp((Allowed - Speed) / 80.f, -1.f, 1.f);
	}
	Unstick(Out, Car, Speed, Now);
	return Out;
}

void FPVAutopilot::Unstick(FPVControls& Out, const FTransform& Car, float Speed, double Now)
{
	Out.bRight = Car.GetUnitAxis(EAxis::Z).Z < 0.3;

	// Bloquée plus d'une seconde contre un obstacle : marche arrière pendant 0,8 s. L'attente du départ, sans pilotage, ne compte pas.
	if (Speed > 40.f || Now - LastDriven > 0.5)
	{
		LastMoving = Now;
	}
	LastDriven = Now;
	if (Now - LastMoving > 1.)
	{
		ReverseUntil = Now + 0.8;
		LastMoving = ReverseUntil;
	}
	if (Now < ReverseUntil)
	{
		Out.Throttle = -0.8f;
		Out.Steer = -Out.Steer;
	}
}
