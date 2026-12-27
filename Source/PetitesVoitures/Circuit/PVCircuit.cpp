#include "Circuit/PVCircuit.h"

#include "Circuit/PVProp.h"
#include "Circuit/PVTrackside.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "PVData.h"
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
	const TCHAR* Folder = Name.Contains(TEXT("__")) ? TEXT("Surfaces") : TEXT("Props");
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, Shape ? *Shape : *FString::Printf(TEXT("/Game/%s/%s.%s"), Folder, *Name, *Name));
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
	if (Piece.Size.X > 0.)
	{
		Scale = Piece.Size / Bounds.GetSize();
	}
	else if (Piece.Size.Z > 0.)
	{
		Scale = FVector(Piece.Size.Z / Bounds.GetSize().Z);
		if (bMissing)
		{
			// Une hauteur de 5 m ne doit pas barrer la piste d'un cube de 5 m de côté.
			Scale *= FVector(0.3, 0.3, 1.);
		}
	}
	const FRotator Rotation(Piece.Rotation.X, Piece.Rotation.Y, Piece.Rotation.Z);
	const FVector Base(Bounds.GetCenter().X, Bounds.GetCenter().Y, Bounds.Min.Z);
	return FTransform(Rotation, Piece.At - Rotation.RotateVector(Base * Scale), Scale);
}

void APVCircuit::Build()
{
	if (Route.IsValid() || !PVData::Load(TEXT("Circuits"), CircuitId, Data))
	{
		return;
	}
	Route.Build(Data.Route);

	const auto Add = [this]<typename T>(T* Component)
	{
		Component->SetupAttachment(RootComponent);
		return Component;
	};
	const auto Place = [&](const TArray<FPVPiece>& Pieces)
	{
		TMap<TTuple<FName, FName, bool>, UInstancedStaticMeshComponent*> Groups;
		for (const FPVPiece& Piece : Pieces)
		{
			if (Piece.Mass > 0.f)
			{
				continue;
			}
			// Un rayon de magasin compte des centaines d'objets identiques : un seul composant par aspect.
			UInstancedStaticMeshComponent*& Component = Groups.FindOrAdd({ Piece.Mesh, Piece.Material, Piece.Solid });
			if (!Component)
			{
				Component = Add(NewObject<UInstancedStaticMeshComponent>(this));
				Component->SetCollisionProfileName(Piece.Solid ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
			}
			const FTransform First = Dress(*Component, Piece);
			TArray<FTransform> Copies;
			for (int32 i = 0; i < Piece.Count.X * Piece.Count.Y * Piece.Count.Z; ++i)
			{
				const FVector Cell(i % Piece.Count.X, i / Piece.Count.X % Piece.Count.Y, i / (Piece.Count.X * Piece.Count.Y));
				FTransform& Copy = Copies.Add_GetRef(First);
				Copy.AddToTranslation(First.GetRotation().RotateVector(Cell * Piece.Step));
			}
			Component->AddInstances(Copies, false);
		}
		for (const auto& [Look, Component] : Groups)
		{
			Component->RegisterComponent();
		}
	};
	Place(Data.Pieces);
	// Le balisage sonde le décor : il vient une fois celui-ci en place.
	Place(PVTrackside::Mark(*GetWorld(), Route, Data));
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
		Light->SetLightColor(FLinearColor(Lamp.Color));
		Light->SetAttenuationRadius(Lamp.Radius);
		Light->SetSourceRadius(8.f);
		Light->RegisterComponent();
	}
	UDirectionalLightComponent* Sun = Add(NewObject<UDirectionalLightComponent>(this));
	Sun->SetRelativeRotation(FRotator(Data.Sun.X, Data.Sun.Y, 0.));
	// Au-delà, l'éclairage mis en cache par Lumen sature ; l'exposition automatique rend le même soleil.
	Sun->SetIntensity(FMath::Min(Data.SunLux, 10000.f));
	Sun->bAtmosphereSunLight = true;
	Sun->RegisterComponent();
	Add(NewObject<USkyAtmosphereComponent>(this))->RegisterComponent();
	USkyLightComponent* Sky = Add(NewObject<USkyLightComponent>(this));
	Sky->bRealTimeCapture = Data.NightGlow <= 0.f;
	if (Data.NightGlow > 0.f)
	{
		Sky->SourceType = SLS_SpecifiedCubemap;
		Sky->Cubemap = LoadObject<UTextureCube>(nullptr, TEXT("/Engine/EngineResources/GrayLightTextureCube.GrayLightTextureCube"));
		Sky->SetIntensity(Data.NightGlow);
		Sky->SetLightColor(FLinearColor(0.35f, 0.45f, 0.8f));
	}
	Sky->RegisterComponent();
	if (Data.Fog > 0.f || Data.NightGlow <= 0.f)
	{
		// Le jour, une brume légère fond l'horizon : au-delà du décor, le sol de l'atmosphère est noir.
		UExponentialHeightFogComponent* Fog = Add(NewObject<UExponentialHeightFogComponent>(this));
		Fog->SetFogDensity(FMath::Max(Data.Fog, 0.004f));
		Fog->SetVolumetricFog(Data.Fog > 0.f);
		Fog->RegisterComponent();
	}

	UPostProcessComponent* Look = Add(NewObject<UPostProcessComponent>(this));
	Look->bUnbound = true;
	FPostProcessSettings& Post = Look->Settings;
#define PV_LOOK(Name, Value) Post.bOverride_##Name = true; Post.Name = Value
	PV_LOOK(BloomIntensity, 0.2f);
	PV_LOOK(AutoExposureBias, Data.Exposure + 0.2f);
	// EV100 : de la nuit éclairée au plein soleil.
	PV_LOOK(AutoExposureMinBrightness, -4.f);
	PV_LOOK(AutoExposureMaxBrightness, 17.f);
	PV_LOOK(AutoExposureSpeedUp, 4.f);
	PV_LOOK(AutoExposureSpeedDown, 3.f);
	// Des fenêtres en plein soleil côtoient des pièces sombres : l'exposition locale rapproche les deux.
	PV_LOOK(LocalExposureHighlightContrastScale, 0.5f);
	PV_LOOK(LocalExposureShadowContrastScale, 0.65f);
	PV_LOOK(MotionBlurAmount, 0.12f);
#undef PV_LOOK
	Look->RegisterComponent();
}

float APVCircuit::GetTrackLimit() const
{
	const float Half = PVTrackside::HalfWidth(Data);
	return Half > 0.f ? Half + 60.f : Data.MaxOffset;
}

FTransform APVCircuit::GetGridSlot(int32 Slot, double& OutTotal) const
{
	// En quinconce, plus d'une voiture d'écart entre deux de la même file ; douze places tiennent dans la ligne droite de kit.py (GRID).
	constexpr double First = 70., Pitch = 58.;
	OutTotal = -(First + Slot * Pitch);
	if (!Route.IsValid())
	{
		return FTransform(FVector(0., Slot * 40., 15.));
	}
	// Toute la grille dans l'axe de la ligne de départ ; kit.py place celle-ci au bout d'une ligne droite. La trajectoire donne la hauteur.
	const FVector Here = Route.At(float(OutTotal));
	const FVector Axis = Data.Arena ? Route.Direction(float(OutTotal)) : (Route.At(60.f) - Route.At(-700.f)).GetSafeNormal2D();
	const FVector Centre = Data.Arena ? Here : FVector(FVector2D(Route.At(0.f) + Axis * OutTotal), Here.Z);
	return FTransform(Axis.Rotation(), Centre + (FVector::UpVector ^ Axis) * (Slot % 2 ? 1. : -1.) * (Data.HalfWidth > 0.f ? FMath::Clamp(Data.HalfWidth * 0.35, 25., 55.) : 38.) + FVector(0., 0., 12.));
}
