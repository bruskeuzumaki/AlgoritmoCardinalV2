// O Risca-Chão na tela: o aviso do lugar, o que fazer com o fogo no chão, a conta da luta e a página da marca e da queda.
#include "CardinalHud.h"
#include "Leitura.h"
#include "RiscaChao.h"
#include "Zona.h"
#include "Engine/World.h"

using namespace Leitura;

void ACardinalHud::NoRisca(ACardinalZona* Z, float W, float H)
{
	const ARiscaChao* R = Z->Risca();
	if (!R || Z->bCaido) return;
	const FLinearColor Rubro(1.f, 0.36f, 0.22f), Ouro(1.f, 0.80f, 0.32f), Claro(0.93f, 0.88f, 0.76f);
	const auto Faixa = [&](const FString& Linha, const FLinearColor& Cor, float Y, float Letra)
	{
		const float Largo = (static_cast<float>(Linha.Len()) * Letra * 0.60f + 50.f) * S, Alto = (Letra + 20.f) * S;
		DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.68f), W / 2.f - Largo / 2.f, Y, Largo, Alto);
		Escrever(Linha, W / 2.f, Y + 8.f * S, Letra, Cor, true);
	};
	if (R->bPerigo && !R->bLuta) Faixa(TEXT("Lugar perigoso. O que vive aqui é muito mais forte que você."), Rubro, 158.f * S, 19.f);
	if (!R->bLuta) return;
	const FString Tempo = FString::Printf(TEXT("Ele vai embora em %d:%02d"), R->Resta / 60, R->Resta % 60);
	const FString Conta = R->Quedas <= 0 ? FString(TEXT("Você caiu três vezes: esta luta já não é sua")) : R->Quedas == 1 ? Tempo + TEXT("   ·   mais uma queda e você fica de fora") : Tempo + FString::Printf(TEXT("   ·   você ainda pode cair %d vezes"), R->Quedas);
	Faixa(Conta, R->Quedas <= 1 ? Rubro : Claro, 158.f * S, 16.f);
	const float Pisca = 0.65f + 0.35f * FMath::Sin(static_cast<float>(GetWorld()->GetTimeSeconds()) * 14.f);
	if (R->Preso > 0.f) Faixa(TEXT("A lâmina cravou no chão. Bata agora!"), Ouro, H * 0.27f, 26.f);
	else if (!R->Fase.IsEmpty() && R->bEmVoce) Faixa(R->bDiz ? TEXT("Corra para ele!") : TEXT("O fogo vem na sua direção!"), FLinearColor(1.f, 0.45f * Pisca + 0.15f, 0.12f), H * 0.27f, 34.f);      // da primeira vez ela descobre; depois, a tela diz
	else if (!R->Fase.IsEmpty()) Faixa(TEXT("Saia da linha de fogo"), Rubro, H * 0.27f, 22.f);
}

void ACardinalHud::PaginaDoRisca(ACardinalZona* Z, float W, float H)
{
	const FObj V = Z->Achado;
	const bool bMarca = Txt(V, TEXT("momento")) == TEXT("marca");
	const FLinearColor Dourado(0.95f, 0.65f, 0.2f), Claro(0.93f, 0.88f, 0.76f), Suave(0.62f, 0.56f, 0.47f), Bom(0.50f, 0.90f, 0.56f), Ruim(1.f, 0.46f, 0.34f);
	const float L = 780.f * S, M = 40.f * S, Largo = L - 2.f * M, Rotulo = 92.f * S;
	struct FLinhaDaPagina { const TCHAR* Nome; FString Texto; FLinearColor Cor; };
	TArray<FLinhaDaPagina> Linhas;
	if (bMarca)
	{
		Linhas.Add({TEXT("Dá"), Txt(V, TEXT("da")), Bom});
		Linhas.Add({TEXT("Tira"), Txt(V, TEXT("tira")), Ruim});
		Linhas.Add({TEXT("Sai"), Txt(V, TEXT("sai")), Claro});
	}
	else Linhas.Add({TEXT("Lasca"), Txt(V, TEXT("faz")), Bom});
	const FString Texto = Txt(V, TEXT("texto"));
	float A = 84.f * S + Paragrafo(Texto, 0.f, 0.f, Largo, 19.f, Claro, true) + 22.f * S;
	for (const FLinhaDaPagina& Uma : Linhas) A += Paragrafo(Uma.Texto, 0.f, 0.f, Largo - Rotulo, 18.f, Uma.Cor, true) + 12.f * S;
	A += SabeEFalta(Txt(V, TEXT("sabe")), Txt(V, TEXT("falta")), 0.f, 0.f, Largo, true) + 84.f * S;
	const float X = (W - L) / 2.f, Y = (H - A) / 2.f;
	Caixa(X, Y, L, A);
	Escrever(bMarca ? Txt(V, TEXT("nome")) : FString(TEXT("O Risca-Chão caiu")), W / 2.f, Y + 28.f * S, 30.f, Dourado, true);
	float C = Y + 84.f * S;
	C += Paragrafo(Texto, X + M, C, Largo, 19.f, Claro) + 22.f * S;
	for (const FLinhaDaPagina& Uma : Linhas)
	{
		Escrever(Uma.Nome, X + M, C + 1.f * S, 17.f, Suave);
		C += Paragrafo(Uma.Texto, X + M + Rotulo, C, Largo - Rotulo, 18.f, Uma.Cor) + 12.f * S;
	}
	SabeEFalta(Txt(V, TEXT("sabe")), Txt(V, TEXT("falta")), X + M, C, Largo);
	Botao(TEXT("Fechar (E)"), X + L - M - 120.f * S, Y + A - 54.f * S, 120.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
}
