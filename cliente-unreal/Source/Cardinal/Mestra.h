// A Mestra da Guilda, na entrada da vila, ao lado do quadro de avisos.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mestra.generated.h"

class UFigura;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API AMestra : public AActor
{
	GENERATED_BODY()

public:
	AMestra();
	virtual void BeginPlay() override;
	void Cumprimentar();
	FVector Topo() const { return GetActorLocation() + FVector(0.f, 0.f, 235.f); }

	/** Distância para conversar, em centímetros. */
	static constexpr float Alcance = 380.f;

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UFigura> Figura;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Quadro;
};
