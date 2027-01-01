// O grupo: convites, quem está nele, levantar quem caiu. O servidor decide; aqui se pede e se conta o que aconteceu.
#include "Zona.h"
#include "Criatura.h"
#include "Efeitos.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Opcoes.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor DoGrupo(0.25f, 0.85f, 0.4f), Perigo(1.f, 0.3f, 0.16f), Chama(1.f, 0.72f, 0.3f);
}

void ACardinalZona::AbrirGrupo()
{
	if (Painel == EPainel::Grupo)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Grupo;
	ArmandoQuem.Empty();
	SomDaTela(TEXT("alvo"));
	NoGrupo(FString(), FString());
	VoltarAOuvir(FString());
}

void ACardinalZona::NoGrupo(const FString& Acao, const FString& Quem)
{
	const FString Rota = Acao.IsEmpty() ? FString(TEXT("/api/grupo")) : TEXT("/api/grupo/") + Acao;
	const FString Campos = Quem.IsEmpty() ? FString() : (Acao == TEXT("convidar") ? FString(TEXT(",\"apelido\":\"")) : Acao == TEXT("palavra") ? FString(TEXT(",\"id\":\"")) : FString(TEXT(",\"grupo\":\""))) + Quem + TEXT("\"");
	PedirComChave(Rota, Campos,
		[this, Acao, Quem](const FObj& G)
		{
			const bool bTinha = Sub(MeuGrupo, TEXT("grupo")).IsValid();
			MeuGrupo = G;
			const bool bTem = Sub(G, TEXT("grupo")).IsValid();
			if (Acao == TEXT("convidar")) Registrar(TEXT("Convite enviado a ") + Quem + TEXT("."), DoGrupo, EAba::Grupo);
			else if (bTem && !bTinha) Registrar(TEXT("Você está num grupo."), DoGrupo, EAba::Grupo);
			else if (!bTem && bTinha) Registrar(TEXT("O grupo se desfez."), DoGrupo, EAba::Grupo);
			const TArray<FObj> Convites = Lista(G, TEXT("convites"));
			const FString Novo = Convites.Num() > 0 ? Txt(Convites[0], TEXT("grupo")) : FString();
			if (!Novo.IsEmpty() && Novo != ConviteVisto) SomDaTela(TEXT("abate"), 1.2f);       // chamar a atenção uma vez só
			ConviteVisto = Novo;
		},
		[this, Acao](const FString& Motivo) { if (!Acao.IsEmpty()) MostrarErro(Motivo); }, !Acao.IsEmpty());
}

void ACardinalZona::Armar(const FString& Quem, int32 Obra)
{
	PedirComChave(TEXT("/api/grupo/armar"), TEXT(",\"id\":") + Aspas(Quem) + FString::Printf(TEXT(",\"obra\":%d"), Obra),
		[this, Obra](const FObj& G)
		{
			MeuGrupo = G;
			ArmandoQuem.Empty();
			Registrar(Txt(G, TEXT("texto")), DoGrupo, EAba::Grupo);
			SomDaTela(TEXT("bigorna"), Obra > 0 ? 1.5f : 0.8f);
			BuscarPerfil();                                        // a peça saiu da sua bolsa, ou voltou para ela
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

const ACriatura* ACardinalZona::AliadoCaido(float Alcance) const
{
	const ACriatura* Melhor = nullptr;
	double Perto = Alcance;
	for (const auto& Par : Jogadores)
	{
		const ACriatura* O = Par.Value;
		if (!Eu || !O || !O->bDoGrupo || !O->bCaido || !O->bLevantavel) continue;
		const double D = FVector::Dist2D(O->GetActorLocation(), Eu->GetActorLocation());
		if (D < Perto)
		{
			Perto = D;
			Melhor = O;
		}
	}
	return Melhor;
}

void ACardinalZona::Reanimar()
{
	const ACriatura* O = AliadoCaido(400.f);
	if (!O || !Eu || !ConjurandoId.IsEmpty()) return;
	Eu->Olhar(O->GetActorLocation());
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"reanimar\",\"t\":%.3f,\"alvo\":\"%s\"}"), Agora(), *O->Id));
}

void ACardinalZona::VoltarAVila()
{
	if (bCaido) Fila.Add(FString::Printf(TEXT("{\"tipo\":\"renascer\",\"t\":%.3f}"), Agora()));
}

bool ACardinalZona::TemQuemAjude() const
{
	for (const auto& Par : Jogadores) if (Par.Value && Par.Value->bDoGrupo && !Par.Value->bCaido) return true;
	return false;
}

FString ACardinalZona::NomeDe(const FString& Id) const
{
	if (Id == MeuId) return MeuApelido;
	const TObjectPtr<ACriatura>* O = Jogadores.Find(Id);
	return O && *O ? (*O)->Nome : FString(TEXT("Alguém"));
}

void ACardinalZona::EventoDoGrupo(const FString& Tipo, const FObj& E)
{
	const FString Quem = Txt(E, TEXT("jogador")), Por = Txt(E, TEXT("por"));
	const TObjectPtr<ACriatura>* Achado_ = Jogadores.Find(Quem);
	const ACriatura* O = Achado_ ? Achado_->Get() : nullptr;
	if (Tipo == TEXT("jogador_caiu") && O && O->bDoGrupo)
	{
		Registrar(O->Nome + TEXT(" caiu! Chegue perto e aperte E."), Perigo, EAba::Grupo);
		SomDaTela(TEXT("aviso"), 0.8f);
	}
	else if (Tipo == TEXT("reanimando") && Txt(E, TEXT("alvo")) == MeuId) Registrar(NomeDe(Quem) + TEXT(" segurou a sua mão."), Chama, EAba::Grupo);
	else if (Tipo == TEXT("reanimado"))
	{
		if (Quem != MeuId && Por != MeuId && !(O && O->bDoGrupo)) return;
		Registrar(Quem == MeuId ? FString(TEXT("Uma martelada, muito longe. A chama pegou de novo.")) : NomeDe(Quem) + TEXT(" está de pé."), Chama, EAba::Grupo);
		const FVector Onde = O ? O->Peito() : Eu ? Eu->GetActorLocation() : FVector::ZeroVector;
		if (Efeitos)
		{
			Efeitos->Faiscas(Onde, ETipoDeFaisca::Ouro, 40, 1.3f);
			Efeitos->Som(TEXT("bigorna"), Onde, 0.6f);
		}
	}
}
