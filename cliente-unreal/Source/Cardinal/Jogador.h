// O seu cavaleiro: WASD relativo à câmera, botão direito gira, rolagem aproxima, espaço pula.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Jogador.generated.h"

class AEfeitos;
class UCameraComponent;
class UFigura;
class USpringArmComponent;

UCLASS()
class CARDINAL_API AJogador : public ACharacter
{
	GENERATED_BODY()

public:
	AJogador();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** O servidor discordou da posição: desliza até lá ou, se for longe, aparece lá (renascer). */
	void Corrigir(const FVector& Onde);
	/** Investida: corre pelos pontos que o servidor escolheu, contornando os obstáculos. */
	void Percorrer(const TArray<FVector>& Pontos);
	bool Deslizando() const { return DeslizeHa < DuracaoDoDeslize; }
	void Olhar(const FVector& Ponto);
	/** Vira a câmera para um rumo, em graus do Unreal. */
	void Virar(float Rumo);

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UFigura> Figura;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USpringArmComponent> Braco;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UCameraComponent> Camera;

	/** Um tranco na câmera, em centímetros. */
	void Tremer(float Forca);
	/** Graus que a câmera já girou: serve para a dica saber que você descobriu como. */
	float Girado = 0.f;
	/** Quanto o mouse já andou com o botão direito apertado: separa olhar em volta de clicar. */
	float Arrastado = 0.f;
	/** Na bancada da forja, as teclas são da forja. */
	bool bMaosOcupadas = false;
	/** A roda do mouse está servindo a outra coisa. */
	bool bRodaOcupada = false;

	/** Passo leve: segurando Ctrl, ou ligado com V. */
	bool bDeLeve = false;
	/** O jeito do nível 7 muda a corrida: 1 é a de todos. Quem decide é o servidor. */
	float Ligeireza = 1.f;
	bool bPodeAndar = true;
	TWeakObjectPtr<AEfeitos> Efeitos;

private:
	FVector EmPe(const FVector& Onde) const;
	/** Toca o que o corpo fez barulho neste quadro. */
	void Ouvir();
	FRotator Vista = FRotator(-18.f, -90.f, 0.f);       // começa olhando para o norte, para a Porta
	float Distancia = 620.f, DeslizeHa = 1.f, DuracaoDoDeslize = 0.25f, Tremor = 0.f, Andado = 0.f;
	int32 Passada = 0;
	bool bLeveLigado = false;
	TArray<FVector> Trajeto;
};
