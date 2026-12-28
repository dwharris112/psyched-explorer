#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/PsyPuppet.h"
#include "PsycheWatcher.generated.h"

class APsycheDirector;
class UMaterialInstanceDynamic;
class UProceduralMeshComponent;

/** A creature that rises among the trees, watches the player and sinks away when they come close. */
UCLASS()
class PSYCHEDEXPLORER_API APsycheWatcher : public AActor
{
	GENERATED_BODY()

public:
	APsycheWatcher();

	/** 0 long legs, 1 many eyes, 2 horned neck, 3 wide cap. */
	void SetUp(int32 InKind, const FVector& Home, APsycheDirector* InDirector);

	/** Closer than this, in cm, and it hides. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Watcher")
	float ShyDistance = 950.f;

	virtual void Tick(float DeltaSeconds) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Watcher")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UProceduralMeshComponent>> Parts;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Paint;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Ink;

	UPROPERTY(Transient)
	TObjectPtr<APsycheDirector> Director;

	psy::Puppet Body;
	int32 Kind = 0;
	FVector HomePoint = FVector::ZeroVector;
	float Shown = 0.f;
	float Time = 0.f;
	float FrameWait = 0.f;
	float BlinkIn = 3.f;
	float LookYaw = 0.f;
	bool bHiding = false;
};
