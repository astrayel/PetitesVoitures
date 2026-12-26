#pragma once

#include "GameFramework/HUD.h"
#include "PVHud.generated.h"

class SPVMenu;
class SWidget;

/** Installe l'interface du joueur local : menus à l'accueil, affichage de course et pause en piste. */
UCLASS()
class APVHud : public AHUD
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	void TogglePause();

private:
	void ShowMenu(bool bPause);

	TSharedPtr<SWidget> Race;
	TSharedPtr<SWidget> Menu;
};
