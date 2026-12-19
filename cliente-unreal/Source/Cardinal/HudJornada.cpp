// O passo da jornada, ao lado da tela: o que fazer agora, e a que distância.
#include "CardinalHud.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor Papel(0.93f, 0.88f, 0.76f), Chama(1.f, 0.72f, 0.28f), Palido(0.62f, 0.56f, 0.46f);
}

float ACardinalHud::PassoDaJornada(ACardinalZona* Z, float W, float Y)
{
	if (!Z->Jornada.IsValid()) return Y;
	const float X = W - 300.f * S, L = 280.f * S, Comeco = Y;
	// folhas e nomes de bicho passavam por trás do texto: o fundo tem a altura que ele ocupou no quadro anterior
	if (AltoDaJornada > 0.f) DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.62f), X - 14.f * S, Y - 10.f * S, L + 24.f * S, AltoDaJornada + 8.f * S);
	// um ponto aceso para cada passo já dado: dá para ver que a jornada é curta
	const int32 Passo = Int(Z->Jornada, TEXT("passo")), Total = FMath::Min(Int(Z->Jornada, TEXT("total")), 20);
	for (int32 i = 0; i < Total; ++i) DrawRect(i < Passo - 1 ? Chama : i == Passo - 1 ? Papel : FLinearColor(1.f, 1.f, 1.f, 0.16f), X + i * 16.f * S, Y, 11.f * S, 4.f * S);
	Y += 13.f * S;
	Escrever(Txt(Z->Jornada, TEXT("titulo")), X, Y, 19.f, Chama);
	Y += 28.f * S;
	Y += Paragrafo(Txt(Z->Jornada, TEXT("texto")), X, Y, L, 14.f, Papel) + 4.f * S;
	FVector Onde;
	float Raio = 0.f;
	if (const AJogador* Eu = Z->Voce(); Eu && Z->TemMarcaDaJornada(Onde, Raio))
	{
		const FVector Falta = Onde - Eu->GetActorLocation();
		const double Metros = FMath::Max(0.0, Falta.Size2D() - Raio) / 100.0;
		// o norte do mundo é o -Y daqui
		static const TCHAR* Lados[] = {TEXT("a leste"), TEXT("a nordeste"), TEXT("ao norte"), TEXT("a noroeste"), TEXT("a oeste"), TEXT("a sudoeste"), TEXT("ao sul"), TEXT("a sudeste")};
		const int32 Lado = (FMath::RoundToInt32(FMath::Atan2(-Falta.Y, Falta.X) / (PI / 4.0)) + 8) % 8;
		Escrever(Metros < 6.0 ? FString(Raio > 0.f ? TEXT("É aqui") : TEXT("Bem perto")) : FString::Printf(TEXT("%d m, %s"), FMath::RoundToInt32(Metros), Lados[Lado]), X, Y, 14.f, Palido);
		Y += 22.f * S;
	}
	AltoDaJornada = Y - Comeco;
	return Y + 14.f * S;
}
