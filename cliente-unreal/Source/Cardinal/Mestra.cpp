#include "Mestra.h"
#include "Figura.h"
#include "Mundo.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "UObject/UObjectGlobals.h"

AMestra::AMestra()
{
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
	Figura = CreateDefaultSubobject<UFigura>(TEXT("Figura"));
	Figura->SetupAttachment(Raiz);
	Quadro = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Quadro"));
	Quadro->SetupAttachment(Raiz);
	Quadro->SetUsingAbsoluteRotation(true);
}

void AMestra::BeginPlay()
{
	Super::BeginPlay();
	const FVector Aqui = Mundo::NoChao(GetWorld(), Mundo::DoServidor(-4.5, 5.0));
	SetActorLocation(Aqui);
	FVector Rumo = Mundo::DoServidor(0.0, -1.0) - Aqui;      // olha para quem chega da vila
	Rumo.Z = 0.0;
	SetActorRotation(Rumo.Rotation());
	Figura->VestirMestra(1.8f);
	Quadro->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/quadro.quadro"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	Mundo::Solidificar(Quadro);
	Quadro->SetWorldLocation(Mundo::NoChao(GetWorld(), Mundo::DoServidor(-6.6, 6.4)));
	Quadro->SetWorldRotation(FRotator(0.f, -24.f, 0.f));
}

void AMestra::Cumprimentar()
{
	Figura->Golpe(TEXT("conversa"));
}
