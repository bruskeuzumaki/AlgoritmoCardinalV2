// O painel da fornalha, para onde o fogo leva, e a carroça na estrada.
#include "CardinalHud.h"
#include "Caravana.h"
#include "Jogador.h"
#include "Mundo.h"
#include "Terras.h"
#include "Zona.h"

namespace
{
	/** O fogo só leva a quem está no mesmo ladrilho (o servidor recusa a viagem entre ladrilhos): o vale começa em x -512, z -904 e cada ladrilho tem 1024 m (`canto` e `lado` de `andar1/andar.json`: mude aqui junto). */
	bool NoMesmoLadrilho(const FVector& A, const FVector& B)
	{
		const auto Ladrilho = [](const FVector& P) { const FVector2D Srv = Mundo::ParaServidor(P); return FIntPoint(FMath::FloorToInt32((Srv.X + 512.0) / 1024.0), FMath::FloorToInt32((Srv.Y + 904.0) / 1024.0)); };
		return Ladrilho(A) == Ladrilho(B);
	}
}

void ACardinalHud::Fornalha(ACardinalZona* Z, float W, float H)
{
	const FForno* Esta = Z->Fornalha();
	const ATerras* T = Z->AsTerras();
	const AJogador* Eu = Z->Voce();
	if (!Esta || !T || !Eu) return;
	const FLinearColor Ouro(0.95f, 0.65f, 0.2f), Texto(0.93f, 0.88f, 0.76f), Fraco(0.58f, 0.52f, 0.43f);
	int32 Destinos = 0, Frias = 0;
	for (const FForno& F : T->Fornos()) (F.bAcesa ? Destinos : Frias) += F.Id == Esta->Id || !NoMesmoLadrilho(F.Onde, Esta->Onde) ? 0 : 1;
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
		if (!F.bAcesa || F.Id == Esta->Id || !NoMesmoLadrilho(F.Onde, Esta->Onde)) continue;
		const int32 Metros = FMath::RoundToInt32(FVector::Dist2D(F.Onde, Esta->Onde) / 1000.0) * 10;
		Escrever(F.Nome, X + M, C + 8.f * S, 19.f, Texto);
		Escrever(FString::Printf(TEXT("%d m"), Metros), X + L - M - 190.f * S, C + 10.f * S, 15.f, Fraco);
		Botao(TEXT("Partir"), X + L - M - 116.f * S, C, 116.f * S, 38.f * S, false, [Z, Para = F.Id]() { Z->Viajar(Para); });
		C += 58.f * S;
	}
	Escrever(Frias > 0 ? TEXT("Há outras, frias, pelas estradas. Só leva a elas quem já as acendeu.") : TEXT("Todas as fornalhas deste Andar conhecem a sua mão."), X + M, Y + A - 44.f * S, 15.f, Fraco);
}

void ACardinalHud::NaEstrada(ACardinalZona* Z, float W)
{
	const ACaravana* C = Z->NaEstrada();
	if (!C || !C->bVisivel) return;
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Fraco(0.58f, 0.52f, 0.43f), Madeira(0.85f, 0.62f, 0.35f), Perigo(1.f, 0.3f, 0.12f);
	const bool bAtacada = C->Estado == TEXT("atacada"), bParada = C->Estado == TEXT("parada");
	const FString Para = C->Destino == TEXT("vila") ? TEXT("para a vila") : TEXT("para o Pouso");
	const FVector P = Project(C->Topo(), false);
	const float X = static_cast<float>(P.X), Y = static_cast<float>(P.Y);
	if (P.Z > 0.0 && !(X > W - (LarguraDaMissao + 40.f) * S && Y < 354.f * S + AltoDaJornada))
	{
		Escrever(TEXT("Caravana ") + Para, X, Y - 24.f * S, 16.f, bAtacada ? Perigo : Madeira, true);
		if (C->Carga < 0.99f) Medidor(X - 60.f * S, Y, 120.f * S, 7.f * S, C->Carga, bAtacada ? Perigo : Madeira);
	}
	if (!C->bJunto && !bAtacada) return;
	FString Linha;
	if (bAtacada) Linha = TEXT("Os lobos querem a carga. Tire-os de perto da carroça");
	else if (bParada) Linha = C->ParteEm > 1.f ? FString::Printf(TEXT("A carroça parte em %d s, %s. Para ir junto, é só andar ao lado"), FMath::CeilToInt32(C->ParteEm), *Para) : FString(TEXT("A carroça está de partida"));
	else if (C->Carga <= 0.f) Linha = TEXT("A carroça vai vazia. Mas vai");
	else Linha = C->Andou >= 1.f ? FString(TEXT("Você fez a estrada com eles. Chegue junto")) : TEXT("Você acompanha a caravana ") + Para;
	const float Largo = (Linha.Len() * 9.6f + 50.f) * S, OY = 158.f * S;
	DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.62f), W / 2.f - Largo / 2.f, OY, Largo, 34.f * S);
	Escrever(Linha, W / 2.f, OY + 7.f * S, 16.f, bAtacada ? Perigo : C->Carga <= 0.f ? Fraco : Texto, true);
	if (!bAtacada && !bParada && C->Carga > 0.f && C->Andou < 1.f) Medidor(W / 2.f - 90.f * S, OY + 40.f * S, 180.f * S, 5.f * S, C->Andou, Madeira);
}
