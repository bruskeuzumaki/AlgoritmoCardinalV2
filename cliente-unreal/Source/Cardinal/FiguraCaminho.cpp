// O que cada caminho leva no corpo: cajado, arco ou báculo na mão, o capuz no lugar do elmo e a cor do pano.
#include "Figura.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	struct FTraje { const TCHAR* Arma; float Ponta; FLinearColor Pano; FLinearColor Brilho; };
	// na ordem de ENaMao
	const FTraje Trajes[] = {
		{nullptr, 0.f, FLinearColor(0.085f, 0.020f, 0.018f), FLinearColor::White},
		{TEXT("cajado"), 84.5f, FLinearColor(0.070f, 0.018f, 0.030f), FLinearColor(1.f, 0.34f, 0.05f)},
		{TEXT("arco_de_cacador"), 6.f, FLinearColor(0.030f, 0.055f, 0.028f), FLinearColor::White},
		{TEXT("baculo"), 77.f, FLinearColor(0.36f, 0.31f, 0.22f), FLinearColor(1.f, 0.80f, 0.42f)}};

	template <class T>
	T* Pegar(const TCHAR* Pasta, const TCHAR* Nome)
	{
		return LoadObject<T>(nullptr, *FString::Printf(TEXT("/Game/Cena/%s/%s.%s"), Pasta, Nome, Nome), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

void UFigura::Apetrechar()
{
	if (!GetOwner()) return;
	const ENaMao Antes = NaMaoDele;
	NaMaoDele = MinhaGuarda == EGuarda::Mago ? ENaMao::Cajado : MinhaGuarda == EGuarda::Cacador ? ENaMao::Arco : MinhaGuarda == EGuarda::Sacerdotisa ? ENaMao::Baculo : ENaMao::Espada;
	if (Apetrecho) Apetrecho->DestroyComponent();
	if (LuzDoNucleo) LuzDoNucleo->DestroyComponent();
	Apetrecho = nullptr;
	LuzDoNucleo = nullptr;
	Nucleo = nullptr;
	const FTraje& T = Trajes[static_cast<int32>(NaMaoDele)];
	UStaticMesh* M = T.Arma && !Encaixe.IsNone() ? Pegar<UStaticMesh>(TEXT("Modelos"), T.Arma) : nullptr;
	if (!M) NaMaoDele = ENaMao::Espada;                          // ainda não importado: melhor a espada que a mão vazia
	else
	{
		Apetrecho = NewObject<UStaticMeshComponent>(GetOwner());
		Apetrecho->SetStaticMesh(M);
		Apetrecho->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Apetrecho->SetupAttachment(this, Encaixe);
		Apetrecho->RegisterComponent();
		Apetrecho->SetAbsolute(false, false, true);
		Apetrecho->SetWorldScale3D(FVector(bReal ? 1.0 : 0.92));
		PorOApetrecho();
		if (NaMaoDele != ENaMao::Arco)
		{
			if (UMaterialInterface* Base = Pegar<UMaterialInterface>(TEXT("Materiais"), TEXT("M_runa")))
			{
				Nucleo = UMaterialInstanceDynamic::Create(Base, this);
				Nucleo->SetVectorParameterValue(FName("Brilho"), T.Brilho);
				Apetrecho->SetMaterial(3, Nucleo);
			}
			LuzDoNucleo = NewObject<UPointLightComponent>(GetOwner());
			LuzDoNucleo->SetupAttachment(Apetrecho);
			LuzDoNucleo->RegisterComponent();
			LuzDoNucleo->SetCastShadows(false);
			LuzDoNucleo->SetAttenuationRadius(420.f);
			LuzDoNucleo->SetLightColor(T.Brilho);
			LuzDoNucleo->SetRelativeLocation(FVector(0.0, 0.0, static_cast<double>(T.Ponta)));
		}
	}
	// o pano e o que se veste por cima
	const bool bPano = DeLonge();
	for (UStaticMeshComponent* C : PecasDoCorpo)
	{
		if (!C) continue;
		bool bMetal = false;
		for (const TCHAR* Pesada : {TEXT("ar_elmo"), TEXT("ar_ombreira"), TEXT("ar_braco"), TEXT("ar_coxa"), TEXT("ar_couraca"), TEXT("ar_cinto")}) bMetal |= C->ComponentTags.Contains(FName(Pesada));
		if (bMetal) C->SetVisibility(!bPano);
	}
	UMaterialInterface* Pano = Pegar<UMaterialInterface>(TEXT("Materiais"), TEXT("M_pano"));
	if (bReal && bPano && Panos.Num() == 0)
	{
		const struct { const TCHAR* Modelo; const TCHAR* Osso; const TCHAR* De; const TCHAR* Ate; double Comprimento; } DePano[] = {
			{TEXT("capuz"), TEXT("head"), TEXT("head"), nullptr, 1.0}, {TEXT("tunica"), TEXT("spine_04"), TEXT("pelvis"), TEXT("neck_01"), 57.0}, {TEXT("saiote"), TEXT("pelvis"), TEXT("pelvis"), TEXT("neck_01"), 57.0}};
		for (const auto& P : DePano)
		{
			UStaticMesh* Modelo = Pegar<UStaticMesh>(TEXT("Modelos"), P.Modelo);
			const FName Osso(P.Osso);
			if (!Modelo || !DoesSocketExist(Osso)) continue;
			const FVector De = NoCorpo(FName(P.De)).GetLocation(), Vao = P.Ate ? NoCorpo(FName(P.Ate)).GetLocation() - De : FVector(0.0, 0.0, 1.0);
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
			C->SetStaticMesh(Modelo);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetupAttachment(this, Osso);
			C->RegisterComponent();
			const FTransform Ali(FRotationMatrix::MakeFromZY(Vao.GetSafeNormal(), FVector(0.0, 1.0, 0.0)).ToQuat(), De, FVector(1.0, 1.0, P.Ate ? Vao.Size() / P.Comprimento : 1.0));
			C->SetRelativeTransform(Ali.GetRelativeTransform(NoCorpo(Osso)));
			Panos.Add(C);
			PecasDoCorpo.Add(C);
		}
	}
	for (UStaticMeshComponent* C : Panos) if (C) C->SetVisibility(bPano);
	const auto Tingir = [&](UStaticMeshComponent* C, const TCHAR* Parte, int32 SeNao)
	{
		if (!C || !Pano) return;
		const int32 I = C->GetMaterialIndex(FName(Parte));
		UMaterialInstanceDynamic* Cor = UMaterialInstanceDynamic::Create(Pano, this);
		Cor->SetVectorParameterValue(FName("Cor"), T.Pano);
		C->SetMaterial(I == INDEX_NONE ? SeNao : I, Cor);
	};
	if (bPano)
	{
		for (UStaticMeshComponent* C : Panos) Tingir(C, TEXT("pano"), 0);
		Tingir(Capa, TEXT("manto"), 0);
	}
	if (Antes != NaMaoDele)
	{
		const FString Arma = VistaAtual;                         // a lâmina muda de lugar: da mão para a cintura, ou de volta
		VistaAtual = TEXT("?");
		Empunhar(Arma == TEXT("?") ? FString() : Arma);
	}
}

void UFigura::PorOApetrecho()
{
	if (!Apetrecho) return;
	const FName Costas("spine_04");
	if (bEmbainhada && bReal && DoesSocketExist(Costas))
	{
		// atravessado nas costas, por fora da capa
		const FVector Ponta = FVector(-0.46, 0.0, 0.89).GetSafeNormal();
		const FTransform Ali(FRotationMatrix::MakeFromZX(Ponta, FVector(0.0, -1.0, 0.0)).ToQuat(), FVector(3.0, -31.0, 122.0));
		const FTransform Preso = Ali.GetRelativeTransform(NoCorpo(Costas));
		Apetrecho->AttachToComponent(this, FAttachmentTransformRules::KeepWorldTransform, Costas);
		Apetrecho->SetRelativeLocationAndRotation(Preso.GetLocation(), Preso.GetRotation());
		return;
	}
	Apetrecho->AttachToComponent(this, FAttachmentTransformRules::KeepWorldTransform, Encaixe);
	Apetrecho->SetRelativeLocationAndRotation(LugarNaMao, GiroDaLamina);
}

FVector UFigura::PontaDaArma() const
{
	if (Apetrecho) return Apetrecho->GetComponentLocation() + Apetrecho->GetUpVector() * static_cast<double>(Trajes[static_cast<int32>(NaMaoDele)].Ponta);
	return GetOwner() ? GetOwner()->GetActorLocation() + FVector(0.0, 0.0, 45.0) : GetComponentLocation();
}

void UFigura::Arder(float DeltaTime)
{
	if (!Nucleo || !LuzDoNucleo) return;
	const bool bMago = NaMaoDele == ENaMao::Cajado;
	ChamaVista = FMath::FInterpTo(ChamaVista, bMago ? Chama : 0.35f + (bConjurando ? 0.4f : 0.f), DeltaTime, 5.f);
	// fogo não fica quieto: treme mais quanto mais quente
	const float Agora = GetWorld()->GetTimeSeconds(), Treme = 1.f + (0.04f + 0.14f * ChamaVista) * (FMath::Sin(Agora * 13.f) * 0.6f + FMath::Sin(Agora * 31.f) * 0.4f);
	Nucleo->SetScalarParameterValue(FName("Forca"), (bMago ? 0.4f + 26.f * ChamaVista * ChamaVista : 5.f * ChamaVista) * Treme);
	LuzDoNucleo->SetIntensity((bMago ? 4.f + 150.f * ChamaVista * ChamaVista : 26.f * ChamaVista) * Treme);
}
