// A conversa com Ória: o que se ouve hoje, o que ela vende e o que você pode contar.
#include "CardinalHud.h"
#include "Leitura.h"
#include "Terras.h"
#include "Zona.h"
#include "GameFramework/Pawn.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), Dela(0.78f, 0.66f, 1.f), Certo(0.45f, 0.75f, 1.f), FalaDela(1.f, 0.8f, 0.52f);
}

void ACardinalHud::PlacaDaInformante(ACardinalZona* Z)
{
	const ATerras* T = Z->AsTerras();
	const APawn* Meu = GetOwningPawn();
	if (!T || !T->TemOuvinte() || !Meu || FVector::Dist(Meu->GetActorLocation(), T->Ouvinte()) > 5000.0) return;
	const FVector P = Project(T->Ouvinte() + FVector(0.0, 0.0, 225.0), false);
	if (P.Z > 0.0) Escrever(TEXT("Ória, a que escuta"), static_cast<float>(P.X), static_cast<float>(P.Y), 17.f, Dela, true);
}

void ACardinalHud::Informante(ACardinalZona* Z, float W, float H)
{
	const FObj K = Z->Conversa;
	if (ConversaDaMissao(Z, W, H, TEXT("oria"), TEXT("Ória, a que escuta"), !K.IsValid())) return;
	const float L = 820.f * S, A = 800.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 10.f * S, M = 30.f * S, Largo = L - 2.f * M;
	const int32 Moedas = Int(K, TEXT("moedas"));
	Caixa(X, Y, L, A);
	Escrever(Txt(K, TEXT("nome")), X + M, Y + 20.f * S, 28.f, Dela);
	Botao(TEXT("Fechar (E)"), X + L - M - 116.f * S, Y + 22.f * S, 116.f * S, 34.f * S, false, [Z]() { Z->Fechar(); });
	bool bRecusada = false;
	if (Z->OfertaDe(TEXT("oria"), bRecusada).IsValid()) Botao(TEXT("Sobre o ferreiro velho"), X + L - M - 336.f * S, Y + 22.f * S, 208.f * S, 34.f * S, true, [Z]() { Z->bQuerOferta = true; });
	else if (Sim(K, TEXT("risca"))) Botao(TEXT("Sobre o Risca-Chão"), X + L - M - 336.f * S, Y + 22.f * S, 208.f * S, 34.f * S, false, [Z]() { Z->NaInformante(TEXT("risca"), FString()); });
	float C = Y + 72.f * S;
	// o que ela acabou de dizer vem no lugar da fala do dia
	const FString Dito = Txt(K, TEXT("dito"));
	C += Paragrafo(TEXT("\"") + (Dito.IsEmpty() ? Txt(K, TEXT("fala")) : Dito) + TEXT("\""), X + M, C, Largo, 18.f, FalaDela) + 16.f * S;

	const auto Secao = [&](const TCHAR* Nome)
	{
		Escrever(Nome, X + M, C, 19.f, Titulo);
		DrawRect(FLinearColor(0.55f, 0.36f, 0.12f, 0.5f), X + M, C + 26.f * S, Largo, 1.5f * S);
		C += 36.f * S;
	};
	Secao(TEXT("O que se ouve hoje"));
	const TArray<TSharedPtr<FJsonValue>>* Hoje = nullptr;
	if (K->TryGetArrayField(TEXT("hoje"), Hoje) && Hoje)
		for (const TSharedPtr<FJsonValue>& Um : *Hoje) C += Paragrafo(Um->AsString(), X + M, C, Largo, 15.f, Texto) + 6.f * S;
	C += 12.f * S;

	Secao(TEXT("Ela vende"));
	const TArray<FObj> Vende = Lista(K, TEXT("vende"));
	if (Vende.Num() == 0)
	{
		Escrever(TEXT("Nada que você já não saiba. Ela parece orgulhosa."), X + M, C, 15.f, Fraco);
		C += 34.f * S;
	}
	for (const FObj& U : Vende)
	{
		const FString Id = Txt(U, TEXT("id"));
		const int32 Preco = Int(U, TEXT("preco"));
		const bool bCerto = Txt(U, TEXT("certeza")) == TEXT("certo");
		Escrever(Txt(U, TEXT("nome")), X + M, C, 16.f, Texto);
		Escrever(bCerto ? TEXT("Confirmado por quem esteve lá. A marca no mapa é exata") : TEXT("Boato. A marca é larga, e pode estar do lado errado"), X + M, C + 21.f * S, 13.f, bCerto ? Certo : Fraco);
		if (Moedas >= Preco) Botao(FString::Printf(TEXT("%d moedas"), Preco), X + L - M - 130.f * S, C + 2.f * S, 130.f * S, 36.f * S, bCerto, [Z, Id]() { Z->NaInformante(TEXT("comprar"), Id); });
		else Escrever(FString::Printf(TEXT("%d moedas"), Preco), X + L - M - 100.f * S, C + 9.f * S, 15.f, Fraco);
		C += 50.f * S;
	}
	C += 8.f * S;

	Secao(TEXT("Você pode contar"));
	const TArray<FObj> Conte = Lista(K, TEXT("conte"));
	if (Conte.Num() == 0) Escrever(TEXT("Nada de novo. Ande mais e volte."), X + M, C, 15.f, Fraco);
	const float Pe = Y + A - 50.f * S;
	for (const FObj& U : Conte)
	{
		if (C > Pe - 50.f * S)
		{
			Escrever(TEXT("e mais, quando você terminar estas"), X + M, C, 13.f, Fraco);
			break;
		}
		const FString Id = Txt(U, TEXT("id"));
		const int32 Paga = Int(U, TEXT("paga"));
		Escrever(Txt(U, TEXT("nome")), X + M, C, 16.f, Texto);
		Escrever(Paga <= 0 ? TEXT("Ela não promete nada por isto") : Sim(U, TEXT("novidade")) ? TEXT("Ninguém contou a ela ainda") : TEXT("Outros já falaram. A sua palavra ainda vale"), X + M, C + 21.f * S, 13.f, Fraco);
		Botao(Paga > 0 ? FString::Printf(TEXT("Contar: +%d"), Paga) : FString(TEXT("Contar")), X + L - M - 130.f * S, C + 2.f * S, 130.f * S, 36.f * S, true, [Z, Id]() { Z->NaInformante(TEXT("contar"), Id); });
		C += 50.f * S;
	}
	Imagem(TEXT("moeda"), X + M, Pe, 28.f * S, 28.f * S);
	Escrever(FString::FromInt(Moedas), X + M + 36.f * S, Pe + 3.f * S, 19.f, Titulo);
}
