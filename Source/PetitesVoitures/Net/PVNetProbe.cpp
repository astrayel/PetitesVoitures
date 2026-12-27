#include "Net/PVNetProbe.h"

#include "Algo/Count.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Circuit/PVCircuit.h"
#include "Circuit/PVProp.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "PetitesVoitures.h"
#include "RHI.h"
#include "Race/PVRace.h"
#include "TimerManager.h"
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

	// -PVShot=<secondes> : capture périodique dans Saved/Screenshots, pour contrôler le rendu sans écran ; avec -PVTour, douze vues réparties sur le circuit, ou les écrans du menu ; avec -PVPhoto, chaque voiture de près, une par capture.
	float ShotPeriod = 0.f;
	if (FParse::Value(FCommandLine::Get(), TEXT("PVShot="), ShotPeriod) && (SinceShot += DeltaTime) >= ShotPeriod)
	{
		SinceShot = 0.f;
		FScreenshotRequest::RequestScreenshot(true);
		if (FParse::Param(FCommandLine::Get(), TEXT("PVTour")))
		{
			// La vue suivante est posée dès l'image d'après, ce qui laisse toute la période à l'éclairage pour se stabiliser.
			GetWorld()->GetTimerManager().SetTimerForNextTick(this, &UPVNetProbe::NextView);
		}
		else
		{
			GetWorld()->GetTimerManager().SetTimerForNextTick([this] { ++View; });
		}
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("PVPhoto")))
	{
		FollowCar();
	}

	Elapsed += DeltaTime;
	FrameTimes.Add(DeltaTime * 1000.f);
	GpuTimes.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
	if (Elapsed >= 10.f)
	{
		const int32 Hitches = Algo::CountIf(FrameTimes, [](float Time) { return Time > 33.4f; });
		const float Rate = FrameTimes.Num() / Elapsed;
		UE_LOG(LogPV, Display, TEXT("PVFPS %.1f image[%s] gpu[%s] saccades=%d"), Rate, *Percentiles(FrameTimes), *Percentiles(GpuTimes), Hitches);
		Report();
		Elapsed = 0.f;
	}
}

bool UPVNetProbe::TakeCamera(float Fov)
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Player && !Tour)
	{
		Tour = GetWorld()->SpawnActor<ACameraActor>();
		Tour->GetCameraComponent()->SetFieldOfView(Fov);
		Tour->GetCameraComponent()->bConstrainAspectRatio = false;
	}
	// Prendre le volant rend la vue à la voiture.
	if (Player && Player->GetViewTarget() != Tour)
	{
		Player->SetViewTarget(Tour);
	}
	return Tour != nullptr;
}

void UPVNetProbe::FollowCar()
{
	TArray<APVCar*> Cars;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		Cars.Add(*It);
	}
	if (Cars.IsEmpty() || !TakeCamera(40.f))
	{
		return;
	}
	static const FVector Sides[] = { { 52., -46., 24. }, { -56., -42., 26. }, { 58., 40., 16. } };
	const FTransform Place(FRotator(0., Cars[View % Cars.Num()]->GetActorRotation().Yaw, 0.), Cars[View % Cars.Num()]->GetActorLocation());
	const FVector Eye = Place.TransformPosition(Sides[View % UE_ARRAY_COUNT(Sides)]);
	Tour->SetActorLocationAndRotation(Eye, (Place.GetLocation() - Eye).Rotation());
}

void UPVNetProbe::NextView()
{
	const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
	if (!Circuit || !Circuit->GetRoute().IsValid() || !TakeCamera(85.f))
	{
		return;
	}
	const float Here = View++ * Circuit->GetRoute().GetLength() / 12.f;
	const FVector Eye = Circuit->GetRoute().At(Here) + FVector(0., 0., 75.);
	Tour->SetActorLocationAndRotation(Eye, (Circuit->GetRoute().At(Here + 220.f) + FVector(0., 0., 35.) - Eye).Rotation());
}

FString UPVNetProbe::Percentiles(TArray<float>& Values)
{
	if (Values.IsEmpty()) { return TEXT("n=0"); }
	Values.Sort();
	const auto At = [&](float Q) { return Values[FMath::Min(Values.Num() - 1, int32(Values.Num() * Q))]; };
	const FString Text = FString::Printf(TEXT("n=%d p50=%.2f p95=%.2f p99=%.2f max=%.2f"), Values.Num(), At(0.5f), At(0.95f), At(0.99f), Values.Last());
	Values.Reset();
	return Text;
}

void UPVNetProbe::Report()
{
	int32 Cars = 0, Upright = 0, Resim = 0;
	float Speed = 0.f;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		++Cars;
		const APVRacer* Racer = It->GetPlayerState<APVRacer>();
		Upright += It->GetActorUpVector().Z > 0.5f;
		Resim += It->GetResimulatedSteps();
		Speed += It->GetVelocity().Size();
		FHitResult Under;
		const FVector At = It->GetActorLocation();
		GetWorld()->LineTraceSingleByChannel(Under, At + FVector(0., 0., 30.), At - FVector(0., 0., 60.), ECC_Vehicle, FCollisionQueryParams(NAME_None, false, *It));
		UE_LOG(LogPV, Display, TEXT("PVCAR t=%.1f %s %s loc=%s v=%.2f lap=%d rank=%d best=%.2f total=%.0f offset=%.0f wheels=%d up=%.2f sol=%s:%.1f resim=%d inputs=%d"), GetWorld()->GetTimeSeconds(),
			Racer ? *Racer->GetPlayerName() : TEXT("?"), Racer ? *Racer->Loadout.Car.ToString() : TEXT(""), *It->GetActorLocation().ToCompactString(), It->GetVelocity().Size(),
			Racer ? Racer->Lap : -1, Racer ? Racer->Rank : 0, Racer ? Racer->BestLap : 0.f, It->GetProgress().Total, It->GetProgress().Offset, It->GetGroundedWheels(), It->GetActorUpVector().Z, *GetNameSafe(Under.GetComponent()), Under.ImpactPoint.Z,
			It->GetResimulatedSteps(), It->GetAppliedInputs());
	}
	if (const APVRace* Race = GetWorld()->GetGameState<APVRace>())
	{
		FString Line = FString::Printf(TEXT("PVRACE t=%.0f phase=%d fin=%.0f rouge=%d bleu=%d"), Race->GetElapsed(), int32(Race->Phase), Race->Deadline, Race->RedScore, Race->BlueScore);
		for (const APlayerState* Player : Race->PlayerArray)
		{
			if (const APVRacer* Racer = Cast<APVRacer>(Player))
			{
				Line += FString::Printf(TEXT(" | %s r%d t%d %s%s h%.0f p%d o%d %.1f"), *Racer->GetPlayerName(), Racer->Rank, Racer->Lap, Racer->bOut ? TEXT("SORTI ") : TEXT(""),
					Racer->Team ? TEXT("B") : TEXT("R"), Racer->Health, Racer->Points, int32(Racer->Item), Racer->FinishTime);
			}
		}
		UE_LOG(LogPV, Display, TEXT("%s"), *Line);
	}
	// Même somme sur toutes les machines quand les objets sont au même endroit et dans le même état.
	int32 Props = 0, Broken = 0;
	FVector Sum = FVector::ZeroVector;
	for (TActorIterator<APVProp> It(GetWorld()); It; ++It)
	{
		++Props;
		Broken += It->IsBroken();
		Sum += It->IsBroken() ? FVector::ZeroVector : It->GetActorLocation();
	}
	UE_LOG(LogPV, Display, TEXT("PVPROP t=%.1f objets=%d casses=%d moyenne=%s"), GetWorld()->GetTimeSeconds(), Props, Broken, *(Sum / FMath::Max(1, Props - Broken)).ToCompactString());

	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const float Ping = Player && Player->PlayerState ? Player->PlayerState->GetPingInMilliseconds() : 0.f;
	UE_LOG(LogPV, Display, TEXT("PVNET mode=%d ping=%.0fms cars=%d upright=%d speed=%.0f resim=%d own[%s] remote[%s]"),
		int32(GetWorld()->GetNetMode()), Ping, Cars, Upright, Cars ? Speed / Cars : 0.f, Resim, *Percentiles(OwnJumps), *Percentiles(RemoteJumps));
}
