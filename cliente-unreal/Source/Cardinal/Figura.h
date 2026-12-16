// O corpo de alguém do mundo: o cavaleiro (você e os outros jogadores) ou o lobo. Escolhe o clipe certo para o que acontece.
#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "Lamina.h"
#include "Figura.generated.h"

class UAnimSequence;
class UBonecoAnim;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API UFigura : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	UFigura();

	bool VestirCavaleiro(float AlturaEmMetros);
	bool VestirMestra(float AlturaEmMetros);
	bool VestirLobo(float AlturaEmMetros);

	/** Quanto o corpo andou, em cm/s: decide entre parado e correndo. */
	void Andando(float Velocidade) { Passo = Velocidade; }
	void Golpe(const FString& Habilidade);
	void Ferido();
	void Caido(bool bSim) { bCaido = bSim; }
	void Conjurar(bool bSim) { bConjurando = bSim; }
	void NoAr(bool bSim) { bNoAr = bSim; }

	/** A lâmina na mão, pela vista que o servidor manda. Vazio: a espada comum. */
	void Empunhar(const FString& Vista);
	/** Guardada nas costas ou na mão. */
	void Embainhar(bool bSim);
	bool Embainhada() const { return bEmbainhada; }
	/** A Batida: por um instante, a lâmina responde. */
	void Pulsar() { Pulso = 1.f; }
	/** Um ponto qualquer da lâmina que brilha; falso se ela não solta centelhas. */
	bool Centelha(FVector& Onde, FString& Encanto) const;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	bool Vestir(const TCHAR* Malha, const TCHAR* Material, float AlturaEmMetros, float Giro);
	void Guardar(FName Nome, const TCHAR* Caminho);
	UAnimSequence* Clipe(FName Nome) const;
	void Acao(FName Nome, float DuracaoMaxima);
	UBonecoAnim* Anim() const;
	void Gestos();
	void Espada();
	UStaticMeshComponent* Peca(const FString& Modelo, const FVector& Onde, float Comprimento);
	UMaterialInstanceDynamic* Tinta(UStaticMeshComponent* C, int32 Parte, const TCHAR* Material);

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clipes;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> NaMao;
	/** A lâmina forjada: o eixo na mão, as peças e as tintas que mudam com o pulso. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Eixo;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pecas;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> TintaDaLamina;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> TintasDasPalavras;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Halo;
	FLamina Lamina;
	FString VistaAtual;
	FName Encaixe;
	FQuat GiroDaLamina = FQuat::Identity;
	void PorNasCostas(USceneComponent* Espada_, double ParaCima);
	bool bEmbainhada = false;
	bool bPackParaCima = true;
	float TamanhoDaLamina = 1.f, CaboAbaixo = -28.f, Pulso = 0.f;
	float Passo = 0.f, AcaoAte = 0.f, Escala = 1.f, AlturaDoCorpo = 1.f, PassoDoClipe = 450.f;
	bool bCaido = false, bConjurando = false, bNoAr = false;
};
