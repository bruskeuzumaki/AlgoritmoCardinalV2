// Os materiais de qualquer ofício: um espaço por material na tela, e uma janela só para escolher o que vai nele.
// A lista pode crescer à vontade: a janela mostra em grade, primeiro o que a pessoa tem, e vira a página.
#include "CardinalHud.h"
#include "Lamina.h"
#include "Engine/Canvas.h"

namespace
{
	const FLinearColor MtTexto(0.93f, 0.88f, 0.76f);
	const FLinearColor MtTitulo(0.95f, 0.65f, 0.2f);
	const FLinearColor MtFraco(0.62f, 0.56f, 0.46f);
	const FLinearColor MtBom(0.45f, 0.82f, 0.38f);
	const FLinearColor MtFalta(1.f, 0.46f, 0.32f);
	const FLinearColor MtBorda(0.30f, 0.21f, 0.11f, 0.95f);
	const FLinearColor MtEscuro(0.012f, 0.009f, 0.008f);
	constexpr int32 MtColunas = 3;
	constexpr int32 MtLinhas = 4;
}

void ACardinalHud::EspacoDeMaterial(const FString& Rotulo, const FMaterialNaTela& O, float X, float Y, float L, const FString& Acao, TFunction<void()> Faz)
{
	const float A = 82.f * S;
	const bool bAbre = static_cast<bool>(Faz), bEmCima = bAbre && MouseEm(X, Y, L, A);
	DrawRect(bEmCima ? MtTitulo : MtBorda, X - 1.5f * S, Y - 1.5f * S, L + 3.f * S, A + 3.f * S);
	DrawRect(bEmCima ? FLinearColor(0.028f, 0.021f, 0.016f) : MtEscuro, X, Y, L, A);
	DrawRect(MtBorda, X + 11.f * S, Y + 11.f * S, 60.f * S, 60.f * S);
	DrawRect(FLinearColor(0.006f, 0.005f, 0.005f), X + 12.5f * S, Y + 12.5f * S, 57.f * S, 57.f * S);
	if (!O.Vista.IsEmpty() || !O.Proprio.IsEmpty()) IconeDaLamina(O.Vista, O.Proprio, X + 15.f * S, Y + 15.f * S, 52.f * S);
	else if (!O.Icone.IsNone()) Imagem(O.Icone, X + 15.f * S, Y + 15.f * S, 52.f * S, 52.f * S, O.Tinta);
	Escrever(Rotulo, X + 86.f * S, Y + 9.f * S, 14.f, MtTitulo);
	Escrever(O.Nome, X + 86.f * S, Y + 28.f * S, 19.f, O.Raridade.IsEmpty() ? MtTexto : FLamina::CorDaRaridade(O.Raridade));
	Escrever(O.Linha, X + 86.f * S, Y + 54.f * S, 15.f, O.bApagada ? MtFraco : O.bBasta ? MtBom : MtFalta);
	if (!bAbre) return;
	Escrever(Acao, X + L - 58.f * S, Y + 31.f * S, 16.f, bEmCima ? MtTitulo : MtTexto, true);
	Botoes.Add({X, Y, L, A, MoveTemp(Faz)});
}

void ACardinalHud::EscolherMaterial(const FString& Titulo, const TArray<FMaterialNaTela>& Escolhas, const FString& Escolhido, int32 Pagina, float W, float H,
	TFunction<void(const FString&)> Pegar, TFunction<void(int32)> Virar, TFunction<void()> Voltar)
{
	// primeiro o que dá para usar agora; dentro de cada parte, a ordem do servidor
	TArray<const FMaterialNaTela*> Ordem;
	for (const FMaterialNaTela& O : Escolhas) if (O.bBasta) Ordem.Add(&O);
	for (const FMaterialNaTela& O : Escolhas) if (!O.bBasta) Ordem.Add(&O);
	const int32 Cabem = MtColunas * MtLinhas, Paginas = FMath::Max(1, FMath::DivideAndRoundUp(Ordem.Num(), Cabem));
	const int32 Aqui = FMath::Clamp(Pagina, 0, Paginas - 1);
	const int32 Fileiras = FMath::Clamp(FMath::DivideAndRoundUp(Ordem.Num(), MtColunas), 1, MtLinhas);

	Botoes.Reset();                                      // o que está por baixo não responde enquanto se escolhe
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.62f), 0.f, 0.f, W, H);
	Areas.Add({0.f, 0.f, W, H, nullptr});
	const float M = 24.f * S, Vao = 12.f * S, QL = 292.f * S, QA = 104.f * S;
	const float L = 2.f * M + MtColunas * QL + (MtColunas - 1) * Vao, A = 78.f * S + static_cast<float>(Fileiras) * (QA + Vao) + (Paginas > 1 ? 64.f : 14.f) * S;
	const float X = (W - L) / 2.f, Y = (H - A) / 2.f;
	DrawRect(MtTitulo, X - 2.f * S, Y - 2.f * S, L + 4.f * S, A + 4.f * S);
	DrawRect(FLinearColor(0.022f, 0.016f, 0.012f, 1.f), X, Y, L, A);
	Escrever(Titulo, X + M, Y + 20.f * S, 25.f, MtTexto);
	Botao(TEXT("Voltar (E)"), X + L - M - 126.f * S, Y + 16.f * S, 126.f * S, 40.f * S, false, Voltar);

	for (int32 i = 0; i < Cabem; ++i)
	{
		const int32 Qual = Aqui * Cabem + i;
		if (!Ordem.IsValidIndex(Qual)) break;
		const FMaterialNaTela& O = *Ordem[Qual];
		const float QX = X + M + static_cast<float>(i % MtColunas) * (QL + Vao), QY = Y + 74.f * S + static_cast<float>(i / MtColunas) * (QA + Vao);
		const bool bEste = O.Id == Escolhido, bEmCima = MouseEm(QX, QY, QL, QA);
		DrawRect(bEste ? MtTitulo : bEmCima ? MtTexto : MtBorda, QX - 1.5f * S, QY - 1.5f * S, QL + 3.f * S, QA + 3.f * S);
		DrawRect(bEste ? FLinearColor(0.12f, 0.065f, 0.025f) : bEmCima ? FLinearColor(0.028f, 0.021f, 0.016f) : MtEscuro, QX, QY, QL, QA);
		if (!O.Vista.IsEmpty() || !O.Proprio.IsEmpty()) IconeDaLamina(O.Vista, O.Proprio, QX + 10.f * S, QY + 14.f * S, 52.f * S);
		else if (!O.Icone.IsNone()) Imagem(O.Icone, QX + 10.f * S, QY + 14.f * S, 52.f * S, 52.f * S, O.Tinta);
		const float TX = QX + 72.f * S;
		const FLinearColor CorDoNome = O.Raridade.IsEmpty() ? MtTexto : FLamina::CorDaRaridade(O.Raridade);
		const FLinearColor CorDaLinha = O.bApagada ? MtFraco : O.bBasta ? MtBom : MtFalta;
		if (O.Vista.IsEmpty())
		{
			Escrever(O.Nome, TX, QY + 9.f * S, 18.f, CorDoNome);
			Escrever(O.Linha, TX, QY + 34.f * S, 14.f, CorDaLinha);
			Paragrafo(O.Detalhe, TX, QY + 56.f * S, QL - 80.f * S, 14.f, MtFraco);
		}
		else
		{
			// nome de arma é longo ("Tempestade do Ferreiro sem Nome"): pode tomar duas linhas, e o resto desce
			const float Desce = QY + 8.f * S + Paragrafo(O.Nome, TX, QY + 8.f * S, QL - 80.f * S, 16.f, CorDoNome);
			Escrever(O.Linha, TX, Desce + 2.f * S, 14.f, CorDaLinha);
			Escrever(O.Detalhe, TX, Desce + 21.f * S, 14.f, MtFraco);
		}
		const FString Id = O.Id;
		Botoes.Add({QX, QY, QL, QA, [Pegar, Id]() { Pegar(Id); }});
	}
	if (Paginas <= 1) return;
	const float BY = Y + A - 56.f * S;
	if (Aqui > 0) Botao(TEXT("Anterior"), X + M, BY, 130.f * S, 38.f * S, false, [Virar, Aqui]() { Virar(Aqui - 1); });
	Escrever(FString::Printf(TEXT("%d de %d"), Aqui + 1, Paginas), X + L / 2.f, BY + 9.f * S, 16.f, MtFraco, true);
	if (Aqui + 1 < Paginas) Botao(TEXT("Próxima"), X + L - M - 130.f * S, BY, 130.f * S, 38.f * S, false, [Virar, Aqui]() { Virar(Aqui + 1); });
}
