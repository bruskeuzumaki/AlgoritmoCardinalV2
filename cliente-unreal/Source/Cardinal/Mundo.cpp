#include "Mundo.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PhysicsEngine/BodySetup.h"

namespace
{
	TWeakObjectPtr<UStaticMeshComponent> Terreno;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Solidos;
}

FVector Mundo::NoChao(UWorld* W, const FVector& P)
{
	FHitResult Batida;
	FCollisionQueryParams Regras(SCENE_QUERY_STAT(CardinalChao), true);
	if (Terreno.IsValid() && Terreno->GetWorld() == W &&
		Terreno->LineTraceComponent(Batida, FVector(P.X, P.Y, 20000.0), FVector(P.X, P.Y, -20000.0), Regras))
		return FVector(P.X, P.Y, Batida.ImpactPoint.Z);
	return FVector(P.X, P.Y, 0.0);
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

void Mundo::PrepararColisao(UWorld* W)
{
	Terreno.Reset();
	Solidos.Empty();
	for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
	{
		const bool bChao = It->ActorHasTag(TEXT("Chao"));
		if (!bChao && !It->ActorHasTag(TEXT("Solido"))) continue;
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		UStaticMesh* M = C ? C->GetStaticMesh() : nullptr;
		if (!M) continue;
		Solidificar(C);
		if (bChao) Terreno = C;
		else Solidos.Add(C);
	}
	if (!Terreno.IsValid()) UE_LOG(LogTemp, Warning, TEXT("Cardinal: não achei o terreno. Rode o menu Cardinal > Montar mundo."));
}
