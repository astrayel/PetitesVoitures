#include "Circuit/PVProp.h"

#include "Audio/PVAudio.h"
#include "Circuit/PVCircuit.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"

APVProp::APVProp()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(30.f);
	// Même mode que les voitures : un choc prédit sur le client resimule les deux corps ensemble.
	SetPhysicsReplicationMode(EPhysicsReplicationMode::Resimulation);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	RootComponent = Mesh;
}

void APVProp::Spawn(UWorld& World, const FPVPiece& InPiece)
{
	APVProp* Prop = World.SpawnActorDeferred<APVProp>(StaticClass(), FTransform::Identity, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	Prop->Piece = InPiece;
	Prop->FinishSpawning(APVCircuit::Dress(*Prop->Mesh, InPiece), false, nullptr, ESpawnActorScaleMethod::OverrideRootScale);
	Prop->OnRep_Piece();
}

void APVProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(APVProp, Piece, COND_InitialOnly);
	DOREPLIFETIME(APVProp, bBroken);
}

void APVProp::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (HasAuthority())
	{
		Mesh->OnComponentHit.AddDynamic(this, &APVProp::OnHit);
	}
}

void APVProp::OnRep_Piece()
{
	const FTransform Placed = APVCircuit::Dress(*Mesh, Piece);
	Mesh->SetWorldScale3D(Placed.GetScale3D());
	Mesh->SetNotifyRigidBodyCollision(HasAuthority() && Piece.Break > 0.f);
	Mesh->SetSimulatePhysics(true);
	Mesh->SetMassOverrideInKg(NAME_None, Piece.Mass);
	Mesh->PutRigidBodyToSleep();
	if (bBroken)
	{
		OnRep_Broken();
	}
}

void APVProp::OnHit(UPrimitiveComponent*, AActor*, UPrimitiveComponent*, FVector Impulse, const FHitResult&)
{
	if (!bBroken && Impulse.Size() > Piece.Break * Piece.Mass)
	{
		bBroken = true;
		OnRep_Broken();
		ForceNetUpdate();
	}
}

void APVProp::OnRep_Broken()
{
	Mesh->SetSimulatePhysics(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetVisibility(false);
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	UPVAudio::PlayAt(this, TEXT("break"), Mesh->Bounds.Origin);

	// Éclats purement visuels : ils ne touchent que le décor fixe et n'entrent donc pas dans la prédiction réseau.
	const FBox Bounds = Mesh->Bounds.GetBox();
	const FRandomStream Random(GetTypeHash(Piece.At));
	for (int32 i = 0; i < 14; ++i)
	{
		UStaticMeshComponent* Shard = NewObject<UStaticMeshComponent>(this);
		Shard->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")));
		Shard->SetMaterial(0, Mesh->GetMaterial(0));
		Shard->SetCollisionProfileName(TEXT("Debris"));
		Shard->SetUsingAbsoluteLocation(true);
		Shard->SetUsingAbsoluteRotation(true);
		Shard->SetUsingAbsoluteScale(true);
		Shard->SetWorldScale3D(Bounds.GetSize() * FVector(Random.FRandRange(0.1, 0.35), Random.FRandRange(0.1, 0.35), 0.04) / 100.);
		Shard->SetWorldLocationAndRotation(Random.RandPointInBox(Bounds), FRotator(Random.FRandRange(0., 360.), Random.FRandRange(0., 360.), 0.));
		Shard->RegisterComponent();
		Shard->SetSimulatePhysics(true);
		Shard->SetPhysicsLinearVelocity(Random.GetUnitVector() * 120.f + FVector(0., 0., 120.));
	}
}

void APVProp::Pose(const FTransform& Place, bool bNowBroken)
{
	Mesh->SetSimulatePhysics(false);
	SetActorLocationAndRotation(Place.GetLocation(), Place.GetRotation());
	if (bNowBroken && !bBroken)
	{
		bBroken = true;
		OnRep_Broken();
	}
}

void APVProp::ResetPose()
{
	bBroken = false;
	Mesh->SetVisibility(true);
	TInlineComponentArray<UStaticMeshComponent*> Shards(this);
	for (UStaticMeshComponent* Shard : Shards)
	{
		if (Shard != Mesh)
		{
			Shard->DestroyComponent();
		}
	}
	const FTransform Origin = APVCircuit::Dress(*Mesh, Piece);
	Pose(Origin, false);
}
