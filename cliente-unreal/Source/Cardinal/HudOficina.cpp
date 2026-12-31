// A oficina antes do fogo: o que forjar, com que materiais, e a peça nova ao lado da equipada.
// Tudo vem pronto do servidor (/api/forja/oficina): custo, o que falta, onde buscar e o dano. Quantos golpes um bicho aguenta não se mostra a quem joga (o autor, 31/12/2026).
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

	// as abas da lista, na ordem da tela; "simples" é o que não é arma e qualquer caminho faz
	struct FAba
	{
		const TCHAR* Grupo;
		const TCHAR* Nome;
		const TCHAR* Dito;
	};
	const FAba AbasDaLista[] = {
		{TEXT("sua"), TEXT("Para você"), TEXT("As armas que o seu caminho equipa.")},
		{TEXT("simples"), TEXT("Utilidades"), TEXT("Peças que todo caminho pode fazer.")},
		{TEXT("outra"), TEXT("Para outros"), TEXT("Armas que você não equipa. São para dar, vender ou cumprir encomendas.")}};

	FString DitoDaRaridade(const FString& Id)
	{
		return Id == TEXT("epica") ? FString(TEXT("épica")) : Id == TEXT("lendaria") ? FString(TEXT("lendária")) : Id;
	}

	FString ComSinal(int32 N) { return (N > 0 ? TEXT("+") : TEXT("")) + FString::FromInt(N); }

	/** "17 a 19", ou "17" se dá no mesmo. */
	FString Faixa(int32 De, int32 Ate)
	{
		return De == Ate ? FString::FromInt(De) : FString::Printf(TEXT("%d a %d"), De, Ate);
	}
}

void ACardinalHud::IconeDaReceita(const FString& Receita, const FLinearColor& Metal, float X, float Y, float Lado)
{
	const bool bFaca = Receita == TEXT("faca");
	if (bFaca || Receita == TEXT("espada_curta"))
	{
		const FLinearColor Guarnicao(0.85f, 0.62f, 0.30f);
		if (bFaca)
		{
			// a faca ocupa só o canto de baixo do desenho: cresce a partir dele, para ler tão bem quanto a espada
			Y -= Lado * 0.32f;
			Lado *= 1.32f;
		}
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
		DrawRect(bEscolhido ? OfAceso : bEmCima ? FLinearColor(0.028f, 0.021f, 0.016f) : FLinearColor(0.012f, 0.009f, 0.008f), CX, CY, CL, CA);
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
	for (const FObj& R : Receitas) if (Txt(R, TEXT("id")) == F->QualReceita) Qual = R;
	// três abas; a que está aberta é a da peça escolhida
	const FString DaAba = Txt(Qual, TEXT("grupo"));
	const bool bParaMim = DaAba == TEXT("sua");
	float C = Topo + 14.f * S;
	const float AbaL = (L1 - 36.f * S) / 3.f;
	float AbaX = X1 + 12.f * S;
	for (const FAba& Aba : AbasDaLista)
	{
		const bool bAberta = DaAba == Aba.Grupo;
		FString Primeira;
		for (const FObj& R : Receitas)
			if (Txt(R, TEXT("grupo")) == Aba.Grupo) { Primeira = Txt(R, TEXT("id")); break; }
		Cartao(AbaX, C, AbaL, 42.f * S, bAberta, [F, Primeira, bAberta]() { if (!bAberta && !Primeira.IsEmpty()) F->Escolher(Primeira, FString()); });
		Escrever(Aba.Nome, AbaX + AbaL / 2.f, C + 12.f * S, 14.f, bAberta ? OfTitulo : OfTexto, true);
		AbaX += AbaL + 6.f * S;
	}
	C += 56.f * S;
	for (const FAba& Aba : AbasDaLista)
		if (DaAba == Aba.Grupo) C += Paragrafo(Aba.Dito, X1 + M, C, L1 - 2.f * M, 14.f, OfFraco) + 10.f * S;
	for (const FObj& R : Receitas)
	{
		if (Txt(R, TEXT("grupo")) != DaAba) continue;
		const FString Id = Txt(R, TEXT("id"));
		const bool bDa = Sim(R, TEXT("da"));
		Cartao(X1 + 12.f * S, C, L1 - 24.f * S, 50.f * S, Id == F->QualReceita, [F, Id]() { F->Escolher(Id, FString()); });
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
	Escrever(TEXT("Materiais"), X2 + M, C, 18.f, OfTitulo);
	C += 34.f * S;
	const auto ComoMetal = [](const FObj& U)
	{
		FMaterialNaTela O;
		O.Id = Txt(U, TEXT("id"));
		O.Nome = Txt(U, TEXT("nome"));
		O.bBasta = Txt(U, TEXT("falta")).IsEmpty();
		O.Linha = FString::Printf(TEXT("precisa de %d, %s %d"), Int(U, TEXT("pede")), O.bBasta ? TEXT("você tem") : TEXT("só tem"), Int(U, TEXT("tem")));
		O.Detalhe = Int(U, TEXT("dano_ate")) > 0 ? TEXT("dano ") + Faixa(Int(U, TEXT("dano_de")), Int(U, TEXT("dano_ate"))) : Txt(U, TEXT("dito"));
		O.Icone = TEXT("ic_barra");
		O.Tinta = CorDoMetal(O.Id);
		return O;
	};
	EspacoDeMaterial(TEXT("Metal principal"), ComoMetal(Metal), X2 + M, C, L2 - 2.f * M, TEXT("Trocar"), [F]() { F->AbrirSeletor(ESeletor::Metal); });
	C += 96.f * S;
	const TArray<FObj> Cabos = Lista(F->Catalogo, TEXT("complementos"));
	TArray<FMaterialNaTela> Presos;
	if (!Txt(Qual, TEXT("arma")).IsEmpty())
	{
		FMaterialNaTela Nenhum;
		Nenhum.Nome = TEXT("Nenhum");
		Nenhum.Linha = Cabos.Num() > 0 ? TEXT("Não equipado") : TEXT("Você não tem nenhum na mochila");
		Nenhum.Detalhe = TEXT("A arma sai sem complemento.");
		Nenhum.bApagada = true;
		Presos.Add(Nenhum);
		for (const FObj& U : Cabos)
		{
			FMaterialNaTela O;
			O.Id = Txt(U, TEXT("id"));
			O.Nome = Txt(U, TEXT("nome"));
			O.Linha = O.Id == F->QualComplemento ? FString(TEXT("Equipado")) : FString::Printf(TEXT("você tem %d"), Int(U, TEXT("tem")));
			O.Detalhe = Txt(U, TEXT("faz"));
			O.Icone = FName(*O.Id);
			Presos.Add(O);
		}
		FMaterialNaTela Agora = Presos[0];
		for (const FMaterialNaTela& O : Presos) if (O.Id == F->QualComplemento) Agora = O;
		if (!Agora.Id.IsEmpty()) Agora.Linha = TEXT("Equipado. ") + Agora.Detalhe;
		TFunction<void()> Abrir;
		if (Cabos.Num() > 0) Abrir = [F]() { F->AbrirSeletor(ESeletor::Complemento); };
		EspacoDeMaterial(TEXT("Complemento da arma (opcional)"), Agora, X2 + M, C, L2 - 2.f * M, Agora.Id.IsEmpty() ? TEXT("Escolher") : TEXT("Trocar"), MoveTemp(Abrir));
	}

	// ---------------------------------------------------------------- como sair boa: a forma e o banho certo para este metal
	const FString Dica = Txt(Qual, TEXT("cuidado")) + TEXT(" ") + Txt(Metal, TEXT("conselho"));
	const float Largo = L2 - 2.f * M, DicaAlta = Paragrafo(Dica, 0.f, 0.f, Largo, 16.f, OfTexto, true);
	C = Topo + Alto - M + 6.f * S - DicaAlta;
	DrawRect(OfBorda, X2 + M, C - 36.f * S, Largo, 1.5f * S);
	Escrever(TEXT("Para sair boa"), X2 + M, C - 26.f * S, 16.f, OfTitulo);
	Paragrafo(Dica, X2 + M, C, Largo, 16.f, OfTexto);

	// ---------------------------------------------------------------- a peça nova ao lado da equipada
	const float Dentro = L3 - 2.f * M;
	C = Topo + M;
	if (bParaMim)
	{
		Escrever(TEXT("Comparada com a sua arma"), X3 + M, C, 23.f, OfTexto);
		C += 38.f * S;
		const FObj Atual = Sub(F->Catalogo, TEXT("atual"));
		const float Meia = (Dentro - 10.f * S) / 2.f, CaixaAlta = 116.f * S;
		const auto Quadro = [&](float CX, const TCHAR* Rotulo, const FString& Nome, const FString& Detalhe, bool bNova)
		{
			DrawRect(bNova ? OfTitulo : OfBorda, CX - 1.5f * S, C - 1.5f * S, Meia + 3.f * S, CaixaAlta + 3.f * S);
			DrawRect(FLinearColor(0.012f, 0.009f, 0.008f), CX, C, Meia, CaixaAlta);
			Escrever(Rotulo, CX + 10.f * S, C + 7.f * S, 13.f, OfTitulo);
			const float Usado = Paragrafo(Nome, CX + 10.f * S, C + 26.f * S, Meia - 16.f * S, 16.f, OfTexto);
			Paragrafo(Detalhe, CX + 10.f * S, C + 28.f * S + Usado, Meia - 16.f * S, 13.f, OfFraco);
		};
		Quadro(X3 + M, TEXT("Equipada agora"), Txt(Atual, TEXT("nome")), Txt(Atual, TEXT("detalhe")), false);
		Quadro(X3 + M + Meia + 10.f * S, TEXT("Esta peça"), Txt(Qual, TEXT("titulo")), TEXT("De ") + Txt(Metal, TEXT("nome")).ToLower(), true);
		C += CaixaAlta + 20.f * S;

		const int32 Hoje = Int(Atual, TEXT("dano")), De = Int(Metal, TEXT("dano_de")), Ate = Int(Metal, TEXT("dano_ate"));
		const int32 MaisDe = Int(Metal, TEXT("mais_de")), MaisAte = Int(Metal, TEXT("mais_ate"));
		const float Cheia = Dentro - 156.f * S, Por = Cheia / static_cast<float>(FMath::Max3(1, Hoje, Ate));
		Escrever(TEXT("Dano do ataque comum"), X3 + M, C, 16.f, OfTitulo);
		C += 30.f * S;
		const auto BarraDeDano = [&](const TCHAR* Rotulo, int32 Certo, int32 Talvez, const FLinearColor& Cor)
		{
			Escrever(Rotulo, X3 + M, C, 16.f, OfTexto);
			const float BX = X3 + M + 74.f * S;
			DrawRect(OfBorda, BX, C + 3.f * S, Cheia, 14.f * S);
			DrawRect(FLinearColor(0.38f * Cor.R, 0.38f * Cor.G, 0.38f * Cor.B), BX, C + 3.f * S, static_cast<float>(Talvez) * Por, 14.f * S);
			DrawRect(Cor, BX, C + 3.f * S, static_cast<float>(Certo) * Por, 14.f * S);
			Escrever(Faixa(Certo, Talvez), BX + Cheia + 12.f * S, C - 1.f * S, 18.f, OfTexto);
			C += 32.f * S;
		};
		BarraDeDano(TEXT("Agora"), Hoje, Hoje, OfFraco);
		BarraDeDano(TEXT("Esta"), De, Ate, OfTitulo);
		const FString Compara = Txt(Metal, TEXT("compara"));
		const FLinearColor CorDaTroca = Compara == TEXT("sim") ? OfBom : Compara == TEXT("nao") ? OfFalta : OfTitulo;
		Escrever((MaisDe == MaisAte ? ComSinal(MaisDe) : ComSinal(MaisDe) + TEXT(" a ") + ComSinal(MaisAte)) + TEXT(" de dano"), X3 + M, C + 4.f * S, 26.f, CorDaTroca);
		C += 40.f * S;
		Escrever(Txt(Metal, TEXT("veredito")), X3 + M, C, 16.f, CorDaTroca);
		C += 40.f * S;

		const auto LinhaDaTabela = [&](const TCHAR* Rotulo, const FString& Agora, const FString& Nova)
		{
			DrawRect(OfBorda, X3 + M, C - 6.f * S, Dentro, 1.f * S);
			Escrever(Rotulo, X3 + M, C, 15.f, OfFraco);
			Escrever(Agora, X3 + M + 116.f * S, C, 15.f, OfTexto);
			Escrever(Nova, X3 + M + 250.f * S, C, 15.f, OfTexto);
			C += 32.f * S;
		};
		FString NomeDoPreso = TEXT("nenhum");
		for (const FMaterialNaTela& O : Presos) if (!O.Id.IsEmpty() && O.Id == F->QualComplemento) NomeDoPreso = O.Nome;
		LinhaDaTabela(TEXT(""), TEXT("agora"), TEXT("esta"));
		LinhaDaTabela(TEXT("Raridade"), DitoDaRaridade(Txt(Atual, TEXT("raridade"))), DitoDaRaridade(Txt(Metal, TEXT("raridade"))));
		LinhaDaTabela(TEXT("Complemento"), Txt(Atual, TEXT("complemento")).IsEmpty() ? FString(TEXT("nenhum")) : Txt(Atual, TEXT("complemento")), NomeDoPreso);
		C += 8.f * S;
		Paragrafo(TEXT("Quanto melhor você forjar, mais perto do dano maior."), X3 + M, C, Dentro, 15.f, OfFraco);
	}
	else
	{
		const FString DeQuem = Txt(Qual, TEXT("de_quem"));
		Escrever(DaAba == TEXT("simples") ? TEXT("Utilidade") : TEXT("Não é para você"), X3 + M, C, 23.f, OfTexto);
		C += 42.f * S;
		if (!DeQuem.IsEmpty())
		{
			Escrever(TEXT("Quem equipa"), X3 + M, C, 15.f, OfTitulo);
			Escrever(DeQuem, X3 + M, C + 22.f * S, 19.f, OfTexto);
			C += 62.f * S;
		}
		Paragrafo(Txt(Qual, TEXT("fora")), X3 + M, C, Dentro, 17.f, OfTexto);
	}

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
		Paragrafo((bParaMim || Txt(Qual, TEXT("arma")).IsEmpty() ? FString() : FString(TEXT("Você não poderá equipar esta arma. "))) + FString::Printf(TEXT("Gasta %d de %s, e só quando a peça fica pronta. Se você sair no meio, ela espera por você."), Int(Metal, TEXT("pede")), *Txt(Metal, TEXT("nome")).ToLower()), X, BY + 6.f * S, L - BL - 40.f * S, 17.f, OfTexto);
	else Paragrafo(Falta, X, BY + 6.f * S, L - BL - 40.f * S, 18.f, OfFalta);
	if (F->Seletor == ESeletor::Metal)
	{
		TArray<FMaterialNaTela> Escolhas;
		for (const FObj& U : Metais) Escolhas.Add(ComoMetal(U));
		EscolherMaterial(TEXT("Escolha o metal"), Escolhas, Txt(Metal, TEXT("id")), F->PaginaDoSeletor, W, H,
			[F](const FString& Id) { F->Escolher(FString(), Id); }, [F](int32 Para) { F->PaginaDoSeletor = Para; }, [F]() { F->AbrirSeletor(ESeletor::Nenhum); });
	}
	else if (F->Seletor == ESeletor::Complemento && Presos.Num() > 0)
		EscolherMaterial(TEXT("Escolha o complemento"), Presos, F->QualComplemento, F->PaginaDoSeletor, W, H,
			[F](const FString& Id) { F->EscolherComplemento(Id); }, [F](int32 Para) { F->PaginaDoSeletor = Para; }, [F]() { F->AbrirSeletor(ESeletor::Nenhum); });
	if (F->Pedindo()) EsperaDaBancada(TEXT("A forja"), X, Topo, L, Y + A - Topo);
}
