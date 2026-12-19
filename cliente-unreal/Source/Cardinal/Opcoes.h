// Preferências de quem joga, guardadas em Saved/opcoes.ini.
#pragma once

#include "CoreMinimal.h"

struct FOpcoes
{
	float Volume = 0.8f;
	float Camera = 1.f;           // sensibilidade do mouse
	float Interface = 1.f;        // tamanho de textos e painéis
	bool bInverterY = false;
	bool bTremor = true;
	bool bDicas = true;
	bool bRealista = true;        // piloto: pessoas em proporção real, no esqueleto humano do Unreal
	bool bObserva = false;        // aceita entrar nas contagens sem nome; só vale se a pessoa ligar
	bool bCobrir = true;          // cobre palavrões na conversa; o que é ofensa nunca chega, ligado ou não
	bool bQuadros = false;        // mostra quantos quadros por segundo
	int32 Janelas = 0;            // janelas de missão: 0 no canto da tela, 1 no ar ao lado de você, 2 nenhuma
	int32 Aba = 0;                // a aba da caixa de conversa, na ordem de EAba
	bool bChatRecolhido = false;  // só as abas, sem a caixa
	FString Caminho;              // com quem se andou por último; vazio: pergunta
	int32 DicasVistas = 0;        // um bit por dica que já cumpriu o seu papel

	void Ler();
	void Guardar() const;
	static FOpcoes& Minhas();
};
