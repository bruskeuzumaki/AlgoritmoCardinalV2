#include "Cinzal.h"
#include "Figura.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	const FLinearColor CorDoCouro(0.23f, 0.12f, 0.055f), CorDoSangue(0.11f, 0.02f, 0.015f), CorDoCarvao(0.02f, 0.02f, 0.02f), CorDaPegada(0.05f, 0.05f, 0.055f), CorDaCinza(0.33f, 0.32f, 0.31f);
	const TCHAR* const Cubo = TEXT("/Engine/BasicShapes/Cube.Cube");
	const TCHAR* const Bola = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	constexpr int32 QuantasBolas = 28;
	constexpr int32 PorSopro = 14;
	/** O quanto o pelo dela clareia. Zero: o cinza dos outros. */
	constexpr float Claridade = 0.05f;

	bool Ponto(const FObj& O, const TCHAR* Campo, FVector& Onde)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Campo, V) || !V || V->Num() < 2) return false;
		Onde = Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
		return true;
	}
}

ACinzal::ACinzal()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
}

UStaticMeshComponent* ACinzal::Peca(AActor* Dono, USceneComponent* Pai, const TCHAR* Forma, const FLinearColor& Cor, const FVector& Onde, const FRotator& Giro, const FVector& Medida)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Dono);
	C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Forma, nullptr, LOAD_NoWarn | LOAD_Quiet));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetupAttachment(Pai);
	C->RegisterComponent();
	C->SetRelativeLocationAndRotation(Onde, Giro);
	C->SetRelativeScale3D(Medida / 100.0);                       // as formas do motor têm um metro
	if (UMaterialInterface* Pano = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_pano.M_pano"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		UMaterialInstanceDynamic* T = UMaterialInstanceDynamic::Create(Pano, C);
		T->SetVectorParameterValue(FName("Cor"), Cor);
		C->SetMaterial(0, T);
	}
	return C;
}

void ACinzal::Clarear(UFigura* F)
{
	if (!F || F->GetOverlayMaterial()) return;
	UMaterialInterface* Luz = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_clarao.M_clarao"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Luz) return;
	UMaterialInstanceDynamic* T = UMaterialInstanceDynamic::Create(Luz, F);
	T->SetVectorParameterValue(FName("Cor"), FLinearColor(1.f, 0.95f, 0.86f));
	T->SetScalarParameterValue(FName("Forca"), Claridade);
	F->SetOverlayMaterial(T);
}

USceneComponent* ACinzal::Grupo(const FString& Id, const FVector& Onde)
{
	if (const TObjectPtr<USceneComponent>* Pronto = Grupos.Find(Id)) return Pronto->Get();
	USceneComponent* G = NewObject<USceneComponent>(this);
	G->SetupAttachment(Raiz);
	G->RegisterComponent();
	G->SetWorldLocation(Mundo::NoChao(GetWorld(), Onde));
	Grupos.Add(Id, G);
	Montar(Id, G);
	Medir(Id, G);
	return G;
}

void ACinzal::Medir(const FString& Id, USceneComponent* G)
{
	TArray<FVector>& Pontos = Contornos.Add(Id);
	const FVector Meio = G->GetComponentLocation();
	if (Id == TEXT("pegadas"))
	{
		constexpr int32 Voltas = 48;
		for (int32 i = 0; i < Voltas; ++i)
		{
			const double A = 2.0 * PI * i / Voltas;
			Pontos.Add(Mundo::NoChao(GetWorld(), Meio + FVector(285.0 * FMath::Cos(A), 285.0 * FMath::Sin(A), 0.0)) + FVector(0.0, 0.0, 4.0));
		}
		return;
	}
	for (USceneComponent* Filho : G->GetAttachChildren()) PontosDaPeca(Cast<UStaticMeshComponent>(Filho), Pontos);
}

void ACinzal::PontosDaPeca(const UStaticMeshComponent* C, TArray<FVector>& Pontos)
{
	if (!C || !C->GetStaticMesh()) return;
	const FBox Caixa = C->GetStaticMesh()->GetBoundingBox();
	const FVector Centro = Caixa.GetCenter(), Meia = Caixa.GetExtent();
	const bool bQuina = C->GetStaticMesh()->GetName() == TEXT("Cube");      // o que não é cubo ganha um contorno arredondado
	for (int32 X = -1; X <= 1; ++X)
		for (int32 Y = -1; Y <= 1; ++Y)
			for (int32 Z = -1; Z <= 1; ++Z)
			{
				if (bQuina ? X * Y * Z == 0 : X == 0 && Y == 0 && Z == 0) continue;
				FVector Lado(X, Y, Z);
				if (!bQuina) Lado.Normalize();
				Pontos.Add(C->GetComponentTransform().TransformPosition(Centro + Lado * Meia));
			}
}

const TArray<FVector>* ACinzal::Contorno(const FString& Id, bool& bRoda) const
{
	bRoda = Id == TEXT("pegadas");
	return Contornos.Find(Id);
}

void ACinzal::Montar(const FString& Id, USceneComponent* G)
{
	const FVector Meio = G->GetComponentLocation();
	if (Id == TEXT("pegadas"))
	{
		// sempre na mesma volta, e nenhuma entra na roda
		constexpr int32 Quantas = 30;
		for (int32 i = 0; i < Quantas; ++i)
		{
			const double A = 2.0 * PI * i / Quantas, Raio = 250.0 + (i % 2 ? 17.0 : -17.0);
			const FVector Ali = Mundo::NoChao(GetWorld(), Meio + FVector(Raio * FMath::Cos(A), Raio * FMath::Sin(A), 0.0));
			Peca(this, G, Bola, CorDaPegada, FVector(Ali.X - Meio.X, Ali.Y - Meio.Y, Ali.Z - Meio.Z + 1.0), FRotator(0.0, FMath::RadiansToDegrees(A) + 90.0, 0.0), FVector(17.0, 12.0, 3.0));
		}
	}
	else if (Id == TEXT("coelho"))
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/coelho.coelho"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetupAttachment(G);
		C->RegisterComponent();
		C->SetRelativeLocationAndRotation(FVector(0.0, 0.0, 16.0), FRotator(0.0, 35.0, 88.0));      // deitado de lado, inteiro
	}
	else if (Id == TEXT("tira"))
	{
		Peca(this, G, Cubo, CorDoCouro, FVector(-22.0, 0.0, 3.0), FRotator(0.0, 18.0, 0.0), FVector(46.0, 7.0, 2.0));
		Peca(this, G, Cubo, CorDoSangue, FVector(23.0, 1.0, 3.0), FRotator(0.0, -24.0, 0.0), FVector(48.0, 7.0, 2.0));
		Peca(this, G, Bola, CorDoCouro, FVector(0.0, 5.0, 5.0), FRotator::ZeroRotator, FVector(14.0, 11.0, 9.0));      // o nó
	}
	else if (Id == TEXT("couro"))
	{
		Peca(this, G, Cubo, CorDoCouro, FVector(0.0, 0.0, 3.0), FRotator(0.0, 24.0, 0.0), FVector(130.0, 96.0, 2.5));
		for (int32 i = 0; i < 11; ++i)                            // os riscos, em grupos
			Peca(this, G, Cubo, CorDoCarvao, FVector(-38.0 + i * 5.0 + (i / 4) * 12.0, 8.0 + (i % 3) * 1.5, 4.8), FRotator(0.0, 24.0, 0.0), FVector(1.4, 15.0, 0.8));
	}
}

void ACinzal::Receber(const FObj& E)
{
	Pode = Txt(E, TEXT("pode"));
	bAvental = Sim(E, TEXT("avental"));
	Rastros.Reset();
	TSet<FString> Agora;
	for (const FObj& Um : Lista(E, TEXT("rastros")))
	{
		FRastroDoCinzal R;
		R.Id = Txt(Um, TEXT("id"));
		R.Nome = Txt(Um, TEXT("nome"));
		R.bVisto = Sim(Um, TEXT("visto"));
		if (!Ponto(Um, TEXT("pos"), R.Onde)) continue;
		R.Onde = Grupo(R.Id, R.Onde)->GetComponentLocation();
		Agora.Add(R.Id);
		Rastros.Add(R);
	}
	FVector Couro = FVector::ZeroVector;
	if (Ponto(E, TEXT("couro"), Couro))
	{
		OndeCouro = Grupo(TEXT("couro"), Couro)->GetComponentLocation();
		Agora.Add(TEXT("couro"));
	}
	for (const auto& Par : Grupos)
		if (Par.Value && Par.Value->IsVisible() != Agora.Contains(Par.Key)) Par.Value->SetVisibility(Agora.Contains(Par.Key), true);
	VerDeLonge(Sub(E, TEXT("longe")));
}

void ACinzal::VerDeLonge(const FObj& Longe)
{
	FVector Onde = FVector::ZeroVector, Olha = FVector::ZeroVector;
	const bool bTem = Ponto(Longe, TEXT("pos"), Onde) && Ponto(Longe, TEXT("olha"), Olha);
	if (!bTem)
	{
		if (PeDaLoba && PeDaLoba->IsVisible())
		{
			PeDaLoba->SetVisibility(false, true);
			Levantar(PeDaLoba->GetComponentLocation(), 0.8f);
		}
		return;
	}
	if (!PeDaLoba)
	{
		PeDaLoba = NewObject<USceneComponent>(this);
		PeDaLoba->SetupAttachment(Raiz);
		PeDaLoba->RegisterComponent();
		LobaLonge = NewObject<UFigura>(this);
		LobaLonge->SetupAttachment(PeDaLoba);
		LobaLonge->RegisterComponent();
		LobaLonge->VestirLobo(1.5f);
		Clarear(LobaLonge);
	}
	const FVector Chao = Mundo::NoPiso(GetWorld(), Onde, Mundo::NoChao(GetWorld(), Onde).Z + 60.0);
	FVector Rumo = Olha - Onde;
	Rumo.Z = 0.0;
	// sentada: o corpo empinado, com a traseira no chão
	PeDaLoba->SetWorldLocationAndRotation(Chao - FVector(0.0, 0.0, 26.0), FRotator(27.0, Rumo.Rotation().Yaw, 0.0));
	if (!PeDaLoba->IsVisible()) PeDaLoba->SetVisibility(true, true);
}

void ACinzal::Levantar(const FVector& Onde, float Tamanho)
{
	if (Bolas.Num() == 0)
	{
		for (int32 i = 0; i < QuantasBolas; ++i)
		{
			UStaticMeshComponent* C = Peca(this, Raiz, Bola, CorDaCinza * FMath::FRandRange(0.75f, 1.2f), FVector::ZeroVector, FRotator::ZeroRotator, FVector(1.0));
			C->SetCastShadow(false);
			C->SetVisibility(false);
			Bolas.Add(C);
		}
		Sopros.SetNum(QuantasBolas);
	}
	const FVector Chao = Mundo::NoChao(GetWorld(), Onde);
	for (int32 i = 0; i < PorSopro; ++i)
	{
		FSopro& Um = Sopros[ProximoSopro];
		ProximoSopro = (ProximoSopro + 1) % QuantasBolas;
		const double A = FMath::FRandRange(0.0, 2.0 * PI);
		Um.P = FVector(Onde.X, Onde.Y, FMath::Max(Onde.Z - 60.0, Chao.Z)) + FVector(FMath::Cos(A) * 40.0, FMath::Sin(A) * 40.0, FMath::FRandRange(5.0, 70.0));
		Um.V = FVector(FMath::Cos(A) * FMath::FRandRange(70.0, 210.0), FMath::Sin(A) * FMath::FRandRange(70.0, 210.0), FMath::FRandRange(40.0, 150.0));
		Um.Idade = 0.f;
		Um.Dura = FMath::FRandRange(0.6f, 1.15f);
		Um.Tamanho = FMath::FRandRange(38.f, 82.f) * Tamanho;
	}
}

void ACinzal::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	for (int32 i = 0; i < Sopros.Num(); ++i)
	{
		FSopro& Um = Sopros[i];
		UStaticMeshComponent* C = Bolas[i];
		if (!C || (Um.Idade >= Um.Dura && !C->IsVisible())) continue;
		Um.Idade += DeltaSeconds;
		if (Um.Idade >= Um.Dura)
		{
			C->SetVisibility(false);
			continue;
		}
		Um.V *= FMath::Exp(-2.6 * DeltaSeconds);
		Um.P += Um.V * DeltaSeconds;
		const float K = Um.Idade / Um.Dura;                       // incha depressa e murcha devagar
		C->SetWorldLocation(Um.P);
		C->SetWorldScale3D(FVector(FMath::Max(0.01f, Um.Tamanho / 100.f * FMath::Min(1.f, K * 5.f) * (1.f - K * K))));
		C->SetVisibility(true);
	}
}
