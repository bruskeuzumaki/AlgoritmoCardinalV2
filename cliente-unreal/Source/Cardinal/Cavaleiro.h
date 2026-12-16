// A capela sem porta e quem espera nela. O servidor diz se há alguém, onde e em que pose; aqui só se mostra.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Cavaleiro.generated.h"

class FJsonObject;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API ACavaleiro : public AActor
{
	GENERATED_BODY()

public:
	ACavaleiro();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Nulo: nesta zona não há capela. */
	void Receber(const TSharedPtr<FJsonObject>& Estado);
	/** O aço dele tem brilho de metal, não de pano. */
	static void Polir(UStaticMeshComponent* C);

	/** Altura do piso da capela, a mesma de Fonte/gerar_cena.py (CAPELA). */
	static constexpr double Piso = 62.0;

	// o que o HUD e as teclas leem
	FString Pode;
	FVector Altar = FVector::ZeroVector;
	float Passou = 0.f;
	bool bMarca = false;
	bool bChamando = false;
	bool bAjoelhado = false;
	/** Para quem ele olha. */
	TWeakObjectPtr<AActor> Olhando;

private:
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Capela;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Corpo;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Velas;
	FString Postura;
};
