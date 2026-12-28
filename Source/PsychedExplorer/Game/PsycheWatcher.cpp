#include "Game/PsycheWatcher.h"

#include "Components/SceneComponent.h"
#include "Game/PsycheDirector.h"
#include "Game/PsycheMeshTools.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

APsycheWatcher::APsycheWatcher()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
}

void APsycheWatcher::SetUp(int32 InKind, const FVector& Home, APsycheDirector* InDirector)
{
	Kind = InKind;
	HomePoint = Home;
	Director = InDirector;
	Time = static_cast<float>(FMath::Abs(FMath::Fmod(Home.X * 0.013 + Home.Y * 0.007, 20.0)));
	Body = psy::makeWatcher(Kind);
	if (UMaterialInterface* Base = PsycheMesh::LoadMaterial(TEXT("M_PsycheCharacter")))
	{
		Paint = UMaterialInstanceDynamic::Create(Base, this);
	}
	if (UMaterialInterface* Base = PsycheMesh::LoadMaterial(TEXT("M_PsycheCharacterInk")))
	{
		Ink = UMaterialInstanceDynamic::Create(Base, this);
		Ink->SetScalarParameterValue(TEXT("HullWidth"), 0.35f);
		Ink->SetScalarParameterValue(TEXT("RimAmount"), 0.7f);
	}
	for (const psy::PuppetPart& Part : Body.parts)
	{
		UProceduralMeshComponent* PartMesh = NewObject<UProceduralMeshComponent>(this);
		PartMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PartMesh->SetCastShadow(false);
		PartMesh->SetupAttachment(Root);
		PartMesh->RegisterComponent();
		PsycheMesh::AddPuppetPart(PartMesh, Part, Paint, Ink);
		Parts.Add(PartMesh);
	}
	SetActorHiddenInGame(true);
}

void APsycheWatcher::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Director || !Player)
	{
		return;
	}
	const float Amount = Director->GetWatchers();
	const FVector ToPlayer = Player->GetActorLocation() - HomePoint;
	const double Distance = ToPlayer.Size2D();
	if (Distance < ShyDistance)
	{
		bHiding = true;
	}
	else if (Distance > ShyDistance * 1.9f)
	{
		bHiding = false;
	}
	const float Wanted = bHiding ? 0.f : Amount;
	// Up slowly, away quickly.
	Shown = FMath::FInterpConstantTo(Shown, Wanted, DeltaSeconds, bHiding ? 0.9f : 0.28f);
	const bool bVisible = Shown > 0.005f;
	SetActorHiddenInGame(!bVisible);
	if (!bVisible)
	{
		return;
	}
	const float Sunk = 330.f * FMath::Square(1.f - Shown);
	SetActorLocation(HomePoint + FVector(0.0, 0.0, Director->GetDrawnLift(HomePoint) - Sunk));

	Time += DeltaSeconds;
	BlinkIn -= DeltaSeconds;
	FrameWait -= DeltaSeconds;
	if (FrameWait > 0.f)
	{
		return;
	}
	// Eight drawings a second: slower than the player, so they feel like they belong to another film.
	FrameWait = 0.125f;
	const float Aim = static_cast<float>(FMath::Atan2(ToPlayer.Y, ToPlayer.X));
	if (!bHiding)
	{
		LookYaw += FMath::FindDeltaAngleRadians(LookYaw, Aim) * 0.35f;
	}
	// The body turns part of the way and the head does the rest.
	SetActorRotation(FRotator(0.0, FMath::RadiansToDegrees(LookYaw), 0.0));
	psy::WatcherInput In;
	In.time = Time;
	In.lookYaw = FMath::Clamp(FMath::FindDeltaAngleRadians(LookYaw, Aim), -0.8f, 0.8f);
	In.lookPitch = FMath::Clamp(static_cast<float>(150.0 / FMath::Max(300.0, Distance)), 0.f, 0.4f);
	In.blink = BlinkIn < 0.f ? 1.f : 0.f;
	if (BlinkIn < -0.13f)
	{
		BlinkIn = FMath::FRandRange(2.5f, 9.f);
	}
	std::vector<psy::Xform> Joints;
	psy::poseWatcher(Body, Kind, In, Joints);
	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		Parts[i]->SetRelativeTransform(PsycheMesh::ToUnreal(Joints[static_cast<size_t>(i)]));
	}
	// First only a dark shape between the trunks, then a creature.
	const float Silhouette = FMath::Clamp((1.f - Amount) * 3.f, 0.f, 1.f);
	if (Paint)
	{
		Paint->SetScalarParameterValue(TEXT("Silhouette"), Silhouette);
	}
	if (Ink)
	{
		Ink->SetScalarParameterValue(TEXT("Silhouette"), Silhouette);
	}
}
