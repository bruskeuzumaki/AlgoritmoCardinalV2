// As armas que você forjou: escolher a da mão, ler o que ela viveu e engastar um núcleo no fogo da oficina.
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), Gravado(0.45f, 0.75f, 1.f);

	struct FNucleo
	{
		FString Nome, Material, Raridade;
		int32 Quantos = 0;
	};

	FString Dito(const FString& Nome)
	{
		return Nome == TEXT("epica") ? FString(TEXT("épica")) : Nome == TEXT("lendaria") ? FString(TEXT("lendária")) : Nome == TEXT("aco") ? FString(TEXT("aço")) : Nome.Replace(TEXT("_"), TEXT(" "));
	}
}

void ACardinalHud::Armas(ACardinalZona* Z, float H)
{
	const float L = 600.f * S, A = 760.f * S, X = 36.f * S, Y = (H - A) / 2.f - 20.f * S, M = 26.f * S;
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const TArray<FObj> Todas = Lista(Z->Perfil, TEXT("armas"));
	float C = Y + 78.f * S;
	if (Todas.Num() == 0)
	{
		Escrever(TEXT("Nenhuma arma sua ainda"), X + M, C, 24.f, Titulo);
		Paragrafo(TEXT("A arma que você carrega é igual à de todo mundo. Na oficina da vila, forje a sua: nenhuma sai igual à outra, e ela vai mostrar o metal, a sua mão e o que vocês viverem."), X + M, C + 40.f * S, L - 2.f * M, 16.f, Texto);
		return;
	}
	FObj Vista = Todas[0];
	for (const FObj& U : Todas) if (Sim(U, TEXT("na_mao"))) Vista = U;
	for (const FObj& U : Todas) if (Int(U, TEXT("id")) == Z->ObraEscolhida) Vista = U;
	const int32 Id = Int(Vista, TEXT("id"));
	const bool bNaMao = Sim(Vista, TEXT("na_mao"));

	// a escolhida, de perto
	Espaco(X + L - M - 108.f * S, C + 60.f * S, 108.f * S, Txt(Vista, TEXT("raridade")), Sim(Vista, TEXT("unica")), [&]() { IconeDaLamina(Txt(Vista, TEXT("vista")), Txt(Vista, TEXT("icone")), X + L - M - 103.f * S, C + 65.f * S, 98.f * S); });
	Escrever(Txt(Vista, TEXT("nome")), X + M, C, 25.f, FLamina::CorDaRaridade(FLamina::QualRaridade(Txt(Vista, TEXT("raridade")))));
	C += 34.f * S;
	Escrever(Txt(Vista, TEXT("titulo")) + TEXT(" de ") + Dito(Txt(Vista, TEXT("material"))) + TEXT("  ·  ") + Dito(Txt(Vista, TEXT("raridade"))) + TEXT("  ·  ") + Txt(Vista, TEXT("qualidade")) +
		FString::Printf(TEXT(", nota %d"), FMath::RoundToInt32(Num(Vista, TEXT("nota")))) + (Num(Vista, TEXT("ganho")) > 0.0 ? FString::Printf(TEXT("  ·  +%.0f%% no golpe"), Num(Vista, TEXT("ganho"))) : FString()), X + M, C, 15.f, Fraco);
	C += 28.f * S;
	const FObj Vividos = Sub(Vista, TEXT("vividos"));
	FString Historia = FString::Printf(TEXT("%d abates"), Int(Vividos, TEXT("abates")));
	if (Int(Vividos, TEXT("juntos")) > 0) Historia += FString::Printf(TEXT("  ·  %d ao lado do grupo"), Int(Vividos, TEXT("juntos")));
	if (Int(Vividos, TEXT("levantou")) > 0) Historia += FString::Printf(TEXT("  ·  levantou alguém %d vez(es)"), Int(Vividos, TEXT("levantou")));
	Escrever(Historia, X + M, C, 15.f, Texto);
	C += 28.f * S;
	FLamina Lida;
	if (FLamina::Ler(Txt(Vista, TEXT("vista")), Lida) && Lida.Palavras.Num() > 0)
	{
		Escrever(FString::Join(Lida.Palavras, TEXT("   ")), X + M, C, 26.f, Gravado);
		Escrever(TEXT("ninguém gravou isto"), X + M + 250.f * S, C + 9.f * S, 13.f, Fraco);
		C += 40.f * S;
	}
	if (!Txt(Vista, TEXT("encanto")).IsEmpty())
	{
		Escrever(TEXT("Núcleo: ") + Txt(Vista, TEXT("encanto")), X + M, C, 15.f, Lida.Brilho);
		C += 28.f * S;
	}
	// o que está preso nela, ou o que a mochila tem para prender
	const FString Preso = Txt(Vista, TEXT("complemento"));
	if (!Preso.IsEmpty())
	{
		// o ícone da arma ocupa a direita desta faixa: tudo aqui fica à esquerda dele
		Botao(TEXT("Remover"), X + M, C, 88.f * S, 32.f * S, false, [Z, Id]() { Z->PrenderNaArma(Id, FString()); });
		Escrever(TEXT("Complemento: ") + Preso, X + M + 100.f * S, C - 1.f * S, 15.f, Texto);
		Escrever(Txt(Vista, TEXT("complemento_faz")), X + M + 100.f * S, C + 17.f * S, 14.f, Fraco);
		C += 42.f * S;
	}
	else
		for (const FObj& I : Lista(Z->Perfil, TEXT("inventario")))
		{
			if (!Sim(I, TEXT("prende"))) continue;
			const FString Material = Txt(I, TEXT("material"));
			Botao(TEXT("Equipar complemento: ") + Txt(I, TEXT("nome")), X + M, C - 2.f * S, 350.f * S, 30.f * S, false, [Z, Id, Material]() { Z->PrenderNaArma(Id, Material); });
			C += 38.f * S;
			break;
		}
	const bool bNaoServe = !Txt(Vista, TEXT("porque_nao")).IsEmpty();          // a peça é de outro caminho: o servidor recusa e a janela diz o motivo
	Botao(bNaMao ? TEXT("Guardar") : bNaoServe ? TEXT("Não é sua arma") : TEXT("Empunhar"), X + M, C + 4.f * S, 170.f * S, 40.f * S, !bNaMao && !bNaoServe, [Z, Id, bNaMao]() { Z->Empunhar(bNaMao ? 0 : Id); });
	// o fio: quanto resta, o que se sente nele e quanto custa devolver
	const int32 Conserto = Int(Vista, TEXT("conserto"));
	const float FioX = X + M + 190.f * S, Fio = static_cast<float>(Num(Vista, TEXT("durabilidade")));
	Medidor(FioX, C + 6.f * S, 120.f * S, 7.f * S, Fio, Fio < 0.25f ? FLinearColor(1.f, 0.3f, 0.12f) : Fio < 0.6f ? Titulo : FLinearColor(0.5f, 0.75f, 0.55f));
	if (Conserto <= 0) Escrever(Txt(Vista, TEXT("como_esta")), FioX, C + 20.f * S, 14.f, Fraco);
	else if (Z->PertoDaForja()) Botao(FString::Printf(TEXT("Consertar: %d moedas"), Conserto), X + L - M - 220.f * S, C + 4.f * S, 220.f * S, 40.f * S, true, [Z, Id]() { Z->Consertar(Id); });
	else Escrever(FString::Printf(TEXT("%s  Na vila, por %d moedas."), Fio < 0.25f ? TEXT("Cega.") : Fio < 0.6f ? TEXT("O fio cansou.") : TEXT("Dentes no fio."), Conserto), FioX, C + 20.f * S, 14.f, Fraco);
	C += 62.f * S;
	// peça de lote a Guilda compra na hora; peça de assinatura ou com história vai a leilão (o preço é o da Guilda)
	if (!bNaMao && Sim(Vista, TEXT("em_serie")) && !Sim(Vista, TEXT("com_historia")))
		Botao(TEXT("Vender à Guilda"), X + M, C - 8.f * S, 200.f * S, 36.f * S, false, [Z, Id]() { Z->VenderLote(Id); });
	else if (!bNaMao && !Sim(Vista, TEXT("em_serie")) && (Sim(Vista, TEXT("minha")) || Sim(Vista, TEXT("com_historia"))))
		Botao(TEXT("Pôr no leilão"), X + M, C - 8.f * S, 200.f * S, 36.f * S, false, [Z, Id]() { Z->PorNoLeilao(Id); });
	if (!bNaMao && ((Sim(Vista, TEXT("em_serie")) && !Sim(Vista, TEXT("com_historia"))) || (!Sim(Vista, TEXT("em_serie")) && (Sim(Vista, TEXT("minha")) || Sim(Vista, TEXT("com_historia")))))) C += 36.f * S;

	// núcleos: a mochila só mostra os que servem
	TArray<FNucleo> Nucleos;
	for (const FObj& I : Lista(Z->Perfil, TEXT("inventario")))
	{
		if (!Sim(I, TEXT("engasta"))) continue;
		const FString Material = Txt(I, TEXT("material")), Raridade = Txt(I, TEXT("raridade"));
		FNucleo* Mesmo = Nucleos.FindByPredicate([&](const FNucleo& U) { return U.Material == Material && U.Raridade == Raridade; });
		if (!Mesmo)
		{
			Mesmo = &Nucleos.AddDefaulted_GetRef();
			Mesmo->Nome = Txt(I, TEXT("nome"));
			Mesmo->Material = Material;
			Mesmo->Raridade = Raridade;
		}
		++Mesmo->Quantos;
	}
	Escrever(TEXT("Engastar um núcleo"), X + M, C, 19.f, Titulo);
	C += 29.f * S;
	if (Nucleos.Num() == 0)
		C += Paragrafo(TEXT("Presas e núcleos incomuns, ou mais raros, dão brilho à arma. Lobos e javalis carregam alguns."), X + M, C, L - 2.f * M, 14.f, Fraco) + 14.f * S;
	else
	{
		const bool bFogo = Z->PertoDaForja();
		if (!bFogo || !Txt(Vista, TEXT("encanto")).IsEmpty())
			C += Paragrafo(!bFogo ? TEXT("Precisa do fogo: chegue perto da oficina da vila.") : TEXT("O núcleo que já está nela se desfaz para dar lugar ao novo."), X + M, C, L - 2.f * M, 14.f, Fraco) + 6.f * S;
		for (int32 i = 0; i < FMath::Min(3, Nucleos.Num()); ++i)
		{
			const FNucleo N = Nucleos[i];
			Escrever(N.Nome + TEXT("  ·  ") + Dito(N.Raridade) + (N.Quantos > 1 ? FString::Printf(TEXT("  x%d"), N.Quantos) : FString()), X + M, C + 7.f * S, 15.f, FLamina::CorDaRaridade(FLamina::QualRaridade(N.Raridade)));
			if (bFogo) Botao(TEXT("Engastar"), X + L - M - 120.f * S, C, 120.f * S, 32.f * S, true, [Z, Id, N]() { Z->Engastar(Id, N.Material, N.Raridade); });
			C += 38.f * S;
		}
		C += 8.f * S;
	}

	// as outras
	Escrever(TEXT("Suas armas"), X + M, C, 19.f, Titulo);
	C += 30.f * S;
	for (const FObj& U : Todas)
	{
		if (C > Y + A - 44.f * S) break;
		const int32 Esta = Int(U, TEXT("id"));
		Botao(Txt(U, TEXT("nome")) + (Sim(U, TEXT("na_mao")) ? TEXT("  (na mão)") : TEXT("")), X + M, C, L - 2.f * M, 32.f * S, Esta == Id, [Z, Esta]() { Z->ObraEscolhida = Esta; });
		C += 37.f * S;
	}
}
