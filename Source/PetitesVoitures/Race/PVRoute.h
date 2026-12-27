#pragma once

#include "Vehicle/PVVehicleModel.h"

/** Trajectoire de référence d'un circuit : boucle fermée échantillonnée, paramétrée par la distance en cm. */
struct FPVRoute
{
	/** Boucle lisse (Catmull-Rom) passant par les points de contrôle ; moins de 3 points donne une route vide. */
	void Build(const TArray<FVector>& ControlPoints);

	bool IsValid() const { return Length > 0.f; }
	float GetLength() const { return Length; }
	FVector At(float Distance) const;
	FVector Direction(float Distance) const;
	/** Distance du point le plus proche, cherchée seulement à +/- Window de Hint : deux tronçons voisins ne se confondent pas. */
	float Locate(const FVector& Location, float Hint, float Window) const;
	/** Recule jusqu'à un endroit à plat d'où reprendre avec assez d'élan pour la pente qui suit. */
	float Restart(float Distance) const;
	/** Looping ou rampe de saut, à Margin cm près. */
	bool IsSteep(float Distance, float Margin = 0.f) const;
	/** Écart signé le plus court de From à To le long de la boucle. */
	float Delta(float From, float To) const;

private:
	static constexpr float Step = 20.f;
	TArray<FVector> Points;
	float Length = 0.f;
};

/** Progression d'une voiture. Total augmente d'une longueur de circuit par tour et recule en marche arrière. */
struct FPVProgress
{
	double Total = 0.;
	/** Écart à la trajectoire, cm. */
	float Offset = 0.f;

	/** Place la voiture sur la grille, derrière la ligne (Total négatif). */
	void Reset(double InTotal) { Total = InTotal; Offset = 0.f; }
	void Update(const FPVRoute& Route, const FVector& Location);
	/** Tours terminés ; -1 tant que la ligne de départ n'est pas franchie. */
	int32 Laps(const FPVRoute& Route) const { return FMath::FloorToInt32(Total / Route.GetLength()); }
};

/** Pilote automatique des bots et des essais réseau. */
struct FPVAutopilot
{
	/** Skill de 0 à 1 : fraction de l'adhérence exploitée en virage et vitesse de pointe. */
	FPVControls Drive(const FPVRoute& Route, const FPVProgress& Progress, const FPVChassis& Chassis, const FTransform& Car, float Speed, double Now, float Skill);
	/** Droit sur un point, sans suivre la piste. */
	FPVControls Reach(const FVector& Goal, const FTransform& Car, float Speed, double Now);

private:
	/** Remet sur ses roues et recule quand la voiture est bloquée. */
	void Unstick(FPVControls& Out, const FTransform& Car, float Speed, double Now);

	double LastMoving = 0.;
	double LastDriven = -1.;
	double ReverseUntil = 0.;
};
