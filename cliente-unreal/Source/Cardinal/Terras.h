// As terras do primeiro Andar: o chão, a água, os bosques, as casas do Pouso e as fornalhas das estradas.
// Tudo vem de Origem/terras.* (Fonte/gerar_terras.py). Aqui só se põe no lugar; quem sabe de regra é o servidor.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Terras.generated.h"

class AEfeitos;
class FJsonObject;
class APlayerController;
class UFigura;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** Uma fornalha de estrada. Acesa ou não é coisa de cada pessoa. */
USTRUCT()
struct FForno
{
	GENERATED_BODY()

	FString Id, Nome;
	FVector Onde = FVector::ZeroVector;
	bool bAcesa = false;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Brasas;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Luz;
};

/** Um veio de ferro. O que resta é do mundo: a pessoa só vê uma palavra (seco, quase seco, pela metade, cheio). */
USTRUCT()
struct FVeio
{
	GENERATED_BODY()

	FString Id, Nome, Nivel;
	FVector Onde = FVector::ZeroVector;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Rocha;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Brilho;
};

UCLASS()
class CARDINAL_API ATerras : public AActor
{
	GENERATED_BODY()

public:
	ATerras();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** A lista que o servidor manda ao entrar e cada vez que uma se acende. */
	void Receber(const TArray<TSharedPtr<FJsonObject>>& Lista);
	/** A que está ao alcance da mão; nulo se não há. */
	const FForno* AoAlcance(const FVector& Aqui) const;
	/** Os veios de ferro, como o servidor os conta; refaz o brilho de cada um a cada golpe. */
	void ReceberVeios(const TArray<TSharedPtr<FJsonObject>>& Lista);
	/** O que está ao alcance da picareta; nulo se não há. */
	const FVeio* VeioAoAlcance(const FVector& Aqui) const;
	const TArray<FVeio>& Veios() const { return DosVeios; }
	/** A luz na entrada do casebre: só quem tem a chave vê que há alguém em casa. */
	void Morar(const FVector& Soleira, bool bMinha);
	/** Ória, ao lado do poço do Pouso. Só existe depois que o servidor diz onde. */
	void PorOuvinte(const FVector& Onde);
	void OuvinteFala();
	bool TemOuvinte() const { return Oria != nullptr; }
	const FVector& Ouvinte() const { return OndeOuve; }
	const TArray<FForno>& Fornos() const { return Fogos; }
	TWeakObjectPtr<AEfeitos> Efeitos;

private:
	UStaticMesh* Modelo(const FString& Nome) const;
	bool LerAlturas();
	void Plantar();
	UInstancedStaticMeshComponent* Grupo(UStaticMesh* Malha, bool bSolido, int32 Some);
	void Capinar(const FVector& Aqui);
	void Semear(const FIntPoint& Celula, UInstancedStaticMeshComponent* Onde);
	void PorGente();
	/** As copas perto da câmera se abrem para a pessoa aparecer. */
	void AbrirCopas(const APlayerController* C, const FVector& Aqui);
	/** Altura do chão (cm) num ponto do Unreal (cm), pelos mesmos triângulos da malha. */
	double Altura(double X, double Y) const;
	float Verde(double X, double Y) const;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pecas;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Grupos;
	UPROPERTY(Transient) TMap<FIntPoint, TObjectPtr<UInstancedStaticMeshComponent>> Capim;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> CapimLivre;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Copas;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> Folhas;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CopaAberta;
	UPROPERTY(Transient) TArray<TObjectPtr<UFigura>> Vigias;
	UPROPERTY(Transient) TArray<FForno> Fogos;
	UPROPERTY(Transient) TArray<FVeio> DosVeios;
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> Moita;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Lareira;
	UPROPERTY(Transient) TObjectPtr<UFigura> Oria;
	FVector OndeOuve = FVector::ZeroVector;

	TArray<uint8> Alturas, Verdes;
	int32 Lado = 0;
	double Passo = 1.0, CantoX = 0.0, CantoY = 0.0;
	float ProximaFagulha = 0.f;
};
