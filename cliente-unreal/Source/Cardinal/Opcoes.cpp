#include "Opcoes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	FString ArquivoDeOpcoes() { return FPaths::ProjectSavedDir() / TEXT("opcoes.ini"); }
}

FOpcoes& FOpcoes::Minhas()
{
	static FOpcoes Uma;
	return Uma;
}

void FOpcoes::Ler()
{
	FString Tudo;
	if (!FFileHelper::LoadFileToString(Tudo, *ArquivoDeOpcoes())) return;
	TArray<FString> Linhas;
	Tudo.ParseIntoArrayLines(Linhas);
	for (const FString& L : Linhas)
	{
		FString Nome, Valor;
		if (!L.Split(TEXT("="), &Nome, &Valor)) continue;
		const float V = FCString::Atof(*Valor);
		if (Nome == TEXT("Volume")) Volume = FMath::Clamp(V, 0.f, 1.f);
		else if (Nome == TEXT("Camera")) Camera = FMath::Clamp(V, 0.3f, 2.5f);
		else if (Nome == TEXT("Interface")) Interface = FMath::Clamp(V, 0.8f, 1.3f);
		else if (Nome == TEXT("InverterY")) bInverterY = V > 0.5f;
		else if (Nome == TEXT("Tremor")) bTremor = V > 0.5f;
		else if (Nome == TEXT("Realista")) bRealista = V > 0.5f;
		else if (Nome == TEXT("Observa")) bObserva = V > 0.5f;
		else if (Nome == TEXT("Cobrir")) bCobrir = V > 0.5f;
		else if (Nome == TEXT("Quadros")) bQuadros = V > 0.5f;
		else if (Nome == TEXT("Dicas")) bDicas = V > 0.5f;
		else if (Nome == TEXT("Janelas")) Janelas = FMath::Clamp(FCString::Atoi(*Valor), 0, 2);
		else if (Nome == TEXT("Aba")) Aba = FMath::Clamp(FCString::Atoi(*Valor), 0, 4);
		else if (Nome == TEXT("ChatRecolhido")) bChatRecolhido = V > 0.5f;
		else if (Nome == TEXT("Caminho")) Caminho = Valor.TrimStartAndEnd();
		else if (Nome == TEXT("DicasVistas")) DicasVistas = FCString::Atoi(*Valor);
	}
}

void FOpcoes::Guardar() const
{
	const FString Tudo = FString::Printf(TEXT("Volume=%.2f\nCamera=%.2f\nInterface=%.2f\nInverterY=%d\nTremor=%d\nDicas=%d\nRealista=%d\nQuadros=%d\nObserva=%d\nJanelas=%d\nDicasVistas=%d\nCobrir=%d\nAba=%d\nChatRecolhido=%d\nCaminho=%s\n"),
		Volume, Camera, Interface, bInverterY ? 1 : 0, bTremor ? 1 : 0, bDicas ? 1 : 0, bRealista ? 1 : 0, bQuadros ? 1 : 0, bObserva ? 1 : 0, Janelas, DicasVistas, bCobrir ? 1 : 0, Aba, bChatRecolhido ? 1 : 0, *Caminho);
	FFileHelper::SaveStringToFile(Tudo, *ArquivoDeOpcoes());
}
