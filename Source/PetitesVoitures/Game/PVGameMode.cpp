#include "Game/PVGameMode.h"

#include "Circuit/PVCircuit.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/PVPlayer.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Net/PVLanSubsystem.h"
#include "PVData.h"
#include "Race/PVBot.h"
#include "Race/PVItems.h"
#include "Race/PVRace.h"
#include "Race/PVRules.h"
#include "Settings/PVSettings.h"
#include "UI/PVHud.h"
#include "Vehicle/PVCar.h"

namespace
{
	constexpr int32 GridSize = 12;
	/** Laisse aux clients le temps de charger avant le compte à rebours. */
	constexpr double StartDelay = 8.;
	/** Immobilité d'un bot en course avant sa remise en piste : le temps de deux marches arrière. */
	constexpr double BotPatience = 4.;
	/** Arrêté dans un looping, on n'en repart pas, et on le bouche. */
	constexpr double LoopPatience = 1.;
}

APVGameMode::APVGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = APVCar::StaticClass();
	GameStateClass = APVRace::StaticClass();
	PlayerStateClass = APVRacer::StaticClass();
	HUDClass = APVHud::StaticClass();
	PlayerControllerClass = APVPlayer::StaticClass();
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

void APVGameMode::InitGameState()
{
	Super::InitGameState();
	APVRace* Race = GetGameState<APVRace>();
	Race->Mode = EPVMode(FMath::Clamp(UGameplayStatics::GetIntOption(OptionsString, TEXT("Mode"), 0), 0, int32(EPVMode::Count) - 1));
	Rules = UPVRules::Create(*this, Race->Mode);
	int32 Handling = UGameplayStatics::GetIntOption(OptionsString, TEXT("Handling"), GetNetMode() == NM_DedicatedServer ? 0 : UPVSettings::Get()->Feel);
	FParse::Value(FCommandLine::Get(), TEXT("PVHandling="), Handling);
	Race->SetHandling(Handling);
	Race->Laps = uint8(FMath::Clamp(UGameplayStatics::GetIntOption(OptionsString, TEXT("Laps"), Circuit->GetData().Laps), 1, 99));
}

float APVGameMode::GetCutPeriod() const
{
	return FMath::Clamp(Circuit->GetRoute().GetLength() / 420.f, 12.f, 45.f);
}

bool APVGameMode::PlayerCanRestart_Implementation(APlayerController* Player)
{
	// On n'entre pas en cours de partie dans un mode à élimination : on regarde.
	const APVRace* Race = GetGameState<APVRace>();
	return !(Race->IsKnockout() && Race->IsRunning()) && Super::PlayerCanRestart_Implementation(Player);
}

void APVGameMode::StartPlay()
{
	Super::StartPlay();
	Rules->Begin();
	for (const FVector& At : Circuit->GetData().Boosts)
	{
		GetWorld()->SpawnActor<APVBooster>(At, FRotator::ZeroRotator);
	}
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
	const APVRacer* Racer = NewPlayer->GetPlayerState<APVRacer>();
	FPVLoadout Loadout = Racer->Loadout;
	if (GetGameState<APVRace>()->Mode == EPVMode::Flag)
	{
		Loadout.Paint = Racer->Team ? FColor(20, 80, 220) : FColor(215, 25, 20);
	}
	Car->SetLoadout(Loadout);
	Car->FinishSpawning(Transform);
	return Car;
}

void APVGameMode::AddBots()
{
	const TArray<FName> Cars = PVData::List(TEXT("Cars"));
	// ?Field=a,b : voitures imposées aux premiers bots, dans leur livrée d'origine, pour les captures.
	TArray<FString> Field;
	UGameplayStatics::ParseOption(OptionsString, TEXT("Field")).ParseIntoArray(Field, TEXT(","));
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
		if (Field.IsValidIndex(i) && Cars.Contains(*Field[i]))
		{
			Loadout = FPVLoadout();
			Loadout.Car = *Field[i];
		}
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
	Rules->Enter(*NewPlayer->GetPlayerState<APVRacer>(), NextGridSlot);
	const FTransform Slot = Rules->GetSlot(NextGridSlot++, Total);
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

	const bool bArena = IsArenaMode(Race->Mode);
	const double Elapsed = Race->GetServerWorldTimeSeconds() - Race->StartTime;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		APVRacer* Racer = It->GetPlayerState<APVRacer>();
		if (!Racer)
		{
			continue;
		}
		const FPVProgress& Progress = It->GetProgress();
		if (!bArena)
		{
			Racer->Travelled = float(Progress.Total);
			Racer->CompleteLaps(Progress.Laps(Route), *Race);
		}
		const double Patience = bArena ? StartDelay : Route.IsSteep(float(Progress.Total), 150.f) ? LoopPatience : BotPatience;
		// Un humain bloqué se remet en piste lui-même ; un bot, non.
		if (!bArena && It->IsLost() || It->GetController<APVBot>() && Racer->FinishTime <= 0.f && FMath::Min(It->GetStuckTime(), Elapsed) > Patience)
		{
			It->Recover();
		}
	}
	UpdateRanks();
	Rules->Tick(DeltaTime);
	if (Rules->IsOver())
	{
		Race->Phase = EPVPhase::Finished;
	}
}

void APVGameMode::UpdateRanks()
{
	TArray<APVRacer*> Racers;
	for (APlayerState* Player : GameState->PlayerArray)
	{
		if (APVRacer* Racer = Cast<APVRacer>(Player); Racer && (Racer->GetPawn() || Racer->bOut))
		{
			Racers.Add(Racer);
		}
	}
	Algo::Sort(Racers, [this](const APVRacer* A, const APVRacer* B) { return Rules->IsAhead(*A, *B); });
	for (int32 i = 0; i < Racers.Num(); ++i)
	{
		Racers[i]->Rank = uint8(i + 1);
	}
}
