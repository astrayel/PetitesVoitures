#include "Game/PVGameMode.h"

#include "Engine/World.h"
#include "Game/PVArena.h"
#include "GameFramework/Controller.h"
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

void APVGameMode::RestartPlayer(AController* NewPlayer)
{
	if (NewPlayer && !NewPlayer->IsPendingKillPending())
	{
		const float Angle = NextGridSlot++ * (UE_TWO_PI / 12.f);
		const FVector Radial(FMath::Cos(Angle), FMath::Sin(Angle), 0.f);
		RestartPlayerAtTransform(NewPlayer, FTransform((Radial ^ FVector::DownVector).Rotation(), Radial * 500.f + FVector(0, 0, 15)));
	}
}
