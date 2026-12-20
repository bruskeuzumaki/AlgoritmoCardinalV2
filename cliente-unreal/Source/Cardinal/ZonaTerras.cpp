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

bool ACardinalZona::EventoDaCaravana(const FObj& E)
{
	const FString Momento = Txt(E, TEXT("momento"));
	if (Momento == TEXT("pagamento"))
	{
		Registrar(FString::Printf(TEXT("Os carregadores dividem com você: %d moedas."), Int(E, TEXT("moedas"))), Fogo);
		SomDaTela(TEXT("pagina"), 1.3f);
		BuscarPerfil();
		return true;
	}
	Falar(Txt(E, TEXT("texto")));
	if (Momento == TEXT("ataque")) SomDaTela(TEXT("aviso"), 0.7f);
	else if (Momento == TEXT("perdeu")) SomDaTela(TEXT("erro"), 0.6f);
	else if (Momento == TEXT("chegou")) SomDaTela(TEXT("abate"), 0.9f);
	return true;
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

const FVeio* ACardinalZona::Veio() const
{
	return Terras && Eu && Mundo::Desvio == 0.0 ? Terras->VeioAoAlcance(Eu->GetActorLocation()) : nullptr;
}

void ACardinalZona::NoVeio()
{
	if (!Veio()) return;
	PedirComChave(TEXT("/api/veio/extrair"), TEXT(",\"zona_viva\":\"") + ZonaViva + TEXT("\""),
		[this](const FObj& R)
		{
			if (Terras) Terras->ReceberVeios(Lista(R, TEXT("veios")));
			int32 Saiu = 0;
			for (const FObj& P : Lista(R, TEXT("pedacos"))) { (void)P; ++Saiu; }
			AtualizarPerfil(Sub(R, TEXT("jogador")), FString());
			static TSet<FString> JaFalou;                                                // o texto do veio vem uma vez por sessão; depois só o registro
			if (Saiu > 0 && !JaFalou.Contains(Txt(R, TEXT("id")))) { JaFalou.Add(Txt(R, TEXT("id"))); Falar(Txt(R, TEXT("texto"))); }
			SomDaTela(TEXT("picareta"), Saiu > 0 ? 1.0f : 0.8f);                       // a ponta na pedra; sem pedaço, mais abafada
			if (Saiu > 0) SomDaTela(TEXT("pedaco"), 1.0f);
			Registrar(FString::Printf(TEXT("%s: %d de ferro bruto. O veio está %s."), *Txt(R, TEXT("nome")), Saiu, *Txt(R, TEXT("nivel"))), Fogo);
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
