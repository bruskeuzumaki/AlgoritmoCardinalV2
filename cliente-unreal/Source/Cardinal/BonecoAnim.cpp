#include "BonecoAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"

namespace
{
	// A cópia que a thread de animação lê: nada aqui toca no UBonecoAnim durante a avaliação.
	struct FBonecoProxy : public FAnimInstanceProxy
	{
		const UAnimSequence* Atual = nullptr;
		const UAnimSequence* Antes = nullptr;
		float TempoAtual = 0.f, TempoAntes = 0.f, Peso = 1.f;
		bool bRepeteAtual = true, bRepeteAntes = true;

		explicit FBonecoProxy(UAnimInstance* Instancia) : FAnimInstanceProxy(Instancia) {}

		virtual void PreUpdate(UAnimInstance* Instancia, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(Instancia, DeltaSeconds);
			const UBonecoAnim* B = CastChecked<UBonecoAnim>(Instancia);
			Atual = B->Atual;
			Antes = B->Antes;
			TempoAtual = B->TempoAtual;
			TempoAntes = B->TempoAntes;
			Peso = B->Peso;
			bRepeteAtual = B->bRepeteAtual;
			bRepeteAntes = B->bRepeteAntes;
		}

		static void Pose(const UAnimSequence* Clipe, float Tempo, bool bRepete, FPoseContext& Saida)
		{
			FAnimationPoseData Dados(Saida);
			Clipe->GetAnimationPose(Dados, FAnimExtractContext(static_cast<double>(Tempo), false, {}, bRepete));
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			if (!Atual)
			{
				Output.ResetToRefPose();
				return true;
			}
			if (!Antes || Peso >= 1.f)
			{
				Pose(Atual, TempoAtual, bRepeteAtual, Output);
				return true;
			}
			FPoseContext A(Output), B(Output);
			Pose(Antes, TempoAntes, bRepeteAntes, A);
			Pose(Atual, TempoAtual, bRepeteAtual, B);
			const FAnimationPoseData DadosA(A), DadosB(B);
			FAnimationPoseData DadosSaida(Output);
			FAnimationRuntime::BlendTwoPosesTogether(DadosA, DadosB, 1.f - Peso, DadosSaida);
			return true;
		}
	};

	float Avancar(const UAnimSequence* Clipe, float Tempo, float Delta, bool bRepete)
	{
		const float Duracao = Clipe ? Clipe->GetPlayLength() : 0.f;
		if (Duracao <= 0.f) return 0.f;
		Tempo += Delta;
		return bRepete ? FMath::Fmod(Tempo, Duracao) : FMath::Min(Tempo, Duracao);
	}
}

void UBonecoAnim::Tocar(UAnimSequence* Novo, bool bRepetir, float Ritmo, float Mistura)
{
	if (!Novo) return;
	if (Novo == Atual && bRepetir && bRepeteAtual)
	{
		RitmoAtual = Ritmo;
		return;
	}
	Antes = Atual;
	TempoAntes = TempoAtual;
	RitmoAntes = RitmoAtual;
	bRepeteAntes = bRepeteAtual;
	Atual = Novo;
	TempoAtual = 0.f;
	RitmoAtual = Ritmo;
	bRepeteAtual = bRepetir;
	DuracaoDaMistura = Mistura;
	Peso = (Antes && Mistura > 0.f) ? 0.f : 1.f;
}

bool UBonecoAnim::Terminou() const
{
	return !Atual || (!bRepeteAtual && TempoAtual >= Atual->GetPlayLength() - 0.02f);
}

void UBonecoAnim::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	TempoAtual = Avancar(Atual, TempoAtual, DeltaSeconds * RitmoAtual, bRepeteAtual);
	if (Peso < 1.f)
	{
		TempoAntes = Avancar(Antes, TempoAntes, DeltaSeconds * RitmoAntes, bRepeteAntes);
		Peso = DuracaoDaMistura > 0.f ? FMath::Min(1.f, Peso + DeltaSeconds / DuracaoDaMistura) : 1.f;
	}
}

FAnimInstanceProxy* UBonecoAnim::CreateAnimInstanceProxy()
{
	return new FBonecoProxy(this);
}

void UBonecoAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete static_cast<FBonecoProxy*>(InProxy);
}
