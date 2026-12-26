#pragma once

#include "CoreMinimal.h"
#include "PVCircuitData.generated.h"

/** Élément posé : At est le centre de sa base. Unités cm, kg, degrés. */
USTRUCT()
struct FPVPiece
{
	GENERATED_BODY()

	/** Box, Cylinder, Sphere, un objet de /Game/Props, ou « circuit__nom » : une surface de /Game/Surfaces propre au circuit. */
	UPROPERTY() FName Mesh = TEXT("Box");
	/** Matériau de /Game/Materials ; vide : celui du maillage. */
	UPROPERTY() FName Material;
	UPROPERTY() FVector At = FVector::ZeroVector;
	/** Tangage, lacet, roulis. */
	UPROPERTY() FVector Rotation = FVector::ZeroVector;
	/** Dimensions d'une forme simple. Un objet garde ses proportions : Z est sa hauteur, 0 pour sa taille d'origine. */
	UPROPERTY() FVector Size = FVector::ZeroVector;
	/** 0 : décor fixe. Sinon objet physique répliqué. */
	UPROPERTY() float Mass = 0.f;
	/** Variation de vitesse, cm/s, qui casse l'objet ; 0 : incassable. */
	UPROPERTY() float Break = 0.f;
	/** Répétition d'un décor fixe selon ses axes : produits d'un rayon, barreaux, tuiles. */
	UPROPERTY() FIntVector Count = FIntVector(1);
	UPROPERTY() FVector Step = FVector::ZeroVector;
	/** Faux pour un décor que les voitures traversent (plafond lumineux, rideau...). */
	UPROPERTY() bool Solid = true;
};

USTRUCT()
struct FPVLamp
{
	GENERATED_BODY()

	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Lumens = 800.f;
	UPROPERTY() float Kelvin = 2900.f;
	UPROPERTY() float Radius = 600.f;
	/** Enseignes et guirlandes ; blanc : la température seule. */
	UPROPERTY() FColor Color = FColor::White;
};

/** Un circuit complet : Content/Circuits/<id>.json, produit par Tools/circuits. */
USTRUCT()
struct FPVCircuitData
{
	GENERATED_BODY()

	UPROPERTY() FString Name;
	UPROPERTY() int32 Laps = 3;
	/** Terrain ouvert pour destruction et drapeau ; la trajectoire en fait le tour. */
	UPROPERTY() bool Arena = false;
	/** Points de contrôle de la trajectoire ; le premier est la ligne de départ. */
	UPROPERTY() TArray<FVector> Route;
	/** Écart à la trajectoire au-delà duquel la voiture est perdue ; voir APVCar::IsLost. */
	UPROPERTY() float MaxOffset = 500.f;
	/** Demi-largeur de la chaussée, cm ; 0 : déduite de MaxOffset. */
	UPROPERTY() float HalfWidth = 0.f;
	UPROPERTY() TArray<FPVPiece> Pieces;
	UPROPERTY() TArray<FPVLamp> Lamps;
	/** Plaques d'accélération : élan d'un looping ou d'un saut. */
	UPROPERTY() TArray<FVector> Boosts;
	/** Tangage et lacet du soleil. */
	UPROPERTY() FVector2D Sun = FVector2D(-35., 60.);
	UPROPERTY() float SunLux = 60000.f;
	/** Lueur du ciel sans soleil : nuit urbaine. */
	UPROPERTY() float NightGlow = 0.f;
	/** Densité de brume, 0 : aucune. */
	UPROPERTY() float Fog = 0.f;
	/** Correction d'exposition, en diaphragmes. */
	UPROPERTY() float Exposure = 0.f;
	/** Boucle sonore de /Game/Sounds. */
	UPROPERTY() FName Ambience;
};
