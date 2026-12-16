// Uma criatura ou outro jogador na cena. Só desliza até onde o servidor diz que está.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Criatura.generated.h"

class UFigura;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API ACriatura : public AActor
{
	GENERATED_BODY()

public:
	ACriatura();
	virtual void Tick(float DeltaSeconds) override;

	void Vestir(const FString& Qual);
	void IrPara(const FVector& Onde);
	void Aparecer(const FVector& Onde);
	void Morrer();
	void Bote() { BoteAte = 0.35f; }
	bool Morta() const { return MorteHa >= 0.f; }
	/** Ponto acima da cabeça, para a placa e os números. */
	FVector Topo() const;

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Corpo;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UFigura> Figura;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Simples;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Anel;

	// o que o servidor contou por último
	FString Id, Monstro, Nome, AlvoDe;
	float Vida = 1.f, GolpePesado = 0.f;
	bool bContraVoce = false, bPacifica = false, bVoltando = false, bJogador = false;
	/** Para onde olhar quando luta; nulo = para onde anda. */
	TWeakObjectPtr<AActor> Olhando;

private:
	FVector Destino = FVector::ZeroVector;
	float Altura = 1.f, MorteHa = -1.f, BoteAte = 0.f, Balanco = 0.f;
};
