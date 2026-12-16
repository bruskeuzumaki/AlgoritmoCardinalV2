// Sons e efeitos de golpe: faíscas, clarão em quem apanha e os sons posicionados no mundo.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Efeitos.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMeshComponent;
class USoundAttenuation;
class USoundBase;

enum class ETipoDeFaisca : uint8 { Ouro, Fogo, Azul, Quantos };

UCLASS()
class CARDINAL_API AEfeitos : public AActor
{
	GENERATED_BODY()

public:
	AEfeitos();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void Faiscas(const FVector& Onde, ETipoDeFaisca Tipo, int32 Quantas, float Impulso = 1.f);
	/** Um brilho rápido por cima do corpo. */
	void Clarao(UMeshComponent* Corpo, const FLinearColor& Cor, float Forca = 1.f);
	/** Som no lugar em que aconteceu: vem do lado certo no fone. */
	void Som(FName Nome, const FVector& Onde, float Altura = 1.f);
	/** Som da interface, igual dos dois lados. */
	void SomDaTela(FName Nome, float Altura = 1.f);

	float Volume = 0.8f;

private:
	struct FFaisca { FVector P = FVector::ZeroVector, V = FVector::ZeroVector; float Resta = 0.f, Dura = 1.f, Grossura = 0.03f; };
	struct FBrilho { TWeakObjectPtr<UMeshComponent> Corpo; TWeakObjectPtr<UMaterialInstanceDynamic> Tinta; float Resta = 0.f, Forca = 1.f; };
	struct FNuvem { TArray<FFaisca> Faiscas; int32 Proxima = 0; bool bViva = false; };

	USoundBase* Achar(FName Nome) const;

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Desenhos;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<USoundBase>> Sons;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Distancia;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> TintaDoClarao;
	TArray<FNuvem> Nuvens;
	TArray<FBrilho> Brilhos;
};
