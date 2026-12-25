#include "Vehicle/PVCar.h"

#include "Camera/CameraComponent.h"
#include "Circuit/PVCircuit.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/CollisionProfile.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Misc/CommandLine.h"
#include "PBDRigidsSolver.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "Physics/NetworkPhysicsComponent.h"
#include "Race/PVBot.h"
#include "Race/PVRace.h"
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

	USpringArmComponent* Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(Body);
	Arm->TargetArmLength = 90.f;
	Arm->SocketOffset = FVector(0.f, 0.f, 28.f);
	Arm->ProbeSize = 3.f;
	Arm->bInheritPitch = Arm->bInheritRoll = false;
	Arm->bEnableCameraLag = Arm->bEnableCameraRotationLag = true;
	Arm->CameraLagSpeed = 18.f;
	Arm->CameraRotationLagSpeed = 8.f;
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
			Wheels[i]->SetRelativeLocationAndRotation(Location, FRotator(-WheelAngle[i], i < 2 ? Output->Steer * Chassis.MaxSteer : 0.f, 90.f));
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
	const FPVRoute& Route = Circuit->GetRoute();
	const float Here = float(Progress.Total);
	SetActorLocationAndRotation(Route.At(Here) + FVector(0., 0., 12.), Route.Direction(Here).Rotation(), false, nullptr, ETeleportType::ResetPhysics);
	Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Body->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);
}

void APVCar::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	const auto MakeAction = [this](FName Name, EInputActionValueType Type)
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = Type;
		return Action;
	};
	SteerAction = MakeAction(TEXT("Steer"), EInputActionValueType::Axis1D);
	ThrottleAction = MakeAction(TEXT("Throttle"), EInputActionValueType::Axis1D);
	HandbrakeAction = MakeAction(TEXT("Handbrake"), EInputActionValueType::Boolean);
	RightAction = MakeAction(TEXT("Right"), EInputActionValueType::Boolean);
	RecoverAction = MakeAction(TEXT("Recover"), EInputActionValueType::Boolean);

	Mapping = NewObject<UInputMappingContext>(this);
	const auto MapAxis = [this](UInputAction* Action, FKey Key, bool bNegative)
	{
		FEnhancedActionKeyMapping& Entry = Mapping->MapKey(Action, Key);
		if (bNegative)
		{
			Entry.Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
		}
	};
	MapAxis(SteerAction, EKeys::Right, false);
	MapAxis(SteerAction, EKeys::Left, true);
	MapAxis(SteerAction, EKeys::Gamepad_LeftX, false);
	MapAxis(ThrottleAction, EKeys::Up, false);
	MapAxis(ThrottleAction, EKeys::Down, true);
	MapAxis(ThrottleAction, EKeys::Gamepad_RightTriggerAxis, false);
	MapAxis(ThrottleAction, EKeys::Gamepad_LeftTriggerAxis, true);
	Mapping->MapKey(HandbrakeAction, EKeys::SpaceBar);
	Mapping->MapKey(HandbrakeAction, EKeys::Gamepad_FaceButton_Bottom);
	Mapping->MapKey(RightAction, EKeys::R);
	Mapping->MapKey(RightAction, EKeys::Gamepad_FaceButton_Top);
	Mapping->MapKey(RecoverAction, EKeys::BackSpace);
	Mapping->MapKey(RecoverAction, EKeys::Gamepad_Special_Left);

	UEnhancedInputComponent* Input = CastChecked<UEnhancedInputComponent>(PlayerInputComponent);
	const auto Bind = [this, Input](UInputAction* Action, TFunction<void(const FInputActionValue&)> Setter)
	{
		for (const ETriggerEvent Event : { ETriggerEvent::Triggered, ETriggerEvent::Completed })
		{
			Input->BindActionValueLambda(Action, Event, [Setter](const FInputActionValue& Value) { Setter(Value); });
		}
	};
	Bind(SteerAction, [this](const FInputActionValue& Value) { Controls.Steer = Value.Get<float>(); });
	Bind(ThrottleAction, [this](const FInputActionValue& Value) { Controls.Throttle = Value.Get<float>(); });
	Bind(HandbrakeAction, [this](const FInputActionValue& Value) { Controls.bHandbrake = Value.Get<bool>(); });
	Input->BindActionValueLambda(RecoverAction, ETriggerEvent::Started, [this](const FInputActionValue&) { ServerRecover(); });
	Bind(RightAction, [this](const FInputActionValue& Value) { Controls.bRight = Value.Get<bool>(); });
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
