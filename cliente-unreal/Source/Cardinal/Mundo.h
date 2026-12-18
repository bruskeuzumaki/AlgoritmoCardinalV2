// Conversa entre o mapa do servidor (metros; x = leste, z = norte) e o do Unreal (centímetros; X = leste, Y = sul).
#pragma once

#include "CoreMinimal.h"

class UStaticMeshComponent;
class UWorld;

namespace Mundo
{
	/** A vila (0, 0) do servidor fica 40 m ao sul do centro do terreno. */
	constexpr double Recuo = 40.0;

	/** Metros para o leste em que fica a zona atual: 0 no campo; a masmorra tem o próprio canto do mapa. */
	inline double Desvio = 0.0;

	inline FVector DoServidor(double X, double Z) { return FVector((X + Desvio) * 100.0, (Recuo - Z) * 100.0, 0.0); }
	inline FVector2D ParaServidor(const FVector& P) { return FVector2D(P.X / 100.0 - Desvio, Recuo - P.Y / 100.0); }

	/** O mesmo ponto, na altura do terreno (ignora árvores, pedras e casas). */
	FVector NoChao(UWorld* W, const FVector& P);
	/** O piso sob o ponto para quem está na altura dada: terreno, degrau da ruína ou pedra baixa. */
	FVector NoPiso(UWorld* W, const FVector& P, double AlturaDeQuem);
	/** Faz terreno, pedras, troncos e construções segurarem quem anda. */
	void PrepararColisao(UWorld* W);
	/** Uma peça criada pelo jogo em que também se pisa: o chão de outras terras, ou um degrau. */
	void Acrescentar(UStaticMeshComponent* C, bool bChao);
	/** Uma ponte: entre as muretas, o piso é sempre o tabuleiro. */
	void AcrescentarPonte(UStaticMeshComponent* C);
	/** Uma árvore de pé: por dentro o tronco é oco, e quem parar ali não sai sozinho. */
	void AcrescentarTronco(const FVector& Pe, double Tamanho);
	/** O mesmo ponto ou, se ele cai dentro de um tronco, o lugar mais perto do lado de fora. */
	FVector ForaDoTronco(const FVector& P);
	/** O mesmo para uma peça criada pelo jogo. */
	void Solidificar(UStaticMeshComponent* C);
}
