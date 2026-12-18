// O bloco da pedreira, e o que se precisa saber no meio da luta: a fase, o seu barulho e o que fazer agora.
#include "CardinalHud.h"
#include "Fundo.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), FalaDela(1.f, 0.8f, 0.52f), Frio(0.62f, 0.78f, 1.f), Perigo(1.f, 0.3f, 0.14f), Bom(0.45f, 0.9f, 0.5f);
}

void ACardinalHud::NoFundo(ACardinalZona* Z, float W, float H)
{
	const AFundo* F = Z->Pedreira();
	if (!F || !F->Dentro() || F->bVencido) return;
	// três terços, três modos de lutar
	const float L = 560.f * S, X = (W - L) / 2.f, Y = 112.f * S;
	static const TCHAR* Fases[] = {TEXT("Ele escuta"), TEXT("Ele pede"), TEXT("Ele não ouve mais")};
	DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.66f), X - 14.f * S, Y - 6.f * S, L + 28.f * S, 62.f * S);
	Medidor(X, Y, L, 16.f * S, F->Vida, F->Fase == 3 ? FLinearColor(0.75f, 0.1f, 0.05f) : FLinearColor(0.42f, 0.5f, 0.62f));
	for (int32 i = 1; i < 3; ++i) DrawRect(FLinearColor(0.01f, 0.01f, 0.01f), X + L * i / 3.f - 1.5f * S, Y - 3.f * S, 3.f * S, 22.f * S);
	Escrever(FString(Fases[F->Fase - 1]) + (F->bEco ? TEXT("  ·  um eco") : TEXT("  ·  se todos caírem, ele volta inteiro")), W / 2.f, Y + 26.f * S, 16.f, Frio, true);

	if (!F->bEco) Escrever(F->bLuta || F->Quantos > 0 ? FString::Printf(TEXT("%d no salão  ·  ele foi feito para %d"), F->Quantos, F->Tamanho) : FString(TEXT("Esperem todos aqui. A passagem se fecha pouco depois de ele acordar")), W / 2.f, Y + 64.f * S, 14.f, Fraco, true);

	// o que fazer agora, uma coisa de cada vez
	FString Agora;
	FLinearColor Cor = Texto;
	float Parte = -1.f;
	if (F->Mudando > 0.f) Agora = TEXT("Alguma coisa nele mudou. Nada o fere agora");
	else if (F->Peso > 0.f)
	{
		bool bBasta = true;
		FString Conta;
		for (const int32 Ha : F->Embaixo)
		{
			bBasta &= Ha >= F->Maos;
			Conta += FString::Printf(TEXT("   %d/%d"), Ha, F->Maos);
		}
		Agora = FString(bBasta ? TEXT("Aguentem!") : TEXT("Segurem os blocos: entre num círculo dourado")) + Conta;
		Cor = bBasta ? Bom : Titulo;
		Parte = F->Peso / F->DuracaoDoPeso;
	}
	else if (F->Pedido > 0.f)
	{
		const bool bJa = F->AvisoDoPedido <= 0.f;
		Agora = bJa ? TEXT("SILÊNCIO") : TEXT("Pare. Guarde a espada (X)");
		Cor = bJa && F->Barulho > F->Ouve ? Perigo : Frio;
		Parte = bJa ? F->Pedido / 3.f : F->AvisoDoPedido / 2.6f;
	}
	else if (F->Grito > 0.f)
	{
		Agora = TEXT("Ponha uma pedra entre você e ele");
		Cor = Perigo;
		Parte = F->Grito / F->DuracaoDoGrito;
	}
	else if (F->Tapando > 0.f || F->Exausto > 0.f)
	{
		const float Resta = FMath::Max(F->Tapando, F->Exausto);
		Agora = Resta < 1.5f ? TEXT("Ele vai se levantar. Afaste-se!") : F->Tapando > 0.f ? TEXT("Ele tapa os ouvidos. Agora!") : TEXT("Ele ficou sem ar. Agora!");
		Cor = Resta < 1.5f ? Perigo : Bom;
		Parte = Resta / (F->Exausto > 0.f ? 6.f : F->Fase == 1 ? 7.f : 5.5f);
	}
	if (!Agora.IsEmpty())
	{
		const float AY = H * 0.30f, Larga = FMath::Max(360.f, Agora.Len() * 15.5f + 60.f) * S;
		DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.6f), W / 2.f - Larga / 2.f, AY, Larga, 58.f * S);
		Escrever(Agora, W / 2.f, AY + 9.f * S, 27.f, Cor, true);
		if (Parte >= 0.f) DrawRect(Cor, W / 2.f - Larga / 2.f, AY + 54.f * S, Larga * FMath::Clamp(Parte, 0.f, 1.f), 4.f * S);
	}

	// o seu barulho, e a linha a partir da qual ele ouve
	const float BL = 300.f * S, BX = W / 2.f - BL / 2.f, BY = H - 152.f * S;
	const bool bOuve = F->Barulho > F->Ouve;
	if (F->Fase < 3)
	{
		Medidor(BX, BY, BL, 10.f * S, F->Barulho, bOuve ? Perigo : Frio);
		DrawRect(FLinearColor::White, BX + BL * F->Ouve - 1.f * S, BY - 4.f * S, 2.f * S, 18.f * S);
		Escrever(bOuve ? TEXT("ele ouve você") : TEXT("você não faz barulho"), W / 2.f, BY - 22.f * S, 14.f, bOuve ? Perigo : Fraco, true);
	}
	else
	{
		Medidor(BX, BY, BL, 10.f * S, F->Barulho, bOuve ? Bom : Perigo);
		Escrever(bOuve ? TEXT("ele procura outra pessoa") : TEXT("quieto demais: ele vai achar você"), W / 2.f, BY - 22.f * S, 14.f, bOuve ? Fraco : Perigo, true);
	}
}

void ACardinalHud::PainelDaPedreira(ACardinalZona* Z, float W, float H)
{
	const FObj K = Z->Bloco;
	if (!K.IsValid()) return;
	const FString Estado = Txt(K, TEXT("estado"));
	const bool bParada = Estado == TEXT("parada") || Estado == TEXT("pronta"), bAberta = Estado == TEXT("acordado"), bDepois = Estado == TEXT("vencido");
	const float L = 820.f * S, A = (bParada ? 640.f : 560.f) * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 10.f * S, M = 30.f * S, Largo = L - 2.f * M;
	Caixa(X, Y, L, A);
	Escrever(TEXT("A Pedreira Calada"), X + M, Y + 20.f * S, 28.f, Titulo);
	Botao(TEXT("Fechar (E)"), X + L - M - 116.f * S, Y + 22.f * S, 116.f * S, 34.f * S, false, [Z]() { Z->Fechar(); });
	float C = Y + 72.f * S;
	const FString Dito = Txt(K, TEXT("dito"));
	C += Paragrafo(Dito.IsEmpty() ? Txt(K, TEXT("texto")) : Dito, X + M, C, Largo, 17.f, FalaDela) + 18.f * S;
	const float Pe = Y + A - 60.f * S;

	if (bParada)
	{
		static const TCHAR* Nomes[] = {TEXT("A corrente"), TEXT("O ferro"), TEXT("O que se sabe deste Andar")};
		static const TCHAR* Como[] = {TEXT("Peças forjadas, de nota média ou melhor, viram elos"), TEXT("Vem com a caravana que chega à vila acompanhada"), TEXT("O que as pessoas descobrem e contam a Ória, no Pouso")};
		const TArray<FObj> T = Lista(K, TEXT("trabalhos"));
		for (int32 i = 0; i < FMath::Min(T.Num(), 3); ++i)
		{
			const int32 Feito = Int(T[i], TEXT("feito")), Meta = FMath::Max(1, Int(T[i], TEXT("meta")));
			const bool bPronto = Sim(T[i], TEXT("pronto"));
			Escrever(Nomes[i], X + M, C, 18.f, bPronto ? Bom : Texto);
			Escrever(Como[i], X + M, C + 23.f * S, 13.f, Fraco);
			Medidor(X + L - M - 300.f * S, C + 8.f * S, 220.f * S, 13.f * S, static_cast<float>(Feito) / Meta, bPronto ? Bom : Titulo);
			Escrever(bPronto ? FString(TEXT("pronto")) : FString::Printf(TEXT("%d de %d"), Feito, Meta), X + L - M - 68.f * S, C + 4.f * S, 15.f, bPronto ? Bom : Texto);
			C += 54.f * S;
		}
		C += 8.f * S;
		const TArray<FObj> Servem = Lista(K, TEXT("servem"));
		if (T.Num() > 0 && !Sim(T[0], TEXT("pronto")))
		{
			Escrever(Servem.Num() > 0 ? TEXT("Dar uma peça sua à corrente (ela não volta)") : TEXT("Nenhuma peça sua serve de elo. A oficina da vila está sempre aberta."), X + M, C, 15.f, Fraco);
			C += 28.f * S;
			float BX = X + M;
			for (const FObj& U : Servem)
			{
				const int32 Id = Int(U, TEXT("id"));
				const FString Nome = Txt(U, TEXT("nome")) + FString::Printf(TEXT(" · %d"), Int(U, TEXT("nota")));
				const float BL = (Nome.Len() * 9.2f + 34.f) * S;
				if (BX + BL > X + L - M)
				{
					BX = X + M;
					C += 44.f * S;
				}
				if (C > Pe - 44.f * S) break;
				Botao(Nome, BX, C, BL, 36.f * S, false, [Z, Id]() { Z->NaPedreira(TEXT("elo"), Id); });
				BX += BL + 10.f * S;
			}
		}
	}
	else if (bAberta)
	{
		const int32 Tentativas = Int(K, TEXT("tentativas"));
		Escrever(Tentativas > 0 ? FString::Printf(TEXT("O mais perto que alguém chegou, em %d %s"), Tentativas, Tentativas == 1 ? TEXT("tentativa") : TEXT("tentativas")) : FString(TEXT("Ninguém o enfrentou ainda")), X + M, C, 18.f, Titulo);
		Medidor(X + M, C + 30.f * S, Largo, 18.f * S, static_cast<float>(Num(K, TEXT("resta"))), FLinearColor(0.42f, 0.5f, 0.62f));
		C += 66.f * S;
		C += Paragrafo(TEXT("Ele só cai de uma vez: se todos caírem, as feridas dele se fecham. Desça com gente, dez no mínimo. Ele caça pelo som, e a vitória é de quem estiver lá embaixo."), X + M, C, Largo, 16.f, Texto) + 10.f * S;
		Paragrafo(TEXT("Ctrl esquerdo anda sem barulho, V deixa o passo leve. X guarda a espada."), X + M, C, Largo, 16.f, Frio);
	}
	else if (bDepois)
	{
		const auto Gravados = [&](const TCHAR* Campo, const TCHAR* Cabeca, const FLinearColor& Cor)
		{
			const TArray<TSharedPtr<FJsonValue>>* Nomes = nullptr;
			FString Todos;
			if (K->TryGetArrayField(Campo, Nomes) && Nomes) for (const TSharedPtr<FJsonValue>& N : *Nomes) Todos += (Todos.IsEmpty() ? TEXT("") : TEXT("  ·  ")) + N->AsString();
			Escrever(Cabeca, X + M, C, 18.f, Titulo);
			C += 28.f * S;
			C += Paragrafo(Todos.IsEmpty() ? FString(TEXT("Ninguém quis deixar o nome. Ainda há espaço.")) : Todos, X + M, C, Largo, 17.f, Todos.IsEmpty() ? Fraco : Cor) + 18.f * S;
		};
		Gravados(TEXT("venceram"), TEXT("Os que estavam lá embaixo"), FLinearColor(1.f, 0.82f, 0.45f));
		Gravados(TEXT("nomes"), TEXT("Os que abriram o caminho"), Texto);
	}

	float PX = X + M;
	if (Sim(K, TEXT("ajudou")))
	{
		const bool bGravado = Sim(K, TEXT("gravado"));
		Botao(bGravado ? TEXT("Tirar o meu nome da pedra") : TEXT("Gravar o meu nome na pedra"), PX, Pe, 270.f * S, 40.f * S, bGravado, [Z]() { Z->NaPedreira(TEXT("nome")); });
		PX += 284.f * S;
	}
	if (Sim(K, TEXT("receber"))) Botao(TEXT("Receber o que é seu"), PX, Pe, 220.f * S, 40.f * S, true, [Z]() { Z->NaPedreira(TEXT("receber")); });
	if (bAberta || bDepois) Botao(bDepois ? TEXT("Descer até a lembrança") : TEXT("Descer"), X + L - M - 240.f * S, Pe, 240.f * S, 40.f * S, true, [Z]() { Z->IrPara(TEXT("fundo")); });
}
