#include "Game/PVDirector.h"

#include "Camera/CameraComponent.h"
#include "Circuit/PVCircuit.h"
#include "Engine/World.h"
#include "Vehicle/PVCar.h"

APVDirector::APVDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	GetCameraComponent()->bConstrainAspectRatio = false;
}

bool APVDirector::Sees(const FVector& From, const FVector& Target) const
{
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, From, Target + FVector(0., 0., 8.), ECC_WorldStatic);
}

void APVDirector::Aim(const FVector& From, const FVector& Target, float Fov)
{
	SetActorLocationAndRotation(From, (Target - From).Rotation());
	GetCameraComponent()->SetFieldOfView(Fov);
}

bool APVDirector::FindPost(const FVector& Target, float Along)
{
	const FPVRoute& Route = APVCircuit::Get(GetWorld())->GetRoute();
	for (int32 Try = 0; Try < 24; ++Try)
	{
		const float At = Along + FMath::FRandRange(80.f, 420.f);
		const FVector Side = FVector::UpVector ^ Route.Direction(At);
		const FVector Here = Route.At(At) + Side * (FMath::RandBool() ? 1. : -1.) * FMath::FRandRange(70.f, 220.f) + FVector(0., 0., FMath::FRandRange(12.f, 90.f));
		// Dégagé du décor, et avec la piste comme la voiture en vue.
		if (!GetWorld()->OverlapAnyTestByChannel(Here, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(9.f)) && Sees(Here, Target) && Sees(Here, Route.At(At)))
		{
			Post = Here;
			return true;
		}
	}
	return false;
}

void APVDirector::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
	if (!Circuit || !Circuit->GetRoute().IsValid())
	{
		return;
	}
	Age += DeltaTime;
	const FPVRoute& Route = Circuit->GetRoute();
	if (Shot == EShot::Intro)
	{
		// Glisse au ras de la piste, à rebours, et finit derrière la grille.
		const float At = float(260. - Age * 330.);
		Aim(Route.At(At) + FVector(0., 0., 34. + 14. * FMath::Sin(Age * 0.8)), Route.At(At + 190.f) + FVector(0., 0., 14.), 72.f);
		return;
	}
	const APVCar* Car = Subject.Get();
	if (!Car)
	{
		return;
	}
	const FVector Target = Car->GetActorLocation();
	const FVector Around = Target + FRotator(-14., Age * 28., 0.).RotateVector(FVector(-75., 0., 0.));
	if (Shot == EShot::Trackside)
	{
		const double Distance = FVector::Dist(Post, Target);
		LostSince = bPosted && Distance < 520. && Sees(Post, Target) ? Age : LostSince;
		if (!bPosted || Age - LostSince > 0.35)
		{
			const float Along = Route.Locate(Target, float(Car->GetProgress().Total), 200.f);
			bPosted = FindPost(Target, Along);
			LostSince = Age;
		}
		if (bPosted)
		{
			const FRotator Look = FMath::RInterpTo(GetActorRotation(), (Target - Post).Rotation(), DeltaTime, 18.f);
			const bool bCut = !GetActorLocation().Equals(Post, 1.);
			SetActorLocationAndRotation(Post, bCut ? (Target - Post).Rotation() : Look);
			GetCameraComponent()->SetFieldOfView(FMath::Clamp(15000.f / float(FVector::Dist(Post, Target) + 60.), 30.f, 85.f));
			return;
		}
	}
	FHitResult Hit;
	const bool bBlocked = GetWorld()->LineTraceSingleByChannel(Hit, Target, Around, ECC_WorldStatic);
	Aim(bBlocked ? Hit.ImpactPoint + Hit.ImpactNormal * 4. : Around, Target, 62.f);
}
