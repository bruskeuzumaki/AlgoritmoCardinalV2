// O Cinzal na cena: os rastros, o couro, a cinza que se levanta e a loba que se vê de longe. O servidor diz o que há e onde.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Cinzal.generated.h"

class FJsonObject;
class UFigura;
class UStaticMeshComponent;

/** Um dos rastros, como o servidor o conta. */
struct FRastroDoCinzal
{
	FString Id, Nome;
	FVector Onde = FVector::ZeroVector;
	bool bVisto = false;
};

UCLASS()
class CARDINAL_API ACinzal : public AActor
{
	GENERATED_BODY()

public:
	ACinzal();
	virtual void Tick(float DeltaSeconds) override;

	/** Nulo: a pessoa não está nesta missão. */
	void Receber(const TSharedPtr<FJsonObject>& Estado);
	/** A cinza que se levanta de um lugar. */
	void Levantar(const FVector& Onde, float Tamanho = 1.f);
	/** O pelo claro da loba velha: uma tinta por cima da do lobo. Refaz-se sozinha depois do clarão de um golpe. */
	static void Clarear(UFigura* F);
	/** Uma forma simples do motor, com a cor do pano. Medidas em cm. */
	static UStaticMeshComponent* Peca(AActor* Dono, USceneComponent* Pai, const TCHAR* Forma, const FLinearColor& Cor, const FVector& Onde, const FRotator& Giro, const FVector& Medida);

	/** Os pontos em volta de uma peça, do tamanho dela. Servem ao contorno de tudo o que se usa com E. */
	static void PontosDaPeca(const UStaticMeshComponent* C, TArray<FVector>& Pontos);

	/** Pontos na cena em volta de uma destas coisas, para o HUD traçar o contorno. `bRoda`: já vêm em ordem, numa volta pelo chão. Nulo se ela ainda não está na cena. */
	const TArray<FVector>* Contorno(const FString& Id, bool& bRoda) const;

	// o que o HUD e as teclas leem
	FString Pode;
	TArray<FRastroDoCinzal> Rastros;
	bool bAvental = false;
	FVector OndeCouro = FVector::ZeroVector;

private:
	struct FSopro
	{
		FVector P = FVector::ZeroVector, V = FVector::ZeroVector;
		float Idade = 10.f, Dura = 1.f, Tamanho = 1.f;
	};
	USceneComponent* Grupo(const FString& Id, const FVector& Onde);
	void Montar(const FString& Id, USceneComponent* G);
	void Medir(const FString& Id, USceneComponent* G);
	void VerDeLonge(const TSharedPtr<FJsonObject>& Longe);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USceneComponent>> Grupos;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Bolas;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PeDaLoba;
	UPROPERTY(Transient) TObjectPtr<UFigura> LobaLonge;
	TArray<FSopro> Sopros;
	TMap<FString, TArray<FVector>> Contornos;
	int32 ProximoSopro = 0;
};
