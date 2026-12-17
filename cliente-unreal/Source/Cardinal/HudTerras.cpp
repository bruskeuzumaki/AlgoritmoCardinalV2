// O painel da fornalha: para onde o fogo leva.
#include "CardinalHud.h"
#include "Jogador.h"
#include "Terras.h"
#include "Zona.h"

void ACardinalHud::Fornalha(ACardinalZona* Z, float W, float H)
{
	const FForno* Esta = Z->Fornalha();
	const ATerras* T = Z->AsTerras();
	const AJogador* Eu = Z->Voce();
	if (!Esta || !T || !Eu) return;
	const FLinearColor Ouro(0.95f, 0.65f, 0.2f), Texto(0.93f, 0.88f, 0.76f), Fraco(0.58f, 0.52f, 0.43f);
	int32 Destinos = 0, Frias = 0;
	for (const FForno& F : T->Fornos()) (F.bAcesa ? Destinos : Frias) += F.Id == Esta->Id ? 0 : 1;
	const float L = 620.f * S, A = (178.f + 58.f * FMath::Max(1, Destinos)) * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 30.f * S;
	Caixa(X, Y, L, A);
	Escrever(Esta->Nome, X + M, Y + 20.f * S, 28.f, Ouro);
	Botao(TEXT("Fechar (E)"), X + L - M - 116.f * S, Y + 22.f * S, 116.f * S, 34.f * S, false, [Z]() { Z->Fechar(); });
	float C = Y + 76.f * S;
	if (Destinos == 0)
	{
		Escrever(TEXT("O fogo não conhece outro caminho. Ainda."), X + M, C + 8.f * S, 18.f, Texto);
		C += 58.f * S;
	}
	for (const FForno& F : T->Fornos())
	{
		if (!F.bAcesa || F.Id == Esta->Id) continue;
		const int32 Metros = FMath::RoundToInt32(FVector::Dist2D(F.Onde, Esta->Onde) / 1000.0) * 10;
		Escrever(F.Nome, X + M, C + 8.f * S, 19.f, Texto);
		Escrever(FString::Printf(TEXT("%d m"), Metros), X + L - M - 190.f * S, C + 10.f * S, 15.f, Fraco);
		Botao(TEXT("Partir"), X + L - M - 116.f * S, C, 116.f * S, 38.f * S, false, [Z, Para = F.Id]() { Z->Viajar(Para); });
		C += 58.f * S;
	}
	Escrever(Frias > 0 ? TEXT("Há outras, frias, pelas estradas. Só leva a elas quem já as acendeu.") : TEXT("Todas as fornalhas deste Andar conhecem a sua mão."), X + M, Y + A - 44.f * S, 15.f, Fraco);
}
