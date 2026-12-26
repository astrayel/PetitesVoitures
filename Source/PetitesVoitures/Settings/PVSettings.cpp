#include "Settings/PVSettings.h"

#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"
#include "Scalability.h"

namespace
{
	FName SlotOf(EPVCommand Command, bool bGamepad)
	{
		return *(StaticEnum<EPVCommand>()->GetNameStringByValue(int64(Command)) + (bGamepad ? TEXT("_Pad") : TEXT("_Key")));
	}

	void SetConsole(const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Variable->Set(Value, ECVF_SetByGameSetting);
		}
	}
}

const FPVCommandInfo& UPVSettings::GetInfo(EPVCommand Command)
{
	static const FPVCommandInfo Infos[] = {
		{ TEXT("Tourner à gauche"), EKeys::Left, EKeys::Gamepad_DPad_Left },
		{ TEXT("Tourner à droite"), EKeys::Right, EKeys::Gamepad_DPad_Right },
		{ TEXT("Direction analogique"), EKeys::Invalid, EKeys::Gamepad_LeftX },
		{ TEXT("Accélérer"), EKeys::Up, EKeys::Gamepad_RightTriggerAxis },
		{ TEXT("Freiner, reculer"), EKeys::Down, EKeys::Gamepad_LeftTriggerAxis },
		{ TEXT("Frein à main"), EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom },
		{ TEXT("Utiliser l'objet"), EKeys::LeftControl, EKeys::Gamepad_FaceButton_Left },
		{ TEXT("Regarder derrière"), EKeys::B, EKeys::Gamepad_LeftShoulder },
		{ TEXT("Changer de caméra"), EKeys::C, EKeys::Gamepad_RightShoulder },
		{ TEXT("Se redresser"), EKeys::R, EKeys::Gamepad_FaceButton_Top },
		{ TEXT("Revenir en piste"), EKeys::BackSpace, EKeys::Gamepad_Special_Left },
		{ TEXT("Pause"), EKeys::Escape, EKeys::Gamepad_Special_Right },
		{ TEXT("Changer de conduite"), EKeys::H, EKeys::Gamepad_RightThumbstick },
		{ TEXT("Marquer « là, ça ne va pas »"), EKeys::M, EKeys::Gamepad_FaceButton_Right } };
	static_assert(UE_ARRAY_COUNT(Infos) == int32(EPVCommand::Count));
	return Infos[int32(Command)];
}

void UPVSettings::SetToDefaults()
{
	Super::SetToDefaults();
	PlayerName = FPlatformProcess::UserName();
	Look = FPVLoadout().ToText();
	const UPVSettings* Defaults = GetDefault<UPVSettings>();
	MasterVolume = Defaults->MasterVolume;
	EffectsVolume = Defaults->EffectsVolume;
	MusicVolume = Defaults->MusicVolume;
	SteeringSpeed = Defaults->SteeringSpeed;
	Handling = Defaults->Handling;
	Upscaler = Defaults->Upscaler;
	RenderScale = Defaults->RenderScale;
	bFrameGeneration = false;
	Quality = Defaults->Quality;
	SetScreenResolution(GetDesktopResolution());
	SetFullscreenMode(EWindowMode::WindowedFullscreen);
	Keys.Reset();
}

void UPVSettings::ApplyNonResolutionSettings()
{
	SetOverallScalabilityLevel(FMath::Min(Quality, 3));
	if (Quality == 3)
	{
		// Un tiers du temps d'image pour une différence à peine visible : réservés au niveau extrême.
		SetShadowQuality(2);
		SetGlobalIlluminationQuality(2);
		SetReflectionQuality(2);
	}
	Super::ApplyNonResolutionSettings();
	// Le moteur ne le fait pas au lancement : il s'en tient aux niveaux du dernier enregistrement.
	Scalability::SetQualityLevels(ScalabilityQuality);
	const bool bFsr = Upscaler == EPVUpscaler::Fsr;
	SetConsole(TEXT("r.FidelityFX.FSR.Enabled"), bFsr);
	SetConsole(TEXT("r.FidelityFX.FI.Enabled"), bFsr && bFrameGeneration);
	// Sans module FSR présent, r.AntiAliasingMethod 4 laisse TSR prendre le relais à la même échelle.
	SetConsole(TEXT("r.AntiAliasingMethod"), Upscaler == EPVUpscaler::Native ? 2.f : 4.f);
	SetConsole(TEXT("r.ScreenPercentage"), Upscaler == EPVUpscaler::Native ? 100.f : RenderScale * 100.f);
}

FText UPVSettings::GetKeyName(const FKey& Key)
{
	// Le moteur n'a pas de traduction française des touches.
	static const TMap<FKey, FText> Names = {
		{ EKeys::Left, INVTEXT("Gauche") }, { EKeys::Right, INVTEXT("Droite") }, { EKeys::Up, INVTEXT("Haut") }, { EKeys::Down, INVTEXT("Bas") },
		{ EKeys::SpaceBar, INVTEXT("Espace") }, { EKeys::BackSpace, INVTEXT("Retour arrière") }, { EKeys::Escape, INVTEXT("Échap") }, { EKeys::Enter, INVTEXT("Entrée") },
		{ EKeys::LeftControl, INVTEXT("Ctrl gauche") }, { EKeys::RightControl, INVTEXT("Ctrl droite") }, { EKeys::LeftShift, INVTEXT("Maj gauche") }, { EKeys::RightShift, INVTEXT("Maj droite") },
		{ EKeys::Gamepad_DPad_Left, INVTEXT("Croix gauche") }, { EKeys::Gamepad_DPad_Right, INVTEXT("Croix droite") }, { EKeys::Gamepad_DPad_Up, INVTEXT("Croix haut") }, { EKeys::Gamepad_DPad_Down, INVTEXT("Croix bas") },
		{ EKeys::Gamepad_LeftX, INVTEXT("Stick gauche") }, { EKeys::Gamepad_RightX, INVTEXT("Stick droit") }, { EKeys::Gamepad_LeftThumbstick, INVTEXT("Clic stick gauche") }, { EKeys::Gamepad_RightThumbstick, INVTEXT("Clic stick droit") },
		{ EKeys::Gamepad_LeftTriggerAxis, INVTEXT("LT / L2") }, { EKeys::Gamepad_RightTriggerAxis, INVTEXT("RT / R2") }, { EKeys::Gamepad_LeftTrigger, INVTEXT("LT / L2") }, { EKeys::Gamepad_RightTrigger, INVTEXT("RT / R2") },
		{ EKeys::Gamepad_LeftShoulder, INVTEXT("LB / L1") }, { EKeys::Gamepad_RightShoulder, INVTEXT("RB / R1") },
		{ EKeys::Gamepad_FaceButton_Bottom, INVTEXT("A / Croix") }, { EKeys::Gamepad_FaceButton_Right, INVTEXT("B / Rond") }, { EKeys::Gamepad_FaceButton_Left, INVTEXT("X / Carré") }, { EKeys::Gamepad_FaceButton_Top, INVTEXT("Y / Triangle") },
		{ EKeys::Gamepad_Special_Left, INVTEXT("Select") }, { EKeys::Gamepad_Special_Right, INVTEXT("Start") } };
	const FText* Name = Names.Find(Key);
	return Name ? *Name : Key.GetDisplayName();
}

FKey UPVSettings::GetKey(EPVCommand Command, bool bGamepad) const
{
	if (const FKey* Key = Keys.Find(SlotOf(Command, bGamepad)))
	{
		return *Key;
	}
	return bGamepad ? GetInfo(Command).Gamepad : GetInfo(Command).Keyboard;
}

void UPVSettings::SetKey(EPVCommand Command, const FKey& Key)
{
	const bool bGamepad = Key.IsGamepadKey();
	const FKey Replaced = GetKey(Command, bGamepad);
	for (int32 i = 0; i < int32(EPVCommand::Count); ++i)
	{
		if (GetKey(EPVCommand(i), bGamepad) == Key)
		{
			Keys.Add(SlotOf(EPVCommand(i), bGamepad), Replaced);
		}
	}
	Keys.Add(SlotOf(Command, bGamepad), Key);
}
