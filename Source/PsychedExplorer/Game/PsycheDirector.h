#pragma once

#include "CoreMinimal.h"
#include "Curves/CurveFloat.h"
#include "GameFramework/Actor.h"
#include "PsycheDirector.generated.h"

class APsycheForest;
class UAudioComponent;
class UDirectionalLightComponent;
class UMaterialParameterCollection;
class UNiagaraComponent;
class UNiagaraSystem;
class UPostProcessComponent;
class USoundAttenuation;
class USoundBase;

/**
 * Runs the transformation. Every effect is one curve over time in seconds, and all of them can be
 * edited on the BP_PsycheDirector Blueprint. The Blueprint's Timeline drives AdvanceFromTimeline().
 */
UCLASS(Blueprintable)
class PSYCHEDEXPLORER_API APsycheDirector : public AActor
{
	GENERATED_BODY()

public:
	APsycheDirector();

	// ---- Timeline

	/** Length of the transformation in seconds. The curves below are read over this time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transformation", meta = (ClampMin = "1.0"))
	float Duration = 20.f;

	/** Called when the bite is taken. BP_PsycheDirector starts its Timeline here. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Transformation")
	void OnMushroomEaten();

	/** Called as each stage begins: 1 wrong, 2 unravelling, 3 collapse, 4 the other dimension. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Transformation")
	void OnStageChanged(int32 Stage);

	/** Called once the world has settled. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Transformation")
	void OnTransformationFinished();

	/** Connect this to the Update pin of a Timeline in the Blueprint. It reads that Timeline's position. */
	UFUNCTION(BlueprintCallable, Category = "Transformation")
	void AdvanceFromTimeline();

	UFUNCTION(BlueprintCallable, Category = "Transformation")
	void StartTransformation(FVector WhereItWasEaten);

	/** Puts the ordinary forest back. */
	UFUNCTION(BlueprintCallable, Category = "Transformation")
	void ResetToForest();

	UFUNCTION(BlueprintPure, Category = "Transformation")
	float GetTransformationSeconds() const { return Seconds; }

	UFUNCTION(BlueprintPure, Category = "Transformation")
	bool HasStarted() const { return bStarted; }

	// ---- Curves, over seconds

	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve WorldSpeed;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Breath;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve ShadowDrift;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Morph;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Undulate;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve GrassWave;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve LeafLift;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Stretch;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve CreekFlow;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Faces;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Watchers;
	UPROPERTY(EditAnywhere, Category = "Curves|Forest") FRuntimeFloatCurve Spores;
	UPROPERTY(EditAnywhere, Category = "Curves|Colour") FRuntimeFloatCurve Warm;
	UPROPERTY(EditAnywhere, Category = "Curves|Colour") FRuntimeFloatCurve Palette;
	UPROPERTY(EditAnywhere, Category = "Curves|Colour") FRuntimeFloatCurve SkyPink;
	UPROPERTY(EditAnywhere, Category = "Curves|Colour") FRuntimeFloatCurve SkyOrange;
	UPROPERTY(EditAnywhere, Category = "Curves|Colour") FRuntimeFloatCurve SunSize;
	UPROPERTY(EditAnywhere, Category = "Curves|Colour") FRuntimeFloatCurve Fog;
	UPROPERTY(EditAnywhere, Category = "Curves|Sound") FRuntimeFloatCurve Birds;
	UPROPERTY(EditAnywhere, Category = "Curves|Sound") FRuntimeFloatCurve AudioPitch;
	UPROPERTY(EditAnywhere, Category = "Curves|Sound") FRuntimeFloatCurve OtherAmbience;
	UPROPERTY(EditAnywhere, Category = "Curves|Sound") FRuntimeFloatCurve Rumble;

	// ---- Light and air of the two worlds

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Forest") FLinearColor ForestSunTint;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Forest") FLinearColor ForestShadeTint;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Forest") FLinearColor ForestFog;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Forest") float ForestFogDistance;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Other dimension") FLinearColor OtherSunTint;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Other dimension") FLinearColor OtherShadeTint;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Other dimension") FLinearColor OtherFog;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look|Other dimension") float OtherFogDistance;

	/** Optional Niagara effects of your own. They follow the player and get a float parameter named Intensity. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Niagara")
	TObjectPtr<UNiagaraSystem> LeafEffect;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Niagara")
	TObjectPtr<UNiagaraSystem> SporeEffect;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0.0", ClampMax = "2.0"))
	float SoundVolume = 1.f;

	// ---- For the other classes

	/** Height of the drawn ground above the walking ground at a point, right now. */
	float GetDrawnLift(const FVector& Location) const;
	float GetWatchers() const { return WatcherAmount; }
	float GetWonder() const { return MorphAmount; }
	float GetShadowDrift() const { return DriftAmount; }
	float GetClock() const { return Clock; }
	FVector GetSunDirection() const { return SunDirection; }
	APsycheForest* GetForest() const { return Forest; }

	static APsycheDirector* Find(const UObject* WorldContext);

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void ApplyToWorld(float DeltaSeconds);
	void SetUpSound();
	void UpdateSound(float DeltaSeconds);
	void UpdateStage();
	UAudioComponent* AddLoop(const TCHAR* SoundName, const FVector* Where, float Reach);
	void SetScalar(const TCHAR* Name, float Value) const;
	void SetVector(const TCHAR* Name, const FLinearColor& Value) const;

	UPROPERTY(VisibleAnywhere, Category = "Look")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Look")
	TObjectPtr<UPostProcessComponent> PostProcess;

	/** Only lights things you add yourself. The forest paints its own light. */
	UPROPERTY(VisibleAnywhere, Category = "Look")
	TObjectPtr<UDirectionalLightComponent> SunLight;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Collection;

	UPROPERTY(Transient)
	TObjectPtr<APsycheForest> Forest;

	UPROPERTY(Transient)
	TObjectPtr<UNiagaraComponent> LeafComponent;

	UPROPERTY(Transient)
	TObjectPtr<UNiagaraComponent> SporeComponent;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> NearSound;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> WindLoop;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> OtherLoop;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> RumbleLoop;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> CreekLoops;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> LeafLoops;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> BreathLoops;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> BirdCalls;

	bool bStarted = false;
	bool bFinished = false;
	bool bTimelineDrives = false;
	int32 CurrentStage = 0;
	float SinceBite = 0.f;
	float Seconds = 0.f;
	float Clock = 0.f;
	float FlowPhase = 0.f;
	float NextBird = 1.5f;
	float WatcherAmount = 0.f;
	float MorphAmount = 0.f;
	float UndulateAmount = 0.f;
	float DriftAmount = 0.f;
	FVector Origin = FVector::ZeroVector;
	FVector SunDirection = FVector(0.61, 0.54, 0.58);
};
