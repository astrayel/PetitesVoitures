#include "Vehicle/PVCar.h"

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
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Net/UnrealNetwork.h"
#include "PVData.h"
#include "PBDRigidsSolver.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "Physics/NetworkPhysicsComponent.h"
#include "Race/PVBot.h"
#include "Race/PVRace.h"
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
	Body->SetSimulatePhysics(true);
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
	bAutoDrive = FParse::Param(FCommandLine::Get(), TEXT("PVAutoDrive"));
	Dress();
}

void APVCar::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APVCar, Loadout);
}

void APVCar::Dress()
{
	FPVCarData Data;
	if (!PVData::Load(TEXT("Cars"), Loadout.Car, Data))
	{
		return;
	}
	Chassis = Loadout.Tune(Data.Chassis);
	PendingChassis = MakeShared<FPVChassis>(Chassis);
	Body->SetMassOverrideInKg(NAME_None, Chassis.Mass);

	const auto Fit = [](UStaticMeshComponent* Component, FName Name, auto Scale)
	{
		const FString Text = Name.ToString();
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Cars/%s.%s"), *Text, *Text)))
		{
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
	if (Fit(Shell, Data.Shell, [&](const FVector& Size) { return FVector(Data.Length / Size.X); }))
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
	Glow->SetVisibility(Loadout.Glow.A > 0);
	Glow->SetLightColor(Loadout.Glow);
}

void APVCar::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (!GetWorld()->IsGameWorld())
	{
		return;
	}

	// Avant BeginPlay : UNetworkPhysicsComponent y fige ses données côté thread physique.
	FPhysScene* Scene = GetWorld()->GetPhysicsScene();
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
		if (FMath::Abs(Progress.Total - StuckAt) > 60.)
		{
			StuckAt = Progress.Total;
			StuckSince = GetWorld()->GetTimeSeconds();
		}
	}
	if (Sim)
	{
		PushControls();
		PullSimulation(DeltaTime);
	}
}

void APVCar::PushControls()
{
	FPVCarSimInput* Input = Sim->GetProducerInputData_External();
	Input->Chassis = PendingChassis;
	Input->bLocallyControlled = IsLocallyControlled();
	if (Input->bLocallyControlled)
	{
		Input->Controls = FPVNetInput::FromControls(ReadControls());
	}
}

void APVCar::PullSimulation(float DeltaTime)
{
	for (int32 i = 0; i < Wheels.Num(); ++i)
	{
		WheelAngle[i] = FMath::Fmod(WheelAngle[i] + FMath::RadiansToDegrees(WheelSpeed[i] / Chassis.WheelRadius) * DeltaTime, 360.f);
	}
	while (Chaos::TSimCallbackOutputHandle<FPVCarSimOutput> Output = Sim->PopOutputData_External())
	{
		GroundedWheels = Output->GroundedWheels;
		ResimulatedSteps = Output->ResimulatedSteps;
		AppliedInputs = Output->AppliedInputs;
		for (int32 i = 0; i < Wheels.Num(); ++i)
		{
			// Sous 1 cm/s, bruit de la suspension : la roue est à l'arrêt.
			WheelSpeed[i] = FMath::Abs(Output->WheelSpeed[i]) < 1.f ? 0.f : Output->WheelSpeed[i];
			const FVector Location = PVVehicleModel::WheelAnchor(Chassis, i) - FVector::UpVector * Output->SuspensionLength[i];
			const float Steer = i < 2 ? Output->Steer * Chassis.MaxSteer : 0.f;
			// Cylindre de secours : axe Z couché. Roue modélisée : axe Y, demi-tour à droite et donc rotation inversée.
			const bool bTurned = bModelledWheels && (i & 1);
			Wheels[i]->SetRelativeLocationAndRotation(Location, FRotator(bTurned ? WheelAngle[i] : -WheelAngle[i], Steer + (bTurned ? 180.f : 0.f), bModelledWheels ? 0.f : 90.f));
		}
	}
}

FPVControls APVCar::ReadControls()
{
	const UWorld* World = GetWorld();
	const APVRace* Race = World->GetGameState<APVRace>();
	if (!Race || !Race->IsRunning())
	{
		return FPVControls();
	}
	const APVBot* Bot = GetController<APVBot>();
	const APVCircuit* Circuit = APVCircuit::Get(World);
	if ((Bot || bAutoDrive) && Circuit && Circuit->GetRoute().IsValid())
	{
		return Autopilot.Drive(Circuit->GetRoute(), Progress, GetActorTransform(), GetVelocity().Size(), World->GetTimeSeconds(), Bot ? Bot->Skill : 0.7f);
	}
	return Controls;
}

void APVCar::ServerRecover_Implementation()
{
	Recover();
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
	StuckSince = Now;
	const FPVRoute& Route = Circuit->GetRoute();
	float Here = float(Progress.Total);
	const auto IsTaken = [&]
	{
		for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
		{
			if (*It != this && FVector::Dist(It->GetActorLocation(), Route.At(Here)) < 45.) { return true; }
		}
		return false;
	};
	for (int32 Try = 0; Try < 12 && IsTaken(); ++Try)
	{
		Here -= 50.f;
	}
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
	Add(TEXT("Steer"), Axis, { { ECommand::SteerLeft, true }, { ECommand::SteerRight, false }, { ECommand::SteerStick, false } }, true,
		[this, Settings](const FInputActionValue& Value) { Controls.Steer = Value.Get<float>() * Settings->SteeringSensitivity; });
	Add(TEXT("Throttle"), Axis, { { ECommand::Accelerate, false }, { ECommand::Brake, true } }, true,
		[this](const FInputActionValue& Value) { Controls.Throttle = Value.Get<float>(); });
	Add(TEXT("Handbrake"), Button, { { ECommand::Handbrake, false } }, true, [this](const FInputActionValue& Value) { Controls.bHandbrake = Value.Get<bool>(); });
	Add(TEXT("Right"), Button, { { ECommand::Right, false } }, true, [this](const FInputActionValue& Value) { Controls.bRight = Value.Get<bool>(); });
	Add(TEXT("LookBack"), Button, { { ECommand::LookBack, false } }, true, [this](const FInputActionValue& Value) { bLookBack = Value.Get<bool>(); PlaceCamera(); });
	Add(TEXT("ChangeCamera"), Button, { { ECommand::ChangeCamera, false } }, false, [this](const FInputActionValue&) { ++CameraView; PlaceCamera(); });
	Add(TEXT("Recover"), Button, { { ECommand::Recover, false } }, false, [this](const FInputActionValue&) { ServerRecover(); });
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
	// Distance, hauteur, avancée : poursuite, poursuite serrée, capot.
	static const FVector Views[] = { { 90., 28., 0. }, { 58., 17., 0. }, { 0., 7., 6. } };
	const FVector& View = Views[CameraView % UE_ARRAY_COUNT(Views)];
	Arm->TargetArmLength = View.X;
	Arm->SocketOffset = FVector(View.Z, 0., View.Y);
	Arm->bEnableCameraLag = Arm->bEnableCameraRotationLag = View.X > 0. && !bLookBack;
	Arm->SetRelativeRotation(FRotator(0., bLookBack ? 180. : 0., 0.));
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
