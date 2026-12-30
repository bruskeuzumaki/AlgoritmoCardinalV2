// As janelas de missão na tela. Presas no canto, ou no ar ao lado de você: o conteúdo é o mesmo, só muda onde ela mora.
// No capacete de realidade virtual ela será um objeto do mundo de verdade; aqui a flutuante acompanha um ponto ao lado do corpo.
#include "CardinalHud.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Opcoes.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor Papel(0.94f, 0.91f, 0.83f), Chama(1.f, 0.76f, 0.34f), Palido(0.66f, 0.64f, 0.60f), Verde(0.45f, 0.9f, 0.5f);
	constexpr float CumpridaFica = 9.f;
}

void ACardinalHud::OndeFicaAJanela(const ACardinalZona* Z, float W, float H, float L, float A, float& X, float& Y)
{
	const float M = 24.f * S;
	// o canto fica acima da barra de habilidades, e o meio da tela nunca é dela
	float QX = W - L - M, QY = H - A - 168.f * S;
	const APlayerController* C = GetOwningPlayerController();
	const AJogador* Eu = Z->Voce();
	if (FOpcoes::Minhas().Janelas == 1 && C && C->PlayerCameraManager && Eu)
	{
		const FRotator Olhar(0.0, C->PlayerCameraManager->GetCameraRotation().Yaw, 0.0);
		const FVector Ao = Eu->GetActorLocation() + FRotationMatrix(Olhar).GetUnitAxis(EAxis::Y) * 85.0 + FVector(0.0, 0.0, 95.0);
		const FVector P = Project(Ao, false);
		if (P.Z > 0.0)
		{
			QX = FMath::Clamp(static_cast<float>(P.X), W * 0.54f, W - L - M);
			QY = FMath::Clamp(static_cast<float>(P.Y) - A * 0.4f, 120.f * S, H - A - 168.f * S);
		}
	}
	// chega devagar: presa demais ao corpo, ela treme a cada passo
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), Dt = T - JanelaVistaEm;
	JanelaVistaEm = T;
	const FVector2D Quer(QX, QY);
	JanelaOnde = Dt > 0.25f ? Quer : JanelaOnde + (Quer - JanelaOnde) * static_cast<double>(FMath::Clamp(Dt * 7.f, 0.f, 1.f));
	X = static_cast<float>(JanelaOnde.X);
	Y = static_cast<float>(JanelaOnde.Y);
}

bool ACardinalHud::Moldura(const FString& Cabeca, const FLinearColor& Cor, float X, float Y, float L, float A, float Idade)
{
	// abre de uma linha de luz para o tamanho inteiro
	const float Abre = FMath::Clamp(Idade / 0.22f, 0.f, 1.f), Suave_ = 1.f - (1.f - Abre) * (1.f - Abre), Alta = FMath::Max(2.f * S, A * Suave_), Topo = Y + (A - Alta) / 2.f;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.30f), X + 5.f * S, Topo + 7.f * S, L, Alta);
	DrawRect(FLinearColor(0.020f, 0.022f, 0.032f, 0.90f), X, Topo, L, Alta);
	DrawRect(Cor, X, Topo, L, 2.f * S);
	DrawRect(FLinearColor(Cor.R, Cor.G, Cor.B, 0.35f), X, Topo + Alta - 1.f * S, L, 1.f * S);
	if (Abre < 1.f) return false;
	DrawRect(FLinearColor(Cor.R, Cor.G, Cor.B, 0.10f), X, Y + 2.f * S, L, 34.f * S);
	// uma chama em brasa no canto, para saber de longe que tipo de janela é
	Imagem(TEXT("ponto"), X + 14.f * S, Y + 11.f * S, 16.f * S, 16.f * S, Cor);
	Escrever(Cabeca, X + 38.f * S, Y + 10.f * S, 14.f, Cor);
	return true;
}

void ACardinalHud::Janelas(ACardinalZona* Z, float W, float H)
{
	if (FOpcoes::Minhas().Janelas == 2 || Z->Painel != EPainel::Nenhum) return;
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), L = 430.f * S, M = 20.f * S, Largo = L - 2.f * M;
	const auto AlturaDe = [&](const FString& Texto, float Tamanho)
	{
		const int32 Cabem = FMath::Max(10, FMath::RoundToInt32(Largo / (Tamanho * S * 0.53f)));
		return (Texto.Len() / FMath::Max(1, Cabem - 6) + 1) * Tamanho * S * 1.32f;
	};
	float X = 0.f, Y = 0.f;

	// o que se acabou de cumprir vem primeiro, e vai embora sozinho
	if (const float Idade = T - Z->CumpridaEm; Idade < CumpridaFica)
	{
		const float A = 92.f * S + AlturaDe(Z->CumpridaTexto, 15.f) + (Z->CumpridaMoedas > 0 ? 30.f * S : 0.f);
		OndeFicaAJanela(Z, W, H, L, A, X, Y);
		if (!Moldura(Z->CumpridaCabeca, Verde, X, Y, L, A, Idade)) return;
		Escrever(Z->CumpridaTitulo, X + M, Y + 44.f * S, 21.f, Papel);
		const float Fim = Y + 76.f * S + Paragrafo(Z->CumpridaTexto, X + M, Y + 76.f * S, Largo, 15.f, Palido);
		if (Z->CumpridaMoedas > 0) Escrever(FString::Printf(TEXT("+%d moedas"), Z->CumpridaMoedas), X + M, Fim + 8.f * S, 17.f, Chama);
		DrawRect(FLinearColor(Verde.R, Verde.G, Verde.B, 0.6f), X, Y + A - 3.f * S, L * (1.f - Idade / CumpridaFica), 3.f * S);
		return;
	}
	if (!Z->JanelaAberta()) return;
	const FObj J = Z->Janela;
	const FString Texto = Txt(J, TEXT("texto")), Objetivo = Txt(J, TEXT("objetivo"));
	const float A = 190.f * S + AlturaDe(Texto, 15.f);
	OndeFicaAJanela(Z, W, H, L, A, X, Y);
	if (!Moldura(TEXT("UM CHAMADO"), Chama, X, Y, L, A, T - Z->JanelaEm)) return;
	Areas.Add({X, Y, L, A, nullptr});
	Escrever(Txt(J, TEXT("titulo")), X + M, Y + 44.f * S, 22.f, Papel);
	const float C = Y + 80.f * S + Paragrafo(Texto, X + M, Y + 80.f * S, Largo, 15.f, Palido) + 10.f * S;
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.10f), X + M, C - 3.f * S, Largo, 1.f * S);
	Escrever(Objetivo, X + M, C + 6.f * S, 16.f, Papel);
	Escrever(FString::Printf(TEXT("%d moedas, pagas ali mesmo"), Int(J, TEXT("moedas"))), X + M, C + 28.f * S, 14.f, Chama);
	const float BY = Y + A - 50.f * S;
	Botao(TEXT("Y   Atender"), X + M, BY, 186.f * S, 34.f * S, true, [Z]() { Z->ResponderJanela(true); });
	Botao(TEXT("N   Agora não"), X + L - M - 186.f * S, BY, 186.f * S, 34.f * S, false, [Z]() { Z->ResponderJanela(false); });
	const float Parte = FMath::Clamp(static_cast<float>(Num(J, TEXT("resta")) / FMath::Max(1.0, Num(J, TEXT("total")))), 0.f, 1.f);
	DrawRect(FLinearColor(Chama.R, Chama.G, Chama.B, 0.6f), X, Y + A - 3.f * S, L * Parte, 3.f * S);
}

float ACardinalHud::ChamadosEmCurso(ACardinalZona* Z, float W, float Y)
{
	const float X = W - (LarguraDaMissao + 20.f) * S, L = LarguraDaMissao * S;
	for (const FObj& U : Z->Chamados)
	{
		const int32 Feitos = Int(U, TEXT("feitos")), Total = FMath::Max(1, Int(U, TEXT("total")));
		Escrever(Txt(U, TEXT("titulo")), X, Y, 17.f, Chama);
		const FString Id = Txt(U, TEXT("id"));
		if (MouseEm(X, Y - 4.f * S, L, 62.f * S)) Botao(TEXT("largar"), X + L - 74.f * S, Y - 3.f * S, 74.f * S, 26.f * S, false, [Z, Id]() { Z->NaGuilda(TEXT("abandonar"), Id); });
		Y += 24.f * S + Paragrafo(Txt(U, TEXT("objetivo")), X, Y + 24.f * S, L, 16.f, Papel) + 4.f * S;
		if (Total > 1)
		{
			Medidor(X, Y, 200.f * S, 8.f * S, static_cast<float>(Feitos) / Total, Chama);
			Escrever(FString::Printf(TEXT("%d de %d"), Feitos, Total), X + 212.f * S, Y - 5.f * S, 15.f, Palido);
			Y += 16.f * S;
		}
		Y += 12.f * S;
	}
	return Y;
}
