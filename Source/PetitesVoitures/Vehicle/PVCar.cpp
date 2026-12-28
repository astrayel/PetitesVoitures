#include "Vehicle/PVCar.h"

#include "Audio/PVAudio.h"
#include "Camera/CameraComponent.h"
#include "Circuit/PVCircuit.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/CollisionProfile.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Game/PVGameMode.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Net/UnrealNetwork.h"
#include "PVData.h"
#include "PBDRigidsSolver.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "Physics/NetworkPhysicsComponent.h"
#include "Race/PVBot.h"
#include "Race/PVRace.h"
#include "Race/PVRules.h"
#include "Race/PVTelemetry.h"
#include "Settings/PVSettings.h"
#include "UI/PVHud.h"
#include "UObject/ConstructorHelpers.h"
#include "Vehicle/PVCarSim.h"

APVCar::APVCar()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(60.f);
	SetPhysicsReplicationMode(EPhysicsReplicationMode::Resimulation);

	// Le quantum de rotation par défaut (1 octet, 1,4°) suffirait à déclencher des resimulations en boucle.
	FRepMovement& Movement = GetReplicatedMovement_Mutable();
	Movement.RotationQuantizationLevel = ERotatorQuantization::ShortComponents;
	Movement.LocationQuantizationLevel = EVectorQuantization::RoundTwoDecimals;
	Movement.VelocityQuantizationLevel = EVectorQuantization::RoundTwoDecimals;

	Body = CreateDefaultSubobject<UBoxComponent>(TEXT("Body"));
	Body->SetBoxExtent(Chassis.HalfExtent);
	Body->SetCollisionProfileName(UCollisionProfile::Vehicle_ProfileName);
	// Une voiture qui suit, comme un carton qui vole, ne doit pas plaquer la caméra sur le pilote.
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetSimulatePhysics(true);
	// Le dessous et les flancs glissent : seuls les pneus accrochent, y compris au fond d'un looping ou contre un rebord.
	Slippery = CreateDefaultSubobject<UPhysicalMaterial>(TEXT("Slippery"));
	Slippery->Friction = 0.12f;
	Slippery->bOverrideRestitutionCombineMode = true;
	Slippery->RestitutionCombineMode = EFrictionCombineMode::Min;
	Slippery->bOverrideFrictionCombineMode = true;
	Slippery->FrictionCombineMode = EFrictionCombineMode::Min;
	Body->BodyInstance.SetMassOverride(Chassis.Mass);
	Body->BodyInstance.COMNudge = Chassis.CenterOfMass;
	Body->BodyInstance.bUseCCD = true;
	Body->SetLinearDamping(0.02f);
	Body->SetAngularDamping(0.8f);
	RootComponent = Body;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	const auto AddVisual = [this](FName Name, UStaticMesh* Mesh)
	{
		UStaticMeshComponent* Visual = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Visual->SetupAttachment(Body);
		Visual->SetStaticMesh(Mesh);
		Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return Visual;
	};
	Shell = AddVisual(TEXT("Shell"), Cube.Object);
	Shell->SetRelativeScale3D(Chassis.HalfExtent / 50.f);
	for (int32 i = 0; i < 4; ++i)
	{
		UStaticMeshComponent* Wheel = AddVisual(*FString::Printf(TEXT("Wheel%d"), i), Cylinder.Object);
		Wheel->SetRelativeScale3D(FVector(Chassis.WheelRadius / 50.f, Chassis.WheelRadius / 50.f, 0.04f));
		Wheels.Add(Wheel);
	}

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Body);
	Glow->SetRelativeLocation(FVector(0.f, 0.f, -4.f));
	Glow->SetIntensityUnits(ELightUnits::Lumens);
	Glow->SetIntensity(60.f);
	Glow->SetAttenuationRadius(60.f);
	Glow->SetCastShadows(false);
	Glow->SetVisibility(false);

	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(Body);
	Arm->ProbeSize = 3.f;
	Arm->bInheritPitch = Arm->bInheritRoll = false;
	Arm->CameraLagSpeed = 18.f;
	Arm->CameraRotationLagSpeed = 8.f;
	PlaceCamera();
	UCameraComponent* Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Arm);

	NetworkPhysics = CreateDefaultSubobject<UNetworkPhysicsComponent>(TEXT("NetworkPhysics"));
	NetworkPhysics->SetNetAddressable();
	NetworkPhysics->SetIsReplicated(true);
}

void APVCar::BeginPlay()
{
	Super::BeginPlay();
	bAutoDrive = FParse::Value(FCommandLine::Get(), TEXT("PVAutoDrive="), AutoDevice) || FParse::Param(FCommandLine::Get(), TEXT("PVAutoDrive"));
	Dress();
	Motor = UPVAudio::AddLoop(Body, TEXT("motor"));
	Skid = UPVAudio::AddLoop(Body, TEXT("skid"));
}

void APVCar::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APVCar, Loadout);
	DOREPLIFETIME(APVCar, Effect);
}

void APVCar::Dress()
{
	FPVCarData Data;
	if (!PVData::Load(TEXT("Cars"), Loadout.Car, Data))
	{
		return;
	}
	Stock = Loadout.Tune(Data.Chassis);
	SuspensionShown = Data.SuspensionShown;
	SteerShown = Data.SteerShown;
	bArms = Data.Arms;
	Shell->SetCustomPrimitiveDataVector4(0, FVector4(0., 0., 0., 0.));
	UpdateChassis();
	Body->SetMassOverrideInKg(NAME_None, Chassis.Mass);

	const auto Fit = [](UStaticMeshComponent* Component, FName Name, auto Scale)
	{
		const FString Text = Name.ToString();
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Cars/%s.%s"), *Text, *Text)))
		{
			// Les teintes de la voiture précédente masqueraient les matériaux de celle-ci.
			Component->EmptyOverrideMaterials();
			Component->SetStaticMesh(Mesh);
			Component->SetRelativeScale3D(Scale(Mesh->GetBoundingBox().GetSize()));
			return true;
		}
		return false;
	};
	// Les roues sont modélisées axe selon Y ; celles de droite sont retournées pour montrer leur jante.
	const FName Wheel = Loadout.Wheel.IsNone() ? Data.Wheel : Loadout.Wheel;
	bModelledWheels = true;
	for (UStaticMeshComponent* Component : Wheels)
	{
		bModelledWheels &= Fit(Component, Wheel, [&](const FVector& Size) { return FVector(2.f * Chassis.WheelRadius, Data.WheelWidth, 2.f * Chassis.WheelRadius) / Size; });
	}
	if (Fit(Shell, Data.Shell, [](const FVector&) { return FVector::OneVector; }))
	{
		Shell->SetRelativeLocation(FVector(0.f, 0.f, Data.ShellHeight));
	}
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	static const FVector2f Finishes[] = { { 0.25f, 0.f }, { 0.8f, 0.f }, { 0.35f, 1.f }, { 0.2f, 0.45f }, { 0.04f, 1.f } };
	const auto Colour = [&](UStaticMeshComponent* Component, const FColor& Value)
	{
		for (int32 i = 0; i < Component->GetNumMaterials(); ++i)
		{
			UMaterialInstanceDynamic* Material = Component->CreateDynamicMaterialInstance(i);
			Material->SetVectorParameterValue(TEXT("Paint"), FLinearColor(Value));
			Material->SetScalarParameterValue(TEXT("PaintRoughness"), Finishes[int32(Loadout.Finish)].X);
			Material->SetScalarParameterValue(TEXT("PaintMetallic"), Finishes[int32(Loadout.Finish)].Y);
		}
	};
	Paint = Loadout.Paint.A ? Loadout.Paint : Data.Paint;
	Colour(Shell, Paint);
	for (UStaticMeshComponent* Component : Wheels)
	{
		Colour(Component, Loadout.Rim.A ? Loadout.Rim : FColor(235, 235, 230));
	}
}

void APVCar::UpdateChassis()
{
	Chassis = Stock;
	const APVRace* Race = GetWorld()->GetGameState<APVRace>();
	(Race ? Race->GetHandling() : FPVHandling::All()[0]).Apply(Chassis);
	FPVLoadout::Apply(Effect, Chassis);
	if (!bPuppet && (Slippery->Restitution != Chassis.Bounce || Body->BodyInstance.InertiaTensorScale.X != Chassis.Inertia))
	{
		Slippery->Restitution = Chassis.Bounce;
		FPhysicsInterface::UpdateMaterial(Slippery->GetPhysicsMaterial(), Slippery);
		Body->BodyInstance.InertiaTensorScale = FVector(Chassis.Inertia);
		Body->BodyInstance.UpdateMassProperties();
	}
	PendingChassis = MakeShared<FPVChassis>(Chassis);
	// L'éclairage sous la voiture annonce l'effet ; sinon, néon choisi par le joueur.
	static const FColor Lights[] = { FColor(0, 0, 0, 0), FColor(255, 110, 10), FColor(60, 255, 60), FColor(40, 200, 255), FColor(120, 70, 20), FColor(255, 220, 30), FColor(255, 40, 220), FColor(110, 130, 255) };
	const FColor Light = Effect == EPVEffect::None ? Loadout.Glow : Lights[int32(Effect)];
	static const TCHAR* const Sounds[] = { nullptr, TEXT("boost"), TEXT("pickup"), TEXT("shield"), nullptr, nullptr, nullptr, TEXT("pulse") };
	if (Sounds[int32(Effect)])
	{
		UPVAudio::PlayAt(this, Sounds[int32(Effect)], GetActorLocation());
	}
	Glow->SetVisibility(Light.A > 0);
	Glow->SetLightColor(Light);
}

void APVCar::Affect(EPVEffect Value, float Seconds)
{
	if (Effect == EPVEffect::Shield && Value > EPVEffect::Shield)
	{
		return;
	}
	EffectEnd = GetWorld()->GetTimeSeconds() + Seconds;
	if (Effect != Value)
	{
		Effect = Value;
		UpdateChassis();
		ForceNetUpdate();
	}
}

void APVCar::Knock(const FVector& Velocity, float Spin)
{
	if (Effect != EPVEffect::Shield)
	{
		Body->AddImpulse(Velocity, NAME_None, true);
		Body->AddAngularImpulseInRadians(GetActorForwardVector() * Spin, NAME_None, true);
	}
}

void APVCar::OnHit(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, FVector Impulse, const FHitResult& Hit)
{
	if (APVGameMode* Mode = GetWorld()->GetAuthGameMode<APVGameMode>())
	{
		Mode->GetRules().Crash(*this, Cast<APVCar>(Other), Impulse, Hit.ImpactPoint);
	}
	const float Shock = float(Impulse.Size()) / Chassis.Mass;
	if (UPVTelemetry* Telemetry = GetWorld()->GetSubsystem<UPVTelemetry>())
	{
		Telemetry->Hit(*this, Other, Impulse / Chassis.Mass, Hit);
	}
	if (Shock > 60.f && GetWorld()->GetTimeSeconds() > NextCrashSound)
	{
		NextCrashSound = GetWorld()->GetTimeSeconds() + 0.15;
		UPVAudio::PlayAt(this, Shock > 350.f ? TEXT("crash_hard") : TEXT("crash_soft"), Hit.ImpactPoint, FMath::Clamp(Shock / 400.f, 0.2f, 1.f));
	}
}

void APVCar::Announce_Implementation(FName Sound)
{
	UPVAudio::PlayAt(this, Sound, GetActorLocation());
}

void APVCar::UpdateSound()
{
	const float Turning = FMath::Max(FMath::Abs(WheelSpeed[0]), FMath::Abs(WheelSpeed[2])) / Chassis.TopSpeed;
	UPVAudio::SetLoop(Motor, 0.12f + 0.4f * FMath::Min(Turning, 1.f), 0.55f + 1.7f * Turning);
	const float Slide = float(FMath::Abs(GetVelocity() | GetActorRightVector()));
	UPVAudio::SetLoop(Skid, GroundedWheels > 1 ? FMath::Clamp((Slide - 90.f) / 350.f, 0.f, 0.6f) : 0.f, FMath::Clamp(0.8f + Slide / 1500.f, 0.8f, 1.3f));
}

void APVCar::ServerUseItem_Implementation()
{
	if (APVGameMode* Mode = GetWorld()->GetAuthGameMode<APVGameMode>())
	{
		Mode->GetRules().UseItem(*this);
	}
}

void APVCar::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (!GetWorld()->IsGameWorld())
	{
		return;
	}

	Body->SetNotifyRigidBodyCollision(true);
	// Pas dans le constructeur : le moteur n'existe pas encore pour l'objet par défaut, et l'erreur fait échouer l'empaquetage.
	Body->SetPhysMaterialOverride(Slippery);
	Body->OnComponentHit.AddDynamic(this, &APVCar::OnHit);

	// Avant BeginPlay : UNetworkPhysicsComponent y fige ses données côté thread physique.
	FPhysScene* Scene = bPuppet ? nullptr : GetWorld()->GetPhysicsScene();
	Chaos::FPhysicsSolver* Solver = Scene ? Scene->GetSolver() : nullptr;
	if (Solver)
	{
		Sim = Solver->CreateAndRegisterSimCallbackObject_External<FPVCarSim>();
		Sim->Setup(Chassis, *this, Body->GetPhysicsObjectByName(NAME_None));
		NetworkPhysics->CreateDataHistory<FPVNetInput, FPVNetState>(Sim);
	}
}

void APVCar::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Sim)
	{
		NetworkPhysics->RemoveDataHistory();
		if (FPhysScene* Scene = GetWorld()->GetPhysicsScene())
		{
			Scene->GetSolver()->UnregisterAndFreeSimCallbackObject_External(Sim);
		}
		Sim = nullptr;
	}
	Super::EndPlay(Reason);
}

void APVCar::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (const APVCircuit* Circuit = APVCircuit::Get(GetWorld()); Circuit && Circuit->GetRoute().IsValid())
	{
		Progress.Update(Circuit->GetRoute(), GetActorLocation());
		// En course, seule compte l'avancée sur le tracé : aller et venir contre un rebord, c'est être coincé.
		const APVRace* Race = GetWorld()->GetGameState<APVRace>();
		if (Race && !IsArenaMode(Race->Mode) ? Progress.Total > StuckTotal + 60. : FVector::Dist(GetActorLocation(), StuckAt) > 60.)
		{
			StuckTotal = Progress.Total;
			StuckAt = GetActorLocation();
			StuckSince = GetWorld()->GetTimeSeconds();
		}
	}
	if (!bPuppet && HasAuthority() && Effect != EPVEffect::None && GetWorld()->GetTimeSeconds() > EffectEnd)
	{
		Effect = EPVEffect::None;
		UpdateChassis();
	}
	if (Sim)
	{
		Sent = Smooth(DeltaTime);
		PushControls();
		PullSimulation(DeltaTime);
	}
	UpdateSound();
}

void APVCar::PushControls()
{
	FPVCarSimInput* Input = Sim->GetProducerInputData_External();
	Input->Chassis = PendingChassis;
	Input->bLocallyControlled = IsLocallyControlled();
	if (Input->bLocallyControlled)
	{
		Input->Controls = FPVNetInput::FromControls(Sent);
	}
}

void APVCar::PullSimulation(float DeltaTime)
{
	while (Chaos::TSimCallbackOutputHandle<FPVCarSimOutput> Output = Sim->PopOutputData_External())
	{
		GroundedWheels = Output->GroundedWheels;
		ResimulatedSteps = Output->ResimulatedSteps;
		AppliedInputs = Output->AppliedInputs;
		Steer = Output->Steer;
		for (int32 i = 0; i < Wheels.Num(); ++i)
		{
			// Sous 1 cm/s, bruit de la suspension : la roue est à l'arrêt.
			Loads[i] = Output->Load[i];
			WheelSpeed[i] = FMath::Abs(Output->WheelSpeed[i]) < 1.f ? 0.f : Output->WheelSpeed[i];
			Suspension[i] = Output->SuspensionLength[i];
		}
	}
	PlaceWheels(DeltaTime);
}

void APVCar::PlaceWheels(float DeltaTime)
{
	FVector4 Travel;
	for (int32 i = 0; i < Wheels.Num(); ++i)
	{
		WheelAngle[i] = FMath::Fmod(WheelAngle[i] + FMath::RadiansToDegrees(WheelSpeed[i] / Chassis.WheelRadius) * DeltaTime, 360.f);
		const FVector Location = PVVehicleModel::WheelAnchor(Chassis, i) - FVector::UpVector * FMath::Max(Suspension[i], SuspensionShown);
		const float Yaw = i < 2 ? FMath::Clamp(Steer * Chassis.MaxSteer, -SteerShown, SteerShown) : 0.f;
		// Cylindre de secours : axe Z couché. Roue modélisée : axe Y, demi-tour à droite et donc rotation inversée.
		const bool bTurned = bModelledWheels && (i & 1);
		Wheels[i]->SetRelativeLocationAndRotation(Location, FRotator(bTurned ? WheelAngle[i] : -WheelAngle[i], Yaw + (bTurned ? 180.f : 0.f), bModelledWheels ? 0.f : 90.f));
		Travel[i] = Location.Z - Shell->GetRelativeLocation().Z;
	}
	if (bArms)
	{
		Shell->SetCustomPrimitiveDataVector4(0, Travel);
	}
}

APVCar* APVCar::SpawnPuppet(UWorld& World, const FPVLoadout& Look, const FString& Name)
{
	APVCar* Car = World.SpawnActorDeferred<APVCar>(StaticClass(), FTransform::Identity, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	Car->bPuppet = true;
	Car->SetReplicates(false);
	Car->Body->SetSimulatePhysics(false);
	Car->Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Car->Loadout = Look;
	Car->FinishSpawning(FTransform::Identity);
	APVRacer* Racer = World.SpawnActor<APVRacer>();
	Racer->SetReplicates(false);
	Racer->SetPlayerName(Name);
	Racer->SetOwner(Car);
	Car->SetPlayerState(Racer);
	// Un ralenti au milieu d'une vraie partie ne doit pas ajouter de concurrents au classement.
	if (APVRace* Race = World.GetGameState<APVRace>(); Race && !Race->bReplay)
	{
		Race->RemovePlayerState(Racer);
	}
	return Car;
}

void APVCar::Pose(const FTransform& Place, const FVector& Velocity, float NewSteer, EPVEffect NewEffect, float DeltaTime)
{
	SetActorTransform(Place);
	PuppetVelocity = Velocity;
	Steer = NewSteer;
	GroundedWheels = 4;
	const float Forward = float(Velocity | GetActorForwardVector());
	for (int32 i = 0; i < Wheels.Num(); ++i)
	{
		WheelSpeed[i] = Forward;
		Suspension[i] = Chassis.SuspensionTravel * 0.55f;
	}
	PlaceWheels(DeltaTime);
	if (Effect != NewEffect)
	{
		Effect = NewEffect;
		UpdateChassis();
	}
}

FPVControls APVCar::ReadControls()
{
	const UWorld* World = GetWorld();
	const APVRace* Race = World->GetGameState<APVRace>();
	const APVRacer* Racer = GetPlayerState<APVRacer>();
	const bool bFinished = Racer && Racer->FinishTime > 0.f;
	if (!Race || !Race->IsRunning() && !bFinished || Racer && Racer->bOut)
	{
		return FPVControls();
	}
	const APVBot* Bot = GetController<APVBot>();
	const APVCircuit* Circuit = APVCircuit::Get(World);
	if (Bot && Bot->Goal)
	{
		return Autopilot.Reach(*Bot->Goal, GetActorTransform(), GetVelocity().Size(), World->GetTimeSeconds());
	}
	// L'arrivée passée, la voiture finit seule son tour d'honneur.
	if ((Bot || bAutoDrive || bFinished) && Circuit && Circuit->GetRoute().IsValid())
	{
		return Autopilot.Drive(Circuit->GetRoute(), Progress, Chassis, GetActorTransform(), GetVelocity().Size(), World->GetTimeSeconds(), Bot ? Bot->Skill : 0.7f);
	}
	return Controls;
}

FPVControls APVCar::Smooth(float DeltaTime)
{
	FPVControls Wanted = ReadControls();
	if (!Cast<APlayerController>(GetController()) || bAutoDrive && AutoDevice.IsEmpty())
	{
		return Wanted;
	}
	// Sur le toit ou le flanc, la voiture se redresse d'elle-même, sans attendre la touche.
	const double Now = GetWorld()->GetTimeSeconds();
	if (GroundedWheels > 0 || GetActorUpVector().Z > 0.3)
	{
		UprightAt = Now;
	}
	Wanted.bRight |= Now - UprightAt > 0.6;
	if (AutoDevice == TEXT("clavier"))
	{
		// Un joueur relâche la touche dès que le braquage atteint à peu près ce qu'il veut.
		const float Missing = Wanted.Steer - Sent.Steer;
		KeySteer = Wanted.Steer = FMath::Abs(Wanted.Steer) > 0.12f && Missing * Wanted.Steer > 0.f ? FMath::Sign(Wanted.Steer) : 0.f;
		Wanted.Throttle = FMath::Abs(Wanted.Throttle) > 0.3f ? FMath::Sign(Wanted.Throttle) : 0.f;
		Controls.Steer = KeySteer;
	}
	else if (!AutoDevice.IsEmpty())
	{
		Controls.Steer = StickSteer = Wanted.Steer;
	}
	// Une touche est tout ou rien : chaque commande part en douceur, sans à-coup, et se relâche plus vite qu'elle ne s'établit. Le stick dose déjà.
	const auto Ease = [DeltaTime](float From, float& Rate, float To, float Seconds)
	{
		FMath::CriticallyDampedSmoothing(From, Rate, To, 0.f, DeltaTime, Seconds);
		if (FMath::Abs(To - From) < 0.01f)
		{
			Rate = 0.f;
			return To;
		}
		return FMath::Clamp(From, -1.f, 1.f);
	};
	const bool bStick = FMath::Abs(StickSteer) > FMath::Abs(KeySteer);
	const bool bRelease = FMath::Abs(Wanted.Steer) < FMath::Abs(Sent.Steer) || Wanted.Steer * Sent.Steer < 0.f;
	Wanted.Steer = Ease(Sent.Steer, SteerEase, Wanted.Steer, (bStick ? 0.05f : bRelease ? 0.08f : 0.15f) / UPVSettings::Get()->SteeringSpeed);
	const bool bLift = FMath::Abs(Wanted.Throttle) < FMath::Abs(Sent.Throttle);
	Wanted.Throttle = Ease(Sent.Throttle, ThrottleEase, Wanted.Throttle, bLift ? 0.1f : Wanted.Throttle < 0.f ? 0.13f : 0.2f);
	return Wanted;
}

void APVCar::ServerNextHandling_Implementation()
{
	if (APVRace* Race = GetWorld()->GetGameState<APVRace>())
	{
		Race->SetHandling((Race->GetHandlingIndex() + 1) % FPVHandling::All().Num());
		if (IsLocallyControlled())
		{
			UPVSettings::Get()->Feel = Race->GetHandlingIndex();
			UPVSettings::Get()->SaveSettings();
		}
	}
}

void APVCar::ServerRecover_Implementation()
{
	Recover();
}

bool APVCar::IsLost()
{
	const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
	const double Now = GetWorld()->GetTimeSeconds();
	// Une piste à rebords n'a pas d'abords : à côté ou dessous, on n'y remonte pas, inutile d'attendre.
	const bool bRimmed = Circuit->GetData().HalfWidth <= 0.f;
	const float Limit = bRimmed ? FMath::Min(Circuit->GetTrackLimit(), 130.f) : Circuit->GetTrackLimit();
	const double Below = Circuit->GetRoute().At(float(Progress.Total)).Z - GetActorLocation().Z;
	if (Progress.Offset <= Limit && !(bRimmed && Below > 45.))
	{
		OnTrackAt = Now;
		return false;
	}
	return Below > 120. || Progress.Offset > FMath::Max(3.f * Limit, 700.f) || Now - OnTrackAt > (bRimmed ? 0.5 : 4.);
}

void APVCar::Recover()
{
	const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Circuit || !Circuit->GetRoute().IsValid() || Now < NextRecover)
	{
		return;
	}
	NextRecover = Now + 2.;
	const FPVRoute& Route = Circuit->GetRoute();
	const APVRace* Race = GetWorld()->GetGameState<APVRace>();
	// En arène la progression n'est pas suivie : point de la boucle le plus proche.
	float Here = Race && IsArenaMode(Race->Mode) ? Route.Locate(GetActorLocation(), 0.f, Route.GetLength() * 0.5f) : float(Progress.Total);
	UE_LOG(LogPV, Display, TEXT("PVSAUVE ici=%.0f %s ecart=%.0f immobile=%.0f %s"), FMath::Wrap(Here, 0.f, Route.GetLength()), *GetActorLocation().ToCompactString(), Progress.Offset, GetStuckTime(), GetPlayerState() ? *GetPlayerState()->GetPlayerName() : TEXT("?"));
	const auto IsTaken = [&]
	{
		for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
		{
			if (*It != this && FVector::Dist(It->GetActorLocation(), Route.At(Here)) < 45.) { return true; }
		}
		return false;
	};
	Here = Route.Restart(Here);
	for (int32 Try = 0; Try < 12 && IsTaken(); ++Try)
	{
		Here = Route.Restart(Here - 50.f);
	}
	StuckSince = OnTrackAt = Now;
	StuckTotal = Here;
	// Le recul dépasse la fenêtre de recherche : sans cela la progression reste accrochée au tronçon quitté.
	ResetProgress(Here);
	SetActorLocationAndRotation(Route.At(Here) + FVector(0., 0., 12.), Route.Direction(Here).Rotation(), false, nullptr, ETeleportType::ResetPhysics);
	Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Body->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);
}

void APVCar::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	Mapping = NewObject<UInputMappingContext>(this);
	UEnhancedInputComponent* Input = CastChecked<UEnhancedInputComponent>(PlayerInputComponent);
	const UPVSettings* Settings = UPVSettings::Get();
	// Une action par effet ; plusieurs commandes peuvent l'alimenter, chacune avec son signe.
	const auto Add = [&](FName Name, EInputActionValueType Type, std::initializer_list<TPair<EPVCommand, bool>> Commands, bool bHeld, TFunction<void(const FInputActionValue&)> Do)
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = Type;
		// Clavier et manette mappés ensemble : la plus grande valeur l'emporte.
		Action->AccumulationBehavior = EInputActionAccumulationBehavior::TakeHighestAbsoluteValue;
		for (const TPair<EPVCommand, bool>& Command : Commands)
		{
			for (const bool bGamepad : { false, true })
			{
				const FKey Key = Settings->GetKey(Command.Key, bGamepad);
				if (Key.IsValid())
				{
					FEnhancedActionKeyMapping& Entry = Mapping->MapKey(Action, Key);
					if (Command.Value)
					{
						Entry.Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
					}
				}
			}
		}
		const auto Call = [Do](const FInputActionValue& Value) { Do(Value); };
		if (bHeld)
		{
			Input->BindActionValueLambda(Action, ETriggerEvent::Triggered, Call);
			Input->BindActionValueLambda(Action, ETriggerEvent::Completed, Call);
		}
		else
		{
			Input->BindActionValueLambda(Action, ETriggerEvent::Started, Call);
		}
	};
	using ECommand = EPVCommand;
	constexpr EInputActionValueType Axis = EInputActionValueType::Axis1D, Button = EInputActionValueType::Boolean;
	const auto Turn = [this] { Controls.Steer = FMath::Abs(StickSteer) > FMath::Abs(KeySteer) ? StickSteer : KeySteer; };
	Add(TEXT("Steer"), Axis, { { ECommand::SteerLeft, true }, { ECommand::SteerRight, false } }, true, [this, Turn](const FInputActionValue& Value)
	{
		KeySteer = Value.Get<float>();
		Turn();
	});
	Add(TEXT("Stick"), Axis, { { ECommand::SteerStick, false } }, true,
		[this, Turn](const FInputActionValue& Value)
		{
			// Zone morte, puis courbe douce au centre.
			const float Raw = Value.Get<float>();
			const float Push = FMath::Clamp((FMath::Abs(Raw) - 0.12f) / 0.85f, 0.f, 1.f);
			StickSteer = FMath::Sign(Raw) * Push * FMath::Sqrt(Push);
			Turn();
		});
	Add(TEXT("Throttle"), Axis, { { ECommand::Accelerate, false }, { ECommand::Brake, true } }, true,
		[this](const FInputActionValue& Value) { Controls.Throttle = Value.Get<float>(); });
	Add(TEXT("Handbrake"), Button, { { ECommand::Handbrake, false } }, true, [this](const FInputActionValue& Value) { Controls.bHandbrake = Value.Get<bool>(); });
	Add(TEXT("Right"), Button, { { ECommand::Right, false } }, true, [this](const FInputActionValue& Value) { Controls.bRight = Value.Get<bool>(); });
	Add(TEXT("LookBack"), Button, { { ECommand::LookBack, false } }, true, [this](const FInputActionValue& Value) { bLookBack = Value.Get<bool>(); PlaceCamera(); });
	Add(TEXT("ChangeCamera"), Button, { { ECommand::ChangeCamera, false } }, false, [this](const FInputActionValue&) { NextCamera(); });
	Add(TEXT("UseItem"), Button, { { ECommand::UseItem, false } }, false, [this](const FInputActionValue&) { ServerUseItem(); });
	Add(TEXT("Recover"), Button, { { ECommand::Recover, false } }, false, [this](const FInputActionValue&) { ServerRecover(); });
	Add(TEXT("NextHandling"), Button, { { ECommand::NextHandling, false } }, false, [this](const FInputActionValue&) { ServerNextHandling(); });
	Add(TEXT("Mark"), Button, { { ECommand::Mark, false } }, false, [this](const FInputActionValue&) { GetWorld()->GetSubsystem<UPVTelemetry>()->Mark(*this); });
	Add(TEXT("Pause"), Button, { { ECommand::Pause, false } }, false, [this](const FInputActionValue&)
	{
		if (const APlayerController* Player = GetController<APlayerController>(); Player && Player->GetHUD<APVHud>())
		{
			Player->GetHUD<APVHud>()->TogglePause();
		}
	});
}

void APVCar::PlaceCamera()
{
	// Distance, hauteur, avancée, plongée : vue haute qui montre la piste, poursuite, poursuite serrée, capot.
	static const struct { double Back, Up, Ahead, Pitch; } Views[] = { { 105., 46., 0., -9. }, { 90., 28., 0., 0. }, { 58., 17., 0., 0. }, { 0., 7., 6., 0. } };
	const auto& View = Views[CameraView % UE_ARRAY_COUNT(Views)];
	Arm->TargetArmLength = View.Back;
	Arm->SocketOffset = FVector(View.Ahead, 0., View.Up);
	Arm->bEnableCameraLag = Arm->bEnableCameraRotationLag = View.Back > 0. && !bLookBack;
	Arm->SetRelativeRotation(FRotator(View.Pitch, bLookBack ? 180. : 0., 0.));
}

void APVCar::PawnClientRestart()
{
	Super::PawnClientRestart();
	const APlayerController* Player = Cast<APlayerController>(GetController());
	if (const ULocalPlayer* LocalPlayer = Player ? Player->GetLocalPlayer() : nullptr; LocalPlayer && Mapping)
	{
		if (auto* Subsystem = LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		{
			Subsystem->ClearAllMappings();
			Subsystem->AddMappingContext(Mapping, 0);
		}
	}
}
