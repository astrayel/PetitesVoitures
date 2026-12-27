#include "Game/PVMenuMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Circuit/PVCircuit.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Net/PVLanSubsystem.h"
#include "Settings/PVSettings.h"
#include "UI/PVHud.h"
#include "Vehicle/PVCar.h"

namespace
{
	/** Dessus de l'établi décrit par Tools/circuits/garage.py. */
	const FVector Stand(0., 0., 90.);
}

APVMenuMode::APVMenuMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
	HUDClass = APVHud::StaticClass();
}

void APVMenuMode::Open(const UObject* World)
{
	UGameplayStatics::OpenLevel(World, TEXT("/Engine/Maps/Entry"), true, TEXT("game=/Script/PetitesVoitures.PVMenuMode"));
}

void APVMenuMode::StartPlay()
{
	Super::StartPlay();
	// -PVCircuit=<nom>[,<nom>...][?Bots=5...] : droit en course au lancement ; le menu revient ensuite. Un serveur n'a pas de menu.
	static bool bLaunched = false;
	FString Id;
	const bool bServer = UPVLanSubsystem::IsServer();
	if ((!bLaunched && FParse::Value(FCommandLine::Get(), TEXT("PVCircuit="), Id, false)) || bServer)
	{
		bLaunched = true;
		if (bServer)
		{
			GEngine->SetMaxFPS(60.f);
		}
		UGameplayStatics::OpenLevel(this, TEXT("/Engine/Maps/Entry"), true, (bServer ? TEXT("listen?Circuit=") : TEXT("Circuit=")) + Id);
		return;
	}
	GetWorld()->SpawnActor<APVCircuit>()->Open(TEXT("_garage"));
	Camera = GetWorld()->SpawnActor<ACameraActor>();
	UCameraComponent* Lens = Camera->GetCameraComponent();
	Lens->SetFieldOfView(38.f);
	Lens->bConstrainAspectRatio = false;
	Lens->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	Lens->PostProcessSettings.DepthOfFieldFocalDistance = 125.f;
	Lens->PostProcessSettings.bOverride_DepthOfFieldFstop = true;
	Lens->PostProcessSettings.DepthOfFieldFstop = 5.6f;
	ShowCar();
	RestartPlayer(GetWorld()->GetFirstPlayerController());
	GetGameInstance()->GetSubsystem<UPVLanSubsystem>()->AdvertiseOrFind();
}

void APVMenuMode::RestartPlayer(AController* NewPlayer)
{
	if (APlayerController* Player = Cast<APlayerController>(NewPlayer); Player && Camera)
	{
		Player->SetViewTarget(Camera);
	}
}

void APVMenuMode::ShowCar()
{
	FTransform Place(FRotator(0., 215., 0.), Stand);
	if (Car)
	{
		Place = Car->GetActorTransform();
		Place.AddToTranslation(FVector(0., 0., 1.5));
		Car->Destroy();
	}
	Car = GetWorld()->SpawnActorDeferred<APVCar>(APVCar::StaticClass(), Place, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	Car->SetLoadout(UPVSettings::Get()->GetLoadout());
	Car->FinishSpawning(Place);
}

void APVMenuMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Camera)
	{
		// Lent va-et-vient ; la voiture reste à droite du menu.
		const double Yaw = 20. * FMath::Sin(GetWorld()->GetTimeSeconds() * 0.12);
		const FVector Eye = Stand + FRotator(0., Yaw, 0.).RotateVector(FVector(-112., 0., 24.));
		Camera->SetActorLocationAndRotation(Eye, (Stand - FVector(0., 0., 2.) - Eye).Rotation() + FRotator(0., -9., 0.));
	}
}
