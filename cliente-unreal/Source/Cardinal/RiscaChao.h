// O Risca-Chão na cena: os riscos na terra, a pedra cortada e o fogo que corre pelo chão antes de ele vir. O servidor diz o que há e onde.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RiscaChao.generated.h"

class FJsonObject;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API ARiscaChao : public AActor
{
	GENERATED_BODY()

public:
	ARiscaChao();
	virtual void Tick(float DeltaSeconds) override;

	/** Nulo: não há nada dele por perto. */
	void Receber(const TSharedPtr<FJsonObject>& Estado);
	/** A pedra partida ao meio, na beira do primeiro lugar dele. */
	void PorAPedra(const FVector& Onde);
	/** Onde a ponta do fogo está agora; falso se não há fogo. */
	bool PontaDoFogo(FVector& Onde) const;
	/** A lâmina nas costas dele: presa ao corpo que anda. */
	static void PorALamina(AActor* Dono, USceneComponent* Corpo, TArray<TObjectPtr<UStaticMeshComponent>>& Pecas);

	// o que o HUD lê
	bool bPerigo = false, bLuta = false, bCaiu = false, bEmVoce = false, bDiz = false;
	/** "" | risca | corre */
	FString Fase;
	float Falta = 0.f, Preso = 0.f;
	int32 Resta = 0, Quedas = -1;

private:
	/** O terreno ainda não chegou: sem ele, tudo pousaria no zero. Desiste de esperar depois de algumas notícias. */
	bool SemChao(const FVector& Onde);
	void Riscar(const TArray<TArray<double>>& Quais, bool bVelhos);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Sulcos;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pedra;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Fogo;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Chamas;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Luz;
	FString Desenhados;
	FVector De = FVector::ZeroVector, Ate = FVector::ZeroVector, DeVisto = FVector::ZeroVector, AteVisto = FVector::ZeroVector;
	/** Quantas vezes já se esperou o terreno chegar para pousar os riscos nele. */
	int32 Esperas = 0;
	float Aviso = 1.f, Livre = 0.f, Acendeu = 0.f;
};
