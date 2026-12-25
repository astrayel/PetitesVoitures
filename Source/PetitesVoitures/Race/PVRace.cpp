#include "Race/PVRace.h"

#include "Net/UnrealNetwork.h"

void APVRace::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APVRace, Phase);
	DOREPLIFETIME(APVRace, StartTime);
	DOREPLIFETIME(APVRace, Laps);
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
