#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "PVAudio.generated.h"

class UAudioComponent;
class USceneComponent;
class USoundAttenuation;
class USoundBase;

/** Bruitages, ambiance et musique de la scène en cours, aux volumes des réglages. Un son absent est ignoré. */
UCLASS()
class UPVAudio : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Sans position : interface, compte à rebours. */
	static void Play(FName Id, float Volume = 1.f);
	static void PlayAt(const UObject* Context, FName Id, const FVector& Location, float Volume = 1.f);
	/** Boucle muette attachée à un objet, à piloter par SetLoop. */
	static UAudioComponent* AddLoop(USceneComponent* Parent, FName Id);
	static void SetLoop(UAudioComponent* Loop, float Volume, float Pitch = 1.f);

	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	static USoundBase* Find(FName Id);
	static USoundAttenuation* GetAttenuation();
	/** Remplace la piste en cours si Id change ou si elle est finie. */
	void Keep(TObjectPtr<UAudioComponent>& Track, FName& Current, FName Id, float Volume);
	FName ChooseMusic();

	UPROPERTY() TObjectPtr<UAudioComponent> Music;
	UPROPERTY() TObjectPtr<UAudioComponent> Ambience;
	FName MusicId;
	FName AmbienceId;
};
