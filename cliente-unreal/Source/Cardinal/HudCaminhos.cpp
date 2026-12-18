// A tela de quem acorda: os caminhos lado a lado, e o que cada um sabe fazer.
#include "CardinalHud.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
	const FLinearColor Papel(0.94f, 0.91f, 0.83f), Chama(1.f, 0.76f, 0.34f), Palido(0.66f, 0.62f, 0.54f);
}

void ACardinalHud::Caminhos(ACardinalZona* Z, float W, float H)
{
	DrawRect(FLinearColor(0.008f, 0.009f, 0.014f, 0.80f), 0.f, 0.f, W, H);
	const float L = FMath::Min(1240.f * S, W - 60.f * S), A = 780.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 34.f * S, Faixa = 360.f * S;
	Caixa(X, Y, L, A);
	Escrever(TEXT("Quem acorda na estrada?"), X + M, Y + 24.f * S, 34.f, Chama);
	Escrever(TEXT("Todos acordam sem nada, e viram alguém andando. Troque de personagem nas Opções (O)"), X + M, Y + 70.f * S, 15.f, Palido);
	float C = Y + 110.f * S;
	const float Vao = 10.f * S, Alto = FMath::Min(78.f * S, (A - 130.f * S) / FMath::Max(1, Z->Caminhos.Num()) - Vao);
	for (int32 i = 0; i < Z->Caminhos.Num(); ++i)
	{
		const FObj K = Z->Caminhos[i];
		const FString Id = Txt(K, TEXT("id"));
		const bool bEste = i == Z->CaminhoVisto, bEmCima = MouseEm(X + M, C, Faixa, Alto);
		DrawRect(bEste ? FLinearColor(0.22f, 0.11f, 0.04f, 0.95f) : bEmCima ? FLinearColor(0.12f, 0.08f, 0.05f, 0.9f) : FLinearColor(0.04f, 0.035f, 0.035f, 0.85f), X + M, C, Faixa, Alto);
		DrawRect(bEste ? Chama : FLinearColor(1.f, 1.f, 1.f, 0.08f), X + M, C, 4.f * S, Alto);
		const TArray<FObj> Sabe = Lista(K, TEXT("habilidades"));
		if (Sabe.Num() > 0) Imagem(FName(*Txt(Sabe[0], TEXT("id"))), X + M + 14.f * S, C + 9.f * S, Alto - 18.f * S, Alto - 18.f * S);
		Escrever(Txt(K, TEXT("nome")), X + M + 88.f * S, C + Alto * 0.18f, 21.f, bEste ? Chama : Papel);
		Escrever(Z->JaAndou(Id) ? TEXT("já andou por Veldrava") : TEXT("nunca acordou"), X + M + 88.f * S, C + Alto * 0.56f, 14.f, Palido);
		Botoes.Add({X + M, C, Faixa, Alto, [Z, i]()
		{
			Z->CaminhoVisto = i;
			Z->SomDaTela(TEXT("alvo"));
		}});
		C += Alto + Vao;
	}
	if (!Z->Caminhos.IsValidIndex(Z->CaminhoVisto)) return;
	const FObj K = Z->Caminhos[Z->CaminhoVisto];
	const FString Id = Txt(K, TEXT("id"));
	const float DX = X + M + Faixa + 34.f * S, DL = X + L - M - DX;
	float D = Y + 108.f * S;
	Escrever(Txt(K, TEXT("nome")), DX, D, 32.f, Papel);
	D += 46.f * S;
	D += Paragrafo(Txt(K, TEXT("dom")), DX, D, DL, 19.f, Chama) + 10.f * S;
	D += Paragrafo(Txt(K, TEXT("texto")), DX, D, DL, 16.f, Papel) + 20.f * S;
	for (const FObj& U : Lista(K, TEXT("habilidades")))
	{
		Imagem(FName(*Txt(U, TEXT("id"))), DX, D, 52.f * S, 52.f * S);
		Escrever(Txt(U, TEXT("nome")), DX + 66.f * S, D, 17.f, Papel);
		const float Desceu = Paragrafo(Txt(U, TEXT("texto")), DX + 66.f * S, D + 23.f * S, DL - 66.f * S, 14.f, Palido);
		D += FMath::Max(62.f * S, 34.f * S + Desceu);
	}
	const bool bJa = Z->JaAndou(Id);
	Botao(bJa ? FString(TEXT("Voltar a andar")) : FString(TEXT("Acordar")), X + L - M - 240.f * S, Y + A - 74.f * S, 240.f * S, 46.f * S, true, [Z, Id]() { Z->Acordar(Id); });
}

void ACardinalHud::ReservaDoCaminho(ACardinalZona* Z)
{
	const FObj R = Z->Reserva;
	if (!R.IsValid()) return;
	const float X = 40.f * S, Y = 98.f * S, L = 288.f * S, Valor = static_cast<float>(Num(R, TEXT("valor"))) / 100.f, Limite = static_cast<float>(Num(R, TEXT("limite"))) / 100.f;
	const bool bBrasa = Sim(R, TEXT("brasa")), bApagado = Num(R, TEXT("apagado")) > 0.0;
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), Pisca = bBrasa ? 0.75f + 0.25f * FMath::Sin(T * 10.f) : 1.f;
	const FLinearColor Cor = Limite > 0.f ? (bApagado ? FLinearColor(0.22f, 0.24f, 0.30f) : bBrasa ? FLinearColor(1.f * Pisca, 0.20f, 0.04f) : FLinearColor(0.95f, 0.42f, 0.08f)) : FLinearColor(0.80f, 0.66f, 0.30f);
	Medidor(X, Y, L, 13.f * S, Valor, Cor);
	if (Limite > 0.f) DrawRect(FLinearColor::White, X + L * Limite - 1.f * S, Y - 3.f * S, 2.f * S, 19.f * S);      // daqui para cima, queima
	Escrever(bApagado ? FString(TEXT("apagado")) : bBrasa ? FString(TEXT("em brasa")) : Txt(R, TEXT("nome")), X + L / 2.f, Y - 2.f * S, 13.f, FLinearColor::White, true);
}
