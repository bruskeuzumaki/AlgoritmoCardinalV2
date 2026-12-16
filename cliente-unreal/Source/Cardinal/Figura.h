// O corpo de alguém do mundo: o cavaleiro (você e os outros jogadores) ou o lobo. Escolhe o clipe certo para o que acontece.
#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "Figura.generated.h"

class UAnimSequence;
class UBonecoAnim;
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

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	bool Vestir(const TCHAR* Malha, const TCHAR* Material, float AlturaEmMetros, float Giro);
	void Guardar(FName Nome, const TCHAR* Caminho);
	UAnimSequence* Clipe(FName Nome) const;
	void Acao(FName Nome, float DuracaoMaxima);
	UBonecoAnim* Anim() const;
	void Gestos();
	void Espada();

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clipes;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> NaMao;
	float Passo = 0.f, AcaoAte = 0.f, Escala = 1.f, AlturaDoCorpo = 1.f, PassoDoClipe = 450.f;
	bool bCaido = false, bConjurando = false, bNoAr = false;
};
