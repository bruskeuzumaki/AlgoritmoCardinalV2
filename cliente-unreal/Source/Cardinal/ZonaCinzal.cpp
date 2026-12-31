// A missão do Cinzal vista por quem joga: o que se examina, a loba que some e salta, e a hora de decidir.
#include "Zona.h"
#include "Cinzal.h"
#include "Criatura.h"
#include "Efeitos.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor Osso(0.86f, 0.80f, 0.68f), Alerta(1.f, 0.62f, 0.2f);
	const TCHAR* const Prefixo = TEXT("cinzal:");                 // os rastros entram na mesma lista dos vestígios: brilham, aparecem no mapa e se examinam com E
}

bool ACardinalZona::ExaminarNoCinzal(const FString& Id)
{
	if (!Id.StartsWith(Prefixo)) return false;
	Tocar(Id.RightChop(FCString::Strlen(Prefixo)));
	return true;
}

bool ACardinalZona::EhDoCinzal(const FVestigio& Um)
{
	return Um.Id.StartsWith(Prefixo);
}

const TArray<FVector>* ACardinalZona::ContornoDoCinzal(const FVestigio& Um, bool& bRoda) const
{
	if (!DoCinzal || !EhDoCinzal(Um)) return nullptr;
	const FString Id = Um.Id.RightChop(FCString::Strlen(Prefixo));
	return DoCinzal->Contorno(Id == TEXT("avental") ? FString(TEXT("couro")) : Id, bRoda);
}

bool ACardinalZona::RastroQueFalta(FVector& Onde) const
{
	if (!Eu) return false;
	double Menor = TNumericLimits<double>::Max();
	for (const FVestigio& Um : Vestigios)
	{
		if (Um.bVisto || !EhDoCinzal(Um)) continue;
		const double D = FVector::Dist2D(Um.Onde, Eu->GetActorLocation());
		if (D >= Menor) continue;
		Menor = D;
		Onde = Um.Onde;
	}
	return Menor < TNumericLimits<double>::Max();
}

bool ACardinalZona::LutandoNoCinzal() const
{
	const ACriatura* Loba = Criatura(TEXT("loba"));
	return Loba && Loba->bContraVoce && !Loba->Morta();
}

void ACardinalZona::ReceberCinzal(const FObj& R)
{
	if (!DoCinzal) return;
	DoCinzal->Receber(Sub(R, TEXT("cinzal")));
	if (!FalaGuardada.IsEmpty() && !TelaOcupada())
	{
		Falar(FalaGuardada);
		FalaGuardada.Empty();
	}
	const auto Por = [this](const FString& Id, const FString& Nome, const FVector& Onde, bool bVisto)
	{
		FVestigio Um;
		Um.Id = Prefixo + Id;
		Um.Nome = Nome;
		Um.Onde = Onde + FVector(0.0, 0.0, 60.0);
		Um.bVisto = bVisto;
		Um.bAoAlcance = DoCinzal->Pode == Id;
		Vestigios.Add(Um);
	};
	for (const FRastroDoCinzal& Um : DoCinzal->Rastros) Por(Um.Id, Um.Nome, Um.Onde, Um.bVisto);
	if (DoCinzal->bAvental) Por(TEXT("avental"), TEXT("O que ela guardava"), DoCinzal->OndeCouro, false);

	const bool bDecide = DoCinzal->Pode == TEXT("decidir");
	if (!bDecide)
	{
		bEscolhaVista = false;
		if (Painel == EPainel::Escolha) Painel = EPainel::Nenhum;
	}
	else if (!bEscolhaVista && !TelaOcupada() && !bCaido) AbrirEscolha();
}

void ACardinalZona::AbrirEscolha()
{
	bEscolhaVista = true;
	Painel = EPainel::Escolha;
	EscolhaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
	SomDaTela(TEXT("pagina"), 0.7f);
}

void ACardinalZona::Decidir(const FString& Oque)
{
	if (Painel != EPainel::Escolha || GetWorld()->GetTimeSeconds() - EscolhaEm < EscolhaEspera) return;      // quem ainda batia não decide sem querer
	Tocar(Oque);
	Painel = EPainel::Nenhum;
	SomDaTela(TEXT("lixa"), Oque == TEXT("poupar") ? 0.8f : 1.3f);
}

bool ACardinalZona::VaiSaltar() const
{
	for (const auto& Par : Criaturas) if (Par.Value && Par.Value->bVaiSaltar && Par.Value->GolpePesado > 0.f) return true;
	return false;
}

bool ACardinalZona::EventoDoCinzal(const FString& Tipo, const FObj& E)
{
	if (Tipo != TEXT("cinzal")) return false;
	const FString Momento = Txt(E, TEXT("momento")), Texto = Txt(E, TEXT("texto"));
	const ACriatura* Loba = Criatura(TEXT("loba"));
	if (Momento == TEXT("rastro"))
	{
		Achado = E;
		Painel = EPainel::Vestigio;
		SomDaTela(TEXT("pagina"));
		Registrar(Txt(E, TEXT("titulo")) + TEXT(". ") + Texto, Osso);
		if (const FString Falta = Txt(E, TEXT("falta")); !Falta.IsEmpty()) Registrar(TEXT("Falta saber: ") + Falta, FLinearColor(0.45f, 0.78f, 1.f));
		return true;
	}
	if (Momento == TEXT("ergueu"))
	{
		FalaGuardada = Texto;                                    // quem ainda lê o terceiro rastro não pode perder isto
		SomDaTela(TEXT("aviso"), 0.5f);
		if (Loba && DoCinzal) DoCinzal->Levantar(Loba->GetActorLocation());
	}
	else if (Momento == TEXT("sumiu"))
	{
		if (Loba) Flutuar(TEXT("Sumiu na cinza"), Loba->Topo(), Osso, 20.f);
		if (Efeitos && Loba) Efeitos->Som(TEXT("desaba"), Loba->GetActorLocation(), 1.7f);
	}
	else if (Momento == TEXT("errou"))
	{
		if (!Loba) return true;
		Flutuar(TEXT("A pata falhou!"), Loba->Topo(), FLinearColor(0.35f, 0.70f, 1.f), 26.f);
		if (DoCinzal) DoCinzal->Levantar(Loba->GetActorLocation(), 0.8f);
		if (Efeitos) Efeitos->Som(TEXT("pouso"), Loba->GetActorLocation(), 0.7f);
	}
	else if (Momento == TEXT("cedeu"))
	{
		Alvo.Empty();
		SomDaTela(TEXT("batida"), 1.4f);
	}
	else if (Momento == TEXT("parou"))
	{
		EscolhaSabe = Txt(E, TEXT("sabe"));
		EscolhaFalta = Txt(E, TEXT("falta"));
		EscolhaDito = Texto;                                     // a janela conta isto quando a pessoa chega perto
		Registrar(Texto, Osso);
	}
	else if (Momento == TEXT("poupou") || Momento == TEXT("terminou"))
	{
		Falar(Texto);
		Registrar(Texto, Osso);
		if (Momento == TEXT("terminou"))
		{
			if (Efeitos && Loba) Efeitos->Som(TEXT("corte"), Loba->GetActorLocation(), 0.8f);
			if (Loba)
				for (const float Espera : {0.2f, 1.1f, 2.f})
					Depois(Espera, [this, Ali = Loba->GetActorLocation()]() { if (DoCinzal) DoCinzal->Levantar(Ali, 1.2f); });
			Registrar(TEXT("Você guardou na mochila: Couro da Loba."), Alerta);
		}
		BuscarPerfil();
	}
	else if (Momento == TEXT("longe"))
	{
		FalaGuardada = Texto;
		Registrar(Texto, Osso);
	}
	return true;
}
