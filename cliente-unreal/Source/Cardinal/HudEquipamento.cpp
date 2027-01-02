// Equipamento (B, ou K já nas armas): o que você usa, tudo o que carrega, e a ficha do que está escolhido, comparada com a sua arma.
// Tomou o lugar de duas janelas, Bolsa e Armas (01/01/2027, desenho aprovado pelo autor).
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
	const FLinearColor EqTexto(0.93f, 0.88f, 0.76f);
	const FLinearColor EqTitulo(0.95f, 0.65f, 0.2f);
	const FLinearColor EqFraco(0.66f, 0.60f, 0.50f);
	const FLinearColor EqApagado(0.40f, 0.36f, 0.30f);
	const FLinearColor EqBom(0.45f, 0.82f, 0.38f);
	const FLinearColor EqRuim(1.f, 0.46f, 0.32f);
	const FLinearColor EqChama(1.f, 0.76f, 0.34f);
	const FLinearColor EqGravado(0.45f, 0.75f, 1.f);
	const FLinearColor EqBorda(0.30f, 0.21f, 0.11f, 0.95f);
	const FLinearColor EqFundo(0.022f, 0.016f, 0.012f, 0.97f);
	const FLinearColor EqEscuro(0.010f, 0.008f, 0.007f);
	constexpr int32 EqColunas = 6;
	constexpr int32 EqLinhas = 5;

	enum class EEqTipo : uint8 { Arma, Obra, Material };

	struct FEqItem
	{
		EEqTipo Tipo = EEqTipo::Material;
		FString Chave, Nome, Linha, Raridade, Icone, Vista, Historia, Material;
		FObj Dado;
		int32 Id = 0, Quantos = 1, Dano = 0, Peso = 0;
		bool bNaMao = false, bOutra = false, bEngasta = false, bPrende = false, bUnica = false;
		bool NaAba(int32 Aba) const
		{
			const int32 Minha = Tipo == EEqTipo::Arma ? 1 : Tipo == EEqTipo::Obra || bPrende ? 3 : 2;
			return Aba == 0 || Aba == Minha;
		}
	};

	FString EqDito(const FString& Nome)
	{
		return Nome == TEXT("aco") ? FString(TEXT("aço")) : Nome.Replace(TEXT("_"), TEXT(" "));
	}

	FString EqSinal(int32 N)
	{
		return N > 0 ? FString::Printf(TEXT("+%d"), N) : FString::FromInt(N);
	}

	/** O que a arma viveu, em uma linha. */
	FString EqVividos(const FObj& Arma)
	{
		const FObj V = Sub(Arma, TEXT("vividos"));
		const int32 Abates = Int(V, TEXT("abates")), Juntos = Int(V, TEXT("juntos")), Levantou = Int(V, TEXT("levantou"));
		FString Saida = Sim(Arma, TEXT("minha")) ? FString(TEXT("Feita por você. ")) : FString();
		if (Abates == 0) return Saida + TEXT("Ainda não viu nada.");
		Saida += Abates == 1 ? FString(TEXT("1 abate")) : FString::Printf(TEXT("%d abates"), Abates);
		if (Juntos > 0) Saida += FString::Printf(TEXT(", %d ao lado do grupo"), Juntos);
		if (Levantou > 0) Saida += FString::Printf(TEXT(". Levantou alguém %d vez(es)"), Levantou);
		return Saida + TEXT(".");
	}

	TArray<FEqItem> EqReunir(const FObj& P)
	{
		TArray<FEqItem> Todos;
		for (const FObj& U : Lista(P, TEXT("armas")))
		{
			FEqItem I;
			I.Tipo = EEqTipo::Arma;
			I.Dado = U;
			I.Id = Int(U, TEXT("id"));
			I.Chave = FString::Printf(TEXT("a%d"), I.Id);
			I.Nome = Txt(U, TEXT("nome"));
			I.Linha = Txt(U, TEXT("titulo")) + TEXT(" de ") + EqDito(Txt(U, TEXT("material"))) + FString::Printf(TEXT(", nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota"))));
			I.Raridade = Txt(U, TEXT("raridade"));
			I.Vista = Txt(U, TEXT("vista"));
			I.Icone = Txt(U, TEXT("icone"));
			I.Historia = Txt(U, TEXT("historia"));
			I.Dano = Int(U, TEXT("dano"));
			I.bNaMao = Sim(U, TEXT("na_mao"));
			I.bOutra = !Txt(U, TEXT("porque_nao")).IsEmpty();
			I.bUnica = Sim(U, TEXT("unica"));
			I.Peso = I.bNaMao ? 1000000 : I.bOutra ? 30000 : 50000 + I.Dano;      // a sua, as que servem pela força, e por fim as de outra classe
			Todos.Add(I);
		}
		for (const FObj& U : Lista(P, TEXT("inventario")))
		{
			const FString Material = Txt(U, TEXT("material")), Raridade = Txt(U, TEXT("raridade"));
			const FString Chave = TEXT("m") + Material + TEXT(":") + Raridade;
			FEqItem* Mesmo = Todos.FindByPredicate([&Chave](const FEqItem& Q) { return Q.Chave == Chave; });
			if (Mesmo)
			{
				++Mesmo->Quantos;
				continue;
			}
			FEqItem I;
			I.Dado = U;
			I.Chave = Chave;
			I.Material = Material;
			I.Nome = Txt(U, TEXT("nome"));
			I.Raridade = Raridade;
			I.Icone = Material;
			I.Historia = Txt(U, TEXT("texto"));
			I.bEngasta = Sim(U, TEXT("engasta"));
			I.bPrende = Sim(U, TEXT("prende"));
			I.Linha = I.bPrende ? TEXT("Complemento de arma") : I.bEngasta ? TEXT("Núcleo") : TEXT("Material");
			I.Peso = 20000 + 100 * FLamina::QualRaridade(Raridade);
			Todos.Add(I);
		}
		for (const FObj& U : Lista(P, TEXT("obras")))
		{
			const bool bTrincou = Sim(U, TEXT("trincou"));
			if (Sim(U, TEXT("entregue")) || (!bTrincou && Txt(U, TEXT("receita")) != TEXT("ferradura"))) continue;
			FEqItem I;
			I.Tipo = EEqTipo::Obra;
			I.Dado = U;
			I.Id = Int(U, TEXT("id"));
			I.Chave = FString::Printf(TEXT("o%d"), I.Id);
			I.Nome = Txt(U, TEXT("titulo")) + (bTrincou ? TEXT(" trincada") : TEXT(""));
			I.Linha = TEXT("De ") + EqDito(Txt(U, TEXT("material"))) + FString::Printf(TEXT(", nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota"))));
			I.Raridade = TEXT("normal");
			I.Icone = bTrincou ? TEXT("caco") : TEXT("ferradura");
			I.Historia = bTrincou ? TEXT("Os velhos guardam os cacos num balde. Metal que grita merece descanso.") : TEXT("Serve para uma encomenda da Guilda, se a nota bastar.");
			I.Peso = bTrincou ? 0 : 10000;
			Todos.Add(I);
		}
		Todos.Sort([](const FEqItem& Um, const FEqItem& Outro) { return Um.Peso != Outro.Peso ? Um.Peso > Outro.Peso : Um.Nome != Outro.Nome ? Um.Nome < Outro.Nome : Um.Chave < Outro.Chave; });
		return Todos;
	}
}

void ACardinalHud::Equipamento(ACardinalZona* Z, float W, float H)
{
	// o canto e o tamanho são os da janela "Você": as abas não fogem do mouse
	const float L = 1376.f * S, A = 826.f * S, X = 36.f * S, Margem = 24.f * S;
	const float Y = FMath::Max(0.f, FMath::Min((H - 720.f * S) / 2.f - 20.f * S, H - A - 6.f * S));
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const FObj P = Z->Perfil;
	if (!P.IsValid())
	{
		Escrever(TEXT("Carregando..."), X + Margem, Y + 84.f * S, 18.f, EqFraco);
		return;
	}
	const TArray<FEqItem> Todos = EqReunir(P);
	const FEqItem* Sua = Todos.FindByPredicate([](const FEqItem& I) { return I.bNaMao; });
	const FObj Comum = Sub(P, TEXT("arma_comum"));
	const int32 MeuDano = Sua ? Sua->Dano : Int(Comum, TEXT("dano"));
	const FEqItem* Vista = Todos.FindByPredicate([Z](const FEqItem& I) { return I.Chave == Z->ItemVisto; });
	if (!Vista) Vista = Sua ? Sua : Todos.Num() > 0 ? &Todos[0] : nullptr;

	const float Topo = Y + 76.f * S, Alto = A - 76.f * S - 24.f * S, M = 20.f * S;
	const auto Coluna = [&](float CX, float CL, const FLinearColor& Cor)
	{
		DrawRect(Cor, CX - 1.5f * S, Topo - 1.5f * S, CL + 3.f * S, Alto + 3.f * S);
		DrawRect(EqFundo, CX, Topo, CL, Alto);
	};
	const float X1 = X + Margem, L1 = 316.f * S, X2 = X1 + L1 + 18.f * S, L2 = 592.f * S, X3 = X2 + L2 + 18.f * S, L3 = 384.f * S;
	Coluna(X1, L1, EqBorda);
	Coluna(X2, L2, EqBorda);
	Coluna(X3, L3, Vista ? FLamina::CorDaRaridade(FLamina::QualRaridade(Vista->Raridade)) : EqBorda);

	EquipamentoEmUso(Z, Sua ? Sua->Dado : FObj(), X1 + M, Topo + M, L1 - 2.f * M, Topo + Alto - M);

	// ---------------------------------------------------------------- a bolsa
	const float Dentro = L2 - 2.f * M;
	float C = Topo + M;
	Escrever(TEXT("A sua bolsa"), X2 + M, C, 25.f, EqTexto);
	const int32 Carrega = Lista(P, TEXT("inventario")).Num(), Cabe = Int(P, TEXT("cabe_na_bolsa"));
	if (Cabe > 0) Escrever(FString::Printf(TEXT("Materiais: %d de %d"), Carrega, Cabe), X2 + L2 - M - 168.f * S, C + 7.f * S, 16.f, Carrega >= Cabe ? EqRuim : EqFraco);
	C += 44.f * S;
	static const TCHAR* NomeDaAba[] = {TEXT("Tudo"), TEXT("Armas"), TEXT("Materiais"), TEXT("Utilidades")};
	float BX = X2 + M;
	for (int32 i = 0; i < 4; ++i)
	{
		const float BL = (i == 0 ? 78.f : i == 1 ? 84.f : 112.f) * S;
		const bool bAcesa = Z->AbaDaBolsa == i;
		DrawRect(bAcesa ? EqTitulo : EqBorda, BX - 1.5f * S, C - 1.5f * S, BL + 3.f * S, 41.f * S);
		DrawRect(bAcesa ? FLinearColor(0.085f, 0.052f, 0.020f) : MouseEm(BX, C, BL, 38.f * S) ? FLinearColor(0.06f, 0.04f, 0.025f) : EqEscuro, BX, C, BL, 38.f * S);
		Escrever(NomeDaAba[i], BX + BL / 2.f, C + 9.f * S, 16.f, EqTexto, true);
		Botoes.Add({BX, C, BL, 38.f * S, [Z, i]() { Z->AbaDaBolsa = i; Z->PaginaDaBolsa = 0; }});
		BX += BL + 8.f * S;
	}
	C += 54.f * S;
	TArray<const FEqItem*> Mostra;
	for (const FEqItem& I : Todos) if (I.NaAba(Z->AbaDaBolsa)) Mostra.Add(&I);
	constexpr int32 Cabem = EqColunas * EqLinhas;
	const int32 Paginas = FMath::Max(1, FMath::DivideAndRoundUp(Mostra.Num(), Cabem)), Pagina = FMath::Clamp(Z->PaginaDaBolsa, 0, Paginas - 1);
	const float Vao = 9.f * S, Lado = (Dentro - static_cast<float>(EqColunas - 1) * Vao) / static_cast<float>(EqColunas);
	for (int32 i = 0; i < Cabem; ++i)
	{
		const float QX = X2 + M + static_cast<float>(i % EqColunas) * (Lado + Vao), QY = C + static_cast<float>(i / EqColunas) * (Lado + Vao);
		const int32 Qual = Pagina * Cabem + i;
		if (!Mostra.IsValidIndex(Qual))
		{
			Espaco(QX, QY, Lado, FString(), false, nullptr);
			continue;
		}
		const FEqItem& I = *Mostra[Qual];
		if (Vista && I.Chave == Vista->Chave) DrawRect(EqChama, QX - 2.5f * S, QY - 2.5f * S, Lado + 5.f * S, Lado + 5.f * S);
		Espaco(QX, QY, Lado, I.Raridade, I.bUnica, [&]()
		{
			const float Folga = Lado * 0.06f;
			if (I.Tipo == EEqTipo::Arma) IconeDaLamina(I.Vista, I.Icone, QX + Folga, QY + Folga, Lado - 2.f * Folga);
			else if (Textura(FName(*I.Icone))) Imagem(FName(*I.Icone), QX + 2.f * Folga, QY + 2.f * Folga, Lado - 4.f * Folga, Lado - 4.f * Folga);
			else Escrever(I.Nome.Left(2), QX + Lado / 2.f, QY + Lado * 0.3f, 24.f, EqTexto, true);
		});
		if (I.Quantos > 1)
		{
			const FString N = FString::FromInt(I.Quantos);
			Escrever(N, QX + Lado - (9.f + 9.5f * static_cast<float>(N.Len())) * S, QY + Lado - 27.f * S, 17.f, FLinearColor::White);
		}
		if (I.bNaMao) Escrever(TEXT("E"), QX + 9.f * S, QY + 4.f * S, 20.f, EqChama);
		else if (I.bOutra) Escrever(TEXT("x"), QX + 9.f * S, QY + 2.f * S, 20.f, EqFraco);
		else if (I.Tipo == EEqTipo::Arma && I.Dano > MeuDano) Escrever(TEXT("+"), QX + 8.f * S, QY + 1.f * S, 25.f, EqBom);
		const FString Chave = I.Chave;
		Botoes.Add({QX, QY, Lado, Lado, [Z, Chave]() { Z->ItemVisto = Chave; }});
	}
	C += static_cast<float>(EqLinhas) * (Lado + Vao) + 4.f * S;
	if (Mostra.Num() == 0) Escrever(TEXT("Nada aqui ainda."), X2 + L2 / 2.f, C - 3.f * (Lado + Vao), 18.f, EqFraco, true);
	Escrever(TEXT("+"), X2 + M, C - 3.f * S, 20.f, EqBom);
	Escrever(TEXT("mais forte que a sua"), X2 + M + 17.f * S, C, 15.f, EqFraco);
	Escrever(TEXT("E"), X2 + M + 184.f * S, C - 1.f * S, 16.f, EqChama);
	Escrever(TEXT("equipada"), X2 + M + 200.f * S, C, 15.f, EqFraco);
	Escrever(TEXT("x"), X2 + M + 282.f * S, C - 2.f * S, 16.f, EqFraco);
	Escrever(TEXT("de outra classe"), X2 + M + 297.f * S, C, 15.f, EqFraco);
	if (Paginas > 1)
	{
		const float PX = X2 + L2 - M - 120.f * S;
		if (Pagina > 0) Botao(TEXT("<"), PX, C - 6.f * S, 32.f * S, 32.f * S, false, [Z, Pagina]() { Z->PaginaDaBolsa = Pagina - 1; });
		Escrever(FString::Printf(TEXT("%d de %d"), Pagina + 1, Paginas), PX + 60.f * S, C, 15.f, EqFraco, true);
		if (Pagina + 1 < Paginas) Botao(TEXT(">"), PX + 88.f * S, C - 6.f * S, 32.f * S, 32.f * S, false, [Z, Pagina]() { Z->PaginaDaBolsa = Pagina + 1; });
	}
	const float R = Topo + Alto - 46.f * S;
	DrawRect(EqBorda, X2 + M, R - 12.f * S, Dentro, 1.5f * S);
	Imagem(TEXT("moeda"), X2 + M, R - 1.f * S, 28.f * S, 28.f * S);
	Escrever(FString::Printf(TEXT("%d moedas"), Int(P, TEXT("moedas"))), X2 + M + 38.f * S, R + 2.f * S, 18.f, EqChama);
	int32 Soma = 0;
	for (const FObj& U : Lista(P, TEXT("inventario"))) Soma += Int(U, TEXT("valor"));
	if (Soma > 0) Escrever(FString::Printf(TEXT("A Guilda paga %d pelos materiais"), Soma), X2 + M + 250.f * S, R + 4.f * S, 15.f, EqFraco);

	// ---------------------------------------------------------------- a ficha do escolhido
	const float X0 = X3 + M, D3 = L3 - 2.f * M, Fim = Topo + Alto - M;
	if (!Vista)
	{
		Paragrafo(TEXT("A sua bolsa está vazia. O que você caçar e forjar vem parar aqui."), X0, Topo + M, D3, 17.f, EqFraco);
		return;
	}
	const FEqItem& V = *Vista;
	C = Topo + M;
	constexpr float Retrato = 78.f;
	Espaco(X0, C, Retrato * S, V.Raridade, V.bUnica, [&]()
	{
		if (V.Tipo == EEqTipo::Arma) IconeDaLamina(V.Vista, V.Icone, X0 + 4.f * S, C + 4.f * S, (Retrato - 8.f) * S);
		else if (Textura(FName(*V.Icone))) Imagem(FName(*V.Icone), X0 + 9.f * S, C + 9.f * S, (Retrato - 18.f) * S, (Retrato - 18.f) * S);
	});
	const float NX = X0 + (Retrato + 14.f) * S, NL = D3 - (Retrato + 14.f) * S;
	float N1 = C + Paragrafo(V.Nome, NX, C, NL, 21.f, FLamina::CorDaRaridade(FLamina::QualRaridade(V.Raridade))) + 3.f * S;
	if (V.Tipo != EEqTipo::Obra)
	{
		Escrever(FLamina::NomeDaRaridade(V.Raridade), NX, N1, 15.f, FLamina::CorDaRaridade(V.Raridade));
		N1 += 21.f * S;
	}
	N1 += Paragrafo(V.Linha, NX, N1, NL, 15.f, EqFraco);
	if (V.bUnica)
	{
		Escrever(TEXT("Única no mundo"), NX, N1, 15.f, EqChama);
		N1 += 21.f * S;
	}
	C = FMath::Max(C + Retrato * S, N1) + 14.f * S;
	if (V.Tipo == EEqTipo::Arma)
	{
		const float Limite = BotoesDaArma(Z, V.Dado, X0, D3, Fim);
		C = FichaDaArma(V.Dado, MeuDano, X0, C, D3, Limite);
		// o que não cabe acima dos botões não se escreve por cima deles: a história vem antes do que ela viveu
		for (const FString& Frase : {V.Historia, EqVividos(V.Dado)})
		{
			if (Frase.IsEmpty() || C + Paragrafo(Frase, X0, C, D3, 15.f, EqFraco, true) > Limite) continue;
			C += Paragrafo(Frase, X0, C, D3, 15.f, EqFraco) + 6.f * S;
		}
		return;
	}
	if (V.Tipo == EEqTipo::Material)
	{
		C += Paragrafo(V.bPrende ? TEXT("Equipe numa arma, um por vez. Dá para tirar quando quiser, e ele volta inteiro.")
			: V.bEngasta ? TEXT("Serve de núcleo: dá brilho a uma arma, no fogo da oficina. Uma vez engastado, não sai mais.") : Sim(V.Dado, TEXT("apagado")) ? TEXT("Apagado demais para uma arma. Um mais raro serviria de núcleo.") : TEXT("Não serve de complemento nem de núcleo."), X0, C, D3, 16.f, EqTexto) + 10.f * S;
		const int32 Paga = Int(V.Dado, TEXT("valor"));
		Escrever(Paga > 0 ? FString::Printf(TEXT("A Guilda paga %d por um"), Paga) : FString(TEXT("A Guilda não compra")), X0, C, 16.f, Paga > 0 ? EqChama : EqFraco);
		C += 30.f * S;
		// quem vende precisa saber antes do que abre mão
		if (const FString Serve = Txt(V.Dado, TEXT("serve")); !Serve.IsEmpty()) C += Paragrafo(Serve, X0, C, D3, 15.f, EqTexto) + 8.f * S;
		if (Paga > 0)
		{
			const FString DoQue = V.Material, DeQual = V.Raridade;
			const int32 Tem = V.Quantos;
			if (Z->PertoDaMestra(1.5f))
			{
				const float Meio = (D3 - 10.f * S) / 2.f;
				Botao(FString::Printf(TEXT("Vender 1 (%d)"), Paga), X0, C, Tem > 1 ? Meio : D3, 38.f * S, false, [Z, DoQue, DeQual]() { Z->VenderMaterial(DoQue, DeQual, 1); });
				if (Tem > 1) Botao(FString::Printf(TEXT("Vender os %d (%d)"), Tem, Paga * Tem), X0 + Meio + 10.f * S, C, Meio, 38.f * S, false, [Z, DoQue, DeQual, Tem]() { Z->VenderMaterial(DoQue, DeQual, Tem); });
				C += 50.f * S;
			}
			else C += Paragrafo(TEXT("Para vender só isto, fale com a Mestra da Guilda."), X0, C, D3, 14.f, EqFraco) + 8.f * S;
		}
	}
	if (!V.Historia.IsEmpty()) Paragrafo(V.Historia, X0, C, D3, 15.f, EqFraco);

	// ---------------------------------------------------------------- o que dá para fazer
	if (!V.bPrende && !V.bEngasta) return;
	const FString Ocupado = Sua ? Txt(Sua->Dado, V.bPrende ? TEXT("complemento") : TEXT("encanto")) : FString();
	const bool bFalta = !Sua || (V.bPrende ? !Ocupado.IsEmpty() : !Z->PertoDaForja());
	const FString Aviso = !Sua ? FString(TEXT("Equipe primeiro uma arma forjada.")) : V.bPrende ? (Ocupado.IsEmpty() ? FString() : TEXT("A sua arma já tem ") + Ocupado + TEXT(". Tire-o antes, à esquerda."))
		: !Z->PertoDaForja() ? FString(TEXT("Só no fogo: chegue perto da oficina da vila.")) : Ocupado.IsEmpty() ? FString() : FString(TEXT("O núcleo que já está na sua arma se desfaz para dar lugar a este."));
	if (!Aviso.IsEmpty()) Paragrafo(Aviso, X0, Fim - 104.f * S, D3, 15.f, EqChama);
	const int32 IdDela = Sua ? Sua->Id : 0;
	const FString Material = V.Material, Raridade = V.Raridade;
	const bool bPrender = V.bPrende;
	AcaoDaFicha(bPrender ? TEXT("Equipar na sua arma") : TEXT("Engastar na sua arma"), X0, Fim - 54.f * S, D3, !bFalta, [Z, IdDela, Material, Raridade, bPrender]()
	{
		if (bPrender) Z->PrenderNaArma(IdDela, Material);
		else Z->Engastar(IdDela, Material, Raridade);
	});
}

void ACardinalHud::AcaoDaFicha(const FString& Texto, float X, float Y, float L, bool bVale, TFunction<void()> Faz)
{
	const float A = 54.f * S;
	const bool bEmCima = bVale && MouseEm(X, Y, L, A);
	DrawRect(bVale ? EqChama : EqBorda, X - 1.5f * S, Y - 1.5f * S, L + 3.f * S, A + 3.f * S);
	DrawRect(!bVale ? EqEscuro : bEmCima ? FLinearColor(0.75f, 0.33f, 0.05f) : FLinearColor(0.55f, 0.20f, 0.018f), X, Y, L, A);
	Escrever(Texto, X + L / 2.f, Y + 15.f * S, 19.f, bVale ? FLinearColor::White : EqApagado, true);
	if (bVale) Botoes.Add({X, Y, L, A, MoveTemp(Faz)});
}

void ACardinalHud::EquipamentoEmUso(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Arma, float X, float Y, float L, float Fim)
{
	const FObj P = Z->Perfil, Comum = Sub(P, TEXT("arma_comum"));
	const bool bTem = Arma.IsValid();
	float C = Y;
	Escrever(TEXT("O que você usa"), X, C, 25.f, EqTexto);
	C += 44.f * S;
	const float AltoDela = bTem ? 232.f * S : 204.f * S;
	DrawRect(EqTitulo, X - 1.5f * S, C - 1.5f * S, L + 3.f * S, AltoDela + 3.f * S);
	DrawRect(MouseEm(X, C, L, AltoDela) ? FLinearColor(0.05f, 0.034f, 0.02f) : FLinearColor(0.028f, 0.020f, 0.014f), X, C, L, AltoDela);
	constexpr float Grande = 124.f;
	IconeDaLamina(bTem ? Txt(Arma, TEXT("vista")) : Txt(Comum, TEXT("vista")), bTem ? Txt(Arma, TEXT("icone")) : FString(), X + (L - Grande * S) / 2.f, C + 8.f * S, Grande * S);
	float D = C + 136.f * S;
	D += ParagrafoNoMeio(bTem ? Txt(Arma, TEXT("nome")) : Txt(Comum, TEXT("nome")), X + L / 2.f, D, L - 20.f * S, 18.f, bTem ? FLamina::CorDaRaridade(FLamina::QualRaridade(Txt(Arma, TEXT("raridade")))) : EqTexto);
	if (bTem)
	{
		const float Fio = static_cast<float>(Num(Arma, TEXT("durabilidade"))), Base = C + AltoDela - 30.f * S;
		Escrever(TEXT("Fio"), X + 12.f * S, Base, 15.f, EqFraco);
		Medidor(X + 46.f * S, Base + 6.f * S, L - 112.f * S, 8.f * S, Fio, Fio < 0.25f ? EqRuim : Fio < 0.6f ? EqTitulo : FLinearColor(0.5f, 0.75f, 0.55f));
		Escrever(FString::Printf(TEXT("%d%%"), FMath::RoundToInt32(Fio * 100.f)), X + L - 54.f * S, Base, 15.f, EqTexto);
		const FString Chave = FString::Printf(TEXT("a%d"), Int(Arma, TEXT("id")));
		Botoes.Add({X, C, L, AltoDela, [Z, Chave]() { Z->ItemVisto = Chave; }});
	}
	else Escrever(TEXT("A que todos recebem"), X + L / 2.f, D + 4.f * S, 15.f, EqFraco, true);
	C += AltoDela + 14.f * S;

	// o que está dentro dela e o que vai preso nela
	const int32 Id = Int(Arma, TEXT("id"));
	const FString Nucleo = Txt(Arma, TEXT("encanto")), Preso = Txt(Arma, TEXT("complemento"));
	const auto Encaixe = [&](const TCHAR* Rotulo, const FString& Oque, const TCHAR* Vazio, TFunction<void()> Faz)
	{
		const float AE = 50.f * S;
		const bool bEmCima = Faz && MouseEm(X, C, L, AE);
		DrawRect(bEmCima ? EqTitulo : EqBorda, X - 1.5f * S, C - 1.5f * S, L + 3.f * S, AE + 3.f * S);
		DrawRect(EqEscuro, X, C, L, AE);
		Escrever(Rotulo, X + 12.f * S, C + 5.f * S, 14.f, EqFraco);
		Escrever(Oque.IsEmpty() ? FString(Vazio) : Oque, X + 12.f * S, C + 23.f * S, 16.f, Oque.IsEmpty() ? EqApagado : EqTexto);
		if (Faz)
		{
			Escrever(Oque.IsEmpty() ? TEXT("Ver") : TEXT("Tirar"), X + L - 32.f * S, C + 16.f * S, 15.f, bEmCima ? EqTitulo : EqFraco, true);
			Botoes.Add({X, C, L, AE, MoveTemp(Faz)});
		}
		C += AE + 9.f * S;
	};
	const auto IrPara = [Z](int32 Aba) { return [Z, Aba]() { Z->AbaDaBolsa = Aba; Z->PaginaDaBolsa = 0; }; };
	Encaixe(TEXT("Núcleo"), Nucleo, bTem ? TEXT("Vazio") : TEXT("Só em arma forjada"), bTem && Nucleo.IsEmpty() ? TFunction<void()>(IrPara(2)) : TFunction<void()>());
	Encaixe(TEXT("Complemento"), Preso, bTem ? TEXT("Vazio") : TEXT("Só em arma forjada"), !bTem ? TFunction<void()>() : Preso.IsEmpty() ? TFunction<void()>(IrPara(3)) : TFunction<void()>([Z, Id]() { Z->PrenderNaArma(Id, FString()); }));

	C += 8.f * S;
	Escrever(TEXT("Armadura: ninguém na vila sabe fazer ainda"), X, C, 13.f, EqFraco);
	C += 24.f * S;
	static const TCHAR* Partes[] = {TEXT("Cabeça"), TEXT("Peito"), TEXT("Mãos"), TEXT("Pés")};
	const float LP = (L - 21.f * S) / 4.f;
	for (int32 i = 0; i < 4; ++i)
	{
		const float PX = X + static_cast<float>(i) * (LP + 7.f * S);
		DrawRect(FLinearColor(0.08f, 0.06f, 0.04f), PX - 1.5f * S, C - 1.5f * S, LP + 3.f * S, 45.f * S);
		DrawRect(EqEscuro, PX, C, LP, 42.f * S);
		Escrever(Partes[i], PX + LP / 2.f, C + 12.f * S, 14.f, EqApagado, true);
	}
	if (Nucleo.IsEmpty())
		Paragrafo(bTem ? TEXT("Presas e núcleos que ainda brilham dão vida à arma. Lobos e javalis carregam alguns.") : TEXT("Na oficina da vila, forje a sua: nenhuma sai igual à outra."), X, C + 58.f * S, L, 14.f, EqFraco);
	const float R = Fim - 60.f * S;
	DrawRect(EqBorda, X, R - 10.f * S, L, 1.5f * S);
	Escrever(TEXT("Dano por golpe"), X, R, 15.f, EqFraco);
	Escrever(FString::FromInt(bTem ? Int(Arma, TEXT("dano")) : Int(Comum, TEXT("dano"))), X, R + 19.f * S, 32.f, EqTexto);
	Escrever(TEXT("Vida"), X + L / 2.f, R, 15.f, EqFraco);
	Escrever(FString::FromInt(NaTela(Z->VidaMaxima)), X + L / 2.f, R + 19.f * S, 32.f, EqTexto);
}

float ACardinalHud::FichaDaArma(const TSharedPtr<FJsonObject>& Arma, int32 MeuDano, float X, float Y, float L, float Limite)
{
	float C = Y;
	const FString Nao = Txt(Arma, TEXT("porque_nao"));
	if (!Nao.IsEmpty()) C += Paragrafo(Nao, X, C, L, 16.f, EqTexto) + 12.f * S;
	else
	{
		const int32 Dano = Int(Arma, TEXT("dano")), Mais = Dano - MeuDano;
		const bool bNaMao = Sim(Arma, TEXT("na_mao"));
		const FLinearColor Cor = bNaMao ? EqChama : Mais > 0 ? EqBom : Mais < 0 ? EqRuim : EqFraco;
		const float AQ = 138.f * S;
		DrawRect(EqEscuro, X, C, L, AQ);
		Escrever(FString::FromInt(Dano), X + 14.f * S, C + 7.f * S, 38.f, EqTexto);
		const FString Troca = bNaMao ? FString(TEXT("equipada")) : EqSinal(Mais);
		Escrever(Troca, X + L - (18.f + 11.5f * static_cast<float>(Troca.Len())) * S, C + 20.f * S, 21.f, Cor);
		const float Cheia = L - 146.f * S, Por = Cheia / static_cast<float>(FMath::Max3(1, Dano, MeuDano));
		const auto Barra_ = [&](const TCHAR* Rotulo, int32 Quanto, const FLinearColor& CorDela, float BY)
		{
			Escrever(Rotulo, X + 14.f * S, BY, 15.f, EqFraco);
			DrawRect(FLinearColor(0.045f, 0.034f, 0.025f), X + 70.f * S, BY + 4.f * S, Cheia, 12.f * S);
			DrawRect(CorDela, X + 70.f * S, BY + 4.f * S, static_cast<float>(Quanto) * Por, 12.f * S);
			Escrever(FString::FromInt(Quanto), X + 80.f * S + Cheia, BY, 15.f, EqTexto);
		};
		Barra_(TEXT("Esta"), Dano, EqTitulo, C + 58.f * S);
		Barra_(TEXT("A sua"), MeuDano, EqFraco, C + 81.f * S);
		Escrever(bNaMao ? TEXT("É a arma que você usa agora.") : Mais > 0 ? TEXT("Bate mais forte que a sua.") : Mais < 0 ? TEXT("Bate mais fraco que a sua.") : TEXT("Bate igual à sua."), X + 14.f * S, C + 109.f * S, 16.f, Cor);
		C += AQ + 14.f * S;
		Escrever(TEXT("De onde vem esse dano"), X, C, 17.f, EqTitulo);
		C += 27.f * S;
		bool bPrimeira = true;
		for (const FObj& U : Lista(Arma, TEXT("conta")))
		{
			const int32 Quanto = Int(U, TEXT("quanto"));
			const FString N = bPrimeira ? FString::FromInt(Quanto) : EqSinal(Quanto);
			Escrever(Txt(U, TEXT("de")), X, C, 15.f, EqFraco);
			Escrever(N, X + L - 10.f * static_cast<float>(N.Len()) * S, C, 16.f, bPrimeira ? EqTexto : Quanto < 0 ? EqRuim : EqBom);
			DrawRect(FLinearColor(0.07f, 0.05f, 0.032f), X, C + 23.f * S, L, 1.f * S);
			C += 28.f * S;
			bPrimeira = false;
		}
		C += 8.f * S;
	}
	// os da arma equipada já estão à esquerda
	const bool bGuardada = !Sim(Arma, TEXT("na_mao"));
	if (bGuardada && !Txt(Arma, TEXT("encanto")).IsEmpty())
	{
		Escrever(TEXT("Núcleo: ") + Txt(Arma, TEXT("encanto")), X, C, 15.f, EqTexto);
		C += 23.f * S;
	}
	if (bGuardada && !Txt(Arma, TEXT("complemento")).IsEmpty())
		C += Paragrafo(TEXT("Complemento: ") + Txt(Arma, TEXT("complemento")) + TEXT(". ") + Txt(Arma, TEXT("complemento_faz")), X, C, L, 15.f, EqTexto) + 5.f * S;
	const FString Palavras = FString::Join(JuntarPalavras(Txt(Arma, TEXT("vista"))), TEXT("   "));
	if (!Palavras.IsEmpty() && C + 34.f * S <= Limite)
	{
		Escrever(Palavras, X, C, 22.f, EqGravado);
		Escrever(TEXT("ninguém gravou isto"), X + L - 138.f * S, C + 8.f * S, 13.f, EqFraco);
		C += 34.f * S;
	}
	return C;
}

TArray<FString> ACardinalHud::JuntarPalavras(const FString& Vista)
{
	FLamina Lida;
	return FLamina::Ler(Vista, Lida) ? Lida.Palavras : TArray<FString>();
}

float ACardinalHud::BotoesDaArma(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Arma, float X, float L, float Fim)
{
	const int32 Id = Int(Arma, TEXT("id")), Conserto = Int(Arma, TEXT("conserto"));
	const bool bNaMao = Sim(Arma, TEXT("na_mao")), bSerie = Sim(Arma, TEXT("em_serie")), bHistoria = Sim(Arma, TEXT("com_historia")), bMinha = Sim(Arma, TEXT("minha"));
	struct FOutra { FString Texto; TFunction<void()> Faz; };
	TArray<FOutra> Outras;
	if (Conserto > 0 && Z->PertoDaForja()) Outras.Add({FString::Printf(TEXT("Consertar por %d"), Conserto), [Z, Id]() { Z->Consertar(Id); }});
	// com complemento, ou se é lembrança de alguém, o servidor recusaria
	const bool bSai = !bNaMao && Txt(Arma, TEXT("complemento")).IsEmpty() && Txt(Arma, TEXT("historia")).IsEmpty();
	if (bSai && bSerie && !bHistoria) Outras.Add({TEXT("Vender à Guilda"), [Z, Id]() { Z->VenderLote(Id); }});
	else if (bSai && !bSerie && (bMinha || bHistoria)) Outras.Add({TEXT("Pôr no leilão"), [Z, Id]() { Z->PorNoLeilao(Id); }});
	bool bHaQuemReceba = false;
	if (!bNaMao)
		for (const FObj& U : Lista(Sub(Z->MeuGrupo, TEXT("grupo")), TEXT("membros")))
			for (const FObj& Peca : Lista(U, TEXT("pode_dar"))) bHaQuemReceba |= Int(Peca, TEXT("id")) == Id;
	if (bHaQuemReceba) Outras.Add({TEXT("Dar no grupo (G)"), [Z]() { Z->AbrirGrupo(); }});
	if (!bNaMao && !Txt(Arma, TEXT("complemento")).IsEmpty()) Outras.Add({TEXT("Tirar complemento"), [Z, Id]() { Z->PrenderNaArma(Id, FString()); }});
	// duas por linha, a primeira linha em cima; a que sobra sozinha ocupa a largura toda
	const int32 Quantas = Outras.Num(), Linhas = (Quantas + 1) / 2;
	const float AB = Linhas > 1 ? 36.f * S : 44.f * S, Passo = AB + 8.f * S, BY = Fim - static_cast<float>(Linhas) * Passo + 8.f * S, Meio = (L - 10.f * S) / 2.f;
	for (int32 i = 0; i < Quantas; ++i)
	{
		const bool bSozinha = i % 2 == 0 && i + 1 == Quantas;
		Botao(Outras[i].Texto, X + static_cast<float>(i % 2) * (Meio + 10.f * S), BY + static_cast<float>(i / 2) * Passo, bSozinha ? L : Meio, AB, false, MoveTemp(Outras[i].Faz));
	}
	const float AY = Quantas > 0 ? BY - 64.f * S : Fim - 54.f * S;
	const bool bAvisaFio = Conserto > 0 && !Z->PertoDaForja();
	if (bAvisaFio) Escrever(FString::Printf(TEXT("A arma está em %d%%. Conserte na vila, por %d moedas."), FMath::RoundToInt32(Num(Arma, TEXT("durabilidade")) * 100.0), Conserto), X, AY - 28.f * S, 15.f, EqChama);
	const bool bPode = Txt(Arma, TEXT("porque_nao")).IsEmpty();
	AcaoDaFicha(!bPode ? TEXT("É de outra classe") : bNaMao ? TEXT("Guardar") : TEXT("Equipar"), X, AY, L, bPode, [Z, Id, bNaMao]() { Z->Empunhar(bNaMao ? 0 : Id); });
	return AY - (bAvisaFio ? 34.f : 8.f) * S;
}
