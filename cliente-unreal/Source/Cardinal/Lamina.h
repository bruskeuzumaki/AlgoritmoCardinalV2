// A aparência de uma lâmina. O servidor diz o que ela é; daqui sai sempre a mesma forma, cor e brilho, para todos que olham.
#pragma once

#include "CoreMinimal.h"

struct FLamina
{
	FString Receita, Encanto, Complemento;
	TArray<FString> Palavras;
	int32 Nota = 0, Raridade = 0;
	int32 Forma = 0, Guarda = 0, Punho = 0;
	float Desenho = 6.f, Aspereza = 0.4f, Forca = 0.f;
	FLinearColor Aco = FLinearColor::White, Veio = FLinearColor::Black, Metal = FLinearColor::White, Brilho = FLinearColor::White;

	/** "receita|material|nota|raridade|nascença|encanto|PALAVRA,PALAVRA", e "|complemento" se há algo preso (cardinal/obras.py, vista). */
	static bool Ler(const FString& Vista, FLamina& Saida);
	static FString NomeDaForma(int32 Qual);
	static int32 QualRaridade(const FString& Nome);
	/** A cor de cada qualidade, a mesma em todo lugar: branco, verde, azul, roxo e laranja brilhante (o autor, 01/01/2027). */
	static FLinearColor CorDaRaridade(int32 Qual);
	static FLinearColor CorDaRaridade(const FString& Nome) { return CorDaRaridade(QualRaridade(Nome)); }
	/** Como se diz a quem joga. O servidor chama a primeira de "normal"; na tela ela é Comum. */
	static FString NomeDaRaridade(const FString& Nome);
};
