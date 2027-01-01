// O contorno tracejado de tudo o que se usa com E, e a pergunta antes de sair da masmorra.
#include "CardinalHud.h"
#include "Fundo.h"
#include "Jogador.h"
#include "Masmorra.h"
#include "Sinal.h"
#include "Zona.h"
#include "Engine/Canvas.h"

void ACardinalHud::SinaisDoMundo(ACardinalZona* Z)
{
	const AJogador* Eu = Z->Voce();
	if (!Eu || Z->TelaOcupada() || Z->bCaido) return;
	const bool bLuta = Z->EmLuta();
	const FLinearColor DeMissao(0.45f, 0.78f, 1.f), Comum(1.f, 0.90f, 0.62f);
	TArray<FSinal> Achados;
	Z->Sinais(Achados);
	for (const FSinal& Um : Achados)
	{
		if (bLuta && !Um.bDeLuta) continue;
		// ao alcance da mão, o contorno fica: é nisto que o E vai agir. De mais longe, só com o cursor em cima
		const bool bMostra = Contornar(Um.Pontos, false, Um.bNaMao, Um.bNaMao);
		if (Um.Nome.IsEmpty() || (!bMostra && !Um.bMissao && !Um.bNaMao)) continue;
		const FVector P = Project(Um.Onde + FVector(0.0, 0.0, 28.0), false);
		if (P.Z > 0.0) Escrever(Um.Nome, static_cast<float>(P.X), static_cast<float>(P.Y) - 12.f * S, 18.f, Um.bMissao ? DeMissao : Comum, true);
	}
}

void ACardinalHud::SaidaDaMasmorra(ACardinalZona* Z, float W, float H)
{
	const AMasmorra* D = Z->Deposito();
	const AFundo* P = Z->Pedreira();
	const bool bPedreira = P && P->Dentro();
	if (!D && !bPedreira) return;
	const FLinearColor Dito(1.f, 0.84f, 0.60f), Titulo(0.95f, 0.65f, 0.2f);
	const bool bFica = bPedreira ? P->bLuta && !P->bVencido : D->bFaltaVer || !D->bVencida;      // o botão que o jogo sugere
	const FString Texto = bPedreira ? (bFica ? TEXT("A luta aqui embaixo continua sem você.") : TEXT("O bloco leva você de volta à pedreira, lá em cima."))
		: !D->bVencida ? TEXT("O trabalho lá embaixo não terminou. Se todos do grupo saírem, ele recomeça do início.")
		: D->bFaltaVer ? TEXT("Há uma coisa no fundo do salão que você ainda não olhou: o martelo encostado na parede.")
		: TEXT("O Depósito está em silêncio. Lá fora ainda é dia.");
	const float L = 560.f * S, M = 28.f * S, Largo = L - 2.f * M, Alto = Paragrafo(Texto, 0.f, 0.f, Largo, 18.f, Dito, true);
	const float A = 78.f * S + Alto + 84.f * S, X = (W - L) / 2.f, Y = H * 0.5f - A / 2.f, LB = (Largo - 12.f * S) / 2.f;
	Caixa(X, Y, L, A);
	Escrever(TEXT("Voltar ao campo?"), X + M, Y + 18.f * S, 26.f, Titulo);
	Paragrafo(Texto, X + M, Y + 62.f * S, Largo, 18.f, Dito);
	const float BY = Y + A - 66.f * S;
	Botao(TEXT("Y   Sair"), X + M, BY, LB, 42.f * S, !bFica, [Z]() { Z->SairDaMasmorra(); });
	Botao(TEXT("N   Ficar"), X + M + LB + 12.f * S, BY, LB, 42.f * S, bFica, [Z]() { Z->Fechar(); });
}
