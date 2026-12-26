#pragma once

#include "Circuit/PVCircuitData.h"

struct FPVRoute;
class UWorld;

/** Balisage commun à tous les circuits, déduit de la trajectoire et du décor déjà construit : bandes peintes au sol, panneaux de virage, portique de départ. */
namespace PVTrackside
{
	/** Demi-largeur de la piste, cm ; 0 : piste à rebords ou arène, sans bandes. */
	float HalfWidth(const FPVCircuitData& Data);
	/** Chaque machine sonde le même décor fixe et obtient donc le même balisage. */
	TArray<FPVPiece> Mark(const UWorld& World, const FPVRoute& Route, const FPVCircuitData& Data);
}
