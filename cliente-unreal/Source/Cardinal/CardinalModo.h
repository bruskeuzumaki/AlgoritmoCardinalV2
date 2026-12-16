#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CardinalModo.generated.h"

UCLASS()
class CARDINAL_API ACardinalModo : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACardinalModo();
	virtual void StartPlay() override;
};
