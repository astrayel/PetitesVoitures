#pragma once

#include "Vehicle/PVVehicleModel.h"
#include "PVLoadout.generated.h"

/** Fiche d'une voiture : Content/Cars/<id>.json, produite par Tools/cars. */
USTRUCT()
struct FPVCarData
{
	GENERATED_BODY()

	UPROPERTY() FString Name;
	/** Buggy, Rallye, Piste, Monster, Rétro, Fantaisie. */
	UPROPERTY() FString Class;
	/** Carrosserie /Game/Cars/<Shell>, modélisée à sa taille. */
	UPROPERTY() FName Shell;
	/** Hauteur du bas de la carrosserie par rapport au centre du châssis, cm. */
	UPROPERTY() float ShellHeight = -4.f;
	/** Bornes d'affichage des roues : longueur minimale de suspension et braquage, au-delà elles toucheraient la caisse. */
	UPROPERTY() float SuspensionShown = 0.f;
	UPROPERTY() float SteerShown = 24.f;
	/** Roue d'origine /Game/Cars/<Wheel>. */
	UPROPERTY() FName Wheel;
	UPROPERTY() float WheelWidth = 4.f;
	UPROPERTY() FColor Paint = FColor(200, 30, 20);
	UPROPERTY() FPVChassis Chassis;
};

UENUM()
enum class EPVFinish : uint8
{
	Gloss UMETA(DisplayName = "Brillant"), Matte UMETA(DisplayName = "Mat"), Metal UMETA(DisplayName = "Métallisé"),
	Pearl UMETA(DisplayName = "Nacré"), Chrome UMETA(DisplayName = "Chromé")
};

/** État passager d'une voiture : modifie sa fiche physique sur toutes les machines. */
UENUM()
enum class EPVEffect : uint8
{
	None UMETA(DisplayName = ""),
	Boost UMETA(DisplayName = "Turbo"),
	Grip UMETA(DisplayName = "Pneus collants"),
	Shield UMETA(DisplayName = "Bouclier"),
	/** À partir d'ici, effets subis, arrêtés par le bouclier. */
	Slick UMETA(DisplayName = "Huile"),
	Slow UMETA(DisplayName = "Pile faible"),
	Mirror UMETA(DisplayName = "Direction inversée"),
	Stunned UMETA(DisplayName = "Court-circuit")
};

/** Choix du joueur, envoyé au serveur à la connexion puis répliqué. */
USTRUCT()
struct FPVLoadout
{
	GENERATED_BODY()

	UPROPERTY() FName Car = TEXT("rally_hatch");
	/** Vide : roues d'origine. */
	UPROPERTY() FName Wheel;
	/** Alpha nul : couleur d'origine, pour la caisse comme pour les jantes. */
	UPROPERTY() FColor Paint = FColor(0, 0, 0, 0);
	UPROPERTY() FColor Rim = FColor(0, 0, 0, 0);
	/** Alpha nul : éteint. */
	UPROPERTY() FColor Glow = FColor(0, 0, 0, 0);
	UPROPERTY() EPVFinish Finish = EPVFinish::Gloss;
	/** Réglages, de -5 à 5, qui déplacent un compromis sans gain net. */
	UPROPERTY() int8 Gearing = 0;
	UPROPERTY() int8 Stiffness = 0;
	UPROPERTY() int8 Balance = 0;

	/** Forme compacte pour l'URL de connexion et la sauvegarde. */
	FString ToText() const;
	/** Texte reçu d'un client : tout est borné, une valeur illisible garde le défaut. */
	static FPVLoadout FromText(const FString& Text);

	/** Fiche physique de la voiture avec les réglages du joueur. */
	FPVChassis Tune(const FPVChassis& Stock) const;
	static void Apply(EPVEffect Effect, FPVChassis& Chassis);
};
