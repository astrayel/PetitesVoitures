#include "Game/PVReplayMode.h"

#include "Circuit/PVCircuit.h"
#include "Engine/World.h"
#include "Game/PVMenuMode.h"
#include "Game/PVPlayer.h"
#include "Kismet/GameplayStatics.h"
#include "Race/PVReplay.h"
#include "UI/PVHud.h"

APVReplayMode::APVReplayMode()
{
	DefaultPawnClass = nullptr;
	GameStateClass = APVRace::StaticClass();
	PlayerStateClass = APVRacer::StaticClass();
	PlayerControllerClass = APVPlayer::StaticClass();
	HUDClass = APVHud::StaticClass();
}

void APVReplayMode::Open(const UObject* World, const FString& File)
{
	UGameplayStatics::OpenLevel(World, TEXT("/Engine/Maps/Entry"), true, TEXT("game=/Script/PetitesVoitures.PVReplayMode?Film=") + File);
}

void APVReplayMode::StartPlay()
{
	const FString File = UGameplayStatics::ParseOption(OptionsString, TEXT("Film"));
	FPVFilm Film;
	if (!Film.Transfer(File, false))
	{
		APVMenuMode::Open(this);
		return;
	}
	APVRace* Race = GetGameState<APVRace>();
	Race->bReplay = true;
	Race->Mode = EPVMode(FMath::Min<int32>(Film.Mode, int32(EPVMode::Count) - 1));
	Race->Laps = Film.Laps;
	Race->Phase = EPVPhase::Racing;
	GetWorld()->SpawnActor<APVCircuit>()->Open(Film.Circuit);
	Super::StartPlay();
	GetWorld()->GetSubsystem<UPVReplay>()->Play(File, 0.f, 0.f, 1.f);
}
