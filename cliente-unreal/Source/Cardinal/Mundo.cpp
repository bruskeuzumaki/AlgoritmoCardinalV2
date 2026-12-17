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
	return Melhor;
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

void Mundo::PrepararColisao(UWorld* W)
{
	Terrenos.Empty();
	Solidos.Empty();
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
