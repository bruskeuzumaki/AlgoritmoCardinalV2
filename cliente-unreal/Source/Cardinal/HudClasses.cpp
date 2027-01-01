// "As classes", na janela das árvores (T): conhecer as cinco, provar e escolher. Todo texto vem do servidor (estrada.caminhos); aqui só se desenha.
#include "CardinalHud.h"
#include "Leitura.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor ClTexto(0.93f, 0.88f, 0.76f);
	const FLinearColor ClTitulo(0.95f, 0.65f, 0.2f);
	const FLinearColor ClFraco(0.66f, 0.60f, 0.50f);
	const FLinearColor ClChama(1.f, 0.76f, 0.34f);
	const FLinearColor ClAviso(1.f, 0.42f, 0.20f);
	const FLinearColor ClBorda(0.30f, 0.21f, 0.11f, 0.95f);
	const FLinearColor ClFundo(0.022f, 0.016f, 0.012f, 0.97f);
	const FLinearColor ClEscuro(0.012f, 0.009f, 0.008f);

	struct FCorDaClasse { FLinearColor Clara, Escura; };

	/** A cor ajuda a achar a classe, e nunca é o único sinal: o nome, a arma e o papel estão sempre escritos. */
	FCorDaClasse CorDaClasse(const FString& Id)
	{
		if (Id == TEXT("guerreiro")) return {FLinearColor(0.87f, 0.25f, 0.15f), FLinearColor(0.045f, 0.010f, 0.006f)};
		if (Id == TEXT("guardiao")) return {FLinearColor(0.40f, 0.55f, 0.72f), FLinearColor(0.010f, 0.020f, 0.033f)};
		if (Id == TEXT("mago")) return {FLinearColor(0.93f, 0.40f, 0.07f), FLinearColor(0.046f, 0.018f, 0.005f)};
		if (Id == TEXT("cacador")) return {FLinearColor(0.39f, 0.60f, 0.20f), FLinearColor(0.014f, 0.026f, 0.008f)};
		if (Id == TEXT("sacerdotisa")) return {FLinearColor(0.69f, 0.48f, 0.87f), FLinearColor(0.026f, 0.012f, 0.038f)};
		return {ClTitulo, FLinearColor(0.085f, 0.052f, 0.020f)};
	}
}

void ACardinalHud::AbasDasArvores(ACardinalZona* Z, float X, float Y, float L)
{
	Botao(TEXT("As suas árvores"), X + 22.f * S, Y + 20.f * S, 170.f * S, 38.f * S, !Z->bNasClasses, [Z]() { Z->bNasClasses = false; });
	Botao(TEXT("As classes"), X + 200.f * S, Y + 20.f * S, 140.f * S, 38.f * S, Z->bNasClasses, [Z]() { Z->bNasClasses = true; });
	Botao(TEXT("Fechar (T)"), X + L - 142.f * S, Y + 20.f * S, 120.f * S, 38.f * S, false, [Z]() { Z->Fechar(); });
}

void ACardinalHud::Classes(ACardinalZona* Z, float W, float H)
{
	const FObj E = Sub(Z->Perfil, TEXT("estrada"));
	const TArray<FObj> Quais = Lista(E, TEXT("caminhos"));
	if (Quais.Num() == 0) return;
	const float L = 1376.f * S, A = 826.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, Margem = 24.f * S;
	Caixa(X, Y, L, A);
	AbasDasArvores(Z, X, Y, L);

	const bool bProva = Sim(E, TEXT("pode_provar")), bEscolhe = Sim(E, TEXT("pode_escolher"));
	const FString Provando = Txt(E, TEXT("prova"));
	// sem clique nenhum, abre na que se está provando, ou na primeira
	const FString Aberta = Z->ClasseVista.IsEmpty() ? Provando : Z->ClasseVista;
	FObj Q = Quais[0];
	for (const FObj& K : Quais) if (Txt(K, TEXT("id")) == Aberta) Q = K;
	const FString Id = Txt(Q, TEXT("id")), NomeDela = Txt(Q, TEXT("nome"));
	const FCorDaClasse Cor = CorDaClasse(Id);
	const FLinearColor Ferro(0.80f, 0.86f, 0.93f);
	const auto DaMao = [](const FObj& K) { const FString Mao = Txt(K, TEXT("na_mao")); return Mao == TEXT("espada") ? FString(TEXT("espada_curta")) : Mao; };

	const float Topo = Y + 76.f * S, Alto = A - 76.f * S - 92.f * S, M = 22.f * S;
	const float X1 = X + Margem, L1 = 290.f * S, X2 = X1 + L1 + 18.f * S, L2 = 664.f * S, X3 = X2 + L2 + 18.f * S, L3 = 338.f * S;

	// ---------------------------------------------------------------- as cinco
	const float Vao = 10.f * S, AltoDoCartao = (Alto - Vao * static_cast<float>(Quais.Num() - 1)) / static_cast<float>(Quais.Num());
	float C = Topo;
	for (const FObj& K : Quais)
	{
		const FString Este = Txt(K, TEXT("id"));
		const FCorDaClasse Dela = CorDaClasse(Este);
		const bool bAcesa = Este == Id, bEmCima = MouseEm(X1, C, L1, AltoDoCartao);
		DrawRect(bAcesa ? Dela.Clara : bEmCima ? ClTexto : ClBorda, X1 - 2.f * S, C - 2.f * S, L1 + 4.f * S, AltoDoCartao + 4.f * S);
		DrawRect(bAcesa ? Dela.Escura : ClFundo, X1, C, L1, AltoDoCartao);
		IconeDaReceita(DaMao(K), Ferro, X1 + 14.f * S, C + (AltoDoCartao - 66.f * S) / 2.f, 66.f * S);
		const bool bNestaProva = Este == Provando;
		const float TY = C + AltoDoCartao / 2.f - (bNestaProva ? 37.f : 26.f) * S;
		Escrever(Txt(K, TEXT("nome")), X1 + 94.f * S, TY, 22.f, ClTexto);
		Escrever(Txt(K, TEXT("papel")), X1 + 94.f * S, TY + 30.f * S, 16.f, Dela.Clara);
		if (bNestaProva) Escrever(TEXT("Você está provando"), X1 + 94.f * S, TY + 53.f * S, 15.f, ClChama);
		Botoes.Add({X1, C, L1, AltoDoCartao, [Z, Este]() { Z->VerClasse(Este); }});
		C += AltoDoCartao + Vao;
	}

	// ---------------------------------------------------------------- a que se está vendo
	const float Dentro2 = L2 - 2.f * M;
	DrawRect(ClBorda, X2 - 1.5f * S, Topo - 1.5f * S, L2 + 3.f * S, Alto + 3.f * S);
	DrawRect(ClFundo, X2, Topo, L2, Alto);
	const float AltoDaFaixa = 138.f * S;
	DrawRect(Cor.Escura, X2, Topo, L2, AltoDaFaixa);
	DrawRect(Cor.Clara, X2, Topo + AltoDaFaixa, L2, 3.f * S);
	IconeDaReceita(DaMao(Q), Ferro, X2 + M, Topo + 14.f * S, 110.f * S);
	const float FX = X2 + M + 132.f * S;
	Escrever(NomeDela, FX, Topo + 16.f * S, 36.f, ClTexto);
	Escrever(Txt(Q, TEXT("papel")), FX, Topo + 62.f * S, 19.f, Cor.Clara);
	Paragrafo(Txt(Q, TEXT("dom")), FX, Topo + 90.f * S, Dentro2 - 132.f * S, 16.f, ClTexto);

	C = Topo + AltoDaFaixa + 20.f * S;
	C += Paragrafo(Txt(Q, TEXT("luta")), X2 + M, C, Dentro2, 18.f, ClTexto) + 12.f * S;
	const float Meia = (Dentro2 - 24.f * S) / 2.f, XG = X2 + M + Meia + 24.f * S;
	Escrever(TEXT("Sozinho"), X2 + M, C, 16.f, ClTitulo);
	Escrever(TEXT("Em grupo"), XG, C, 16.f, ClTitulo);
	C += 24.f * S;
	C += FMath::Max(Paragrafo(Txt(Q, TEXT("so")), X2 + M, C, Meia, 16.f, ClFraco), Paragrafo(Txt(Q, TEXT("grupo")), XG, C, Meia, 16.f, ClFraco)) + 12.f * S;
	Escrever(TEXT("De que distância você ataca"), X2 + M, C, 16.f, ClTitulo);
	C += 25.f * S;
	const float Alcance = static_cast<float>(Num(Q, TEXT("alcance"))), XR = X2 + M + 62.f * S, LR = Dentro2 - 62.f * S;
	const float Longe = LR * 0.64f * FMath::Clamp((Alcance > 0.f ? Alcance : 3.f) / 26.f, 0.f, 1.f);
	Imagem(TEXT("ic_bicho"), X2 + M, C, 50.f * S, 50.f * S, ClFraco);
	DrawRect(ClBorda, XR, C + 23.f * S, LR, 4.f * S);
	DrawRect(Cor.Clara, XR, C + 21.f * S, Longe, 8.f * S);
	DrawRect(ClFundo, XR + Longe, C + 8.f * S, 196.f * S, 34.f * S);
	IconeDaReceita(DaMao(Q), Ferro, XR + Longe + 6.f * S, C + 5.f * S, 40.f * S);
	Escrever(Alcance > 0.f ? FString::Printf(TEXT("Até %d metros"), FMath::RoundToInt32(Alcance)) : FString(TEXT("Colado no bicho")), XR + Longe + 54.f * S, C + 15.f * S, 17.f, ClTexto);

	// ---------------------------------------------------------------- o que se aprende, nível a nível
	const TArray<FObj> Aprende = Lista(Q, TEXT("aprende"));
	const float HY = Topo + Alto - 224.f * S;
	DrawRect(ClBorda, X2 + M, HY, Dentro2, 1.5f * S);
	Escrever(TEXT("O que você aprende"), X2 + M, HY + 14.f * S, 21.f, ClTexto);
	Escrever(TEXT("Clique para ver cada uma"), X2 + M + Dentro2 - 176.f * S, HY + 19.f * S, 15.f, ClFraco);
	const int32 Vista = FMath::Clamp(Z->HabilidadeVista, 0, FMath::Max(0, Aprende.Num() - 1));
	const float Lado = 54.f * S, Passo = FMath::Min(68.f * S, (Dentro2 - Lado) / static_cast<float>(FMath::Max(1, Aprende.Num() - 1)));
	for (int32 i = 0; i < Aprende.Num(); ++i)
	{
		const float QX = X2 + M + static_cast<float>(i) * Passo, QY = HY + 50.f * S;
		const FString Qual = Txt(Aprende[i], TEXT("id"));
		const bool bEsta = i == Vista;
		DrawRect(bEsta ? ClChama : MouseEm(QX, QY, Lado, Lado) ? ClTexto : ClBorda, QX - 3.f * S, QY - 3.f * S, Lado + 6.f * S, Lado + 6.f * S);
		DrawRect(ClEscuro, QX, QY, Lado, Lado);
		Imagem(Qual.IsEmpty() ? FName(TEXT("ic_jeito")) : FName(*Qual), QX, QY, Lado, Lado);
		Escrever(FString::Printf(TEXT("Nv. %d"), Int(Aprende[i], TEXT("nivel"))), QX + Lado / 2.f, QY + Lado + 6.f * S, 14.f, bEsta ? ClChama : ClFraco, true);
		Botoes.Add({QX, QY, Lado, Lado + 24.f * S, [Z, i]() { Z->VerHabilidade(i); }});
	}
	if (Aprende.IsValidIndex(Vista))
	{
		const FObj& U = Aprende[Vista];
		const float DY = HY + 138.f * S;
		const int32 Nv = Int(U, TEXT("nivel"));
		DrawRect(ClBorda, X2 + M - 1.5f * S, DY - 1.5f * S, Dentro2 + 3.f * S, 73.f * S);
		DrawRect(ClEscuro, X2 + M, DY, Dentro2, 70.f * S);
		const FString NomeDaArte = Txt(U, TEXT("nome"));
		Escrever(NomeDaArte, X2 + M + 14.f * S, DY + 6.f * S, 18.f, ClTexto);
		Escrever(Nv <= 1 ? FString(TEXT("já no primeiro nível")) : FString::Printf(TEXT("no nível %d da classe"), Nv), X2 + M + 14.f * S + static_cast<float>(NomeDaArte.Len()) * 10.2f * S + 14.f * S, DY + 9.f * S, 15.f, ClChama);
		Paragrafo(Txt(U, TEXT("faz")), X2 + M + 14.f * S, DY + 29.f * S, Dentro2 - 28.f * S, 15.f, ClFraco);
	}

	// ---------------------------------------------------------------- o que muda para a pessoa
	const float Dentro3 = L3 - 2.f * M;
	DrawRect(ClBorda, X3 - 1.5f * S, Topo - 1.5f * S, L3 + 3.f * S, Alto + 3.f * S);
	DrawRect(ClFundo, X3, Topo, L3, Alto);
	C = Topo + M;
	Escrever(TEXT("O que muda para você"), X3 + M, C, 23.f, ClTexto);
	C += 44.f * S;
	const auto Muda = [&](const TCHAR* Rotulo, const FString& Oque, const FString& Dito)
	{
		Escrever(Rotulo, X3 + M, C, 15.f, ClFraco);
		C += 21.f * S;
		if (!Oque.IsEmpty())
		{
			Escrever(Oque, X3 + M, C, 19.f, ClTexto);
			C += 27.f * S;
		}
		C += Paragrafo(Dito, X3 + M, C, Dentro3, 15.f, Oque.IsEmpty() ? ClTexto : ClFraco) + 15.f * S;
	};
	const FString Mao = Txt(Q, TEXT("na_mao"));
	Muda(TEXT("A sua arma"), Mao.Left(1).ToUpper() + Mao.Mid(1), Txt(Q, TEXT("arma")));
	Muda(TEXT("Atributo principal"), Txt(Q, TEXT("atributo")), Txt(Q, TEXT("atributo_faz")));
	Muda(TEXT("O seu nível"), TEXT("Volta ao 1, agora na classe"), Txt(Q, TEXT("nivel")));
	Muda(TEXT("Continua com você"), FString(), Txt(Q, TEXT("fica")));
	const FString Atencao = TEXT("Atenção: ") + Txt(Q, TEXT("atencao"));
	const float AltoDaAtencao = Paragrafo(Atencao, 0.f, 0.f, Dentro3, 16.f, ClAviso, true), AY = Topo + Alto - M - AltoDaAtencao;
	DrawRect(ClBorda, X3 + M, AY - 14.f * S, Dentro3, 1.5f * S);
	Paragrafo(Atencao, X3 + M, AY, Dentro3, 16.f, ClAviso);

	// ---------------------------------------------------------------- provar e escolher
	const float BY = Y + A - 74.f * S, AltoDoBotao = 50.f * S, Fim = X + L - Margem;
	const float LEscolher = 300.f * S, XEscolher = Fim - LEscolher, LProvar = 190.f * S, XProvar = XEscolher - 12.f * S - LProvar;
	const auto Parado = [&](const FString& Texto, float BX, float BL)
	{
		DrawRect(ClBorda, BX - 1.5f * S, BY - 1.5f * S, BL + 3.f * S, AltoDoBotao + 3.f * S);
		DrawRect(FLinearColor(0.02f, 0.016f, 0.013f), BX, BY, BL, AltoDoBotao);
		Escrever(Texto, BX + BL / 2.f, BY + 15.f * S, 16.f, FLinearColor(0.42f, 0.37f, 0.29f), true);
	};
	const bool bEstaProva = Id == Provando;
	if (bProva) Botao(bEstaProva ? TEXT("Parar de provar") : TEXT("Provar"), XProvar, BY, LProvar, AltoDoBotao, false, [Z, Id, bEstaProva]() { Z->ClasseVista = Id; Z->Trilhar(TEXT("provar"), bEstaProva ? FString(TEXT("aprendiz")) : Id); });
	else Parado(TEXT("Provar no nível 6"), XProvar, LProvar);
	const FString Escolher = TEXT("Escolher ") + NomeDela;
	if (bEscolhe) Botao(Escolher, XEscolher, BY, LEscolher, AltoDoBotao, true, [Z, Id]() { Z->CaminhoCerto = Id; });
	else Parado(TEXT("Escolher no nível 8"), XEscolher, LEscolher);
	const FString Recado = !bProva ? TEXT("Conheça as classes à vontade. No nível 6 você pode provar todas; no 8, escolhe a sua.")
		: bEstaProva ? TEXT("Você está provando esta classe. Feche a janela e lute um pouco. Parar não custa nada.")
		: bEscolhe ? TEXT("Em dúvida? Prove antes: não custa nada, e você pode provar todas.")
		: TEXT("Provar não custa nada, e você prova quantas quiser. No nível 8 você escolhe a sua.");
	Paragrafo(Recado, X1, BY + 3.f * S, XProvar - X1 - 30.f * S, 16.f, ClTexto);

	if (bEscolhe && Z->CaminhoCerto == Id) CertezaDaClasse(Z, Q, W, H);
}

void ACardinalHud::CertezaDaClasse(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Q, float W, float H)
{
	Botoes.Reset();                                      // só se responde à pergunta
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.68f), 0.f, 0.f, W, H);
	Areas.Add({0.f, 0.f, W, H, nullptr});
	const FString Id = Txt(Q, TEXT("id")), Escolher = TEXT("Escolher ") + Txt(Q, TEXT("nome"));
	const float L = 660.f * S, M = 34.f * S, Largo = L - 2.f * M;
	const FString Volta = TEXT("Você volta ao nível 1, agora na classe. ") + Txt(Q, TEXT("nivel")), DaArma = Txt(Q, TEXT("arma"));
	const float AltoDaVolta = Paragrafo(Volta, 0.f, 0.f, Largo, 18.f, ClTexto, true), AltoDaArma = Paragrafo(DaArma, 0.f, 0.f, Largo, 18.f, ClTexto, true);
	const float A = 112.f * S + AltoDaVolta + 12.f * S + AltoDaArma + 16.f * S + 30.f * S + 104.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f;
	DrawRect(CorDaClasse(Id).Clara, X - 2.f * S, Y - 2.f * S, L + 4.f * S, A + 4.f * S);
	DrawRect(FLinearColor(0.022f, 0.016f, 0.012f, 1.f), X, Y, L, A);
	const FString Mao = Txt(Q, TEXT("na_mao"));
	IconeDaReceita(Mao == TEXT("espada") ? FString(TEXT("espada_curta")) : Mao, FLinearColor(0.80f, 0.86f, 0.93f), X + M, Y + 22.f * S, 72.f * S);
	Escrever(Escolher + TEXT("?"), X + M + 90.f * S, Y + 40.f * S, 29.f, ClTexto);
	float C = Y + 112.f * S;
	C += Paragrafo(Volta, X + M, C, Largo, 18.f, ClTexto) + 12.f * S;
	C += Paragrafo(DaArma, X + M, C, Largo, 18.f, ClTexto) + 16.f * S;
	Escrever(TEXT("Não dá para trocar de classe depois."), X + M, C, 19.f, ClAviso);
	const float BY = Y + A - 78.f * S;
	Botao(TEXT("Ainda não"), X + M, BY, 220.f * S, 50.f * S, false, [Z]() { Z->CaminhoCerto.Empty(); });
	Botao(Escolher, X + M + 232.f * S, BY, Largo - 232.f * S, 50.f * S, true, [Z, Id]() { Z->Trilhar(TEXT("escolher"), Id); });
}
