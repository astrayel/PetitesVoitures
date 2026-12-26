#pragma once

#include "Race/PVRace.h"
#include "Subsystems/WorldSubsystem.h"
#include "PVReplay.generated.h"

class APVCar;
class APVProp;

/** Pose d'une voiture dans une image du film, avec ce que l'affichage de course en montre. */
struct FPVCarPose
{
	FVector3f Location = FVector3f::ZeroVector;
	FQuat4f Rotation = FQuat4f::Identity;
	int8 Steer = 0;
	int8 Lap = -1;
	uint8 Rank = 0;
	/** 0 : voiture absente ; sinon EPVEffect + 1. */
	uint8 State = 0;

	friend FArchive& operator<<(FArchive& Ar, FPVCarPose& Pose);
};

struct FPVPropPose
{
	/** Position d'origine de l'objet dans la fiche du circuit : la même sur toutes les machines. */
	FVector3f Key = FVector3f::ZeroVector;
	FVector3f Location = FVector3f::ZeroVector;
	FQuat4f Rotation = FQuat4f::Identity;
	bool bBroken = false;

	friend FArchive& operator<<(FArchive& Ar, FPVPropPose& Pose);
};

struct FPVFrame
{
	/** Secondes depuis le départ. */
	float Time = 0.f;
	TArray<FPVCarPose> Cars;
	/** Seulement les objets qui ont bougé depuis l'image précédente. */
	TArray<FPVPropPose> Props;

	friend FArchive& operator<<(FArchive& Ar, FPVFrame& Frame);
};

/** Une course enregistrée. Les voitures gardent leur indice d'une image à l'autre. */
struct FPVFilm
{
	FName Circuit;
	uint8 Mode = 0;
	uint8 Laps = 0;
	TArray<FString> Names;
	TArray<FString> Looks;
	TArray<FPVFrame> Frames;

	float GetLength() const { return Frames.Num() ? Frames.Last().Time : 0.f; }
	/** Instant d'arrivée du premier, ou fin du film. */
	float GetFinish() const;
	/** Enregistre ou relit un fichier compressé de Saved/Replays. */
	bool Transfer(const FString& File, bool bSave);

	static FString GetFolder();
	/** Films présents, le plus récent d'abord. */
	static TArray<FString> List();
};

/** Filme chaque course sur la machine locale, puis la rejoue avec des voitures sans physique. */
UCLASS()
class UPVReplay : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static constexpr float Rate = 30.f;

	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** Passe le film dans la scène courante : la dernière course filmée ici si File est vide. Les vraies voitures sont cachées pendant ce temps. */
	bool Play(const FString& File, float From, float To, float InSpeed);
	void Stop();
	bool IsPlaying() const { return bPlaying; }
	const FPVFilm& GetFilm() const { return Film; }
	/** Nom du dernier film enregistré. */
	const FString& GetSaved() const { return Saved; }

	float Now = 0.f;
	float Speed = 1.f;

private:
	void Record(const APVRace& Race);
	void Show(float DeltaTime);
	void ShowProps(const FPVFrame& Frame);

	FPVFilm Film;
	FString Saved;
	double NextFrame = 0.;
	bool bPlaying = false;
	float End = 0.f;
	int32 Shown = 0;
	/** Voitures filmées, puis marionnettes, par indice. */
	TArray<TWeakObjectPtr<APVCar>> Cars;
	TMap<FVector3f, TWeakObjectPtr<APVProp>> Props;
	TMap<TWeakObjectPtr<APVProp>, FVector> Seen;
};
