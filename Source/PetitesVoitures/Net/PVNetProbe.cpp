#include "Net/PVNetProbe.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "PetitesVoitures.h"
#include "Race/PVRace.h"
#include "UnrealClient.h"
#include "Vehicle/PVCar.h"

bool UPVNetProbe::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && FParse::Param(FCommandLine::Get(), TEXT("PVProbe"));
}

TStatId UPVNetProbe::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPVNetProbe, STATGROUP_Tickables);
}

void UPVNetProbe::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		const FTrack Now{ It->GetActorLocation(), It->GetVelocity() };
		if (const FTrack* Before = Tracks.Find(*It))
		{
			const FVector Expected = Before->Location + (Before->Velocity + Now.Velocity) * 0.5f * DeltaTime;
			(It->IsLocallyControlled() ? OwnJumps : RemoteJumps).Add(FVector::Dist(Expected, Now.Location));
		}
		Tracks.Add(*It, Now);
	}

	// -PVShot=<secondes> : capture périodique dans Saved/Screenshots, pour contrôler le rendu sans écran.
	float ShotPeriod = 0.f;
	if (FParse::Value(FCommandLine::Get(), TEXT("PVShot="), ShotPeriod) && (SinceShot += DeltaTime) >= ShotPeriod)
	{
		SinceShot = 0.f;
		FScreenshotRequest::RequestScreenshot(false);
	}

	Elapsed += DeltaTime;
	if (Elapsed >= 10.f)
	{
		Report();
		Elapsed = 0.f;
	}
}

void UPVNetProbe::Report()
{
	const auto Percentiles = [](TArray<float>& Values)
	{
		if (Values.IsEmpty()) { return FString(TEXT("n=0")); }
		Values.Sort();
		const auto At = [&](float Q) { return Values[FMath::Min(Values.Num() - 1, int32(Values.Num() * Q))]; };
		const FString Text = FString::Printf(TEXT("n=%d p50=%.2f p95=%.2f p99=%.2f max=%.2f"), Values.Num(), At(0.5f), At(0.95f), At(0.99f), Values.Last());
		Values.Reset();
		return Text;
	};

	int32 Cars = 0, Upright = 0, Resim = 0;
	float Speed = 0.f;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		++Cars;
		const APVRacer* Racer = It->GetPlayerState<APVRacer>();
		Upright += It->GetActorUpVector().Z > 0.5f;
		Resim += It->GetResimulatedSteps();
		Speed += It->GetVelocity().Size();
		UE_LOG(LogPV, Display, TEXT("PVCAR t=%.1f %s loc=%s v=%.2f lap=%d rank=%d best=%.2f total=%.0f offset=%.0f wheels=%d resim=%d inputs=%d"), GetWorld()->GetTimeSeconds(),
			Racer ? *Racer->GetPlayerName() : TEXT("?"), *It->GetActorLocation().ToCompactString(), It->GetVelocity().Size(),
			Racer ? Racer->Lap : -1, Racer ? Racer->Rank : 0, Racer ? Racer->BestLap : 0.f, It->GetProgress().Total, It->GetProgress().Offset, It->GetGroundedWheels(),
			It->GetResimulatedSteps(), It->GetAppliedInputs());
	}
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const float Ping = Player && Player->PlayerState ? Player->PlayerState->GetPingInMilliseconds() : 0.f;
	UE_LOG(LogPV, Display, TEXT("PVNET mode=%d ping=%.0fms cars=%d upright=%d speed=%.0f resim=%d own[%s] remote[%s]"),
		int32(GetWorld()->GetNetMode()), Ping, Cars, Upright, Cars ? Speed / Cars : 0.f, Resim, *Percentiles(OwnJumps), *Percentiles(RemoteJumps));
}
