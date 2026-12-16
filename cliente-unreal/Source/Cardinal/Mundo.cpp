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

void Mundo::PrepararColisao(UWorld* W)
{
	Terreno.Reset();
	for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
	{
		const bool bChao = It->ActorHasTag(TEXT("Chao"));
		if (!bChao && !It->ActorHasTag(TEXT("Solido"))) continue;
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		UStaticMesh* M = C ? C->GetStaticMesh() : nullptr;
		if (!M) continue;
		if (UBodySetup* B = M->GetBodySetup())
		{
			B->CollisionTraceFlag = CTF_UseComplexAsSimple;
			C->RecreatePhysicsState();
		}
		if (bChao) Terreno = C;
	}
	if (!Terreno.IsValid()) UE_LOG(LogTemp, Warning, TEXT("Cardinal: não achei o terreno. Rode o menu Cardinal > Montar mundo."));
}
