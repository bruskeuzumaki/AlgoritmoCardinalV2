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
	/** O que ela é, se não é como as outras (rara, nomeada, elite, chefe, forte), e como isso se diz embaixo do nome. */
	FString Posto, Legenda;
	float Vida = 1.f, GolpePesado = 0.f, DuracaoDoPesado = 1.5f;
	bool bContraVoce = false, bPacifica = false, bVoltando = false, bJogador = false, bDoGrupo = false, bCaido = false, bLevantavel = true, bMarcada = false, bPresa = false, bLenta = false, bCravada = false;
	/** Sumida na cinza; deitada; agachada para saltar. */
	bool bOculta = false, bDeitada = false, bRendida = false, bVaiSaltar = false;
	/** Não dá para escolhê-la agora: ninguém a vê, ou ela já não luta. */
	bool ForaDeAlcance() const { return bOculta || bRendida; }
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
	void Enfaixar();
	bool bDormindo = false;
	/** A loba velha: maior, clara, e manca de uma pata. */
	bool bManca = false;
	float Deitou = 0.f, Agachou = 0.f, Cravou = 0.f;
	/** A lâmina quebrada nas costas do Risca-Chão. */
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Lamina;
	/** As patas estendidas e o curativo, que só se veem com ela deitada. */
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Curativo;
	float Largura = 1.f;
	float Altura = 1.f, MorteHa = -1.f, BoteAte = 0.f, Balanco = 0.f;
};
