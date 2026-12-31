// O que se vê quando alguém usa uma arte: brasas, flechas, notas, curas, círculos no chão. E a escolha de quem você é.
#include "Zona.h"
#include "Artes.h"
#include "CardinalHud.h"
#include "Criatura.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Jogador.h"
#include "Forja.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Opcoes.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace Leitura;

namespace
{
	const FLinearColor Cura(0.45f, 1.f, 0.5f), DeBrasa(1.f, 0.62f, 0.25f), DePoeira(0.72f, 0.66f, 0.54f);

	bool NoChao(const FString& Arte) { return Arte == TEXT("chuva_de_forja") || Arte == TEXT("ultima_fornalha"); }

	FVector OndeFoi(const FObj& E, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
		return E.IsValid() && E->TryGetArrayField(Campo, P) && P && P->Num() >= 2 ? Mundo::DoServidor((*P)[0]->AsNumber(), (*P)[1]->AsNumber()) : FVector::ZeroVector;
	}
}

UFigura* ACardinalZona::FiguraDe(const FString& Id) const
{
	if (Id == MeuId) return Eu ? Eu->Figura.Get() : nullptr;
	const TObjectPtr<ACriatura>* O = Jogadores.Find(Id);
	return O && *O ? (*O)->Figura.Get() : nullptr;
}

AActor* ACardinalZona::CorpoDe(const FString& Id) const
{
	if (Id == MeuId) return Eu.Get();
	if (ACriatura* C = Criatura(Id)) return C;
	const TObjectPtr<ACriatura>* O = Jogadores.Find(Id);
	return O ? O->Get() : nullptr;
}

bool ACardinalZona::DeLonge(const FString& Quem, const FString& Fonte, ACriatura* Atingida, TFunction<void()> Ao)
{
	UFigura* F = FiguraDe(Quem);
	if (!F || !F->DeLonge() || !Artes || !Atingida) return false;
	const bool bAuto = Fonte == TEXT("automatico");
	if (NoChao(Fonte) || Fonte == TEXT("colher_o_calor"))
	{
		if (Fonte == TEXT("colher_o_calor")) for (int32 i = 0; i < 4; ++i) Artes->Recolher(Atingida, F, 0.12f + 0.05f * i);
		Ao();
		return true;
	}
	if (bAuto) F->Golpe(FString());                            // se outro gesto manda no corpo, o tiro sai assim mesmo: ele se vê no ar
	const bool bArco = F->OQueLeva() == ENaMao::Arco, bCajado = F->OQueLeva() == ENaMao::Cajado;
	const float Espera = F->AteOContato();
	// o som sai quando a arma solta, não quando o braço começa a se mexer; o sopro da brasa cresce um pouco antes
	Depois(Espera - (bCajado ? 0.07f : 0.f), [this, bArco, bCajado, bAuto, Dele = TWeakObjectPtr<UFigura>(F)]()
	{
		if (Efeitos && Dele.IsValid()) Efeitos->Som(bArco ? TEXT("corda") : bCajado ? TEXT("dardo") : TEXT("sininho"), Dele->PontaDaArma(), bAuto ? 1.15f : 0.95f);
	});
	const EDisparo Qual = bArco ? EDisparo::Flecha : bCajado ? EDisparo::Brasa : EDisparo::Nota;
	if (Quem == MeuId) MeuTiroChega = GetWorld()->GetTimeSeconds() + Espera + AArtes::Voo(Qual, FVector::Dist(F->PontaDaArma(), Atingida->GetActorLocation()));
	Artes->Disparar(F, Atingida, Qual, Espera, bAuto ? 0.8f : 1.7f, MoveTemp(Ao));
	return true;
}

bool ACardinalZona::EventoDasArtes(const FString& Tipo, const FObj& E)
{
	const FString Quem = Txt(E, TEXT("jogador"));
	if (Tipo == TEXT("conjurando"))
	{
		// o chão se marca para todos: quem está de fora também precisa saber onde vai cair
		const float Raio = static_cast<float>(Num(E, TEXT("raio"))) * 100.f;
		if (Artes && Raio > 0.f) Artes->Circulo(OndeFoi(E, TEXT("pos")), Raio, FMath::Clamp(static_cast<float>(Num(E, TEXT("fim")) - Num(E, TEXT("t"))), 0.2f, 5.f));
		if (const UFigura* F = FiguraDe(Quem); F && F->OQueLeva() == ENaMao::Baculo && Efeitos) Efeitos->Som(TEXT("canto"), F->GetComponentLocation(), Txt(E, TEXT("id")) == TEXT("coro") ? 0.85f : 1.05f);
		return true;
	}
	if (Tipo == TEXT("curou"))
	{
		const float Valor = static_cast<float>(Num(E, TEXT("valor")));
		AActor* Corpo = CorpoDe(Quem);
		UFigura* F = FiguraDe(Quem);
		if (!Corpo) return true;
		const bool bMinha = Txt(E, TEXT("por")) == MeuId || Quem == MeuId;
		if (bMinha && Valor >= 1.f) Flutuar(TEXT("+") + FString::FromInt(FMath::RoundToInt32(Valor)), Corpo->GetActorLocation() + FVector(0.0, 0.0, 115.0), Cura, Txt(E, TEXT("fonte")) == TEXT("repique") ? 18.f : 27.f);
		if (bMinha && Valor >= 1.f) Registrar((Quem == MeuId ? FString(TEXT("Você recupera ")) : TEXT("Você cura alguém em ")) + FString::FromInt(FMath::RoundToInt32(Valor)) + TEXT("."), Cura, EAba::Combate, true);
		if (Efeitos)
		{
			if (F) Efeitos->Clarao(F, FLinearColor(0.5f, 1.f, 0.45f), 0.5f);
			Efeitos->Faiscas(Corpo->GetActorLocation() - FVector(0.0, 0.0, 40.0), ETipoDeFaisca::Ouro, 7, 0.45f);
		}
		return true;
	}
	if (Tipo == TEXT("transbordou"))
	{
		if (Quem == MeuId)
		{
			Registrar(TEXT("O calor passou do que cabia em você."), DeBrasa, EAba::Combate);
			if (Eu) Eu->Tremer(9.f);
			SomDaTela(TEXT("chiado"), 0.9f);
		}
		if (const AActor* Corpo = CorpoDe(Quem); Corpo && Efeitos) Efeitos->Faiscas(Corpo->GetActorLocation(), ETipoDeFaisca::Fogo, 46, 1.3f);
		return true;
	}
	if (Tipo != TEXT("arte")) return false;

	const FString Arte = Txt(E, TEXT("id")), Sobre = Txt(E, TEXT("sobre"));
	UFigura* F = FiguraDe(Quem);
	const FVector Onde = OndeFoi(E, TEXT("pos")), De = OndeFoi(E, TEXT("de"));
	const float Raio = static_cast<float>(Num(E, TEXT("raio"))) * 100.f;
	if (!F || !Artes || !Efeitos) return true;                    // longe demais para ver
	if (Arte == TEXT("couraca_de_ferro"))
	{
		F->Golpe(Arte);
		Depois(0.12f, [this, De]() { if (Efeitos) Efeitos->Som(TEXT("firmar"), De, 0.8f); });
		return true;
	}
	if (Arte == TEXT("guarda") || Arte == TEXT("folego") || Arte == TEXT("passo_para_o_lado"))        // ninguém golpeia para se defender
	{
		if (Arte != TEXT("passo_para_o_lado")) F->Golpe(Arte);
		if (Arte == TEXT("guarda")) Depois(0.12f, [this, De]() { if (Efeitos) Efeitos->Som(TEXT("firmar"), De); });      // quando a lâmina chega ao lugar
		else Efeitos->Som(Arte == TEXT("folego") ? TEXT("fole") : TEXT("pouso"), De, Arte == TEXT("folego") ? 1.1f : 1.25f);
		return true;
	}
	if (Arte == TEXT("reparo_de_campo"))
	{
		F->Golpe(Arte);
		Depois(0.18f, [this, De]()                               // a última batida
		{
			if (!Efeitos) return;
			Efeitos->Som(TEXT("bigorna"), De, 1.3f);
			Efeitos->Faiscas(De + FVector(0.0, 0.0, 90.0), ETipoDeFaisca::Fogo, 24, 0.8f);
		});
		return true;
	}
	F->Golpe(Arte);
	if (Arte == TEXT("chuva_de_forja"))
	{
		Artes->Chover(Mundo::NoPiso(GetWorld(), Onde, Onde.Z), Raio);
		Efeitos->Som(TEXT("explosao"), Onde, 1.25f);
	}
	else if (Arte == TEXT("ultima_fornalha"))
	{
		const FVector Chao = Mundo::NoPiso(GetWorld(), Onde, Onde.Z);
		Artes->Disparar(F, CorpoDe(Sobre), EDisparo::Brasa, 0.f, 3.4f, nullptr);
		Artes->Explodir(Chao, Raio);
		Efeitos->Som(TEXT("explosao"), Onde, 0.8f);
		if (Eu && FVector::Dist2D(Eu->GetActorLocation(), Onde) < 3500.0) Eu->Tremer(Quem == MeuId ? 22.f : 10.f);
	}
	else if (Arte == TEXT("passo_de_cinza") || Arte == TEXT("salto_para_tras"))
	{
		const FVector Saiu = Mundo::NoPiso(GetWorld(), De, De.Z) + FVector(0.0, 0.0, 70.0);
		const bool bCinza = Arte == TEXT("passo_de_cinza");
		Efeitos->Faiscas(Saiu, bCinza ? ETipoDeFaisca::Fogo : ETipoDeFaisca::Ouro, bCinza ? 60 : 14, bCinza ? 1.1f : 0.6f);
		Efeitos->Som(bCinza ? TEXT("fole") : TEXT("pouso"), Saiu, bCinza ? 1.4f : 1.2f);
	}
	else if (Arte == TEXT("marcar_a_presa"))
	{
		Efeitos->Som(TEXT("alvo"), Onde, 0.7f);
		if (ACriatura* C = Criatura(Sobre)) Efeitos->Clarao(C->CorpoVisivel(), FLinearColor(1.f, 0.8f, 0.2f), 1.f);
	}
	else if (Arte == TEXT("coro"))
	{
		if (const AActor* Corpo = CorpoDe(Quem)) Artes->Circulo(Corpo->GetActorLocation() - FVector(0.0, 0.0, 95.0), Raio, 0.9f);
	}
	else if (Arte == TEXT("canto_morno") || Arte == TEXT("repique") || Arte == TEXT("chamar_de_volta"))
	{
		if (Arte == TEXT("repique")) Efeitos->Som(TEXT("sininho"), F->PontaDaArma(), 1.2f);
		if (Sobre != Quem) Artes->Disparar(F, CorpoDe(Sobre), EDisparo::Nota, 0.05f, 1.2f, nullptr);
	}
	return true;
}

bool ACardinalZona::EscolherAliado(const FString& Id)
{
	AliadoEscolhido = AliadoEscolhido == Id ? FString() : Id;      // clicar de novo devolve a escolha a quem canta
	SomDaTela(TEXT("alvo"), AliadoEscolhido.IsEmpty() ? 0.8f : 1.1f);
	return true;
}

// --- quem acorda na estrada -------------------------------------------------------------------------------------

void ACardinalZona::EscolherCaminho()
{
	if (bOcupado) return;
	bOcupado = true;
	Aviso = TEXT("Conectando ao servidor...");
	Pedir(TEXT("/api/regras"), FString(),
		[this](const FObj& R)
		{
			bOcupado = false;
			Caminhos.Reset();
			// o primeiro é a estrada; os outros são quem já andou por aqui. Sempre sobra um lugar para alguém novo
			for (const FObj& K : Lista(R, TEXT("caminhos")))
			{
				const FString Id = Txt(K, TEXT("id"));
				if (Id != TEXT("aprendiz"))
				{
					if (JaAndou(Id)) Caminhos.Add(K);
					continue;
				}
				for (int32 N = 1; N <= 4; ++N)
				{
					const FString Lugar_ = N == 1 ? Id : FString::Printf(TEXT("aprendiz_%d"), N);
					const FObj Outro = MakeShared<FJsonObject>();
					Outro->Values = K->Values;
					Outro->SetStringField(TEXT("id"), Lugar_);
					Outro->SetStringField(TEXT("nome"), JaAndou(Lugar_) ? FString::Printf(TEXT("Quem acordou na estrada, %d"), N) : FString(TEXT("Alguém que acaba de acordar")));
					Caminhos.Add(Outro);
					if (!JaAndou(Lugar_)) break;
				}
			}
			if (Caminhos.Num() == 0)
			{
				Aviso = TEXT("Este servidor é de uma versão antiga. Atualize e ligue de novo.");
				return;
			}
			Aviso.Empty();
			CaminhoVisto = 0;
			for (int32 i = 0; i < Caminhos.Num(); ++i) if (Txt(Caminhos[i], TEXT("id")) == Preset) CaminhoVisto = i;
			bEscolhendo = true;
			SomDaTela(TEXT("pagina"));
		},
		[this](const FString& Motivo) { SemServidor(Motivo); }, TEXT("GET"));
}

bool ACardinalZona::JaAndou(const FString& Caminho) const
{
	return FPaths::FileExists(FPaths::ProjectSavedDir() / (TEXT("personagem_") + Caminho + TEXT(".txt")));
}

void ACardinalZona::Acordar(const FString& Caminho)
{
	bEscolhendo = false;
	Preset = Caminho;
	FOpcoes::Minhas().Caminho = Caminho;
	FOpcoes::Minhas().Guardar();
	SomDaTela(TEXT("batida"), 1.f);
	Entrar();
}

void ACardinalZona::TrocarDePersonagem()
{
	if (bTrocando) return;
	if (bAtivo) PedirComChave(TEXT("/api/zona/sair"), TEXT(",\"zona_viva\":") + Aspas(ZonaViva), [](const FObj&) {}, [](const FString&) {}, false);
	bAtivo = false;
	Feito = FFeito();
	AnuncioEm = MissaoEm = CumpridaEm = -100.f;
	PassoAnunciado.Empty();                                         // a missão de quem chega é outra, mesmo que o passo seja igual
	if (Forja) Forja->Esquecer();
	Painel = EPainel::Nenhum;
	Lugar = TEXT("campo_aberto");
	EscolherCaminho();
}
