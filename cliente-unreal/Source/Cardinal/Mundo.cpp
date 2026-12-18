#include "Mundo.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PhysicsEngine/BodySetup.h"

namespace
{
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Terrenos;       // o vale da vila e as terras em volta dele
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Solidos;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Pontes;

	TMap<FIntPoint, TArray<FVector>> Troncos;                    // por quadra: X e Y do pé, e o tamanho no lugar do Z
	constexpr double QuadraDeTroncos = 400.0;
	constexpr double MioloDoTronco = 42.0;                       // quem anda encostado na casca fica sempre mais longe do que isto
	constexpr double CascaDoTronco = 60.0;
	constexpr double CorpoDaPessoa = 42.0;

	FIntPoint QuadraDe(double X, double Y) { return FIntPoint(FMath::FloorToInt32(X / QuadraDeTroncos), FMath::FloorToInt32(Y / QuadraDeTroncos)); }

	/** O tronco em que o ponto está, contando `Miolo` por unidade de tamanho e mais `Folga`. */
	const FVector* TroncoEm(double X, double Y, double Miolo, double Folga)
	{
		const FIntPoint C = QuadraDe(X, Y);
		for (int32 I = -1; I <= 1; ++I)
			for (int32 J = -1; J <= 1; ++J)
				if (const TArray<FVector>* Aqui = Troncos.Find(FIntPoint(C.X + I, C.Y + J)))
					for (const FVector& T : *Aqui)
						if (FMath::Square(T.X - X) + FMath::Square(T.Y - Y) < FMath::Square(Miolo * T.Z + Folga)) return &T;
		return nullptr;
	}

	/** O tabuleiro sob o ponto, venha a pessoa de que altura vier. As muretas não deixam passar por baixo, então quem está entre elas está em cima. */
	bool NoTabuleiro(UWorld* W, const FVector& P, double& Z)
	{
		const FCollisionQueryParams Regras(SCENE_QUERY_STAT(CardinalPonte), true);
		bool bAchou = false;
		// o tabuleiro é de pedras soltas: cinco raios, para nenhuma fresta enganar
		static const FVector2D Em_volta[] = {{0.0, 0.0}, {9.0, 5.0}, {-9.0, -5.0}, {5.0, -9.0}, {-5.0, 9.0}};
		for (const TWeakObjectPtr<UStaticMeshComponent>& C : Pontes)
		{
			if (!C.IsValid() || C->GetWorld() != W) continue;
			const FVector Centro = C->GetComponentLocation();
			if (FVector::Dist2D(Centro, P) > 1500.0) continue;
			for (const FVector2D& D : Em_volta)
			{
				// de 1,1 m acima das cabeceiras: passa por cima do tabuleiro (70 cm no meio) e não chega ao topo das muretas
				FHitResult Batida;
				const double X = P.X + D.X, Y = P.Y + D.Y;
				if (C->LineTraceComponent(Batida, FVector(X, Y, Centro.Z + 110.0), FVector(X, Y, Centro.Z - 60.0), Regras) && Batida.ImpactNormal.Z > 0.5)
				{
					Z = bAchou ? FMath::Max(Z, Batida.ImpactPoint.Z) : Batida.ImpactPoint.Z;      // pela fresta se vê o pilar: vale a pedra de cima
					bAchou = true;
				}
			}
			if (bAchou) break;
		}
		return bAchou;
	}
}

FVector Mundo::NoChao(UWorld* W, const FVector& P)
{
	FHitResult Batida;
	FCollisionQueryParams Regras(SCENE_QUERY_STAT(CardinalChao), true);
	bool bAchou = false;
	double Z = 0.0;
	for (const TWeakObjectPtr<UStaticMeshComponent>& T : Terrenos)
		if (T.IsValid() && T->GetWorld() == W && T->LineTraceComponent(Batida, FVector(P.X, P.Y, 20000.0), FVector(P.X, P.Y, -20000.0), Regras))
		{
			Z = bAchou ? FMath::Max(Z, Batida.ImpactPoint.Z) : Batida.ImpactPoint.Z;      // na emenda os dois se cobrem: vale o de cima
			bAchou = true;
		}
	return FVector(P.X, P.Y, Z);
}

FVector Mundo::NoPiso(UWorld* W, const FVector& P, double AlturaDeQuem)
{
	FVector Melhor = NoChao(W, P);
	// procura de pouco acima dos pés para baixo: sobe degraus, mas não vai parar na copa das árvores
	const double Topo = FMath::Max(AlturaDeQuem, Melhor.Z) + 75.0;
	const FCollisionQueryParams Regras(SCENE_QUERY_STAT(CardinalPiso), true);
	for (const TWeakObjectPtr<UStaticMeshComponent>& C : Solidos)
	{
		FHitResult Batida;
		if (C.IsValid() && C->GetWorld() == W && C->LineTraceComponent(Batida, FVector(P.X, P.Y, Topo), FVector(P.X, P.Y, Melhor.Z), Regras)
			&& Batida.ImpactNormal.Z > 0.5 && Batida.ImpactPoint.Z > Melhor.Z)
			Melhor.Z = Batida.ImpactPoint.Z;
	}
	double Tabuleiro = 0.0;
	if (NoTabuleiro(W, P, Tabuleiro)) Melhor.Z = FMath::Max(Melhor.Z, Tabuleiro);
	return Melhor;
}

void Mundo::AcrescentarTronco(const FVector& Pe, double Tamanho)
{
	Troncos.FindOrAdd(QuadraDe(Pe.X, Pe.Y)).Add(FVector(Pe.X, Pe.Y, Tamanho));
}

FVector Mundo::ForaDoTronco(const FVector& P)
{
	const FVector* Dentro = TroncoEm(P.X, P.Y, MioloDoTronco, 0.0);
	if (!Dentro) return P;
	const FVector T = *Dentro;
	const double Longe = CascaDoTronco * T.Z + CorpoDaPessoa;
	const double Rumo = FMath::Atan2(P.Y - T.Y, P.X - T.X);      // por onde falta menos
	for (int32 K = 0; K < 8; ++K)
	{
		const double A = Rumo + (K % 2 ? 1.0 : -1.0) * ((K + 1) / 2) * UE_DOUBLE_PI / 4.0;
		const FVector Q(T.X + Longe * FMath::Cos(A), T.Y + Longe * FMath::Sin(A), P.Z);
		if (!TroncoEm(Q.X, Q.Y, CascaDoTronco, CorpoDaPessoa - 2.0)) return Q;
	}
	return FVector(T.X + Longe * FMath::Cos(Rumo), T.Y + Longe * FMath::Sin(Rumo), P.Z);
}

void Mundo::Solidificar(UStaticMeshComponent* C)
{
	UStaticMesh* M = C ? C->GetStaticMesh() : nullptr;
	UBodySetup* B = M ? M->GetBodySetup() : nullptr;
	if (!B) return;
	B->CollisionTraceFlag = CTF_UseComplexAsSimple;
	C->RecreatePhysicsState();
}

void Mundo::Acrescentar(UStaticMeshComponent* C, bool bChao)
{
	if (C) (bChao ? Terrenos : Solidos).Add(C);
}

void Mundo::AcrescentarPonte(UStaticMeshComponent* C)
{
	if (C) Pontes.Add(C);
}

void Mundo::PrepararColisao(UWorld* W)
{
	Terrenos.Empty();
	Solidos.Empty();
	Pontes.Empty();
	Troncos.Empty();
	for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
	{
		const bool bChao = It->ActorHasTag(TEXT("Chao"));
		if (!bChao && !It->ActorHasTag(TEXT("Solido"))) continue;
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		UStaticMesh* M = C ? C->GetStaticMesh() : nullptr;
		if (!M) continue;
		Solidificar(C);
		if (bChao) Terrenos.Add(C);
		else Solidos.Add(C);
	}
	if (Terrenos.Num() == 0) UE_LOG(LogTemp, Warning, TEXT("Cardinal: não achei o terreno. Rode o menu Cardinal > Montar mundo."));
}
