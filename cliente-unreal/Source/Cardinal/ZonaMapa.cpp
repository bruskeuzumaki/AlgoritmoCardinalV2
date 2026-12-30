// O mapa: pedir ao servidor o que você já viu, saber em que região pisa e o que as missões pedem.
#include "Zona.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Masmorra.h"
#include "Engine/World.h"

using namespace Leitura;

void ACardinalZona::AbrirMapa()
{
	if (Painel == EPainel::Mapa)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Mapa;
	SomDaTela(TEXT("pagina"));
	BuscarMapa();
	NaGuilda(FString(), FString());
}

void ACardinalZona::BuscarMapa()
{
	ProximoMapa = Agora() + 1.5f;
	PedirComChave(TEXT("/api/mapa"), FString(),
		[this](const FObj& M) { MapaVisto = M; },
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

const FRegiao* ACardinalZona::Regiao(const FString& Id) const
{
	return Regioes.FindByPredicate([&Id](const FRegiao& R) { return R.Id == Id; });
}

bool ACardinalZona::Procurada(const FString& Monstro) const
{
	for (const FObj& M : Lista(Quadro, TEXT("meus")))
	{
		if (Txt(M, TEXT("tipo")) != TEXT("caca") || Sim(M, TEXT("pronto"))) continue;
		const FString Qual = Txt(M, TEXT("monstro"));
		if (Qual.IsEmpty() || Qual == Monstro) return true;
	}
	for (const FObj& M : Chamados) if (Txt(M, TEXT("tipo")) == TEXT("caca") && Txt(M, TEXT("monstro")) == Monstro) return true;
	return false;
}

TSet<FString> ACardinalZona::RegioesDasMissoes() const
{
	TSet<FString> Pedidas;
	TArray<FObj> Todas_ = Lista(Quadro, TEXT("meus"));
	Todas_.Append(Chamados);
	for (const FObj& M : Todas_)
	{
		const TArray<TSharedPtr<FJsonValue>>* Onde = nullptr;
		if (Sim(M, TEXT("pronto")) || !M->TryGetArrayField(TEXT("regioes"), Onde) || !Onde) continue;
		for (const TSharedPtr<FJsonValue>& R : *Onde) Pedidas.Add(R->AsString());
	}
	return Pedidas;
}

void ACardinalZona::OndeVocePisa()
{
	if (Painel == EPainel::Mapa && Agora() >= ProximoMapa) BuscarMapa();
	if (!Eu || Embaixo()) return;
	const FVector Aqui = Eu->GetActorLocation();
	if (bBandeira && FVector::Dist2D(Aqui, Bandeira) < 350.0)
	{
		bBandeira = false;                                   // chegou: a bandeira já serviu
		SomDaTela(TEXT("alvo"), 1.3f);
	}
	const FRegiao* Esta = nullptr;
	for (const FRegiao& R : Regioes)
		if (FVector::Dist2D(Aqui, R.Centro) < R.Raio * (R.Id == RegiaoAtual ? 1.15 : 1.0)) Esta = &R;       // folga na saída: na beirada o nome não pisca
	const FString Nova = Esta ? Esta->Id : FString();
	if (Nova == RegiaoAtual) return;
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (T - MissaoEm < MissaoFica) return;                      // a missão nova está no meio da tela: o nome do lugar espera a vez
	RegiaoAtual = Nova;
	if (!Esta || (Anunciada.Contains(Nova) && T - Anunciada[Nova] < 90.f)) return;
	Anunciada.Add(Nova, T);
	Letreiro = Esta->Nome;
	LetreiroMenor = RegioesDasMissoes().Contains(Nova) ? FString(TEXT("O que você procura anda por aqui")) : TEXT("Terra de ") + Esta->Nativo;
	LetreiroEm = T;
}
