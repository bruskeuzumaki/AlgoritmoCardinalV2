#include "BonecoAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"

namespace
{
	struct FChave { float T, Giro, Inclina; FVector Mao, Lamina; };
	struct FGolpe { FChave Chaves[3]; float Fim; };
	// armar, acertar, seguir o movimento; depois o braço volta ao clipe. O dano chega junto com o pedido, então armar é curto.
	const FGolpe Golpes[] = {
		{{{0.1f, 32.0f, -4.0f, {-38.0, -6.0, 170.0}, {0.15, -0.55, 0.83}},
		  {0.21f, -14.0f, 10.0f, {-6.0, 50.0, 124.0}, {0.35, 0.9, -0.1}},
		  {0.32f, -34.0f, 14.0f, {20.0, 26.0, 98.0}, {0.8, 0.35, -0.48}}}, 0.58f} /* Descendente */,
		{{{0.1f, -34.0f, 2.0f, {20.0, 24.0, 138.0}, {0.8, -0.35, 0.48}},
		  {0.21f, 6.0f, 8.0f, {-14.0, 48.0, 126.0}, {-0.1, 0.99, 0.05}},
		  {0.32f, 32.0f, 6.0f, {-56.0, 18.0, 120.0}, {-0.92, 0.15, 0.05}}}, 0.58f} /* Reves */,
		{{{0.14f, 12.0f, -12.0f, {-20.0, 2.0, 188.0}, {0.05, -0.75, 0.66}},
		  {0.25f, -6.0f, 16.0f, {-10.0, 50.0, 122.0}, {0.05, 0.93, 0.35}},
		  {0.36f, -10.0f, 24.0f, {-4.0, 38.0, 92.0}, {0.08, 0.8, -0.6}}}, 0.7f} /* DeCima */,
		{{{0.09f, 38.0f, 4.0f, {-34.0, -14.0, 122.0}, {0.15, 0.98, 0.1}},
		  {0.2f, -30.0f, 18.0f, {-10.0, 66.0, 134.0}, {0.05, 1.0, 0.0}},
		  {0.32f, -26.0f, 16.0f, {-11.0, 62.0, 132.0}, {0.05, 1.0, 0.02}}}, 0.6f} /* Estocada */,
		{{{0.16f, 46.0f, -4.0f, {-52.0, -16.0, 142.0}, {-0.6, -0.75, 0.3}},
		  {0.26f, 4.0f, 8.0f, {-22.0, 48.0, 128.0}, {-0.35, 0.93, 0.05}},
		  {0.4f, -46.0f, 10.0f, {28.0, 28.0, 120.0}, {0.97, 0.1, -0.05}}}, 0.78f} /* Arco */};

	float Suave(float X)
	{
		X = FMath::Clamp(X, 0.f, 1.f);
		return X * X * (3.f - 2.f * X);
	}

	FPasso Entre(const FPasso& A, const FPasso& B, float K)
	{
		FPasso P;
		P.Giro = FMath::Lerp(A.Giro, B.Giro, K);
		P.Inclina = FMath::Lerp(A.Inclina, B.Inclina, K);
		P.Peso = FMath::Lerp(A.Peso, B.Peso, K);
		P.Mao = A.Mao + (B.Mao - A.Mao) * static_cast<double>(K);
		P.Lamina = A.Lamina + (B.Lamina - A.Lamina) * static_cast<double>(K);
		return P;
	}

	FPasso DaChave(const FChave& C)
	{
		FPasso P;
		P.Giro = C.Giro;
		P.Inclina = C.Inclina;
		P.Peso = 1.f;
		P.Mao = C.Mao;
		P.Lamina = C.Lamina;
		return P;
	}

	/** O menor giro que leva uma direção à outra, até um limite em graus. */
	FQuat Arco(const FVector& De, const FVector& Para, double Maximo)
	{
		const FVector A = De.GetSafeNormal(), B = Para.GetSafeNormal(), Eixo = A ^ B;
		const double Seno = Eixo.Size();
		if (Seno < 1e-5) return FQuat::Identity;
		return FQuat(Eixo / Seno, FMath::Min(FMath::Atan2(Seno, A | B), FMath::DegreesToRadians(Maximo)));
	}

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
		FPasso Golpe;
		FVector LaminaNaMao = FVector(0.0, 0.0, 1.0);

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
			Golpe = B->Golpe;
			LaminaNaMao = B->LaminaNaMao;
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

		static FCompactPoseBoneIndex Osso(const FPoseContext& P, const TCHAR* Nome)
		{
			const FBoneContainer& Ossos = P.Pose.GetBoneContainer();
			const int32 I = Ossos.GetPoseBoneIndexForBoneName(FName(Nome));
			return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Ossos.MakeCompactPoseIndex(FMeshPoseBoneIndex(I));
		}

		static FTransform NoCorpo(const FPoseContext& P, FCompactPoseBoneIndex I)
		{
			FTransform Soma = FTransform::Identity;
			for (; I.GetInt() != INDEX_NONE; I = P.Pose.GetBoneContainer().GetParentBoneIndex(I)) Soma = Soma * P.Pose[I];
			return Soma;
		}

		/** Gira um osso (e tudo o que vem depois dele) com um giro dito no espaço do corpo. */
		static void Girar(FPoseContext& P, FCompactPoseBoneIndex I, const FQuat& Giro)
		{
			const FQuat Pai = NoCorpo(P, P.Pose.GetBoneContainer().GetParentBoneIndex(I)).GetRotation();
			FQuat Novo = Pai.Inverse() * Giro * Pai * P.Pose[I].GetRotation();
			Novo.Normalize();
			P.Pose[I].SetRotation(Novo);
		}

		void Golpear(FPoseContext& P) const
		{
			const FCompactPoseBoneIndex Braco = Osso(P, TEXT("upperarm_r")), Ante = Osso(P, TEXT("lowerarm_r")), Mao = Osso(P, TEXT("hand_r"));
			if (Braco.GetInt() == INDEX_NONE || Ante.GetInt() == INDEX_NONE || Mao.GetInt() == INDEX_NONE) return;
			const double W = Golpe.Peso, Giro = FMath::DegreesToRadians(static_cast<double>(Golpe.Giro)) * W, Inclina = FMath::DegreesToRadians(static_cast<double>(Golpe.Inclina)) * W;
			const FVector Alto(0.0, 0.0, 1.0), Lado(1.0, 0.0, 0.0);
			// três vértebras dividem o giro, e o pescoço desfaz boa parte: a pessoa continua olhando para quem golpeia
			for (const TCHAR* Vertebra : {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03")})
				if (const FCompactPoseBoneIndex V = Osso(P, Vertebra); V.GetInt() != INDEX_NONE) Girar(P, V, FQuat(Alto, Giro / 3.0) * FQuat(Lado, -Inclina / 3.0));
			if (const FCompactPoseBoneIndex V = Osso(P, TEXT("neck_01")); V.GetInt() != INDEX_NONE) Girar(P, V, FQuat(Alto, -Giro * 0.75) * FQuat(Lado, Inclina * 0.6));

			const FVector S = NoCorpo(P, Braco).GetLocation(), E = NoCorpo(P, Ante).GetLocation(), H = NoCorpo(P, Mao).GetLocation();
			const double A = (E - S).Size(), B = (H - E).Size();
			const FVector Vai = H + (Golpe.Mao - H) * W - S;
			const double L = FMath::Clamp(Vai.Size(), 18.0, (A + B) * 0.985);
			const FVector D = Vai.GetSafeNormal();
			// o cotovelo aponta para baixo e para fora, e a lei dos cossenos diz o quanto dobra
			FVector Polo = (E - (S + H) * 0.5).GetSafeNormal() * (1.0 - W) + FVector(-0.62, -0.45, -0.64) * W;
			Polo = (Polo - D * (Polo | D)).GetSafeNormal();
			const double X = (A * A - B * B + L * L) / (2.0 * L), Y = FMath::Sqrt(FMath::Max(0.0, A * A - X * X));
			const FVector Cotovelo = S + D * X + Polo * Y, Pulso = S + D * L;
			Girar(P, Braco, Arco(E - S, Cotovelo - S, 180.0));
			Girar(P, Ante, Arco(NoCorpo(P, Mao).GetLocation() - NoCorpo(P, Ante).GetLocation(), Pulso - Cotovelo, 180.0));
			const FVector Agora = NoCorpo(P, Mao).GetRotation().RotateVector(LaminaNaMao);
			Girar(P, Mao, Arco(Agora, Agora * (1.0 - W) + Golpe.Lamina.GetSafeNormal() * W, 95.0));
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
			if (Golpe.Peso > 0.001f) Golpear(Output);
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

void UBonecoAnim::Golpear(EGolpe Qual)
{
	GolpeDeOnde = Golpe;                                        // emendar um golpe no outro parte de onde o braço está
	QualGolpe = Qual;
	TempoDoGolpe = 0.f;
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
	if (QualGolpe != EGolpe::Nenhum)
	{
		TempoDoGolpe += DeltaSeconds;
		const float T = TempoDoGolpe;
		const FGolpe& G = Golpes[static_cast<int32>(QualGolpe) - 1];
		const FPasso Arma = DaChave(G.Chaves[0]), Acerta = DaChave(G.Chaves[1]), Segue = DaChave(G.Chaves[2]);
		if (T < G.Chaves[0].T)
		{
			FPasso De = GolpeDeOnde;
			if (De.Peso < 0.01f)                                    // vinha do clipe: só o peso cresce
			{
				De = Arma;
				De.Peso = 0.f;
			}
			Golpe = Entre(De, Arma, Suave(T / G.Chaves[0].T));
		}
		else if (T < G.Chaves[1].T)
		{
			const float K = (T - G.Chaves[0].T) / (G.Chaves[1].T - G.Chaves[0].T);
			Golpe = Entre(Arma, Acerta, K * K);                     // acelera até o acerto
		}
		else if (T < G.Chaves[2].T)
		{
			const float K = 1.f - (T - G.Chaves[1].T) / (G.Chaves[2].T - G.Chaves[1].T);
			Golpe = Entre(Acerta, Segue, 1.f - K * K);              // e perde força depois dele
		}
		else
		{
			Golpe = Segue;
			Golpe.Peso = 1.f - Suave((T - G.Chaves[2].T) / (G.Fim - G.Chaves[2].T));
			if (T >= G.Fim)
			{
				QualGolpe = EGolpe::Nenhum;
				Golpe = FPasso();
			}
		}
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
