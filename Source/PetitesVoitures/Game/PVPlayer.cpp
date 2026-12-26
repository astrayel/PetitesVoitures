#include "Game/PVPlayer.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Race/PVRace.h"
#include "Settings/PVSettings.h"
#include "UI/PVHud.h"
#include "Vehicle/PVCar.h"

void APVPlayer::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (GetPawn<APVCar>())
	{
		return;
	}
	const auto Pressed = [this](EPVCommand Command)
	{
		const UPVSettings* Settings = UPVSettings::Get();
		return WasInputKeyJustPressed(Settings->GetKey(Command, false)) || WasInputKeyJustPressed(Settings->GetKey(Command, true));
	};
	if (Pressed(EPVCommand::Pause) && GetHUD<APVHud>())
	{
		GetHUD<APVHud>()->TogglePause();
	}

	TArray<APVCar*> Cars;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		if (const APVRacer* Racer = It->GetPlayerState<APVRacer>(); Racer && !Racer->bOut)
		{
			Cars.Add(*It);
		}
	}
	if (Cars.IsEmpty())
	{
		return;
	}
	Algo::SortBy(Cars, [](const APVCar* Car) { return Car->GetPlayerState<APVRacer>()->Rank; });
	const int32 Current = Cars.IndexOfByKey(GetViewTarget());
	const int32 Way = int32(Pressed(EPVCommand::SteerRight)) - int32(Pressed(EPVCommand::SteerLeft));
	if (Current == INDEX_NONE || Way)
	{
		SetViewTargetWithBlend(Cars[Current == INDEX_NONE ? 0 : (Current + Way + Cars.Num()) % Cars.Num()], 0.4f);
	}
	else if (Pressed(EPVCommand::ChangeCamera))
	{
		Cars[Current]->NextCamera();
	}
}
