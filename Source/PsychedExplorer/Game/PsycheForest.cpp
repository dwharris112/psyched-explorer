#include "Game/PsycheForest.h"

#include "Components/SceneComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Game/PsycheMeshTools.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "TextureResource.h"

DEFINE_LOG_CATEGORY_STATIC(LogPsycheForest, Log, All);

APsycheForest::APsycheForest()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
}

void APsycheForest::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	const UWorld* World = GetWorld();
	if (World && World->IsGameWorld())
	{
		// The materials move vertices in world space, so the forest always sits at the origin.
		SetActorTransform(FTransform::Identity);
		Grow();
	}
}

void APsycheForest::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Super::EndPlay(EndPlayReason);
	Data.Reset();
}

void APsycheForest::ShowForest()
{
	SetActorTransform(FTransform::Identity);
	Grow();
}

void APsycheForest::HideForest()
{
	Clear();
}

float APsycheForest::GetGroundHeight(FVector Location) const
{
	return Data.IsValid() ? Data->ground(static_cast<float>(Location.X), static_cast<float>(Location.Y)).z : 0.f;
}

void APsycheForest::Clear()
{
	for (const TObjectPtr<UProceduralMeshComponent>& Part : Parts)
	{
		if (Part)
		{
			Part->DestroyComponent();
		}
	}
	for (const TObjectPtr<UProceduralMeshComponent>& Part : MushroomParts)
	{
		if (Part)
		{
			Part->DestroyComponent();
		}
	}
	Parts.Reset();
	MushroomParts.Reset();
	Materials.Reset();
	ShadeMaterial = nullptr;
	ShadowTexture = nullptr;
	Eaten.Reset();
	Data.Reset();
}

UProceduralMeshComponent* APsycheForest::NewPart(const TCHAR* Label, bool bCollision)
{
	const FName PartName = MakeUniqueObjectName(this, UProceduralMeshComponent::StaticClass(), FName(Label));
	UProceduralMeshComponent* Part = NewObject<UProceduralMeshComponent>(this, PartName, RF_Transient);
	Part->bUseAsyncCooking = false;
	Part->bUseComplexAsSimpleCollision = true;
	Part->SetCastShadow(false);
	// The materials push vertices far outside the resting shape during the transformation.
	Part->BoundsScale = bCollision ? 1.f : 3.f;
	if (bCollision)
	{
		Part->SetCollisionProfileName(TEXT("BlockAll"));
		Part->SetHiddenInGame(true);
		Part->SetVisibility(false);
	}
	else
	{
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Part->SetupAttachment(Root);
	Part->RegisterComponent();
	return Part;
}

UTexture2D* APsycheForest::MakeShadowTexture() const
{
	const int32 Res = Data->shadowRes;
	TArray64<uint8> Pixels;
	Pixels.SetNumUninitialized(static_cast<int64>(Res) * Res * 4);
	for (int64 i = 0; i < static_cast<int64>(Res) * Res; ++i)
	{
		const uint8 Value = Data->shadow[static_cast<size_t>(i)];
		Pixels[i * 4 + 0] = Value;
		Pixels[i * 4 + 1] = Value;
		Pixels[i * 4 + 2] = Value;
		Pixels[i * 4 + 3] = 255;
	}
	UTexture2D* Texture = UTexture2D::CreateTransient(Res, Res, PF_B8G8R8A8, NAME_None, Pixels);
	if (!Texture)
	{
		return nullptr;
	}
	Texture->SRGB = false;
	Texture->AddressX = TA_Clamp;
	Texture->AddressY = TA_Clamp;
	Texture->UpdateResource();
	return Texture;
}

UMaterialInterface* APsycheForest::ForestMaterial(psy::Mat Kind)
{
	const int32 Key = static_cast<int32>(Kind);
	if (const TObjectPtr<UMaterialInstanceDynamic>* Known = Materials.Find(Key))
	{
		return Known->Get();
	}
	const FString MaterialName = FString::Printf(TEXT("MI_%s"), ANSI_TO_TCHAR(psy::matName(Kind)));
	UMaterialInterface* Base = PsycheMesh::LoadMaterial(*MaterialName);
	UMaterialInstanceDynamic* Made = nullptr;
	if (Base)
	{
		Made = UMaterialInstanceDynamic::Create(Base, this);
		Made->SetTextureParameterValue(TEXT("ShadowTex"), ShadowTexture);
	}
	Materials.Add(Key, Made);
	return Made;
}

UMaterialInterface* APsycheForest::GetShadeMaterial()
{
	if (!ShadeMaterial)
	{
		if (UMaterialInterface* Base = PsycheMesh::LoadMaterial(TEXT("MI_Ground")))
		{
			ShadeMaterial = UMaterialInstanceDynamic::Create(Base, this);
			ShadeMaterial->SetTextureParameterValue(TEXT("ShadowTex"), ShadowTexture);
			ShadeMaterial->SetScalarParameterValue(TEXT("ForceShade"), 1.f);
		}
	}
	return ShadeMaterial;
}

void APsycheForest::Grow()
{
	Clear();
	const double Start = FPlatformTime::Seconds();
	psy::ForestConfig Config;
	Config.seed = static_cast<uint32>(FMath::Max(1, Seed));
	Config.treeDensity = TreeDensity;
	Config.grassDensity = GrassDensity;
	Data = MakeShared<psy::Forest>(Config);
	ShadowTexture = MakeShadowTexture();

	// One component per patch of ground, one section per material.
	TMap<int32, UProceduralMeshComponent*> Chunks;
	int32 Triangles = 0;
	for (const psy::Batch& Batch : Data->batches)
	{
		UMaterialInterface* Material = ForestMaterial(Batch.mat);
		if (Batch.mat == psy::Mat::Outline && !Material)
		{
			continue;
		}
		UProceduralMeshComponent*& Chunk = Chunks.FindOrAdd(Batch.chunk);
		if (!Chunk)
		{
			Chunk = NewPart(TEXT("Chunk"), false);
			Parts.Add(Chunk);
		}
		// Outline shells are already inside out in the data.
		PsycheMesh::AddSection(Chunk, Chunk->GetNumSections(), Batch.mesh, Material, false);
		Triangles += static_cast<int32>(Batch.mesh.idx.size() / 3);
	}

	UMaterialInterface* CapMaterial = PsycheMesh::LoadMaterial(TEXT("MI_MushroomCap"));
	UMaterialInterface* EdibleMaterial = PsycheMesh::LoadMaterial(TEXT("MI_MushroomEdible"));
	UMaterialInterface* StemMaterial = PsycheMesh::LoadMaterial(TEXT("MI_MushroomStem"));
	for (const psy::MushroomSpot& Spot : Data->mushrooms)
	{
		UProceduralMeshComponent* Part = NewPart(TEXT("Mushroom"), false);
		PsycheMesh::AddSection(Part, 0, Spot.cap, Spot.edible ? EdibleMaterial : CapMaterial, false);
		PsycheMesh::AddSection(Part, 1, Spot.stem, StemMaterial, false);
		MushroomParts.Add(Part);
	}
	Eaten.Init(false, static_cast<int32>(Data->mushrooms.size()));

	// Walking uses the resting ground the whole time. The character rides on what is drawn.
	UProceduralMeshComponent* Ground = NewPart(TEXT("GroundCollision"), true);
	PsycheMesh::AddSection(Ground, 0, Data->terrainCollision, nullptr, true);
	Parts.Add(Ground);
	UProceduralMeshComponent* Solids = NewPart(TEXT("SolidCollision"), true);
	Solids->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	PsycheMesh::AddSection(Solids, 0, Data->solidCollision, nullptr, true);
	Parts.Add(Solids);

	AddSky();
	UE_LOG(LogPsycheForest, Log, TEXT("Forest %d grown in %.2f s: %d triangles, %d mushrooms, %d watchers."), Seed, FPlatformTime::Seconds() - Start,
		Triangles, Eaten.Num(), static_cast<int32>(Data->creatures.size()));
}

void APsycheForest::AddSky()
{
	UMaterialInterface* Material = PsycheMesh::LoadMaterial(TEXT("M_PsycheSky"));
	if (!Material)
	{
		return;
	}
	psy::Mesh Dome;
	constexpr uint32 Around = 40, Up = 20;
	constexpr float Radius = 300000.f;
	for (uint32 j = 0; j <= Up; ++j)
	{
		const float Pitch = -0.35f + (0.35f + 1.5708f) * static_cast<float>(j) / static_cast<float>(Up);
		for (uint32 i = 0; i <= Around; ++i)
		{
			const float Yaw = psy::kTau * static_cast<float>(i) / static_cast<float>(Around);
			psy::Vtx Q;
			const psy::V3 Dir(FMath::Cos(Pitch) * FMath::Cos(Yaw), FMath::Cos(Pitch) * FMath::Sin(Yaw), FMath::Sin(Pitch));
			Q.p = Dir * Radius;
			Q.n = Q.n2 = Dir * -1.f;
			Dome.v.push_back(Q);
		}
	}
	for (uint32 j = 0; j < Up; ++j)
	{
		for (uint32 i = 0; i < Around; ++i)
		{
			const uint32 A = j * (Around + 1) + i;
			Dome.tri(A, A + 1, A + Around + 1);
			Dome.tri(A + 1, A + Around + 2, A + Around + 1);
		}
	}
	UProceduralMeshComponent* Sky = NewPart(TEXT("Sky"), false);
	PsycheMesh::AddSection(Sky, 0, Dome, Material, false);
	Parts.Add(Sky);
}

int32 APsycheForest::FindMushroom(const FVector& Location, float Reach) const
{
	int32 Best = INDEX_NONE;
	double BestDistance = Reach;
	for (int32 i = 0; i < Eaten.Num(); ++i)
	{
		const psy::MushroomSpot& Spot = Data->mushrooms[static_cast<size_t>(i)];
		if (Eaten[i] || !Spot.edible)
		{
			continue;
		}
		const double Distance = FVector::Dist2D(Location, PsycheMesh::ToUnreal(Spot.pos));
		if (Distance < BestDistance)
		{
			BestDistance = Distance;
			Best = i;
		}
	}
	return Best;
}

void APsycheForest::EatMushroom(int32 Index)
{
	if (Eaten.IsValidIndex(Index))
	{
		Eaten[Index] = true;
		if (MushroomParts.IsValidIndex(Index) && MushroomParts[Index])
		{
			MushroomParts[Index]->SetVisibility(false);
		}
	}
}
