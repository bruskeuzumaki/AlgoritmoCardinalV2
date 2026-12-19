// A pedreira, o que falta para o bloco subir, e a luta lá embaixo. O servidor decide; aqui se pede e se mostra.
#include "Zona.h"
#include "Criatura.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Fundo.h"
#include "Jogador.h"
#include "Masmorra.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor DeOuro(1.f, 0.72f, 0.3f), DePoeira(0.8f, 0.78f, 0.72f), DeSangue(1.f, 0.3f, 0.16f);

	FVector OndeFoi(const FObj& E)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		return E->TryGetArrayField(TEXT("pos"), V) && V && V->Num() >= 2 ? Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber()) : FVector::ZeroVector;
	}
}

bool ACardinalZona::NoFundo() const
{
	return Salao && Salao->Dentro();
}

bool ACardinalZona::Embaixo() const
{
	return (Masmorra && Masmorra->Dentro()) || NoFundo();
}

bool ACardinalZona::PertoDaPedreira() const
{
	return Eu && Salao && !Embaixo() && Salao->NaPedreira(Eu->GetActorLocation());
}

void ACardinalZona::AbrirFundo(const FObj& I, bool bNoSalao)
{
	if (!Salao) return;
	Salao->Abrir(bNoSalao ? Sub(I, TEXT("planta")) : FObj());
	const FObj P = Sub(Sub(I, TEXT("regras")), TEXT("pedreira"));
	const TArray<TSharedPtr<FJsonValue>>* Onde = nullptr;
	if (P.IsValid() && P->TryGetArrayField(TEXT("pos"), Onde) && Onde && Onde->Num() >= 2)
		Salao->PorAPedreira(Mundo::DoServidor((*Onde)[0]->AsNumber(), (*Onde)[1]->AsNumber()), Sim(P, TEXT("aberta")));
}

void ACardinalZona::NaPedreira(const FString& Acao, int32 Obra)
{
	if (bNaPedreira) return;
	bNaPedreira = true;
	PedirComChave(TEXT("/api/pedreira"), TEXT(",\"zona_viva\":") + Aspas(ZonaViva) + TEXT(",\"acao\":") + Aspas(Acao) + FString::Printf(TEXT(",\"obra\":%d"), Obra),
		[this, Acao](const FObj& R)
		{
			bNaPedreira = false;
			const FString Antes = Txt(Bloco, TEXT("estado")), Agora_ = Txt(R, TEXT("estado"));
			Bloco = R;
			if (const FObj P = Sub(R, TEXT("jogador")); P.IsValid()) Perfil = P;
			if (Eu && Salao) Salao->PorAPedreira(Salao->OndeSeEntra(), Agora_ == TEXT("acordado") || Agora_ == TEXT("vencido"));
			if (Painel != EPainel::Pedreira)
			{
				Painel = EPainel::Pedreira;
				SomDaTela(TEXT("pagina"), 0.7f);
			}
			else if (Acao == TEXT("elo")) SomDaTela(TEXT("bigorna"), 0.7f);
			else SomDaTela(Acao == TEXT("receber") ? TEXT("abate") : TEXT("alvo"), 0.8f);
			if (Antes == TEXT("parada") && Agora_ == TEXT("acordado"))
			{
				SomDaTela(TEXT("desaba"), 0.6f);
				if (Eu) Eu->Tremer(14.f);
			}
		},
		[this](const FString& Motivo)
		{
			bNaPedreira = false;
			MostrarErro(Motivo);
			SomDaTela(TEXT("erro"));
		});
}

bool ACardinalZona::EventoDoGuardiao(const FString& Tipo, const FObj& E)
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (Tipo == TEXT("guardiao_fala"))
	{
		const FString Oque = Txt(E, TEXT("oque"));
		Falar(Txt(E, TEXT("texto")));
		if (Oque == TEXT("pede")) SomDaTela(TEXT("gongo"), 1.5f);
		else if (Oque == TEXT("grito")) SomDaTela(TEXT("fole"), 0.45f);
		else if (Oque == TEXT("batida")) SomDaTela(TEXT("aviso"), 0.5f);
		else if (Oque == TEXT("acorda"))
		{
			SomDaTela(TEXT("desaba"), 0.7f);
			if (Eu) Eu->Tremer(8.f);
		}
	}
	else if (Tipo == TEXT("fase"))
	{
		Letreiro = Int(E, TEXT("n")) == 2 ? TEXT("Ele pede") : TEXT("Ele não ouve mais");
		LetreiroMenor = Int(E, TEXT("n")) == 2 ? TEXT("quando ele pedir silêncio, dê") : TEXT("agora ele procura quem está quieto");
		LetreiroEm = T;
		Falar(Txt(E, TEXT("texto")));
		SomDaTela(Int(E, TEXT("n")) == 2 ? TEXT("desaba") : TEXT("grito"), 0.8f);
		if (Eu) Eu->Tremer(20.f);
	}
	else if (Tipo == TEXT("batida_no_fundo"))
	{
		SomDaTela(TEXT("batida"), 0.8f);
		if (Eu) Eu->Tremer(13.f);
		Registrar(TEXT("Ele tapa os ouvidos. Bata agora, e saia antes que ele se levante."), DeOuro, EAba::Combate);
	}
	else if (Tipo == TEXT("pedido_fim"))
	{
		const TArray<TSharedPtr<FJsonValue>>* Quem = nullptr;
		if (E->TryGetArrayField(TEXT("calados"), Quem) && Quem)
			for (const TSharedPtr<FJsonValue>& Q : *Quem)
				if (Q->AsString() == MeuId)
				{
					Registrar(TEXT("Você calou, e respirou."), DePoeira, EAba::Combate);
					SomDaTela(TEXT("alvo"), 0.6f);
				}
	}
	else if (Tipo == TEXT("corrente"))
	{
		if (Salao) Salao->Balancar(Txt(E, TEXT("qual")));
		if (Efeitos) Efeitos->Som(TEXT("bigorna"), OndeFoi(E) + FVector(0.0, 0.0, 250.0), 0.55f);
	}
	else if (Tipo == TEXT("peso_caiu"))
	{
		const bool bSeguraram = Sim(E, TEXT("seguraram"));
		if (!bSeguraram && Eu) Eu->Tremer(30.f);
		Registrar(bSeguraram ? TEXT("O teto parou nas mãos de vocês.") : TEXT("O teto veio abaixo onde faltou gente."), bSeguraram ? FLinearColor(0.45f, 0.9f, 0.5f) : FLinearColor(1.f, 0.3f, 0.14f), EAba::Combate);
	}
	else if (Tipo == TEXT("gritou"))
	{
		const FVector Onde = OndeFoi(E);
		if (Efeitos)
		{
			Efeitos->Som(TEXT("grito"), Onde + FVector(0.0, 0.0, 450.0));
			Efeitos->Faiscas(Onde + FVector(0.0, 0.0, 420.0), ETipoDeFaisca::Azul, 90, 2.2f);
		}
		if (Eu) Eu->Tremer(24.f);
		Registrar(Int(E, TEXT("abrigo")) >= 0 ? TEXT("O grito partiu uma pedra. Ele ficou sem ar: bata agora!") : TEXT("Não sobrou pedra nenhuma entre vocês e ele."), DeSangue, EAba::Combate);
	}
	else if (Tipo == TEXT("guardiao_vencido"))
	{
		Achado = E;
		Painel = EPainel::Vestigio;
		SomDaTela(TEXT("gongo"), 0.6f);
		BuscarPerfil();
	}
	else return false;
	return true;
}
