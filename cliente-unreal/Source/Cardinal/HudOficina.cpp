// A oficina antes do fogo: o que forjar, com que metal, o que prender no cabo e o que isso muda na luta.
// Tudo vem pronto do servidor (/api/forja/oficina): custo, o que falta, onde buscar e a conta dos golpes.
#include "CardinalHud.h"
#include "Forja.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
	const FLinearColor OfTexto(0.93f, 0.88f, 0.76f);
	const FLinearColor OfTitulo(0.95f, 0.65f, 0.2f);
	const FLinearColor OfFraco(0.62f, 0.56f, 0.46f);
	const FLinearColor OfBom(0.45f, 0.82f, 0.38f);
	const FLinearColor OfFalta(1.f, 0.46f, 0.32f);
	const FLinearColor OfBorda(0.30f, 0.21f, 0.11f, 0.95f);
	const FLinearColor OfFundo(0.022f, 0.016f, 0.012f, 0.97f);
	const FLinearColor OfAceso(0.12f, 0.065f, 0.025f, 1.f);

	FLinearColor CorDoMetal(const FString& Id)
	{
		return Id == TEXT("aco") ? FLinearColor(0.78f, 0.90f, 1.f) : Id == TEXT("ferro_refinado") ? FLinearColor(0.60f, 0.64f, 0.68f) : FLinearColor(0.42f, 0.32f, 0.26f);
	}

	const TCHAR* NomeDoGrupo(const FString& Id)
	{
		return Id == TEXT("sua") ? TEXT("A sua arma") : Id == TEXT("outra") ? TEXT("Armas de outros caminhos") : TEXT("Peças simples");
	}

	/** O que dizer da troca. Zero golpes quer dizer que a pessoa cai antes do bicho. */
	FString DitoDaTroca(int32 Antes, int32 De, int32 Ate)
	{
		if (De <= 0) return TEXT("ainda não cai");
		if (Ate <= 0) return FString::Printf(TEXT("cai em %d, se sair boa"), De);
		const FString Novo = De == Ate ? FString::FromInt(De) : FString::Printf(TEXT("%d a %d"), De, Ate);
		if (Antes <= 0) return TEXT("não caía: agora, ") + Novo;
		if (De == Ate && De == Antes) return Novo + TEXT(", igual");
		return FString::Printf(TEXT("de %d para "), Antes) + Novo;
	}
}

void ACardinalHud::IconeDaReceita(const FString& Receita, const FLinearColor& Metal, float X, float Y, float Lado)
{
	const bool bFaca = Receita == TEXT("faca");
	if (bFaca || Receita == TEXT("espada_curta"))
	{
		const FLinearColor Guarnicao(0.85f, 0.62f, 0.30f);
		Imagem(bFaca ? TEXT("ic_faca_reta") : TEXT("ic_lamina_reta"), X, Y, Lado, Lado, Metal);
		Imagem(TEXT("ic_cabo"), X, Y, Lado, Lado);
		Imagem(TEXT("ic_punho_bola"), X, Y, Lado, Lado, Guarnicao);
		Imagem(TEXT("ic_guarda_reta"), X, Y, Lado, Lado, Guarnicao);
		return;
	}
	Imagem(FName(*(Receita == TEXT("ferradura") ? Receita : TEXT("ic_") + Receita)), X, Y, Lado, Lado, Metal);
}

void ACardinalHud::ForjaEscolha(AForja* F, ACardinalZona* Z, float W, float H)
{
	const float L = 1328.f * S, A = 830.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f;
	Escrever(TEXT("A oficina da vila"), X, Y, 34.f, OfTitulo);
	Botao(TEXT("Sair (E)"), X + L - 120.f * S, Y + 2.f * S, 120.f * S, 42.f * S, false, [F]() { F->Fechar(); });

	const float Topo = Y + 66.f * S, Alto = A - 66.f * S - 92.f * S;
	const auto Coluna = [&](float CX, float CL)
	{
		DrawRect(OfBorda, CX - 1.5f * S, Topo - 1.5f * S, CL + 3.f * S, Alto + 3.f * S);
		DrawRect(OfFundo, CX, Topo, CL, Alto);
	};
	const auto Cartao = [&](float CX, float CY, float CL, float CA, bool bEscolhido, TFunction<void()> Faz)
	{
		const bool bEmCima = MouseEm(CX, CY, CL, CA);
		if (bEscolhido || bEmCima) DrawRect(bEscolhido ? OfTitulo : OfBorda, CX - 1.5f * S, CY - 1.5f * S, CL + 3.f * S, CA + 3.f * S);
		DrawRect(bEscolhido ? OfAceso : bEmCima ? FLinearColor(0.07f, 0.045f, 0.025f) : FLinearColor(0.012f, 0.009f, 0.008f), CX, CY, CL, CA);
		Botoes.Add({CX, CY, CL, CA, MoveTemp(Faz)});
	};

	const TArray<FObj> Receitas = Lista(F->Catalogo, TEXT("receitas"));
	const float X1 = X, L1 = 300.f * S, X2 = X1 + L1 + 20.f * S, L2 = 568.f * S, X3 = X2 + L2 + 20.f * S, L3 = 420.f * S, M = 22.f * S;
	Coluna(X1, L1);
	Coluna(X2, L2);
	Coluna(X3, L3);
	if (Receitas.Num() == 0)
	{
		if (F->Procurando()) Escrever(TEXT("Olhando a sua mochila..."), X2 + M, Topo + M, 20.f, OfFraco);
		else Botao(TEXT("Tentar de novo"), X2 + M, Topo + M, 200.f * S, 44.f * S, true, [F]() { F->BuscarOficina(); });
		AvisoDaBancada(F->Problema, X, Y + A, L - 320.f * S);
		return;
	}

	// ---------------------------------------------------------------- o que forjar
	FObj Qual = Receitas[0];
	float C = Topo + 12.f * S;
	FString Ultimo;
	for (const FObj& R : Receitas)
	{
		const FString Id = Txt(R, TEXT("id")), Dele = Txt(R, TEXT("grupo"));
		const bool bEscolhida = Id == F->QualReceita, bDa = Sim(R, TEXT("da"));
		if (bEscolhida) Qual = R;
		if (Dele != Ultimo)
		{
			Ultimo = Dele;
			Escrever(NomeDoGrupo(Ultimo), X1 + M, C + 6.f * S, 16.f, OfTitulo);
			C += 34.f * S;
		}
		Cartao(X1 + 12.f * S, C, L1 - 24.f * S, 50.f * S, bEscolhida, [F, Id]() { F->Escolher(Id, FString()); });
		IconeDaReceita(Id, CorDoMetal(TEXT("aco")), X1 + 18.f * S, C + 5.f * S, 40.f * S);
		Escrever(Txt(R, TEXT("titulo")), X1 + 66.f * S, C + (bDa ? 14.f : 5.f) * S, 18.f, OfTexto);
		if (!bDa) Escrever(TEXT("falta metal"), X1 + 66.f * S, C + 28.f * S, 14.f, OfFalta);
		C += 57.f * S;
	}
	C += 8.f * S;
	for (const FObj& P : Lista(Z->Quadro, TEXT("meus")))
		if (Txt(P, TEXT("tipo")) == TEXT("encomenda") && C < Topo + Alto - 60.f * S)
			C += Paragrafo(TEXT("Encomenda: ") + Txt(P, TEXT("titulo")) + FString::Printf(TEXT(" (nota %d ou mais)"), Int(P, TEXT("total"))), X1 + M, C, L1 - 2.f * M, 15.f, FLinearColor(0.4f, 0.75f, 1.f)) + 6.f * S;

	// ---------------------------------------------------------------- com que metal
	const TArray<FObj> Metais = Lista(Qual, TEXT("metais"));
	FObj Metal = Metais.Num() > 0 ? Metais[0] : FObj();
	for (const FObj& U : Metais) if (Txt(U, TEXT("id")) == F->QualMaterial) Metal = U;
	const FString QualId = Txt(Qual, TEXT("id"));
	C = Topo + M;
	DrawRect(OfBorda, X2 + M, C, 96.f * S, 96.f * S);
	DrawRect(FLinearColor(0.008f, 0.006f, 0.005f), X2 + M + 1.5f * S, C + 1.5f * S, 93.f * S, 93.f * S);
	IconeDaReceita(QualId, CorDoMetal(Txt(Metal, TEXT("id"))), X2 + M + 6.f * S, C + 6.f * S, 84.f * S);
	Escrever(Txt(Qual, TEXT("titulo")), X2 + M + 116.f * S, C + 2.f * S, 29.f, OfTexto);
	Paragrafo(Txt(Qual, TEXT("texto")), X2 + M + 116.f * S, C + 44.f * S, L2 - 2.f * M - 116.f * S, 17.f, OfTexto);
	C += 116.f * S;
	Escrever(TEXT("Metal"), X2 + M, C, 18.f, OfTitulo);
	C += 32.f * S;
	for (const FObj& U : Metais)
	{
		const FString Id = Txt(U, TEXT("id"));
		const bool bBasta = Txt(U, TEXT("falta")).IsEmpty();
		Cartao(X2 + M, C, L2 - 2.f * M, 62.f * S, Id == Txt(Metal, TEXT("id")), [F, Id]() { F->Escolher(FString(), Id); });
		Imagem(TEXT("ic_barra"), X2 + M + 12.f * S, C + 7.f * S, 48.f * S, 48.f * S, CorDoMetal(Id));
		Escrever(Txt(U, TEXT("nome")), X2 + M + 76.f * S, C + 9.f * S, 19.f, OfTexto);
		Escrever(Txt(U, TEXT("dito")), X2 + M + 76.f * S, C + 35.f * S, 15.f, OfFraco);
		Escrever(FString::Printf(TEXT("pede %d"), Int(U, TEXT("pede"))), X2 + L2 - M - 120.f * S, C + 9.f * S, 18.f, OfTexto);
		Escrever(FString::Printf(TEXT("%s %d"), bBasta ? TEXT("você tem") : TEXT("só tem"), Int(U, TEXT("tem"))), X2 + L2 - M - 120.f * S, C + 34.f * S, 15.f, bBasta ? OfBom : OfFalta);
		C += 72.f * S;
	}

	// ---------------------------------------------------------------- o que prender nela
	const TArray<FObj> Cabos = Lista(F->Catalogo, TEXT("complementos"));
	if (!Txt(Qual, TEXT("arma")).IsEmpty() && Cabos.Num() > 0)
	{
		C += 8.f * S;
		Escrever(TEXT("Preso na arma, se quiser"), X2 + M, C, 18.f, OfTitulo);
		C += 32.f * S;
		for (const FObj& U : Cabos)
		{
			if (C > Topo + Alto - 74.f * S) break;
			const FString Id = Txt(U, TEXT("id"));
			const bool bPreso = Id == F->QualComplemento;
			Cartao(X2 + M, C, L2 - 2.f * M, 62.f * S, bPreso, [F, Id]() { F->AlternarComplemento(Id); });
			Imagem(FName(*Id), X2 + M + 12.f * S, C + 7.f * S, 48.f * S, 48.f * S);
			Escrever(Txt(U, TEXT("nome")), X2 + M + 76.f * S, C + 9.f * S, 19.f, OfTexto);
			Escrever(Txt(U, TEXT("faz")), X2 + M + 76.f * S, C + 35.f * S, 15.f, OfFraco);
			Escrever(bPreso ? TEXT("vai preso") : TEXT("prender"), X2 + L2 - M - 100.f * S, C + 20.f * S, 15.f, bPreso ? OfBom : OfFraco);
			C += 72.f * S;
		}
	}

	// ---------------------------------------------------------------- o que muda na luta
	const TArray<FObj> Lutas = Lista(Metal, TEXT("lutas"));
	const float Dentro = L3 - 2.f * M;
	C = Topo + M;
	if (Lutas.Num() > 0)
	{
		Escrever(TEXT("O que muda na luta"), X3 + M, C, 25.f, OfTexto);
		C += 40.f * S;
		const FString Com = Txt(F->Catalogo, TEXT("com"));
		C += Paragrafo(TEXT("Golpes até o bicho cair: ") + (Com.IsEmpty() ? FString(TEXT("com a arma da estrada")) : TEXT("com ") + Com) + TEXT(" e com esta."), X3 + M, C, Dentro, 15.f, OfFraco) + 14.f * S;
		for (const FObj& U : Lutas)
		{
			const int32 Antes = Int(U, TEXT("antes")), De = Int(U, TEXT("de")), Ate = Int(U, TEXT("ate"));
			const bool bPior = Antes > 0 && (De <= 0 || De > Antes);
			Escrever(Txt(U, TEXT("nome")), X3 + M, C, 19.f, OfTexto);
			Escrever(DitoDaTroca(Antes, De, Ate), X3 + M, C + 25.f * S, 17.f, De <= 0 || bPior ? OfFalta : OfTitulo);
			// um quadrado por golpe: cheio é o que ela ainda leva, apagado é o que você deixa de dar
			const int32 Maior = FMath::Max(FMath::Max3(Antes, De, Ate), De > 0 ? 1 : 12), Total = FMath::Min(Maior, 24);      // luta comprida: cada quadrado vale mais de um golpe
			const auto Quadros = [Maior, Total](int32 Golpes) { return Maior <= Total ? Golpes : FMath::RoundToInt32(static_cast<float>(Golpes * Total) / static_cast<float>(Maior)); };
			const int32 Cheios = Quadros(De), Talvez = Quadros(Ate);
			const float Cada = Dentro / static_cast<float>(Total);
			for (int32 i = 0; i < Total; ++i)
			{
				const bool bCheio = i < Cheios, bTalvez = !bCheio && De > 0 && i < Talvez;
				const float QX = X3 + M + static_cast<float>(i) * Cada;
				DrawRect(De <= 0 ? FLinearColor(0.35f, 0.10f, 0.07f) : OfBorda, QX, C + 53.f * S, Cada - 4.f * S, 14.f * S);
				DrawRect(De <= 0 ? FLinearColor(0.12f, 0.035f, 0.025f) : bCheio ? OfTitulo : bTalvez ? FLinearColor(0.38f, 0.24f, 0.07f) : FLinearColor(0.012f, 0.009f, 0.008f),
					QX + 1.5f * S, C + 54.5f * S, Cada - 7.f * S, 11.f * S);
			}
			C += 88.f * S;
		}
		C += Paragrafo(TEXT("Só com o ataque comum: as suas habilidades encurtam a luta. Quanto melhor você forjar, mais perto do número menor."), X3 + M, C, Dentro, 15.f, OfFraco);
	}
	else
	{
		Escrever(Txt(Qual, TEXT("arma")).IsEmpty() ? TEXT("Esta peça não é de luta") : TEXT("De outro caminho"), X3 + M, C, 25.f, OfTexto);
		Paragrafo(Txt(Qual, TEXT("fora")), X3 + M, C + 44.f * S, Dentro, 18.f, OfTexto);
	}
	const FString Cuidado = Txt(Qual, TEXT("cuidado"));
	const float CuidadoAlto = Paragrafo(Cuidado, 0.f, 0.f, Dentro, 17.f, OfTexto, true);
	C = Topo + Alto - M - CuidadoAlto;
	DrawRect(OfBorda, X3 + M, C - 42.f * S, Dentro, 1.5f * S);
	Escrever(TEXT("Cuidado com"), X3 + M, C - 30.f * S, 16.f, OfTitulo);
	Paragrafo(Cuidado, X3 + M, C, Dentro, 17.f, OfTexto);

	// ---------------------------------------------------------------- acender
	const FString Falta = Txt(Metal, TEXT("falta"));
	const float BL = 290.f * S, BY = Y + A - 60.f * S;
	if (Falta.IsEmpty()) Botao(TEXT("Acender a forja (Enter)"), X + L - BL, BY, BL, 58.f * S, true, [F]() { F->Acender(); });
	else
	{
		DrawRect(OfBorda, X + L - BL - 1.5f * S, BY - 1.5f * S, BL + 3.f * S, 61.f * S);
		DrawRect(FLinearColor(0.03f, 0.024f, 0.02f), X + L - BL, BY, BL, 58.f * S);
		Escrever(TEXT("Falta metal"), X + L - BL / 2.f, BY + 18.f * S, 17.f, OfFraco, true);
	}
	if (!F->Problema.IsEmpty()) AvisoDaBancada(F->Problema, X, Y + A, L - BL - 30.f * S);
	else if (Falta.IsEmpty())
		Paragrafo(FString::Printf(TEXT("Vai gastar %d de %s, só quando a peça ficar pronta. Se precisar sair no meio, ela espera."), Int(Metal, TEXT("pede")), *Txt(Metal, TEXT("nome")).ToLower()), X, BY + 6.f * S, L - BL - 40.f * S, 17.f, OfTexto);
	else Paragrafo(Falta, X, BY + 6.f * S, L - BL - 40.f * S, 18.f, OfFalta);
	if (F->Pedindo()) EsperaDaBancada(TEXT("A forja"), X, Topo, L, Y + A - Topo);
}
