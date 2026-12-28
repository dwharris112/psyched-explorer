#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Core/PsyPuppet.h"
#include "PsycheExplorer.generated.h"

class APsycheDirector;
class APsycheForest;
class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class UMaterialInstanceDynamic;
class UProceduralMeshComponent;
class USoundBase;
class USpringArmComponent;
struct FInputActionValue;

/** The witch: third-person movement, free-look camera, stepped hand-animated puppet, and eating. */
UCLASS(Blueprintable)
class PSYCHEDEXPLORER_API APsycheExplorer : public ACharacter
{
	GENERATED_BODY()

public:
	APsycheExplorer();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Movement")
	float WalkSpeed = 240.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Movement")
	float RunSpeed = 520.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Camera")
	float MouseSensitivity = 0.7f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Camera")
	float StickTurnRate = 130.f;

	/** Drawings per second for the character. Lower looks more like stop motion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look", meta = (ClampMin = "4.0", ClampMax = "60.0"))
	float FramesPerSecond = 12.f;

	/** How close a mushroom has to be, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mushroom")
	float EatReach = 170.f;

	/** Seconds from reaching for the mushroom to lowering it again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mushroom")
	float EatTime = 2.2f;

	/** Called when the bite is taken. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Mushroom")
	void OnBite();

	/** Eats the closest edible mushroom, if one is in reach. */
	UFUNCTION(BlueprintCallable, Category = "Mushroom")
	bool TryEat();

	UFUNCTION(BlueprintPure, Category = "Mushroom")
	bool CanEat() const;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

private:
	void Move(const FInputActionValue& Value);
	void LookMouse(const FInputActionValue& Value);
	void LookStick(const FInputActionValue& Value);
	void StartRun();
	void StopRun();
	void Eat();
	void StartOver();
	void BuildInput();
	void BuildPuppet();
	void UpdatePuppet();
	void UpdateShadow(const psy::PoseInput& Pose);
	void KeepInside();

	UPROPERTY(VisibleAnywhere, Category = "Camera")
	TObjectPtr<USpringArmComponent> Boom;

	UPROPERTY(VisibleAnywhere, Category = "Camera")
	TObjectPtr<UCameraComponent> Camera;

	/** Carries the puppet. It rides up and down with the ground that is drawn. */
	UPROPERTY(VisibleAnywhere, Category = "Look")
	TObjectPtr<USceneComponent> PuppetRoot;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UProceduralMeshComponent>> PuppetParts;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> ShadowPart;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> PaintMaterial;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> InputContext;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> LookMouseAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> LookStickAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> RunAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> EatAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> RestartAction;

	UPROPERTY(Transient)
	TObjectPtr<APsycheDirector> Director;

	UPROPERTY(Transient)
	TObjectPtr<APsycheForest> Forest;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> StepSounds;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> BiteSound;

	psy::Puppet Witch;
	float PuppetTime = 0.f;
	float FrameWait = 0.f;
	float Stride = 0.f;
	float ShownSpeed = 0.f;
	float EatClock = -1.f;
	bool bBitten = false;
	bool bHasBitten = false;
	int32 LastStep = 0;
	int32 EatIndex = INDEX_NONE;
};
