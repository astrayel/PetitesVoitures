#pragma once

#include "UI/PVStyle.h"

class APVCar;
class APVRace;
class APVRacer;
class UWorld;

/** Affichage de course : place, tours, chronos, vitesse, plan, compte à rebours, classement final. */
class SPVRaceView : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPVRaceView) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UWorld>, World)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);

	virtual void Tick(const FGeometry& Geometry, const double Now, const float DeltaTime) override;

private:
	/** Dernière seconde annoncée du compte à rebours. */
	int32 Counted = 0;

	const APVRace* Race() const;
	/** Voiture suivie par la caméra : la sienne, ou celle qu'on regarde en spectateur. */
	const APVCar* Car() const;
	const APVRacer* Racer() const;
	/** Le joueur devant l'écran, même s'il regarde un autre. */
	const APVRacer* Self() const;
	/** Ligne propre au mode : élimination à venir, état, score. */
	FText Status() const;
	/** Qui est suivi, et avec quelles commandes. */
	FText Watching() const;
	/** Conduite en cours et touches d'essai. */
	FText Handling() const;
	/** Course finie ou film : la touche qui ramène au menu. */
	FText Leaving() const;
	bool ShowResults() const;
	TArray<const APVRacer*> Ranking() const;
	TSharedRef<SWidget> RankingLine(int32 Index);
	FText Centre() const;

	TWeakObjectPtr<UWorld> World;
};
