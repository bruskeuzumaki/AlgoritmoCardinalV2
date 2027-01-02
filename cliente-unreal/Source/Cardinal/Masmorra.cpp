#include "Masmorra.h"
#include "Cinzal.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Sinal.h"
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
	/** Quanto se pode estar longe do meio do campo de luz para sair por ele; o anel no chão tem este tamanho. */
	constexpr double RaioDoCampo = 220.0;
	/** [x, z] da planta -> o lugar dela no Unreal. */
	FVector Ponto(const TSharedPtr<FJsonValue>& V)
	{
		const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
		if (!V.IsValid() || !V->TryGetArray(P) || !P || P->Num() < 2) return FVector::ZeroVector;
		return Mundo::DoServidor((*P)[0]->AsNumber(), (*P)[1]->AsNumber());
	}

	TArray<TSharedPtr<FJsonValue>> Valores(const FObj& O, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		return O.IsValid() && O->TryGetArrayField(Campo, V) && V ? *V : TArray<TSharedPtr<FJsonValue>>();
	}

	FVector PontoDe(const FObj& O, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>> V = Valores(O, Campo);
		return V.Num() >= 2 ? Mundo::DoServidor(V[0]->AsNumber(), V[1]->AsNumber()) : FVector::ZeroVector;
	}
}

AMasmorra::AMasmorra()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
}

void AMasmorra::BeginPlay()
{
	Super::BeginPlay();
}

UStaticMeshComponent* AMasmorra::Peca(const TCHAR* Modelo, const FVector& Onde, bool bSolida)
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

void AMasmorra::PorABoca(const FVector& Onde)
{
	bTemBoca = true;
	Entrada = Onde;
	if (Boca) return;
	// o modelo abre para o sul; aqui ele olha para o oeste, de onde vem quem sai da vila
	Boca = Peca(TEXT("boca"), Mundo::NoChao(GetWorld(), Onde + FVector(130.0, 0.0, 0.0)) - FVector(0.0, 0.0, 15.0), true);
	Boca->SetWorldRotation(FRotator(0.f, 90.f, 0.f));
	UPointLightComponent* L = NewObject<UPointLightComponent>(this);
	L->SetupAttachment(Raiz);
	L->RegisterComponent();
	L->SetWorldLocation(Boca->GetComponentLocation() + FVector(-90.0, 0.0, 290.0));
	L->SetLightColor(FLinearColor(1.f, 0.42f, 0.12f));
	L->SetAttenuationRadius(900.f);
	L->SetIntensity(5000.f);
	L->SetCastShadows(false);
}

void AMasmorra::Abrir(const FObj& Planta)
{
	bDentro = Planta.IsValid();
	if (bDentro && !bMontada)
	{
		bMontada = true;
		const FVector Centro = Mundo::DoServidor(0.0, 0.0);
		UStaticMeshComponent* Casca = Peca(TEXT("masmorra"), Centro, true);
		Casca->bCastShadowAsTwoSided = true;
		Casca->MarkRenderStateDirty();
		Pecas.Add(Casca);
		UStaticMeshComponent* Teto = Peca(TEXT("masmorra_teto"), Centro, false);
		Teto->bCastShadowAsTwoSided = true;
		Teto->MarkRenderStateDirty();
		Pecas.Add(Teto);
		for (const TSharedPtr<FJsonValue>& V : Valores(Planta, TEXT("salas")))
		{
			const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
			if (V->TryGetArray(P) && P && P->Num() == 4) Salas.Add(FVector4((*P)[0]->AsNumber(), (*P)[1]->AsNumber(), (*P)[2]->AsNumber(), (*P)[3]->AsNumber()));
		}
		for (const TSharedPtr<FJsonValue>& V : Valores(Planta, TEXT("portas")))
		{
			Portas.Add(Peca(TEXT("porta_de_pedra"), Ponto(V), true));
			Abertura.Add(0.f);
		}
		for (const TSharedPtr<FJsonValue>& V : Valores(Planta, TEXT("colunas")))
		{
			Colunas.Add(Peca(TEXT("coluna_de_minerio"), Ponto(V), true));
			Escombros.Add(Peca(TEXT("escombro"), Ponto(V), false));
		}
		for (const TSharedPtr<FJsonValue>& V : Valores(Planta, TEXT("luzes")))
		{
			UPointLightComponent* L = NewObject<UPointLightComponent>(this);
			L->SetupAttachment(Raiz);
			L->RegisterComponent();
			L->SetWorldLocation(Ponto(V) + FVector(0.0, 0.0, 210.0));
			L->SetLightColor(FLinearColor(1.f, 0.45f, 0.16f));
			L->SetAttenuationRadius(1900.f);
			L->SetCastShadows(false);
			const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
			if (V->TryGetArray(P) && P && P->Num() >= 2 && (*P)[1]->AsNumber() > 66.0) DoSalao.Add(Luzes.Num());
			Luzes.Add(L);
		}
		OndeGongo = PontoDe(Planta, TEXT("gongo"));
		Gongo = Peca(TEXT("gongo"), OndeGongo, true);
		UStaticMesh* Aro = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/anel.anel"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		UMaterialInterface* Rubra = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_ameaca.M_ameaca"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		for (int32 i = 0; i < 4; ++i)
			for (TArray<TObjectPtr<UStaticMeshComponent>>* Lista_ : {&Bordas, &Miolos})
			{
				UStaticMeshComponent* C = Peca(TEXT("anel"), Centro, false);
				C->SetStaticMesh(Aro);
				if (Rubra) C->SetMaterial(0, Rubra);
				C->SetCastShadow(false);
				Lista_->Add(C);
			}
		// o lugar seguro: anel dourado, porque é para entrar, e não para sair
		for (int32 i = 0; i < Colunas.Num(); ++i)
		{
			UStaticMeshComponent* C = Peca(TEXT("anel"), Centro, false);
			C->SetCastShadow(false);
			Refugios.Add(C);
		}
		// a saída do fundo: só se acende com o capataz resolvido
		UStaticMeshComponent* Roda = Peca(TEXT("anel"), Centro, false);
		Roda->SetCastShadow(false);
		Campo.Add(Roda);
		UMaterialInterface* Luz = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_clarao.M_clarao"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		for (int32 i = 0; Luz && i < 2; ++i)
		{
			UStaticMeshComponent* Facho = ACinzal::Peca(this, Raiz, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), FLinearColor::White, FVector::ZeroVector, FRotator::ZeroRotator, FVector(100.0));
			UMaterialInstanceDynamic* Tinta = UMaterialInstanceDynamic::Create(Luz, Facho);
			Tinta->SetVectorParameterValue(FName("Cor"), FLinearColor(1.f, 0.86f, 0.58f));
			Tinta->SetScalarParameterValue(FName("Forca"), i == 0 ? 0.016f : 0.030f);
			Facho->SetMaterial(0, Tinta);
			Facho->SetCastShadow(false);
			Campo.Add(Facho);
		}
		LuzDoCampo = NewObject<UPointLightComponent>(this);
		LuzDoCampo->SetupAttachment(Raiz);
		LuzDoCampo->RegisterComponent();
		LuzDoCampo->SetLightColor(FLinearColor(1.f, 0.86f, 0.62f));
		LuzDoCampo->SetAttenuationRadius(1100.f);
		LuzDoCampo->SetCastShadows(false);
	}
	if (bDentro)
	{
		Saida = PontoDe(Planta, TEXT("saida"));
		Fundo = PontoDe(Planta, TEXT("fundo"));
	}
	for (const TArray<TObjectPtr<UStaticMeshComponent>>* Quais : {&Pecas, &Portas, &Colunas})
		for (UStaticMeshComponent* C : *Quais) C->SetVisibility(bDentro);
	for (const TArray<TObjectPtr<UStaticMeshComponent>>* Quais : {&Escombros, &Bordas, &Miolos, &Refugios, &Martelo, &Campo})
		for (UStaticMeshComponent* C : *Quais) C->SetVisibility(false);
	for (UPointLightComponent* L : Luzes) L->SetVisibility(bDentro);
	if (Gongo) Gongo->SetVisibility(bDentro);
	if (LuzDoCampo) LuzDoCampo->SetVisibility(false);
	if (LuzDoMartelo) LuzDoMartelo->SetVisibility(false);
	CampoCresce = 0.f;
	bFaltaVer = false;
	for (FPlacaDePedra& P : Placas)
	{
		P.Base->SetVisibility(bDentro);
		P.Sinal->SetVisibility(bDentro);
	}
	for (float& A : Abertura) A = 0.f;
	Racha = ContaResta = 0.f;
	bNoAbrigo = false;
	Fazer.Empty();
	bPortaDoMinerio = bPortaDasMedidas = bVencida = false;
}

void AMasmorra::Receber(const FObj& M)
{
	if (!bDentro || !M.IsValid()) return;
	const TArray<FObj> P = Lista(M, TEXT("portas"));
	bPortaDoMinerio = P.Num() > 0 && Sim(P[0], TEXT("aberta"));
	bPortaDasMedidas = P.Num() > 1 && Sim(P[1], TEXT("aberta"));
	bVencida = Sim(M, TEXT("vencida"));
	Restam = Int(M, TEXT("restam"));
	Racha = static_cast<float>(Num(M, TEXT("rachada")));
	Inscricao = Txt(M, TEXT("inscricao"));
	Fazer = Txt(M, TEXT("fazer"));
	bFaltaVer = Sim(M, TEXT("falta_ver"));
	if (bVencida && Martelo.Num() == 0 && Valores(M, TEXT("martelo")).Num() >= 2)
	{
		// o martelo do ferreiro, de pé contra a parede do fundo, com a cabeça no chão
		const FLinearColor Ferro(0.10f, 0.10f, 0.11f);
		const FLinearColor Madeira(0.16f, 0.085f, 0.04f);
		const FVector Ali = PontoDe(M, TEXT("martelo"));
		Martelo.Add(ACinzal::Peca(this, Raiz, TEXT("/Engine/BasicShapes/Cube.Cube"), Ferro, FVector::ZeroVector, FRotator::ZeroRotator, FVector(24.0, 44.0, 24.0)));
		Martelo.Add(ACinzal::Peca(this, Raiz, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), Madeira, FVector::ZeroVector, FRotator::ZeroRotator, FVector(7.0, 7.0, 92.0)));
		Martelo[0]->SetWorldLocation(Ali + FVector(0.0, 0.0, 12.0));
		Martelo[1]->SetWorldLocation(Ali + FVector(0.0, 0.0, 66.0));
		LuzDoMartelo = NewObject<UPointLightComponent>(this);
		LuzDoMartelo->SetupAttachment(Raiz);
		LuzDoMartelo->RegisterComponent();
		LuzDoMartelo->SetWorldLocation(Ali + FVector(-70.0, 0.0, 170.0));
		LuzDoMartelo->SetLightColor(FLinearColor(0.62f, 0.80f, 1.f));
		LuzDoMartelo->SetAttenuationRadius(420.f);
		LuzDoMartelo->SetIntensity(3500.f);
		LuzDoMartelo->SetCastShadows(false);
	}
	for (UStaticMeshComponent* C : Martelo) C->SetVisibility(bVencida);
	if (LuzDoMartelo) LuzDoMartelo->SetVisibility(bVencida && bFaltaVer);      // depois de visto, não chama mais
	for (UStaticMeshComponent* C : Campo) C->SetVisibility(bVencida);
	if (LuzDoCampo) LuzDoCampo->SetVisibility(bVencida);

	const FObj Conta = Sub(M, TEXT("conta"));
	ContaResta = static_cast<float>(Num(Conta, TEXT("resta")));
	ContaTotal = FMath::Max(0.1f, static_cast<float>(Num(Conta, TEXT("total"))));
	bNoAbrigo = Sim(Conta, TEXT("seguro"));
	const TArray<TSharedPtr<FJsonValue>> Seguros = Valores(Conta, TEXT("abrigos"));
	for (int32 i = 0; i < Refugios.Num(); ++i)
	{
		const bool bTem = ContaResta > 0.f && i < Seguros.Num();
		Refugios[i]->SetVisibility(bTem);
		if (!bTem) continue;
		const double Raio = Num(Conta, TEXT("raio")) / 1.05;
		Refugios[i]->SetWorldLocation(Ponto(Seguros[i]));
		Refugios[i]->SetWorldScale3D(FVector(Raio, Raio, 1.8));
	}

	const TArray<TSharedPtr<FJsonValue>> Inteiras = Valores(M, TEXT("colunas"));
	for (int32 i = 0; i < FMath::Min(Inteiras.Num(), Colunas.Num()); ++i)
	{
		const bool bInteira = Inteiras[i]->AsBool();
		if (Colunas[i]->IsVisible() == bInteira) continue;
		Colunas[i]->SetVisibility(bInteira);
		Colunas[i]->SetCollisionEnabled(bInteira ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		Escombros[i]->SetVisibility(!bInteira);
	}

	for (const FObj& U : Lista(M, TEXT("placas")))
	{
		const FString Palavra = Txt(U, TEXT("palavra"));
		FPlacaDePedra* Esta = Placas.FindByPredicate([&Palavra](const FPlacaDePedra& Q) { return Q.Palavra == Palavra; });
		if (!Esta)
		{
			const int32 Qual = Placas.AddDefaulted();
			Esta = &Placas[Qual];
			Esta->Palavra = Palavra;
			Esta->Onde = PontoDe(U, TEXT("pos"));
			Esta->Base = Peca(TEXT("placa"), Esta->Onde, true);
			// o sinal fica em pé sobre a pedra, grande o bastante para ler da porta
			Esta->Sinal = Peca(*(TEXT("runa_") + Palavra.ToLower()), Esta->Onde + FVector(0.0, 0.0, 135.0), false);
			Esta->Sinal->SetWorldScale3D(FVector(12.0, 4.0, 12.0));
			if (UMaterialInterface* Tinta = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_runa.M_runa"), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				Esta->Tinta = UMaterialInstanceDynamic::Create(Tinta, this);
				Esta->Sinal->SetMaterial(0, Esta->Tinta);
			}
		}
		Esta->bAcesa = Sim(U, TEXT("acesa"));
		if (Esta->Tinta)
		{
			Esta->Tinta->SetVectorParameterValue("Brilho", Esta->bAcesa ? FLinearColor(1.f, 0.6f, 0.15f) : FLinearColor(0.35f, 0.6f, 0.9f));
			Esta->Tinta->SetScalarParameterValue("Forca", Esta->bAcesa ? 14.f : 1.2f);
		}
	}

	TArray<FObj> Pancadas = Lista(M, TEXT("pancadas"));
	if (const FObj Bracada = Sub(M, TEXT("bracada")); Bracada.IsValid()) Pancadas.Insert(Bracada, 0);      // o braço que ele recua: o mesmo anel, em volta dele
	for (int32 i = 0; i < Bordas.Num(); ++i)
	{
		const bool bTem = i < Pancadas.Num();
		Bordas[i]->SetVisibility(bTem);
		Miolos[i]->SetVisibility(bTem);
		if (!bTem) continue;
		// a borda diz de onde sair; o anel de dentro cresce até encostar nela, e aí a pancada cai
		const double Raio = Num(Pancadas[i], TEXT("raio")) / 1.05;
		const double Falta = Num(Pancadas[i], TEXT("resta")) / FMath::Max(0.1, Num(Pancadas[i], TEXT("total")));
		const FVector Onde = PontoDe(Pancadas[i], TEXT("pos"));
		Bordas[i]->SetWorldLocation(Onde);
		Bordas[i]->SetWorldScale3D(FVector(Raio, Raio, 1.6));
		Miolos[i]->SetWorldLocation(Onde);
		Miolos[i]->SetWorldScale3D(FVector(FMath::Max(0.1, Raio * (1.0 - Falta)), FMath::Max(0.1, Raio * (1.0 - Falta)), 1.2));
	}
}

FString AMasmorra::AoAlcance(const FVector& Onde) const
{
	if (!bDentro) return FString();
	if (!bPortaDasMedidas)
		for (const FPlacaDePedra& P : Placas)
			if (!P.bAcesa && FVector::Dist2D(P.Onde, Onde) < 300.0) return P.Palavra;
	if (!bVencida && FVector::Dist2D(OndeGongo, Onde) < 300.0) return TEXT("gongo");      // depois, a tecla é do martelo e da saída
	return FString();
}

void AMasmorra::Sinais(const FVector& Aqui, double Ate, TArray<FSinal>& Achados) const
{
	const FString NaMao = AoAlcance(Aqui);
	if (!bPortaDasMedidas)
		for (const FPlacaDePedra& P : Placas)
		{
			if (P.bAcesa || FVector::Dist2D(P.Onde, Aqui) > Ate) continue;
			FSinal& Um = Achados.AddDefaulted_GetRef();
			Um.Nome = TEXT("Placa de pedra");
			Um.Onde = P.Onde + FVector(0.0, 0.0, 120.0);
			ACinzal::PontosDaPeca(P.Base, Um.Pontos);
			Um.bNaMao = NaMao == P.Palavra;
		}
	if (!bVencida && Gongo && FVector::Dist2D(OndeGongo, Aqui) < Ate)
	{
		FSinal& Um = Achados.AddDefaulted_GetRef();
		Um.Nome = TEXT("O gongo");
		Um.Onde = OndeGongo + FVector(0.0, 0.0, 260.0);
		ACinzal::PontosDaPeca(Gongo, Um.Pontos);
		Um.bNaMao = NaMao == TEXT("gongo");
		Um.bDeLuta = true;
	}
}

void AMasmorra::SinalDoMartelo(FSinal& Um) const
{
	for (const UStaticMeshComponent* C : Martelo) ACinzal::PontosDaPeca(C, Um.Pontos);
	if (Martelo.Num() > 1) Um.Onde = Martelo[1]->GetComponentLocation() + FVector(0.0, 0.0, 55.0);
}

bool AMasmorra::NaSaida(const FVector& Onde) const
{
	return bDentro && (FVector::Dist2D(Saida, Onde) < 320.0 || (bVencida && FVector::Dist2D(Fundo, Onde) < RaioDoCampo));
}

FString AMasmorra::Objetivo() const
{
	if (!bDentro) return FString();
	if (!Fazer.IsEmpty()) return Fazer;
	if (bVencida) return TEXT("O depósito está em silêncio. Para sair, entre na luz, no fundo do salão");
	if (!bPortaDoMinerio) return Restam == 1 ? FString(TEXT("Falta um trabalhador de pedra para a porta abrir")) : FString::Printf(TEXT("Os trabalhadores de pedra guardam a porta: faltam %d"), Restam);
	if (!bPortaDasMedidas) return TEXT("Gravado sobre a porta:   ") + Inscricao;
	if (FechandoAConta()) return bNoAbrigo ? TEXT("Aqui você está a salvo. Não saia!") : TEXT("O teto vai descer! Vá para trás de uma coluna");
	if (Rachada()) return TEXT("A couraça rachou! Bata agora");
	return TEXT("A couraça do Rei Golem quase não cede. O que nesta sala pesa mais do que a sua arma?");
}

void AMasmorra::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bDentro) return;
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	for (int32 i = 0; i < Luzes.Num(); ++i)
	{
		// enquanto ele ergue os braços, as tochas do salão se apagam, uma a uma; a última, pouco antes de o teto cair
		const int32 Qual = DoSalao.IndexOfByKey(i);
		const bool bApagada = Qual != INDEX_NONE && ContaResta > 0.f && 1.f - ContaResta / ContaTotal > 0.9f * static_cast<float>(Qual + 1) / static_cast<float>(DoSalao.Num());
		Luzes[i]->SetIntensity(bApagada ? 350.f : 11000.f + 1500.f * FMath::Sin(T * 7.f + i * 1.9f) + 900.f * FMath::Sin(T * 15.f + i * 4.1f));
	}
	// entre um aviso do servidor e outro, o tempo continua a correr na tela
	ContaResta = FMath::Max(0.f, ContaResta - DeltaSeconds);
	for (int32 i = 0; i < Portas.Num(); ++i)
	{
		const bool bAberta = i == 0 ? bPortaDoMinerio : bPortaDasMedidas;
		const float Antes = Abertura[i];
		Abertura[i] = FMath::Clamp(Antes + (bAberta ? DeltaSeconds : -DeltaSeconds) / 1.8f, 0.f, 1.f);
		if (Antes == Abertura[i]) continue;
		const FVector P = Portas[i]->GetComponentLocation();
		Portas[i]->SetWorldLocation(FVector(P.X, P.Y, -440.0 * Abertura[i]));       // afunda no chão
	}
	if (bVencida && Campo.Num() > 0)
	{
		// o campo se abre devagar quando a luta acaba, e depois respira
		CampoCresce = FMath::Min(1.f, CampoCresce + DeltaSeconds / 2.5f);
		const double Abre = 1.0 - FMath::Square(1.0 - static_cast<double>(CampoCresce)), Respira = 1.0 + 0.03 * FMath::Sin(T * 1.8);
		const double Largo = RaioDoCampo / 100.0 * Abre;
		Campo[0]->SetWorldLocation(Fundo);
		Campo[0]->SetWorldScale3D(FVector(Largo / 1.05 * Respira, Largo / 1.05 * Respira, 1.8));
		for (int32 i = 1; i < Campo.Num(); ++i)
		{
			const double Grosso = 2.0 * Largo * (i == 1 ? 0.96 : 0.55) * Respira, Alto = 4.2 * Abre;      // as formas do motor têm um metro
			Campo[i]->SetWorldLocation(Fundo + FVector(0.0, 0.0, Alto * 50.0));
			Campo[i]->SetWorldScale3D(FVector(FMath::Max(0.01, Grosso), FMath::Max(0.01, Grosso), FMath::Max(0.01, Alto)));
		}
		if (LuzDoCampo)
		{
			LuzDoCampo->SetWorldLocation(Fundo + FVector(0.0, 0.0, 190.0));
			LuzDoCampo->SetIntensity(static_cast<float>(16000.0 * Abre * Respira));
		}
	}
	Balanco = FMath::Max(0.f, Balanco - DeltaSeconds * 0.45f);
	if (Gongo) Gongo->SetWorldRotation(FRotator(0.f, 0.f, 5.f * Balanco * FMath::Sin(T * 11.f)));
}
