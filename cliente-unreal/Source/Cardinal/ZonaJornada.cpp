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

FString ACardinalZona::NomeDoPasso() const
{
	const FString Qual = Txt(Jornada, TEXT("qual"));
	return Qual.IsEmpty() ? FString::FromInt(Int(Jornada, TEXT("passo"))) : Qual == TEXT("oferta") ? Qual + Txt(Sub(Jornada, TEXT("oferta")), TEXT("parte")) : Qual;
}

bool ACardinalZona::TemJornada() const
{
	return Jornada.IsValid() && !Sim(Jornada, TEXT("quieta"));
}

FObj ACardinalZona::OfertaDe(const TCHAR* Quem, bool& bRecusada) const
{
	const FObj Uma = Sub(Jornada, TEXT("oferta"));
	bRecusada = Sim(Jornada, TEXT("quieta"));
	return Uma.IsValid() && Txt(Uma, TEXT("quem")) == Quem ? Uma : FObj();
}

void ACardinalZona::ResponderOferta(bool bAceitar)
{
	const FObj Uma = Sub(Jornada, TEXT("oferta"));
	if (!Uma.IsValid() || bRespondendo) return;
	bRespondendo = true;                                         // clique duplo pediria duas vezes, e a segunda seria recusada
	PedirComChave(TEXT("/api/jornada/oferta"), TEXT(",\"parte\":") + Aspas(Txt(Uma, TEXT("parte"))) + (bAceitar ? TEXT(",\"aceitar\":true") : TEXT(",\"aceitar\":false")),
		[this, bAceitar, Dito = Txt(Uma, TEXT("recusou"))](const FObj&)
		{
			bRespondendo = bQuerOferta = false;
			SomDaTela(TEXT("pagina"), bAceitar ? 1.2f : 0.8f);
			if (bAceitar) Fechar();                              // a missão nova se anuncia no meio da tela
			else DitoDaRecusa = Dito;
		},
		[this](const FString& Motivo)
		{
			bRespondendo = false;
			MostrarErro(Motivo);
		});
}

void ACardinalZona::AnunciarMissao()
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (const FString Passo = NomeDoPasso(); Jornada.IsValid() && Passo != PassoAnunciado)
	{
		PassoAnunciado = Passo;
		PassoMudouEm = T;
		bMissaoPorAnunciar = TemJornada();                      // oferta já recusada não chama ninguém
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
	if (!bMissaoPorAnunciar || bOcupada || T - PassoMudouEm < 0.6f || T - LetreiroEm < LetreiroFica()) return;
	bMissaoPorAnunciar = false;
	bAnunciaFeito = Feito.bPorDizer;
	bAnunciaFim = bAnunciaFeito && Feito.bFim;
	bAnunciaNova = bAnunciaFim || TemJornada();
	Feito.bPorDizer = false;
	MissaoNome = bAnunciaFim ? Feito.Letreiro : Txt(Jornada, TEXT("titulo"));
	MissaoFazer = bAnunciaFim ? Feito.LetreiroMenor : Txt(Jornada, TEXT("fazer"));
	AnuncioEm = T;
	// o tempo de ler o que o mundo diz, e não um tempo igual para todos os textos
	MissaoEm = bAnunciaFeito ? T + FMath::Clamp(2.f + (Feito.Dito.Len() + Feito.Sabe.Len() + Feito.Falta.Len()) * 0.04f, 4.f, 12.f) : T;
}

bool ACardinalZona::RespostaVemAi() const
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	return !Feito.bPorDizer && (((Painel == EPainel::Informante ? NoPasso(TEXT("oria")) : NoPasso(TEXT("mestra")) || NoPasso(TEXT("livro"))) && T - GuildaEm < 1.5f) || (PassoMudouEm > GuildaEm && T - PassoMudouEm < 0.8f));
}

void ACardinalZona::ContinuarNaConversa()
{
	if (Feito.bPorDizer)
	{
		// ela já disse o que acabou e o que vem: o meio da tela não repete, e o painel brilha para o olho achar a missão
		Feito.bPorDizer = bNosContratos = false;
		bMissaoPorAnunciar = false;
		PassoMudouEm = -100.f;
		if (Jornada.IsValid()) PassoAnunciado = NomeDoPasso();
		AnuncioEm = MissaoEm = static_cast<float>(GetWorld()->GetTimeSeconds()) - MissaoFica;
		bool bRecusada = false;
		const bool bDaMestra = Painel == EPainel::Guilda, bOferece = OfertaDe(bDaMestra ? TEXT("mestra") : TEXT("oria"), bRecusada).IsValid() && !bRecusada;
		// depois do fim do capítulo, ela ainda tem o que dizer do martelo: a fala está no quadro
		if (bOferece || (bDaMestra && (Feito.bFim || NoPasso(TEXT("venda"))))) SomDaTela(TEXT("alvo"), 1.1f);          // a próxima é com ela mesma: a conversa segue
		else Fechar();
		return;
	}
	if (!DitoDaRecusa.IsEmpty())
	{
		DitoDaRecusa.Empty();                                    // ela já respondeu ao não; ficam os outros assuntos
		SomDaTela(TEXT("alvo"), 1.1f);
		return;
	}
	if (Painel != EPainel::Guilda || !bNosContratos)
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
	Feito.Sabe = Txt(E, TEXT("sabe"));
	Feito.Falta = Txt(E, TEXT("falta"));
	Feito.Moedas = Int(E, TEXT("moedas"));
	Feito.bFim = Sim(E, TEXT("fim"));
	Feito.Letreiro = Txt(E, TEXT("letreiro"));
	Feito.LetreiroMenor = Txt(E, TEXT("letreiro_menor"));
	if (Feito.Letreiro.IsEmpty())                                // servidor de antes não manda o letreiro
	{
		Feito.Letreiro = TEXT("Você já sabe andar sozinho");
		Feito.LetreiroMenor = TEXT("Daqui em diante, o rumo é seu");
	}
	Feito.bPorDizer = true;
	if (Sim(E, TEXT("treme"))) Bater(1);                         // o que se conta fala do chão que bate, e ele bate
	Registrar(TEXT("Missão cumprida: ") + Feito.Tarefa + TEXT(". ") + Feito.Dito, FLinearColor(0.55f, 0.92f, 0.60f));
	if (!Feito.Falta.IsEmpty()) Registrar(TEXT("Falta saber: ") + Feito.Falta, FLinearColor(0.45f, 0.78f, 1.f));
	if (FOpcoes::Minhas().Janelas == 2) Falar(Feito.Dito);
	SomDaTela(TEXT("pagina"), Feito.bFim ? 0.8f : 1.1f);
	if (Feito.bFim || Feito.Moedas > 0) BuscarPerfil();
	return true;
}

void ACardinalZona::SeguirJornada(bool bSeguir)
{
	PedirComChave(TEXT("/api/jornada"), bSeguir ? TEXT(",\"seguir\":true") : TEXT(",\"seguir\":false"),
		[this, bSeguir](const FObj&)
		{
			const FLinearColor Areia(0.85f, 0.76f, 0.58f);
			if (!bSeguir) Registrar(TEXT("A missão principal saiu da tela. No mapa (M) dá para mostrá-la de novo."), Areia);
			else Registrar(TEXT("A missão principal voltou, do ponto em que você parou."), Areia);
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}
