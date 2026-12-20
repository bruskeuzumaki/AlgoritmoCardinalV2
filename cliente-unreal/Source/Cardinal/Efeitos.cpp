#include "Efeitos.h"
#include "Figura.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/MeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	constexpr int32 PorNuvem = 180;
	constexpr float DuracaoDoClarao = 0.16f;

	struct FReceita { const TCHAR* Nome; float Volume; };
	const FReceita Receitas[] = {
		{TEXT("golpe"), 0.75f}, {TEXT("forte"), 1.f}, {TEXT("ferido"), 0.95f}, {TEXT("corte"), 0.35f}, {TEXT("abate"), 0.6f}, {TEXT("aviso"), 0.55f},
		{TEXT("interrompido"), 0.9f}, {TEXT("erro"), 0.3f}, {TEXT("bigorna"), 0.9f}, {TEXT("chiado"), 0.75f}, {TEXT("fole"), 0.5f}, {TEXT("lixa"), 0.4f}, {TEXT("batida"), 1.f}, {TEXT("gongo"), 0.9f}, {TEXT("desaba"), 0.95f}, {TEXT("pagina"), 0.5f}, {TEXT("alvo"), 0.3f}, {TEXT("passo_1"), 0.2f}, {TEXT("passo_2"), 0.2f}, {TEXT("passo_3"), 0.2f},
		{TEXT("dardo"), 0.6f}, {TEXT("corda"), 0.55f}, {TEXT("sininho"), 0.5f}, {TEXT("canto"), 0.55f}, {TEXT("explosao"), 0.95f}, {TEXT("grito"), 0.95f},
		{TEXT("pisada_1"), 0.26f}, {TEXT("pisada_2"), 0.26f}, {TEXT("pisada_3"), 0.26f}, {TEXT("pisada_4"), 0.26f}, {TEXT("malha_1"), 0.09f}, {TEXT("malha_2"), 0.09f}, {TEXT("malha_3"), 0.09f},
		{TEXT("pouso"), 0.4f}, {TEXT("zunido"), 0.4f}, {TEXT("zunido_grave"), 0.5f}, {TEXT("firmar"), 0.6f}, {TEXT("toque"), 0.4f},
		{TEXT("picareta"), 0.85f}, {TEXT("pedaco"), 0.6f}, {TEXT("pilao"), 0.5f}, {TEXT("frasco"), 0.55f}, {TEXT("borbulha"), 0.5f}};

	float VolumeDe(FName Nome)
	{
		for (const FReceita& R : Receitas) if (Nome == FName(R.Nome)) return R.Volume;
		return 1.f;
	}
}

AEfeitos::AEfeitos()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AEfeitos::BeginPlay()
{
	Super::BeginPlay();
	int32 Faltam = 0;
	for (const FReceita& R : Receitas)
	{
		const FString Caminho = FString::Printf(TEXT("/Game/Cena/Sons/%s.%s"), R.Nome, R.Nome);
		if (USoundBase* Achado = LoadObject<USoundBase>(nullptr, *Caminho, nullptr, LOAD_NoWarn | LOAD_Quiet)) Sons.Add(FName(R.Nome), Achado);
		else ++Faltam;
	}
	if (Faltam > 0) UE_LOG(LogTemp, Warning, TEXT("Cardinal: faltam %d sons. Feche e abra o projeto, ou use o menu Cardinal > Montar mundo."), Faltam);

	Distancia = NewObject<USoundAttenuation>(this);
	Distancia->Attenuation.bAttenuate = true;
	Distancia->Attenuation.bSpatialize = true;
	Distancia->Attenuation.AttenuationShapeExtents = FVector(900.0, 0.0, 0.0);
	Distancia->Attenuation.FalloffDistance = 3600.f;

	TintaDoClarao = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_clarao.M_clarao"), nullptr, LOAD_NoWarn | LOAD_Quiet);

	UStaticMesh* Cubo = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	const TCHAR* Tintas[] = {TEXT("/Game/Cena/Materiais/M_faisca_ouro.M_faisca_ouro"), TEXT("/Game/Cena/Materiais/M_faisca_fogo.M_faisca_fogo"), TEXT("/Game/Cena/Materiais/M_faisca_azul.M_faisca_azul")};
	USceneComponent* Raiz = NewObject<USceneComponent>(this);
	SetRootComponent(Raiz);
	Raiz->RegisterComponent();
	for (const TCHAR* Caminho : Tintas)
	{
		UInstancedStaticMeshComponent* D = NewObject<UInstancedStaticMeshComponent>(this);
		D->SetMobility(EComponentMobility::Movable);
		D->SetStaticMesh(Cubo);
		D->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		D->SetCastShadow(false);
		UMaterialInterface* Tinta = LoadObject<UMaterialInterface>(nullptr, Caminho, nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (Tinta) D->SetMaterial(0, Tinta);
		D->SetupAttachment(Raiz);
		D->RegisterComponent();
		D->SetVisibility(false);
		TArray<FTransform> Vazias;
		Vazias.Init(FTransform(FRotator::ZeroRotator, FVector::ZeroVector, FVector::ZeroVector), PorNuvem);
		D->AddInstances(Vazias, false, true);
		Desenhos.Add(D);
		FNuvem& N = Nuvens.AddDefaulted_GetRef();
		// sem a tinta as faíscas seriam cubos cinza: melhor não ter
		if (Tinta) N.Faiscas.SetNum(PorNuvem);
	}
}

USoundBase* AEfeitos::Achar(FName Nome) const
{
	const TObjectPtr<USoundBase>* Achado = Sons.Find(Nome);
	return Achado ? Achado->Get() : nullptr;
}

void AEfeitos::Som(FName Nome, const FVector& Onde, float Altura)
{
	if (USoundBase* Qual = Achar(Nome))
		UGameplayStatics::PlaySoundAtLocation(this, Qual, Onde, FRotator::ZeroRotator, Volume * VolumeDe(Nome), Altura * FMath::FRandRange(0.94f, 1.06f), 0.f, Distancia);
}

void AEfeitos::SomDaTela(FName Nome, float Altura)
{
	if (USoundBase* Qual = Achar(Nome)) UGameplayStatics::PlaySound2D(this, Qual, Volume * VolumeDe(Nome), Altura);
}

void AEfeitos::Faiscas(const FVector& Onde, ETipoDeFaisca Tipo, int32 Quantas, float Impulso)
{
	const int32 Qual = static_cast<int32>(Tipo);
	if (!Nuvens.IsValidIndex(Qual) || Nuvens[Qual].Faiscas.Num() == 0) return;
	FNuvem& N = Nuvens[Qual];
	for (int32 i = 0; i < Quantas; ++i)
	{
		FFaisca& F = N.Faiscas[N.Proxima];
		N.Proxima = (N.Proxima + 1) % N.Faiscas.Num();
		FVector Rumo = FMath::VRand();
		Rumo.Z = FMath::Abs(Rumo.Z) * 0.9 + 0.15;
		F.P = Onde + Rumo * 12.0;
		F.V = Rumo * FMath::FRandRange(220.f, 640.f) * Impulso;
		F.Dura = FMath::FRandRange(0.22f, 0.55f);
		F.Resta = F.Dura;
		F.Grossura = FMath::FRandRange(0.018f, 0.042f);
	}
	N.bViva = true;
	Desenhos[Qual]->SetVisibility(true);
}

namespace
{
	void Cobrir(UMeshComponent* Corpo, UMaterialInterface* Tinta)
	{
		if (UFigura* F = Cast<UFigura>(Corpo)) F->Cobrir(Tinta);
		else Corpo->SetOverlayMaterial(Tinta);
	}
}

void AEfeitos::Clarao(UMeshComponent* Corpo, const FLinearColor& Cor, float Forca)
{
	if (!Corpo || !TintaDoClarao) return;
	FBrilho* B = Brilhos.FindByPredicate([Corpo](const FBrilho& Um) { return Um.Corpo.Get() == Corpo; });
	if (!B)
	{
		B = &Brilhos.AddDefaulted_GetRef();
		B->Corpo = Corpo;
		UMaterialInstanceDynamic* Tinta = UMaterialInstanceDynamic::Create(TintaDoClarao, this);
		B->Tinta = Tinta;
		Cobrir(Corpo, Tinta);
	}
	if (UMaterialInstanceDynamic* Tinta = B->Tinta.Get())
	{
		Tinta->SetVectorParameterValue(FName("Cor"), Cor);
		Tinta->SetScalarParameterValue(FName("Forca"), Forca);
	}
	B->Forca = Forca;
	B->Resta = DuracaoDoClarao;
}

void AEfeitos::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	for (int32 i = Brilhos.Num() - 1; i >= 0; --i)
	{
		FBrilho& B = Brilhos[i];
		B.Resta -= DeltaSeconds;
		UMeshComponent* Corpo = B.Corpo.Get();
		UMaterialInstanceDynamic* Tinta = B.Tinta.Get();
		if (!Corpo || !Tinta || B.Resta <= 0.f)
		{
			if (Corpo) Cobrir(Corpo, nullptr);
			Brilhos.RemoveAt(i);
			continue;
		}
		Tinta->SetScalarParameterValue(FName("Forca"), B.Forca * B.Resta / DuracaoDoClarao);
	}

	for (int32 k = 0; k < Nuvens.Num(); ++k)
	{
		FNuvem& N = Nuvens[k];
		if (!N.bViva) continue;
		bool bAlguma = false;
		TArray<FTransform> Novas;
		Novas.Reserve(N.Faiscas.Num());
		for (FFaisca& F : N.Faiscas)
		{
			F.Resta -= DeltaSeconds;
			if (F.Resta <= 0.f)
			{
				Novas.Add(FTransform(FRotator::ZeroRotator, F.P, FVector::ZeroVector));
				continue;
			}
			bAlguma = true;
			F.V.Z -= 1250.0 * DeltaSeconds;
			F.V *= FMath::Exp(-1.6f * DeltaSeconds);
			F.P += F.V * DeltaSeconds;
			// um risco de luz: comprido enquanto corre, afinando até sumir
			const float G = F.Grossura * FMath::Sqrt(F.Resta / F.Dura);
			const float Comprido = G + static_cast<float>(F.V.Size()) * 0.00028f;
			Novas.Add(FTransform(F.V.Rotation(), F.P, FVector(Comprido, G, G)));
		}
		Desenhos[k]->BatchUpdateInstancesTransforms(0, Novas, true, true, true);
		if (!bAlguma)
		{
			N.bViva = false;
			Desenhos[k]->SetVisibility(false);
		}
	}
}
