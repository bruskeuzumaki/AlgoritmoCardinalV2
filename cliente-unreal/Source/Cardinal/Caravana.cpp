#include "Caravana.h"
#include "Figura.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

ACaravana::ACaravana()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
	Carroca = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Carroca"));
	Carroca->SetupAttachment(Raiz);
	Carroca->SetCollisionEnabled(ECollisionEnabled::NoCollision);      // quem anda junto não pode ser empurrado para fora da estrada
}

void ACaravana::BeginPlay()
{
	Super::BeginPlay();
	Carroca->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/carroca.carroca"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	// o modelo tem os varais para o sul, que no Unreal é +Y: gira para eles apontarem para a frente do ator
	Carroca->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	for (const double Lado : {-42.0, 42.0})
	{
		USceneComponent* Lugar = NewObject<USceneComponent>(this);
		Lugar->SetupAttachment(Raiz);
		Lugar->RegisterComponent();
		Lugar->SetRelativeLocation(FVector(330.0, Lado * 0.2, 0.0));
		UFigura* F = NewObject<UFigura>(this);
		F->SetupAttachment(Lugar);
		F->RegisterComponent();
		F->SetRelativeLocation(FVector(0.0, Lado * 1.6, 0.0));
		F->VestirCavaleiro(1.9f);
		F->Empunhar(TEXT("espada_curta|ferro_bruto|44|normal|7||"));
		F->Embainhar(true);
		Lugares.Add(Lugar);
		Carregadores.Add(F);
	}
	Mostrar(false);
}

void ACaravana::Mostrar(bool bSim)
{
	bVisivel = bSim;
	SetActorHiddenInGame(!bSim);
}

void ACaravana::Receber(const FObj& E)
{
	const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* R = nullptr;
	if (!E.IsValid() || !E->TryGetArrayField(TEXT("pos"), V) || !V || V->Num() < 2)
	{
		if (bVisivel) Mostrar(false);
		return;
	}
	Destino_ = Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
	if (E->TryGetArrayField(TEXT("rumo"), R) && R && R->Num() >= 2) Rumo = FVector((*R)[0]->AsNumber(), -(*R)[1]->AsNumber(), 0.0);       // o norte do servidor é o -Y daqui
	Estado = Txt(E, TEXT("estado"));
	Destino = Txt(E, TEXT("destino"));
	Carga = static_cast<float>(Num(E, TEXT("carga")));
	ParteEm = static_cast<float>(Num(E, TEXT("parte_em")));
	Andou = static_cast<float>(Num(E, TEXT("andou")));
	bJunto = Sim(E, TEXT("junto"));
	if (!bVisivel || FVector::Dist2D(Destino_, GetActorLocation()) > 1500.0)
	{
		Impulso = FVector::ZeroVector;
		SetActorLocation(Mundo::NoPiso(GetWorld(), Destino_, Mundo::NoChao(GetWorld(), Destino_).Z + 80.0));
		SetActorRotation(Rumo.Rotation());
	}
	if (!bVisivel) Mostrar(true);
}

void ACaravana::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bVisivel) return;
	// a mesma mola das pessoas (Criatura.cpp): passo contínuo, mesmo com notícias aos saltos
	const FVector Antes = GetActorLocation();
	const double Dt = FMath::Min(static_cast<double>(DeltaSeconds), 0.1), Rigidez = 5.0, Cai = FMath::Exp(-Rigidez * Dt);
	const FVector Falta(Antes.X - Destino_.X, Antes.Y - Destino_.Y, 0.0), Puxa = (Impulso + Falta * Rigidez) * Dt;
	Impulso = (Impulso - Puxa * Rigidez) * Cai;
	const FVector Resto = (Falta + Puxa) * Cai;
	SetActorLocation(Mundo::NoPiso(GetWorld(), FVector(Destino_.X + Resto.X, Destino_.Y + Resto.Y, Antes.Z), Antes.Z));
	const float Passo = static_cast<float>(Impulso.Size());
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), Rumo.Rotation(), DeltaSeconds, 2.2f));
	Sacode += DeltaSeconds * (1.5f + Passo * 0.02f);
	const float Quanto = FMath::Clamp(Passo / 300.f, 0.f, 1.f);
	Carroca->SetRelativeRotation(FRotator(1.1f * Quanto * FMath::Sin(Sacode * 1.7f), -90.f, 0.9f * Quanto * FMath::Sin(Sacode * 2.3f)));
	Carroca->SetRelativeLocation(FVector(0.0, 0.0, 1.6 * Quanto * FMath::Abs(FMath::Sin(Sacode * 2.9f))));
	for (int32 i = 0; i < Carregadores.Num(); ++i)
	{
		UFigura* F = Carregadores[i];
		F->Andando(Passo);
		F->Embainhar(Estado != TEXT("atacada"));                      // quando os lobos vêm, eles largam os varais
		// cada um pisa no chão em que está, não no da carroça
		const FVector Onde = Lugares[i]->GetComponentLocation();
		const double Chao = Mundo::NoPiso(GetWorld(), Onde, GetActorLocation().Z).Z;
		Lugares[i]->SetWorldLocation(FVector(Onde.X, Onde.Y, FMath::FInterpTo(static_cast<float>(Onde.Z), static_cast<float>(Chao), DeltaSeconds, 12.f)));
	}
}
