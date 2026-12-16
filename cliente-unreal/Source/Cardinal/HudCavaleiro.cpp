// A dívida na tela: a marca, a espada que sobe e as falas.
#include "CardinalHud.h"
#include "Cavaleiro.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

void ACardinalHud::Divida(ACardinalZona* Z, float W, float H)
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Prata(0.72f, 0.76f, 0.85f), Fraco(0.58f, 0.52f, 0.43f);
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	const ACavaleiro* C = Z->Cavaleiro();
	if (C && C->bMarca)
	{
		// sem número e sem prazo escrito: só o quanto já passou
		const float X = 356.f * S, Y = 24.f * S;
		DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.72f), X, Y, 226.f * S, 46.f * S);
		DrawRect(Prata, X, Y, 3.f * S, 46.f * S);
		Escrever(C->bChamando ? TEXT("Hoje é o dia") : TEXT("Você deve um golpe"), X + 14.f * S, Y + 6.f * S, 15.f, C->bChamando ? FLinearColor(1.f, 0.6f, 0.2f) : Prata);
		Medidor(X + 14.f * S, Y + 30.f * S, 198.f * S, 6.f * S, C->Passou, Prata);
	}
	if (C && C->bChamando && C->Pode.IsEmpty() && !C->bAjoelhado) Escrever(TEXT("Ele espera na capela sem porta"), W / 2.f, 166.f * S, 18.f, Prata, true);
	if (const float E = Z->Erguida(); E >= 0.f)
	{
		const float L = 360.f * S, Y = H * 0.60f;
		Medidor(W / 2.f - L / 2.f, Y, L, 16.f * S, E, FLinearColor(0.75f, 0.75f - 0.5f * E, 0.7f - 0.6f * E));
		Escrever(E < 0.34f ? TEXT("um toque") : E < 0.75f ? TEXT("um golpe") : TEXT("tudo o que você tem"), W / 2.f, Y + 24.f * S, 17.f, Texto, true);
	}
	const float Idade = T - Z->FalaEm, Dura = 4.f + 0.055f * static_cast<float>(Z->Fala.Len());
	if (Z->Painel == EPainel::Nenhum && Idade < Dura)
	{
		FLinearColor Cor = Texto;
		Cor.A = FMath::Clamp(FMath::Min(Idade / 0.4f, (Dura - Idade) / 1.2f), 0.f, 1.f);
		const float L = 860.f * S, X = (W - L) / 2.f, Linhas = FMath::CeilToFloat(static_cast<float>(Z->Fala.Len()) / 82.f), Y = H - 238.f * S - Linhas * 27.f * S;
		DrawRect(FLinearColor(0.008f, 0.009f, 0.014f, 0.74f * Cor.A), X - 24.f * S, Y - 14.f * S, L + 48.f * S, Linhas * 27.f * S + 26.f * S);
		Paragrafo(Z->Fala, X, Y, L, 19.f, Cor);
	}
}
