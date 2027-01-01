// O Risca-Chão visto por quem joga: o aviso do lugar, o fogo que corre, a marca e a queda dele.
#include "Zona.h"
#include "Criatura.h"
#include "Efeitos.h"
#include "Jogador.h"
#include "Leitura.h"
#include "RiscaChao.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor RiscaOsso(0.93f, 0.88f, 0.76f);
	const FLinearColor RiscaRubro(1.f, 0.36f, 0.22f);
	const FLinearColor RiscaOuro(1.f, 0.78f, 0.30f);
}

void ACardinalZona::ReceberUnico(const FObj& R)
{
	if (!DoRisca) return;
	const FString Antes = DoRisca->Fase;
	DoRisca->Receber(Sub(R, TEXT("unico")));
	const ACriatura* Ele = Criatura(TEXT("risca"));
	if (Efeitos && DoRisca->Fase == TEXT("corre") && Antes == TEXT("risca") && Ele) Efeitos->Som(TEXT("desaba"), Ele->GetActorLocation(), 1.25f);
	FVector Ponta;
	if (Efeitos && DoRisca->PontaDoFogo(Ponta)) Efeitos->Faiscas(Ponta, ETipoDeFaisca::Fogo, DoRisca->Fase == TEXT("corre") ? 16 : 9, 0.9f);
	for (const FVestigio& V : Vestigios) if (V.Id == TEXT("risco")) DoRisca->PorAPedra(FVector(V.Onde.X, V.Onde.Y, 0.0));
}

bool ACardinalZona::EventoDoUnico(const FString& Tipo, const FObj& E)
{
	const ACriatura* Ele = Criatura(TEXT("risca"));
	if (Tipo == TEXT("risco"))
	{
		if (Efeitos && Ele)
		{
			Efeitos->Som(TEXT("chiado"), Ele->GetActorLocation(), 0.55f);
			Efeitos->Som(TEXT("zunido_grave"), Ele->GetActorLocation(), 0.6f);
		}
		if (Txt(E, TEXT("jogador")) == MeuId)
		{
			SomDaTela(TEXT("aviso"), 0.7f);
			if (Eu) Eu->Tremer(6.f);
		}
		return true;
	}
	if (Tipo == TEXT("cravou"))
	{
		if (Ele) Flutuar(TEXT("Cravou!"), Ele->Topo(), RiscaOuro, 30.f);
		if (Efeitos && Ele)
		{
			Efeitos->Som(TEXT("bigorna"), Ele->GetActorLocation(), 0.7f);
			Efeitos->Faiscas(Ele->GetActorLocation() + FVector(0.0, 0.0, 30.0), ETipoDeFaisca::Ouro, 40, 1.3f);
		}
		return true;
	}
	if (Tipo == TEXT("lasca"))
	{
		if (Eu) Flutuar(TEXT("Lasca!"), Eu->GetActorLocation() + FVector(0.0, 0.0, 130.0), RiscaOuro, 24.f);
		return true;
	}
	if (Tipo != TEXT("unico")) return false;
	const FString Momento = Txt(E, TEXT("momento")), Texto = Txt(E, TEXT("texto"));
	if (Momento == TEXT("cravou")) return true;                          // a tela já diz, enquanto ele está preso
	if (Momento == TEXT("marca") || Momento == TEXT("venceu"))
	{
		Achado = E;
		Painel = EPainel::Vestigio;
		SomDaTela(Momento == TEXT("marca") ? TEXT("batida") : TEXT("pagina"));
		Registrar(Texto, RiscaOsso);
		Registrar(Momento == TEXT("marca") ? TEXT("Você ficou com a Marca do Risco. Ela está na janela Você (C).") : TEXT("Você guardou na mochila: ") + Txt(E, TEXT("nome")) + TEXT("."), RiscaOuro);
		if (const FString FaltaSaber = Txt(E, TEXT("falta")); !FaltaSaber.IsEmpty()) Registrar(TEXT("Falta saber: ") + FaltaSaber, FLinearColor(0.45f, 0.78f, 1.f));
		if (Momento == TEXT("venceu")) Alvo.Empty();
		BuscarPerfil();
		return true;
	}
	if (Momento == TEXT("presente"))
	{
		FalaGuardada = Texto;                                            // a página do fim da masmorra vem primeiro
		Registrar(Texto, RiscaOsso);
		Registrar(TEXT("Você guardou na mochila: ") + Txt(E, TEXT("nome")) + TEXT(". ") + Txt(E, TEXT("faz")), RiscaOuro);
		BuscarPerfil();
		return true;
	}
	if (Momento == TEXT("perigo"))
	{
		SomDaTela(TEXT("aviso"), 0.5f);                                  // a frase fica na tela enquanto a pessoa está perto
		Registrar(Texto, RiscaRubro);
		return true;
	}
	if (Momento == TEXT("licao")) Falar(Texto);
	else FalaGuardada = Texto;
	Registrar(Texto, Momento == TEXT("licao") ? RiscaRubro : RiscaOsso);
	return true;
}
