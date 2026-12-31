// A bolsa: tudo o que você carrega, em quadrados. Lâmina tem o rosto que tem na mão; o que veio da história tem desenho próprio.
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), Gravado(0.45f, 0.75f, 1.f);

	enum class EItem : uint8 { Lamina, Obra, Material };

	struct FItem
	{
		EItem Tipo = EItem::Material;
		FString Nome, Raridade, Icone, Vista, Historia, Linha, Material;
		TArray<FString> Palavras;
		int32 Id = 0, Quantos = 1, Valor = 0, Peso = 0;
		bool bNaMao = false, bUnica = false, bEngasta = false, bPrende = false;
	};

	FString Dito(const FString& Nome)
	{
		return Nome == TEXT("epica") ? FString(TEXT("épica")) : Nome == TEXT("lendaria") ? FString(TEXT("lendária")) : Nome == TEXT("aco") ? FString(TEXT("aço")) : Nome.Replace(TEXT("_"), TEXT(" "));
	}

	/** Clareia sem estourar: o ícone precisa ser lido num fundo escuro. */
	FLinearColor Claro_(const FLinearColor& C, float Quanto)
	{
		return FLinearColor(FMath::Min(1.f, C.R * Quanto), FMath::Min(1.f, C.G * Quanto), FMath::Min(1.f, C.B * Quanto));
	}
}

void ACardinalHud::IconeDaLamina(const FString& Vista, const FString& Proprio, float X, float Y, float Lado)
{
	if (!Proprio.IsEmpty() && Textura(FName(*Proprio)))
	{
		Imagem(FName(*Proprio), X, Y, Lado, Lado);
		return;
	}
	FLamina L;
	if (!FLamina::Ler(Vista, L)) return;
	if (L.Receita == TEXT("cajado") || L.Receita == TEXT("arco") || L.Receita == TEXT("sino"))
	{
		if (!L.Encanto.IsEmpty()) Imagem(TEXT("brilho"), X, Y, Lado, Lado, FLinearColor(L.Brilho.R, L.Brilho.G, L.Brilho.B, 0.75f));
		Imagem(FName(*(TEXT("ic_") + L.Receita)), X, Y, Lado, Lado, Claro_(L.Aco, 1.7f));
		if (!L.Complemento.IsEmpty()) Imagem(FName(*L.Complemento), X, Y + Lado * 0.58f, Lado * 0.42f, Lado * 0.42f);
		return;
	}
	const TCHAR* Guardas[] = {TEXT("ic_guarda_reta"), TEXT("ic_guarda_lua"), TEXT("ic_guarda_asas"), TEXT("ic_guarda_disco")};
	const TCHAR* Punhos[] = {TEXT("ic_punho_bola"), TEXT("ic_punho_gota"), TEXT("ic_punho_argola")};
	const FLinearColor Metal = Claro_(L.Metal, 1.9f);
	if (!L.Encanto.IsEmpty()) Imagem(TEXT("brilho"), X + Lado * 0.22f, Y - Lado * 0.06f, Lado * 0.84f, Lado * 0.84f, FLinearColor(L.Brilho.R, L.Brilho.G, L.Brilho.B, 0.75f));
	Imagem(FName(*((L.Receita == TEXT("faca") ? TEXT("ic_faca_") : TEXT("ic_lamina_")) + FLamina::NomeDaForma(L.Forma))), X, Y, Lado, Lado, Claro_(L.Aco, 1.7f));
	Imagem(TEXT("ic_cabo"), X, Y, Lado, Lado);
	Imagem(Punhos[L.Punho], X, Y, Lado, Lado, Metal);
	Imagem(Guardas[L.Guarda], X, Y, Lado, Lado, Metal);
	if (!L.Complemento.IsEmpty()) Imagem(FName(*L.Complemento), X, Y + Lado * 0.58f, Lado * 0.42f, Lado * 0.42f);
}

bool ACardinalHud::Espaco(float X, float Y, float Lado, const FString& Raridade, bool bUnica, TFunction<void()> Desenho)
{
	const bool bEmCima = MouseEm(X, Y, Lado, Lado);
	if (Textura(TEXT("espaco"))) Imagem(TEXT("espaco"), X, Y, Lado, Lado);
	else DrawRect(FLinearColor(0.05f, 0.04f, 0.04f), X, Y, Lado, Lado);
	if (!Desenho) return false;
	const int32 Qual = FLamina::QualRaridade(Raridade);
	FLinearColor Cor = FLamina::CorDaRaridade(Qual);
	const float Respira = bUnica ? 0.5f + 0.15f * FMath::Sin(static_cast<float>(GetWorld()->GetTimeSeconds()) * 2.2f) : 0.32f;
	if (Qual > 0) Imagem(TEXT("brilho"), X, Y, Lado, Lado, FLinearColor(Cor.R, Cor.G, Cor.B, Respira));
	Desenho();
	Cor.A = Qual > 0 || bUnica ? 1.f : 0.4f;
	Imagem(bUnica ? FName(TEXT("aro_unico")) : FName(TEXT("aro")), X, Y, Lado, Lado, Cor);
	if (bEmCima) DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.09f), X + 4.f * S, Y + 4.f * S, Lado - 8.f * S, Lado - 8.f * S);
	return bEmCima;
}

void ACardinalHud::Bolsa(ACardinalZona* Z, float H)
{
	const float L = 600.f * S, A = 760.f * S, X = 36.f * S, Y = (H - A) / 2.f - 20.f * S, M = 26.f * S;
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const FObj P = Z->Perfil;
	if (!P.IsValid())
	{
		Escrever(TEXT("Carregando..."), X + M, Y + 80.f * S, 18.f, Fraco);
		return;
	}

	TArray<FItem> Pecas, Materiais;
	for (const FObj& U : Lista(P, TEXT("armas")))
	{
		FItem I;
		I.Tipo = EItem::Lamina;
		I.Nome = Txt(U, TEXT("nome"));
		I.Raridade = Txt(U, TEXT("raridade"));
		I.Icone = Txt(U, TEXT("icone"));
		I.Vista = Txt(U, TEXT("vista"));
		I.Historia = Txt(U, TEXT("historia"));
		I.Linha = Txt(U, TEXT("titulo")) + TEXT(" de ") + Dito(Txt(U, TEXT("material"))) + FString::Printf(TEXT("  ·  nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota"))));
		if (Num(U, TEXT("ganho")) > 0.0) I.Linha += FString::Printf(TEXT("  ·  +%.0f%% no golpe"), Num(U, TEXT("ganho")));
		if (Int(U, TEXT("conserto")) > 0) I.Linha += TEXT("  ·  ") + Txt(U, TEXT("estado"));
		FLamina Lida;
		if (FLamina::Ler(I.Vista, Lida)) I.Palavras = Lida.Palavras;
		I.Id = Int(U, TEXT("id"));
		I.bNaMao = Sim(U, TEXT("na_mao"));
		I.bUnica = Sim(U, TEXT("unica"));
		I.Peso = (I.bNaMao ? 1000 : 0) + (I.bUnica ? 100 : 0) + 10 * FLamina::QualRaridade(I.Raridade);
		Pecas.Add(I);
	}
	for (const FObj& U : Lista(P, TEXT("obras")))
	{
		const FString Receita = Txt(U, TEXT("receita"));
		const bool bTrincou = Sim(U, TEXT("trincou"));
		if (Sim(U, TEXT("entregue")) || (!bTrincou && Receita != TEXT("ferradura"))) continue;
		FItem I;
		I.Tipo = EItem::Obra;
		I.Nome = Txt(U, TEXT("titulo")) + (bTrincou ? TEXT(" trincada") : TEXT(""));
		I.Raridade = TEXT("normal");
		I.Icone = bTrincou ? TEXT("caco") : TEXT("ferradura");
		I.Linha = TEXT("De ") + Dito(Txt(U, TEXT("material"))) + FString::Printf(TEXT("  ·  nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota"))));
		I.Historia = bTrincou ? TEXT("Os velhos guardam os cacos num balde. Metal que grita merece descanso.") : TEXT("Serve para uma encomenda da Guilda, se a nota bastar.");
		I.Id = Int(U, TEXT("id"));
		I.Peso = bTrincou ? -1 : 0;
		Pecas.Add(I);
	}
	for (const FObj& U : Lista(P, TEXT("inventario")))
	{
		const FString Material = Txt(U, TEXT("material")), Raridade = Txt(U, TEXT("raridade"));
		FItem* Mesmo = Materiais.FindByPredicate([&](const FItem& Q) { return Q.Material == Material && Q.Raridade == Raridade; });
		if (Mesmo)
		{
			++Mesmo->Quantos;
			continue;
		}
		FItem I;
		I.Material = Material;
		I.Icone = Material;
		I.Nome = Txt(U, TEXT("nome"));
		I.Raridade = Raridade;
		I.Historia = Txt(U, TEXT("texto"));
		I.Valor = Int(U, TEXT("valor"));
		I.bEngasta = Sim(U, TEXT("engasta"));
		I.bPrende = Sim(U, TEXT("prende"));
		I.Peso = 10 * FLamina::QualRaridade(Raridade);
		Materiais.Add(I);
	}
	const auto Ordem = [](const FItem& Um, const FItem& Outro) { return Um.Peso != Outro.Peso ? Um.Peso > Outro.Peso : Um.Nome != Outro.Nome ? Um.Nome < Outro.Nome : Um.Id > Outro.Id; };
	Pecas.Sort(Ordem);
	Materiais.Sort(Ordem);

	constexpr int32 Colunas = 6;
	const float Vao = 8.f * S, Lado = (L - 2.f * M - (Colunas - 1) * Vao) / Colunas;
	FItem Apontado;
	bool bTem = false;
	float C = Y + 78.f * S;
	const auto Grade = [&](const TArray<FItem>& Itens, int32 Linhas)
	{
		const int32 Cabem = Linhas * Colunas;
		for (int32 i = 0; i < Cabem; ++i)
		{
			const float QX = X + M + static_cast<float>(i % Colunas) * (Lado + Vao), QY = C + static_cast<float>(i / Colunas) * (Lado + Vao);
			if (!Itens.IsValidIndex(i))
			{
				Espaco(QX, QY, Lado, FString(), false, nullptr);
				continue;
			}
			const FItem& I = Itens[i];
			const bool bEmCima = Espaco(QX, QY, Lado, I.Raridade, I.bUnica, [&]()
			{
				const float Folga = Lado * 0.05f;
				if (I.Tipo == EItem::Lamina) IconeDaLamina(I.Vista, I.Icone, QX + Folga, QY + Folga, Lado - 2.f * Folga);
				else if (Textura(FName(*I.Icone))) Imagem(FName(*I.Icone), QX + 2.f * Folga, QY + 2.f * Folga, Lado - 4.f * Folga, Lado - 4.f * Folga);
				else Escrever(I.Nome.Left(2), QX + Lado / 2.f, QY + Lado * 0.3f, 24.f, Texto, true);
			});
			if (I.Quantos > 1)
			{
				const FString N = FString::FromInt(I.Quantos);
				Escrever(N, QX + Lado - (9.f + 9.5f * static_cast<float>(N.Len())) * S, QY + Lado - 27.f * S, 17.f, FLinearColor::White);
			}
			if (I.bNaMao)
			{
				DrawRect(FLinearColor(0.03f, 0.16f, 0.05f, 0.9f), QX + 7.f * S, QY + Lado - 25.f * S, Lado - 14.f * S, 18.f * S);
				Escrever(TEXT("na mão"), QX + Lado / 2.f, QY + Lado - 25.f * S, 12.f, FLinearColor(0.55f, 1.f, 0.6f), true);
			}
			if (bEmCima)
			{
				Apontado = I;
				bTem = true;
			}
			if (I.Tipo == EItem::Lamina)
			{
				const int32 Id = I.bNaMao ? 0 : I.Id;
				Botoes.Add({QX, QY, Lado, Lado, [Z, Id]() { Z->Empunhar(Id); }});
			}
		}
		C += static_cast<float>(Linhas) * (Lado + Vao);
		if (Itens.Num() > Cabem) Escrever(FString::Printf(TEXT("e mais %d"), Itens.Num() - Cabem), X + L - M - 90.f * S, C, 13.f, Fraco);
	};
	Escrever(TEXT("Equipamento e obras"), X + M, C, 19.f, Titulo);
	Escrever(TEXT("clique numa arma para empunhar"), X + L - M - 212.f * S, C + 5.f * S, 13.f, Fraco);
	C += 32.f * S;
	Grade(Pecas, 2);
	C += 14.f * S;
	Escrever(TEXT("Materiais da caça"), X + M, C, 19.f, Titulo);
	const int32 Carrega = Lista(P, TEXT("inventario")).Num(), Cabe = Int(P, TEXT("cabe_na_bolsa"));
	if (Cabe > 0) Escrever(FString::Printf(TEXT("%d de %d"), Carrega, Cabe), X + L - M - 78.f * S, C + 5.f * S, 14.f, Carrega >= Cabe ? FLinearColor(1.f, 0.45f, 0.25f) : Fraco);
	C += 32.f * S;
	Grade(Materiais, 3);
	if (Pecas.Num() == 0 && Materiais.Num() == 0) Escrever(TEXT("Nada ainda. O que você caçar e forjar vem parar aqui."), X + M, C + 4.f * S, 15.f, Fraco);

	int32 Soma = 0;
	for (const FItem& I : Materiais) Soma += I.Valor * I.Quantos;
	const float R = Y + A - 46.f * S;
	Imagem(TEXT("moeda"), X + M, R, 28.f * S, 28.f * S);
	Escrever(FString::Printf(TEXT("%d"), Int(P, TEXT("moedas"))), X + M + 36.f * S, R + 3.f * S, 19.f, Titulo);
	if (Soma > 0) Escrever(FString::Printf(TEXT("A Guilda paga %d pelos materiais"), Soma), X + M + 130.f * S, R + 6.f * S, 14.f, Fraco);

	if (!bTem) return;
	// a ficha do que está sob o mouse, ao lado da bolsa
	const float FL = 420.f * S, FX = X + L + 16.f * S, FM = 20.f * S;
	const float Cabem = (FL - 2.f * FM) / (15.f * S * 0.53f);
	const float Linhas = FMath::CeilToFloat(static_cast<float>(Apontado.Historia.Len()) / FMath::Max(1.f, Cabem)) + (Apontado.Historia.IsEmpty() ? 0.f : 1.f);
	const float FA = (150.f + 20.f * Linhas + (Apontado.Palavras.Num() > 0 ? 40.f : 0.f) + (Apontado.bUnica ? 24.f : 0.f) + (Apontado.Tipo == EItem::Material ? 26.f : 0.f)) * S;
	const float FY = FMath::Clamp(MouseY - 30.f * S, 20.f * S, H - FA - 20.f * S);
	const FLinearColor Cor = FLamina::CorDaRaridade(FLamina::QualRaridade(Apontado.Raridade));
	Caixa(FX, FY, FL, FA);
	DrawRect(Cor, FX, FY, FL, 4.f * S);
	float D = FY + 18.f * S;
	Escrever(Apontado.Nome, FX + FM, D, 23.f, Cor);
	D += 32.f * S;
	if (Apontado.bUnica)
	{
		Escrever(TEXT("Única no mundo"), FX + FM, D, 15.f, FLinearColor(1.f, 0.82f, 0.45f));
		D += 24.f * S;
	}
	Escrever(Dito(Apontado.Raridade) + (Apontado.Linha.IsEmpty() ? FString() : TEXT("  ·  ") + Apontado.Linha), FX + FM, D, 14.f, Fraco);
	D += 28.f * S;
	if (Apontado.Palavras.Num() > 0)
	{
		Escrever(FString::Join(Apontado.Palavras, TEXT("   ")), FX + FM, D, 23.f, Gravado);
		D += 40.f * S;
	}
	if (!Apontado.Historia.IsEmpty()) D += Paragrafo(Apontado.Historia, FX + FM, D, FL - 2.f * FM, 15.f, Texto) + 12.f * S;
	if (Apontado.Tipo == EItem::Material)
	{
		Escrever(FString::Printf(TEXT("A Guilda paga %d por um"), Apontado.Valor), FX + FM, D, 14.f, Titulo);
		D += 24.f * S;
		Escrever(Apontado.bPrende ? TEXT("Complemento de arma: equipe na janela Armas (K)") : Apontado.bEngasta ? TEXT("Pode ser engastado numa arma, na oficina") : TEXT("Apagado demais para uma arma"), FX + FM, D, 14.f, Apontado.bPrende || Apontado.bEngasta ? Gravado : Fraco);
	}
	else if (Apontado.Tipo == EItem::Lamina) Escrever(Apontado.bNaMao ? TEXT("Clique para guardar") : TEXT("Clique para empunhar"), FX + FM, D, 14.f, Titulo);
}
