// O casebre da encruzilhada e o conserto das lâminas. Quem decide é o servidor; aqui se pede e se mostra.
#include "Zona.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Terras.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	constexpr double Alcance = 400.0;        // cm até a soleira (o servidor aceita 4,2 m)
	const FLinearColor Fogo(1.f, 0.62f, 0.22f), Areia(0.8f, 0.72f, 0.55f);
}

bool ACardinalZona::NaSoleira() const
{
	return Eu && bTemSoleira && Mundo::Desvio == 0.0 && FVector::Dist2D(Eu->GetActorLocation(), Soleira) < Alcance;
}

void ACardinalZona::AcharSoleira(const FObj& Regras)
{
	const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
	if (!Regras.IsValid() || !Regras->TryGetArrayField(TEXT("soleira"), V) || !V || V->Num() < 2) return;      // debaixo da terra não vem
	Soleira = Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
	bTemSoleira = true;
}

void ACardinalZona::NaCasa(const FString& Acao, const FString& Material, const FString& Raridade, int32 Quantos)
{
	if (bNaCasa) return;
	bNaCasa = true;
	FString Campos = TEXT(",\"zona_viva\":") + Aspas(ZonaViva) + TEXT(",\"acao\":") + Aspas(Acao);
	if (!Material.IsEmpty()) Campos += TEXT(",\"material\":") + Aspas(Material) + TEXT(",\"raridade\":") + Aspas(Raridade) + FString::Printf(TEXT(",\"quantos\":%d"), Quantos);
	PedirComChave(TEXT("/api/casebre"), Campos,
		[this, Acao](const FObj& R)
		{
			bNaCasa = false;
			Casa = R;
			if (const FObj P = Sub(R, TEXT("jogador")); P.IsValid()) Perfil = P;
			if (Acao == TEXT("ver"))
			{
				Painel = EPainel::Casa;
				SomDaTela(TEXT("pagina"), 0.8f);
			}
			else if (Acao == TEXT("comprar"))
			{
				Letreiro = TEXT("Casebre da Encruzilhada");
				LetreiroMenor = TEXT("a chave é sua");
				LetreiroEm = static_cast<float>(GetWorld()->GetTimeSeconds());
				SomDaTela(TEXT("abate"), 0.8f);
				Registrar(TEXT("Você tem um teto em Veldrava. O baú guarda o que a Guilda não deve levar."), Fogo);
			}
			else SomDaTela(TEXT("alvo"), Acao == TEXT("guardar") ? 0.8f : 1.1f);
		},
		[this](const FString& Motivo)
		{
			bNaCasa = false;
			MostrarErro(Motivo);
			SomDaTela(TEXT("erro"));
		});
}

void ACardinalZona::Consertar(int32 Obra)
{
	PedirComChave(TEXT("/api/arma/consertar"), FString::Printf(TEXT(",\"obra\":%d"), Obra),
		[this](const FObj& P)
		{
			Perfil = P;
			SomDaTela(TEXT("bigorna"), 1.1f);
			Registrar(Txt(P, TEXT("texto")), Fogo);
		},
		[this](const FString& Motivo)
		{
			MostrarErro(Motivo);
			SomDaTela(TEXT("erro"));
		});
}

bool ACardinalZona::LaminaPedeConserto() const
{
	for (const FObj& U : Lista(Perfil, TEXT("armas"))) if (Sim(U, TEXT("na_mao"))) return Int(U, TEXT("conserto")) > 0;
	return false;
}

bool ACardinalZona::EventoDaCasa(const FString& Tipo, const FObj& E)
{
	if (Tipo == TEXT("desgaste"))
	{
		Registrar(Txt(E, TEXT("texto")) + TEXT(" A bigorna da vila resolve (K)."), Areia);
		BuscarPerfil();
	}
	else if (Tipo == TEXT("bolsa_cheia"))
	{
		// uma vez por minuto basta: quem está caçando não precisa ouvir a cada bicho
		const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
		// o que tirou algo da bolsa, e o aviso de que ela está enchendo, sempre se dizem
		const bool bSempre = Sim(E, TEXT("trocou"));
		if (!bSempre && T - BolsaCheiaEm < 60.f) return true;
		if (!bSempre) BolsaCheiaEm = T;
		else Registrar(Txt(E, TEXT("texto")), Areia);            // a fala some da tela; o registro fica
		Falar(Txt(E, TEXT("texto")));
		SomDaTela(TEXT("erro"), 0.8f);
	}
	else if (Tipo == TEXT("casa"))
	{
		Falar(Txt(E, TEXT("texto")));
		BuscarPerfil();
	}
	else return false;
	return true;
}
