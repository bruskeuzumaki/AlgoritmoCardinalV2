// Leitura das respostas do servidor: campo que não veio vale zero, vazio ou falso, e nunca derruba o jogo.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

namespace Leitura
{
	using FObj = TSharedPtr<FJsonObject>;

	inline double Num(const FObj& O, const TCHAR* Campo)
	{
		double V = 0.0;
		if (O.IsValid()) O->TryGetNumberField(Campo, V);
		return V;
	}

	inline int32 Int(const FObj& O, const TCHAR* Campo) { return FMath::RoundToInt32(Num(O, Campo)); }

	inline FString Txt(const FObj& O, const TCHAR* Campo)
	{
		FString V;
		if (O.IsValid()) O->TryGetStringField(Campo, V);
		return V;
	}

	/** Vida e dano da luta como a pessoa os lê: vezes dez (previsao.NA_TELA, no servidor). Só para escrever: nenhuma conta usa isto. */
	inline int32 NaTela(double Quanto) { return FMath::RoundToInt32(Quanto * 10.0); }

	inline bool Sim(const FObj& O, const TCHAR* Campo)
	{
		bool V = false;
		if (O.IsValid()) O->TryGetBoolField(Campo, V);
		return V;
	}

	inline FObj Sub(const FObj& O, const TCHAR* Campo)
	{
		const FObj* V = nullptr;
		return O.IsValid() && O->TryGetObjectField(Campo, V) && V ? *V : FObj();
	}

	inline TArray<FObj> Lista(const FObj& O, const TCHAR* Campo)
	{
		TArray<FObj> Saida;
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (O.IsValid() && O->TryGetArrayField(Campo, V) && V)
			for (const TSharedPtr<FJsonValue>& Item : *V)
			{
				const FObj* Objeto = nullptr;
				if (Item.IsValid() && Item->TryGetObject(Objeto) && Objeto) Saida.Add(*Objeto);
			}
		return Saida;
	}

	/** Um texto pronto para entrar num JSON. */
	inline FString Aspas(const FString& T)
	{
		return TEXT("\"") + T.Replace(TEXT("\\"), TEXT("\\\\")).Replace(TEXT("\""), TEXT("\\\"")) + TEXT("\"");
	}
}
