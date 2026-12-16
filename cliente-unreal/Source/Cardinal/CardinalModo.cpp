#include "CardinalModo.h"
#include "CardinalHud.h"
#include "Jogador.h"
#include "Zona.h"
#include "Engine/World.h"

ACardinalModo::ACardinalModo()
{
	DefaultPawnClass = AJogador::StaticClass();
	HUDClass = ACardinalHud::StaticClass();
}

void ACardinalModo::StartPlay()
{
	Super::StartPlay();
	GetWorld()->SpawnActor<ACardinalZona>(ACardinalZona::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
}
