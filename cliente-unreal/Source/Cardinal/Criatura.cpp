#include "Criatura.h"
#include "Cavaleiro.h"
#include "Figura.h"
#include "Mundo.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

ACriatura::ACriatura()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
	Corpo = CreateDefaultSubobject<USceneComponent>(TEXT("Corpo"));
	Corpo->SetupAttachment(Raiz);
	Figura = CreateDefaultSubobject<UFigura>(TEXT("Figura"));
	Figura->SetupAttachment(Corpo);
	Simples = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Simples"));
	Simples->SetupAttachment(Corpo);
	Simples->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Anel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Anel"));
	Anel->SetupAttachment(Raiz);
	Anel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Anel->SetCastShadow(false);
	Anel->SetVisibility(false);
	Ameaca = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ameaca"));
	Ameaca->SetupAttachment(Raiz);
	Ameaca->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ameaca->SetCastShadow(false);
	Ameaca->SetVisibility(false);
}

void ACriatura::Vestir(const FString& Qual)
{
	if (Monstro == Qual) return;
	Monstro = Qual;
	if (!Anel->GetStaticMesh())
	{
		UStaticMesh* Aro = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/anel.anel"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Anel->SetStaticMesh(Aro);
		Ameaca->SetStaticMesh(Aro);
		if (UMaterialInterface* Tinta = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_ameaca.M_ameaca"), nullptr, LOAD_NoWarn | LOAD_Quiet))
			Ameaca->SetMaterial(0, Tinta);
	}
	Figura->SetRelativeLocation(FVector::ZeroVector);
	const TCHAR* Malha = nullptr;
	FString Caminho;
	bool bFigura = false;
	if (bJogador) { Altura = 1.9f; bFigura = Figura->VestirCavaleiro(Altura); }
	else if (Qual == TEXT("lobo_cinzento")) { Altura = 1.1f; bFigura = Figura->VestirLobo(Altura); }
	else if (Qual == TEXT("coelho_chifrudo")) { Altura = 0.75f; Malha = TEXT("/Game/Cena/Modelos/coelho.coelho"); }
	else if (Qual == TEXT("golem_de_minerio")) { Altura = 2.2f; Malha = TEXT("/Game/Cena/Modelos/golem.golem"); }
	else if (Qual == TEXT("elemental_de_brasa")) { Altura = 2.4f; Malha = TEXT("/Game/Cena/Modelos/elemental.elemental"); }
	else if (Qual == TEXT("rei_golem")) { Altura = 4.8f; Malha = TEXT("/Game/Cena/Modelos/rei_golem.rei_golem"); }
	else if (Qual == TEXT("rei_golem_rachado")) { Altura = 4.8f; Malha = TEXT("/Game/Cena/Modelos/rei_golem_rachado.rei_golem_rachado"); }
	else if (Qual.StartsWith(TEXT("guardiao_"))) { Altura = Qual.EndsWith(TEXT("2")) ? 4.6f : 5.6f; Caminho = TEXT("/Game/Cena/Modelos/") + Qual + TEXT(".") + Qual; Malha = *Caminho; }
	else if (Qual.StartsWith(TEXT("cavaleiro_"))) { Altura = 1.9f; Caminho = TEXT("/Game/Cena/Modelos/") + Qual + TEXT(".") + Qual; Malha = *Caminho; }
	else { Altura = 1.15f; Malha = TEXT("/Game/Cena/Modelos/javali.javali"); }
	Largura = Altura > 4.f ? 2.3f : Altura > 2.f && !bJogador ? 1.2f : 1.f;
	Figura->SetVisibility(bFigura, true);
	Simples->SetVisibility(!bFigura);
	if (!bFigura) Simples->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Malha ? Malha : TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Simples->EmptyOverrideMaterials();
	if (Qual.StartsWith(TEXT("cavaleiro_"))) ACavaleiro::Polir(Simples);
	Simples->SetRelativeRotation(FRotator(0.f, Malha ? -90.f : 0.f, 0.f));
}

void ACriatura::IrPara(const FVector& Onde)
{
	Destino = Onde;
	if (FVector::Dist2D(Destino, GetActorLocation()) > 1200.0)          // renasceu longe
	{
		SetActorLocation(Mundo::NoPiso(GetWorld(), Destino, Mundo::NoChao(GetWorld(), Destino).Z));
		Impulso = FVector::ZeroVector;
	}
}

void ACriatura::Aparecer(const FVector& Onde)
{
	MorteHa = -1.f;
	bDormindo = false;
	Corpo->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	SetActorHiddenInGame(false);
	Destino = Onde;
	Impulso = FVector::ZeroVector;
	SetActorLocation(Mundo::NoPiso(GetWorld(), Onde, Mundo::NoChao(GetWorld(), Onde).Z));
}

void ACriatura::Morrer()
{
	if (bDormindo) return;
	if (MorteHa < 0.f) MorteHa = 0.f;
	Anel->SetVisibility(false);
	Ameaca->SetVisibility(false);
	GolpePesado = 0.f;
}

void ACriatura::Adormecer()
{
	bDormindo = true;
	MorteHa = -1.f;
	Nome = TEXT("O capataz descansa");
	SetActorHiddenInGame(false);
	Anel->SetVisibility(false);
	Ameaca->SetVisibility(false);
	GolpePesado = 0.f;
	Corpo->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -95.f), FRotator(-13.f, 0.f, 0.f));
}

UMeshComponent* ACriatura::CorpoVisivel() const
{
	if (Simples->IsVisible()) return Simples;
	return Figura;
}

FVector ACriatura::Peito() const
{
	return GetActorLocation() + FVector(0.f, 0.f, Altura * 55.f);
}

FVector ACriatura::Topo() const
{
	return GetActorLocation() + FVector(0.f, 0.f, Altura * 100.f + 35.f);
}

void ACriatura::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bDormindo) return;
	if (MorteHa >= 0.f)
	{
		MorteHa += DeltaSeconds;
		const float Tomba = FMath::InterpEaseOut(0.f, 88.f, FMath::Clamp((MorteHa - 0.18f) / 0.45f, 0.f, 1.f), 2.f);
		Corpo->SetRelativeRotation(FRotator(0.f, 0.f, Tomba));
		Corpo->SetRelativeLocation(FVector(0.f, 0.f, MorteHa > 1.4f ? (1.4f - MorteHa) * 60.f : 0.f));
		Figura->Andando(0.f);
		if (MorteHa > 2.6f) SetActorHiddenInGame(true);
		return;
	}
	const FVector Antes = GetActorLocation();
	// as posições chegam aos saltos, umas dez por segundo. Uma mola sem balanço leva o corpo até elas em velocidade contínua
	const double Dt = FMath::Min(static_cast<double>(DeltaSeconds), 0.1), Rigidez = bJogador ? 8.0 : 10.0, Cai = FMath::Exp(-Rigidez * Dt);
	const FVector Falta(Antes.X - Destino.X, Antes.Y - Destino.Y, 0.0), Puxa = (Impulso + Falta * Rigidez) * Dt;
	Impulso = (Impulso - Puxa * Rigidez) * Cai;
	const FVector Resto = (Falta + Puxa) * Cai;
	FVector Depois(Destino.X + Resto.X, Destino.Y + Resto.Y, Antes.Z);
	Depois = Mundo::NoPiso(GetWorld(), Depois, Antes.Z);
	SetActorLocation(Depois);
	const float Velocidade = static_cast<float>(Impulso.Size());

	// quem corre olha para onde vai; só parado, ou quase, encara quem está enfrentando
	FVector Rumo = Velocidade > 20.f ? Impulso : FVector::ZeroVector;
	if (Velocidade < 130.f && Olhando.IsValid())
	{
		const ACriatura* Bicho = Cast<ACriatura>(Olhando.Get());
		const FVector Ate = Olhando->GetActorLocation() - Depois;
		if ((Bicho && Bicho->Morta()) || (bJogador && Ate.Size2D() > 700.0)) Olhando = nullptr;      // a luta acabou
		else Rumo = Ate;
	}
	Rumo.Z = 0.0;
	if (!Rumo.IsNearlyZero(0.01)) SetActorRotation(FMath::RInterpTo(GetActorRotation(), Rumo.Rotation(), DeltaSeconds, 9.f));

	Figura->Andando(Velocidade);
	BoteAte = FMath::Max(0.f, BoteAte - DeltaSeconds);
	const float Salto = BoteAte > 0.f ? FMath::Sin((1.f - BoteAte / 0.35f) * PI) : 0.f;
	Balanco = Velocidade > 20.f ? Balanco + DeltaSeconds * (Altura > 2.f ? 6.5f : 11.f) : 0.f;       // o que é grande pisa devagar
	const float Pulinho = Simples->IsVisible() ? FMath::Abs(FMath::Sin(Balanco)) * (Monstro.StartsWith(TEXT("cavaleiro_")) ? 4.f : Monstro.StartsWith(TEXT("guardiao_")) ? 2.f : 14.f) : 0.f;       // sem esqueleto, anda aos pulinhos
	Corpo->SetRelativeLocation(FVector(Salto * 70.f, 0.f, Salto * 18.f + Pulinho));
	Corpo->SetRelativeRotation(FRotator(-14.f * Salto, 0.f, 0.f));
	GolpePesado = FMath::Max(0.f, GolpePesado - DeltaSeconds);       // o servidor corrige dez vezes por segundo
	Ameaca->SetVisibility(GolpePesado > 0.f);
	if (GolpePesado > 0.f) Ameaca->SetRelativeScale3D(FVector(Largura) * (1.f + 1.6f * FMath::Min(1.f, GolpePesado / DuracaoDoPesado)));
	if (Anel->IsVisible()) Anel->SetRelativeScale3D(FVector(Largura) * (1.f + 0.06f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f)));
}
