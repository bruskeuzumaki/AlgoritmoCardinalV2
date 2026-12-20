// O padrão de toda janela e tela de ofício: "Aguarde" enquanto o servidor responde, recusa em caixa legível, sucesso em faixa curta.
// Quem pede algo ao servidor de dentro de uma janela passa por ACardinalZona::PedirComChave, que conta os pedidos no ar; aqui só se mostra.
#include "CardinalHud.h"
#include "Zona.h"

namespace
{
	const FLinearColor AvTexto(0.93f, 0.90f, 0.82f), AvTitulo(0.95f, 0.65f, 0.2f), AvFraco(0.62f, 0.58f, 0.5f), AvAlerta(1.f, 0.45f, 0.25f), AvBom(0.5f, 0.85f, 0.55f),
		AvBorda(0.55f, 0.36f, 0.12f, 0.9f), AvAzul(0.4f, 0.75f, 1.f), AvVerde(0.55f, 0.92f, 0.60f);
}

void ACardinalHud::SobreAJanela(ACardinalZona* Z, float W, float H)
{
	const float Agora = GetWorld()->GetTimeSeconds();
	const float Meio = W / 2.f;

	if (Z->PedidosDaJanela > 0)
	{
		const float Espera = Agora - Z->EsperandoDesde;
		if (Espera < 0.15f) return;                      // resposta rápida não precisa de aviso: evita piscar
		if (Espera > 15.f) { Z->PedidosDaJanela = 0; return; }   // o pedido expira em 10 s: se a conta ficou presa, solta a tela
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.5f), 0.f, 0.f, W, H);
		Botoes.Reset();                                  // o véu cobre a tela: nada por baixo responde ao clique, então ninguém repete o pedido
		Areas.Add({0.f, 0.f, W, H, nullptr});              // e o clique também não chega ao mundo
		const float BL = 560.f * S, BA = 138.f * S, BX = Meio - BL / 2.f, BY = H / 2.f - BA / 2.f;
		DrawRect(AvBorda, BX - 2.f * S, BY - 2.f * S, BL + 4.f * S, BA + 4.f * S);
		DrawRect(FLinearColor(0.045f, 0.04f, 0.035f, 0.98f), BX, BY, BL, BA);
		Escrever(FString(TEXT("Aguarde")) + FString::ChrN(static_cast<int32>(Agora * 3.f) % 4, TEXT('.')), Meio, BY + 18.f * S, 28.f, AvTitulo, true);
		Escrever(TEXT("O servidor está respondendo. Não precisa apertar de novo."), Meio, BY + 62.f * S, 18.f, AvTexto, true);
		Escrever(FString::Printf(TEXT("esperando há %d s"), static_cast<int32>(Espera)), Meio, BY + 98.f * S, 15.f, AvFraco, true);
		return;
	}
	if (Z->AvisoDaJanela.IsEmpty() || Agora - Z->AvisoDaJanelaEm >= (Z->bAvisoRuim ? 600.f : 9.f)) return;

	if (!Z->bAvisoRuim)
	{
		const float SL = 620.f * S, TX = Meio - SL / 2.f + 14.f * S, SY = 70.f * S;
		const float Alt = FMath::Max(40.f * S, Paragrafo(Z->AvisoDaJanela, TX, 0.f, SL - 28.f * S, 16.f, AvBom, true) + 16.f * S);
		DrawRect(FLinearColor(0.04f, 0.14f, 0.06f, 0.95f), Meio - SL / 2.f, SY, SL, Alt);
		Paragrafo(Z->AvisoDaJanela, TX, SY + 8.f * S, SL - 28.f * S, 16.f, AvBom);
		return;
	}
	if (Z->PainelDoAviso != EPainel::Nenhum && Z->PainelDoAviso != Z->Painel) return;      // é de outra janela: espera ela abrir, sem sujar esta
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.5f), 0.f, 0.f, W, H);
	Botoes.Reset();
	Areas.Add({0.f, 0.f, W, H, nullptr});
	const float BL = 640.f * S, Texto = Paragrafo(Z->AvisoDaJanela, 0.f, 0.f, BL - 60.f * S, 20.f, AvTexto, true);
	const float BA = 132.f * S + Texto, BX = Meio - BL / 2.f, BY = H / 2.f - BA / 2.f;
	DrawRect(AvAlerta, BX - 2.f * S, BY - 2.f * S, BL + 4.f * S, BA + 4.f * S);
	DrawRect(FLinearColor(0.055f, 0.035f, 0.03f, 0.98f), BX, BY, BL, BA);
	Escrever(TEXT("Não foi possível"), Meio, BY + 16.f * S, 26.f, AvAlerta, true);
	Paragrafo(Z->AvisoDaJanela, BX + 30.f * S, BY + 60.f * S, BL - 60.f * S, 20.f, AvTexto);
	Botao(TEXT("Entendi"), Meio - 80.f * S, BY + BA - 54.f * S, 160.f * S, 38.f * S, true, [Z]() { Z->AvisoDaJanela.Empty(); });
}

void ACardinalHud::AvisoDaBancada(const FString& Problema, float X, float YFim, float L)
{
	if (Problema.IsEmpty()) return;
	const bool bEspera = Problema.EndsWith(TEXT("..."));
	const FString Fala = Problema.Left(1).ToUpper() + Problema.Mid(1);
	const float Tam = bEspera ? 16.f : 19.f, Texto = Paragrafo(Fala, 0.f, 0.f, L - 40.f * S, Tam, AvTexto, true);
	const float PA = Texto + 26.f * S, PY = YFim - PA;
	DrawRect(bEspera ? FLinearColor(0.35f, 0.5f, 0.7f, 0.9f) : FLinearColor(0.9f, 0.4f, 0.2f, 0.95f), X - 2.f * S, PY - 2.f * S, L + 4.f * S, PA + 4.f * S);
	DrawRect(bEspera ? FLinearColor(0.05f, 0.09f, 0.14f, 0.97f) : FLinearColor(0.14f, 0.06f, 0.04f, 0.97f), X, PY, L, PA);
	Paragrafo(Fala, X + 20.f * S, PY + 13.f * S, L - 40.f * S, Tam, bEspera ? AvAzul : AvTexto);
}

void ACardinalHud::EsperaDaBancada(const TCHAR* Quem, float X, float Y, float L, float A)
{
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f), X, Y, L, A);
	Botoes.Reset();                                      // nada por baixo responde ao clique enquanto espera
	Areas.Add({X, Y, L, A, nullptr});
	const float BL = 420.f * S, BA = 92.f * S, BX = X + L / 2.f - BL / 2.f, BY = Y + A / 2.f - BA / 2.f;
	DrawRect(AvVerde, BX - 2.f * S, BY - 2.f * S, BL + 4.f * S, BA + 4.f * S);
	DrawRect(FLinearColor(0.03f, 0.06f, 0.04f, 0.98f), BX, BY, BL, BA);
	Escrever(FString(TEXT("Aguarde")) + FString::ChrN(static_cast<int32>(GetWorld()->GetTimeSeconds() * 3.f) % 4, TEXT('.')), X + L / 2.f, BY + 14.f * S, 26.f, AvVerde, true);
	Escrever(FString::Printf(TEXT("%s está respondendo. Não aperte de novo."), Quem), X + L / 2.f, BY + 54.f * S, 16.f, AvTexto, true);
}
