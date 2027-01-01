// O Depósito do Rei Golem e a boca dele no Campo Aberto. O servidor manda a planta e o estado; aqui só se mostra.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Masmorra.generated.h"

class ACriatura;
struct FSinal;
class FJsonObject;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

USTRUCT()
struct FPlacaDePedra
{
	GENERATED_BODY()

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Base;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Sinal;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Tinta;
	FString Palavra;
	FVector Onde = FVector::ZeroVector;
	bool bAcesa = false;
};

UCLASS()
class CARDINAL_API AMasmorra : public AActor
{
	GENERATED_BODY()

public:
	AMasmorra();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** A masmorra fica a 400 m do campo no mapa do Unreal, com a própria contagem de metros. */
	static constexpr double Longe = 2000.0;

	/** Entrou (com a planta do servidor) ou saiu (nulo). */
	void Abrir(const TSharedPtr<FJsonObject>& Planta);
	void Receber(const TSharedPtr<FJsonObject>& Estado);
	void PorABoca(const FVector& Onde);
	void Balancar() { Balanco = 1.f; }

	bool Dentro() const { return bDentro; }
	/** O que dá para tocar daqui: o sinal de uma placa, "gongo" ou vazio. */
	FString AoAlcance(const FVector& Onde) const;
	bool NaSaida(const FVector& Onde) const;
	bool NaBoca(const FVector& Onde) const { return bTemBoca && FVector::Dist2D(Onde, Entrada) < 420.0; }
	const FVector& OndeSeEntra() const { return Entrada; }
	const FVector& OndeSeSai() const { return Saida; }
	FString Objetivo() const;
	bool TemBoca() const { return bTemBoca; }
	/** O que dá para usar lá dentro, a menos de `Ate` cm: as placas e o gongo. */
	void Sinais(const FVector& Aqui, double Ate, TArray<FSinal>& Achados) const;
	void SinalDoMartelo(FSinal& Um) const;
	bool TemMartelo() const { return bDentro && bVencida && Martelo.Num() > 1; }
	/** A luz da saída, no fundo do salão, com o capataz resolvido. */
	bool CampoAceso() const { return bDentro && bVencida; }
	const FVector& OndeDoCampo() const { return Fundo; }
	bool Rachada() const { return Racha > 0.f; }
	/** O teto vai descer no salão inteiro: só escapa quem está atrás de uma coluna de pé. */
	bool FechandoAConta() const { return ContaResta > 0.f; }

	float Racha = 0.f;
	float ContaResta = 0.f;
	float ContaTotal = 4.f;
	bool bNoAbrigo = false;
	/** A tarefa de quem tem algo a ver no fundo; vazia, vale a de sempre. */
	FString Fazer;
	/** Há algo no fundo que a missão manda olhar, e a pessoa ainda não olhou. */
	bool bFaltaVer = false;
	int32 Restam = 3;
	bool bPortaDoMinerio = false, bPortaDasMedidas = false, bVencida = false;
	FString Inscricao;
	TArray<FVector4> Salas;

private:
	UStaticMeshComponent* Peca(const TCHAR* Modelo, const FVector& Onde, bool bSolida);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pecas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Portas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Colunas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Escombros;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Bordas;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Miolos;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Luzes;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Refugios;      // os anéis dourados atrás das colunas
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Martelo;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> LuzDoMartelo;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Campo;         // a saída: um anel no chão e dois fachos de luz
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> LuzDoCampo;
	float CampoCresce = 0.f;
	TArray<int32> DoSalao;                                                       // quais das luzes são as tochas do salão do capataz
	UPROPERTY(Transient) TArray<FPlacaDePedra> Placas;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Gongo;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Boca;
	FVector Entrada = FVector::ZeroVector, Saida = FVector::ZeroVector, Fundo = FVector::ZeroVector, OndeGongo = FVector::ZeroVector;
	TArray<float> Abertura;
	float Balanco = 0.f;
	bool bDentro = false, bTemBoca = false, bMontada = false;
};
