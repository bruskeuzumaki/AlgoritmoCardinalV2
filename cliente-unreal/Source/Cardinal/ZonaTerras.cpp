// As fornalhas das estradas: acender com a própria mão e viajar de uma acesa a outra. E o aceite das contagens.
#include "Zona.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Opcoes.h"
#include "Terras.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor Fogo(1.f, 0.62f, 0.22f);
}

void ACardinalZona::Consentir()
{
	const int32 Quer = FOpcoes::Minhas().bObserva ? 1 : 0;
	if (Chave.IsEmpty() || Quer == ConsentiuComo) return;
	PedirComChave(TEXT("/api/observatorio"), Quer ? TEXT(",\"aceita\":true") : TEXT(",\"aceita\":false"),
		[this, Quer](const FObj&) { ConsentiuComo = Quer; },
		[this](const FString&) { ConsentiuComo = -1; });        // tenta de novo na próxima entrada ou mudança
}

const FForno* ACardinalZona::Fornalha() const
{
	return Terras && Eu && Mundo::Desvio == 0.0 ? Terras->AoAlcance(Eu->GetActorLocation()) : nullptr;
}

void ACardinalZona::NaFornalha()
{
	const FForno* F = Fornalha();
	if (!F) return;
	if (F->bAcesa)
	{
		Painel = EPainel::Fornalha;
		SomDaTela(TEXT("pagina"));
		return;
	}
	PedirComChave(TEXT("/api/fornalha/acender"), TEXT(",\"zona_viva\":\"") + ZonaViva + TEXT("\""),
		[this](const FObj& R)
		{
			if (Terras) Terras->Receber(Lista(R, TEXT("fornalhas")));
			if (!Sim(R, TEXT("nova"))) return;
			Falar(Txt(R, TEXT("texto")));
			Letreiro = Txt(R, TEXT("nome"));
			LetreiroMenor = TEXT("acesa por você");
			LetreiroEm = static_cast<float>(GetWorld()->GetTimeSeconds());
			SomDaTela(TEXT("batida"), 1.4f);
			Registrar(Letreiro + TEXT(" está acesa. Dá para voltar a ela de qualquer outra."), Fogo);
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::Viajar(const FString& Para)
{
	if (bViajando) return;
	bViajando = true;
	PedirComChave(TEXT("/api/fornalha/viajar"), TEXT(",\"zona_viva\":\"") + ZonaViva + TEXT("\",\"para\":\"") + Para + TEXT("\""),
		[this](const FObj& R)
		{
			// quem muda você de lugar é o próximo retrato do servidor
			bViajando = false;
			Painel = EPainel::Nenhum;
			Letreiro = Txt(R, TEXT("nome"));
			LetreiroMenor = TEXT("o fogo lembrou de você");
			LetreiroEm = static_cast<float>(GetWorld()->GetTimeSeconds());
			SomDaTela(TEXT("gongo"), 1.5f);
		},
		[this](const FString& Motivo)
		{
			bViajando = false;
			MostrarErro(Motivo);
		});
}
