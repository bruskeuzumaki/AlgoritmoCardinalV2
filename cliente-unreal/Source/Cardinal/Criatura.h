// Uma criatura ou outro jogador na cena. Só desliza até onde o servidor diz que está.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Criatura.generated.h"

class UFigura;
class UMeshComponent;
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
	/** Parou de trabalhar: senta e fica. */
	void Adormecer();
	void Bote() { BoteAte = 0.35f; }
	bool Morta() const { return MorteHa >= 0.f; }
	/** O corpo que está aparecendo, com ou sem esqueleto. */
	UMeshComponent* CorpoVisivel() const;
	/** Meio do corpo: de onde saem as faíscas. */
	FVector Peito() const;
	/** Ponto acima da cabeça, para a placa e os números. */
	FVector Topo() const;

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Corpo;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UFigura> Figura;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Simples;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Anel;
	/** Círculo que fecha enquanto o golpe pesado se prepara. */
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Ameaca;

	// o que o servidor contou por último
	FString Id, Monstro, Nome, AlvoDe;
	float Vida = 1.f, GolpePesado = 0.f, DuracaoDoPesado = 1.5f;
	bool bContraVoce = false, bPacifica = false, bVoltando = false, bJogador = false, bDoGrupo = false, bCaido = false, bLevantavel = true, bMarcada = false, bPresa = false, bLenta = false;
	/** O que disse por último, e quando. */
	FString Fala;
	float FalaEm = -100.f;
	/** O outro jogador está levantando alguém. */
	bool bReanimando = false;
	/** Para onde olhar quando luta; nulo = para onde anda. */
	TWeakObjectPtr<AActor> Olhando;

private:
	FVector Destino = FVector::ZeroVector;
	FVector Impulso = FVector::ZeroVector;          // cm/s no chão: o passo é contínuo mesmo com notícias aos saltos
	bool bDormindo = false;
	float Largura = 1.f;
	float Altura = 1.f, MorteHa = -1.f, BoteAte = 0.f, Balanco = 0.f;
};
