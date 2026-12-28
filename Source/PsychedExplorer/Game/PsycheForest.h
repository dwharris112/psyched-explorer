#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/PsyForest.h"
#include "PsycheForest.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class UProceduralMeshComponent;
class UTexture2D;

/** Grows the whole forest from a seed: ground, creek, trees, rocks, plants, landmarks, hills and sky. */
UCLASS()
class PSYCHEDEXPLORER_API APsycheForest : public AActor
{
	GENERATED_BODY()

public:
	APsycheForest();

	/** Another number gives another forest. The landmarks, paths and creek stay where they are. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Forest")
	int32 Seed = 1970;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Forest", meta = (ClampMin = "0.2", ClampMax = "2.0"))
	float TreeDensity = 1.f;

	/** Lower this first if the game runs slowly. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Forest", meta = (ClampMin = "0.0", ClampMax = "2.0"))
	float GrassDensity = 1.f;

	/** Grows the forest in the editor view, so you can look around without pressing Play. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Forest")
	void ShowForest();

	/** Removes the forest from the editor view. The game always grows its own. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Forest")
	void HideForest();

	/** Ground height under a point, as used for walking. */
	UFUNCTION(BlueprintPure, Category = "Forest")
	float GetGroundHeight(FVector Location) const;

	bool IsGrown() const { return Data.IsValid(); }
	const psy::Forest* GetData() const { return Data.Get(); }

	/** Index of the closest edible mushroom that has not been eaten, or -1. */
	int32 FindMushroom(const FVector& Location, float Reach) const;
	void EatMushroom(int32 Index);

	virtual void PostInitializeComponents() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void Grow();
	void Clear();
	UProceduralMeshComponent* NewPart(const TCHAR* Label, bool bCollision);
	UMaterialInterface* ForestMaterial(psy::Mat Kind);
	UTexture2D* MakeShadowTexture() const;
	void AddSky();

	UPROPERTY(VisibleAnywhere, Category = "Forest")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient, DuplicateTransient)
	TArray<TObjectPtr<UProceduralMeshComponent>> Parts;

	UPROPERTY(Transient, DuplicateTransient)
	TArray<TObjectPtr<UProceduralMeshComponent>> MushroomParts;

	UPROPERTY(Transient, DuplicateTransient)
	TMap<int32, TObjectPtr<UMaterialInstanceDynamic>> Materials;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UTexture2D> ShadowTexture;

	TSharedPtr<psy::Forest> Data;
	TArray<bool> Eaten;

public:
	/** Dark ground patch material for the player's own shadow. */
	UMaterialInterface* GetShadeMaterial();

private:
	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UMaterialInstanceDynamic> ShadeMaterial;
};
