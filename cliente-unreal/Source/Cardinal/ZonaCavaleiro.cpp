// O encontro com o Cavaleiro da Dívida, a espada guardada e a palavra dada entre jogadores. O servidor decide tudo.
#include "Zona.h"
#include "Cavaleiro.h"
#include "Efeitos.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

using namespace Leitura;

namespace
{
	const FLinearColor Prata(0.72f, 0.76f, 0.85f), Brasa(1.f, 0.72f, 0.3f), Frio(0.45f, 0.65f, 0.95f);
	constexpr float TempoDeErguer = 2.5f;              // só para a barra: quem mede é o servidor
}

void ACardinalZona::Falar(const FString& Texto)
{
	if (Texto.IsEmpty()) return;
	Fala = Texto;
	FalaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
}

float ACardinalZona::Erguida() const
{
	return ErgueuEm < 0.f ? -1.f : FMath::Clamp((static_cast<float>(GetWorld()->GetTimeSeconds()) - ErgueuEm) / TempoDeErguer, 0.f, 1.f);
}

void ACardinalZona::GuardarOuSacar()
{
	if (bCaido) return;
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"arma\",\"t\":%.3f,\"guardada\":%s}"), Agora(), bEmbainhada ? TEXT("false") : TEXT("true")));
	SomDaTela(TEXT("lixa"), bEmbainhada ? 1.35f : 0.9f);
}

bool ACardinalZona::TeclasDoCavaleiro(const APlayerController* C)
{
	if (!Devedor || bCaido) return false;
	if (ErgueuEm >= 0.f)
	{
		if (!C->IsInputKeyDown(EKeys::E))
		{
			Tocar(TEXT("golpear"));
			ErgueuEm = -1.f;
		}
		return true;
	}
	if (Devedor->Pode.IsEmpty() || Painel != EPainel::Nenhum || !C->WasInputKeyJustPressed(EKeys::E)) return false;
	if (Devedor->Pode == TEXT("golpear"))
	{
		Tocar(TEXT("erguer"));
		ErgueuEm = static_cast<float>(GetWorld()->GetTimeSeconds());
		SomDaTela(TEXT("lixa"), 1.35f);
	}
	else Tocar(Devedor->Pode);
	return true;
}

bool ACardinalZona::EventoDoCavaleiro(const FString& Tipo, const FObj& E)
{
	const FString Momento = Txt(E, TEXT("momento"));
	if (Tipo == TEXT("palavra"))
	{
		const FString Com = Txt(E, TEXT("com"));
		if (Momento == TEXT("recebida")) Registrar(Com + TEXT(" ofereceu a palavra a você. Abra o grupo (G) para responder."), Brasa, EAba::Grupo);
		else Registrar(Com + TEXT(": ") + Txt(E, TEXT("texto")), Momento == TEXT("quebrada") ? Frio : Brasa, EAba::Grupo);
		SomDaTela(Momento == TEXT("quebrada") ? TEXT("erro") : TEXT("bigorna"), Momento == TEXT("quebrada") ? 0.5f : 1.2f);
		NoGrupo(FString(), FString());
		return true;
	}
	if (Tipo != TEXT("cavaleiro")) return false;
	const FString Texto = Txt(E, TEXT("texto"));
	if (Momento == TEXT("paz") || Momento == TEXT("venceu"))
	{
		// um fim merece a página inteira
		Achado = E;
		Painel = EPainel::Vestigio;
		SomDaTela(TEXT("gongo"), Momento == TEXT("paz") ? 0.6f : 0.85f);
		if (Momento == TEXT("paz")) Bater(3);
		if (Eu) Eu->Tremer(12.f);
		BuscarPerfil();
		return true;
	}
	Falar(Texto);
	if (Momento == TEXT("golpe"))
	{
		const float Forca = static_cast<float>(Num(E, TEXT("forca")));
		if (Efeitos && Eu)
		{
			Efeitos->Som(TEXT("forte"), Eu->GetActorLocation(), 1.1f - 0.4f * Forca);
			Efeitos->Som(TEXT("corte"), Eu->GetActorLocation());
		}
		if (Eu) Eu->Tremer(4.f + 14.f * Forca);
	}
	else if (Momento == TEXT("dia")) SomDaTela(TEXT("gongo"), 1.5f);
	else if (Momento == TEXT("fugiu") || Momento == TEXT("duelo") || Momento == TEXT("ergueu")) SomDaTela(TEXT("aviso"), 0.6f);
	else if (Momento == TEXT("caiu")) SomDaTela(TEXT("gongo"), 0.8f);
	else if (Momento == TEXT("oferta")) SomDaTela(TEXT("batida"), 0.8f);
	else if (Momento == TEXT("joelhos")) SomDaTela(TEXT("lixa"), 0.6f);
	return true;
}
