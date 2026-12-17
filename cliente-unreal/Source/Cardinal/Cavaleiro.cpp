#include "Cavaleiro.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	UStaticMesh* Modelo(const FString& Nome)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Cena/Modelos/%s.%s"), *Nome, *Nome), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

ACavaleiro::ACavaleiro()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
	Capela = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Capela"));
	Capela->SetupAttachment(Raiz);
	Corpo = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Corpo"));
	Corpo->SetupAttachment(Raiz);
	Corpo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Corpo->SetVisibility(false);
	Velas = CreateDefaultSubobject<UPointLightComponent>(TEXT("Velas"));
	Velas->SetupAttachment(Raiz);
	Velas->SetLightColor(FLinearColor(1.f, 0.55f, 0.22f));
	Velas->SetAttenuationRadius(950.f);
	Velas->SetCastShadows(false);
}

void ACavaleiro::BeginPlay()
{
	Super::BeginPlay();
	// as medidas são as de CAPELA, em Fonte/gerar_cena.py: o modelo já traz a altura do terreno
	const FVector Centro = Mundo::DoServidor(-20.3, -26.0);
	Capela->SetStaticMesh(Modelo(TEXT("capela")));
	Capela->SetWorldLocation(Centro);
	Mundo::Solidificar(Capela);
	Velas->SetWorldLocation(Centro + FVector(-120.0, 0.0, Piso + 215.0));
}

void ACavaleiro::Polir(UStaticMeshComponent* C)
{
	UMaterialInterface* Metal = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_guarnicao.M_guarnicao"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!C || !Metal) return;
	const FLinearColor Tons[] = {FLinearColor(0.26f, 0.265f, 0.28f), FLinearColor(0.62f, 0.63f, 0.66f), FLinearColor(0.50f, 0.30f, 0.09f)};
	const FName Partes[] = {FName("aco_gasto"), FName("fio"), FName("latao")};       // a armadura e o fio da espada, pelos nomes de gerar_cena.py
	for (int32 i = 0; i < 3; ++i)
	{
		const int32 Qual = C->GetMaterialIndex(Partes[i]);
		if (Qual == INDEX_NONE) continue;
		UMaterialInstanceDynamic* T = UMaterialInstanceDynamic::Create(Metal, C);
		T->SetVectorParameterValue("Cor", Tons[i]);
		C->SetMaterial(Qual, T);
	}
}

void ACavaleiro::Receber(const FObj& E)
{
	Pode = Txt(E, TEXT("pode"));
	bMarca = Sim(E, TEXT("marca"));
	bChamando = Sim(E, TEXT("chamando"));
	bAjoelhado = Sim(E, TEXT("ajoelhado"));
	Passou = static_cast<float>(Num(E, TEXT("passou")));
	const auto Ponto = [&E](const TCHAR* Campo, FVector& Onde)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (!E.IsValid() || !E->TryGetArrayField(Campo, V) || !V || V->Num() < 2) return false;
		Onde = Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
		return true;
	};
	Ponto(TEXT("capela"), Altar);
	FVector Onde = FVector::ZeroVector;
	const bool bTem = Ponto(TEXT("pos"), Onde);
	const FString Nova = bTem ? Txt(E, TEXT("postura")) : FString();
	if (Nova != Postura)
	{
		Postura = Nova;
		if (bTem)
		{
			Corpo->EmptyOverrideMaterials();
			Corpo->SetStaticMesh(Modelo(TEXT("cavaleiro_") + Nova));
			Polir(Corpo);
		}
	}
	Corpo->SetVisibility(bTem);
	if (bTem) Corpo->SetWorldLocation(Mundo::NoPiso(GetWorld(), Onde, Mundo::NoChao(GetWorld(), Onde).Z + 45.0));
}

void ACavaleiro::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	Velas->SetIntensity(2600.f + 260.f * FMath::Sin(T * 6.3f) + 200.f * FMath::Sin(T * 13.7f));
	if (!Corpo->IsVisible() || !Olhando.IsValid()) return;
	FVector Rumo = Olhando->GetActorLocation() - Corpo->GetComponentLocation();
	Rumo.Z = 0.0;
	// ajoelhado ele não acompanha ninguém: olha para a abertura, e espera. O modelo encara o sul; daí os 90 graus
	const float Para = Postura == TEXT("ajoelhado") || Rumo.IsNearlyZero(1.0) ? 0.f : static_cast<float>(Rumo.Rotation().Yaw);
	Corpo->SetWorldRotation(FRotator(0.f, Para - 90.f, 0.f));
}
