#include "Game/PsycheExplorer.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/PsycheDirector.h"
#include "Game/PsycheForest.h"
#include "Game/PsycheMeshTools.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundBase.h"

namespace
{
	constexpr float HalfHeight = 62.f;
	constexpr float BodyRadius = 26.f;

	USoundBase* LoadCharacterSound(const TCHAR* Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/Psyche/Audio/%s.%s"), Name, Name);
		return LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

APsycheExplorer::APsycheExplorer()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(BodyRadius, HalfHeight);
	if (USkeletalMeshComponent* Unused = GetMesh())
	{
		// The witch is made of code-posed parts, so the usual skeletal mesh stays empty.
		Unused->SetVisibility(false);
		Unused->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;
	UCharacterMovementComponent* Mover = GetCharacterMovement();
	Mover->bOrientRotationToMovement = true;
	Mover->RotationRate = FRotator(0.0, 520.0, 0.0);
	Mover->MaxWalkSpeed = WalkSpeed;
	Mover->MaxAcceleration = 1500.f;
	Mover->BrakingDecelerationWalking = 1600.f;
	Mover->JumpZVelocity = 430.f;
	Mover->AirControl = 0.35f;
	Mover->MaxStepHeight = 38.f;
	Mover->SetWalkableFloorAngle(52.f);

	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
	Boom->SetupAttachment(GetCapsuleComponent());
	Boom->SetRelativeLocation(FVector(0.0, 0.0, 120.0 - HalfHeight));
	Boom->TargetArmLength = 340.f;
	Boom->bUsePawnControlRotation = true;
	Boom->bEnableCameraLag = true;
	Boom->CameraLagSpeed = 12.f;
	Boom->ProbeSize = 14.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Boom, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;
	Camera->SetFieldOfView(80.f);

	PuppetRoot = CreateDefaultSubobject<USceneComponent>(TEXT("PuppetRoot"));
	PuppetRoot->SetupAttachment(GetCapsuleComponent());
	PuppetRoot->SetRelativeLocation(FVector(0.0, 0.0, -HalfHeight));
}

void APsycheExplorer::BeginPlay()
{
	Super::BeginPlay();
	Director = APsycheDirector::Find(this);
	for (TActorIterator<APsycheForest> It(GetWorld()); It; ++It)
	{
		Forest = *It;
		break;
	}
	if (Forest && Forest->IsGrown())
	{
		// Stand exactly on the grown ground, wherever the start was placed.
		FVector At = GetActorLocation();
		At.Z = Forest->GetGroundHeight(At) + HalfHeight + 4.0;
		SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
	}
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	BuildPuppet();
	for (const TCHAR* Name : {TEXT("S_Step1"), TEXT("S_Step2"), TEXT("S_Step3")})
	{
		if (USoundBase* Sound = LoadCharacterSound(Name))
		{
			StepSounds.Add(Sound);
		}
	}
	BiteSound = LoadCharacterSound(TEXT("S_Bite"));
	if (APlayerController* Player = Cast<APlayerController>(GetController()))
	{
		Player->SetInputMode(FInputModeGameOnly());
		Player->SetShowMouseCursor(false);
	}
}

// ---------------------------------------------------------------- input

void APsycheExplorer::BuildInput()
{
	if (InputContext)
	{
		return;
	}
	const auto NewAction = [this](EInputActionValueType Type)
	{
		UInputAction* Action = NewObject<UInputAction>(this);
		Action->ValueType = Type;
		return Action;
	};
	InputContext = NewObject<UInputMappingContext>(this);
	MoveAction = NewAction(EInputActionValueType::Axis2D);
	LookMouseAction = NewAction(EInputActionValueType::Axis2D);
	LookStickAction = NewAction(EInputActionValueType::Axis2D);
	JumpAction = NewAction(EInputActionValueType::Boolean);
	RunAction = NewAction(EInputActionValueType::Boolean);
	EatAction = NewAction(EInputActionValueType::Boolean);
	RestartAction = NewAction(EInputActionValueType::Boolean);

	// X is right, Y is forward. Keys give X, so forward and back are swizzled onto Y.
	const auto MapMove = [this](const FKey& Key, bool bForward, bool bNegative)
	{
		FEnhancedActionKeyMapping& Mapping = InputContext->MapKey(MoveAction, Key);
		if (bNegative)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(InputContext));
		}
		if (bForward)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(InputContext));
		}
	};
	MapMove(EKeys::W, true, false);
	MapMove(EKeys::Up, true, false);
	MapMove(EKeys::S, true, true);
	MapMove(EKeys::Down, true, true);
	MapMove(EKeys::D, false, false);
	MapMove(EKeys::Right, false, false);
	MapMove(EKeys::A, false, true);
	MapMove(EKeys::Left, false, true);
	InputContext->MapKey(MoveAction, EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(InputContext));
	InputContext->MapKey(LookMouseAction, EKeys::Mouse2D);
	InputContext->MapKey(LookStickAction, EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(InputContext));
	InputContext->MapKey(JumpAction, EKeys::SpaceBar);
	InputContext->MapKey(JumpAction, EKeys::Gamepad_FaceButton_Bottom);
	InputContext->MapKey(RunAction, EKeys::LeftShift);
	InputContext->MapKey(RunAction, EKeys::Gamepad_LeftThumbstick);
	InputContext->MapKey(EatAction, EKeys::E);
	InputContext->MapKey(EatAction, EKeys::Gamepad_FaceButton_Left);
	InputContext->MapKey(RestartAction, EKeys::R);
}

void APsycheExplorer::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	BuildInput();
	if (const APlayerController* Player = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Player->GetLocalPlayer()))
		{
			Subsystem->AddMappingContext(InputContext, 0);
		}
	}
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Input)
	{
		return;
	}
	Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &APsycheExplorer::Move);
	Input->BindAction(LookMouseAction, ETriggerEvent::Triggered, this, &APsycheExplorer::LookMouse);
	Input->BindAction(LookStickAction, ETriggerEvent::Triggered, this, &APsycheExplorer::LookStick);
	Input->BindAction(JumpAction, ETriggerEvent::Started, this, &ACharacter::Jump);
	Input->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
	Input->BindAction(RunAction, ETriggerEvent::Started, this, &APsycheExplorer::StartRun);
	Input->BindAction(RunAction, ETriggerEvent::Completed, this, &APsycheExplorer::StopRun);
	Input->BindAction(EatAction, ETriggerEvent::Started, this, &APsycheExplorer::Eat);
	Input->BindAction(RestartAction, ETriggerEvent::Started, this, &APsycheExplorer::StartOver);
}

void APsycheExplorer::Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	const FRotator Heading(0.0, GetControlRotation().Yaw, 0.0);
	AddMovementInput(FRotationMatrix(Heading).GetUnitAxis(EAxis::X), static_cast<float>(Axis.Y));
	AddMovementInput(FRotationMatrix(Heading).GetUnitAxis(EAxis::Y), static_cast<float>(Axis.X));
}

void APsycheExplorer::LookMouse(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(static_cast<float>(Axis.X) * MouseSensitivity);
	AddControllerPitchInput(static_cast<float>(-Axis.Y) * MouseSensitivity);
}

void APsycheExplorer::LookStick(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	// Controller input is scaled by 2.5 degrees per unit in the default player controller.
	const float Step = StickTurnRate * GetWorld()->GetDeltaSeconds() / 2.5f;
	AddControllerYawInput(static_cast<float>(Axis.X) * Step);
	AddControllerPitchInput(static_cast<float>(-Axis.Y) * Step * 0.7f);
}

void APsycheExplorer::StartRun()
{
	GetCharacterMovement()->MaxWalkSpeed = RunSpeed;
}

void APsycheExplorer::StopRun()
{
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
}

void APsycheExplorer::Eat()
{
	TryEat();
}

void APsycheExplorer::StartOver()
{
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
}

// ---------------------------------------------------------------- eating

bool APsycheExplorer::CanEat() const
{
	return Forest && Director && EatClock < 0.f && !Director->HasStarted() && Forest->FindMushroom(GetActorLocation(), EatReach) != INDEX_NONE;
}

bool APsycheExplorer::TryEat()
{
	if (!CanEat())
	{
		return false;
	}
	EatIndex = Forest->FindMushroom(GetActorLocation(), EatReach);
	EatClock = 0.f;
	bBitten = false;
	Forest->EatMushroom(EatIndex);
	return true;
}

// ---------------------------------------------------------------- puppet

void APsycheExplorer::BuildPuppet()
{
	Witch = psy::makeWitch();
	if (UMaterialInterface* Paint = PsycheMesh::LoadMaterial(TEXT("M_PsycheCharacter")))
	{
		PaintMaterial = UMaterialInstanceDynamic::Create(Paint, this);
	}
	UMaterialInterface* Ink = PsycheMesh::LoadMaterial(TEXT("M_PsycheCharacterInk"));
	for (const psy::PuppetPart& Part : Witch.parts)
	{
		UProceduralMeshComponent* PartMesh = NewObject<UProceduralMeshComponent>(this);
		PartMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PartMesh->SetCastShadow(false);
		PartMesh->BoundsScale = 1.5f;
		PartMesh->SetupAttachment(PuppetRoot);
		PartMesh->RegisterComponent();
		PsycheMesh::AddPuppetPart(PartMesh, Part, PaintMaterial, Ink);
		PuppetParts.Add(PartMesh);
	}
	ShadowPart = NewObject<UProceduralMeshComponent>(this);
	ShadowPart->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ShadowPart->SetCastShadow(false);
	ShadowPart->BoundsScale = 4.f;
	// Its vertices are world positions, like the ground it lies on.
	ShadowPart->SetUsingAbsoluteLocation(true);
	ShadowPart->SetUsingAbsoluteRotation(true);
	ShadowPart->SetUsingAbsoluteScale(true);
	ShadowPart->SetupAttachment(GetCapsuleComponent());
	ShadowPart->RegisterComponent();
	ShadowPart->SetWorldTransform(FTransform::Identity);
	UpdatePuppet();
}

void APsycheExplorer::UpdatePuppet()
{
	psy::PoseInput Pose;
	Pose.time = PuppetTime;
	Pose.speed = ShownSpeed;
	Pose.stride = Stride;
	Pose.airborne = GetCharacterMovement()->IsFalling();
	Pose.eat = EatClock >= 0.f ? FMath::Clamp(EatClock / FMath::Max(0.1f, EatTime), 0.f, 1.f) : -1.f;
	Pose.wonder = Director ? FMath::Max(Director->GetWonder(), bHasBitten ? 0.03f : 0.f) : 0.f;
	std::vector<psy::Xform> Joints;
	psy::poseWitch(Witch, Pose, Joints);
	for (int32 i = 0; i < PuppetParts.Num(); ++i)
	{
		const psy::Xform& Joint = Joints[static_cast<size_t>(i)];
		PuppetParts[i]->SetRelativeTransform(PsycheMesh::ToUnreal(Joint));
		PuppetParts[i]->SetVisibility(Joint.scale.x > 0.01f);
	}
	UpdateShadow(Pose);
}

void APsycheExplorer::UpdateShadow(const psy::PoseInput& Pose)
{
	const psy::Forest* Ground = Forest ? Forest->GetData() : nullptr;
	if (!Ground || !ShadowPart)
	{
		return;
	}
	// During the transformation the shadow keeps its own time, turns away from the sun and acts alone.
	const float Drift = Director ? Director->GetShadowDrift() : 0.f;
	const float ShadowClock = Director ? Director->GetClock() : 0.f;
	psy::PoseInput Own = Pose;
	Own.time = Pose.time * (1.f - 0.5f * FMath::Min(1.f, Drift)) - 0.8f * Drift;
	Own.stride = Pose.stride - 1.4f * Drift;
	if (Drift > 0.5f && FMath::Sin(ShadowClock * 0.9f) > 0.2f)
	{
		Own.eat = 0.5f;
	}
	std::vector<psy::Xform> Joints;
	psy::poseWitch(Witch, Own, Joints);

	const FVector Sun = PsycheMesh::ToUnreal(Ground->sunDir);
	const FRotator Facing(0.0, GetActorRotation().Yaw, 0.0);
	const float Turn = Drift * 0.9f * FMath::Sin(ShadowClock * 0.55f);
	const FVector LocalSun = Facing.UnrotateVector(Sun.RotateAngleAxis(static_cast<double>(FMath::RadiansToDegrees(Turn)), FVector::UpVector));
	std::vector<psy::V3> Flat;
	std::vector<uint32_t> Tris;
	psy::castShadow(Witch, Joints, PsycheMesh::ToCore(LocalSun), Flat, Tris);

	const FVector Feet = GetActorLocation() - FVector(0.0, 0.0, HalfHeight);
	psy::Mesh Patch;
	Ground->shadowPatch(Flat, Tris, PsycheMesh::ToCore(Feet), FMath::DegreesToRadians(static_cast<float>(Facing.Yaw)), Patch);
	PsycheMesh::AddSection(ShadowPart, 0, Patch, Forest->GetShadeMaterial(), false);

	if (PaintMaterial)
	{
		PaintMaterial->SetScalarParameterValue(TEXT("ShadeHere"), Ground->shadowAt(PsycheMesh::ToCore(Feet)));
	}
}

void APsycheExplorer::KeepInside()
{
	const FVector At = GetActorLocation();
	const double Distance = At.Size2D();
	if (Distance > psy::Forest::PlayRadius)
	{
		const double Pull = psy::Forest::PlayRadius / Distance;
		SetActorLocation(FVector(At.X * Pull, At.Y * Pull, At.Z), true);
	}
	// Never fall out of the world, whatever happens.
	if (Forest && Forest->IsGrown())
	{
		const float Ground = Forest->GetGroundHeight(At);
		if (At.Z < Ground - 150.f)
		{
			SetActorLocation(FVector(At.X, At.Y, Ground + HalfHeight + 5.f), false, nullptr, ETeleportType::TeleportPhysics);
			GetCharacterMovement()->Velocity = FVector::ZeroVector;
		}
	}
}

void APsycheExplorer::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	KeepInside();

	const float Speed = static_cast<float>(GetVelocity().Size2D());
	ShownSpeed = FMath::FInterpTo(ShownSpeed, Speed, DeltaSeconds, 10.f);
	const bool bGrounded = !GetCharacterMovement()->IsFalling();
	if (bGrounded)
	{
		// Longer strides when running, so feet do not whirl.
		const float StrideLength = FMath::GetMappedRangeValueClamped(FVector2f(200.f, 520.f), FVector2f(78.f, 128.f), Speed);
		Stride += Speed * DeltaSeconds / StrideLength * UE_PI;
	}
	const int32 Step = FMath::FloorToInt32(Stride / UE_PI);
	if (Step != LastStep)
	{
		LastStep = Step;
		if (bGrounded && Speed > 60.f && StepSounds.Num() > 0)
		{
			UGameplayStatics::PlaySoundAtLocation(this, StepSounds[FMath::RandRange(0, StepSounds.Num() - 1)], GetActorLocation(), FRotator::ZeroRotator,
				FMath::GetMappedRangeValueClamped(FVector2f(60.f, 520.f), FVector2f(0.25f, 0.6f), Speed), FMath::FRandRange(0.9f, 1.1f));
		}
	}
	if (EatClock >= 0.f)
	{
		EatClock += DeltaSeconds;
		if (!bBitten && EatClock > EatTime * 0.42f)
		{
			bBitten = true;
			bHasBitten = true;
			if (BiteSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, BiteSound, GetActorLocation(), 0.9f);
			}
			OnBite();
			if (Director)
			{
				Director->StartTransformation(GetActorLocation());
			}
		}
		if (EatClock > EatTime)
		{
			EatClock = -1.f;
		}
	}

	// Feet follow the ground as it is drawn, every frame, and the camera floats along.
	const float Lift = Director ? Director->GetDrawnLift(GetActorLocation()) : 0.f;
	PuppetRoot->SetRelativeLocation(FVector(0.0, 0.0, -HalfHeight + Lift));
	Boom->TargetOffset = FVector(0.0, 0.0, Lift);

	// The puppet itself is redrawn on twos.
	PuppetTime += DeltaSeconds;
	FrameWait -= DeltaSeconds;
	if (FrameWait <= 0.f)
	{
		FrameWait = FMath::Max(FrameWait + 1.f / FMath::Max(1.f, FramesPerSecond), 0.f);
		UpdatePuppet();
	}
}
