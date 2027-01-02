// A Mestra da Guilda na tela: uma conversa com poucas escolhas e, à parte, a página dos contratos.
// Antes tudo morava numa janela só, e quem cumpria uma missão falando com ela não via resposta nenhuma (relato do autor, 29/12/2026).
#include "CardinalHud.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor Claro(0.93f, 0.88f, 0.76f), Dourado(0.95f, 0.65f, 0.2f), Suave(0.62f, 0.56f, 0.47f), Chama(1.f, 0.76f, 0.34f), Verde(0.50f, 0.90f, 0.56f), Fala(1.f, 0.84f, 0.60f), Azul(0.4f, 0.75f, 1.f);
}

void ACardinalHud::EscolhaDaConversa(const FString& Texto, const FString& Lado, float X, float Y, float L, bool bAcesa, TFunction<void()> Faz)
{
	const float A = 44.f * S;
	const bool bEmCima = MouseEm(X, Y, L, A);
	const float Pisca = 0.5f + 0.5f * FMath::Sin(static_cast<float>(GetWorld()->GetTimeSeconds()) * 3.f);
	DrawRect(bAcesa ? FLinearColor(1.f, 0.70f, 0.22f, 0.55f + 0.45f * Pisca) : FLinearColor(0.55f, 0.36f, 0.12f, 0.55f), X - 1.5f * S, Y - 1.5f * S, L + 3.f * S, A + 3.f * S);
	DrawRect(bAcesa ? (bEmCima ? FLinearColor(0.24f, 0.14f, 0.03f) : FLinearColor(0.13f, 0.075f, 0.018f)) : bEmCima ? FLinearColor(0.10f, 0.065f, 0.035f) : FLinearColor(0.035f, 0.026f, 0.020f), X, Y, L, A);
	Escrever(Texto, X + 16.f * S, Y + 11.f * S, 18.f, bAcesa ? Chama : Claro);
	if (!Lado.IsEmpty()) Escrever(Lado, X + L - (Lado.Len() * 8.4f + 16.f) * S, Y + 13.f * S, 15.f, bAcesa ? Chama : Suave);
	Botoes.Add({X, Y, L, A, MoveTemp(Faz)});
}

void ACardinalHud::Guilda(ACardinalZona* Z, float W, float H)
{
	// missão cumprida se conta antes de tudo, mesmo a quem estava lendo os contratos
	if (Z->bNosContratos && !Z->Feito.bPorDizer) QuadroDeContratos(Z, W, H);
	else ConversaDaMestra(Z, W, H);
}

bool ACardinalHud::ConversaDaMissao(ACardinalZona* Z, float W, float H, const TCHAR* Quem, const FString& Nome, bool bSemResposta)
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	const float L = 620.f * S, M = 28.f * S, Largo = L - 2.f * M, X = (W - L) / 2.f;
	bool bRecusada = false;
	const FObj Oferta = Z->OfertaDe(Quem, bRecusada);
	const bool bFeito = Z->Feito.bPorDizer, bRecusou = !bFeito && !Z->DitoDaRecusa.IsEmpty();
	// falar com ela cumpre o passo, e a resposta leva um instante: sem isto as escolhas piscariam antes dela
	const bool bEspera = !bFeito && !bRecusou && (bSemResposta || Z->RespostaVemAi());
	const bool bOferece = !bFeito && !bRecusou && !bEspera && Oferta.IsValid() && (!bRecusada || Z->bQuerOferta);
	if (!bFeito && !bRecusou && !bEspera && !bOferece) return false;

	const FString Dito = bFeito ? Z->Feito.Dito : bRecusou ? Z->DitoDaRecusa : bEspera ? FString(TEXT("...")) : Txt(Oferta, TEXT("texto"));
	const FString Titulo = Txt(Z->Jornada, TEXT("titulo")), Fazer = Txt(Z->Jornada, TEXT("fazer")), Proxima = Fazer.IsEmpty() ? Titulo : Fazer;
	// a próxima é a que ela mesma vai oferecer: isso se conta na página seguinte, e não aqui
	const bool bTemProxima = bFeito && !Proxima.IsEmpty() && !(Oferta.IsValid() && !bRecusada);
	const FString Ganho = bFeito && Z->Feito.Moedas > 0 ? FString::Printf(TEXT("+%d moedas"), Z->Feito.Moedas) : FString();
	const float AltoDoDito = Paragrafo(Dito, 0.f, 0.f, Largo, 18.f, Fala, true);
	const float AltoFeito = 40.f * S + Paragrafo(Z->Feito.Tarefa, 0.f, 0.f, Largo - 28.f * S, 18.f, Verde, true);
	const float AltoProxima = 42.f * S + Paragrafo(Proxima, 0.f, 0.f, Largo - 28.f * S, 23.f, Chama, true);
	// o que se ganhou na venda, ou por que o quadro não veio
	const float AltoDoAviso = Z->AvisoDaGuilda.IsEmpty() || bOferece || bRecusou ? 0.f : Paragrafo(Z->AvisoDaGuilda, 0.f, 0.f, Largo, 17.f, Azul, true) + 10.f * S;
	const float A = 74.f * S + AltoDoDito + AltoDoAviso + (bFeito ? 16.f * S + AltoFeito : 0.f) + (bTemProxima ? 12.f * S + AltoProxima : 0.f) + (bOferece ? 178.f : 86.f) * S, Y = (H - A) / 2.f - 30.f * S;
	Caixa(X, Y, L, A);
	Escrever(Nome, X + M, Y + 18.f * S, 26.f, Dourado);
	float C = Y + 62.f * S;
	if (bOferece)
	{
		Escrever(Txt(Oferta, TEXT("titulo")), X + M, C - 2.f * S, 20.f, Chama);
		C += 34.f * S;
	}
	C += Paragrafo(Dito, X + M, C, Largo, 18.f, Fala) + 16.f * S;
	if (AltoDoAviso > 0.f)
	{
		Paragrafo(Z->AvisoDaGuilda, X + M, C, Largo, 17.f, Azul);
		C += AltoDoAviso;
	}
	if (bFeito)
	{
		DrawRect(FLinearColor(0.03f, 0.10f, 0.045f, 0.9f), X + M, C, Largo, AltoFeito);
		DrawRect(Verde, X + M, C, 4.f * S, AltoFeito);
		Escrever(TEXT("Missão cumprida"), X + M + 16.f * S, C + 8.f * S, 15.f, Suave);
		if (!Ganho.IsEmpty()) Escrever(Ganho, X + M + Largo - (Ganho.Len() * 9.6f + 12.f) * S, C + 7.f * S, 17.f, Chama);
		Paragrafo(Z->Feito.Tarefa, X + M + 16.f * S, C + 29.f * S, Largo - 28.f * S, 18.f, Verde);
		C += AltoFeito + 12.f * S;
	}
	if (bTemProxima)
	{
		DrawRect(FLinearColor(0.10f, 0.06f, 0.015f, 0.9f), X + M, C, Largo, AltoProxima);
		DrawRect(Chama, X + M, C, 4.f * S, AltoProxima);
		Escrever(TEXT("Próxima missão"), X + M + 16.f * S, C + 8.f * S, 15.f, Suave);
		Paragrafo(Proxima, X + M + 16.f * S, C + 30.f * S, Largo - 28.f * S, 23.f, Chama);
	}
	if (bOferece)
	{
		EscolhaDaConversa(Txt(Oferta, TEXT("aceitar")), TEXT("aceitar"), X + M, Y + A - 122.f * S, Largo, true, [Z]() { Z->ResponderOferta(true); });
		EscolhaDaConversa(Txt(Oferta, TEXT("recusar")), TEXT("a oferta espera"), X + M, Y + A - 68.f * S, Largo, false, [Z]() { Z->ResponderOferta(false); });
	}
	else if (bFeito || bRecusou) EscolhaDaConversa(TEXT("Continuar"), TEXT("E"), X + M, Y + A - 68.f * S, Largo, true, [Z]() { Z->ContinuarNaConversa(); });
	else if (T - Z->GuildaEm > 1.5f) EscolhaDaConversa(TEXT("Até logo"), TEXT("E"), X + M, Y + A - 68.f * S, Largo, false, [Z]() { Z->ContinuarNaConversa(); });
	return true;
}

void ACardinalHud::ConversaDaMestra(ACardinalZona* Z, float W, float H)
{
	const FObj Q = Z->Quadro;
	if (ConversaDaMissao(Z, W, H, TEXT("mestra"), TEXT("Mestra da Guilda"), !Q.IsValid())) return;
	const float L = 620.f * S, M = 28.f * S, Largo = L - 2.f * M, X = (W - L) / 2.f;
	bool bRecusada = false;
	const bool bTemAssunto = Z->OfertaDe(TEXT("mestra"), bRecusada).IsValid();
	const FString Dito = TEXT("\"") + Txt(Q, TEXT("fala")) + TEXT("\"");
	const float AltoDoDito = Paragrafo(Dito, 0.f, 0.f, Largo, 18.f, Fala, true);
	const FObj Saque = Sub(Q, TEXT("saque"));
	const int32 Itens = Int(Saque, TEXT("itens"));
	const bool bVende = Z->NoPasso(TEXT("venda"));
	int32 Prontos = 0;
	for (const FObj& P : Lista(Q, TEXT("meus"))) Prontos += Sim(P, TEXT("pronto")) ? 1 : 0;
	const int32 NoQuadro = Lista(Q, TEXT("contratos")).Num() + Lista(Q, TEXT("pedidos")).Num();
	const FString Recado = !Z->AvisoDaGuilda.IsEmpty() ? Z->AvisoDaGuilda : Itens == 0 && bVende ? FString(TEXT("A mochila está vazia. A caça da Baixada Mansa serve.")) : FString();
	const float AltoDoRecado = Recado.IsEmpty() ? 0.f : Paragrafo(Recado, 0.f, 0.f, Largo, 16.f, Azul, true) + 10.f * S;
	const int32 Refazer = Int(Q, TEXT("refazer"));             // quanto custa ter os pontos de atributo de volta; zero se não há nenhum posto
	const FObj Risca = Sub(Q, TEXT("risca"));
	const bool bDoRisca = Sim(Risca, TEXT("ha")), bMarca = Sim(Risca, TEXT("marca"));
	const FString Falta = Txt(Risca, TEXT("falta"));
	const bool bEscolhe = Itens > 0 && !bVende;                // na missão da venda, uma escolha só
	const int32 Linhas = 4 + (bDoRisca ? 1 : 0) + (Itens > 0 ? 1 : 0) + (bEscolhe ? 1 : 0) + (bTemAssunto ? 1 : 0) + (Refazer > 0 ? 1 : 0);
	const float A = 78.f * S + AltoDoDito + AltoDoRecado + static_cast<float>(Linhas) * 54.f * S + 16.f * S, Y = (H - A) / 2.f - 30.f * S;
	Caixa(X, Y, L, A);
	Escrever(TEXT("Mestra da Guilda"), X + M, Y + 18.f * S, 26.f, Dourado);
	Imagem(TEXT("moeda"), X + L - M - 150.f * S, Y + 19.f * S, 28.f * S, 28.f * S);
	Escrever(FString::Printf(TEXT("%d moedas"), Int(Q, TEXT("moedas"))), X + L - M - 114.f * S, Y + 22.f * S, 18.f, Claro);
	float C = Y + 62.f * S;
	C += Paragrafo(Dito, X + M, C, Largo, 18.f, Fala) + 16.f * S;
	if (!Recado.IsEmpty())
	{
		Paragrafo(Recado, X + M, C, Largo, 16.f, Azul);
		C += AltoDoRecado;
	}
	if (Itens > 0)
	{
		const int32 Paga = Int(Saque, TEXT("valor"));
		const FString Quanto = Itens == 1 ? FString::Printf(TEXT("1 item, %d moedas"), Paga) : FString::Printf(TEXT("%d itens, %d moedas"), Itens, Paga);
		// vender é tudo de uma vez, ferro inclusive: fora da missão da caça, o nome da escolha diz isso
		EscolhaDaConversa(bVende ? TEXT("Vender o que você caçou") : TEXT("Vender tudo o que há na mochila"), Quanto,
			X + M, C, Largo, bVende, [Z]() { Z->NaGuilda(TEXT("vender"), FString()); });
		C += 54.f * S;
	}
	if (bEscolhe)
	{
		EscolhaDaConversa(TEXT("Escolher o que vender"), TEXT("B"), X + M, C, Largo, false, [Z]() { Z->AbrirBolsa(); Z->AbaDaBolsa = 2; });      // a aba dos materiais
		C += 54.f * S;
	}
	EscolhaDaConversa(TEXT("Ver os contratos"), Prontos > 0 ? FString::Printf(TEXT("%d para entregar"), Prontos) : FString::Printf(TEXT("%d no quadro"), NoQuadro), X + M, C, Largo, Prontos > 0 && !bVende,
		[Z]() { Z->bNosContratos = true; Z->bQuerRefazer = false; Z->AvisoDaGuilda.Empty(); });
	C += 54.f * S;
	if (bTemAssunto)
	{
		EscolhaDaConversa(TEXT("Sobre o ferreiro velho"), FString(), X + M, C, Largo, false, [Z]() { Z->bQuerOferta = true; });
		C += 54.f * S;
	}
	if (bDoRisca)
	{
		// quem tem a marca quer tirá-la; quem não tem, saber do que se trata
		if (bMarca) EscolhaDaConversa(TEXT("Tirar a Marca do Risco"), Falta.IsEmpty() ? FString(TEXT("gordura e fel")) : TEXT("falta ") + Falta, X + M, C, Largo, Falta.IsEmpty(), [Z]() { Z->NaGuilda(TEXT("risca"), TEXT("unguento")); });
		else EscolhaDaConversa(TEXT("Sobre o Risca-Chão"), FString(), X + M, C, Largo, false, [Z]() { Z->NaGuilda(TEXT("risca"), FString()); });
		C += 54.f * S;
	}
	if (Refazer > 0)
	{
		EscolhaDaConversa(Z->bQuerRefazer ? TEXT("Clique de novo para confirmar: todos os pontos voltam") : TEXT("Refazer os meus atributos"), FString::Printf(TEXT("%d moedas"), Refazer), X + M, C, Largo, Z->bQuerRefazer, [Z]() { Z->RefazerPontos(); });
		C += 54.f * S;
	}
	EscolhaDaConversa(TEXT("Fundição"), TEXT("ferro refinado e aço"), X + M, C, Largo, false, [Z]() { Z->AbrirComercio(2); });
	C += 54.f * S;
	EscolhaDaConversa(TEXT("Leilão e encomendas"), FString(), X + M, C, Largo, false, [Z]() { Z->AbrirComercio(0); });
	C += 54.f * S;
	EscolhaDaConversa(TEXT("Até logo"), TEXT("E"), X + M, C, Largo, false, [Z]() { Z->ContinuarNaConversa(); });
}

void ACardinalHud::QuadroDeContratos(ACardinalZona* Z, float W, float H)
{
	const FObj Q = Z->Quadro;
	const float L = 860.f * S, M = 28.f * S, X = (W - L) / 2.f;
	const int32 Linhas = FMath::Max(1, Lista(Q, TEXT("meus")).Num()) + Lista(Q, TEXT("contratos")).Num() + FMath::Max(1, Lista(Q, TEXT("pedidos")).Num());
	const float AltoDoAviso = Z->AvisoDaGuilda.IsEmpty() ? 0.f : Paragrafo(Z->AvisoDaGuilda, 0.f, 0.f, L - 2.f * M, 16.f, Azul, true) + 10.f * S;
	const float A = FMath::Min(230.f + static_cast<float>(Linhas) * 50.f, 860.f) * S + AltoDoAviso, Y = (H - A) / 2.f - 10.f * S;      // a janela tem o tamanho do que há nela
	Caixa(X, Y, L, A);
	Escrever(TEXT("Contratos"), X + M, Y + 18.f * S, 28.f, Dourado);
	Botao(TEXT("Voltar (E)"), X + L - 140.f * S, Y + 20.f * S, 112.f * S, 34.f * S, false, [Z]() { Z->ContinuarNaConversa(); });
	if (AltoDoAviso > 0.f) Paragrafo(Z->AvisoDaGuilda, X + M, Y + 66.f * S, L - 2.f * M, 16.f, Azul);
	float C = Y + 72.f * S + AltoDoAviso;

	const auto Secao = [&](const TCHAR* Titulo)
	{
		DrawRect(FLinearColor(0.55f, 0.36f, 0.12f, 0.5f), X + M, C + 26.f * S, L - 2.f * M, 1.5f * S);
		Escrever(Titulo, X + M, C, 19.f, Dourado);
		C += 36.f * S;
	};
	const TArray<FObj> Meus = Lista(Q, TEXT("meus"));
	Secao(TEXT("Seus pedidos"));
	if (Meus.Num() == 0)
	{
		Escrever(TEXT("Nenhum ainda. Aceite um contrato abaixo."), X + M, C, 15.f, Suave);
		C += 30.f * S;
	}
	for (const FObj& P : Meus)
	{
		const FString Id = Txt(P, TEXT("id"));
		const bool bPronto = Sim(P, TEXT("pronto")), bCaca = Txt(P, TEXT("tipo")) == TEXT("caca");
		Escrever(Txt(P, TEXT("titulo")), X + M, C, 16.f, Claro);
		Escrever((bCaca ? FString::Printf(TEXT("%d de %d abatidos"), Int(P, TEXT("feitos")), Int(P, TEXT("total"))) : bPronto ? FString(TEXT("obra pronta para entregar"))
			: FString::Printf(TEXT("forje com nota %d ou mais"), Int(P, TEXT("total")))) + FString::Printf(TEXT("  ·  %d moedas"), Int(P, TEXT("recompensa"))), X + M, C + 21.f * S, 14.f, bPronto ? FLinearColor(0.3f, 0.85f, 0.35f) : Suave);
		if (bPronto) Botao(TEXT("Entregar"), X + L - 278.f * S, C + 3.f * S, 120.f * S, 34.f * S, true, [Z, Id]() { Z->NaGuilda(TEXT("entregar"), Id); });
		Botao(TEXT("Abandonar"), X + L - 148.f * S, C + 3.f * S, 120.f * S, 34.f * S, false, [Z, Id]() { Z->NaGuilda(TEXT("abandonar"), Id); });
		C += 50.f * S;
	}
	const auto Item = [&](const FObj& P, const FString& Titulo, const FString& Texto)
	{
		const FString Id = Txt(P, TEXT("id"));
		const bool bMeu = Meus.ContainsByPredicate([&Id](const FObj& U) { return Txt(U, TEXT("id")) == Id; });
		const bool bDa = Sim(P, TEXT("disponivel"));
		Escrever(Titulo, X + M, C, 16.f, Claro);
		Escrever(bDa ? Texto : Txt(P, TEXT("motivo")), X + M, C + 21.f * S, 13.f, Suave);
		Escrever(FString::Printf(TEXT("%d moedas"), Int(P, TEXT("recompensa"))), X + L - 250.f * S, C + 9.f * S, 16.f, Dourado);
		if (bMeu) Escrever(TEXT("aceito"), X + L - 88.f * S, C + 9.f * S, 15.f, Suave, true);
		else if (bDa) Botao(TEXT("Aceitar"), X + L - 148.f * S, C + 3.f * S, 120.f * S, 34.f * S, true, [Z, Id]() { Z->NaGuilda(TEXT("aceitar"), Id); });
		C += 50.f * S;
	};
	Secao(TEXT("Contratos de caça"));
	for (const FObj& P : Lista(Q, TEXT("contratos"))) Item(P, Txt(P, TEXT("titulo")) + TEXT("  ·  ") + Txt(P, TEXT("requisito")), Txt(P, TEXT("texto")));
	Secao(TEXT("Pedidos do mundo"));
	const TArray<FObj> Pedidos = Lista(Q, TEXT("pedidos"));
	if (Pedidos.Num() == 0) Escrever(TEXT("O quadro do mundo está vazio agora: os outros aventureiros atendem rápido."), X + M, C, 15.f, Suave);
	for (const FObj& P : Pedidos)
	{
		if (C > Y + A - 52.f * S) break;
		Item(P, Txt(P, TEXT("emissor")) + TEXT(": ") + Txt(P, TEXT("requisito")), Txt(P, TEXT("texto")).Left(88));
	}
}
