#include "Settings/PVSettings.h"

#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"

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
		{ TEXT("Pause"), EKeys::Escape, EKeys::Gamepad_Special_Right } };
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
	SteeringSensitivity = Defaults->SteeringSensitivity;
	Upscaler = Defaults->Upscaler;
	RenderScale = Defaults->RenderScale;
	bFrameGeneration = false;
	SetOverallScalabilityLevel(3);
	Keys.Reset();
}

void UPVSettings::ApplyNonResolutionSettings()
{
	Super::ApplyNonResolutionSettings();
	const bool bFsr = Upscaler == EPVUpscaler::Fsr;
	SetConsole(TEXT("r.FidelityFX.FSR.Enabled"), bFsr);
	SetConsole(TEXT("r.FidelityFX.FI.Enabled"), bFsr && bFrameGeneration);
	// Sans module FSR présent, r.AntiAliasingMethod 4 laisse TSR prendre le relais à la même échelle.
	SetConsole(TEXT("r.AntiAliasingMethod"), Upscaler == EPVUpscaler::Native ? 2.f : 4.f);
	SetConsole(TEXT("r.ScreenPercentage"), Upscaler == EPVUpscaler::Native ? 100.f : RenderScale * 100.f);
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
