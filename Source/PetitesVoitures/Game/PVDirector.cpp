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
		// Part de devant la ligne, recule au-dessus de la grille et finit exactement sur la caméra de la voiture du joueur.
		const float Eased = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(Opening, 0.f, 1.f), 1.6f);
		const float Last = Subject.IsValid() ? float(Subject->GetProgress().Total) - 105.f : -820.f;
		const float At = FMath::Lerp(900.f, Last, Eased);
		const FVector From = Route.At(At) + FVector(0., 0., 48.);
		const FTransform Rail((Route.At(At + 260.f) + FVector(0., 0., 10.) - From).Rotation(), From);
		FMinimalViewInfo View;
		View.FOV = 72.f;
		FTransform Own = Rail;
		if (Subject.IsValid())
		{
			Subject->CalcCamera(DeltaTime, View);
			Own = FTransform(View.Rotation, View.Location);
		}
		FTransform Here;
		Here.Blend(Rail, Own, FMath::SmoothStep(0.55f, 1.f, Eased));
		SetActorLocationAndRotation(Here.GetLocation(), Here.GetRotation());
		GetCameraComponent()->SetFieldOfView(View.FOV);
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
