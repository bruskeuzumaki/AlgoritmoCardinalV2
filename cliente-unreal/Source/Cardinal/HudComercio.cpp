// A casa de leilões, as encomendas e a fundição, numa janela só. A tela só mostra e pede: preço, prazo, imposto e quem pode o quê são do servidor.
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor CmTexto(0.93f, 0.88f, 0.76f), CmTitulo(0.95f, 0.65f, 0.2f), CmFraco(0.58f, 0.52f, 0.43f), CmConta(1.f, 0.8f, 0.52f), CmAlerta(1.f, 0.45f, 0.25f), CmBom(0.5f, 0.85f, 0.55f), CmBorda(0.55f, 0.36f, 0.12f, 0.9f);

	FString CmDito(const FString& Nome)
	{
		return Nome == TEXT("epica") ? FString(TEXT("épica")) : Nome == TEXT("lendaria") ? FString(TEXT("lendária")) : Nome == TEXT("aco") ? FString(TEXT("aço")) : Nome.Replace(TEXT("_"), TEXT(" "));
	}

	FString CmDaObra(const FObj& O)
	{
		const FString Nome = Txt(O, TEXT("nome"));
		return (Nome.IsEmpty() ? Txt(O, TEXT("titulo")) : Nome) + TEXT("  ·  nota ") + FString::FromInt(FMath::RoundToInt32(Num(O, TEXT("nota"))));
	}

	/** O próximo valor de uma lista de textos, voltando ao começo no fim. */
	FString CmProximo(const TArray<FString>& Todos, const FString& Atual, int32 Passo)
	{
		if (Todos.Num() == 0) return Atual;
		const int32 Aqui = Todos.IndexOfByKey(Atual);
		return Todos[((Aqui < 0 ? 0 : Aqui) + Passo + Todos.Num() * 4) % Todos.Num()];
	}

	int32 CmQuantos(const FObj& Perfil, const FString& Material)
	{
		int32 N = 0;
		for (const FObj& I : Lista(Perfil, TEXT("inventario"))) if (Txt(I, TEXT("material")) == Material) ++N;
		return N;
	}
}

void ACardinalHud::Comercio(ACardinalZona* Z, float W, float H)
{
	const float L = 1000.f * S, A = 780.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 6.f * S, M = 26.f * S;
	const FObj P = Z->Perfil;
	Caixa(X, Y, L, A);
	Escrever(TEXT("Casa de leilões"), X + M, Y + 16.f * S, 28.f, CmTitulo);
	Botao(TEXT("Fechar (E)"), X + L - M - 112.f * S, Y + 18.f * S, 112.f * S, 34.f * S, false, [Z]() { Z->Fechar(); });
	Imagem(TEXT("moeda"), X + L - M - 330.f * S, Y + 19.f * S, 30.f * S, 30.f * S);
	Escrever(FString::FromInt(Int(P, TEXT("moedas"))), X + L - M - 292.f * S, Y + 22.f * S, 19.f, CmConta);

	const TCHAR* Rotulos[] = {TEXT("Leilão"), TEXT("Encomendas"), TEXT("Fundição")};
	for (int32 i = 0; i < 3; ++i)
		Botao(Rotulos[i], X + M + static_cast<float>(i) * 168.f * S, Y + 62.f * S, 160.f * S, 36.f * S, Z->AbaDoComercio == i, [Z, i]() { Z->MudarAbaDoComercio(i); });
	float C = Y + 112.f * S;
	const float Largo = L - 2.f * M, Pe = Y + A - 40.f * S;

	// ---------------------------------------------------------------- o leilão
	if (Z->AbaDoComercio == 0)
	{
		if (Z->ObraParaVender != 0)
		{
			const int32 Obra = Z->ObraParaVender;
			FString Nome = TEXT("a lâmina");
			for (const FObj& U : Lista(P, TEXT("armas"))) if (Int(U, TEXT("id")) == Obra) Nome = CmDaObra(U);
			DrawRect(FLinearColor(0.07f, 0.055f, 0.03f, 0.9f), X + M, C, Largo, 112.f * S);
			Escrever(TEXT("Pôr à venda: ") + Nome, X + M + 14.f * S, C + 10.f * S, 18.f, CmTitulo);
			Escrever(TEXT("O preço é o da Guilda (pelo valor da peça). Você escolhe só o prazo, e se aceita quem queira comprar já."), X + M + 14.f * S, C + 38.f * S, 14.f, CmFraco);
			TArray<int32> Dias;
			if (const TArray<TSharedPtr<FJsonValue>>* Ds = nullptr; Z->Leilao.IsValid() && Z->Leilao->TryGetArrayField(TEXT("duracoes"), Ds) && Ds) for (const TSharedPtr<FJsonValue>& V : *Ds) Dias.Add(static_cast<int32>(V->AsNumber()));
			for (int32 i = 0; i < Dias.Num() && i < 4; ++i)
			{
				const int32 D = Dias[i];
				Botao(FString::Printf(TEXT("%d dias"), D), X + M + 14.f * S + static_cast<float>(i) * 118.f * S, C + 66.f * S, 110.f * S, 34.f * S, Z->DiasDoLeilao == D, [Z, D]() { Z->DiasDoLeilao = D; });
			}
			Botao(Z->bCompreJa ? TEXT("Compre já: sim") : TEXT("Compre já: não"), X + M + 380.f * S, C + 66.f * S, 190.f * S, 34.f * S, false, [Z]() { Z->bCompreJa = !Z->bCompreJa; });
			Botao(TEXT("Pôr no leilão"), X + L - M - 340.f * S, C + 66.f * S, 190.f * S, 34.f * S, true, [Z, Obra]() { Z->NoLeilao(TEXT("anunciar"), Obra); });
			Botao(TEXT("Agora não"), X + L - M - 140.f * S, C + 66.f * S, 126.f * S, 34.f * S, false, [Z]() { Z->ObraParaVender = 0; });
			C += 124.f * S;
		}
		const FObj Q = Z->Leilao;
		if (!Q.IsValid())
		{
			Escrever(TEXT("Consultando a casa..."), X + M, C, 18.f, CmFraco);
			return;
		}
		// filtros: a lista inteira é filtrada no servidor, não só a página que se vê
		TArray<FString> FPecas{FString()}, FRaridades{FString()};
		const auto Juntar = [&Q](const TCHAR* Campo, TArray<FString>& Para)
		{
			if (const TArray<TSharedPtr<FJsonValue>>* Vs = nullptr; Q->TryGetArrayField(Campo, Vs) && Vs) for (const TSharedPtr<FJsonValue>& V : *Vs) Para.Add(V->AsString());
		};
		Juntar(TEXT("receitas"), FPecas);
		Juntar(TEXT("raridades"), FRaridades);
		Botao(TEXT("Peça: ") + (Z->FiltroDaPeca.IsEmpty() ? FString(TEXT("todas")) : CmDito(Z->FiltroDaPeca)), X + M, C, 200.f * S, 32.f * S, !Z->FiltroDaPeca.IsEmpty(),
			[Z, FPecas]() { Z->FiltroDaPeca = CmProximo(FPecas, Z->FiltroDaPeca, 1); Z->PaginaDoLeilao = 0; Z->NoLeilao(TEXT("ver")); });
		Botao(TEXT("Raridade: ") + (Z->FiltroDaRaridade.IsEmpty() ? FString(TEXT("todas")) : CmDito(Z->FiltroDaRaridade)), X + M + 210.f * S, C, 230.f * S, 32.f * S, !Z->FiltroDaRaridade.IsEmpty(),
			[Z, FRaridades]() { Z->FiltroDaRaridade = CmProximo(FRaridades, Z->FiltroDaRaridade, 1); Z->PaginaDoLeilao = 0; Z->NoLeilao(TEXT("ver")); });
		C += 42.f * S;
		const TArray<FObj> Lotes = Lista(Q, TEXT("lotes"));
		if (Lotes.Num() == 0) Escrever(TEXT("Nenhuma peça à venda agora. A Guilda repõe o estoque quando alguém lhe vende uma peça de lote."), X + M, C, 16.f, CmFraco);
		for (const FObj& Lote : Lotes)
		{
			if (C > Pe - 56.f * S) break;
			const FObj O = Sub(Lote, TEXT("obra"));
			const int32 Id = Int(Lote, TEXT("id")), Proximo = Int(Lote, TEXT("proximo_lance")), Fixo = Int(Lote, TEXT("compre_ja"));
			const bool bMeu = Sim(Lote, TEXT("meu")), bLidero = Sim(Lote, TEXT("lidero"));
			const int32 Lance = Int(Lote, TEXT("lance"));
			Escrever(CmDaObra(O), X + M, C, 17.f, FLamina::CorDaRaridade(FLamina::QualRaridade(Txt(O, TEXT("raridade")))));
			FString Linha = CmDito(Txt(O, TEXT("raridade"))) + TEXT("  ·  ") + Txt(Lote, TEXT("vendedor")) + FString::Printf(TEXT("  ·  vale %d"), Int(Lote, TEXT("valor")));
			Linha += Lance > 0 ? FString::Printf(TEXT("  ·  lance %d%s"), Lance, bLidero ? TEXT(" (seu)") : TEXT("")) : FString(TEXT("  ·  sem lance"));
			if (Int(Lote, TEXT("maximo")) > 0) Linha += FString::Printf(TEXT("  ·  máximo %d"), Int(Lote, TEXT("maximo")));
			const int32 Dias = Int(Lote, TEXT("dias_restantes"));
			if (Proximo > 0) Linha += FString::Printf(TEXT("  ·  %d %s"), Dias, Dias == 1 ? TEXT("dia") : TEXT("dias"));
			Escrever(Linha, X + M, C + 22.f * S, 13.f, CmFraco);
			float BX = X + L - M;
			if (bMeu)
			{
				BX -= 130.f * S;
				if (Lance == 0) Botao(TEXT("Cancelar"), BX, C + 2.f * S, 130.f * S, 34.f * S, false, [Z, Id]() { Z->NoLeilao(TEXT("cancelar"), Id); });
				else Escrever(TEXT("tem lance"), BX + 20.f * S, C + 10.f * S, 15.f, CmFraco);
			}
			else
			{
				if (Fixo > 0)
				{
					BX -= 190.f * S;
					Botao(FString::Printf(TEXT("Comprar já: %d"), Fixo), BX, C + 2.f * S, 184.f * S, 34.f * S, true, [Z, Id]() { Z->NoLeilao(TEXT("comprar"), Id); });
				}
				if (Proximo > 0 && !bLidero)
				{
					BX -= 190.f * S;
					Botao(FString::Printf(TEXT("Lance: %d"), Proximo), BX, C + 2.f * S, 184.f * S, 34.f * S, Fixo <= 0, [Z, Id, Proximo]() { Z->NoLeilao(TEXT("lance"), Id, Proximo); });
				}
			}
			C += 50.f * S;
		}
		const int32 Paginas = FMath::Max(1, Int(Q, TEXT("paginas"))), Pg = Int(Q, TEXT("pagina"));
		Escrever(FString::Printf(TEXT("%d à venda  ·  página %d de %d"), Int(Q, TEXT("total")), Pg + 1, Paginas), X + M + 130.f * S, Pe + 7.f * S, 15.f, CmFraco);
		if (Pg > 0) Botao(TEXT("<"), X + M, Pe, 56.f * S, 32.f * S, false, [Z]() { Z->PaginaDoLeilao = FMath::Max(0, Z->PaginaDoLeilao - 1); Z->NoLeilao(TEXT("ver")); });
		if (Pg + 1 < Paginas) Botao(TEXT(">"), X + M + 64.f * S, Pe, 56.f * S, 32.f * S, false, [Z]() { ++Z->PaginaDoLeilao; Z->NoLeilao(TEXT("ver")); });
		Escrever(TEXT("5% da venda ficam com a Guilda."), X + L - M - 300.f * S, Pe + 7.f * S, 14.f, CmFraco);
		return;
	}

	// ---------------------------------------------------------------- a fundição
	if (Z->AbaDoComercio == 2)
	{
		C += Paragrafo(TEXT("Na fornalha o ferro bruto vira ferro refinado, e o refinado vira aço. Perde-se metade a cada passo, e o carvão se paga em moedas. A forja gasta o metal que você escolher: o refinado e o aço rendem mais por pedaço."), X + M, C, Largo, 16.f, CmTexto) + 14.f * S;
		Escrever(FString::Printf(TEXT("Na mochila:  ferro bruto %d   ·   ferro refinado %d   ·   aço %d"), CmQuantos(P, TEXT("ferro_bruto")), CmQuantos(P, TEXT("ferro_refinado")), CmQuantos(P, TEXT("aco"))), X + M, C, 18.f, CmConta);
		C += 44.f * S;
		const FObj F = Z->Fundicao;
		if (!F.IsValid())
		{
			Escrever(TEXT("Consultando a fornalha..."), X + M, C, 18.f, CmFraco);
			return;
		}
		const int32 Mais = FMath::Max(1, Int(F, TEXT("mais")));
		for (const FObj& R : Lista(F, TEXT("fundicao")))
		{
			const FString Produto = Txt(R, TEXT("produto")), De = Txt(R, TEXT("de"));
			const int32 Por = Int(R, TEXT("por")), Carvao = Int(R, TEXT("carvao"));
			Escrever(FString::Printf(TEXT("%s  <-  %d de %s, e %d moedas de carvão"), *CmDito(Produto), Por, *CmDito(De), Carvao), X + M, C + 6.f * S, 17.f, CmTexto);
			const int32 Pede = Int(R, TEXT("pede")), Tem = Int(F, TEXT("pecas"));
			const int32 Cabe = FMath::Min(Mais, CmQuantos(P, De) / FMath::Max(1, Por));
			const int32 Pode = Tem < Pede ? 0 : Carvao > 0 ? FMath::Min(Cabe, Int(P, TEXT("moedas")) / Carvao) : Cabe;
			Botao(TEXT("Fundir 1"), X + L - M - 340.f * S, C, 160.f * S, 34.f * S, Pode >= 1, [Z, Produto, Pode]() { if (Pode >= 1) Z->Fundir(Produto, 1); });
			Botao(FString::Printf(TEXT("Fundir %d"), FMath::Max(1, Pode)), X + L - M - 170.f * S, C, 170.f * S, 34.f * S, false, [Z, Produto, Pode]() { if (Pode >= 1) Z->Fundir(Produto, Pode); });
			if (Pode < 1) Escrever(Tem < Pede ? FString::Printf(TEXT("a fornalha pede %d peças forjadas por você (tem %d)"), Pede, Tem) : Carvao > 0 && CmQuantos(P, De) >= Por ? FString(TEXT("falta carvão (moedas)")) : FString(TEXT("falta metal")), X + M, C + 26.f * S, 13.f, CmAlerta);
			C += 56.f * S;
		}
		Paragrafo(TEXT("O ferro bruto sai do veio, ao sul da vila, e dos bichos de ferro do campo."), X + M, C + 10.f * S, Largo, 14.f, CmFraco);
		return;
	}

	// ---------------------------------------------------------------- as encomendas
	const FObj E = Z->Encomendas;
	const float Meio = 440.f * S;
	// à esquerda, o pedido que se escreve
	Escrever(TEXT("Pedir uma peça"), X + M, C, 20.f, CmTitulo);
	TArray<FString> Receitas, Raridades, Amigos;
	if (const TArray<TSharedPtr<FJsonValue>>* Pc = nullptr; E.IsValid() && E->TryGetArrayField(TEXT("pecas"), Pc) && Pc) for (const TSharedPtr<FJsonValue>& V : *Pc) Receitas.Add(V->AsString());
	if (const TArray<TSharedPtr<FJsonValue>>* Rar = nullptr; E.IsValid() && E->TryGetArrayField(TEXT("raridades"), Rar) && Rar) for (const TSharedPtr<FJsonValue>& V : *Rar) Raridades.Add(V->AsString());
	Amigos.Add(FString());
	if (const TArray<TSharedPtr<FJsonValue>>* Fs = nullptr; E.IsValid() && E->TryGetArrayField(TEXT("ferreiros"), Fs) && Fs) for (const TSharedPtr<FJsonValue>& V : *Fs) Amigos.Add(V->AsString());
	C += 36.f * S;
	const auto Linha = [&](const TCHAR* Rotulo, const FString& Valor, TFunction<void(int32)> Muda)
	{
		Escrever(Rotulo, X + M, C + 6.f * S, 15.f, CmFraco);
		Botao(TEXT("-"), X + M + 130.f * S, C, 34.f * S, 32.f * S, false, [Muda]() { Muda(-1); });
		Escrever(Valor, X + M + 175.f * S, C + 6.f * S, 16.f, CmTexto);
		Botao(TEXT("+"), X + M + 350.f * S, C, 34.f * S, 32.f * S, false, [Muda]() { Muda(1); });
		C += 40.f * S;
	};
	const int32 Custo = Sub(E, TEXT("receitas")).IsValid() ? Int(Sub(E, TEXT("receitas")), *Z->EncReceita) : 0;
	Linha(TEXT("Peça"), CmDito(Z->EncReceita), [Z, Receitas](int32 D) { Z->EncReceita = CmProximo(Receitas, Z->EncReceita, D); Z->EncReagentes = 0; Z->EncOuro = 0; Z->PrecoDaEncomenda(); });
	Linha(TEXT("Nota mínima"), FString::FromInt(Z->EncNota), [Z](int32 D) { Z->EncNota = FMath::Clamp(Z->EncNota + 5 * D, 0, 100); Z->PrecoDaEncomenda(); });
	Linha(TEXT("Raridade mínima"), CmDito(Z->EncRaridade), [Z, Raridades](int32 D) { Z->EncRaridade = CmProximo(Raridades, Z->EncRaridade, D); Z->PrecoDaEncomenda(); });
	Linha(TEXT("Ferro que você dá"), FString::Printf(TEXT("%d de %d"), Z->EncReagentes, Custo), [Z, Custo](int32 D) { Z->EncReagentes = FMath::Clamp(Z->EncReagentes + D, 0, FMath::Max(0, Custo)); Z->PrecoDaEncomenda(); });
	Linha(TEXT("Ouro"), FString::Printf(TEXT("%d (%d-%d)"), Z->EncOuro, Z->EncPiso, Z->EncTeto), [Z](int32 D) { Z->EncOuro = FMath::Clamp(Z->EncOuro + 10 * D, Z->EncPiso, Z->EncTeto); });
	Linha(TEXT("Para"), Z->EncPara.IsEmpty() ? FString(TEXT("quem aceitar")) : Z->EncPara, [Z, Amigos](int32 D) { Z->EncPara = CmProximo(Amigos, Z->EncPara, D); });
	C += 6.f * S;
	C += Paragrafo(TEXT("O ouro e o ferro ficam guardados até a entrega, e voltam se o pedido vencer. Para um ferreiro do mundo (quem já forjou): ele tem 2 dias; se recusar, o pedido vai ao quadro."), X + M, C, Meio - 20.f * S, 13.f, CmFraco) + 8.f * S;
	Botao(FString::Printf(TEXT("Publicar: %d moedas"), Z->EncOuro), X + M, C, 260.f * S, 38.f * S, Z->EncOuro > 0, [Z]() { Z->NasEncomendas(TEXT("publicar")); });

	// à direita, o que está no quadro
	const float RX = X + M + Meio + 20.f * S, RL = Largo - Meio - 20.f * S;
	DrawRect(FLinearColor(0.55f, 0.36f, 0.12f, 0.5f), RX - 12.f * S, Y + 112.f * S, 1.5f * S, A - 170.f * S);
	float RC = Y + 112.f * S;
	Escrever(TEXT("No quadro"), RX, RC, 20.f, CmTitulo);
	RC += 36.f * S;
	const TArray<FObj> Todas = Lista(E, TEXT("encomendas"));
	if (Todas.Num() == 0) Escrever(TEXT("Nada por enquanto."), RX, RC, 15.f, CmFraco);
	for (const FObj& En : Todas)
	{
		if (RC > Pe - 60.f * S) break;
		const int32 Id = Int(En, TEXT("id"));
		const bool bMinha = Sim(En, TEXT("minha")), bAceitei = Sim(En, TEXT("aceitei")), bAberta = Txt(En, TEXT("estado")) == TEXT("aberta");
		const FString Receita = Txt(En, TEXT("receita"));
		Escrever(CmDito(Receita) + FString::Printf(TEXT("  ·  nota %d+  ·  %s+"), Int(En, TEXT("nota_min")), *CmDito(Txt(En, TEXT("raridade_min")))), RX, RC, 15.f, bMinha ? CmConta : CmTexto);
		FString Quem = bMinha ? FString(TEXT("sua")) : TEXT("de ") + Txt(En, TEXT("de"));
		if (!Txt(En, TEXT("para")).IsEmpty()) Quem += Sim(En, TEXT("dirigida_a_mim")) ? FString(TEXT("  ·  para você")) : TEXT("  ·  para ") + Txt(En, TEXT("para"));
		if (!bAberta) Quem += TEXT("  ·  feita por ") + Txt(En, TEXT("aceita_por"));
		Escrever(FString::Printf(TEXT("%d moedas  ·  %d de ferro  ·  %s  ·  %d d"), Int(En, TEXT("ouro")), Int(En, TEXT("reagentes")), *Quem, Int(En, TEXT("dias_restantes"))), RX, RC + 34.f * S, 12.f, CmFraco);
		float BX = RX + RL;
		if (bMinha && bAberta)
		{
			BX -= 100.f * S;
			Botao(TEXT("Cancelar"), BX, RC + 2.f * S, 100.f * S, 30.f * S, false, [Z, Id]() { Z->NasEncomendas(TEXT("cancelar"), Id); });
		}
		else if (!bMinha && bAberta)
		{
			BX -= 90.f * S;
			Botao(TEXT("Aceitar"), BX, RC + 2.f * S, 90.f * S, 30.f * S, true, [Z, Id]() { Z->NasEncomendas(TEXT("aceitar"), Id); });
			if (Sim(En, TEXT("dirigida_a_mim")))
			{
				BX -= 96.f * S;
				Botao(TEXT("Recusar"), BX, RC + 2.f * S, 90.f * S, 30.f * S, false, [Z, Id]() { Z->NasEncomendas(TEXT("recusar"), Id); });
			}
		}
		else if (bAceitei)
		{
			// a melhor lâmina sua que serve: da peça pedida, feita por você, sem história gravada, fora de lote e com a nota pedida
			int32 Serve = 0;
			double Melhor = -1.0;
			for (const FObj& U : Lista(P, TEXT("armas")))
			{
				if (Txt(U, TEXT("receita")) != Receita || !Sim(U, TEXT("minha")) || Sim(U, TEXT("em_serie")) || Sim(U, TEXT("com_historia")) || Sim(U, TEXT("na_mao"))) continue;
				if (Num(U, TEXT("nota")) < Num(En, TEXT("nota_min")) || Num(U, TEXT("durabilidade")) < 0.9 || Num(U, TEXT("nota")) <= Melhor) continue;
				if (FLamina::QualRaridade(Txt(U, TEXT("raridade"))) < FLamina::QualRaridade(Txt(En, TEXT("raridade_min")))) continue;
				Melhor = Num(U, TEXT("nota"));
				Serve = Int(U, TEXT("id"));
			}
			BX -= 120.f * S;
			if (Serve != 0) Botao(TEXT("Entregar"), BX, RC + 2.f * S, 120.f * S, 30.f * S, true, [Z, Id, Serve]() { Z->NasEncomendas(TEXT("entregar"), Id, Serve); });
			else Escrever(TEXT("forje a peça"), BX + 6.f * S, RC + 8.f * S, 13.f, CmAlerta);
		}
		RC += 62.f * S;
	}
	Escrever(TEXT("Quem entrega paga 5% de imposto."), RX, Pe + 7.f * S, 14.f, CmFraco);
}

void ACardinalHud::SobreOComercio(ACardinalZona* Z, float W, float H)
{
	const float L = 1000.f * S, A = 780.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 6.f * S;
	const float M = 26.f * S;
	const float Agora = GetWorld()->GetTimeSeconds();
	const bool bTemAviso = !Z->AvisoDoComercio.IsEmpty() && Agora - Z->AvisoDoComercioEm < (Z->bAvisoRuim ? 600.f : 9.f);
	const float Meio = X + L / 2.f;
	const auto Veu = [&]() { DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.5f), X, Y + 104.f * S, L, A - 104.f * S); };

	if (Z->bEsperandoComercio)
	{
		const float Espera = Agora - Z->EsperandoComercioDesde;
		if (Espera < 0.3f) return;                       // resposta rápida não precisa de aviso: evita piscar
		Veu();
		Botoes.Reset();                                  // o véu cobre a janela: nada por baixo deve responder ao clique
		const float BL = 560.f * S, BA = 138.f * S, BX = Meio - BL / 2.f, BY = Y + A / 2.f - BA / 2.f;
		DrawRect(CmBorda, BX - 2.f * S, BY - 2.f * S, BL + 4.f * S, BA + 4.f * S);
		DrawRect(FLinearColor(0.045f, 0.04f, 0.035f, 0.98f), BX, BY, BL, BA);
		const int32 Pontos = static_cast<int32>(Agora * 3.f) % 4;
		Escrever(FString(TEXT("Aguarde")) + FString::ChrN(Pontos, TEXT('.')), Meio, BY + 18.f * S, 28.f, CmTitulo, true);
		Escrever(TEXT("A Guilda está respondendo. Não precisa apertar de novo."), Meio, BY + 62.f * S, 18.f, CmTexto, true);
		Escrever(FString::Printf(TEXT("esperando há %d s"), static_cast<int32>(Espera)), Meio, BY + 98.f * S, 15.f, CmFraco, true);
		return;
	}
	if (!bTemAviso) return;
	if (!Z->bAvisoRuim)
	{
		const float SX = X + 540.f * S, SL = L - 540.f * S - M, TX = SX + 12.f * S;
		const float Alt = FMath::Max(40.f * S, Paragrafo(Z->AvisoDoComercio, TX, 0.f, SL - 24.f * S, 15.f, CmBom, true) + 12.f * S);
		DrawRect(FLinearColor(0.04f, 0.14f, 0.06f, 0.95f), SX, Y + 58.f * S, SL, Alt);
		Paragrafo(Z->AvisoDoComercio, TX, Y + 64.f * S, SL - 24.f * S, 15.f, CmBom);
		return;
	}
	Veu();
	Botoes.Reset();
	const float BL = 640.f * S, Texto = Paragrafo(Z->AvisoDoComercio, 0.f, 0.f, BL - 60.f * S, 20.f, CmTexto, true);
	const float BA = 132.f * S + Texto, BX = Meio - BL / 2.f, BY = Y + A / 2.f - BA / 2.f;
	DrawRect(CmAlerta, BX - 2.f * S, BY - 2.f * S, BL + 4.f * S, BA + 4.f * S);
	DrawRect(FLinearColor(0.055f, 0.035f, 0.03f, 0.98f), BX, BY, BL, BA);
	Escrever(TEXT("Não foi possível"), Meio, BY + 16.f * S, 26.f, CmAlerta, true);
	Paragrafo(Z->AvisoDoComercio, BX + 30.f * S, BY + 60.f * S, BL - 60.f * S, 20.f, CmTexto);
	Botao(TEXT("Entendi"), Meio - 80.f * S, BY + BA - 54.f * S, 160.f * S, 38.f * S, true, [Z]() { Z->AvisoDoComercio.Empty(); });
}
