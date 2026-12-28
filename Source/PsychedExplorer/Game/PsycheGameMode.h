#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "PsycheGameMode.generated.h"

/** Starts the game on any map: adds the forest and the director if the map has none, then the watchers. */
UCLASS()
class PSYCHEDEXPLORER_API APsycheGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APsycheGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
};

/** One line of text when a mushroom is close enough to eat. */
UCLASS()
class PSYCHEDEXPLORER_API APsycheHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	void Line(const FString& Text, float Y, float Scale);
	float Prompt = 0.f;
};
