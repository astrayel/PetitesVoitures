#include "Race/PVItems.h"

#include "Audio/PVAudio.h"
#include "Circuit/PVCircuit.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "Race/PVRace.h"
#include "Vehicle/PVCar.h"

APVGadget::APVGadget()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(30.f);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Main = AddMesh(TEXT("Main"));
}

UStaticMeshComponent* APVGadget::AddMesh(FName Name)
{
	UStaticMeshComponent* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Name);
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	return Mesh;
}

void APVGadget::Shape(UStaticMeshComponent* Mesh, FName Name, FName Material, const FVector& Size, const FVector& At, const FVector& Rotation)
{
	FPVPiece Piece;
	Piece.Mesh = Name;
	Piece.Material = Material;
	Piece.Size = Size;
	Piece.At = At;
	Piece.Rotation = Rotation;
	Mesh->SetRelativeTransform(APVCircuit::Dress(*Mesh, Piece));
}

void APVGadget::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!HasAuthority() || IsHidden())
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		const APVRacer* Racer = It->GetPlayerState<APVRacer>();
		if (Racer && !Racer->bOut && (*It != Thrower || Now > ArmedAt)
			&& FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) < FMath::Square(Radius) && Touch(**It))
		{
			return;
		}
	}
}

APVPickup::APVPickup()
{
	Radius = 26.f;
}

void APVPickup::BeginPlay()
{
	Super::BeginPlay();
	Shape(Main, TEXT("Gift_Box"), NAME_None, FVector(0., 0., 15.));
}

void APVPickup::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const double Time = GetWorld()->GetTimeSeconds();
	Main->SetWorldRotation(FRotator(0., Time * 90., 0.));
}

bool APVPickup::Touch(APVCar& Car)
{
	APVRacer* Racer = Car.GetPlayerState<APVRacer>();
	if (bSurprise)
	{
		static const EPVEffect Effects[] = { EPVEffect::Boost, EPVEffect::Grip, EPVEffect::Shield, EPVEffect::Slick, EPVEffect::Slow, EPVEffect::Mirror };
		Car.Affect(Effects[FMath::RandHelper(UE_ARRAY_COUNT(Effects))], 4.f);
	}
	else if (Racer->Item == EPVItem::None)
	{
		// Les derniers tirent plutôt fusée ou accélérateur, les premiers des objets de défense.
		const int32 Count = int32(EPVItem::Count) - 1;
		const float Behind = GetWorld()->GetGameState()->PlayerArray.Num() > 1 ? float(Racer->Rank - 1) / (GetWorld()->GetGameState()->PlayerArray.Num() - 1) : 0.5f;
		Racer->Item = FMath::FRand() < Behind * 0.6f ? (FMath::RandBool() ? EPVItem::Rocket : EPVItem::Boost) : EPVItem(1 + FMath::RandHelper(Count));
	}
	else
	{
		return false;
	}
	Car.Announce(TEXT("pickup"));
	SetActorHiddenInGame(true);
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this] { SetActorHiddenInGame(false); }), 5.f, false);
	return true;
}

bool APVBooster::Touch(APVCar& Car)
{
	Car.Affect(EPVEffect::Boost, 0.7f);
	return false;
}

APVPuddle::APVPuddle()
{
	Radius = 28.f;
	InitialLifeSpan = 45.f;
}

void APVPuddle::BeginPlay()
{
	Super::BeginPlay();
	Shape(Main, TEXT("Cylinder"), TEXT("Oil"), FVector(46., 38., 0.3));
	UPVAudio::PlayAt(this, TEXT("oil"), GetActorLocation());
}

void APVPuddle::Drop(APVCar& From)
{
	const FVector At = From.GetActorLocation() - From.GetActorForwardVector() * 35.;
	FHitResult Ground;
	From.GetWorld()->LineTraceSingleByChannel(Ground, At + FVector(0., 0., 10.), At - FVector(0., 0., 80.), ECC_WorldStatic);
	APVPuddle* Puddle = From.GetWorld()->SpawnActor<APVPuddle>(Ground.bBlockingHit ? Ground.ImpactPoint : At, FRotationMatrix::MakeFromZ(Ground.bBlockingHit ? Ground.ImpactNormal : FVector::UpVector).Rotator());
	Puddle->Thrower = &From;
	Puddle->ArmedAt = From.GetWorld()->GetTimeSeconds() + 1.5;
}

bool APVPuddle::Touch(APVCar& Car)
{
	Car.Affect(EPVEffect::Slick, 1.f);
	return false;
}

APVRocket::APVRocket()
{
	Radius = 30.f;
	InitialLifeSpan = 6.f;
}

void APVRocket::BeginPlay()
{
	Super::BeginPlay();
	Shape(Main, TEXT("Firework_Rocket"), NAME_None, FVector(0., 0., 5.));
	UPVAudio::PlayAt(this, TEXT("rocket"), GetActorLocation());
}

void APVRocket::Launch(APVCar& From)
{
	APVRocket* Rocket = From.GetWorld()->SpawnActor<APVRocket>(From.GetActorLocation() + FVector(0., 0., 10.), From.GetActorRotation());
	Rocket->Along = From.GetProgress().Total;
	Rocket->Thrower = &From;
	Rocket->ArmedAt = MAX_dbl;
}

void APVRocket::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APVCircuit* Circuit = HasAuthority() ? APVCircuit::Get(GetWorld()) : nullptr;
	if (!Circuit || IsActorBeingDestroyed())
	{
		return;
	}
	constexpr double Speed = 1700.;
	Along += Speed * DeltaTime;
	// Sur la piste, ou droit sur une voiture proche et devant.
	FVector Aim = Circuit->GetRoute().At(float(Along + 60.)) + FVector(0., 0., 12.);
	double Nearest = 260.;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		const FVector To = It->GetActorLocation() - GetActorLocation();
		if (*It != Thrower && To.Size() < Nearest && (To | GetActorForwardVector()) > 0.)
		{
			Nearest = To.Size();
			Aim = It->GetActorLocation();
		}
	}
	const FVector Way = (Aim - GetActorLocation()).GetSafeNormal();
	SetActorLocationAndRotation(GetActorLocation() + Way * Speed * DeltaTime, Way.Rotation());
}

bool APVRocket::Touch(APVCar& Car)
{
	Car.Knock(GetActorForwardVector() * 250. + FVector(0., 0., 330.), 9.f);
	Car.Affect(EPVEffect::Stunned, 1.f);
	Car.Announce(TEXT("explosion"));
	Destroy();
	return true;
}

APVFlag::APVFlag()
{
	Radius = 40.f;
	Cloth = AddMesh(TEXT("Cloth"));
}

void APVFlag::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(APVFlag, Team, COND_InitialOnly);
	DOREPLIFETIME(APVFlag, Carrier);
}

void APVFlag::Plant(uint8 InTeam, const FVector& InHome)
{
	Team = InTeam;
	Home = InHome;
	SetActorLocation(Home);
	OnRep_Team();
}

void APVFlag::OnRep_Team()
{
	Shape(Main, TEXT("Cylinder"), TEXT("Painted_White"), FVector(1.2, 1.2, 60.));
	Shape(Cloth, TEXT("Box"), Team == 0 ? TEXT("Painted_Red") : TEXT("Team_Blue"), FVector(26., 0.6, 17.), FVector(-13.5, 0., 41.));
}

void APVFlag::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Carrier)
	{
		SetActorLocationAndRotation(Carrier->GetActorTransform().TransformPosition(FVector(-14., 0., 2.)), Carrier->GetActorRotation());
	}
}

void APVFlag::Drop()
{
	if (Carrier)
	{
		Carrier = nullptr;
		SetActorRotation(FRotator::ZeroRotator);
	}
}

bool APVFlag::Touch(APVCar& Car)
{
	if (Carrier)
	{
		return false;
	}
	if (Car.GetPlayerState<APVRacer>()->Team != Team)
	{
		Carrier = &Car;
		Car.Announce(TEXT("flag"));
	}
	else if (!IsHome())
	{
		Return();
	}
	return true;
}
