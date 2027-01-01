// A pedreira e o salão que ela escondia. O servidor manda a planta e o estado; aqui só se mostra.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Fundo.generated.h"

class FJsonObject;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMeshComponent;

struct FSinal;

USTRUCT()
struct FCorrenteDoTeto
{
	GENERATED_BODY()

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Peca;
	FString Id;
	FVector Onde = FVector::ZeroVector;
	float Balanco = 0.f;
	bool bPronta = true;
};

UCLASS()
class CARDINAL_API AFundo : public AActor
{
	GENERATED_BODY()

public:
	AFundo();
	virtual void Tick(float DeltaSeconds) override;

	/** O salão fica longe do campo e longe do Depósito, com a própria contagem de metros. */
	static constexpr double Longe = 3000.0;

	/** Entrou (com a planta do servidor) ou saiu (nulo). */
	void Abrir(const TSharedPtr<FJsonObject>& Planta);
	void Receber(const TSharedPtr<FJsonObject>& Estado);
	/** O bloco na corda, lá em cima, no campo. */
	void PorAPedreira(const FVector& Onde, bool bAberta);
	void Balancar(const FString& Corrente);

	bool Dentro() const { return bDentro; }
	bool TemPedreira() const { return bTemPedreira; }
	bool NaPedreira(const FVector& Onde) const { return bTemPedreira && FVector::Dist2D(Onde, Pedreira) < 580.0; }
	bool NaSaida(const FVector& Onde) const { return bDentro && FVector::Dist2D(Onde, Saida) < 320.0; }
	/** A corrente ao alcance da mão, ou vazio. */
	FString AoAlcance(const FVector& Onde) const;
	const FVector& OndeSeSai() const { return Saida; }
	/** As correntes que se podem puxar, a menos de `Ate` cm. */
	void Sinais(const FVector& Aqui, double Ate, TArray<FSinal>& Achados) const;
	const FVector& OndeSeEntra() const { return Pedreira; }

	// --- o que o HUD lê ---
	TArray<FVector4> Salas;
	FString Dito;
	int32 Fase = 1, Quantos = 0, Tamanho = 0, Maos = 1;
	/** Quanta gente há embaixo de cada bloco que desce. */
	TArray<int32> Embaixo;
	float Peso = 0.f, DuracaoDoPeso = 8.f;
	float Vida = 1.f, Barulho = 0.f, Ouve = 0.25f, Tapando = 0.f, Exausto = 0.f, Mudando = 0.f, AvisoDoPedido = 0.f, Pedido = 0.f, Grito = 0.f, DuracaoDoGrito = 3.4f;
	bool bLuta = false, bVencido = false, bEco = false, bFechada = false;

private:
	UStaticMeshComponent* Peca(const TCHAR* Modelo, const FVector& Onde, bool bSolida);
	UPointLightComponent* Luz(const FVector& Onde, const FLinearColor& Cor, float Forca, float Alcance_);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pecas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Abrigos;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Escombros;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Bordas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Miolos;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Circulos;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Caindo;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Luzes;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> LuzesDosAbrigos;
	UPROPERTY(Transient) TArray<FCorrenteDoTeto> Correntes;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Passagem;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Descida;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Bloco;
	FVector Pedreira = FVector::ZeroVector, Saida = FVector::ZeroVector;
	bool bDentro = false, bMontado = false, bTemPedreira = false;
	FVector OndePassa = FVector::ZeroVector;
	float Fechando = 0.f;
	float AlturaDoBloco = 0.f, AlvoDoBloco = 0.f;
};
