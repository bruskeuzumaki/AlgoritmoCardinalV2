// O casebre por dentro: a chave à venda, ou a bolsa de um lado e o baú do outro. Um clique muda a pilha de lugar.
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), Conta(1.f, 0.8f, 0.52f), Alerta(1.f, 0.45f, 0.25f);

	struct FPilha
	{
		FString Material, Raridade, Nome;
		int32 Quantos = 0;
		bool bEngasta = false;
	};

	TArray<FPilha> Empilhar(const TArray<FObj>& Itens)
	{
		TArray<FPilha> P;
		for (const FObj& U : Itens)
		{
			const FString Material = Txt(U, TEXT("material")), Raridade = Txt(U, TEXT("raridade"));
			FPilha* Mesma = P.FindByPredicate([&](const FPilha& Q) { return Q.Material == Material && Q.Raridade == Raridade; });
			if (!Mesma)
			{
				Mesma = &P.AddDefaulted_GetRef();
				Mesma->Material = Material;
				Mesma->Raridade = Raridade;
				Mesma->Nome = Txt(U, TEXT("nome"));
				Mesma->bEngasta = Sim(U, TEXT("engasta"));
			}
			++Mesma->Quantos;
		}
		P.Sort([](const FPilha& A, const FPilha& B)
		{
			const int32 RA = FLamina::QualRaridade(A.Raridade), RB = FLamina::QualRaridade(B.Raridade);
			return RA != RB ? RA > RB : A.Nome < B.Nome;
		});
		return P;
	}
}

void ACardinalHud::Casa(ACardinalZona* Z, float W, float H)
{
	const FObj K = Z->Casa, P = Z->Perfil;
	if (!K.IsValid()) return;
	const bool bMinha = Sim(K, TEXT("minha")), bAtrasada = Sim(K, TEXT("atrasada"));
	const float L = (bMinha ? 900.f : 640.f) * S, A = (bMinha ? 620.f : 430.f) * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 30.f * S;
	const int32 Moedas = Int(P, TEXT("moedas")), Dias = FMath::Max(1, FMath::RoundToInt32(1.0 / FMath::Max(0.01, Num(K, TEXT("manutencao")))));
	Caixa(X, Y, L, A);
	Escrever(bMinha ? TEXT("O seu casebre") : TEXT("Casebre da Encruzilhada"), X + M, Y + 20.f * S, 28.f, Titulo);
	Botao(TEXT("Fechar (E)"), X + L - M - 116.f * S, Y + 22.f * S, 116.f * S, 34.f * S, false, [Z]() { Z->Fechar(); });
	float C = Y + 72.f * S;
	C += Paragrafo(Txt(K, TEXT("texto")), X + M, C, L - 2.f * M, 17.f, bAtrasada ? Alerta : Conta) + 16.f * S;
	const float Pe = Y + A - 52.f * S;
	Imagem(TEXT("moeda"), X + M, Pe, 28.f * S, 28.f * S);
	Escrever(FString::FromInt(Moedas), X + M + 36.f * S, Pe + 3.f * S, 19.f, Titulo);

	if (!bMinha)
	{
		const int32 Preco = Int(K, TEXT("preco")), Falta = Preco - Moedas;
		C += Paragrafo(FString::Printf(TEXT("Um baú para %d coisas. O que está nele continua seu quando você vende a bolsa inteira à Guilda."), Int(K, TEXT("cabe"))), X + M, C, L - 2.f * M, 16.f, Texto) + 8.f * S;
		C += Paragrafo(FString::Printf(TEXT("Custa %d moedas, e mais uma a cada %d dias do mundo, só enquanto você estiver nele. Se faltar, o baú emperra até a próxima moeda. A casa ninguém toma."), Preco, Dias), X + M, C, L - 2.f * M, 16.f, Texto) + 8.f * S;
		Paragrafo(TEXT("Não dá poder nenhum. É só um lugar para voltar."), X + M, C, L - 2.f * M, 16.f, Fraco);
		if (Falta > 0) Escrever(FString::Printf(TEXT("Faltam %d moedas. A Guilda paga por caça"), Falta), X + L - M - 350.f * S, Pe + 5.f * S, 16.f, Fraco);
		else Botao(FString::Printf(TEXT("Ficar com a chave: %d moedas"), Preco), X + L - M - 320.f * S, Pe - 8.f * S, 320.f * S, 44.f * S, true, [Z]() { Z->NaCasa(TEXT("comprar")); });
		return;
	}

	constexpr int32 Colunas = 5, Linhas = 4;
	const float Meia = (L - 2.f * M - 36.f * S) / 2.f, Vao = 8.f * S, Lado = FMath::Min(70.f * S, (Meia - (Colunas - 1) * Vao) / Colunas);
	FString Nota;
	const auto Grade = [&](const TCHAR* Nome, const TArray<FObj>& Itens, int32 Cabe, float GX, const FString& Acao, const TCHAR* Verbo)
	{
		Escrever(Nome, GX, C, 19.f, Titulo);
		Escrever(FString::Printf(TEXT("%d de %d"), Itens.Num(), Cabe), GX + Meia - 90.f * S, C + 4.f * S, 14.f, Itens.Num() >= Cabe ? Alerta : Fraco);
		const TArray<FPilha> Pilhas = Empilhar(Itens);
		for (int32 i = 0; i < Colunas * Linhas; ++i)
		{
			const float QX = GX + static_cast<float>(i % Colunas) * (Lado + Vao), QY = C + 32.f * S + static_cast<float>(i / Colunas) * (Lado + Vao);
			if (!Pilhas.IsValidIndex(i))
			{
				Espaco(QX, QY, Lado, FString(), false, nullptr);
				continue;
			}
			const FPilha& I = Pilhas[i];
			const bool bEmCima = Espaco(QX, QY, Lado, I.Raridade, false, [&]()
			{
				const float Folga = Lado * 0.1f;
				if (Textura(FName(*I.Material))) Imagem(FName(*I.Material), QX + Folga, QY + Folga, Lado - 2.f * Folga, Lado - 2.f * Folga);
				else Escrever(I.Nome.Left(2), QX + Lado / 2.f, QY + Lado * 0.3f, 22.f, Texto, true);
			});
			if (I.Quantos > 1)
			{
				const FString N = FString::FromInt(I.Quantos);
				Escrever(N, QX + Lado - (9.f + 9.5f * static_cast<float>(N.Len())) * S, QY + Lado - 27.f * S, 17.f, FLinearColor::White);
			}
			if (bEmCima) Nota = I.Nome + (I.bEngasta ? FString(TEXT("  ·  serve de núcleo")) : FString()) + TEXT("  ·  clique para ") + Verbo;
			Botoes.Add({QX, QY, Lado, Lado, [Z, Acao, I]() { Z->NaCasa(Acao, I.Material, I.Raridade, I.Quantos); }});
		}
	};
	Grade(TEXT("A sua bolsa"), Lista(P, TEXT("inventario")), FMath::Max(1, Int(P, TEXT("cabe_na_bolsa"))), X + M, TEXT("guardar"), TEXT("guardar"));
	Grade(TEXT("O baú"), Lista(K, TEXT("bau")), Int(K, TEXT("cabe")), X + M + Meia + 36.f * S, TEXT("tirar"), TEXT("levar"));
	Escrever(Nota.IsEmpty() ? FString(TEXT("O que fica no baú não vai junto quando você vende a bolsa.")) : Nota, X + M + 130.f * S, Pe + 5.f * S, 15.f, Nota.IsEmpty() ? Fraco : Texto);
}
