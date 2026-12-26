#pragma once

#include "GameFramework/Actor.h"
#include "PVItems.generated.h"

class APVCar;
class UStaticMeshComponent;
struct FPVPiece;

/** Objet gardé en réserve, déclenché par le pilote. */
UENUM()
enum class EPVItem : uint8
{
	None UMETA(DisplayName = ""),
	Boost UMETA(DisplayName = "Accélérateur"),
	Rocket UMETA(DisplayName = "Fusée"),
	Oil UMETA(DisplayName = "Huile"),
	Marbles UMETA(DisplayName = "Billes"),
	Pulse UMETA(DisplayName = "Onde électrique"),
	Shield UMETA(DisplayName = "Bouclier"),
	Count UMETA(Hidden)
};

/** Objet de jeu posé ou lancé. Le serveur décide de tout ; les clients n'en voient que la forme et la position. */
UCLASS(Abstract)
class APVGadget : public AActor
{
	GENERATED_BODY()

public:
	APVGadget();
	virtual void Tick(float DeltaTime) override;

protected:
	/** Constructeur seulement. */
	UStaticMeshComponent* AddMesh(FName Name);
	/** Forme d'un élément de circuit, relative à l'objet. */
	static void Shape(UStaticMeshComponent* Mesh, FName Name, FName Material, const FVector& Size, const FVector& At = FVector::ZeroVector, const FVector& Rotation = FVector::ZeroVector);
	/** Serveur : une voiture en course passe à moins de Radius. Vrai si elle a été touchée. */
	virtual bool Touch(APVCar& Car) { return false; }

	float Radius = 24.f;
	/** Voiture insensible, celle qui a lancé l'objet, jusqu'à ArmedAt. */
	UPROPERTY() TObjectPtr<APVCar> Thrower;
	double ArmedAt = 0.;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Main;
};

/** Caisse à ramasser : donne un objet, ou un bonus-malus immédiat. */
UCLASS()
class APVPickup : public APVGadget
{
	GENERATED_BODY()

public:
	APVPickup();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** Vrai : l'effet, bon ou mauvais, s'applique dès le contact. */
	bool bSurprise = false;

protected:
	virtual bool Touch(APVCar& Car) override;
};

/** Plaque d'accélération d'une piste ; son dessin fait partie du circuit. */
UCLASS()
class APVBooster : public APVGadget
{
	GENERATED_BODY()

public:
	APVBooster() { Radius = 45.f; }

protected:
	virtual bool Touch(APVCar& Car) override;
};

/** Flaque d'huile : perte d'adhérence pour qui roule dessus. */
UCLASS()
class APVPuddle : public APVGadget
{
	GENERATED_BODY()

public:
	APVPuddle();
	virtual void BeginPlay() override;
	static void Drop(APVCar& From);

protected:
	virtual bool Touch(APVCar& Car) override;
};

/** Fusée de feu d'artifice : suit la piste jusqu'à la voiture qui précède. */
UCLASS()
class APVRocket : public APVGadget
{
	GENERATED_BODY()

public:
	APVRocket();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	static void Launch(APVCar& From);

protected:
	virtual bool Touch(APVCar& Car) override;

private:
	double Along = 0.;
};

/** Drapeau d'une équipe : à sa base, porté par un adversaire, ou tombé. */
UCLASS()
class APVFlag : public APVGadget
{
	GENERATED_BODY()

public:
	APVFlag();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Serveur. */
	void Plant(uint8 InTeam, const FVector& InHome);
	void Return() { Carrier = nullptr; SetActorLocation(Home); }
	void Drop();
	bool IsHome() const { return !Carrier && GetActorLocation().Equals(Home, 1.); }
	APVCar* GetCarrier() const { return Carrier; }
	const FVector& GetHome() const { return Home; }

protected:
	virtual bool Touch(APVCar& Car) override;

private:
	UFUNCTION() void OnRep_Team();

	UPROPERTY(ReplicatedUsing = OnRep_Team) uint8 Team = 255;
	UPROPERTY(Replicated) TObjectPtr<APVCar> Carrier;
	FVector Home = FVector::ZeroVector;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Cloth;
};
