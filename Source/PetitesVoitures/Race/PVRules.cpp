#include "Race/PVRules.h"

#include "Circuit/PVCircuit.h"
#include "Circuit/PVProp.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/PVGameMode.h"
#include "Race/PVBot.h"
#include "Vehicle/PVCar.h"

namespace
{
	constexpr float DerbyTime = 180.f, FlagTime = 300.f;
	/** Variation de vitesse, cm/s, à partir de laquelle un choc compte. */
	constexpr float CrashThreshold = 90.f;

	/** Place face au centre d'une arène, sur la boucle du circuit. */
	FTransform Facing(const FPVRoute& Route, float At, double& OutTotal)
	{
		OutTotal = At;
		const FVector Here = Route.At(At);
		const FVector Centre = (Here + Route.At(At + Route.GetLength() * 0.5f)) * 0.5;
		return FTransform((Centre - Here).GetSafeNormal2D().Rotation(), Here + FVector(0., 0., 12.));
	}
}

UPVRules* UPVRules::Create(APVGameMode& Mode, EPVMode Kind)
{
	const auto Class = [Kind]() -> UClass*
	{
		switch (Kind)
		{
		case EPVMode::Elimination: return UPVElimination::StaticClass();
		case EPVMode::Derby: return UPVDerby::StaticClass();
		case EPVMode::Items: return UPVItemRace::StaticClass();
		case EPVMode::Surprise: return UPVSurpriseRace::StaticClass();
		case EPVMode::Flag: return UPVCaptureFlag::StaticClass();
		case EPVMode::TimeTrial: return UPVTimeTrial::StaticClass();
		default: return UPVRules::StaticClass();
		}
	};
	return NewObject<UPVRules>(&Mode, Class());
}

APVGameMode& UPVRules::GetMode() const { return *CastChecked<APVGameMode>(GetOuter()); }
APVRace& UPVRules::GetRace() const { return *GetMode().GetGameState<APVRace>(); }
const APVCircuit& UPVRules::GetCircuit() const { return GetMode().GetCircuit(); }
FTransform UPVRules::GetSlot(int32 Slot, double& OutTotal) const { return GetCircuit().GetGridSlot(Slot, OutTotal); }

TArray<APVRacer*> UPVRules::GetRacers(bool bActiveOnly) const
{
	TArray<APVRacer*> Out;
	for (APlayerState* Player : GetRace().PlayerArray)
	{
		if (APVRacer* Racer = Cast<APVRacer>(Player); Racer && (Racer->GetPawn() || Racer->bOut) && !(bActiveOnly && Racer->bOut))
		{
			Out.Add(Racer);
		}
	}
	return Out;
}

bool UPVRules::IsAhead(const APVRacer& A, const APVRacer& B) const
{
	const bool bA = A.FinishTime > 0.f, bB = B.FinishTime > 0.f;
	return bA != bB ? bA : bA ? A.FinishTime < B.FinishTime : A.Travelled > B.Travelled;
}

bool UPVRules::IsOver() const
{
	const TArray<APVRacer*> Racers = GetRacers(true);
	return Racers.Num() && !Racers.ContainsByPredicate([](const APVRacer* Racer) { return Racer->FinishTime <= 0.f; });
}

void UPVRules::Eliminate(APVRacer& Racer, bool bKeepWreck)
{
	Racer.bOut = true;
	Racer.FinishTime = float(GetRace().GetElapsed());
	if (APawn* Pawn = bKeepWreck ? nullptr : Racer.GetPawn())
	{
		Pawn->Destroy();
	}
}

void UPVRules::Send(const APVRacer& Racer, const FVector& Goal)
{
	if (APVBot* Bot = Racer.GetPawn() ? Racer.GetPawn()->GetController<APVBot>() : nullptr)
	{
		Bot->Goal = Goal;
	}
}

void UPVRules::SpawnPickups(bool bSurprise)
{
	const FPVRoute& Route = GetCircuit().GetRoute();
	const int32 Rows = FMath::Max(3, FMath::RoundToInt32(Route.GetLength() / 1300.f));
	for (int32 i = 0; i < Rows; ++i)
	{
		const float At = Route.GetLength() * (i + 0.5f) / Rows;
		const FVector Side = FVector::UpVector ^ Route.Direction(At);
		for (const double Offset : { -50., 0., 50. })
		{
			GetWorld()->SpawnActor<APVPickup>(Route.At(At) + Side * Offset + FVector(0., 0., 4.), FRotator::ZeroRotator)->bSurprise = bSurprise;
		}
	}
}

void UPVRules::DriveItems()
{
	const double Now = GetWorld()->GetTimeSeconds();
	for (APVRacer* Racer : GetRacers(true))
	{
		APVBot* Bot = Racer->GetPawn() ? Racer->GetPawn()->GetController<APVBot>() : nullptr;
		if (!Bot || Racer->Item == EPVItem::None)
		{
			continue;
		}
		if (Bot->UseItemAt <= 0.)
		{
			Bot->UseItemAt = Now + FMath::FRandRange(1., 5.);
		}
		else if (Now > Bot->UseItemAt)
		{
			Bot->UseItemAt = 0.;
			UseItem(*Racer->GetPawn<APVCar>());
		}
	}
}

void UPVRules::UseItem(APVCar& Car)
{
	APVRacer* Racer = Car.GetPlayerState<APVRacer>();
	if (!Racer || Racer->bOut || !GetRace().IsRunning())
	{
		return;
	}
	const FVector Behind = Car.GetActorLocation() - Car.GetActorForwardVector() * 40.;
	switch (Racer->Item)
	{
	case EPVItem::Boost: Car.Affect(EPVEffect::Boost, 1.8f); break;
	case EPVItem::Shield: Car.Affect(EPVEffect::Shield, 7.f); break;
	case EPVItem::Rocket: APVRocket::Launch(Car); break;
	case EPVItem::Oil: APVPuddle::Drop(Car); break;
	case EPVItem::Marbles:
		Car.Announce(TEXT("marbles"));
		for (int32 i = 0; i < 7; ++i)
		{
			static const FName Colours[] = { TEXT("Painted_Red"), TEXT("Team_Blue"), TEXT("Marble") };
			FPVPiece Marble;
			Marble.Mesh = TEXT("Sphere");
			Marble.Material = Colours[i % 3];
			Marble.At = Behind + Car.GetActorRightVector() * ((i - 3) * 9.) + FVector(0., 0., 3.);
			Marble.Size = FVector(5.);
			Marble.Mass = 0.18f;
			APVProp::Spawn(*GetWorld(), Marble);
		}
		break;
	case EPVItem::Pulse:
		Car.Announce(TEXT("pulse"));
		for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
		{
			if (*It != &Car && FVector::Dist(It->GetActorLocation(), Car.GetActorLocation()) < 380.)
			{
				It->Affect(EPVEffect::Stunned, 1.6f);
			}
		}
		break;
	default: return;
	}
	Racer->Item = EPVItem::None;
}

void UPVElimination::Begin()
{
	GetRace().Laps = 99;
	GetRace().Deadline = GetMode().GetCutPeriod() * 1.5f;
}

void UPVElimination::Tick(float DeltaTime)
{
	const TArray<APVRacer*> Active = GetRacers(true);
	if (GetRace().GetElapsed() >= GetRace().Deadline && Active.Num() > 1)
	{
		GetRace().Deadline += GetMode().GetCutPeriod();
		Eliminate(**Algo::MaxElementBy(Active, &APVRacer::Rank), false);
	}
}

bool UPVElimination::IsAhead(const APVRacer& A, const APVRacer& B) const
{
	return A.bOut != B.bOut ? B.bOut : A.bOut ? A.FinishTime > B.FinishTime : A.Travelled > B.Travelled;
}

bool UPVElimination::IsOver() const
{
	return GetRacers(false).Num() > 1 && GetRacers(true).Num() <= 1;
}

void UPVDerby::Begin()
{
	GetRace().Laps = 99;
	GetRace().Deadline = DerbyTime;
}

FTransform UPVDerby::GetSlot(int32 Slot, double& OutTotal) const
{
	const FPVRoute& Route = GetCircuit().GetRoute();
	// Pas de 5 douzièmes : quel que soit leur nombre, les voitures se répartissent autour de l'arène.
	return Facing(Route, Route.GetLength() * float(Slot * 5 % 12) / 12.f, OutTotal);
}

void UPVDerby::Tick(float DeltaTime)
{
	const TArray<APVRacer*> Active = GetRacers(true);
	for (APVRacer* Racer : Active)
	{
		const APVRacer* const* Prey = Algo::MinElementBy(Active, [Racer](const APVRacer* Other)
		{
			return Other == Racer ? MAX_dbl : FVector::DistSquared(Other->GetPawn()->GetActorLocation(), Racer->GetPawn()->GetActorLocation());
		});
		if (Prey && *Prey != Racer)
		{
			// Vise où la cible sera, pas où elle est.
			const APawn* Target = (*Prey)->GetPawn();
			Send(*Racer, Target->GetActorLocation() + Target->GetVelocity() * 0.25);
		}
	}
	if (GetRace().GetElapsed() >= GetRace().Deadline)
	{
		for (APVRacer* Racer : Active)
		{
			if (Racer->Rank > 1) { Eliminate(*Racer, true); }
		}
	}
}

void UPVDerby::Crash(APVCar& Car, APVCar* Other, const FVector& Impulse, const FVector& Point)
{
	APVRacer* Racer = Car.GetPlayerState<APVRacer>();
	const float Shock = float(Impulse.Size()) / Car.GetMass();
	if (!Racer || Racer->bOut || Shock < CrashThreshold || !GetRace().IsRunning())
	{
		return;
	}
	const bool bFront = Car.GetActorTransform().InverseTransformPosition(Point).X > 14.;
	const float Damage = (Shock - CrashThreshold) * (Other ? 0.035f : 0.01f) * (bFront ? 0.35f : 1.f);
	Racer->Health = FMath::Max(0.f, Racer->Health - Damage);
	if (Racer->Health <= 0.f)
	{
		if (APVRacer* Winner = Other ? Other->GetPlayerState<APVRacer>() : nullptr)
		{
			++Winner->Points;
		}
		Car.Knock(FVector(0., 0., 260.), 6.f);
		Eliminate(*Racer, true);
	}
}

bool UPVDerby::IsAhead(const APVRacer& A, const APVRacer& B) const
{
	return A.bOut != B.bOut ? B.bOut : A.bOut && A.FinishTime != B.FinishTime ? A.FinishTime > B.FinishTime
		: A.Points != B.Points ? A.Points > B.Points : A.Health > B.Health;
}

void UPVTimeTrial::Begin()
{
	GetRace().Laps = 99;
}

bool UPVTimeTrial::IsAhead(const APVRacer& A, const APVRacer& B) const
{
	const auto Best = [](const APVRacer& Racer) { return Racer.BestLap > 0.f ? Racer.BestLap : MAX_flt; };
	return Best(A) != Best(B) ? Best(A) < Best(B) : A.Travelled > B.Travelled;
}

void UPVCaptureFlag::Begin()
{
	GetRace().Deadline = FlagTime;
	const FPVRoute& Route = GetCircuit().GetRoute();
	for (uint8 Team = 0; Team < 2; ++Team)
	{
		Flags[Team] = GetWorld()->SpawnActor<APVFlag>();
		Flags[Team]->Plant(Team, Route.At(Route.GetLength() * 0.5f * Team));
	}
	SpawnPickups(false);
}

FTransform UPVCaptureFlag::GetSlot(int32 Slot, double& OutTotal) const
{
	const FPVRoute& Route = GetCircuit().GetRoute();
	const int32 Row = Slot / 2 + 1;
	return Facing(Route, Route.GetLength() * 0.5f * (Slot % 2) + (Row % 2 ? 1.f : -1.f) * ((Row + 1) / 2) * 60.f, OutTotal);
}

void UPVCaptureFlag::Tick(float DeltaTime)
{
	DriveItems();
	APVRace& Race = GetRace();
	for (int32 Team = 0; Team < 2; ++Team)
	{
		// Flags[Team] est pris par l'autre équipe, qui doit le rapporter à sa propre base.
		APVFlag& Taken = *Flags[Team];
		const APVFlag& Own = *Flags[1 - Team];
		APVCar* Carrier = Taken.GetCarrier();
		if (Carrier && Own.IsHome() && FVector::Dist2D(Carrier->GetActorLocation(), Own.GetHome()) < 55.)
		{
			++(Team ? Race.RedScore : Race.BlueScore);
			++Carrier->GetPlayerState<APVRacer>()->Points;
			Carrier->Announce(TEXT("flag"));
			Taken.Return();
		}
	}
	for (const APVRacer* Racer : GetRacers(true))
	{
		const APVFlag& Own = *Flags[Racer->Team];
		const APVFlag& Enemy = *Flags[1 - Racer->Team];
		const bool bGuard = Racer->GetPlayerId() % 3 == 0;
		const AActor* Target = Enemy.GetCarrier() == Racer->GetPawn() ? nullptr : !Own.IsHome() && (bGuard || Enemy.GetCarrier()) ? &Own : &Enemy;
		Send(*Racer, Target ? Target->GetActorLocation() : Own.GetHome());
	}
}

void UPVCaptureFlag::Crash(APVCar& Car, APVCar* Other, const FVector& Impulse, const FVector& Point)
{
	if (Other && Impulse.Size() / Car.GetMass() > CrashThreshold * 2.f)
	{
		for (APVFlag* Flag : Flags)
		{
			if (Flag && Flag->GetCarrier() == &Car && Other->GetPlayerState<APVRacer>()->Team != Car.GetPlayerState<APVRacer>()->Team)
			{
				Flag->Drop();
			}
		}
	}
}

bool UPVCaptureFlag::IsAhead(const APVRacer& A, const APVRacer& B) const
{
	const auto TeamPoints = [this](const APVRacer& Racer) { return Racer.Team ? GetRace().BlueScore : GetRace().RedScore; };
	return TeamPoints(A) != TeamPoints(B) ? TeamPoints(A) > TeamPoints(B) : A.Team != B.Team ? A.Team < B.Team : A.Points > B.Points;
}

bool UPVCaptureFlag::IsOver() const
{
	const APVRace& Race = GetRace();
	return FMath::Max(Race.RedScore, Race.BlueScore) >= Race.Laps || Race.GetElapsed() >= Race.Deadline;
}
