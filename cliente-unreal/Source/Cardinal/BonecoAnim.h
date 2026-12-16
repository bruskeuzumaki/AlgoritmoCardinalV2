// Toca um clipe por vez no boneco, misturando a pose antiga com a nova na troca. Sem Blueprint de animação.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "BonecoAnim.generated.h"

class UAnimSequence;

UCLASS(Transient, NotBlueprintable)
class CARDINAL_API UBonecoAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Tocar(UAnimSequence* Novo, bool bRepetir, float Ritmo = 1.f, float Mistura = 0.15f);
	bool Terminou() const;
	UAnimSequence* Clipe() const { return Atual; }
	void MudarRitmo(float Ritmo) { RitmoAtual = Ritmo; }

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Atual;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Antes;
	float TempoAtual = 0.f, TempoAntes = 0.f, RitmoAtual = 1.f, RitmoAntes = 1.f, Peso = 1.f, DuracaoDaMistura = 0.f;
	bool bRepeteAtual = true, bRepeteAntes = true;

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
};
