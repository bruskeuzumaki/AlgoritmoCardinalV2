// Uma coisa do mundo que se usa com E, como a tela precisa dela para traçar o contorno.
#pragma once

#include "CoreMinimal.h"

struct FSinal
{
	/** Vazio, se a cena já escreve o nome dela (a Mestra, Ória, os letreiros). */
	FString Nome;
	FVector Onde = FVector::ZeroVector;
	/** Pontos em volta dela; o contorno é o laço que os fecha na tela. */
	TArray<FVector> Pontos;
	/** É nela que o E vai agir agora. */
	bool bNaMao = false;
	/** Uma missão manda achar isto: o nome se vê de longe. */
	bool bMissao = false;
	/** Serve no meio de uma luta: o gongo, as correntes. O resto se cala enquanto alguém bate em você. */
	bool bDeLuta = false;

	/** Um volume arredondado, para o que não tem uma peça só na cena. Medidas em cm, do meio para fora. */
	static TArray<FVector> Volume(const FVector& Meio, const FVector& Meia)
	{
		TArray<FVector> Volta;
		for (int32 X = -1; X <= 1; ++X)
			for (int32 Y = -1; Y <= 1; ++Y)
				for (int32 Z = -1; Z <= 1; ++Z)
				{
					FVector Lado(X, Y, Z);
					if (!Lado.Normalize()) continue;
					Volta.Add(Meio + Lado * Meia);
				}
		return Volta;
	}
};
