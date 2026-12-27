#include "Game/PVPlayer.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Net/PVLanSubsystem.h"
#include "Race/PVRace.h"
#include "Race/PVReplay.h"
#include "Settings/PVSettings.h"
#include "UI/PVHud.h"
#include "Vehicle/PVCar.h"

bool APVPlayer::Pressed(EPVCommand Command) const
{
	const UPVSettings* Settings = UPVSettings::Get();
	return WasInputKeyJustPressed(Settings->GetKey(Command, false)) || WasInputKeyJustPressed(Settings->GetKey(Command, true));
}

void APVPlayer::Film(APVDirector::EShot Shot, APVCar* Car)
{
	if (!Director)
	{
		Director = GetWorld()->SpawnActor<APVDirector>();
	}
	Director->Shot = Shot;
	Director->Subject = Car;
	Subject = Car;
	if (GetViewTarget() != Director)
	{
		SetViewTarget(Director);
	}
}

void APVPlayer::Watch()
{
	TArray<APVCar*> Cars;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		if (const APVRacer* Racer = It->GetPlayerState<APVRacer>(); Racer && !Racer->bOut && !It->IsHidden())
		{
			Cars.Add(*It);
		}
	}
	if (Cars.IsEmpty())
	{
		return;
	}
	Algo::SortBy(Cars, [](const APVCar* Car) { return Car->GetPlayerState<APVRacer>()->Rank; });
	const int32 Current = Cars.IndexOfByKey(Subject.Get());
	const int32 Way = int32(Pressed(EPVCommand::SteerRight)) - int32(Pressed(EPVCommand::SteerLeft));
	APVCar* Car = Cars[Current == INDEX_NONE ? 0 : (Current + Way + Cars.Num()) % Cars.Num()];
	if (Pressed(EPVCommand::ChangeCamera))
	{
		View = (View + 1) % 3;
	}
	if (View)
	{
		Film(View == 1 ? APVDirector::EShot::Trackside : APVDirector::EShot::Orbit, Car);
	}
	else if (GetViewTarget() != Car)
	{
		Subject = Car;
		SetViewTargetWithBlend(Car, 0.3f);
	}
}

void APVPlayer::DriveFilm(UPVReplay& Replay)
{
	if (Pressed(EPVCommand::Handbrake))
	{
		Replay.Speed = Replay.Speed > 0.f ? 0.f : 1.f;
	}
	if (Pressed(EPVCommand::Accelerate))
	{
		Replay.Speed = FMath::Clamp(Replay.Speed * 2.f, 0.25f, 4.f);
	}
	if (Pressed(EPVCommand::Brake))
	{
		Replay.Speed = FMath::Max(0.25f, Replay.Speed * 0.5f);
	}
	Replay.Now += 10.f * (int32(Pressed(EPVCommand::UseItem)) - int32(Pressed(EPVCommand::LookBack)));
}

void APVPlayer::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	const APVRace* Race = GetWorld()->GetGameState<APVRace>();
	UPVReplay* Replay = GetWorld()->GetSubsystem<UPVReplay>();
	if (!Race || !Replay || FParse::Param(FCommandLine::Get(), TEXT("PVTour")))
	{
		return;
	}
	APVCar* Own = GetPawn<APVCar>();
	// Les spectateurs web partagent le clavier du diffuseur : pas d'accès aux menus.
	if (!Own && !UPVLanSubsystem::IsBroadcast() && Pressed(EPVCommand::Pause) && GetHUD<APVHud>())
	{
		GetHUD<APVHud>()->TogglePause();
	}
	bWatching = false;

	if (Race->bReplay)
	{
		if (!bFinishShown)
		{
			bFinishShown = true;
			View = 1;
		}
		bWatching = true;
		DriveFilm(*Replay);
		Watch();
		return;
	}
	const double Left = Race->StartTime - Race->GetServerWorldTimeSeconds();
	if (Race->StartTime <= 0. || Left > 3.2)
	{
		Film(APVDirector::EShot::Intro, Own);
		OpeningFrom = OpeningFrom > 0. || Race->StartTime <= 0. || !Own ? OpeningFrom : Left;
		Director->Opening = OpeningFrom > 0. ? float((OpeningFrom - Left) / FMath::Max(0.1, OpeningFrom - 3.4)) : 0.f;
		return;
	}
	if (Race->Phase == EPVPhase::Finished)
	{
		// L'arrivée du vainqueur au ralenti, une fois, puis retour à la scène en cours.
		const double Now = GetWorld()->GetTimeSeconds();
		FinishedAt = FinishedAt > 0. ? FinishedAt : Now;
		if (!bFinishShown && Now - FinishedAt > 1.5 && !IsArenaMode(Race->Mode))
		{
			bFinishShown = true;
			const float Finish = Replay->GetFilm().GetFinish();
			Replay->Play(FString(), Finish - 1.6f, Finish + 0.5f, 0.35f);
			Subject = nullptr;
			View = 1;
		}
		if (Replay->IsPlaying())
		{
			Watch();
			return;
		}
	}
	const APVRacer* Racer = GetPlayerState<APVRacer>();
	if (Own && Racer && Racer->FinishTime > 0.f && !Racer->bOut)
	{
		Film(APVDirector::EShot::Trackside, Own);
	}
	else if (Own)
	{
		Subject = Own;
		if (GetViewTarget() != Own)
		{
			SetViewTargetWithBlend(Own, 0.5f);
		}
	}
	else
	{
		bWatching = true;
		Watch();
	}
}
