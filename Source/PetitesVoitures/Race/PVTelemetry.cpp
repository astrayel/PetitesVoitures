#include "Race/PVTelemetry.h"

#include "Circuit/PVCircuit.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Race/PVRace.h"
#include "Settings/PVSettings.h"
#include "Vehicle/PVCar.h"

TStatId UPVTelemetry::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPVTelemetry, STATGROUP_Tickables);
}

void UPVTelemetry::Open(const APVCar& Car)
{
	const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
	File = FPaths::ProjectSavedDir() / TEXT("Telemetry") / FDateTime::Now().ToString(TEXT("%Y-%m-%d_%H-%M-%S_")) + (Circuit ? Circuit->GetId().ToString() : FString()) + TEXT(".csv");
	Followed = &Car;
	Pending = FString::Printf(TEXT("# %s vivacite=%.1f\n"), *Car.GetLoadout().ToText(), UPVSettings::Get()->SteeringSpeed)
		+ TEXT("quoi,t,dt,conduite,demande,volant,gaz,frein_main,braquage,x,y,z,roulis,tangage,cap,vx,vy,vz,wx,wy,wz,roues,l0,l1,l2,l3,s0,s1,s2,s3,ecart,avance\n");
}

void UPVTelemetry::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APVRace* Race = GetWorld()->GetGameState<APVRace>();
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const APVCar* Car = Player && Player->IsLocalController() ? Player->GetPawn<APVCar>() : nullptr;
	if (!Race || !Car || Race->bReplay || !Race->IsRunning())
	{
		Flush();
		return;
	}
	if (File.IsEmpty())
	{
		Open(*Car);
	}
	Followed = Car;
	const FPVControls& Sent = Car->GetControls();
	const FRotator Turn = Car->GetActorRotation();
	const FVector Place = Car->GetActorLocation(), Speed = Car->GetVelocity();
	const FVector Spin = Cast<UPrimitiveComponent>(Car->GetRootComponent())->GetPhysicsAngularVelocityInRadians();
	const float* Loads = Car->GetLoads();
	const float* Springs = Car->GetSuspension();
	Pending += FString::Printf(TEXT("img,%.3f,%.4f,%d,%.2f,%.2f,%.2f,%d,%.3f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.0f,%.0f,%.0f,%.2f,%.2f,%.2f,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.0f,%.0f\n"),
		Race->GetElapsed(), DeltaTime, Race->GetHandlingIndex(), Car->GetAskedSteer(), Sent.Steer, Sent.Throttle, Sent.bHandbrake, Car->GetSteer(),
		Place.X, Place.Y, Place.Z, Turn.Roll, Turn.Pitch, Turn.Yaw, Speed.X, Speed.Y, Speed.Z, Spin.X, Spin.Y, Spin.Z, Car->GetGroundedWheels(),
		Loads[0], Loads[1], Loads[2], Loads[3], Springs[0], Springs[1], Springs[2], Springs[3], Car->GetProgress().Offset, Car->GetProgress().Total);
	if (GetWorld()->GetTimeSeconds() > NextFlush)
	{
		NextFlush = GetWorld()->GetTimeSeconds() + 2.;
		Flush();
	}
}

void UPVTelemetry::Hit(const APVCar& Car, const AActor* Other, const FVector& Shock, const FHitResult& Where)
{
	// En dessous, simple frottement de la caisse.
	if (Followed == &Car && Shock.Size() > 20.)
	{
		const FVector Local = Car.GetActorTransform().InverseTransformPosition(Where.ImpactPoint);
		Pending += FString::Printf(TEXT("choc,%.3f,%s,%.0f,%.0f,%.0f,%.1f,%.1f,%.1f,%.2f\n"), GetWorld()->GetGameState<APVRace>()->GetElapsed(), *GetNameSafe(Other),
			Shock.X, Shock.Y, Shock.Z, Local.X, Local.Y, Local.Z, Where.ImpactNormal.Z);
	}
}

void UPVTelemetry::Mark(const APVCar& Car)
{
	MarkedAt = GetWorld()->GetTimeSeconds();
	if (Followed == &Car)
	{
		Pending += FString::Printf(TEXT("MARQUE,%.3f\n"), GetWorld()->GetGameState<APVRace>()->GetElapsed());
	}
}

bool UPVTelemetry::IsJustMarked() const
{
	return GetWorld()->GetTimeSeconds() - MarkedAt < 1.2;
}

void UPVTelemetry::Flush()
{
	if (!Pending.IsEmpty())
	{
		FFileHelper::SaveStringToFile(Pending, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
		Pending.Reset();
	}
}

void UPVTelemetry::Deinitialize()
{
	Flush();
	Super::Deinitialize();
}
