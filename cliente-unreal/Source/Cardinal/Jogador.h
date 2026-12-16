// O seu cavaleiro: WASD relativo à câmera, botão direito gira, rolagem aproxima, espaço pula.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Jogador.generated.h"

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

	/** O servidor discordou da posição: desliza até lá (investida) ou aparece lá (renascer). */
	void Corrigir(const FVector& Onde);
	bool Deslizando() const { return DeslizeHa < DuracaoDoDeslize; }
	void Olhar(const FVector& Ponto);

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UFigura> Figura;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USpringArmComponent> Braco;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UCameraComponent> Camera;

	bool bPodeAndar = true;

private:
	FVector NoChaoEmPe(const FVector& Onde) const;
	FRotator Vista = FRotator(-18.f, -90.f, 0.f);       // começa olhando para o norte, para a Porta
	float Distancia = 620.f, DeslizeHa = 1.f, DuracaoDoDeslize = 0.25f;
	FVector DeslizeDe = FVector::ZeroVector, DeslizeAte = FVector::ZeroVector;
};
