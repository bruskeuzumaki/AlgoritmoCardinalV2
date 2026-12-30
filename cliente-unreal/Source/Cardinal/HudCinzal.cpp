// A hora de decidir: o que se vê, e duas respostas do mesmo tamanho e da mesma cor. O jogo não diz qual é a certa.
#include "CardinalHud.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

void ACardinalHud::EscolhaNoCinzal(ACardinalZona* Z, float W, float H)
{
	const FLinearColor Dito(1.f, 0.84f, 0.60f), Titulo(0.95f, 0.65f, 0.2f), Apagado(0.62f, 0.56f, 0.47f);
	const float L = 620.f * S, M = 28.f * S, Largo = L - 2.f * M, X = (W - L) / 2.f;
	const float Alto = Paragrafo(Z->EscolhaDito, 0.f, 0.f, Largo, 18.f, Dito, true);
	const float A = 78.f * S + Alto + 160.f * S, Y = H * 0.56f - A / 2.f;      // um pouco abaixo do meio: ela continua à vista
	Caixa(X, Y, L, A);
	Escrever(TEXT("A loba manca"), X + M, Y + 18.f * S, 26.f, Titulo);
	Paragrafo(Z->EscolhaDito, X + M, Y + 62.f * S, Largo, 18.f, Dito);
	const float C = Y + A - 136.f * S;
	if (static_cast<float>(GetWorld()->GetTimeSeconds()) - Z->EscolhaEm < ACardinalZona::EscolhaEspera)
	{
		Escrever(TEXT("..."), X + L / 2.f, C + 38.f * S, 22.f, Apagado, true);
		return;
	}
	EscolhaDaConversa(TEXT("Guardar a espada"), FString(), X + M, C, Largo, false, [Z]() { Z->Decidir(TEXT("poupar")); });
	EscolhaDaConversa(TEXT("Terminar"), FString(), X + M, C + 58.f * S, Largo, false, [Z]() { Z->Decidir(TEXT("terminar")); });
}
