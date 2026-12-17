#include "BonecoAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"

namespace
{
	// A cópia que a thread de animação lê: nada aqui toca no UBonecoAnim durante a avaliação.
	struct FBonecoProxy : public FAnimInstanceProxy
	{
		const UAnimSequence* Atual = nullptr;
		const UAnimSequence* Antes = nullptr;
		float TempoAtual = 0.f, TempoAntes = 0.f, Peso = 1.f;
		bool bRepeteAtual = true, bRepeteAntes = true;
		const UAnimSequence* Reacao = nullptr;
		const UAnimSequence* Punho = nullptr;
		float TempoDaReacao = 0.f;
		bool bHumano = false, bMaoFechada = false;
		// os dedos da mão da espada, lidos uma vez e guardados até o corpo mudar de detalhe
		TArray<TPair<FCompactPoseBoneIndex, FQuat>> Dedos;
		int32 DedosDe = -1;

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
			Reacao = B->Reacao_;
			Punho = B->Punho;
			TempoDaReacao = B->TempoDaReacao;
			bHumano = B->bHumano;
			bMaoFechada = B->bMaoFechada;
		}

		static void Pose(const UAnimSequence* Clipe, float Tempo, bool bRepete, FPoseContext& Saida)
		{
			FAnimationPoseData Dados(Saida);
			Clipe->GetAnimationPose(Dados, FAnimExtractContext(static_cast<double>(Tempo), true, {}, bRepete));
		}

		void LerOsDedos(const FPoseContext& Como)
		{
			const FBoneContainer& Ossos = Como.Pose.GetBoneContainer();
			DedosDe = Ossos.GetSerialNumber();
			Dedos.Reset();
			FPoseContext Mao(Como);
			Pose(Punho, 0.f, true, Mao);
			const auto Achar = [&Ossos](const FString& Nome)
			{
				const int32 I = Ossos.GetPoseBoneIndexForBoneName(FName(*Nome));
				return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Ossos.MakeCompactPoseIndex(FMeshPoseBoneIndex(I));
			};
			for (const TCHAR* Dedo : {TEXT("thumb"), TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky")})
				for (int32 k = 1; k <= 3; ++k)
				{
					// no clipe o indicador está no gatilho: aqui ele fecha como o dedo médio
					const FString Nome = FString::Printf(TEXT("%s_0%d_r"), Dedo, k);
					const FString Igual = FString(Dedo) == TEXT("index") ? FString::Printf(TEXT("middle_0%d_r"), k) : Nome;
					const FCompactPoseBoneIndex Para = Achar(Nome), De = Achar(Igual);
					if (Para.GetInt() != INDEX_NONE && De.GetInt() != INDEX_NONE) Dedos.Emplace(Para, Mao.Pose[De].GetRotation());
				}
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			const bool bFeito = Misturar(Output);
			if (!bHumano) return bFeito;
			// quem leva o corpo pelo mundo é o servidor: o clipe não arrasta a raiz
			const FCompactPoseBoneIndex Raiz(0);
			Output.Pose[Raiz] = Output.Pose.GetBoneContainer().GetRefPoseTransform(Raiz);
			if (bMaoFechada && Punho)
			{
				if (DedosDe != Output.Pose.GetBoneContainer().GetSerialNumber()) LerOsDedos(Output);
				for (const TPair<FCompactPoseBoneIndex, FQuat>& D : Dedos) Output.Pose[D.Key].SetRotation(D.Value);
			}
			if (Reacao)
			{
				FPoseContext Mais(Output, true);
				Pose(Reacao, TempoDaReacao, false, Mais);
				FAnimationPoseData DadosSaida(Output);
				const FAnimationPoseData DadosMais(Mais);
				FAnimationRuntime::AccumulateLocalSpaceAdditivePose(DadosSaida, DadosMais, 1.f);
				Output.Pose.NormalizeRotations();
			}
			return true;
		}

		bool Misturar(FPoseContext& Output)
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

void UBonecoAnim::Somar(UAnimSequence* Reacao)
{
	if (!Reacao || !Reacao->IsValidAdditive()) return;       // um clipe comum somado deixaria o corpo do avesso
	Reacao_ = Reacao;
	TempoDaReacao = 0.f;
}

void UBonecoAnim::SerHumano(UAnimSequence* MaoFechada)
{
	bHumano = true;
	Punho = MaoFechada;
}

void UBonecoAnim::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	if (Reacao_)
	{
		TempoDaReacao += DeltaSeconds;
		if (TempoDaReacao >= Reacao_->GetPlayLength()) Reacao_ = nullptr;
	}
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
