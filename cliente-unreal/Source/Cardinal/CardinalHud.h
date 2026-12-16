// Interface desenhada direto na tela: sua vida, o alvo, a barra de habilidades, as placas e os números de dano.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "CardinalHud.generated.h"

class ACardinalZona;
class ACriatura;
class UFont;

UCLASS()
class CARDINAL_API ACardinalHud : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	void Escrever(const FString& Texto, float X, float Y, float Tamanho, const FLinearColor& Cor, bool bCentro = false);
	void Medidor(float X, float Y, float L, float A, float Cheio, const FLinearColor& Cor);
	void Placa(const ACriatura* C, const FLinearColor& Cor, bool bAlvo);
	ACardinalZona* Zona();

	/** O texto do Canvas só aparece com uma fonte que seja arquivo do motor ou do projeto. */
	UPROPERTY(Transient) TObjectPtr<UFont> Fonte;
	TWeakObjectPtr<ACardinalZona> Guardada;
	float S = 1.f;            // escala: 1 em 1080p
};
