#include "Circuit/PVCircuit.h"

#include "Circuit/PVProp.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "PetitesVoitures.h"

APVCircuit::APVCircuit()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

APVCircuit* APVCircuit::Get(const UWorld* World)
{
	const TActorIterator<APVCircuit> It(World);
	return It ? *It : nullptr;
}

void APVCircuit::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(APVCircuit, CircuitId, COND_InitialOnly);
}

void APVCircuit::Open(FName Id)
{
	CircuitId = Id;
	Build();
	for (const FPVPiece& Piece : Data.Pieces)
	{
		if (Piece.Mass > 0.f)
		{
			APVProp::Spawn(*GetWorld(), Piece);
		}
	}
}

void APVCircuit::OnRep_Id()
{
	Build();
}

FTransform APVCircuit::Dress(UStaticMeshComponent& Component, const FPVPiece& Piece)
{
	static const TMap<FName, const TCHAR*> Shapes = {
		{ TEXT("Box"), TEXT("/Engine/BasicShapes/Cube.Cube") },
		{ TEXT("Cylinder"), TEXT("/Engine/BasicShapes/Cylinder.Cylinder") },
		{ TEXT("Sphere"), TEXT("/Engine/BasicShapes/Sphere.Sphere") } };
	const TCHAR* const* Shape = Shapes.Find(Piece.Mesh);
	const FString Name = Piece.Mesh.ToString();
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, Shape ? *Shape : *FString::Printf(TEXT("/Game/Props/%s.%s"), *Name, *Name));
	const bool bMissing = !Mesh;
	if (bMissing)
	{
		UE_LOG(LogPV, Warning, TEXT("Objet absent, remplacé par un bloc : %s"), *Name);
		Mesh = LoadObject<UStaticMesh>(nullptr, Shapes[TEXT("Box")]);
	}
	Component.SetStaticMesh(Mesh);
	if (!Piece.Material.IsNone())
	{
		const FString Material = Piece.Material.ToString();
		if (UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Materials/%s.%s"), *Material, *Material)))
		{
			for (int32 i = 0; i < Component.GetNumMaterials(); ++i)
			{
				Component.SetMaterial(i, Loaded);
			}
		}
	}

	const FBox Bounds = Mesh->GetBoundingBox();
	FVector Scale = FVector::OneVector;
	if (Shape || (bMissing && Piece.Size.Z > 0.))
	{
		Scale = Piece.Size / Bounds.GetSize();
	}
	else if (Piece.Size.Z > 0.)
	{
		Scale = FVector(Piece.Size.Z / Bounds.GetSize().Z);
	}
	const FRotator Rotation(Piece.Rotation.X, Piece.Rotation.Y, Piece.Rotation.Z);
	const FVector Base(Bounds.GetCenter().X, Bounds.GetCenter().Y, Bounds.Min.Z);
	return FTransform(Rotation, Piece.At - Rotation.RotateVector(Base * Scale), Scale);
}

void APVCircuit::Build()
{
	if (Route.IsValid() || !FPVCircuitData::Load(CircuitId, Data))
	{
		return;
	}
	Route.Build(Data.Route);

	const auto Add = [this]<typename T>(T* Component)
	{
		Component->SetupAttachment(RootComponent);
		return Component;
	};
	for (const FPVPiece& Piece : Data.Pieces)
	{
		if (Piece.Mass > 0.f)
		{
			continue;
		}
		UStaticMeshComponent* Component = Add(NewObject<UStaticMeshComponent>(this));
		Component->SetRelativeTransform(Dress(*Component, Piece));
		Component->SetCollisionProfileName(Piece.Solid ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
		Component->RegisterComponent();
	}
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	for (const FPVLamp& Lamp : Data.Lamps)
	{
		UPointLightComponent* Light = Add(NewObject<UPointLightComponent>(this));
		Light->SetRelativeLocation(Lamp.At);
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetIntensity(Lamp.Lumens);
		Light->SetUseTemperature(true);
		Light->SetTemperature(Lamp.Kelvin);
		Light->SetAttenuationRadius(Lamp.Radius);
		Light->SetSourceRadius(8.f);
		Light->RegisterComponent();
	}
	UDirectionalLightComponent* Sun = Add(NewObject<UDirectionalLightComponent>(this));
	Sun->SetRelativeRotation(FRotator(Data.Sun.X, Data.Sun.Y, 0.));
	Sun->SetIntensity(Data.SunLux);
	Sun->bAtmosphereSunLight = true;
	Sun->RegisterComponent();
	Add(NewObject<USkyAtmosphereComponent>(this))->RegisterComponent();
	USkyLightComponent* Sky = Add(NewObject<USkyLightComponent>(this));
	Sky->bRealTimeCapture = true;
	Sky->RegisterComponent();

	UPostProcessComponent* Look = Add(NewObject<UPostProcessComponent>(this));
	Look->bUnbound = true;
	FPostProcessSettings& Post = Look->Settings;
	const auto Set = [](auto& Flag, auto& Value, auto New) { Flag = true; Value = New; };
	Set(Post.bOverride_BloomIntensity, Post.BloomIntensity, 0.2f);
	Set(Post.bOverride_AutoExposureBias, Post.AutoExposureBias, 0.3f);
	Set(Post.bOverride_AutoExposureSpeedUp, Post.AutoExposureSpeedUp, 4.f);
	Set(Post.bOverride_AutoExposureSpeedDown, Post.AutoExposureSpeedDown, 3.f);
	// Des fenêtres en plein soleil côtoient des pièces sombres : l'exposition locale rapproche les deux.
	Set(Post.bOverride_LocalExposureHighlightContrastScale, Post.LocalExposureHighlightContrastScale, 0.6f);
	Set(Post.bOverride_LocalExposureShadowContrastScale, Post.LocalExposureShadowContrastScale, 0.75f);
	Set(Post.bOverride_MotionBlurAmount, Post.MotionBlurAmount, 0.25f);
	Look->RegisterComponent();
}

FTransform APVCircuit::GetGridSlot(int32 Slot, double& OutTotal) const
{
	OutTotal = -(60. + (Slot / 2) * 65. + (Slot % 2) * 30.);
	if (!Route.IsValid())
	{
		return FTransform(FVector(0., Slot * 40., 15.));
	}
	const FVector Forward = Route.Direction(float(OutTotal));
	const FVector Side = FVector::UpVector ^ Forward;
	return FTransform(Forward.Rotation(), Route.At(float(OutTotal)) + Side * (Slot % 2 ? 22. : -22.) + FVector(0., 0., 12.));
}
