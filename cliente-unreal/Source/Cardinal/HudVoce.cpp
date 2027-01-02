// A janela "Você" (C): quem a pessoa é, os cinco atributos e o que muda nela antes de confirmar. O servidor manda os números e a conta
// de cada efeito; aqui só se refaz a conta enquanto ela experimenta. Nada vale antes do "Confirmar".
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

using namespace Leitura;

namespace
{
	const FLinearColor VcTexto(0.93f, 0.88f, 0.76f);
	const FLinearColor VcTitulo(0.95f, 0.65f, 0.2f);
	const FLinearColor VcFraco(0.66f, 0.60f, 0.50f);
	const FLinearColor VcBom(0.45f, 0.82f, 0.38f);
	const FLinearColor VcChama(1.f, 0.76f, 0.34f);
	const FLinearColor VcBorda(0.30f, 0.21f, 0.11f, 0.95f);
	const FLinearColor VcFundo(0.022f, 0.016f, 0.012f, 0.97f);
	const FLinearColor VcAceso(0.085f, 0.052f, 0.020f);

	/** "27,3", e "148" quando é inteiro ou passa de cem. */
	FString ComVirgula(double Valor)
	{
		if (Valor >= 100.0) return FString::FromInt(FMath::RoundToInt32(Valor));       // vida e dano: a vírgula ali só atrapalha
		FString Saida = FString::Printf(TEXT("%.1f"), Valor).Replace(TEXT("."), TEXT(","));
		Saida.RemoveFromEnd(TEXT(",0"));
		return Saida;
	}

	/** O efeito com mais `Extra` pontos no atributo dele (a conta é a de atributos.para_ver, no servidor). */
	double ValorDoEfeito(const FObj& E, int32 Extra)
	{
		const double Cheio = Num(E, TEXT("cheio")), Ate = Num(E, TEXT("ate"));
		const double Fator = 1.0 + Num(E, TEXT("por")) * static_cast<double>(Int(E, TEXT("postos")) + Extra);
		const FString Como = Txt(E, TEXT("como"));
		const double Valor = Como == TEXT("volta") ? Cheio / Fator : Como == TEXT("cedo") ? Cheio - Cheio / Fator : Cheio * Fator;
		return Ate > 0.0 ? FMath::Min(Ate, Valor) : Valor;
	}

	FString DitoDoEfeito(const FObj& E, double Valor)
	{
		if (Txt(E, TEXT("como")) == TEXT("cedo") && Valor < 0.05) return Txt(E, TEXT("zero"));
		const FString Depois = Txt(E, TEXT("depois"));
		const bool bInteiro = Depois == TEXT(" de dano") || Depois == TEXT(" de vida");       // como na oficina e na bolsa: dano e vida não têm vírgula
		return (bInteiro ? FString::FromInt(FMath::RoundToInt32(Valor)) : ComVirgula(Valor)) + Depois;
	}
}

void ACardinalHud::IconeDoAtributo(const FString& Id, float X, float Y, float Lado, const FLinearColor& Cor)
{
	// os ícones das armas servem aos atributos que as movem: a pessoa já os conhece da oficina
	const TCHAR* Qual = Id == TEXT("forca") ? TEXT("espada_curta") : Id == TEXT("destreza") ? TEXT("arco") : Id == TEXT("inteligencia") ? TEXT("cajado") : Id == TEXT("espirito") ? TEXT("sino") : TEXT("coracao");
	IconeDaReceita(Qual, Cor, X, Y, Lado);
}

void ACardinalHud::Personagem(ACardinalZona* Z, float W, float H)
{
	if (Z->ClasseNova.IsValid())
	{
		ClasseEscolhida(Z, W, H);
		return;
	}
	// o canto é o das outras janelas, para as abas não fugirem do mouse; só sobe se não couber embaixo
	const float L = 1376.f * S, A = 826.f * S, X = 36.f * S, Margem = 24.f * S;
	const float Y = FMath::Max(0.f, FMath::Min((H - 720.f * S) / 2.f - 20.f * S, H - A - 6.f * S));
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const FObj P = Z->Perfil, At = Sub(P, TEXT("atributos"));
	if (!P.IsValid())
	{
		Escrever(TEXT("Carregando..."), X + Margem, Y + 84.f * S, 18.f, VcFraco);
		return;
	}
	const float Topo = Y + 76.f * S, Alto = A - 76.f * S - 92.f * S, M = 22.f * S;
	const auto Coluna = [&](float CX, float CL)
	{
		DrawRect(VcBorda, CX - 1.5f * S, Topo - 1.5f * S, CL + 3.f * S, Alto + 3.f * S);
		DrawRect(VcFundo, CX, Topo, CL, Alto);
	};
	const float X1 = X + Margem, L1 = 300.f * S, X2 = X1 + L1 + 20.f * S, L2 = 616.f * S, X3 = X2 + L2 + 20.f * S, L3 = 372.f * S;
	Coluna(X1, L1);
	Coluna(X2, L2);
	Coluna(X3, L3);

	// ---------------------------------------------------------------- quem você é
	const FObj Subida = Z->Estrada, Premio = Sub(Subida, TEXT("proximo"));
	const float Dentro1 = L1 - 2.f * M;
	float C = Topo + M;
	Escrever(Z->MeuApelido, X1 + M, C, 30.f, VcTitulo);
	C += 42.f * S;
	Escrever(Subida.IsValid() ? Txt(Subida, TEXT("degrau")) : Txt(P, TEXT("nome")), X1 + M, C, 19.f, Txt(Subida, TEXT("raridade")).IsEmpty() ? VcTexto : FLamina::CorDaRaridade(Txt(Subida, TEXT("raridade"))));
	C += 36.f * S;
	if (Subida.IsValid())
	{
		const int32 Nivel = Int(Subida, TEXT("nivel")), NivelDoPremio = Int(Premio, TEXT("nivel"));
		Escrever(FString::Printf(TEXT("Nível %d"), Nivel), X1 + M, C, 20.f, VcTexto);
		C += 32.f * S;
		Medidor(X1 + M, C, Dentro1, 12.f * S, static_cast<float>(Num(Subida, TEXT("parte"))), FLinearColor(0.79f, 0.48f, 0.12f));
		C += 24.f * S;
		if (Premio.IsValid())
			C += Paragrafo((NivelDoPremio <= Nivel ? FString(TEXT("À sua espera nas árvores (T): ")) : FString::Printf(TEXT("No nível %d: "), NivelDoPremio)) + Txt(Premio, TEXT("nome")) + TEXT("."), X1 + M, C, Dentro1, 16.f, VcFraco);
		C += 18.f * S;
	}
	if (Sim(At, TEXT("tem")))
	{
		DrawRect(VcBorda, X1 + M, C, Dentro1, 1.5f * S);
		C += 16.f * S;
		Escrever(TEXT("Pontos por nível"), X1 + M, C, 17.f, VcTitulo);
		C += 28.f * S;
		C += Paragrafo(Int(At, TEXT("proximo")) > 0 ? FString::Printf(TEXT("Cada nível dá %d pontos. Classes de qualidade maior dão mais."), Int(At, TEXT("por_nivel"))) : FString(TEXT("Você já tem todos os pontos que esta classe dá por agora.")), X1 + M, C, Dentro1, 16.f, VcFraco) + 16.f * S;
	}
	DrawRect(VcBorda, X1 + M, C, Dentro1, 1.5f * S);
	C += 16.f * S;
	Imagem(TEXT("moeda"), X1 + M, C - 3.f * S, 28.f * S, 28.f * S);
	Escrever(FString::Printf(TEXT("%d moedas"), Int(P, TEXT("moedas"))), X1 + M + 38.f * S, C, 18.f, VcChama);
	C += 42.f * S;
	if (const FObj Marca = Sub(P, TEXT("marca")); Marca.IsValid())
	{
		Escrever(Txt(Marca, TEXT("nome")), X1 + M, C, 17.f, VcTitulo);
		C += 27.f * S;
		C += Paragrafo(Txt(Marca, TEXT("da")), X1 + M, C, Dentro1, 15.f, VcBom) + 5.f * S;
		Paragrafo(Txt(Marca, TEXT("tira")), X1 + M, C, Dentro1, 15.f, FLinearColor(1.f, 0.46f, 0.34f));
	}
	else Paragrafo(TEXT("Vitórias, quedas e as suas obras estão no Diário (J)."), X1 + M, C, Dentro1, 15.f, VcFraco);
	Botao(TEXT("As suas árvores (T)"), X1 + M, Topo + Alto - 88.f * S, Dentro1, 44.f * S, false, [Z]() { Z->AbrirArvores(); });
	Escrever(TEXT("Só você vê estes números."), X1 + L1 / 2.f, Topo + Alto - 32.f * S, 14.f, VcFraco, true);

	// ---------------------------------------------------------------- os cinco atributos
	const float Dentro2 = L2 - 2.f * M;
	C = Topo + M;
	Escrever(TEXT("Atributos"), X2 + M, C, 26.f, VcTexto);
	if (!Sim(At, TEXT("tem")))
	{
		Paragrafo(TEXT("Este personagem já nasceu pronto, com a força da classe dele. Por isso não tem pontos para distribuir."), X2 + M, C + 48.f * S, Dentro2, 18.f, VcTexto);
		return;
	}
	const int32 Postos = Z->PontosPorConfirmar(), Livres = FMath::Max(0, Int(At, TEXT("livres")) - Postos);
	const bool bMexeu = Postos > 0, bHaPontos = Livres > 0;
	const FString DitoLivres = bHaPontos ? (Livres == 1 ? FString(TEXT("1 ponto livre")) : FString::Printf(TEXT("%d pontos livres"), Livres)) : FString(bMexeu ? TEXT("Todos os pontos usados") : TEXT("Nenhum ponto livre"));
	Escrever(DitoLivres, X2 + L2 - M - static_cast<float>(DitoLivres.Len()) * 9.9f * S, C + 6.f * S, 19.f, bHaPontos ? VcChama : VcFraco);
	C += 50.f * S;
	const APlayerController* Quem = GetOwningPlayerController();
	const int32 DeUmaVez = Quem && (Quem->IsInputKeyDown(EKeys::LeftShift) || Quem->IsInputKeyDown(EKeys::RightShift)) ? 5 : 1;
	const TArray<FObj> Atributos = Lista(At, TEXT("lista"));
	const float Vao = 12.f * S, AltoDaLinha = (Topo + Alto - M - C - 4.f * Vao) / 5.f, LadoDoBotao = 44.f * S;
	const auto Sinal = [&](const TCHAR* Qual, float BX, float BY, bool bVale, TFunction<void()> Faz)
	{
		const bool bEmCima = bVale && MouseEm(BX, BY, LadoDoBotao, LadoDoBotao);
		DrawRect(bVale ? VcTitulo : VcBorda, BX - 1.5f * S, BY - 1.5f * S, LadoDoBotao + 3.f * S, LadoDoBotao + 3.f * S);
		DrawRect(bEmCima ? FLinearColor(0.28f, 0.16f, 0.05f) : bVale ? VcAceso : FLinearColor(0.02f, 0.016f, 0.013f), BX, BY, LadoDoBotao, LadoDoBotao);
		Escrever(Qual, BX + LadoDoBotao / 2.f, BY + 5.f * S, 27.f, bVale ? VcChama : FLinearColor(0.34f, 0.29f, 0.22f), true);
		if (bVale) Botoes.Add({BX, BY, LadoDoBotao, LadoDoBotao, MoveTemp(Faz)});
	};
	for (const FObj& Um : Atributos)
	{
		const FString Id = Txt(Um, TEXT("id"));
		const bool bPrincipal = Sim(Um, TEXT("principal"));
		const int32 Extra = Z->PontosEm(Id);
		DrawRect(bPrincipal ? VcTitulo : VcBorda, X2 + M - 1.5f * S, C - 1.5f * S, Dentro2 + 3.f * S, AltoDaLinha + 3.f * S);
		DrawRect(bPrincipal ? VcAceso : FLinearColor(0.012f, 0.009f, 0.008f), X2 + M, C, Dentro2, AltoDaLinha);
		IconeDoAtributo(Id, X2 + M + 12.f * S, C + (AltoDaLinha - 46.f * S) / 2.f, 46.f * S, bPrincipal ? VcChama : VcFraco);
		const float TX = X2 + M + 74.f * S, LarguraDoTexto = Dentro2 - 74.f * S - 190.f * S;
		const FString Faz = Txt(Um, TEXT("faz"));
		const float AltoDoTexto = 28.f * S + Paragrafo(Faz, 0.f, 0.f, LarguraDoTexto, 15.f, VcTexto, true);
		const float TY = C + (AltoDaLinha - AltoDoTexto) / 2.f;
		const FString NomeDele = Txt(Um, TEXT("nome"));
		Escrever(NomeDele, TX, TY, 20.f, VcTexto);
		if (bPrincipal) Escrever(TEXT("principal da classe"), TX + (static_cast<float>(NomeDele.Len()) * 11.2f + 14.f) * S, TY + 5.f * S, 14.f, VcChama);
		Paragrafo(Faz, TX, TY + 28.f * S, LarguraDoTexto, 15.f, VcFraco);
		const float BY = C + (AltoDaLinha - LadoDoBotao) / 2.f, Direita = X2 + M + Dentro2 - 14.f * S;
		Sinal(TEXT("+"), Direita - LadoDoBotao, BY, bHaPontos, [Z, Id, DeUmaVez]() { Z->MexerNosPontos(Id, DeUmaVez); });
		Sinal(TEXT("-"), Direita - 156.f * S, BY, Extra > 0, [Z, Id, DeUmaVez]() { Z->MexerNosPontos(Id, -DeUmaVez); });
		Escrever(FString::FromInt(Int(Um, TEXT("valor")) + Extra), Direita - 78.f * S, BY + 6.f * S, 26.f, Extra > 0 ? VcBom : VcTexto, true);
		C += AltoDaLinha + Vao;
	}

	// ---------------------------------------------------------------- o que muda em você
	const float Dentro3 = L3 - 2.f * M;
	C = Topo + M;
	Escrever(TEXT("O que muda em você"), X3 + M, C, 23.f, VcTexto);
	C += 50.f * S;
	const FString DaArma = TEXT("O golpe já conta a arma equipada: ") + Txt(At, TEXT("arma")) + TEXT(".");
	const float AltoDaArma = Paragrafo(DaArma, 0.f, 0.f, Dentro3, 15.f, VcFraco, true);
	const TArray<FObj> Efeitos = Lista(At, TEXT("efeitos"));
	// de sete a oito linhas, conforme a classe: elas se apertam para caber todas
	const float PassoDaLinha = FMath::Min(72.f * S, (Topo + Alto - M - AltoDaArma - 8.f * S - C) / static_cast<float>(FMath::Max(1, Efeitos.Num())));
	for (const FObj& E : Efeitos)
	{
		const FString Antes = DitoDoEfeito(E, ValorDoEfeito(E, 0)), Agora = DitoDoEfeito(E, ValorDoEfeito(E, Z->PontosEm(Txt(E, TEXT("de")))));
		const bool bMuda = Antes != Agora;
		Escrever(Txt(E, TEXT("nome")), X3 + M, C, 16.f, VcFraco);
		Escrever(Agora, X3 + M, C + 21.f * S, 20.f, bMuda ? VcBom : VcTexto);
		if (bMuda) Escrever(TEXT("era ") + Antes, X3 + M + 176.f * S, C + 25.f * S, 15.f, VcFraco);
		DrawRect(VcBorda, X3 + M, C + PassoDaLinha - 9.f * S, Dentro3, 1.f * S);
		C += PassoDaLinha;
	}
	Paragrafo(DaArma, X3 + M, Topo + Alto - M - AltoDaArma, Dentro3, 15.f, VcFraco);

	// ---------------------------------------------------------------- confirmar
	const float BY = Y + A - 74.f * S, AltoDoBotao = 50.f * S, Fim = X + L - Margem;
	const auto Parado = [&](const TCHAR* Texto, float BX, float BL)
	{
		DrawRect(VcBorda, BX - 1.5f * S, BY - 1.5f * S, BL + 3.f * S, AltoDoBotao + 3.f * S);
		DrawRect(FLinearColor(0.02f, 0.016f, 0.013f), BX, BY, BL, AltoDoBotao);
		Escrever(Texto, BX + BL / 2.f, BY + 15.f * S, 16.f, FLinearColor(0.42f, 0.37f, 0.29f), true);
	};
	const float XConfirmar = Fim - 230.f * S, XDesfazer = XConfirmar - 152.f * S, XSugerido = XDesfazer - 152.f * S;
	if (bMexeu)
	{
		Botao(TEXT("Confirmar"), XConfirmar, BY, 230.f * S, AltoDoBotao, true, [Z]() { Z->ConfirmarPontos(); });
		Botao(TEXT("Desfazer"), XDesfazer, BY, 140.f * S, AltoDoBotao, false, [Z]() { Z->DesfazerPontos(); });
	}
	else
	{
		Parado(TEXT("Confirmar"), XConfirmar, 230.f * S);
		Parado(TEXT("Desfazer"), XDesfazer, 140.f * S);
	}
	if (Int(At, TEXT("livres")) > 0) Botao(TEXT("Sugestões"), XSugerido, BY, 140.f * S, AltoDoBotao, false, [Z]() { Z->bNosJeitos = true; });
	else Parado(TEXT("Sugestões"), XSugerido, 140.f * S);
	FString Recado = TEXT("Os pontos só valem quando você confirma. Depois, só a Mestra da Guilda os devolve, por moedas.");
	if (!bMexeu) Recado = bHaPontos ? FString(TEXT("Ponha os pontos onde quiser. Em dúvida? Sugestões mostra os jeitos de crescer que combinam com a sua classe.")) : (Int(At, TEXT("proximo")) > 0 ? FString::Printf(TEXT("O próximo nível traz mais %d pontos. "), Int(At, TEXT("proximo"))) : FString()) + TEXT("Para refazer a sua escolha, fale com a Mestra da Guilda.");
	if (bHaPontos && Livres > 5) Recado += TEXT(" Com Shift, são cinco de cada vez.");
	Paragrafo(Recado, X1, BY + 3.f * S, XSugerido - X1 - 30.f * S, 16.f, VcTexto);
	if (Z->bNosJeitos && Int(At, TEXT("livres")) > 0) JeitosDeCrescer(Z, At, W, H);
}

void ACardinalHud::JeitosDeCrescer(ACardinalZona* Z, const TSharedPtr<FJsonObject>& At, float W, float H)
{
	Botoes.Reset();                                      // só se responde à escolha
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.66f), 0.f, 0.f, W, H);
	Areas.Add({0.f, 0.f, W, H, nullptr});
	const TArray<FObj> Jeitos = Lista(At, TEXT("jeitos"));
	TMap<FString, FString> NomeDe;
	for (const FObj& Um : Lista(At, TEXT("lista"))) NomeDe.Add(Txt(Um, TEXT("id")), Txt(Um, TEXT("nome")));
	const float M = 28.f * S, Vao = 14.f * S, CL = 330.f * S, CA = 326.f * S, Quantos = static_cast<float>(FMath::Max(1, Jeitos.Num()));
	const float L = 2.f * M + Quantos * CL + (Quantos - 1.f) * Vao, A = 118.f * S + CA + 90.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f;
	DrawRect(VcTitulo, X - 2.f * S, Y - 2.f * S, L + 4.f * S, A + 4.f * S);
	DrawRect(FLinearColor(0.022f, 0.016f, 0.012f, 1.f), X, Y, L, A);
	const int32 Livres = Int(At, TEXT("livres"));
	Escrever(TEXT("Jeitos de crescer"), X + M, Y + 22.f * S, 27.f, VcTexto);
	Paragrafo(Livres == 1 ? FString(TEXT("Cada um diz onde pôr o seu ponto livre. Você ainda pode mudar antes de confirmar.")) : FString::Printf(TEXT("Cada um divide os seus %d pontos de um modo. Você ainda pode mudar antes de confirmar."), Livres), X + M, Y + 62.f * S, L - 2.f * M, 16.f, VcFraco);
	for (int32 i = 0; i < Jeitos.Num(); ++i)
	{
		const FObj& J = Jeitos[i];
		const bool bSeu = Sim(J, TEXT("seu"));
		const float CX = X + M + static_cast<float>(i) * (CL + Vao), CY = Y + 118.f * S, D = CL - 36.f * S;
		DrawRect(bSeu ? VcChama : VcBorda, CX - 1.5f * S, CY - 1.5f * S, CL + 3.f * S, CA + 3.f * S);
		DrawRect(bSeu ? VcAceso : FLinearColor(0.012f, 0.009f, 0.008f), CX, CY, CL, CA);
		Escrever(Txt(J, TEXT("nome")), CX + 18.f * S, CY + 14.f * S, 23.f, VcTitulo);
		if (bSeu) Escrever(TEXT("o seu até aqui"), CX + CL - 126.f * S, CY + 20.f * S, 14.f, VcChama);
		float C = CY + 52.f * S;
		C += Paragrafo(Txt(J, TEXT("ganha")), CX + 18.f * S, C, D, 16.f, VcBom) + 5.f * S;
		Paragrafo(Txt(J, TEXT("perde")), CX + 18.f * S, C, D, 16.f, VcFraco);
		C = CY + 164.f * S;
		const FObj Pontos = Sub(J, TEXT("pontos"));
		for (const TCHAR* Qual : {TEXT("forca"), TEXT("destreza"), TEXT("inteligencia"), TEXT("espirito"), TEXT("vitalidade")})
		{
			const int32 N = Int(Pontos, Qual);
			if (N <= 0) continue;
			IconeDoAtributo(Qual, CX + 18.f * S, C - 3.f * S, 26.f * S, VcChama);
			Escrever(NomeDe.FindRef(Qual), CX + 54.f * S, C, 17.f, VcTexto);
			Escrever(FString::Printf(TEXT("+%d"), N), CX + CL - 42.f * S, C, 18.f, VcBom, true);
			C += 31.f * S;
		}
		Botao(TEXT("Usar este"), CX + 18.f * S, CY + CA - 60.f * S, D, 44.f * S, true, [Z, Pontos]() { Z->UsarSugestao(Pontos); });
	}
	Botao(TEXT("Voltar"), X + L - M - 150.f * S, Y + A - 64.f * S, 150.f * S, 44.f * S, false, [Z]() { Z->bNosJeitos = false; });
}

void ACardinalHud::ClasseEscolhida(ACardinalZona* Z, float W, float H)
{
	const FObj E = Z->ClasseNova, Pontos = Sub(E, TEXT("pontos"));
	const float L = 660.f * S, M = 36.f * S, Largo = L - 2.f * M, X = (W - L) / 2.f;
	FString Aprendeu;
	const TArray<TSharedPtr<FJsonValue>>* Novas = nullptr;
	if (E->TryGetArrayField(TEXT("aprendeu"), Novas) && Novas)
		for (const TSharedPtr<FJsonValue>& Uma : *Novas) Aprendeu += (Aprendeu.IsEmpty() ? TEXT("") : TEXT(", ")) + Uma->AsString();
	if (!Aprendeu.IsEmpty()) Aprendeu = TEXT("Você aprendeu: ") + Aprendeu + TEXT(".");
	const FString Dito = Txt(E, TEXT("texto"));
	const FString Volta = TEXT("Nesta classe você começa do nível 1, e não perde nenhum ponto de atributo.");
	const FString DoPrincipal = TEXT("O atributo principal da sua classe é ") + Txt(Pontos, TEXT("principal")) + TEXT(".");
	const float AltoDito = Paragrafo(Dito, 0.f, 0.f, Largo, 18.f, VcTexto, true), AltoVolta = Paragrafo(Volta, 0.f, 0.f, Largo, 18.f, VcTexto, true);
	const float AltoAprendeu = Aprendeu.IsEmpty() ? 0.f : Paragrafo(Aprendeu, 0.f, 0.f, Largo, 18.f, VcTexto, true) + 12.f * S;
	const float AltoPrincipal = Paragrafo(DoPrincipal, 0.f, 0.f, Largo, 18.f, VcTexto, true);
	const float A = 82.f * S + AltoDito + 12.f * S + AltoAprendeu + AltoVolta + 18.f * S + 126.f * S + AltoPrincipal + 96.f * S, Y = (H - A) / 2.f;
	Caixa(X, Y, L, A);
	Escrever(Txt(E, TEXT("titulo")), X + M, Y + 26.f * S, 32.f, VcTitulo);
	float C = Y + 82.f * S;
	C += Paragrafo(Dito, X + M, C, Largo, 18.f, VcTexto) + 12.f * S;
	if (!Aprendeu.IsEmpty()) C += Paragrafo(Aprendeu, X + M, C, Largo, 18.f, VcChama) + 12.f * S;
	C += Paragrafo(Volta, X + M, C, Largo, 18.f, VcTexto) + 18.f * S;
	const auto LinhaDaConta = [&](const TCHAR* Rotulo, int32 Quantos, const FLinearColor& Cor)
	{
		Escrever(Rotulo, X + M, C, 18.f, Cor);
		Escrever(FString::FromInt(Quantos), X + L - M - 22.f * S, C, 19.f, Cor, true);
		C += 34.f * S;
	};
	DrawRect(VcBorda, X + M, C - 8.f * S, Largo, 1.5f * S);
	LinhaDaConta(TEXT("Pontos que você já tinha"), Int(Pontos, TEXT("tinha")), VcFraco);
	LinhaDaConta(TEXT("Pontos do primeiro nível da classe"), Int(Pontos, TEXT("ganhou")), VcFraco);
	LinhaDaConta(TEXT("Livres para distribuir de novo"), Int(Pontos, TEXT("livres")), VcChama);
	DrawRect(VcBorda, X + M, C, Largo, 1.5f * S);
	C += 24.f * S;
	Paragrafo(DoPrincipal, X + M, C, Largo, 18.f, VcTexto);
	Botao(TEXT("Distribuir os pontos"), X + M, Y + A - 72.f * S, Largo - 172.f * S, 48.f * S, true, [Z]() { Z->ClasseNova.Reset(); });
	Botao(TEXT("Depois (C)"), X + L - M - 160.f * S, Y + A - 72.f * S, 160.f * S, 48.f * S, false, [Z]() { Z->Fechar(); });
}

void ACardinalHud::PontosLivres(ACardinalZona* Z)
{
	const int32 Livres = Int(Z->Estrada, TEXT("pontos"));
	if (Livres <= 0) return;
	const float PX = 24.f * S, PY = SobVoce + 6.f * S, PL = 320.f * S, PA = 32.f * S;
	SobVoce = PY + PA;
	const bool bEmCima = MouseEm(PX, PY, PL, PA);
	DrawRect(VcTitulo, PX - 1.5f * S, PY - 1.5f * S, PL + 3.f * S, PA + 3.f * S);
	DrawRect(bEmCima ? FLinearColor(0.24f, 0.14f, 0.03f) : VcAceso, PX, PY, PL, PA);
	Escrever(Livres == 1 ? FString(TEXT("1 ponto de atributo livre (C)")) : FString::Printf(TEXT("%d pontos de atributo livres (C)"), Livres), PX + 16.f * S, PY + 7.f * S, 15.f, VcChama);
	Botoes.Add({PX, PY, PL, PA, [Z]() { if (Z->Painel != EPainel::Personagem) Z->AbrirPersonagem(); }});
}

void ACardinalHud::Diario(ACardinalZona* Z, float H)
{
	const float L = 600.f * S, A = 720.f * S, X = 36.f * S, Y = (H - A) / 2.f - 20.f * S, M = 26.f * S, Largo = L - 2.f * M;
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const FObj P = Z->Perfil, D = Sub(P, TEXT("diario"));
	float C = Y + 78.f * S;

	// ---------------------------------------------------------------- até aqui: o que antes ficava na janela "Você"
	Escrever(TEXT("Até aqui"), X + M, C, 20.f, VcTitulo);
	C += 32.f * S;
	const float Meia = (Largo - 10.f * S) / 2.f;
	const auto Conta = [&](const TCHAR* Rotulo, int32 Quantas, float CX)
	{
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.04f), CX, C, Meia, 40.f * S);
		Escrever(Rotulo, CX + 14.f * S, C + 11.f * S, 15.f, VcFraco);
		Escrever(FString::FromInt(Quantas), CX + Meia - 34.f * S, C + 8.f * S, 20.f, VcTexto, true);
	};
	Conta(TEXT("Vitórias"), Int(P, TEXT("vitorias")), X + M);
	Conta(TEXT("Quedas"), Int(P, TEXT("derrotas")), X + M + Meia + 10.f * S);
	C += 54.f * S;
	const TArray<FObj> Obras = Lista(P, TEXT("obras"));
	if (Obras.Num() > 0)
	{
		Escrever(TEXT("As suas últimas obras"), X + M, C, 17.f, VcTitulo);
		C += 27.f * S;
		for (int32 i = Obras.Num() - 1; i >= FMath::Max(0, Obras.Num() - 3); --i)
		{
			const FObj& U = Obras[i];
			Escrever(Txt(U, TEXT("titulo")) + (Sim(U, TEXT("trincou")) ? FString(TEXT(", trincada")) : TEXT(", ") + Txt(U, TEXT("qualidade")) + FString::Printf(TEXT(", nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota"))))), X + M, C, 15.f, VcTexto);
			C += 23.f * S;
		}
		C += 8.f * S;
	}
	DrawRect(VcBorda, X + M, C, Largo, 1.5f * S);
	C += 16.f * S;

	const TArray<FObj> Palavras = Lista(D, TEXT("palavras")), Lugares = Lista(D, TEXT("vestigios"));
	if (Lugares.Num() == 0)
	{
		Escrever(TEXT("Páginas em branco"), X + M, C, 22.f, VcTitulo);
		Paragrafo(TEXT("O que você examinar pelo mundo fica anotado aqui. Procure o que brilha em azul: quase sempre é algo que os outros deixaram de ler."), X + M, C + 36.f * S, Largo, 16.f, VcTexto);
		return;
	}
	if (Palavras.Num() > 0)
	{
		Escrever(TEXT("Palavras que ninguém usa mais"), X + M, C, 20.f, VcTitulo);
		C += 34.f * S;
		for (const FObj& Uma : Palavras)
		{
			if (C > Y + A - 90.f * S) break;
			Escrever(Txt(Uma, TEXT("palavra")), X + M, C, 21.f, FLinearColor(0.45f, 0.75f, 1.f));
			const float AltoDoPalpite = Paragrafo(Txt(Uma, TEXT("palpite")), X + M + 110.f * S, C + 3.f * S, Largo - 110.f * S, 16.f, VcTexto);
			C += FMath::Max(30.f * S, AltoDoPalpite + 8.f * S);
		}
		C += 12.f * S;
	}
	if (C > Y + A - 90.f * S) return;
	Escrever(TEXT("Lugares"), X + M, C, 20.f, VcTitulo);
	C += 32.f * S;
	for (int32 i = Lugares.Num() - 1; i >= 0; --i)
	{
		const FObj& U = Lugares[i];
		if (C > Y + A - 50.f * S) break;
		Escrever(Txt(U, TEXT("nome")), X + M, C, 16.f, VcTexto);
		C += 22.f * S;
		// o texto inteiro só se couber; relendo no lugar, ele volta completo
		const FString Lido = Txt(U, TEXT("texto"));
		const bool bCabe = C < Y + A - 130.f * S;
		C += Paragrafo(bCabe ? Lido : Lido.Left(64) + TEXT("..."), X + M + 10.f * S, C, Largo - 20.f * S, 13.f, VcFraco) + 8.f * S;
	}
}
