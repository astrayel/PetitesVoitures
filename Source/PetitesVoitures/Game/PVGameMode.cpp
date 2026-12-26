#include "Game/PVGameMode.h"

#include "Circuit/PVCircuit.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Net/PVLanSubsystem.h"
#include "PVData.h"
#include "Race/PVBot.h"
#include "Race/PVRace.h"
#include "UI/PVHud.h"
#include "Vehicle/PVCar.h"

namespace
{
	constexpr int32 GridSize = 12;
	/** Laisse aux clients le temps de charger avant le compte à rebours. */
	constexpr double StartDelay = 8.;
}

APVGameMode::APVGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = APVCar::StaticClass();
	GameStateClass = APVRace::StaticClass();
	PlayerStateClass = APVRacer::StaticClass();
	HUDClass = APVHud::StaticClass();
}

void APVGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	FString Id = UGameplayStatics::ParseOption(Options, TEXT("Circuit"));
	if (Id.IsEmpty() && !FParse::Value(FCommandLine::Get(), TEXT("PVCircuit="), Id))
	{
		Id = TEXT("arena");
	}
	Bots = FMath::Clamp(UGameplayStatics::GetIntOption(Options, TEXT("Bots"), 0), 0, GridSize);
	Circuit = GetWorld()->SpawnActor<APVCircuit>();
	Circuit->Open(*Id);
}

void APVGameMode::StartPlay()
{
	Super::StartPlay();
	APVRace* Race = GetGameState<APVRace>();
	Race->Laps = uint8(FMath::Clamp(UGameplayStatics::GetIntOption(OptionsString, TEXT("Laps"), Circuit->GetData().Laps), 1, 99));
	AddBots();
	GetGameInstance()->GetSubsystem<UPVLanSubsystem>()->AdvertiseOrFind();
}

FString APVGameMode::InitNewPlayer(APlayerController* Player, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal)
{
	const FString Error = Super::InitNewPlayer(Player, UniqueId, Options, Portal);
	FPVLoadout& Loadout = Player->GetPlayerState<APVRacer>()->Loadout;
	Loadout = FPVLoadout::FromText(UGameplayStatics::ParseOption(Options, TEXT("Look")));
	if (!PVData::List(TEXT("Cars")).Contains(Loadout.Car))
	{
		Loadout.Car = FPVLoadout().Car;
	}
	return Error;
}

APawn* APVGameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& Transform)
{
	APVCar* Car = GetWorld()->SpawnActorDeferred<APVCar>(APVCar::StaticClass(), Transform, nullptr, GetInstigator(), ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	Car->SetLoadout(NewPlayer->GetPlayerState<APVRacer>()->Loadout);
	Car->FinishSpawning(Transform);
	return Car;
}

void APVGameMode::AddBots()
{
	const TArray<FName> Cars = PVData::List(TEXT("Cars"));
	for (int32 i = 0; i < Bots; ++i)
	{
		APVBot* Bot = GetWorld()->SpawnActor<APVBot>();
		Bot->Skill = FMath::Lerp(0.45f, 0.95f, Bots > 1 ? float(i) / (Bots - 1) : 0.5f);
		Bot->PlayerState->SetPlayerName(FString::Printf(TEXT("Bot %d"), i + 1));
		// Tirage fixe par numéro : un plateau varié, identique d'une partie à l'autre.
		const FRandomStream Random(i * 7919 + 17);
		FPVLoadout& Loadout = Bot->GetPlayerState<APVRacer>()->Loadout;
		Loadout.Car = Cars[Random.RandRange(0, Cars.Num() - 1)];
		Loadout.Paint = FLinearColor::MakeFromHSV8(uint8(Random.RandRange(0, 255)), 215, 230).ToFColor(true);
		RestartPlayer(Bot);
	}
}

void APVGameMode::RestartPlayer(AController* NewPlayer)
{
	if (!NewPlayer || NewPlayer->IsPendingKillPending() || !Circuit)
	{
		return;
	}
	double Total = 0.;
	const FTransform Slot = Circuit->GetGridSlot(NextGridSlot++, Total);
	RestartPlayerAtTransform(NewPlayer, Slot);
	if (APVCar* Car = NewPlayer->GetPawn<APVCar>())
	{
		Car->ResetProgress(Total);
	}

	APVRace* Race = GetGameState<APVRace>();
	if (Race->StartTime <= 0.)
	{
		Race->StartTime = Race->GetServerWorldTimeSeconds() + StartDelay;
	}
}

void APVGameMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	APVRace* Race = GetGameState<APVRace>();
	const FPVRoute& Route = Circuit->GetRoute();
	if (!Route.IsValid() || !Race->IsRunning())
	{
		return;
	}
	Race->Phase = EPVPhase::Racing;

	bool bAllFinished = true;
	bool bAny = false;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		APVRacer* Racer = It->GetPlayerState<APVRacer>();
		if (!Racer)
		{
			continue;
		}
		const FPVProgress& Progress = It->GetProgress();
		Racer->Travelled = float(Progress.Total);
		Racer->CompleteLaps(Progress.Laps(Route), *Race);
		bAny = true;
		bAllFinished &= Racer->FinishTime > 0.f;
		// Un humain se remet en piste lui-même ; un bot coincé, non.
		if (Progress.Offset > Circuit->GetData().MaxOffset || It->GetController<APVBot>() && Racer->FinishTime <= 0.f && It->GetStuckTime() > StartDelay)
		{
			It->Recover();
		}
	}
	UpdateRanks();
	if (bAny && bAllFinished)
	{
		Race->Phase = EPVPhase::Finished;
	}
}

void APVGameMode::UpdateRanks()
{
	TArray<APVRacer*> Racers;
	for (APlayerState* Player : GameState->PlayerArray)
	{
		if (APVRacer* Racer = Cast<APVRacer>(Player); Racer && Racer->GetPawn())
		{
			Racers.Add(Racer);
		}
	}
	Algo::Sort(Racers, [](const APVRacer* A, const APVRacer* B)
	{
		const bool bA = A->FinishTime > 0.f, bB = B->FinishTime > 0.f;
		if (bA != bB) { return bA; }
		return bA ? A->FinishTime < B->FinishTime : A->Travelled > B->Travelled;
	});
	for (int32 i = 0; i < Racers.Num(); ++i)
	{
		Racers[i]->Rank = uint8(i + 1);
	}
}
