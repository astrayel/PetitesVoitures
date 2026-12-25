#pragma once

#include "Engine/LocalPlayer.h"
#include "Settings/PVSettings.h"
#include "PVLocalPlayer.generated.h"

/** Présente le joueur au serveur, qu'il héberge ou rejoigne : nom, voiture, apparence. */
UCLASS()
class UPVLocalPlayer : public ULocalPlayer
{
	GENERATED_BODY()

public:
	virtual FString GetNickname() const override { return UPVSettings::Get()->PlayerName.Left(20); }
	virtual FString GetGameLoginOptions() const override { return TEXT("Look=") + UPVSettings::Get()->Look; }
};
