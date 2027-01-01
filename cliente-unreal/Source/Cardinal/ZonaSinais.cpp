// O que no mundo se usa com E: a lista que a tela contorna (HudSinais.cpp), e a pergunta antes de sair da masmorra.
// A ordem é a mesma da tecla E em Zona.cpp: a primeira ao alcance da mão é a que o E usa.
#include "Zona.h"
#include "Alquimia.h"
#include "Forja.h"
#include "Fundo.h"
#include "Jogador.h"
#include "Masmorra.h"
#include "Mestra.h"
#include "Mundo.h"
#include "Sinal.h"
#include "Terras.h"
#include "Cinzal.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

namespace
{
	/** Até onde o cursor acha alguma coisa; de mais longe, a seta e os nomes bastam. */
	constexpr double VistaDoSinal = 1800.0;
	constexpr double VistaDaMissao = 4500.0;
}

void ACardinalZona::Sinais(TArray<FSinal>& Achados) const
{
	if (!Eu) return;
	const FVector Aqui = Eu->GetActorLocation();
	const auto Perto = [&Aqui](const FVector& Onde, double Ate) { return FVector::Dist2D(Onde, Aqui) < Ate; };
	const auto Por = [&Achados](const FString& Nome, const FVector& Meio, const FVector& Meia, bool bNaMao)
	{
		FSinal& Um = Achados.AddDefaulted_GetRef();
		Um.Nome = Nome;
		Um.Onde = Meio + FVector(0.0, 0.0, Meia.Z);
		Um.Pontos = FSinal::Volume(Meio, Meia);
		Um.bNaMao = bNaMao;
	};
	if (Mestra && Perto(Mestra->GetActorLocation(), VistaDoSinal))
	{
		const FVector Pe = Mestra->GetActorLocation(), Alto = Mestra->Topo();
		Por(FString(), (Pe + Alto) / 2.0, FVector(62.0, 62.0, FMath::Max(60.0, FMath::Abs(Alto.Z - Pe.Z) / 2.0)), PertoDaMestra());
	}
	if (Forja && Perto(Forja->Bigorna(), VistaDoSinal)) Por(FString(), Forja->Bigorna() + FVector(0.0, 0.0, 60.0), FVector(85.0, 85.0, 62.0), PertoDaForja());
	if (Alquimia && Perto(Alquimia->Bancada(), VistaDoSinal)) Por(FString(), Alquimia->Bancada() + FVector(0.0, 0.0, 60.0), FVector(100.0, 100.0, 65.0), PertoDaAlquimia());
	if (Masmorra && Masmorra->Dentro()) Masmorra->Sinais(Aqui, VistaDoSinal, Achados);
	if (Salao && Embaixo())
	{
		Salao->Sinais(Aqui, VistaDoSinal, Achados);
		if (Perto(Salao->OndeSeSai(), VistaDoSinal)) Por(TEXT("A subida"), Salao->OndeSeSai() + FVector(0.0, 0.0, 130.0), FVector(150.0, 150.0, 140.0), Salao->NaSaida(Aqui));
	}
	if (Mundo::Desvio == 0.0)
	{
		if (Salao && Salao->TemPedreira() && Perto(Salao->OndeSeEntra(), VistaDoSinal)) Por(TEXT("O bloco na corda"), Salao->OndeSeEntra() + FVector(0.0, 0.0, 130.0), FVector(190.0, 190.0, 140.0), PertoDaPedreira());
		if (Terras)
		{
			const FForno* DoFogo = Fornalha();
			for (const FForno& F : Terras->Fornos())
				if (Perto(F.Onde, VistaDoSinal)) Por(F.Nome, F.Onde + FVector(0.0, 0.0, 105.0), FVector(125.0, 125.0, 115.0), &F == DoFogo);
			const FVeio* DoFerro = Veio();
			for (const FVeio& V : Terras->Veios())
				if (V.Rocha && Perto(V.Onde, VistaDoSinal))
				{
					FSinal& Um = Achados.AddDefaulted_GetRef();
					Um.Nome = V.Nome;
					ACinzal::PontosDaPeca(V.Rocha, Um.Pontos);
					Um.Onde = V.Rocha->GetComponentLocation() + FVector(0.0, 0.0, 130.0);
					Um.bNaMao = &V == DoFerro;
				}
			if (bTemSoleira && Perto(Soleira, VistaDoSinal)) Por(TEXT("O casebre"), Mundo::NoChao(GetWorld(), Soleira) + FVector(0.0, 0.0, 105.0), FVector(80.0, 80.0, 115.0), NaSoleira());
			if (Terras->TemOuvinte() && Perto(Terras->Ouvinte(), VistaDoSinal)) Por(FString(), Terras->Ouvinte() + FVector(0.0, 0.0, 95.0), FVector(62.0, 62.0, 100.0), PertoDaInformante());
		}
	}
	const FVestigio* NaMao = VestigioAoAlcance();
	for (const FVestigio& V : Vestigios)
	{
		if (EhDoCinzal(V)) continue;                               // esses têm o desenho deles (HudCinzal.cpp)
		if (V.Id == TEXT("martelo") && Masmorra && Masmorra->TemMartelo()) continue;      // logo abaixo
		if (Perto(V.Onde, VistaDoSinal)) Por(V.Nome, V.Onde - FVector(0.0, 0.0, 55.0), FVector(60.0, 60.0, 55.0), &V == NaMao);
	}
	if (Masmorra && Masmorra->TemMartelo())
	{
		// pelas peças dele, e não pelo vestígio: o servidor só conta o vestígio de perto, e o nome tem de se ver da outra ponta do salão
		FSinal Um;
		Masmorra->SinalDoMartelo(Um);
		Um.Nome = TEXT("O martelo");
		Um.bMissao = Masmorra->bFaltaVer;
		Um.bNaMao = NaMao && NaMao->Id == TEXT("martelo");
		if (Perto(Um.Onde, Um.bMissao ? VistaDaMissao : VistaDoSinal)) Achados.Add(Um);
	}
	if (Masmorra && Masmorra->Dentro())
	{
		// as duas saídas: o corredor por onde se entrou e, com o capataz resolvido, a luz no fundo
		const bool bSai = Masmorra->NaSaida(Aqui);
		if (Perto(Masmorra->OndeSeSai(), VistaDoSinal)) Por(TEXT("A saída"), Masmorra->OndeSeSai() + FVector(0.0, 0.0, 130.0), FVector(110.0, 170.0, 140.0), bSai && Perto(Masmorra->OndeSeSai(), 320.0));
		if (Masmorra->CampoAceso() && Perto(Masmorra->OndeDoCampo(), VistaDoSinal))
		{
			FSinal& Um = Achados.AddDefaulted_GetRef();      // a luz já se mostra sozinha: leva só o nome
			Um.Nome = TEXT("A saída");
			Um.Onde = Masmorra->OndeDoCampo() + FVector(0.0, 0.0, 230.0);
			Um.bMissao = !Masmorra->bFaltaVer;
			Um.bNaMao = bSai && !Perto(Masmorra->OndeSeSai(), 320.0);
		}
	}
	if (Masmorra && !Masmorra->Dentro() && Masmorra->TemBoca() && Mundo::Desvio == 0.0 && Perto(Masmorra->OndeSeEntra(), VistaDoSinal))
		Por(TEXT("O Depósito do Rei Golem"), Mundo::NoChao(GetWorld(), Masmorra->OndeSeEntra()) + FVector(110.0, 0.0, 150.0), FVector(150.0, 190.0, 165.0), Masmorra->NaBoca(Aqui));
	// só uma coisa por vez está na mão: a que o E usaria
	bool bJa = AliadoCaido(400.f) != nullptr;      // quem caiu vem antes de tudo
	for (FSinal& Um : Achados)
	{
		Um.bNaMao = Um.bNaMao && !bJa;
		bJa |= Um.bNaMao;
	}
}

void ACardinalZona::PerguntarSeSai()
{
	Painel = EPainel::Saida;
	SomDaTela(TEXT("pagina"), 0.8f);
}

void ACardinalZona::SairDaMasmorra()
{
	if (Painel == EPainel::Saida) Painel = EPainel::Nenhum;
	if (NaSaidaDeBaixo()) IrPara(TEXT("campo_aberto"));
}

bool ACardinalZona::NaSaidaDeBaixo() const
{
	if (!Eu) return false;
	const FVector Aqui = Eu->GetActorLocation();
	return (Masmorra && Masmorra->NaSaida(Aqui)) || (Salao && Salao->NaSaida(Aqui));
}
