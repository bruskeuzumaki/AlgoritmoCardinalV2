// Toca um clipe por vez no boneco, misturando a pose antiga com a nova na troca. Sem Blueprint de animação.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "BonecoAnim.generated.h"

class UAnimSequence;

/** Um golpe de espada é desenhado aqui, por cima do que as pernas fazem: dá para golpear correndo. */
enum class EGolpe : uint8 { Nenhum, Descendente, Reves, DeCima, Estocada, Arco };

/** Onde o golpe está agora, no espaço do corpo (cm; frente +Y, lado direito -X). */
struct FPasso
{
	float Giro = 0.f;            // tronco, em graus
	float Inclina = 0.f;         // tronco para a frente, em graus
	float Peso = 0.f;            // 0: o braço é do clipe; 1: é do golpe
	FVector Mao = FVector(-30.0, 20.0, 110.0);
	FVector Lamina = FVector(0.0, 1.0, 0.0);
};

UCLASS(Transient, NotBlueprintable)
class CARDINAL_API UBonecoAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Tocar(UAnimSequence* Novo, bool bRepetir, float Ritmo = 1.f, float Mistura = 0.15f);
	bool Terminou() const;
	UAnimSequence* Clipe() const { return Atual; }
	/** Uma reação por cima do que o corpo já faz (só clipes aditivos). */
	void Somar(UAnimSequence* Reacao);
	/** O esqueleto humano do Unreal: raiz presa no lugar e, com a espada na mão, dedos fechados como os deste clipe. */
	void SerHumano(UAnimSequence* MaoFechada);
	void Golpear(EGolpe Qual);
	/** Para onde a lâmina aponta, visto da mão direita. */
	void SegurarEspada(const FVector& Lamina) { LaminaNaMao = Lamina; }
	void FecharAMao(bool bSim) { bMaoFechada = bSim; }
	void MudarRitmo(float Ritmo) { RitmoAtual = Ritmo; }

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Atual;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Antes;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Reacao_;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Punho;
	float TempoDaReacao = 0.f;
	FPasso Golpe, GolpeDeOnde;
	EGolpe QualGolpe = EGolpe::Nenhum;
	float TempoDoGolpe = 0.f;
	FVector LaminaNaMao = FVector(0.0, 0.0, 1.0);
	bool bHumano = false, bMaoFechada = true;
	float TempoAtual = 0.f, TempoAntes = 0.f, RitmoAtual = 1.f, RitmoAntes = 1.f, Peso = 1.f, DuracaoDaMistura = 0.f;
	bool bRepeteAtual = true, bRepeteAntes = true;

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
};
