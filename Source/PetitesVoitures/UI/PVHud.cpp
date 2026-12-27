#include "UI/PVHud.h"

#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Race/PVRace.h"
#include "UI/SPVMenu.h"
#include "UI/SPVRaceView.h"

void APVHud::BeginPlay()
{
	Super::BeginPlay();
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (!Viewport || !PlayerOwner || !PlayerOwner->IsLocalController())
	{
		return;
	}
	// Sur un client, l'état de partie arrive parfois après le HUD : seul l'accueil, toujours local, n'en est pas une course.
	if (GetWorld()->GetAuthGameMode() && !GetWorld()->GetGameState<APVRace>())
	{
		ShowMenu(false);
		return;
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("PVTour")) || FParse::Param(FCommandLine::Get(), TEXT("PVPhoto")))
	{
		return;
	}
	Race = SNew(SPVRaceView).World(GetWorld());
	Viewport->AddViewportWidgetContent(Race.ToSharedRef(), 0);
	PlayerOwner->SetInputMode(FInputModeGameOnly());
	PlayerOwner->SetShowMouseCursor(false);
}

void APVHud::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		for (const TSharedPtr<SWidget>& Widget : { Race, Menu })
		{
			if (Widget)
			{
				Viewport->RemoveViewportWidgetContent(Widget.ToSharedRef());
			}
		}
	}
	Race.Reset();
	Menu.Reset();
	Super::EndPlay(Reason);
}

void APVHud::ShowMenu(bool bPause)
{
	Menu = SNew(SPVMenu).World(GetWorld()).Pause(bPause).OnClose(FSimpleDelegate::CreateUObject(this, &APVHud::TogglePause));
	GetWorld()->GetGameViewport()->AddViewportWidgetContent(Menu.ToSharedRef(), 10);
	PlayerOwner->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Menu));
	PlayerOwner->SetShowMouseCursor(true);
}

void APVHud::TogglePause()
{
	if (!Race)
	{
		return;
	}
	if (!Menu)
	{
		ShowMenu(true);
		return;
	}
	GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Menu.ToSharedRef());
	Menu.Reset();
	PlayerOwner->SetInputMode(FInputModeGameOnly());
	PlayerOwner->SetShowMouseCursor(false);
}
