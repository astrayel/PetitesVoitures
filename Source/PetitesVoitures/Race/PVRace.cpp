#include "Race/PVRace.h"

#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "Vehicle/PVCar.h"

void APVRace::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APVRace, Mode);
	DOREPLIFETIME(APVRace, Phase);
	DOREPLIFETIME(APVRace, StartTime);
	DOREPLIFETIME(APVRace, Laps);
	DOREPLIFETIME(APVRace, Deadline);
	DOREPLIFETIME(APVRace, RedScore);
	DOREPLIFETIME(APVRace, BlueScore);
	DOREPLIFETIME(APVRace, Handling);
}

void APVRace::SetHandling(int32 Index)
{
	Handling = uint8(FMath::Clamp(Index, 0, FPVHandling::All().Num() - 1));
	RefreshCars();
}

void APVRace::RefreshCars()
{
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		It->UpdateChassis();
	}
}

void APVRacer::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APVRacer, Lap);
	DOREPLIFETIME(APVRacer, Rank);
	DOREPLIFETIME(APVRacer, BestLap);
	DOREPLIFETIME(APVRacer, LastLap);
	DOREPLIFETIME(APVRacer, FinishTime);
	DOREPLIFETIME(APVRacer, Travelled);
	DOREPLIFETIME(APVRacer, bOut);
	DOREPLIFETIME(APVRacer, Item);
	DOREPLIFETIME(APVRacer, Health);
	DOREPLIFETIME(APVRacer, Points);
	DOREPLIFETIME(APVRacer, Team);
}

void APVRacer::CompleteLaps(int32 Laps, const APVRace& Race)
{
	if (Laps <= Lap || FinishTime > 0.f)
	{
		return;
	}
	const double Now = Race.GetServerWorldTimeSeconds();
	if (Lap >= 0)
	{
		LastLap = float(Now - LapStart);
		BestLap = BestLap > 0.f ? FMath::Min(BestLap, LastLap) : LastLap;
	}
	LapStart = Now;
	Lap = int8(Laps);
	if (Lap >= Race.Laps)
	{
		FinishTime = float(Now - Race.StartTime);
	}
}
