#include "RiscaChao.h"
#include "Cinzal.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	const TCHAR* const UmCubo = TEXT("/Engine/BasicShapes/Cube.Cube");
	constexpr int32 PedacosDeFogo = 34;
	constexpr double TamanhoDoPedaco = 150.0;
	constexpr double PedacoDoSulco = 420.0;
	/** s: o tempo que o fogo leva para correr dele até a pessoa. */
	constexpr float CorreEm = 0.7f;

	TArray<double> Numeros(const TSharedPtr<FJsonValue>& V)
	{
		TArray<double> Saida;
		const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
		if (V.IsValid() && V->TryGetArray(P) && P) for (const TSharedPtr<FJsonValue>& Um : *P) Saida.Add(Um->AsNumber());
		return Saida;
	}

	FVector PontoDoCampo(const FObj& O, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Campo, V) || !V || V->Num() < 2) return FVector::ZeroVector;
		return Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
	}
}

ARiscaChao::ARiscaChao()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
}

void ARiscaChao::Receber(const FObj& R)
{
	bPerigo = Sim(R, TEXT("perigo"));
	bLuta = Sim(R, TEXT("luta"));
	bCaiu = Sim(R, TEXT("caiu"));
	bDiz = Sim(R, TEXT("diz"));
	Preso = static_cast<float>(Num(R, TEXT("preso")));
	Resta = Int(R, TEXT("resta"));
	Quedas = R.IsValid() ? Int(R, TEXT("quedas")) : -1;

	const FObj Risco = Sub(R, TEXT("risco"));
	const FString Antes = Fase;
	Fase = Txt(Risco, TEXT("fase"));
	bEmVoce = Sim(Risco, TEXT("em_voce"));
	if (!Fase.IsEmpty())
	{
		De = PontoDoCampo(Risco, TEXT("de"));
		Ate = PontoDoCampo(Risco, TEXT("ate"));
		Falta = static_cast<float>(Num(Risco, TEXT("falta")));
		Aviso = FMath::Max(0.1f, static_cast<float>(Num(Risco, TEXT("aviso"))));
		Livre = static_cast<float>(Num(Risco, TEXT("livre"))) * 100.f;
		if (Antes.IsEmpty())
		{
			DeVisto = De;
			AteVisto = Ate;
			Acendeu = 0.f;
		}
	}

	// os riscos só se refazem quando mudam: são sempre os mesmos enquanto ele não muda de lugar
	TArray<TArray<double>> Quais;
	FString Estes;
	const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
	if (R.IsValid() && R->TryGetArrayField(TEXT("riscos"), V) && V)
		for (const TSharedPtr<FJsonValue>& Um : *V)
		{
			const TArray<double> Q = Numeros(Um);
			if (Q.Num() < 4) continue;
			Quais.Add(Q);
			Estes += FString::Printf(TEXT("%.1f %.1f;"), Q[0], Q[3]);
		}
	const bool bVelhos = Sim(R, TEXT("velhos"));
	if (bVelhos) Estes += TEXT("velhos");
	if (Estes == Desenhados) return;
	if (Quais.Num() > 0 && SemChao(Mundo::DoServidor(Quais[0][0], Quais[0][1]))) return;
	Desenhados = Estes;
	Riscar(Quais, bVelhos);
}

bool ARiscaChao::SemChao(const FVector& Onde)
{
	if (Mundo::NoChao(GetWorld(), Onde).Z != 0.0 || Esperas >= 60) return false;
	++Esperas;
	return true;
}

void ARiscaChao::Riscar(const TArray<TArray<double>>& Quais, bool bVelhos)
{
	for (UStaticMeshComponent* C : Sulcos) if (C) C->DestroyComponent();
	Sulcos.Reset();
	const FLinearColor Cor = bVelhos ? FLinearColor(0.055f, 0.070f, 0.030f) : FLinearColor(0.030f, 0.016f, 0.010f);      // o mato cobre os velhos
	for (const TArray<double>& Q : Quais)
	{
		const FVector A = Mundo::DoServidor(Q[0], Q[1]), B = Mundo::DoServidor(Q[2], Q[3]);
		const double Tudo = FVector::Dist2D(A, B);
		const int32 Quantos = FMath::Clamp(FMath::CeilToInt32(Tudo / PedacoDoSulco), 1, 14);
		FVector Aqui = Mundo::NoChao(GetWorld(), A);
		for (int32 i = 1; i <= Quantos; ++i)
		{
			const FVector Ali = Mundo::NoChao(GetWorld(), A + (B - A) * (static_cast<double>(i) / Quantos));
			const FVector Vai = Ali - Aqui;
			UStaticMeshComponent* C = ACinzal::Peca(this, Raiz, UmCubo, Cor, (Aqui + Ali) * 0.5 + FVector(0.0, 0.0, 1.0), Vai.Rotation(), FVector(Vai.Size() + 6.0, 20.0, 7.0));
			C->SetCastShadow(false);
			Sulcos.Add(C);
			Aqui = Ali;
		}
	}
}

void ARiscaChao::PorAPedra(const FVector& Onde)
{
	if (Pedra.Num() > 0 || SemChao(Onde)) return;
	const FVector Pe = Mundo::NoChao(GetWorld(), Onde);
	const FLinearColor Cor(0.20f, 0.17f, 0.15f);
	// duas metades, com o corte liso entre elas e o risco passando pelo meio
	Pedra.Add(ACinzal::Peca(this, Raiz, UmCubo, Cor, Pe + FVector(0.0, 62.0, 42.0), FRotator(0.0, 0.0, 9.0), FVector(150.0, 96.0, 118.0)));
	Pedra.Add(ACinzal::Peca(this, Raiz, UmCubo, Cor, Pe + FVector(6.0, -60.0, 36.0), FRotator(0.0, 0.0, -12.0), FVector(138.0, 90.0, 104.0)));
	Pedra.Add(ACinzal::Peca(this, Raiz, UmCubo, FLinearColor(0.030f, 0.016f, 0.010f), Pe + FVector(0.0, 0.0, 1.0), FRotator::ZeroRotator, FVector(900.0, 20.0, 7.0)));
}

bool ARiscaChao::PontaDoFogo(FVector& Onde) const
{
	if (Fase.IsEmpty()) return false;
	Onde = Fase == TEXT("corre") ? DeVisto : DeVisto + (AteVisto - DeVisto) * static_cast<double>(FMath::Clamp(Acendeu / CorreEm, 0.f, 1.f));
	Onde = Mundo::NoChao(GetWorld(), Onde) + FVector(0.0, 0.0, 14.0);
	return true;
}

void ARiscaChao::PorALamina(AActor* Dono, USceneComponent* Corpo, TArray<TObjectPtr<UStaticMeshComponent>>& Pecas)
{
	if (Pecas.Num() > 0) return;
	const FLinearColor Aco(0.42f, 0.45f, 0.50f), Escuro(0.07f, 0.055f, 0.05f), Ferida(0.10f, 0.02f, 0.015f);
	// cravada no alto do lombo, atravessa para trás e arrasta a ponta quebrada no chão: é ela que risca
	const FVector Cabo(12.0, 30.0, 262.0), Ponta(-252.0, 52.0, 5.0), Vai = Ponta - Cabo;
	const FRotator Giro = Vai.Rotation();
	const FVector Rumo = Vai.GetSafeNormal();
	const double Inteira = Vai.Size();
	Pecas.Add(ACinzal::Peca(Dono, Corpo, UmCubo, Aco, Cabo + Vai * 0.58, Giro, FVector(Inteira * 0.84, 4.0, 25.0)));
	Pecas.Add(ACinzal::Peca(Dono, Corpo, UmCubo, Escuro, Cabo + Rumo * (Inteira * 0.15), Giro, FVector(9.0, 12.0, 66.0)));      // a guarda
	Pecas.Add(ACinzal::Peca(Dono, Corpo, UmCubo, Escuro, Cabo + Rumo * (Inteira * 0.06), Giro, FVector(Inteira * 0.16, 9.0, 10.0)));      // o cabo
	Pecas.Add(ACinzal::Peca(Dono, Corpo, TEXT("/Engine/BasicShapes/Sphere.Sphere"), Ferida, Cabo + Rumo * (Inteira * 0.34), FRotator::ZeroRotator, FVector(70.0, 46.0, 40.0)));      // o lombo que cresceu em volta
}

void ARiscaChao::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Preso = FMath::Max(0.f, Preso - DeltaSeconds);
	if (Fase.IsEmpty())
	{
		for (UStaticMeshComponent* C : Fogo) if (C && C->IsVisible()) C->SetVisibility(false);
		if (Luz && Luz->IsVisible()) Luz->SetVisibility(false);
		return;
	}
	if (Fogo.Num() == 0)
	{
		UMaterialInterface* Brasa = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_clarao.M_clarao"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		for (int32 i = 0; i < PedacosDeFogo; ++i)
		{
			UStaticMeshComponent* C = ACinzal::Peca(this, Raiz, UmCubo, FLinearColor(1.f, 0.35f, 0.05f), FVector::ZeroVector, FRotator::ZeroRotator, FVector(100.0));
			C->SetCastShadow(false);
			UMaterialInstanceDynamic* T = Brasa ? UMaterialInstanceDynamic::Create(Brasa, C) : nullptr;
			if (T) C->SetMaterial(0, T);
			Fogo.Add(C);
			Chamas.Add(T);
		}
		Luz = NewObject<UPointLightComponent>(this);
		Luz->SetupAttachment(Raiz);
		Luz->RegisterComponent();
		Luz->SetLightColor(FLinearColor(1.f, 0.42f, 0.10f));
		Luz->SetAttenuationRadius(900.f);
		Luz->SetCastShadows(false);
	}
	// as notícias chegam dez vezes por segundo: entre uma e outra, a linha desliza até onde deve estar
	Acendeu += DeltaSeconds;
	Falta = FMath::Max(0.f, Falta - DeltaSeconds);
	const double Segue = 1.0 - FMath::Exp(-14.0 * static_cast<double>(DeltaSeconds));
	DeVisto += (De - DeVisto) * Segue;
	AteVisto += (Ate - AteVisto) * Segue;
	const bool bCorre = Fase == TEXT("corre");
	const double Tudo = FVector::Dist2D(DeVisto, AteVisto), Vista = bCorre ? Tudo : Tudo * static_cast<double>(FMath::Clamp(Acendeu / CorreEm, 0.f, 1.f));
	const FVector Rumo = Tudo > 1.0 ? (AteVisto - DeVisto) / Tudo : FVector(1.0, 0.0, 0.0);
	const float Pulsa = 0.75f + 0.25f * FMath::Sin(static_cast<float>(GetWorld()->GetTimeSeconds()) * 16.f);
	for (int32 i = 0; i < Fogo.Num(); ++i)
	{
		UStaticMeshComponent* C = Fogo[i];
		const double Meio = (static_cast<double>(i) + 0.5) * TamanhoDoPedaco;
		const bool bVe = Meio < Vista;
		if (C->IsVisible() != bVe) C->SetVisibility(bVe);
		if (!bVe) continue;
		const FVector A = Mundo::NoChao(GetWorld(), DeVisto + Rumo * (Meio - TamanhoDoPedaco * 0.5)), B = Mundo::NoChao(GetWorld(), DeVisto + Rumo * (Meio + TamanhoDoPedaco * 0.5));
		// o começo, em que ele ainda não embalou, fica estreito e frio: é para lá que se corre
		const bool bLivre = Meio < static_cast<double>(Livre);
		C->SetWorldLocationAndRotation((A + B) * 0.5 + FVector(0.0, 0.0, 4.0), (B - A).Rotation());
		C->SetWorldScale3D(FVector((TamanhoDoPedaco + 4.0) / 100.0, bLivre ? 0.16 : 0.62, 0.07));
		if (UMaterialInstanceDynamic* T = Chamas[i])
		{
			T->SetVectorParameterValue(FName("Cor"), bLivre ? FLinearColor(0.30f, 0.62f, 1.f) : FLinearColor(1.f, 0.30f, 0.04f));
			T->SetScalarParameterValue(FName("Forca"), (bLivre ? 0.9f : 2.6f) * Pulsa);
		}
	}
	FVector Ponta;
	PontaDoFogo(Ponta);
	Luz->SetVisibility(true);
	Luz->SetWorldLocation(Ponta + FVector(0.0, 0.0, 70.0));
	Luz->SetIntensity(9000.f * Pulsa);
}
