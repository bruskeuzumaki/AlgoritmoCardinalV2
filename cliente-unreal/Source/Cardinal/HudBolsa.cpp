// O quadrado de um item e o ícone de uma arma: lâmina tem o rosto que tem na mão; o que veio da história tem desenho próprio. Servem a toda janela.
#include "CardinalHud.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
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
