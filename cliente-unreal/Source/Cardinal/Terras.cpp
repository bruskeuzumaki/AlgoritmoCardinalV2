#include "Terras.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	constexpr double Canteiro = 1200.0;            // cm: o lado de cada quadrado de capim
	constexpr int32 Alcance = 5;                   // quantos quadrados para cada lado de quem anda
	constexpr int32 Tufos = 190;                   // por quadrado, antes de descontar estrada, pedra e água
	constexpr double Talhao = 12800.0;             // cm: as árvores se agrupam em quadrados, para o Unreal descartar os que não se veem
	constexpr double Mao = 420.0;                  // cm: perto o bastante para acender ou partir
}

ATerras::ATerras()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
}

UStaticMesh* ATerras::Modelo(const FString& Nome) const
{
	return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Cena/Modelos/%s.%s"), *Nome, *Nome), nullptr, LOAD_NoWarn | LOAD_Quiet);
}

void ATerras::BeginPlay()
{
	Super::BeginPlay();
	UStaticMesh* Chao = Modelo(TEXT("terras"));
	if (!Chao || !LerAlturas())
	{
		UE_LOG(LogTemp, Warning, TEXT("Cardinal: as terras do Andar ainda não foram importadas; o mundo termina no vale. Feche o Unreal e abra pelo atualizar.bat."));
		SetActorTickEnabled(false);
		return;
	}
	const auto Por = [this](UStaticMesh* M, bool bSolido)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(M);
		C->SetupAttachment(Raiz);
		if (!bSolido) C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		Pecas.Add(C);
		return C;
	};
	UStaticMeshComponent* Terra = Por(Chao, true);
	Mundo::Solidificar(Terra);
	Mundo::Acrescentar(Terra, true);
	if (UStaticMesh* Agua = Modelo(TEXT("agua"))) Por(Agua, false)->SetCastShadow(false);
	Moita = Modelo(TEXT("moita"));
	Plantar();
	// as árvores do vale da vila vêm numa peça só, que já está na fase
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (C && C->GetStaticMesh() && C->GetStaticMesh()->GetName() == TEXT("copas")) Copas.Add(C);
	}
	Folhas = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_folhas.M_folhas"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Cena/Materiais/M_copa_aberta.M_copa_aberta"), nullptr, LOAD_NoWarn | LOAD_Quiet))
		CopaAberta = UMaterialInstanceDynamic::Create(Base, this);
	PorGente();
}

bool ATerras::LerAlturas()
{
	const FString Pasta = FPaths::ProjectDir() / TEXT("Origem/");
	FString Texto;
	FObj Dados;
	if (!FFileHelper::LoadFileToString(Texto, *(Pasta + TEXT("terras.json")))) return false;
	const TSharedRef<TJsonReader<TCHAR>> Leitor = TJsonReaderFactory<TCHAR>::Create(Texto);
	if (!FJsonSerializer::Deserialize(Leitor, Dados) || !Dados.IsValid()) return false;
	const TArray<TSharedPtr<FJsonValue>>* Canto = nullptr;
	if (!Dados->TryGetArrayField(TEXT("canto"), Canto) || !Canto || Canto->Num() < 2) return false;
	Lado = Int(Dados, TEXT("lado"));
	Passo = Num(Dados, TEXT("passo"));
	CantoX = (*Canto)[0]->AsNumber();
	CantoY = (*Canto)[1]->AsNumber();
	if (Lado <= 0 || Passo <= 0.0) return false;
	const int32 Pontos = (Lado + 1) * (Lado + 1);
	return FFileHelper::LoadFileToArray(Alturas, *(Pasta + TEXT("terras.r16"))) && Alturas.Num() == Pontos * 2
		&& FFileHelper::LoadFileToArray(Verdes, *(Pasta + TEXT("terras.r8"))) && Verdes.Num() == Pontos;
}

double ATerras::Altura(double X, double Y) const
{
	// os arquivos seguem a cena: metros, y para o norte. O Y do Unreal cresce para o sul
	const double U = FMath::Clamp((X / 100.0 - CantoX) / Passo, 0.0, Lado - 0.001), V = FMath::Clamp((-Y / 100.0 - CantoY) / Passo, 0.0, Lado - 0.001);
	const int32 J = static_cast<int32>(U), I = static_cast<int32>(V);
	const auto Em = [this](int32 L, int32 C)
	{
		const int32 K = (L * (Lado + 1) + C) * 2;
		return static_cast<double>(Alturas[K] | (Alturas[K + 1] << 8)) - 10000.0;
	};
	const double A = U - J, B = V - I, P = Em(I, J), R = Em(I + 1, J + 1);
	if (A >= B)
	{
		const double Q = Em(I, J + 1);
		return P + (Q - P) * A + (R - Q) * B;
	}
	const double T = Em(I + 1, J);
	return P + (R - T) * A + (T - P) * B;
}

float ATerras::Verde(double X, double Y) const
{
	const int32 J = FMath::RoundToInt32((X / 100.0 - CantoX) / Passo), I = FMath::RoundToInt32((-Y / 100.0 - CantoY) / Passo);
	return I >= 0 && J >= 0 && I <= Lado && J <= Lado ? Verdes[I * (Lado + 1) + J] / 255.f : 0.f;
}

UInstancedStaticMeshComponent* ATerras::Grupo(UStaticMesh* Malha, bool bSolido, int32 Some)
{
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Malha);
	if (!bSolido) C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Some > 0) C->SetCullDistances(Some * 4 / 5, Some);
	C->SetupAttachment(Raiz);
	C->RegisterComponent();
	return C;
}

void ATerras::Plantar()
{
	FString Texto;
	FObj Dados;
	FFileHelper::LoadFileToString(Texto, *(FPaths::ProjectDir() / TEXT("Origem/terras.json")));
	const TSharedRef<TJsonReader<TCHAR>> Leitor = TJsonReaderFactory<TCHAR>::Create(Texto);
	if (!FJsonSerializer::Deserialize(Leitor, Dados)) return;
	for (const FObj& Peca : Lista(Dados, TEXT("pecas")))
	{
		const FString Nome = Txt(Peca, TEXT("nome"));
		const TArray<TSharedPtr<FJsonValue>>* Lugares = nullptr;
		if (!Peca->TryGetArrayField(TEXT("lugares"), Lugares) || !Lugares) continue;
		const bool bArvore = Nome.StartsWith(TEXT("arvore")) || Nome.StartsWith(TEXT("pinheiro"));
		TMap<FIntPoint, TArray<FTransform>> Talhoes;
		for (const TSharedPtr<FJsonValue>& Um : *Lugares)
		{
			const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
			if (!Um->TryGetArray(V) || !V || V->Num() < 5) continue;
			// o importador espelha o Y: o que gira para um lado na cena gira para o outro aqui
			const FVector Onde((*V)[0]->AsNumber() * 100.0, -(*V)[1]->AsNumber() * 100.0, (*V)[2]->AsNumber() * 100.0);
			const FTransform T(FRotator(0.0, -(*V)[3]->AsNumber(), 0.0), Onde, FVector((*V)[4]->AsNumber()));
			if (bArvore) Mundo::AcrescentarTronco(Onde, (*V)[4]->AsNumber());
			Talhoes.FindOrAdd(FIntPoint(FMath::FloorToInt32(Onde.X / Talhao), FMath::FloorToInt32(Onde.Y / Talhao))).Add(T);
		}
		UStaticMesh* Um = Modelo(bArvore ? Nome + TEXT("_tronco") : Nome);
		UStaticMesh* Copa = bArvore ? Modelo(Nome + TEXT("_copa")) : nullptr;
		if (!Um) continue;
		// sem isto o corpo da peça seria uma caixa em volta dela, e ninguém passaria debaixo de uma copa nem pela porta da torre
		if (UBodySetup* B = Um->GetBodySetup()) B->CollisionTraceFlag = CTF_UseComplexAsSimple;
		if (!bArvore && !Nome.StartsWith(TEXT("rocha")))
		{
			for (const auto& Talhao_ : Talhoes)
				for (const FTransform& T : Talhao_.Value)
				{
					UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
					C->SetStaticMesh(Um);
					C->SetupAttachment(Raiz);
					C->RegisterComponent();
					C->SetWorldTransform(T);
					Mundo::Solidificar(C);
					Pecas.Add(C);
					if (Nome == TEXT("ponte")) Mundo::AcrescentarPonte(C);      // só nela se anda por cima
				}
			continue;
		}
		for (const auto& Talhao_ : Talhoes)
		{
			UInstancedStaticMeshComponent* C = Grupo(Um, true, bArvore ? 32000 : 0);
			C->AddInstances(Talhao_.Value, false, true);
			Grupos.Add(C);
			if (!Copa) continue;
			UInstancedStaticMeshComponent* F = Grupo(Copa, false, Nome == TEXT("pinheiro") ? 60000 : 48000);
			F->AddInstances(Talhao_.Value, false, true);
			Grupos.Add(F);
			Copas.Add(F);
		}
	}
}

void ATerras::PorGente()
{
	// três vigias no Pouso: parados, de lâmina em pé. Ainda não conversam
	const double Postos[][3] = {{13.0, -712.5, 90.0}, {24.5, -717.0, 90.0}, {15.0, -742.0, 20.0}};
	for (const auto& P : Postos)
	{
		const FVector Onde = Mundo::DoServidor(P[0], P[1]);
		USceneComponent* Pe = NewObject<USceneComponent>(this);
		Pe->SetupAttachment(Raiz);
		Pe->RegisterComponent();
		Pe->SetWorldLocationAndRotation(FVector(Onde.X, Onde.Y, Altura(Onde.X, Onde.Y)), FRotator(0.0, -P[2], 0.0).Quaternion());
		UFigura* F = NewObject<UFigura>(this);
		F->SetupAttachment(Pe);
		F->RegisterComponent();
		F->VestirCavaleiro(1.9f);
		F->Postura(TEXT("guardiao"));
		F->Empunhar(TEXT("espada_curta|aco|62|normal|23||"));
		Vigias.Add(F);
	}
}

void ATerras::Receber(const TArray<FObj>& Lista)
{
	UStaticMesh* Fogo = Modelo(TEXT("brasas_da_fornalha"));
	if (Lado <= 0) return;
	for (const FObj& D : Lista)
	{
		const FString Id = Txt(D, TEXT("id"));
		FForno* F = Fogos.FindByPredicate([&Id](const FForno& Um) { return Um.Id == Id; });
		if (!F)
		{
			const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
			if (!D->TryGetArrayField(TEXT("pos"), V) || !V || V->Num() < 2) continue;
			F = &Fogos.AddDefaulted_GetRef();
			F->Id = Id;
			F->Nome = Txt(D, TEXT("nome"));
			F->Onde = Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
			F->Onde.Z = Mundo::NoChao(GetWorld(), F->Onde).Z;
			F->Brasas = NewObject<UStaticMeshComponent>(this);
			F->Brasas->SetStaticMesh(Fogo);
			F->Brasas->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			F->Brasas->SetCastShadow(false);
			F->Brasas->SetupAttachment(Raiz);
			F->Brasas->RegisterComponent();
			F->Brasas->SetWorldLocation(F->Onde);
			F->Luz = NewObject<UPointLightComponent>(this);
			F->Luz->SetupAttachment(Raiz);
			F->Luz->RegisterComponent();
			F->Luz->SetWorldLocation(F->Onde + FVector(0.0, 95.0, 120.0));
			F->Luz->SetLightColor(FLinearColor(1.f, 0.42f, 0.12f));
			F->Luz->SetAttenuationRadius(1100.f);
			F->Luz->SetCastShadows(false);
		}
		F->bAcesa = Sim(D, TEXT("acesa"));
		F->Brasas->SetVisibility(F->bAcesa);
		F->Luz->SetVisibility(F->bAcesa);
	}
}

void ATerras::ReceberVeios(const TArray<FObj>& Lista)
{
	if (Lado <= 0) return;
	for (const FObj& D : Lista)
	{
		const FString Id = Txt(D, TEXT("id"));
		FVeio* V = DosVeios.FindByPredicate([&Id](const FVeio& Um) { return Um.Id == Id; });
		if (!V)
		{
			const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
			if (!D->TryGetArrayField(TEXT("pos"), P) || !P || P->Num() < 2) continue;
			V = &DosVeios.AddDefaulted_GetRef();
			V->Id = Id;
			V->Nome = Txt(D, TEXT("nome"));
			V->Onde = Mundo::DoServidor((*P)[0]->AsNumber(), (*P)[1]->AsNumber());
			V->Onde.Z = Mundo::NoChao(GetWorld(), V->Onde).Z;
			UStaticMesh* Pedra = Modelo(TEXT("veio_de_ferro"));
			if (!Pedra) Pedra = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"), nullptr, LOAD_NoWarn | LOAD_Quiet);       // sem modelo próprio, uma rocha do motor
			V->Rocha = NewObject<UStaticMeshComponent>(this);
			V->Rocha->SetStaticMesh(Pedra);
			V->Rocha->SetCollisionEnabled(ECollisionEnabled::NoCollision);           // o servidor deixa passar: a rocha é só para ver
			V->Rocha->SetupAttachment(Raiz);
			V->Rocha->RegisterComponent();
			V->Rocha->SetWorldLocation(V->Onde + FVector(0.0, 0.0, 40.0));
			V->Rocha->SetWorldScale3D(FVector(1.6, 1.2, 0.9));
			V->Brilho = NewObject<UPointLightComponent>(this);
			V->Brilho->SetupAttachment(Raiz);
			V->Brilho->RegisterComponent();
			V->Brilho->SetWorldLocation(V->Onde + FVector(0.0, 0.0, 130.0));
			V->Brilho->SetLightColor(FLinearColor(0.55f, 0.68f, 0.9f));
			V->Brilho->SetAttenuationRadius(520.f);
			V->Brilho->SetCastShadows(false);
		}
		V->Nivel = Txt(D, TEXT("nivel"));
		const bool bSeco = V->Nivel == TEXT("seco");
		V->Brilho->SetVisibility(!bSeco);                                              // o veio seco apaga; o cheio reluz mais
		V->Brilho->SetIntensity(V->Nivel == TEXT("cheio") ? 1800.f : V->Nivel == TEXT("pela metade") ? 1000.f : 450.f);
	}
}

const FVeio* ATerras::VeioAoAlcance(const FVector& Aqui) const
{
	return DosVeios.FindByPredicate([&Aqui](const FVeio& V) { return FVector::Dist2D(V.Onde, Aqui) < Mao; });
}

void ATerras::PorOuvinte(const FVector& Onde)
{
	if (Oria || Lado <= 0) return;
	OndeOuve = FVector(Onde.X, Onde.Y, Altura(Onde.X, Onde.Y));
	USceneComponent* Pe = NewObject<USceneComponent>(this);
	Pe->SetupAttachment(Raiz);
	Pe->RegisterComponent();
	Pe->SetWorldLocationAndRotation(OndeOuve, FRotator(0.0, -110.0, 0.0).Quaternion());      // de costas para o poço, de frente para quem chega pela estrada
	Oria = NewObject<UFigura>(this);
	Oria->SetupAttachment(Pe);
	Oria->RegisterComponent();
	Oria->VestirMestra(1.68f);
}

void ATerras::OuvinteFala()
{
	if (Oria) Oria->Golpe(TEXT("conversa"));
}

void ATerras::Morar(const FVector& Soleira, bool bMinha)
{
	if (Lado <= 0 || (!Lareira && !bMinha)) return;
	if (!Lareira)
	{
		Lareira = NewObject<UPointLightComponent>(this);
		Lareira->SetupAttachment(Raiz);
		Lareira->RegisterComponent();
		Lareira->SetWorldLocation(FVector(Soleira.X, Soleira.Y, Altura(Soleira.X, Soleira.Y) + 210.0));
		Lareira->SetLightColor(FLinearColor(1.f, 0.55f, 0.2f));
		Lareira->SetAttenuationRadius(900.f);
		Lareira->SetIntensity(3600.f);
		Lareira->SetCastShadows(false);
	}
	if (Lareira->IsVisible() != bMinha) Lareira->SetVisibility(bMinha);
}

const FForno* ATerras::AoAlcance(const FVector& Aqui) const
{
	return Fogos.FindByPredicate([&Aqui](const FForno& F) { return FVector::Dist2D(F.Onde, Aqui) < Mao; });
}

void ATerras::Semear(const FIntPoint& Celula, UInstancedStaticMeshComponent* Onde)
{
	FRandomStream Sorte(Celula.X * 73856093 ^ Celula.Y * 19349663);      // o mesmo lugar tem sempre o mesmo capim
	TArray<FTransform> Novos;
	Novos.Reserve(Tufos);
	for (int32 i = 0; i < Tufos; ++i)
	{
		const double X = (Celula.X + Sorte.FRand()) * Canteiro, Y = (Celula.Y + Sorte.FRand()) * Canteiro;
		const float Giro = Sorte.FRand() * 360.f, Tamanho = 0.75f + 0.6f * Sorte.FRand();
		if (Sorte.FRand() > Verde(X, Y)) continue;
		Novos.Add(FTransform(FRotator(0.f, Giro, 0.f), FVector(X, Y, Altura(X, Y)), FVector(Tamanho)));
	}
	Onde->AddInstances(Novos, false, true);
}

void ATerras::Capinar(const FVector& Aqui)
{
	if (!Moita) return;
	const FIntPoint Meu(FMath::FloorToInt32(Aqui.X / Canteiro), FMath::FloorToInt32(Aqui.Y / Canteiro));
	for (auto It = Capim.CreateIterator(); It; ++It)
		if (FMath::Abs(It.Key().X - Meu.X) > Alcance + 1 || FMath::Abs(It.Key().Y - Meu.Y) > Alcance + 1)
		{
			It.Value()->ClearInstances();
			CapimLivre.Add(It.Value());
			It.RemoveCurrent();
		}
	// de perto para longe, poucos por quadro: ninguém sente
	int32 Podem = 3;
	for (int32 R = 0; R <= Alcance && Podem > 0; ++R)
		for (int32 I = -R; I <= R && Podem > 0; ++I)
			for (int32 J = -R; J <= R && Podem > 0; ++J)
			{
				if (FMath::Max(FMath::Abs(I), FMath::Abs(J)) != R) continue;
				const FIntPoint C(Meu.X + I, Meu.Y + J);
				if (Capim.Contains(C)) continue;
				UInstancedStaticMeshComponent* Novo = nullptr;
				if (CapimLivre.Num() > 0) Novo = CapimLivre.Pop();
				else
				{
					Novo = Grupo(Moita, false, 6600);
					Novo->SetCastShadow(false);
				}
				Semear(C, Novo);
				Capim.Add(C, Novo);
				--Podem;
			}
}

void ATerras::AbrirCopas(const APlayerController* C, const FVector& Aqui)
{
	if (!CopaAberta || !Folhas || !C->PlayerCameraManager) return;
	const FVector Olho = C->PlayerCameraManager->GetCameraLocation();
	const FVector Ate = Aqui + FVector(0.0, 0.0, 40.0) - Olho;
	CopaAberta->SetVectorParameterValue(TEXT("Alvo"), FLinearColor(static_cast<float>(Ate.X), static_cast<float>(Ate.Y), static_cast<float>(Ate.Z), 0.f));
	for (UStaticMeshComponent* Copa : Copas)
	{
		if (!Copa) continue;
		// só os bosques em volta pagam por folhas que se abrem. A folga entre 15 e 25 m evita trocar a toda hora
		const bool bAberta = Copa->GetMaterial(0) == CopaAberta.Get();
		const double Longe = FMath::Sqrt(Copa->Bounds.GetBox().ComputeSquaredDistanceToPoint(Olho));
		if (!bAberta && Longe < 1500.0) Copa->SetMaterial(0, CopaAberta);
		else if (bAberta && Longe > 2500.0) Copa->SetMaterial(0, Folhas);
	}
}

void ATerras::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	const APawn* P = C ? C->GetPawn() : nullptr;
	if (!P) return;
	const FVector Aqui = P->GetActorLocation();
	if (Mundo::Desvio == 0.0) Capinar(Aqui);
	AbrirCopas(C, Aqui);
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	const bool bFagulha = T >= ProximaFagulha;
	if (bFagulha) ProximaFagulha = T + 0.35f;
	for (const FForno& F : Fogos)
	{
		if (!F.bAcesa || FVector::Dist2D(F.Onde, Aqui) > 9000.0) continue;
		F.Luz->SetIntensity(5200.f + 900.f * FMath::Sin(T * 7.1f + F.Onde.X) + 600.f * FMath::Sin(T * 15.3f));
		if (bFagulha && Efeitos.IsValid()) Efeitos->Faiscas(F.Onde + FVector(0.0, 0.0, 380.0), ETipoDeFaisca::Fogo, 2, 0.25f);
	}
}
