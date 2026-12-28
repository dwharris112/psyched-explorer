#include "Game/PsycheDirector.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SceneComponent.h"
#include "Components/TimelineComponent.h"
#include "Core/PsyTimeline.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/PsycheForest.h"
#include "Game/PsycheMeshTools.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

DEFINE_LOG_CATEGORY_STATIC(LogPsycheDirector, Log, All);

namespace
{
	void FillCurve(FRuntimeFloatCurve& Curve, psy::Chan Channel)
	{
		FRichCurve* Rich = Curve.GetRichCurve();
		Rich->Reset();
		for (const psy::Key& K : psy::channelKeys(Channel))
		{
			// Straight lines between keys: exactly what the preview pictures were checked with.
			const FKeyHandle Handle = Rich->AddKey(K.t, K.v);
			Rich->SetKeyInterpMode(Handle, RCIM_Linear);
		}
	}

	FLinearColor ToColor(const psy::V3& V)
	{
		return FLinearColor(V.x, V.y, V.z, 1.f);
	}

	float Read(const FRuntimeFloatCurve& Curve, float Time)
	{
		const FRichCurve* Rich = Curve.GetRichCurveConst();
		return Rich ? Rich->Eval(Time) : 0.f;
	}

	USoundBase* LoadSound(const TCHAR* Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/Psyche/Audio/%s.%s"), Name, Name);
		return LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

APsycheDirector::APsycheDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	PostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PostProcess"));
	PostProcess->SetupAttachment(Root);
	PostProcess->bUnbound = true;
	// Show painted colours as they are: fixed exposure, no film curve, no lens effects.
	FPostProcessSettings& S = PostProcess->Settings;
	S.bOverride_AutoExposureMethod = true;
	S.AutoExposureMethod = AEM_Manual;
	S.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	S.AutoExposureApplyPhysicalCameraExposure = false;
	S.bOverride_AutoExposureBias = true;
	S.AutoExposureBias = 0.f;
	S.bOverride_ToneCurveAmount = true;
	S.ToneCurveAmount = 0.f;
	S.bOverride_ExpandGamut = true;
	S.ExpandGamut = 0.f;
	S.bOverride_BlueCorrection = true;
	S.BlueCorrection = 0.f;
	S.bOverride_BloomIntensity = true;
	S.BloomIntensity = 0.f;
	S.bOverride_MotionBlurAmount = true;
	S.MotionBlurAmount = 0.f;
	S.bOverride_VignetteIntensity = true;
	S.VignetteIntensity = 0.f;
	S.bOverride_SceneFringeIntensity = true;
	S.SceneFringeIntensity = 0.f;
	S.bOverride_LensFlareIntensity = true;
	S.LensFlareIntensity = 0.f;
	S.bOverride_AmbientOcclusionIntensity = true;
	S.AmbientOcclusionIntensity = 0.f;

	SunLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("SunLight"));
	SunLight->SetupAttachment(Root);
	SunLight->SetMobility(EComponentMobility::Movable);
	SunLight->SetIntensity(3.f);
	SunLight->SetCastShadows(false);

	FillCurve(WorldSpeed, psy::Chan::WorldSpeed);
	FillCurve(Breath, psy::Chan::Breath);
	FillCurve(ShadowDrift, psy::Chan::ShadowDrift);
	FillCurve(Morph, psy::Chan::Morph);
	FillCurve(Undulate, psy::Chan::Undulate);
	FillCurve(GrassWave, psy::Chan::GrassWave);
	FillCurve(LeafLift, psy::Chan::LeafLift);
	FillCurve(Stretch, psy::Chan::Stretch);
	FillCurve(CreekFlow, psy::Chan::Flow);
	FillCurve(Faces, psy::Chan::Faces);
	FillCurve(Watchers, psy::Chan::Watchers);
	FillCurve(Spores, psy::Chan::Spores);
	FillCurve(Warm, psy::Chan::Warm);
	FillCurve(Palette, psy::Chan::Palette);
	FillCurve(SkyPink, psy::Chan::SkyPink);
	FillCurve(SkyOrange, psy::Chan::SkyOrange);
	FillCurve(SunSize, psy::Chan::SunSize);
	FillCurve(Fog, psy::Chan::Fog);
	FillCurve(Birds, psy::Chan::Birds);
	FillCurve(AudioPitch, psy::Chan::AudioPitch);
	FillCurve(OtherAmbience, psy::Chan::OtherAmbience);
	FillCurve(Rumble, psy::Chan::Rumble);

	const psy::V3 Sun = PsycheMesh::ToCore(SunDirection);
	const psy::Look Day = psy::dayLook(Sun), Other = psy::otherLook(Sun);
	ForestSunTint = ToColor(Day.sunTint);
	ForestShadeTint = ToColor(Day.shadeTint);
	ForestFog = ToColor(Day.fogColor);
	ForestFogDistance = Day.fogDist;
	OtherSunTint = ToColor(Other.sunTint);
	OtherShadeTint = ToColor(Other.shadeTint);
	OtherFog = ToColor(Other.fogColor);
	OtherFogDistance = Other.fogDist;
}

APsycheDirector* APsycheDirector::Find(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<APsycheDirector> It(World); It; ++It)
	{
		return *It;
	}
	return nullptr;
}

void APsycheDirector::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<APsycheForest> It(GetWorld()); It; ++It)
	{
		Forest = *It;
		break;
	}
	Collection = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Psyche/Materials/MPC_Transformation.MPC_Transformation"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Collection)
	{
		UE_LOG(LogPsycheDirector, Warning, TEXT("MPC_Transformation is missing, so the forest cannot change yet. Restart the editor to let the setup script make it."));
	}

	// A Timeline without tracks does not know how long it should run.
	TInlineComponentArray<UTimelineComponent*> Timelines(this);
	for (UTimelineComponent* Timeline : Timelines)
	{
		Timeline->SetTimelineLengthMode(ETimelineLengthMode::TL_TimelineLength);
		Timeline->SetTimelineLength(Duration);
		Timeline->SetLooping(false);
	}

	if (LeafEffect)
	{
		LeafComponent = UNiagaraFunctionLibrary::SpawnSystemAttached(LeafEffect, Root, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
	}
	if (SporeEffect)
	{
		SporeComponent = UNiagaraFunctionLibrary::SpawnSystemAttached(SporeEffect, Root, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
	}
	SetUpSound();
	ApplyToWorld(0.f);
}

void APsycheDirector::StartTransformation(FVector WhereItWasEaten)
{
	if (bStarted)
	{
		return;
	}
	bStarted = true;
	bFinished = false;
	bTimelineDrives = false;
	SinceBite = 0.f;
	Seconds = 0.f;
	Origin = WhereItWasEaten;
	OnMushroomEaten();
}

void APsycheDirector::ResetToForest()
{
	TInlineComponentArray<UTimelineComponent*> Timelines(this);
	for (UTimelineComponent* Timeline : Timelines)
	{
		Timeline->Stop();
	}
	bStarted = false;
	bFinished = false;
	bTimelineDrives = false;
	CurrentStage = 0;
	Seconds = 0.f;
}

void APsycheDirector::AdvanceFromTimeline()
{
	if (!bStarted || bFinished)
	{
		return;
	}
	TInlineComponentArray<UTimelineComponent*> Timelines(this);
	for (const UTimelineComponent* Timeline : Timelines)
	{
		const float Position = Timeline->GetPlaybackPosition();
		if (Position > 0.f)
		{
			bTimelineDrives = true;
			Seconds = FMath::Max(Seconds, Position);
			return;
		}
	}
}

void APsycheDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bStarted && !bFinished)
	{
		SinceBite += DeltaSeconds;
		// If the Blueprint has no working Timeline, the transformation keeps its own time.
		if (!bTimelineDrives && SinceBite > 0.3f)
		{
			Seconds += DeltaSeconds;
		}
		UpdateStage();
	}
	ApplyToWorld(DeltaSeconds);
	UpdateSound(DeltaSeconds);
}

void APsycheDirector::UpdateStage()
{
	const float Scaled = Seconds * 20.f / FMath::Max(1.f, Duration);
	const int32 Stage = Scaled >= 15.f ? 4 : (Scaled >= 9.f ? 3 : (Scaled >= 4.f ? 2 : 1));
	if (Stage != CurrentStage)
	{
		CurrentStage = Stage;
		UE_LOG(LogPsycheDirector, Log, TEXT("Stage %d at %.1f s, driven by the %s."), Stage, Seconds, bTimelineDrives ? TEXT("Blueprint timeline") : TEXT("built-in clock"));
		OnStageChanged(Stage);
	}
	if (Seconds >= Duration - 0.02f)
	{
		Seconds = Duration;
		bFinished = true;
		OnTransformationFinished();
	}
}

float APsycheDirector::GetDrawnLift(const FVector& Location) const
{
	const psy::Forest* Data = Forest ? Forest->GetData() : nullptr;
	return Data ? Data->drawnLift(static_cast<float>(Location.X), static_cast<float>(Location.Y), MorphAmount, UndulateAmount, PsycheMesh::ToCore(Origin), Clock) : 0.f;
}

void APsycheDirector::SetScalar(const TCHAR* Name, float Value) const
{
	if (UMaterialParameterCollectionInstance* Instance = GetWorld()->GetParameterCollectionInstance(Collection))
	{
		Instance->SetScalarParameterValue(FName(Name), Value);
	}
}

void APsycheDirector::SetVector(const TCHAR* Name, const FLinearColor& Value) const
{
	if (UMaterialParameterCollectionInstance* Instance = GetWorld()->GetParameterCollectionInstance(Collection))
	{
		Instance->SetVectorParameterValue(FName(Name), Value);
	}
}

void APsycheDirector::ApplyToWorld(float DeltaSeconds)
{
	// Curves are written for 20 seconds and stretch with Duration.
	const float T = Seconds * 20.f / FMath::Max(1.f, Duration);
	Clock += DeltaSeconds * Read(WorldSpeed, T);
	FlowPhase += DeltaSeconds * Read(CreekFlow, T) * 0.55f;
	MorphAmount = Read(Morph, T);
	UndulateAmount = Read(Undulate, T);
	DriftAmount = Read(ShadowDrift, T);
	WatcherAmount = Read(Watchers, T);

	const float FogAmount = Read(Fog, T);
	const float SunAmount = Read(SunSize, T);
	const psy::Forest* Data = Forest ? Forest->GetData() : nullptr;
	const psy::V3 BakedSun = Data ? Data->sunDir : PsycheMesh::ToCore(SunDirection.GetSafeNormal());
	const psy::Look Look = psy::blendLook(psy::dayLook(BakedSun), psy::otherLook(BakedSun), FogAmount, SunAmount);
	SunDirection = PsycheMesh::ToUnreal(Look.sunDir);
	const FLinearColor SunTint = FMath::Lerp(ForestSunTint, OtherSunTint, FogAmount);
	SunLight->SetWorldRotation((-SunDirection).Rotation());
	SunLight->SetLightColor(SunTint);

	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Player)
	{
		SetActorLocation(Player->GetActorLocation());
	}
	const float SporeAmount = Read(Spores, T);
	if (LeafComponent)
	{
		LeafComponent->SetVariableFloat(FName(TEXT("Intensity")), Read(LeafLift, T));
	}
	if (SporeComponent)
	{
		SporeComponent->SetVariableFloat(FName(TEXT("Intensity")), SporeAmount);
	}
	if (!Collection)
	{
		return;
	}
	SetScalar(TEXT("Clock"), Clock);
	SetScalar(TEXT("FlowPhase"), FlowPhase);
	SetScalar(TEXT("Morph"), MorphAmount);
	SetScalar(TEXT("Undulate"), UndulateAmount);
	SetScalar(TEXT("ShadowDrift"), DriftAmount);
	SetScalar(TEXT("Breath"), Read(Breath, T));
	SetScalar(TEXT("GrassWave"), Read(GrassWave, T));
	SetScalar(TEXT("LeafLift"), Read(LeafLift, T));
	SetScalar(TEXT("Stretch"), Read(Stretch, T));
	SetScalar(TEXT("Faces"), Read(Faces, T));
	SetScalar(TEXT("Spores"), SporeAmount);
	SetScalar(TEXT("Warm"), Read(Warm, T));
	SetScalar(TEXT("Palette"), Read(Palette, T));
	SetScalar(TEXT("SkyPink"), Read(SkyPink, T));
	SetScalar(TEXT("SkyOrange"), Read(SkyOrange, T));
	SetScalar(TEXT("SunSize"), SunAmount);
	SetScalar(TEXT("FogDist"), FMath::Lerp(ForestFogDistance, OtherFogDistance, FogAmount));
	SetVector(TEXT("SunTint"), SunTint);
	SetVector(TEXT("ShadeTint"), FMath::Lerp(ForestShadeTint, OtherShadeTint, FogAmount));
	SetVector(TEXT("FogColor"), FMath::Lerp(ForestFog, OtherFog, FogAmount));
	SetVector(TEXT("SunDir"), FLinearColor(Look.sunDir.x, Look.sunDir.y, Look.sunDir.z, 0.f));
	SetVector(TEXT("ShadowDir"), FLinearColor(BakedSun.x, BakedSun.y, BakedSun.z, 0.f));
	SetVector(TEXT("Origin"), FLinearColor(static_cast<float>(Origin.X), static_cast<float>(Origin.Y), static_cast<float>(Origin.Z), 0.f));
	if (const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		const FVector Eye = Camera->GetCameraLocation();
		SetVector(TEXT("CameraPos"), FLinearColor(static_cast<float>(Eye.X), static_cast<float>(Eye.Y), static_cast<float>(Eye.Z), 0.f));
	}
}

// ---------------------------------------------------------------- sound

UAudioComponent* APsycheDirector::AddLoop(const TCHAR* SoundName, const FVector* Where, float Reach)
{
	USoundBase* Sound = LoadSound(SoundName);
	if (!Sound)
	{
		return nullptr;
	}
	UAudioComponent* Loop = NewObject<UAudioComponent>(this);
	Loop->bAutoActivate = false;
	Loop->bAutoDestroy = false;
	Loop->SetSound(Sound);
	if (Where)
	{
		Loop->bAllowSpatialization = true;
		Loop->bOverrideAttenuation = true;
		Loop->AttenuationOverrides.bAttenuate = true;
		Loop->AttenuationOverrides.bSpatialize = true;
		Loop->AttenuationOverrides.AttenuationShapeExtents = FVector(Reach * 0.15f, 0.0, 0.0);
		Loop->AttenuationOverrides.FalloffDistance = Reach;
	}
	else
	{
		Loop->bAllowSpatialization = false;
	}
	Loop->RegisterComponent();
	if (Where)
	{
		// Not attached: these stay where they are in the forest.
		Loop->SetWorldLocation(*Where);
	}
	Loop->SetVolumeMultiplier(0.001f);
	Loop->Play(FMath::FRandRange(0.f, 3.f));
	return Loop;
}

void APsycheDirector::SetUpSound()
{
	WindLoop = AddLoop(TEXT("S_Wind"), nullptr, 0.f);
	OtherLoop = AddLoop(TEXT("S_OtherAir"), nullptr, 0.f);
	RumbleLoop = AddLoop(TEXT("S_Rumble"), nullptr, 0.f);
	const psy::Forest* Data = Forest ? Forest->GetData() : nullptr;
	if (Data)
	{
		for (const psy::V3& P : Data->creekPoints)
		{
			const FVector At = PsycheMesh::ToUnreal(P);
			if (UAudioComponent* Loop = AddLoop(TEXT("S_Creek"), &At, 2600.f))
			{
				CreekLoops.Add(Loop);
			}
		}
		for (size_t i = 0; i < Data->birdPerches.size(); ++i)
		{
			const FVector At = PsycheMesh::ToUnreal(Data->birdPerches[i]);
			if (UAudioComponent* Loop = AddLoop(TEXT("S_Leaves"), &At, 3600.f))
			{
				LeafLoops.Add(Loop);
			}
			const FVector Low(At.X, At.Y, At.Z * 0.3);
			if (UAudioComponent* Loop = AddLoop(TEXT("S_TreeBreath"), &Low, 1900.f))
			{
				BreathLoops.Add(Loop);
			}
		}
	}
	for (const TCHAR* Name : {TEXT("S_Bird1"), TEXT("S_Bird2"), TEXT("S_Bird3")})
	{
		if (USoundBase* Call = LoadSound(Name))
		{
			BirdCalls.Add(Call);
		}
	}
	NearSound = NewObject<USoundAttenuation>(this);
	NearSound->Attenuation.bAttenuate = true;
	NearSound->Attenuation.bSpatialize = true;
	NearSound->Attenuation.AttenuationShapeExtents = FVector(700.0, 0.0, 0.0);
	NearSound->Attenuation.FalloffDistance = 6500.f;
}

void APsycheDirector::UpdateSound(float DeltaSeconds)
{
	const float T = Seconds * 20.f / FMath::Max(1.f, Duration);
	const float Pitch = FMath::Clamp(Read(AudioPitch, T), 0.2f, 2.f);
	const float Other = Read(OtherAmbience, T);
	const float Quiet = FMath::Lerp(1.f, 0.35f, Other);
	const auto Set = [this](UAudioComponent* Loop, float Volume, float NewPitch)
	{
		if (Loop)
		{
			// Never quite zero, so loops keep running instead of being cut off.
			Loop->SetVolumeMultiplier(FMath::Max(0.001f, Volume * SoundVolume));
			Loop->SetPitchMultiplier(NewPitch);
		}
	};
	Set(WindLoop, 0.45f * Quiet, Pitch);
	Set(OtherLoop, 0.6f * Other, 1.f);
	Set(RumbleLoop, 0.8f * Read(Rumble, T), 1.f);
	for (const TObjectPtr<UAudioComponent>& Loop : CreekLoops)
	{
		Set(Loop, 0.7f * FMath::Lerp(1.f, 0.6f, Other), Pitch);
	}
	for (const TObjectPtr<UAudioComponent>& Loop : LeafLoops)
	{
		Set(Loop, 0.4f * Quiet, Pitch);
	}
	const float BreathNow = Read(Breath, T);
	for (const TObjectPtr<UAudioComponent>& Loop : BreathLoops)
	{
		Set(Loop, 0.55f * BreathNow, 1.f);
	}

	NextBird -= DeltaSeconds;
	const psy::Forest* Data = Forest ? Forest->GetData() : nullptr;
	if (NextBird <= 0.f && BirdCalls.Num() > 0 && Data && !Data->birdPerches.empty())
	{
		NextBird = FMath::FRandRange(1.4f, 5.f);
		const float Volume = Read(Birds, T);
		if (Volume > 0.05f)
		{
			const int32 Perch = FMath::RandRange(0, static_cast<int32>(Data->birdPerches.size()) - 1);
			const FVector At = PsycheMesh::ToUnreal(Data->birdPerches[static_cast<size_t>(Perch)]);
			UGameplayStatics::PlaySoundAtLocation(this, BirdCalls[FMath::RandRange(0, BirdCalls.Num() - 1)], At, FRotator::ZeroRotator,
				0.6f * Volume * SoundVolume, Pitch * FMath::FRandRange(0.92f, 1.08f), 0.f, NearSound);
		}
	}
}
