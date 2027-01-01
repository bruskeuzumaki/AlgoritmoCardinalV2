#include "Fundo.h"
#include "Sinal.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	constexpr int32 MaximoDePancadas = 20;
	constexpr int32 MaximoDePesos = 3;

	FVector LugarDe(const TSharedPtr<FJsonValue>& V)
	{
		const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
		if (!V.IsValid() || !V->TryGetArray(P) || !P || P->Num() < 2) return FVector::ZeroVector;
		return Mundo::DoServidor((*P)[0]->AsNumber(), (*P)[1]->AsNumber());
	}

	TArray<TSharedPtr<FJsonValue>> Itens(const FObj& O, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		return O.IsValid() && O->TryGetArrayField(Campo, V) && V ? *V : TArray<TSharedPtr<FJsonValue>>();
	}

	FVector LugarEm(const FObj& O, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>> V = Itens(O, Campo);
		return V.Num() >= 2 ? Mundo::DoServidor(V[0]->AsNumber(), V[1]->AsNumber()) : FVector::ZeroVector;
	}
}

AFundo::AFundo()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
}

UStaticMeshComponent* AFundo::Peca(const TCHAR* Modelo, const FVector& Onde, bool bSolida)
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Cena/Modelos/%s.%s"), Modelo, Modelo), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!M) UE_LOG(LogTemp, Warning, TEXT("Cardinal: não achei o modelo %s. Feche e abra o projeto pelo atualizar.bat."), Modelo);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetStaticMesh(M);
	C->SetupAttachment(Raiz);
	C->RegisterComponent();
	C->SetWorldLocation(Onde);
	if (bSolida) Mundo::Solidificar(C);
	else C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	return C;
}

UPointLightComponent* AFundo::Luz(const FVector& Onde, const FLinearColor& Cor, float Forca, float Alcance_)
{
	UPointLightComponent* L = NewObject<UPointLightComponent>(this);
	L->SetupAttachment(Raiz);
	L->RegisterComponent();
	L->SetWorldLocation(Onde);
	L->SetLightColor(Cor);
	L->SetAttenuationRadius(Alcance_);
	L->SetIntensity(Forca);
	L->SetCastShadows(false);
	return L;
}

void AFundo::PorAPedreira(const FVector& Onde, bool bAberta)
{
	const FVector Chao = Mundo::NoChao(GetWorld(), Onde);
	const bool bNova = !bTemPedreira;
	bTemPedreira = true;
	Pedreira = Chao;
	if (!Descida)
	{
		Descida = Peca(TEXT("descida"), Chao, false);
		Bloco = Peca(TEXT("bloco_da_corda"), Chao, false);
	}
	AlvoDoBloco = bAberta ? 520.f : 0.f;
	if (bNova) AlturaDoBloco = AlvoDoBloco;             // quem chega depois já o encontra no alto
	Descida->SetWorldLocation(Chao);
	Bloco->SetWorldLocation(Chao + FVector(0.0, 0.0, AlturaDoBloco));
}

void AFundo::Abrir(const FObj& Planta)
{
	bDentro = Planta.IsValid();
	if (bDentro && !bMontado)
	{
		bMontado = true;
		const FVector Centro = Mundo::DoServidor(0.0, 0.0);
		for (const TCHAR* Nome : {TEXT("salao_do_fundo"), TEXT("salao_do_fundo_teto")})
		{
			UStaticMeshComponent* C = Peca(Nome, Centro, Pecas.Num() == 0);        // o teto a câmera atravessa
			C->bCastShadowAsTwoSided = true;
			C->MarkRenderStateDirty();
			Pecas.Add(C);
		}
		for (const TSharedPtr<FJsonValue>& V : Itens(Planta, TEXT("salas")))
		{
			const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
			if (V->TryGetArray(P) && P && P->Num() == 4) Salas.Add(FVector4((*P)[0]->AsNumber(), (*P)[1]->AsNumber(), (*P)[2]->AsNumber(), (*P)[3]->AsNumber()));
		}
		for (const TSharedPtr<FJsonValue>& V : Itens(Planta, TEXT("abrigos")))
		{
			const FVector Onde = LugarDe(V);
			Abrigos.Add(Peca(TEXT("abrigo"), Onde, true));
			Escombros.Add(Peca(TEXT("escombro"), Onde, false));
			LuzesDosAbrigos.Add(Luz(Onde + FVector(0.0, 0.0, 470.0), FLinearColor(1.f, 0.78f, 0.35f), 9000.f, 700.f));
		}
		// enquanto ele luta, uma laje tapa o corredor: quem está fora não entra, e quem entrou não foge
		OndePassa = Mundo::DoServidor(0.0, Num(Planta, TEXT("passagem")));
		Passagem = Peca(TEXT("porta_de_pedra"), OndePassa, true);
		for (const FObj& U : Lista(Planta, TEXT("correntes")))
		{
			const int32 Qual = Correntes.AddDefaulted();
			Correntes[Qual].Id = Txt(U, TEXT("id"));
			Correntes[Qual].Onde = LugarEm(U, TEXT("pos"));
			Correntes[Qual].Peca = Peca(TEXT("corrente_do_teto"), Correntes[Qual].Onde, false);
		}
		for (const TSharedPtr<FJsonValue>& V : Itens(Planta, TEXT("luzes"))) Luzes.Add(Luz(LugarDe(V) + FVector(0.0, 0.0, 230.0), FLinearColor(0.45f, 0.7f, 1.f), 11000.f, 2000.f));
		Luzes.Add(Luz(Mundo::DoServidor(0.0, 33.0) + FVector(0.0, 0.0, 950.0), FLinearColor(0.75f, 0.85f, 1.f), 26000.f, 3600.f));
		UMaterialInterface* Rubra = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_ameaca.M_ameaca"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		for (int32 i = 0; i < MaximoDePancadas; ++i)
			for (TArray<TObjectPtr<UStaticMeshComponent>>* Quais : {&Bordas, &Miolos})
			{
				UStaticMeshComponent* C = Peca(TEXT("anel"), Centro, false);
				if (Rubra) C->SetMaterial(0, Rubra);
				C->SetCastShadow(false);
				Quais->Add(C);
			}
		// o peso: aqui o anel é dourado, porque é para entrar, e não para sair
		for (int32 i = 0; i < MaximoDePesos; ++i)
		{
			UStaticMeshComponent* C = Peca(TEXT("anel"), Centro, false);
			C->SetCastShadow(false);
			Circulos.Add(C);
			Caindo.Add(Peca(TEXT("bloco_da_corda"), Centro, false));
		}
	}
	if (bDentro) Saida = LugarEm(Planta, TEXT("saida"));
	for (const TArray<TObjectPtr<UStaticMeshComponent>>* Quais : {&Pecas, &Abrigos})
		for (UStaticMeshComponent* C : *Quais) C->SetVisibility(bDentro);
	for (const TArray<TObjectPtr<UStaticMeshComponent>>* Quais : {&Escombros, &Bordas, &Miolos, &Circulos, &Caindo})
		for (UStaticMeshComponent* C : *Quais) C->SetVisibility(false);
	for (UStaticMeshComponent* C : Abrigos) C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	for (UPointLightComponent* L : Luzes) L->SetVisibility(bDentro);
	for (UPointLightComponent* L : LuzesDosAbrigos) L->SetVisibility(false);
	for (FCorrenteDoTeto& C : Correntes) C.Peca->SetVisibility(bDentro);
	bLuta = bVencido = bEco = bFechada = false;
	Fechando = 0.f;
	if (Passagem)
	{
		Passagem->SetVisibility(bDentro);
		Passagem->SetWorldLocation(OndePassa - FVector(0.0, 0.0, 440.0));
	}
	Barulho = Tapando = Exausto = Mudando = AvisoDoPedido = Pedido = Grito = Peso = 0.f;
	Embaixo.Reset();
}

void AFundo::Receber(const FObj& G)
{
	if (!bDentro || !G.IsValid()) return;
	const auto Segundos = [](const FObj& O, const TCHAR* Campo) { return static_cast<float>(Num(O, Campo)); };
	Fase = FMath::Clamp(Int(G, TEXT("fase")), 1, 3);
	Vida = Segundos(G, TEXT("vida"));
	Barulho = Segundos(G, TEXT("barulho"));
	Ouve = Segundos(G, TEXT("ouve"));
	Tapando = Segundos(G, TEXT("tapando"));
	Exausto = Segundos(G, TEXT("exausto"));
	Mudando = Segundos(G, TEXT("mudando"));
	const FObj P = Sub(G, TEXT("pedido")), Gr = Sub(G, TEXT("grito"));
	AvisoDoPedido = Segundos(P, TEXT("aviso"));
	Pedido = Segundos(P, TEXT("resta"));
	Grito = Segundos(Gr, TEXT("resta"));
	DuracaoDoGrito = FMath::Max(0.1f, Segundos(Gr, TEXT("total")));
	bLuta = Sim(G, TEXT("luta"));
	bVencido = Sim(G, TEXT("vencido"));
	bEco = Sim(G, TEXT("eco"));
	bFechada = Sim(G, TEXT("fechada"));

	const TArray<TSharedPtr<FJsonValue>> DePe = Itens(G, TEXT("abrigos"));
	for (int32 i = 0; i < FMath::Min(DePe.Num(), Abrigos.Num()); ++i)
	{
		const bool bInteiro = DePe[i]->AsBool();
		// na hora do grito, cada pedra que ainda serve se acende por cima
		LuzesDosAbrigos[i]->SetVisibility(bInteiro && Grito > 0.f);
		if (Abrigos[i]->IsVisible() == bInteiro) continue;
		Abrigos[i]->SetVisibility(bInteiro);
		Abrigos[i]->SetCollisionEnabled(bInteiro ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		Escombros[i]->SetVisibility(!bInteiro);
	}
	for (const FObj& U : Lista(G, TEXT("correntes")))
	{
		const FString Id = Txt(U, TEXT("id"));
		if (FCorrenteDoTeto* C = Correntes.FindByPredicate([&Id](const FCorrenteDoTeto& Q) { return Q.Id == Id; })) C->bPronta = Sim(U, TEXT("pronta"));
	}
	Quantos = Int(G, TEXT("quantos"));
	Tamanho = Int(G, TEXT("tamanho"));
	const FObj Pe = Sub(G, TEXT("peso"));
	const TArray<FObj> Lugares = Lista(Pe, TEXT("lugares"));
	Peso = Segundos(Pe, TEXT("resta"));
	DuracaoDoPeso = FMath::Max(0.1f, Segundos(Pe, TEXT("total")));
	Maos = FMath::Max(1, Int(Pe, TEXT("precisa")));
	Embaixo.Reset();
	for (int32 i = 0; i < Circulos.Num(); ++i)
	{
		const bool bTem = Peso > 0.f && i < Lugares.Num();
		Circulos[i]->SetVisibility(bTem);
		Caindo[i]->SetVisibility(bTem);
		if (!bTem) continue;
		Embaixo.Add(Int(Lugares[i], TEXT("ha")));
		const double Raio = Num(Pe, TEXT("raio")) / 1.05;
		const FVector Onde = LugarEm(Lugares[i], TEXT("pos"));
		Circulos[i]->SetWorldLocation(Onde);
		Circulos[i]->SetWorldScale3D(FVector(Raio, Raio, 1.8));
		Caindo[i]->SetWorldLocation(Onde + FVector(0.0, 0.0, 260.0 + 620.0 * Peso / DuracaoDoPeso));
	}
	const TArray<FObj> Pancadas = Lista(G, TEXT("pancadas"));
	for (int32 i = 0; i < Bordas.Num(); ++i)
	{
		const bool bTem = i < Pancadas.Num();
		Bordas[i]->SetVisibility(bTem);
		Miolos[i]->SetVisibility(bTem);
		if (!bTem) continue;
		// como no Depósito: a borda diz de onde sair, e o anel de dentro cresce até encostar nela
		const double Raio = Num(Pancadas[i], TEXT("raio")) / 1.05;
		const double Falta = FMath::Clamp(Num(Pancadas[i], TEXT("resta")) / FMath::Max(0.1, Num(Pancadas[i], TEXT("total"))), 0.0, 1.0);
		const FVector Onde = LugarEm(Pancadas[i], TEXT("pos"));
		Bordas[i]->SetWorldLocation(Onde);
		Bordas[i]->SetWorldScale3D(FVector(Raio, Raio, 1.6));
		Miolos[i]->SetWorldLocation(Onde);
		Miolos[i]->SetWorldScale3D(FVector(FMath::Max(0.1, Raio * (1.0 - Falta)), FMath::Max(0.1, Raio * (1.0 - Falta)), 1.2));
	}
}

FString AFundo::AoAlcance(const FVector& Onde) const
{
	if (bDentro && !bVencido)
		for (const FCorrenteDoTeto& C : Correntes)
			if (C.bPronta && FVector::Dist2D(C.Onde, Onde) < 300.0) return C.Id;
	return FString();
}

void AFundo::Sinais(const FVector& Aqui, double Ate, TArray<FSinal>& Achados) const
{
	if (!bDentro || bVencido) return;
	const FString NaMao = AoAlcance(Aqui);
	for (const FCorrenteDoTeto& C : Correntes)
	{
		if (!C.bPronta || FVector::Dist2D(C.Onde, Aqui) > Ate) continue;
		FSinal& Um = Achados.AddDefaulted_GetRef();
		Um.Nome = TEXT("Corrente");
		Um.Onde = FVector(C.Onde.X, C.Onde.Y, Aqui.Z + 130.0);
		Um.Pontos = FSinal::Volume(FVector(C.Onde.X, C.Onde.Y, Aqui.Z + 20.0), FVector(45.0, 45.0, 120.0));
		Um.bNaMao = C.Id == NaMao;
		Um.bDeLuta = true;
	}
}

void AFundo::Balancar(const FString& Corrente)
{
	for (FCorrenteDoTeto& C : Correntes) if (C.Id == Corrente) C.Balanco = 1.f;
}

void AFundo::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Bloco && !FMath::IsNearlyEqual(AlturaDoBloco, AlvoDoBloco, 0.5f))
	{
		AlturaDoBloco = FMath::FInterpConstantTo(AlturaDoBloco, AlvoDoBloco, DeltaSeconds, 45.f);      // devagar, como quem tem medo
		Bloco->SetWorldLocation(Pedreira + FVector(0.0, 0.0, AlturaDoBloco));
	}
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (Bloco && AlturaDoBloco > 10.f) Bloco->SetWorldRotation(FRotator(0.f, 4.f * FMath::Sin(T * 0.4f), 0.f));
	if (!bDentro) return;
	// entre um retrato e outro, os relógios andam sozinhos
	for (float* R : {&Tapando, &Exausto, &Mudando, &AvisoDoPedido, &Pedido, &Grito, &Peso}) *R = FMath::Max(0.f, *R - DeltaSeconds);
	for (UStaticMeshComponent* C : Caindo)
		if (C->IsVisible()) C->SetWorldLocation(FVector(C->GetComponentLocation().X, C->GetComponentLocation().Y, 260.0 + 620.0 * Peso / DuracaoDoPeso));
	const float Antes = Fechando;
	Fechando = FMath::Clamp(Fechando + (bFechada ? DeltaSeconds : -DeltaSeconds) / 0.9f, 0.f, 1.f);
	if (Passagem && Antes != Fechando) Passagem->SetWorldLocation(OndePassa - FVector(0.0, 0.0, 440.0 * (1.0 - Fechando)));
	for (FCorrenteDoTeto& C : Correntes)
	{
		C.Balanco = FMath::Max(0.f, C.Balanco - DeltaSeconds * 0.22f);
		C.Peca->SetWorldRotation(FRotator(0.f, 0.f, 1.2f * C.Balanco * FMath::Sin(T * 5.f)));
	}
}
