#include "Audio/PVAudio.h"

#include "Circuit/PVCircuit.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Race/PVRace.h"
#include "Settings/PVSettings.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

namespace
{
	constexpr int32 RaceTracks = 6;

	float EffectsLevel()
	{
		const UPVSettings* Settings = UPVSettings::Get();
		return Settings->MasterVolume * Settings->EffectsVolume;
	}
}

TStatId UPVAudio::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPVAudio, STATGROUP_Tickables);
}

USoundBase* UPVAudio::Find(FName Id)
{
	const FString Name = Id.ToString();
	const FString Package = TEXT("/Game/Sounds/") + Name;
	return FPackageName::DoesPackageExist(Package) ? LoadObject<USoundBase>(nullptr, *(Package + TEXT(".") + Name)) : nullptr;
}

USoundAttenuation* UPVAudio::GetAttenuation()
{
	// À l'échelle des voitures : une pièce entière est déjà loin.
	static TStrongObjectPtr<USoundAttenuation> Shared;
	if (!Shared)
	{
		Shared.Reset(NewObject<USoundAttenuation>());
		Shared->Attenuation.AttenuationShapeExtents = FVector(70.);
		Shared->Attenuation.FalloffDistance = 1100.f;
		Shared->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		Shared->Attenuation.bEnableReverbSend = false;
	}
	return Shared.Get();
}

void UPVAudio::Play(FName Id, float Volume)
{
	const UWorld* World = GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
	if (USoundBase* Sound = World ? Find(Id) : nullptr)
	{
		UGameplayStatics::PlaySound2D(World, Sound, Volume * EffectsLevel());
	}
}

void UPVAudio::PlayAt(const UObject* Context, FName Id, const FVector& Location, float Volume)
{
	if (USoundBase* Sound = Context->GetWorld()->GetNetMode() == NM_DedicatedServer ? nullptr : Find(Id))
	{
		UGameplayStatics::PlaySoundAtLocation(Context, Sound, Location, Volume * EffectsLevel(), FMath::FRandRange(0.92f, 1.08f), 0.f, GetAttenuation());
	}
}

UAudioComponent* UPVAudio::AddLoop(USceneComponent* Parent, FName Id)
{
	USoundBase* Sound = Parent->GetWorld()->GetNetMode() == NM_DedicatedServer ? nullptr : Find(Id);
	UAudioComponent* Loop = Sound ? UGameplayStatics::SpawnSoundAttached(Sound, Parent, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 1.f, 1.f, 0.f, GetAttenuation()) : nullptr;
	SetLoop(Loop, 0.f);
	return Loop;
}

void UPVAudio::SetLoop(UAudioComponent* Loop, float Volume, float Pitch)
{
	if (Loop)
	{
		Loop->SetVolumeMultiplier(FMath::Max(0.0001f, Volume * EffectsLevel()));
		Loop->SetPitchMultiplier(Pitch);
	}
}

void UPVAudio::Keep(TObjectPtr<UAudioComponent>& Track, FName& Current, FName Id, float Volume)
{
	if (Current != Id || Track && !Track->IsPlaying())
	{
		if (Track)
		{
			Track->FadeOut(0.6f, 0.f);
		}
		Current = Id;
		USoundBase* Sound = Id.IsNone() ? nullptr : Find(Id);
		Track = Sound ? UGameplayStatics::SpawnSound2D(this, Sound, FMath::Max(0.0001f, Volume)) : nullptr;
	}
	else if (Track)
	{
		Track->SetVolumeMultiplier(FMath::Max(0.0001f, Volume));
	}
}

FName UPVAudio::ChooseMusic()
{
	const APVRace* Race = GetWorld()->GetGameState<APVRace>();
	if (!Race)
	{
		return TEXT("mus_menu");
	}
	if (Race->Phase == EPVPhase::Finished)
	{
		return TEXT("mus_win");
	}
	const bool bRacing = MusicId.ToString().StartsWith(TEXT("mus_race_"));
	return bRacing && Music && Music->IsPlaying() ? MusicId : FName(FString::Printf(TEXT("mus_race_%d"), 1 + FMath::RandHelper(RaceTracks)));
}

void UPVAudio::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
	if (GetWorld()->GetNetMode() == NM_DedicatedServer || !Circuit)
	{
		return;
	}
	const UPVSettings* Settings = UPVSettings::Get();
	const FName Next = ChooseMusic();
	// Le morceau d'arrivée ne se répète pas.
	if (Next != TEXT("mus_win") || MusicId != Next)
	{
		Keep(Music, MusicId, Next, Settings->MasterVolume * Settings->MusicVolume);
	}
	Keep(Ambience, AmbienceId, Circuit->GetData().Ambience, 0.35f * EffectsLevel());
}
