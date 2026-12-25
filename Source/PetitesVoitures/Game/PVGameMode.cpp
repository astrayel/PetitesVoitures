#include "Game/PVGameMode.h"

#include "Engine/World.h"
#include "Game/PVArena.h"
#include "Engine/GameInstance.h"
#include "GameFramework/Controller.h"
#include "Net/PVLanSubsystem.h"
#include "Vehicle/PVCar.h"

APVGameMode::APVGameMode()
{
	DefaultPawnClass = APVCar::StaticClass();
}

void APVGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	GetWorld()->SpawnActor<APVArena>();
}

void APVGameMode::StartPlay()
{
	Super::StartPlay();
	GetGameInstance()->GetSubsystem<UPVLanSubsystem>()->AdvertiseOrFind();
}

void APVGameMode::RestartPlayer(AController* NewPlayer)
{
	if (NewPlayer && !NewPlayer->IsPendingKillPending())
	{
		const float Angle = NextGridSlot++ * (UE_TWO_PI / 12.f);
		const FVector Radial(FMath::Cos(Angle), FMath::Sin(Angle), 0.f);
		RestartPlayerAtTransform(NewPlayer, FTransform((Radial ^ FVector::DownVector).Rotation(), Radial * 500.f + FVector(0, 0, 15)));
	}
}
