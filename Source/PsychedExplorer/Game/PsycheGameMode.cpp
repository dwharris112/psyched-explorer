#include "Game/PsycheGameMode.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/PsycheDirector.h"
#include "Game/PsycheExplorer.h"
#include "Game/PsycheForest.h"
#include "Game/PsycheMeshTools.h"
#include "Game/PsycheWatcher.h"
#include "GameFramework/PlayerStart.h"

namespace
{
	template <class T>
	bool HasActor(UWorld* World)
	{
		for (TActorIterator<T> It(World); It; ++It)
		{
			return true;
		}
		return false;
	}

	/** Prefers the Blueprint that the setup script made, so changes there take effect. */
	template <class T>
	TSubclassOf<T> BlueprintOr(const TCHAR* Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/Psyche/Blueprints/%s.%s_C"), Name, Name);
		UClass* Found = LoadClass<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
		return Found ? Found : T::StaticClass();
	}
}

APsycheGameMode::APsycheGameMode()
{
	DefaultPawnClass = APsycheExplorer::StaticClass();
	HUDClass = APsycheHUD::StaticClass();
}

void APsycheGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	DefaultPawnClass = BlueprintOr<APsycheExplorer>(TEXT("BP_PsycheExplorer"));
	UWorld* World = GetWorld();
	if (!HasActor<APsycheForest>(World))
	{
		World->SpawnActor<APsycheForest>(APsycheForest::StaticClass(), FTransform::Identity);
	}
	if (!HasActor<APsycheDirector>(World))
	{
		World->SpawnActor<APsycheDirector>(BlueprintOr<APsycheDirector>(TEXT("BP_PsycheDirector")), FTransform::Identity);
	}
	if (!HasActor<APlayerStart>(World))
	{
		World->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), FTransform(FRotator(0.0, 10.0, 0.0), FVector(-250.0, -40.0, 300.0)));
	}
}

AActor* APsycheGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		return *It;
	}
	return Super::ChoosePlayerStart_Implementation(Player);
}

void APsycheGameMode::StartPlay()
{
	Super::StartPlay();
	APsycheDirector* Director = APsycheDirector::Find(this);
	for (TActorIterator<APsycheForest> It(GetWorld()); It; ++It)
	{
		const psy::Forest* Data = It->GetData();
		if (!Data)
		{
			continue;
		}
		for (const psy::CreatureSpot& Spot : Data->creatures)
		{
			if (APsycheWatcher* Watcher = GetWorld()->SpawnActor<APsycheWatcher>(APsycheWatcher::StaticClass(), FTransform::Identity))
			{
				Watcher->SetUp(Spot.kind, PsycheMesh::ToUnreal(Spot.pos), Director);
			}
		}
		break;
	}
}

void APsycheHUD::Line(const FString& Text, float Y, float Scale)
{
	UFont* Font = GEngine ? GEngine->GetMediumFont() : nullptr;
	if (!Font || !Canvas)
	{
		return;
	}
	float Width = 0.f, Height = 0.f;
	GetTextSize(Text, Width, Height, Font, Scale);
	const float X = (Canvas->ClipX - Width) * 0.5f;
	const FLinearColor Ink(0.02f, 0.006f, 0.016f, Prompt), Paper(0.93f, 0.88f, 0.66f, Prompt);
	DrawText(Text, Ink, X + 2.f, Y + 2.f, Font, Scale);
	DrawText(Text, Paper, X, Y, Font, Scale);
}

void APsycheHUD::DrawHUD()
{
	Super::DrawHUD();
	const APsycheExplorer* Explorer = Cast<APsycheExplorer>(GetOwningPawn());
	const bool bNear = Explorer && Explorer->CanEat();
	Prompt = FMath::FInterpTo(Prompt, bNear ? 1.f : 0.f, RenderDelta, 6.f);
	if (Canvas && Prompt > 0.02f)
	{
		Line(TEXT("E   eat the mushroom"), Canvas->ClipY * 0.8f, 1.4f);
	}
}
