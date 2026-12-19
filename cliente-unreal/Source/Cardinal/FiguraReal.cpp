// O piloto realista: o corpo humano que vem com o Unreal (copiado por atualizar.bat), vestido com a nossa armadura.
// As peças são medidas pelas juntas do próprio corpo, então servem em qualquer pessoa que use este esqueleto.
#include "Figura.h"
#include "BonecoAnim.h"
#include "Cavaleiro.h"
#include "Animation/AnimSequence.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "ReferenceSkeleton.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	const TCHAR* Gente = TEXT("/Game/Characters/Mannequins/");

	struct FEncaixe
	{
		const TCHAR* Modelo;
		const TCHAR* Osso;          // a que se prende
		const TCHAR* De;            // onde nasce
		const TCHAR* Ate;           // para onde aponta; nulo = para cima
		float Comprimento;          // com que foi modelada, em cm (ENCAIXES, em Fonte/gerar_cena.py)
		bool bDoisLados;
		bool bBraco;
	};
	const FEncaixe Encaixes[] = {
		{TEXT("ar_couraca"), TEXT("spine_04"), TEXT("pelvis"), TEXT("neck_01"), 57.f, false, false},
		{TEXT("ar_cinto"), TEXT("pelvis"), TEXT("pelvis"), TEXT("neck_01"), 57.f, false, false},
		{TEXT("ar_elmo"), TEXT("head"), TEXT("head"), nullptr, 1.f, false, false},
		{TEXT("ar_ombreira"), TEXT("upperarm"), TEXT("upperarm"), TEXT("lowerarm"), 27.8f, true, true},
		{TEXT("ar_braco"), TEXT("upperarm"), TEXT("upperarm"), TEXT("lowerarm"), 27.8f, true, true},
		{TEXT("ar_antebraco"), TEXT("lowerarm"), TEXT("lowerarm"), TEXT("hand"), 27.2f, true, true},
		{TEXT("ar_manopla"), TEXT("hand"), TEXT("hand"), TEXT("middle_01"), 9.5f, true, true},
		{TEXT("ar_coxa"), TEXT("thigh"), TEXT("thigh"), TEXT("calf"), 43.3f, true, false},
		{TEXT("ar_greva"), TEXT("calf"), TEXT("calf"), TEXT("foot"), 42.3f, true, false},
		{TEXT("ar_sapato"), TEXT("foot"), TEXT("foot"), nullptr, 1.f, true, false},
		{TEXT("ar_capa"), TEXT("spine_05"), TEXT("spine_05"), nullptr, 1.f, false, false}};

	template <class T>
	T* Pegar(const FString& Pasta, const FString& Nome)
	{
		return LoadObject<T>(nullptr, *(Pasta + Nome + TEXT(".") + Nome), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

FTransform UFigura::NoCorpo(FName Osso) const
{
	// a pose de descanso, somada osso a osso até a raiz
	const USkeletalMesh* M = GetSkeletalMeshAsset();
	FTransform Soma = FTransform::Identity;
	if (!M) return Soma;
	const FReferenceSkeleton& R = M->GetRefSkeleton();
	for (int32 I = R.FindBoneIndex(Osso); I != INDEX_NONE; I = R.GetParentIndex(I)) Soma = Soma * R.GetRefBonePose()[I];
	return Soma;
}

bool UFigura::VestirReal()
{
	USkeletalMesh* M = Pegar<USkeletalMesh>(FString(Gente) + TEXT("Meshes/"), TEXT("SKM_Manny_Simple"));
	const FString Anims = FString(Gente) + TEXT("Anims/");
	UAnimSequence* Parado = Pegar<UAnimSequence>(Anims + TEXT("Unarmed/"), TEXT("MM_Idle"));
	if (!M || !Parado || !Pegar<UStaticMesh>(TEXT("/Game/Cena/Modelos/"), TEXT("ar_couraca")))
	{
		UE_LOG(LogTemp, Warning, TEXT("Cardinal: faltam arquivos do piloto realista; fica o boneco. Feche o Unreal e abra pelo atualizar.bat."));
		return false;
	}
	SetSkeletalMeshAsset(M);
	SetAnimInstanceClass(UBonecoAnim::StaticClass());
	if (UMaterialInterface* Malha = Pegar<UMaterialInterface>(TEXT("/Game/Cena/Materiais/"), TEXT("M_malha_de_aco")))
		for (int32 i = 0; i < GetNumMaterials(); ++i) SetMaterial(i, Malha);
	bReal = true;
	AlturaDoCorpo = 1.82f;                                      // já vem em tamanho de gente: nada a esticar
	Escala = 1.f;
	SetRelativeScale3D(FVector(1.0));
	SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	SetRelativeLocation(Assento);

	PassoDoClipe = 500.f;
	Clipes.Add(FName("parado"), Parado);
	const struct { const TCHAR* Nome; const TCHAR* Pasta; const TCHAR* Arquivo; } Lista_[] = {
		{TEXT("correndo"), TEXT("Unarmed/Jog/"), TEXT("MF_Unarmed_Jog_Fwd")},
		{TEXT("no_ar"), TEXT("Unarmed/Jump/"), TEXT("MM_Fall_Loop")},
		{TEXT("ferido"), TEXT("Rifle/HitReact/"), TEXT("MM_HitReact_Front_Med_01")},
		{TEXT("caido"), TEXT("Death/"), TEXT("MM_Death_Front_01")}};
	for (const auto& L : Lista_)
		if (UAnimSequence* S = Pegar<UAnimSequence>(Anims + L.Pasta, L.Arquivo)) Clipes.Add(FName(L.Nome), S);
	if (UBonecoAnim* A = Anim()) A->SerHumano(Pegar<UAnimSequence>(Anims + TEXT("Pistol/"), TEXT("MF_Pistol_Idle_ADS")));
	Armadura();
	Empunhadura();
	return true;
}

void UFigura::Armadura()
{
	if (!GetOwner()) return;
	for (const FEncaixe& E : Encaixes)
		for (int32 Lado = 0; Lado < (E.bDoisLados ? 2 : 1); ++Lado)
		{
			const FString Fim = E.bDoisLados ? (Lado == 0 ? TEXT("_l") : TEXT("_r")) : TEXT("");
			const FName Osso(*(FString(E.Osso) + Fim));
			UStaticMesh* M = Pegar<UStaticMesh>(TEXT("/Game/Cena/Modelos/"), E.Modelo);
			if (!M || !DoesSocketExist(Osso)) continue;
			const FVector De = NoCorpo(FName(*(FString(E.De) + Fim))).GetLocation();
			FVector Rumo(0.0, 0.0, 1.0);
			double Estica = 1.0;
			if (E.Ate)
			{
				const FVector Vao = NoCorpo(FName(*(FString(E.Ate) + Fim))).GetLocation() - De;
				Estica = Vao.Size() / E.Comprimento;
				Rumo = Vao.GetSafeNormal();
			}
			// o corpo de descanso olha para +Y, com o braço esquerdo em +X. No braço, a "frente" da peça é o lado de fora
			const FVector Frente = E.bBraco ? FVector(Lado == 0 ? 1.0 : -1.0, 0.0, 1.0) : FVector(0.0, 1.0, 0.0);
			const FTransform Peca_(FRotationMatrix::MakeFromZY(Rumo, Frente).ToQuat(), De, FVector(1.0, 1.0, Estica));
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
			C->SetStaticMesh(M);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetupAttachment(this, Osso);
			C->RegisterComponent();
			const FTransform Preso = Peca_.GetRelativeTransform(NoCorpo(Osso));
			C->SetRelativeTransform(Preso);
			ACavaleiro::Polir(C);
			C->ComponentTags.Add(FName(E.Modelo));
			PecasDoCorpo.Add(C);
			if (FString(E.Modelo) == TEXT("ar_capa"))
			{
				Capa = C;
				CapaParada = Preso;
			}
		}
}

void UFigura::Pisar(float DeltaTime)
{
	const float Agora = GetWorld()->GetTimeSeconds();
	const bool bAnda = Passo > 60.f && !bNoAr && !bCaido;
	const FVector Chao = GetComponentLocation();
	const bool bFerro = !DeLonge();                             // túnica não leva malha por baixo
	for (int32 i = 0; i < 2; ++i)
	{
		const FName Osso(i == 0 ? "foot_l" : "foot_r");
		if (!DoesSocketExist(Osso)) return;
		const float Altura = static_cast<float>(GetSocketTransform(Osso, RTS_Component).GetLocation().Z - NoCorpo(Osso).GetLocation().Z);
		FPe& P = Pes[i];
		P.Topo = FMath::Max(P.Topo, Altura);
		const bool bParou = Altura - P.Antes > -20.f * DeltaTime;
		P.Antes = Altura;
		if (bNoAr || TempoNoAr > 0.f)                            // no ar ninguém pisa, e a chegada tem o som dela
		{
			P.Topo = Altura;
			P.Quando = Agora;
			continue;
		}
		if (P.Topo - Altura < 7.f || !(Altura < 5.f || (bParou && Altura < P.Topo * 0.35f))) continue;
		P.Topo = Altura;
		if (!bAnda || Agora - P.Quando < 0.2f) continue;
		P.Quando = Agora;
		UltimaPisada = (UltimaPisada + FMath::RandRange(1, 3)) % 4;     // nunca a mesma duas vezes seguidas
		const FVector Pe = GetSocketLocation(Osso);
		Ruidos.Add({FName(*FString::Printf(TEXT("pisada_%d"), UltimaPisada + 1)), Pe, i == 0 ? 0.97f : 1.03f, true});
		if (bFerro) Ruidos.Add({FName(*FString::Printf(TEXT("malha_%d"), FMath::RandRange(1, 3))), Pe + FVector(0.0, 0.0, 60.0), 1.f, true});
	}
	if (bNoAr) TempoNoAr += DeltaTime;
	else
	{
		if (TempoNoAr > 0.25f && !bCaido) Ruidos.Add({FName("pouso"), Chao, 1.f, true});
		TempoNoAr = 0.f;
	}
	if (const UBonecoAnim* A = Anim(); A && A->Batidas != BatidasOuvidas)
	{
		BatidasOuvidas = A->Batidas;
		Ruidos.Add({FName("toque"), GetSocketLocation(FName("hand_l")), 1.f, false});
	}
}

void UFigura::Cobrir(UMaterialInterface* Tinta)
{
	SetOverlayMaterial(Tinta);
	for (UStaticMeshComponent* C : PecasDoCorpo) if (C) C->SetOverlayMaterial(Tinta);
}

void UFigura::Empunhadura()
{
	const FName Mao("hand_r");
	if (!DoesSocketExist(Mao)) return;
	// uma mão fechada segura o cabo do mindinho para o indicador, encostado na palma
	const FVector Pulso_ = NoCorpo(Mao).GetLocation(), Meio = NoCorpo(FName("middle_01_r")).GetLocation();
	const FVector Cabo = (NoCorpo(FName("index_01_r")).GetLocation() - NoCorpo(FName("pinky_01_r")).GetLocation()).GetSafeNormal();
	const FVector Dedos = (Meio - Pulso_).GetSafeNormal();
	FVector Palma = (Cabo ^ Dedos).GetSafeNormal();
	if ((Palma | (NoCorpo(FName("thumb_02_r")).GetLocation() - (Pulso_ + Meio) * 0.5)) < 0.0) Palma = -Palma;        // o polegar mostra de que lado é
	const FVector Lamina_ = (Cabo * 0.94 + Dedos * 0.34).GetSafeNormal();
	const FTransform Ali(FRotationMatrix::MakeFromZX(Lamina_, Dedos).ToQuat(), Pulso_ + (Meio - Pulso_) * 0.92 + Palma * 3.4);
	const FTransform Preso = Ali.GetRelativeTransform(NoCorpo(Mao));
	Encaixe = Mao;
	GiroDaLamina = Preso.GetRotation();
	LugarNaMao = Preso.GetLocation();
	TamanhoDaLamina = 1.f;
	if (UBonecoAnim* A = Anim()) A->SegurarEspada(GiroDaLamina.RotateVector(FVector(0.0, 0.0, 1.0)), GiroDaLamina.RotateVector(FVector(1.0, 0.0, 0.0)));
	CaboAbaixo = -21.f;                                         // a guarda fica 8 cm acima do meio do punho
}

void UFigura::PorNaCintura(USceneComponent* Espada_)
{
	const FName Quadril("pelvis");
	if (!Espada_ || !DoesSocketExist(Quadril)) return;
	// Nas costas a lâmina atravessaria a capa. Na cintura ela corre sempre por fora da largura do pano, que vai de 21 cm no quadril a 28 cm na barra.
	const FVector Ponta = FVector(0.13, -0.58, -0.80).GetSafeNormal();      // para baixo, para trás e um pouco para fora
	const FVector Guarda(24.0, 13.0, 99.0);                                 // lado esquerdo, para a mão direita sacar
	const FTransform Ali(FRotationMatrix::MakeFromZX(Ponta, FVector(1.0, 0.0, 0.0) ^ Ponta).ToQuat(), Guarda - Ponta * (CaboAbaixo + 29.0));
	const FTransform Preso = Ali.GetRelativeTransform(NoCorpo(Quadril));
	Espada_->AttachToComponent(this, FAttachmentTransformRules::KeepWorldTransform, Quadril);
	Espada_->SetRelativeLocationAndRotation(Preso.GetLocation(), Preso.GetRotation());
}

void UFigura::Postura(const FString& Caminho)
{
	const EGuarda Antes = MinhaGuarda;
	MinhaGuarda = Caminho == TEXT("aprendiz") ? EGuarda::Aprendiz : Caminho == TEXT("ferreiro") ? EGuarda::Ferreiro : Caminho == TEXT("guardiao") ? EGuarda::Guardiao
		: Caminho == TEXT("mago") ? EGuarda::Mago : Caminho == TEXT("cacador") ? EGuarda::Cacador : Caminho == TEXT("sacerdotisa") ? EGuarda::Sacerdotisa : EGuarda::Guerreiro;
	if (Antes != MinhaGuarda) Apetrechar();
}

float UFigura::AteOContato() const
{
	const UBonecoAnim* A = Anim();
	return bReal && A ? A->AteOContato() : 0.f;
}

void UFigura::Rastrear()
{
	const float Agora = GetWorld()->GetTimeSeconds();
	constexpr float Dura = 0.13f;
	const int32 Tinha = Tracos.Num();
	Tracos.RemoveAll([Agora](const FTraco& T) { return Agora - T.Quando > 0.13f; });
	const UBonecoAnim* A = Anim();
	if (A && Eixo && !bEmbainhada && !DeLonge() && A->Cortando())
	{
		const double Comeca = CaboAbaixo + 29.0, Ate = Comeca + (Lamina.Receita == TEXT("faca") ? 40.0 : 78.0);
		const FVector Onde = Eixo->GetComponentLocation(), Sobe = Eixo->GetUpVector();
		Tracos.Add({Onde + Sobe * (Comeca + (Ate - Comeca) * 0.35), Onde + Sobe * Ate, Agora});
	}
	if (Tracos.Num() < 3)
	{
		if (Rastro && Tinha > 0) Rastro->ClearAllMeshSections();
		return;
	}
	if (!Rastro)
	{
		UMaterialInterface* Luz = Pegar<UMaterialInterface>(TEXT("/Game/Cena/Materiais/"), TEXT("M_clarao"));
		if (!Luz) return;
		Rastro = NewObject<UProceduralMeshComponent>(GetOwner());
		Rastro->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rastro->SetCastShadow(false);
		Rastro->SetAbsolute(true, true, true);
		Rastro->SetupAttachment(GetOwner()->GetRootComponent());
		Rastro->RegisterComponent();
		Rastro->SetWorldLocationAndRotation(FVector::ZeroVector, FQuat::Identity);
		UMaterialInstanceDynamic* Cor = UMaterialInstanceDynamic::Create(Luz, this);
		Cor->SetScalarParameterValue(FName("Forca"), 0.07f);       // um sopro de luz, não um letreiro
		Rastro->SetMaterial(0, Cor);
	}
	if (UMaterialInstanceDynamic* Cor = Cast<UMaterialInstanceDynamic>(Rastro->GetMaterial(0))) Cor->SetVectorParameterValue(FName("Cor"), Lamina.Raridade > 0 ? Lamina.Brilho : FLinearColor(0.80f, 0.86f, 1.f));
	// uma curva pelos pontos medidos: com poucos quadros o arco continua redondo. A cauda afina até sumir.
	TArray<FVector> Pontos;
	TArray<int32> Faces;
	const auto Curva = [](const FVector& P0, const FVector& P1, const FVector& P2, const FVector& P3, double K)
	{
		return (P1 * 2.0 + (P2 - P0) * K + (P0 * 2.0 - P1 * 5.0 + P2 * 4.0 - P3) * (K * K) + (P1 * 3.0 - P0 - P2 * 3.0 + P3) * (K * K * K)) * 0.5;
	};
	const int32 N = Tracos.Num();
	for (int32 i = 0; i + 1 < N; ++i)
		for (int32 j = 0; j < (i + 2 == N ? 5 : 4); ++j)
		{
			const double K = j / 4.0;
			const FTraco& T0 = Tracos[FMath::Max(0, i - 1)];
			const FTraco& T1 = Tracos[i];
			const FTraco& T2 = Tracos[i + 1];
			const FTraco& T3 = Tracos[FMath::Min(N - 1, i + 2)];
			const FVector Dentro = Curva(T0.Base, T1.Base, T2.Base, T3.Base, K), Fora = Curva(T0.Ponta, T1.Ponta, T2.Ponta, T3.Ponta, K);
			const double Idade = (Agora - (T1.Quando + (T2.Quando - T1.Quando) * static_cast<float>(K))) / Dura;
			Pontos.Add(Fora + (Dentro - Fora) * FMath::Clamp(1.0 - Idade, 0.0, 1.0));
			Pontos.Add(Fora);
		}
	for (int32 i = 0; i + 3 < Pontos.Num(); i += 2)
		for (const int32 V : {i, i + 1, i + 2, i + 1, i + 3, i + 2, i, i + 2, i + 1, i + 1, i + 2, i + 3}) Faces.Add(V);      // dos dois lados
	Rastro->CreateMeshSection_LinearColor(0, Pontos, Faces, TArray<FVector>(), TArray<FVector2D>(), TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
}

void UFigura::Balancar(float DeltaTime)
{
	if (!Capa) return;
	// a capa é uma peça só: pende parada, abre com a corrida e ondula. Pano de verdade vem depois do piloto
	Oscila += DeltaTime * (1.6f + 0.011f * Passo);
	const float Abre = bCaido ? 0.f : FMath::Clamp(Passo / 700.f, 0.f, 1.3f) * 30.f + (bNoAr ? 24.f : 0.f);
	BalancoDaCapa = FMath::FInterpTo(BalancoDaCapa, Abre, DeltaTime, 3.5f);
	const float Onda = FMath::Sin(Oscila) * (1.2f + 0.10f * BalancoDaCapa), Torce = FMath::Sin(Oscila * 0.63f) * (0.8f + 0.07f * BalancoDaCapa);
	// gira pela gola, no eixo que vai de ombro a ombro da peça
	const FQuat Giro = FQuat(FVector(1.0, 0.0, 0.0), FMath::DegreesToRadians(-static_cast<double>(BalancoDaCapa + Onda))) * FQuat(FVector(0.0, 0.0, 1.0), FMath::DegreesToRadians(static_cast<double>(Torce)));
	Capa->SetRelativeTransform(FTransform(Giro) * CapaParada);
}
