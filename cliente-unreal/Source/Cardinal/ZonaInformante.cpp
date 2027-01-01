// Ória, no Pouso: ouvir, comprar uma notícia ou contar o que se viu. O servidor sabe; aqui se pergunta.
#include "Zona.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Terras.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	constexpr double Ouvido = 400.0;        // cm (o servidor aceita 4,2 m)
}

bool ACardinalZona::PertoDaInformante() const
{
	return Eu && Terras && Terras->TemOuvinte() && Mundo::Desvio == 0.0 && FVector::Dist2D(Eu->GetActorLocation(), Terras->Ouvinte()) < Ouvido;
}

void ACardinalZona::NaInformante(const FString& Acao, const FString& Sobre)
{
	if (bPerguntando) return;
	bPerguntando = true;
	PedirComChave(TEXT("/api/informante"), TEXT(",\"zona_viva\":") + Aspas(ZonaViva) + TEXT(",\"acao\":") + Aspas(Acao) + TEXT(",\"sobre\":") + Aspas(Sobre),
		[this, Acao](const FObj& R)
		{
			bPerguntando = false;
			const bool bAbriu = Painel != EPainel::Informante;
			Conversa = R;
			Painel = EPainel::Informante;
			if (bAbriu)
			{
				bQuerOferta = false;
				DitoDaRecusa.Empty();
				AvisoDaGuilda.Empty();
				GuildaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
			}
			if (Terras) Terras->OuvinteFala();
			if (bAbriu) SomDaTela(TEXT("pagina"), 0.7f);
			else SomDaTela(Acao == TEXT("contar") ? TEXT("abate") : TEXT("alvo"), Acao == TEXT("contar") ? 1.25f : 0.9f);
			if (Acao == TEXT("comprar")) Registrar(TEXT("Marcado no mapa (M): o que Ória contou."), FLinearColor(0.78f, 0.66f, 1.f));
			if (Acao == TEXT("ouvir") || Acao == TEXT("risca")) return;
			BuscarMapa();
			BuscarPerfil();
		},
		[this](const FString& Motivo)
		{
			bPerguntando = false;
			MostrarErro(Motivo);
			SomDaTela(TEXT("erro"));
		});
}
