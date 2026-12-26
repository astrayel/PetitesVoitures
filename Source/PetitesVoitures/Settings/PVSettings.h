#pragma once

#include "GameFramework/GameUserSettings.h"
#include "InputCoreTypes.h"
#include "Vehicle/PVLoadout.h"
#include "PVSettings.generated.h"

class UInputMappingContext;

/** Actions de conduite. Les deux sens d'un axe sont deux commandes, pour que chacun ait sa touche. */
UENUM()
enum class EPVCommand : uint8
{
	SteerLeft, SteerRight, SteerStick, Accelerate, Brake, Handbrake, UseItem, LookBack, ChangeCamera, Right, Recover, Pause, NextHandling, Mark, Count
};

struct FPVCommandInfo
{
	const TCHAR* Label;
	FKey Keyboard;
	FKey Gamepad;
};

UENUM()
enum class EPVUpscaler : uint8 
{
	Fsr, Tsr, Native
};

/** Tout ce que le joueur règle, dans GameUserSettings.ini. */
UCLASS(config = GameUserSettings, configdonotcheckdefaults)
class UPVSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	static UPVSettings* Get() { return CastChecked<UPVSettings>(GEngine->GetGameUserSettings()); }

	virtual void SetToDefaults() override;
	virtual void ApplyNonResolutionSettings() override;

	static const FPVCommandInfo& GetInfo(EPVCommand Command);
	FKey GetKey(EPVCommand Command, bool bGamepad) const;
	/** Une touche ne sert qu'à une commande : l'ancienne détentrice reçoit la touche remplacée. */
	void SetKey(EPVCommand Command, const FKey& Key);
	static FText GetKeyName(const FKey& Key);
	void ResetKeys() { Keys.Reset(); }

	FPVLoadout GetLoadout() const { return FPVLoadout::FromText(Look); }
	void SetLoadout(const FPVLoadout& Value) { Look = Value.ToText(); }

	UPROPERTY(config) FString PlayerName;
	UPROPERTY(config) FString Look;
	UPROPERTY(config) float MasterVolume = 0.8f;
	UPROPERTY(config) float EffectsVolume = 1.f;
	UPROPERTY(config) float MusicVolume = 0.6f;
	/** Vitesse à laquelle le braquage demandé s'établit ; le braquage maximal n'en dépend pas. */
	UPROPERTY(config) float SteeringSpeed = 1.f;
	/** Conduite, indice dans FPVHandling::All. */
	UPROPERTY(config) int32 Handling = 0;
	UPROPERTY(config) EPVUpscaler Upscaler = EPVUpscaler::Fsr;
	/** 0 basse à 3 épique ; 4 extrême, qui y ajoute les ombres et l'éclairage indirect les plus fins. */
	UPROPERTY(config) int32 Quality = 3;
	/** Fraction de la résolution calculée avant mise à l'échelle. */
	UPROPERTY(config) float RenderScale = 0.67f;
	UPROPERTY(config) bool bFrameGeneration = false;

private:
	/** Touches changées par le joueur, indexées par commande puis clavier ou manette ; les autres suivent GetInfo. */
	UPROPERTY(config) TMap<FName, FKey> Keys;
};
