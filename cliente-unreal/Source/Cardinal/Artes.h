// O que sai das mãos de quem não é da espada: brasas, flechas, notas, círculos no chão e o que cai do alto.
// Nada aqui decide coisa alguma: o servidor já disse quem foi atingido; isto só mostra o caminho até lá.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Artes.generated.h"

class AEfeitos;
class UFigura;
class UPointLightComponent;
class UStaticMeshComponent;

enum class EDisparo : uint8 { Brasa, Flecha, Nota };

UCLASS()
class CARDINAL_API AArtes : public AActor
{
	GENERATED_BODY()

public:
	AArtes();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Parte da arma de `De` quando o gesto chega lá, persegue `Para` e chama `Ao` ao encostar. */
	/** Quantos segundos um disparo leva para vencer esta distância, em centímetros. */
	static float Voo(EDisparo Tipo, double Longe);
	void Disparar(UFigura* De, AActor* Para, EDisparo Tipo, float Espera, float Tamanho, TFunction<void()> Ao);
	/** De um ponto a outro, sem dono. */
	void Lancar(const FVector& De, const FVector& Ate, EDisparo Tipo, float Espera, float Tamanho, TFunction<void()> Ao);
	/** Como Disparar, mas ao contrário: sai do alvo e vem para a arma. */
	void Recolher(AActor* De, UFigura* Para, float Espera);
	void Circulo(const FVector& Centro, float Raio, float Dura);
	void Chover(const FVector& Centro, float Raio);
	void Explodir(const FVector& Centro, float Raio);

	UPROPERTY(Transient) TObjectPtr<AEfeitos> Efeitos;

private:
	struct FDisparo
	{
		int32 Corpo = INDEX_NONE;
		EDisparo Tipo = EDisparo::Brasa;
		TWeakObjectPtr<UFigura> DaArma, ParaAArma;
		TWeakObjectPtr<AActor> Alvo;
		FVector Onde = FVector::ZeroVector, Fim = FVector::ZeroVector;
		float Espera = 0.f, Vida = 0.f, Tamanho = 1.f, Rastro = 0.f;
		bool bSaiu = false;
		TFunction<void()> Ao;
	};
	struct FRoda { int32 Corpo = INDEX_NONE; float Ate = 0.f, Desde = 0.f, Raio = 0.f; };
	FDisparo& Novo(EDisparo Tipo, float Espera, float Tamanho, TFunction<void()> Ao);
	int32 Vago(const TArray<TObjectPtr<UStaticMeshComponent>>& Deles) const;
	UStaticMeshComponent* Peca(const TCHAR* Malha, const TCHAR* Tinta);

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Brasas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Flechas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Notas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Aneis;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Luz;
	TArray<FDisparo> Disparos;
	TArray<FRoda> Rodas;
	float LuzAte = -1.f, LuzForca = 0.f;
};
