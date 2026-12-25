#include "Game/PVArena.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

APVArena::APVArena()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	int32 Count = 0;
	const auto AddBlock = [&](const FVector& Center, const FVector& Size, const FRotator& Rotation = FRotator::ZeroRotator)
	{
		UStaticMeshComponent* Block = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Block%d"), Count++));
		Block->SetupAttachment(RootComponent);
		Block->SetMobility(EComponentMobility::Static);
		Block->SetStaticMesh(Cube.Object);
		Block->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		Block->SetRelativeTransform(FTransform(Rotation, Center, Size / 100.f));
	};

	AddBlock(FVector(0, 0, -50), FVector(2000, 2000, 100));
	for (const float Side : { -1.f, 1.f })
	{
		AddBlock(FVector(Side * 1000, 0, 25), FVector(20, 2000, 50));
		AddBlock(FVector(0, Side * 1000, 25), FVector(2000, 20, 50));
		AddBlock(FVector(Side * 350, 0, 4), FVector(120, 90, 10), FRotator(0, 90, 10));
		AddBlock(FVector(0, Side * 350, 0), FVector(8, 160, 3));
	}

	UDirectionalLightComponent* Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(RootComponent);
	Sun->SetRelativeRotation(FRotator(-50, 30, 0));
	Sun->bAtmosphereSunLight = true;
	USkyLightComponent* Sky = CreateDefaultSubobject<USkyLightComponent>(TEXT("Sky"));
	Sky->SetupAttachment(RootComponent);
	Sky->bRealTimeCapture = true;
	USkyAtmosphereComponent* Atmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Atmosphere"));
	Atmosphere->SetupAttachment(RootComponent);
}
