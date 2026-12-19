#include "Artes.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Mundo.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	constexpr int32 DeCada = 20, DeAneis = 8;
	const FVector NoPeito(0.0, 0.0, 25.0);

	float Pressa(EDisparo Tipo) { return Tipo == EDisparo::Flecha ? 5200.f : Tipo == EDisparo::Nota ? 3000.f : 2500.f; }
}

AArtes::AArtes()
{
	PrimaryActorTick.bCanEverTick = true;
}

UStaticMeshComponent* AArtes::Peca(const TCHAR* Malha, const TCHAR* Tinta)
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Malha, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!M) return nullptr;
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(M);
	if (Tinta) if (UMaterialInterface* T = LoadObject<UMaterialInterface>(nullptr, Tinta, nullptr, LOAD_NoWarn | LOAD_Quiet)) C->SetMaterial(0, T);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetupAttachment(GetRootComponent());
	C->RegisterComponent();
	C->SetVisibility(false);
	return C;
}

void AArtes::BeginPlay()
{
	Super::BeginPlay();
	USceneComponent* Raiz = NewObject<USceneComponent>(this);
	SetRootComponent(Raiz);
	Raiz->RegisterComponent();
	const TCHAR* Bola = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	for (int32 i = 0; i < DeCada; ++i)
	{
		if (UStaticMeshComponent* C = Peca(Bola, TEXT("/Game/Cena/Materiais/M_faisca_fogo.M_faisca_fogo"))) Brasas.Add(C);
		if (UStaticMeshComponent* C = Peca(TEXT("/Game/Cena/Modelos/flecha.flecha"), nullptr)) Flechas.Add(C);
		if (UStaticMeshComponent* C = Peca(Bola, TEXT("/Game/Cena/Materiais/M_faisca_ouro.M_faisca_ouro"))) Notas.Add(C);
	}
	for (int32 i = 0; i < DeAneis; ++i) if (UStaticMeshComponent* C = Peca(TEXT("/Game/Cena/Modelos/anel.anel"), nullptr)) Aneis.Add(C);
	Luz = NewObject<UPointLightComponent>(this);
	Luz->SetupAttachment(Raiz);
	Luz->RegisterComponent();
	Luz->SetCastShadows(false);
	Luz->SetAttenuationRadius(1400.f);
	Luz->SetLightColor(FLinearColor(1.f, 0.42f, 0.12f));
	Luz->SetVisibility(false);
}

int32 AArtes::Vago(const TArray<TObjectPtr<UStaticMeshComponent>>& Deles) const
{
	for (int32 i = 0; i < Deles.Num(); ++i) if (Deles[i] && !Deles[i]->IsVisible()) return i;
	return INDEX_NONE;
}

AArtes::FDisparo& AArtes::Novo(EDisparo Tipo, float Espera, float Tamanho, TFunction<void()> Ao)
{
	FDisparo& D = Disparos.AddDefaulted_GetRef();
	D.Tipo = Tipo;
	D.Espera = Espera;
	D.Tamanho = Tamanho;
	D.Ao = MoveTemp(Ao);
	return D;
}

float AArtes::Voo(EDisparo Tipo, double Longe)
{
	return static_cast<float>(Longe) / Pressa(Tipo);
}

void AArtes::Disparar(UFigura* De, AActor* Para, EDisparo Tipo, float Espera, float Tamanho, TFunction<void()> Ao)
{
	if (!De || !Para)
	{
		if (Ao) Ao();
		return;
	}
	FDisparo& D = Novo(Tipo, Espera, Tamanho, MoveTemp(Ao));
	D.DaArma = De;
	D.Alvo = Para;
	D.Fim = Para->GetActorLocation() + NoPeito;
}

void AArtes::Lancar(const FVector& De, const FVector& Ate, EDisparo Tipo, float Espera, float Tamanho, TFunction<void()> Ao)
{
	FDisparo& D = Novo(Tipo, Espera, Tamanho, MoveTemp(Ao));
	D.Onde = De;
	D.Fim = Ate;
}

void AArtes::Recolher(AActor* De, UFigura* Para, float Espera)
{
	if (!De || !Para) return;
	FDisparo& D = Novo(EDisparo::Brasa, Espera, 0.7f, nullptr);
	D.Onde = De->GetActorLocation() + NoPeito;
	D.ParaAArma = Para;
	D.Fim = Para->PontaDaArma();
}

void AArtes::Circulo(const FVector& Centro, float Raio, float Dura)
{
	const int32 Qual = Vago(Aneis);
	if (Qual == INDEX_NONE) return;
	const float T = GetWorld()->GetTimeSeconds();
	FRoda R;
	R.Corpo = Qual;
	R.Desde = T;
	R.Ate = T + Dura;
	R.Raio = Raio;
	Aneis[Qual]->SetWorldLocation(Mundo::NoPiso(GetWorld(), Centro, Centro.Z) + FVector(0.0, 0.0, 6.0));
	Aneis[Qual]->SetVisibility(true);
	Rodas.Add(R);
}

void AArtes::Chover(const FVector& Centro, float Raio)
{
	for (int32 i = 0; i < 9; ++i)
	{
		const float A = FMath::FRandRange(0.f, 2.f * PI), D = Raio * FMath::Sqrt(FMath::FRandRange(0.f, 0.85f));
		const FVector Ali = Centro + FVector(FMath::Cos(A) * D, FMath::Sin(A) * D, 0.0);
		Lancar(Ali + FVector(FMath::FRandRange(-160.f, 160.f), FMath::FRandRange(-160.f, 160.f), 900.0), Ali, EDisparo::Brasa, 0.02f * i, FMath::FRandRange(1.1f, 2.f),
			[Este = TWeakObjectPtr<AArtes>(this), Ali]() { if (Este.IsValid() && Este->Efeitos) Este->Efeitos->Faiscas(Ali + FVector(0.0, 0.0, 15.0), ETipoDeFaisca::Fogo, 9, 1.1f); });
	}
	LuzAte = GetWorld()->GetTimeSeconds() + 0.7f;
	LuzForca = 260.f;
	if (Luz) Luz->SetWorldLocation(Centro + FVector(0.0, 0.0, 220.0));
}

void AArtes::Explodir(const FVector& Centro, float Raio)
{
	if (Efeitos)
	{
		Efeitos->Faiscas(Centro + FVector(0.0, 0.0, 60.0), ETipoDeFaisca::Fogo, 90, 2.1f);
		Efeitos->Faiscas(Centro + FVector(0.0, 0.0, 90.0), ETipoDeFaisca::Ouro, 50, 2.6f);
	}
	// línguas de fogo que correm rente ao chão, do meio para a borda
	for (int32 i = 0; i < 10; ++i)
	{
		const float A = 2.f * PI * i / 10.f;
		Lancar(Centro + FVector(0.0, 0.0, 60.0), Centro + FVector(FMath::Cos(A) * Raio, FMath::Sin(A) * Raio, 30.0), EDisparo::Brasa, 0.f, 1.6f, nullptr);
	}
	Circulo(Centro, Raio, 0.5f);
	LuzAte = GetWorld()->GetTimeSeconds() + 1.1f;
	LuzForca = 700.f;
	if (Luz) Luz->SetWorldLocation(Centro + FVector(0.0, 0.0, 200.0));
}

void AArtes::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float T = GetWorld()->GetTimeSeconds();
	for (int32 i = Rodas.Num() - 1; i >= 0; --i)
	{
		const FRoda& R = Rodas[i];
		UStaticMeshComponent* C = Aneis[R.Corpo];
		if (T >= R.Ate)
		{
			C->SetVisibility(false);
			Rodas.RemoveAt(i);
			continue;
		}
		// abre depressa até a borda e respira enquanto espera
		const float Abre = FMath::Clamp((T - R.Desde) / 0.18f, 0.f, 1.f), E = R.Raio / 105.f * Abre * (1.f + 0.015f * FMath::Sin(T * 14.f));
		C->SetWorldScale3D(FVector(E, E, 1.0));
	}
	TArray<TFunction<void()>> Chegaram;
	for (int32 i = Disparos.Num() - 1; i >= 0; --i)
	{
		FDisparo& D = Disparos[i];
		TArray<TObjectPtr<UStaticMeshComponent>>& Deles = D.Tipo == EDisparo::Flecha ? Flechas : D.Tipo == EDisparo::Nota ? Notas : Brasas;
		if (D.Espera > 0.f)
		{
			D.Espera -= DeltaSeconds;
			continue;
		}
		if (!D.bSaiu)
		{
			D.bSaiu = true;
			if (const UFigura* F = D.DaArma.Get()) D.Onde = F->PontaDaArma();
			D.Corpo = Vago(Deles);                               // sem peça livre ele voa invisível: o que importa é a hora em que chega
			if (D.Corpo != INDEX_NONE) Deles[D.Corpo]->SetVisibility(true);
		}
		if (const AActor* A = D.Alvo.Get()) D.Fim = A->GetActorLocation() + NoPeito;
		if (const UFigura* F = D.ParaAArma.Get()) D.Fim = F->PontaDaArma();
		D.Vida += DeltaSeconds;
		const FVector Falta = D.Fim - D.Onde;
		const double Passo = static_cast<double>(Pressa(D.Tipo) * DeltaSeconds);
		const bool bChegou = Falta.Size() <= Passo || D.Vida > 2.5f;
		D.Onde = bChegou ? D.Fim : D.Onde + Falta.GetSafeNormal() * Passo;
		if (D.Corpo != INDEX_NONE)
		{
			UStaticMeshComponent* C = Deles[D.Corpo];
			const double G = static_cast<double>(D.Tamanho);
			C->SetWorldLocationAndRotation(D.Onde, Falta.Rotation());
			if (D.Tipo == EDisparo::Flecha) C->SetWorldScale3D(FVector(1.0));
			else C->SetWorldScale3D(FVector(0.34 * G, 0.11 * G, 0.11 * G));      // um risco de luz, e não uma bola
			if (bChegou) C->SetVisibility(false);
		}
		D.Rastro -= DeltaSeconds;
		if (Efeitos && D.Rastro <= 0.f && D.Tipo != EDisparo::Flecha)
		{
			D.Rastro = 0.025f;
			Efeitos->Faiscas(D.Onde, D.Tipo == EDisparo::Nota ? ETipoDeFaisca::Ouro : ETipoDeFaisca::Fogo, 1, 0.14f);
		}
		if (!bChegou) continue;
		if (D.Ao) Chegaram.Add(MoveTemp(D.Ao));
		Disparos.RemoveAt(i);
	}
	for (const TFunction<void()>& Ao : Chegaram) Ao();               // fora do laço: quem chega pode disparar outra coisa
	if (Luz)
	{
		const bool bAcesa = T < LuzAte;
		Luz->SetVisibility(bAcesa);
		if (bAcesa) Luz->SetIntensity(LuzForca * FMath::Min(1.f, (LuzAte - T) / 0.5f));
	}
}
