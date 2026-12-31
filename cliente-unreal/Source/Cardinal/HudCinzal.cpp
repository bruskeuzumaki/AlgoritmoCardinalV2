// A hora de decidir: o que se vê, e duas respostas do mesmo tamanho e da mesma cor. O jogo não diz qual é a certa.
#include "CardinalHud.h"
#include "Jogador.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

void ACardinalHud::EscolhaNoCinzal(ACardinalZona* Z, float W, float H)
{
	const FLinearColor Dito(1.f, 0.84f, 0.60f), Titulo(0.95f, 0.65f, 0.2f), Apagado(0.62f, 0.56f, 0.47f);
	const float L = 620.f * S, M = 28.f * S, Largo = L - 2.f * M, X = (W - L) / 2.f;
	const float Alto = Paragrafo(Z->EscolhaDito, 0.f, 0.f, Largo, 18.f, Dito, true);
	const float AltoDoSaber = SabeEFalta(Z->EscolhaSabe, Z->EscolhaFalta, 0.f, 0.f, Largo, true);
	const float A = 78.f * S + Alto + 14.f * S + AltoDoSaber + 160.f * S, Y = H * 0.56f - A / 2.f;      // um pouco abaixo do meio: ela continua à vista
	Caixa(X, Y, L, A);
	Escrever(TEXT("A loba manca"), X + M, Y + 18.f * S, 26.f, Titulo);
	Paragrafo(Z->EscolhaDito, X + M, Y + 62.f * S, Largo, 18.f, Dito);
	SabeEFalta(Z->EscolhaSabe, Z->EscolhaFalta, X + M, Y + 76.f * S + Alto, Largo);
	const float C = Y + A - 136.f * S;
	if (static_cast<float>(GetWorld()->GetTimeSeconds()) - Z->EscolhaEm < ACardinalZona::EscolhaEspera)
	{
		Escrever(TEXT("..."), X + L / 2.f, C + 38.f * S, 22.f, Apagado, true);
		return;
	}
	EscolhaDaConversa(TEXT("Guardar a espada"), FString(), X + M, C, Largo, false, [Z]() { Z->Decidir(TEXT("poupar")); });
	EscolhaDaConversa(TEXT("Terminar"), FString(), X + M, C + 58.f * S, Largo, false, [Z]() { Z->Decidir(TEXT("terminar")); });
}

float ACardinalHud::SabeEFalta(const FString& Sabe, const FString& Falta, float X, float Y, float Largura, bool bSoMedir)
{
	if (Sabe.IsEmpty() && Falta.IsEmpty()) return 0.f;
	const FLinearColor Certo(0.70f, 0.96f, 0.72f), Aberto(0.45f, 0.78f, 1.f), Rotulo(0.62f, 0.56f, 0.47f);
	float C = Y;
	const auto Linha = [&](const TCHAR* Nome, const FString& Texto, const FLinearColor& Cor)
	{
		if (Texto.IsEmpty()) return;
		if (!bSoMedir) Escrever(Nome, X, C, 14.f, Rotulo);
		C += 19.f * S;
		C += Paragrafo(Texto, X, C, Largura, 19.f, Cor, bSoMedir) + 8.f * S;
	};
	Linha(TEXT("Você sabe"), Sabe, Certo);
	Linha(TEXT("Falta saber"), Falta, Aberto);
	return C - Y;
}

void ACardinalHud::SinaisDoCinzal(ACardinalZona* Z)
{
	// o que a missão manda examinar tem nome na cena; de perto, diz a tecla
	const AJogador* Eu = Z->Voce();
	if (!Eu || Z->Painel != EPainel::Nenhum || Z->bCaido || Z->LutandoNoCinzal()) return;
	const FLinearColor Azul(0.45f, 0.78f, 1.f), Tecla(1.f, 0.90f, 0.62f);
	for (const FVestigio& Um : Z->Vestigios)
	{
		if (Um.bVisto || !ACardinalZona::EhDoCinzal(Um) || FVector::Dist2D(Um.Onde, Eu->GetActorLocation()) > 4500.0) continue;
		const FVector P = Project(Um.Onde + FVector(0.0, 0.0, 50.0), false);
		if (P.Z <= 0.0) continue;
		const float X = static_cast<float>(P.X), Y = static_cast<float>(P.Y);
		Escrever(Um.Nome, X, Y - 12.f * S, 18.f, Azul, true);
		if (Um.bAoAlcance) Escrever(TEXT("E   examinar"), X, Y + 12.f * S, 20.f, Tecla, true);
	}
}
