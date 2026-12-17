// A carroça da estrada e os dois que a puxam. O servidor diz onde ela está; aqui ela anda, balança e se mostra.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Caravana.generated.h"

class FJsonObject;
class UFigura;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API ACaravana : public AActor
{
	GENERATED_BODY()

public:
	ACaravana();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Nulo: ela está longe demais para se ver. */
	void Receber(const TSharedPtr<FJsonObject>& Estado);
	FVector Topo() const { return GetActorLocation() + FVector(0.0, 0.0, 290.0); }

	// o que o HUD lê
	FString Estado, Destino;
	float Carga = 1.f;
	float ParteEm = 0.f;
	float Andou = 0.f;
	bool bVisivel = false;
	bool bJunto = false;

private:
	void Mostrar(bool bSim);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Carroca;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Lugares;
	UPROPERTY(Transient) TArray<TObjectPtr<UFigura>> Carregadores;
	FVector Destino_ = FVector::ZeroVector;
	FVector Impulso = FVector::ZeroVector;
	FVector Rumo = FVector(0.0, 1.0, 0.0);
	float Sacode = 0.f;
};
