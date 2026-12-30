// A jornada: o servidor diz o passo de agora; aqui se guarda, se comemora e se dispensa.
#include "Zona.h"
#include "Alquimia.h"
#include "Criatura.h"
#include "Forja.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Opcoes.h"
#include "Engine/World.h"

using namespace Leitura;

bool ACardinalZona::TemMarcaDaJornada(FVector& Onde, float& Raio) const
{
	const FObj M = Sub(Jornada, TEXT("marca"));
	const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
	if (!M.IsValid() || !M->TryGetArrayField(TEXT("pos"), P) || !P || P->Num() < 2) return false;
	Onde = Mundo::DoServidor((*P)[0]->AsNumber(), (*P)[1]->AsNumber());
	Raio = static_cast<float>(Num(M, TEXT("raio"))) * 100.f;
	return true;
}

bool ACardinalZona::EmLuta() const
{
	if (GetWorld()->GetTimeSeconds() - FeridoEm < 4.0) return true;
	for (const auto& Par : Criaturas) if (Par.Value && Par.Value->bContraVoce && !Par.Value->Morta()) return true;
	return false;
}

bool ACardinalZona::TelaOcupada() const
{
	return Painel != EPainel::Nenhum || (Forja && Forja->Aberta()) || (Alquimia && Alquimia->Aberta());
}

bool ACardinalZona::NoPasso(const TCHAR* Qual) const
{
	return Txt(Jornada, TEXT("qual")) == Qual;
}

void ACardinalZona::AnunciarMissao()
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (const int32 Passo = Int(Jornada, TEXT("passo")); Jornada.IsValid() && Passo != PassoAnunciado)
	{
		PassoAnunciado = Passo;
		PassoMudouEm = T;
		bMissaoPorAnunciar = true;
	}
	if (Feito.bPorDizer) bMissaoPorAnunciar = true;
	// sem jornada (debaixo da terra, ou dispensada) o anúncio também espera; o fim dela é a exceção: ali já não há passo
	const bool bOcupada = (!Jornada.IsValid() && !Feito.bFim) || TelaOcupada() || bCaido || EmLuta();
	// cortado antes de dar para ler (um "Nível 3" por cima, uma janela, uma luta): guarda e conta de novo quando a tela ficar livre
	if (T > AnuncioEm && T < MissaoEm + 1.5f && (LetreiroEm > AnuncioEm || bOcupada))
	{
		bMissaoPorAnunciar = true;
		Feito.bPorDizer = Feito.bPorDizer || (bAnunciaFeito && (T < MissaoEm || bAnunciaFim));
		AnuncioEm = MissaoEm = -100.f;
	}
	if (!bMissaoPorAnunciar || bOcupada || T - PassoMudouEm < 0.6f || T - LetreiroEm < 4.5f) return;
	bMissaoPorAnunciar = false;
	bAnunciaFeito = Feito.bPorDizer;
	bAnunciaFim = !Jornada.IsValid();
	Feito.bPorDizer = false;
	MissaoNome = bAnunciaFim ? FString(TEXT("Você já sabe andar sozinho")) : Txt(Jornada, TEXT("titulo"));
	MissaoFazer = !bAnunciaFim ? Txt(Jornada, TEXT("fazer")) : Feito.Moedas > 0 ? FString::Printf(TEXT("A Guilda deixou %d moedas em seu nome"), Feito.Moedas) : FString(TEXT("Daqui em diante, o rumo é seu"));
	AnuncioEm = T;
	// o tempo de ler o que o mundo diz, e não um tempo igual para todos os textos
	MissaoEm = bAnunciaFeito ? T + FMath::Clamp(2.f + Feito.Dito.Len() * 0.04f, 4.f, 8.f) : T;
}

bool ACardinalZona::RespostaVemAi() const
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	return !Feito.bPorDizer && ((NoPasso(TEXT("mestra")) && T - GuildaEm < 1.5f) || (PassoMudouEm > GuildaEm && T - PassoMudouEm < 0.8f));
}

void ACardinalZona::ContinuarNaMestra()
{
	if (Feito.bPorDizer)
	{
		// ela já disse o que acabou e o que vem: o meio da tela não repete, e o painel brilha para o olho achar a missão
		Feito.bPorDizer = bNosContratos = false;
		bMissaoPorAnunciar = false;
		PassoMudouEm = -100.f;
		if (Jornada.IsValid()) PassoAnunciado = Int(Jornada, TEXT("passo"));
		AnuncioEm = MissaoEm = static_cast<float>(GetWorld()->GetTimeSeconds()) - MissaoFica;
		if (NoPasso(TEXT("venda"))) SomDaTela(TEXT("alvo"), 1.1f);          // a próxima é com ela mesma: a conversa segue
		else Fechar();
		return;
	}
	if (!bNosContratos)
	{
		Fechar();
		return;
	}
	bNosContratos = false;
	AvisoDaGuilda.Empty();
	SomDaTela(TEXT("pagina"), 0.9f);
}

bool ACardinalZona::EventoDaJornada(const FString& Tipo, const FObj& E)
{
	if (Tipo != TEXT("jornada")) return false;
	const FString Tarefa = Txt(E, TEXT("tarefa"));
	Feito.Tarefa = Tarefa.IsEmpty() ? FString(TEXT("Mais um passo")) : Tarefa;
	Feito.Dito = Txt(E, TEXT("texto"));
	Feito.Moedas = Int(E, TEXT("moedas"));
	Feito.bFim = Sim(E, TEXT("fim"));
	Feito.bPorDizer = true;
	Registrar(TEXT("Missão cumprida: ") + Feito.Tarefa + TEXT(". ") + Feito.Dito, FLinearColor(0.55f, 0.92f, 0.60f));
	if (FOpcoes::Minhas().Janelas == 2) Falar(Feito.Dito);
	SomDaTela(TEXT("pagina"), Feito.bFim ? 0.8f : 1.1f);
	if (Feito.bFim) BuscarPerfil();
	return true;
}

void ACardinalZona::SeguirJornada(bool bSeguir)
{
	PedirComChave(TEXT("/api/jornada"), bSeguir ? TEXT(",\"seguir\":true") : TEXT(",\"seguir\":false"),
		[this, bSeguir](const FObj& R)
		{
			const FLinearColor Areia(0.85f, 0.76f, 0.58f);
			if (!bSeguir) Registrar(TEXT("Você segue por conta própria. No mapa (M) dá para chamar a jornada de volta."), Areia);
			else if (Sim(R, TEXT("acabou"))) Registrar(TEXT("A jornada já terminou. Daqui em diante, o rumo é seu."), Areia);
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}
