// A conversa na tela: as últimas falas no canto, o balão sobre quem falou, e o que fazer com quem incomoda.
#include "CardinalHud.h"
#include "Criatura.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

namespace
{
	const FLinearColor Papel(0.94f, 0.91f, 0.83f), Verde(0.45f, 0.92f, 0.55f), Azulado(0.62f, 0.82f, 1.f), Palido(0.62f, 0.58f, 0.50f);
	constexpr float FicaNoCanto = 16.f, FicaNoBalao = 7.f;
	constexpr int32 CabemNoCanto = 7;
}

void ACardinalHud::Conversa(ACardinalZona* Z, float H)
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), X = 28.f * S, L = 452.f * S;
	const bool bAberta = Z->Escrevendo();
	float Y = H - 262.f * S;
	if (bAberta) DrawRect(FLinearColor(0.012f, 0.013f, 0.02f, 0.55f), 24.f * S, Y - 250.f * S, 460.f * S, 254.f * S);
	int32 Cabem = bAberta ? 10 : CabemNoCanto;
	for (int32 i = Z->Falas.Num() - 1; i >= 0 && Cabem > 0; --i)
	{
		const FFala& F = Z->Falas[i];
		const float Some = bAberta ? 1.f : FMath::Clamp((FicaNoCanto - (T - F.Nasceu)) / 2.f, 0.f, 1.f);
		if (Some < 0.02f) break;
		FLinearColor DoNome = F.bGrupo ? Verde : Azulado, DoTexto = Papel;
		DoNome.A = DoTexto.A = Some;
		const FString Inteira = F.Apelido + TEXT(": ") + F.Texto;
		const float Alta = Paragrafo(Inteira, X, Y, L, 16.f, DoTexto, true);
		Cabem -= FMath::Max(1, FMath::RoundToInt32(Alta / (21.f * S)));
		if (Cabem < 0) break;
		Y -= Alta + 3.f * S;
		Paragrafo(Inteira, X, Y, L, 16.f, DoTexto);
		Escrever(F.Apelido + TEXT(":"), X, Y, 16.f, DoNome);      // por cima: o nome tem a cor do canal
		const float DoTamanho = (F.Apelido.Len() + 1) * 9.f * S;
		if (F.De != Z->MeuIdPublico())
			Botoes.Add({X, Y, DoTamanho, 20.f * S, [Z, De = F.De, Nome = F.Apelido]()
			{
				Z->FalaAberta = Z->FalaAberta == De ? FString() : De;
				Z->NomeDaFala = Nome;
			}});
	}
	if (Z->FalaAberta.IsEmpty()) return;
	const float CX = 496.f * S, CY = H - 470.f * S, CL = 300.f * S;
	Caixa(CX, CY, CL, 262.f * S);
	Escrever(Z->NomeDaFala, CX + 16.f * S, CY + 12.f * S, 19.f, Papel);
	const FString Id = Z->FalaAberta;
	Botao(TEXT("Não ouvir mais"), CX + 16.f * S, CY + 46.f * S, CL - 32.f * S, 34.f * S, true, [Z, Id]() { Z->NaoOuvir(Id, FString()); });
	Escrever(TEXT("Denunciar (a conversa vai junto):"), CX + 16.f * S, CY + 92.f * S, 14.f, Palido);
	static const TCHAR* Motivos[][2] = {{TEXT("Ofensa"), TEXT("ofensa")}, {TEXT("Assédio"), TEXT("assedio")}, {TEXT("Anúncio"), TEXT("anuncio")}, {TEXT("Dado pessoal"), TEXT("dado_pessoal")}};
	for (int32 i = 0; i < 4; ++i)
	{
		const FString Motivo = Motivos[i][1];
		Botao(Motivos[i][0], CX + (16.f + (i % 2) * 138.f) * S, CY + (116.f + (i / 2) * 42.f) * S, 130.f * S, 34.f * S, false, [Z, Id, Motivo]() { Z->NaoOuvir(Id, Motivo); });
	}
	Botao(TEXT("Deixar assim"), CX + 16.f * S, CY + 212.f * S, CL - 32.f * S, 34.f * S, false, [Z]() { Z->FalaAberta.Empty(); });
}

void ACardinalHud::Balao(const ACriatura* C)
{
	const float Idade = static_cast<float>(GetWorld()->GetTimeSeconds()) - C->FalaEm;
	const APawn* Meu = GetOwningPawn();
	if (C->Fala.IsEmpty() || Idade > FicaNoBalao || !Meu || FVector::Dist(Meu->GetActorLocation(), C->GetActorLocation()) > 3400.0) return;
	const FVector P = Project(C->Topo(), false);
	if (P.Z <= 0.0) return;
	const float Some = FMath::Clamp((FicaNoBalao - Idade) / 0.8f, 0.f, 1.f), L = FMath::Min(280.f, C->Fala.Len() * 8.6f + 12.f) * S;
	const float Alta = Paragrafo(C->Fala, 0.f, 0.f, L, 15.f, Papel, true), X = static_cast<float>(P.X) - L / 2.f, Y = static_cast<float>(P.Y) - 40.f * S - Alta;
	DrawRect(FLinearColor(0.02f, 0.02f, 0.03f, 0.72f * Some), X - 9.f * S, Y - 6.f * S, L + 18.f * S, Alta + 12.f * S);
	DrawRect(FLinearColor(1.f, 0.76f, 0.34f, 0.8f * Some), X - 9.f * S, Y + Alta + 6.f * S, L + 18.f * S, 1.5f * S);
	Paragrafo(C->Fala, X, Y, L, 15.f, FLinearColor(Papel.R, Papel.G, Papel.B, Some));
}
