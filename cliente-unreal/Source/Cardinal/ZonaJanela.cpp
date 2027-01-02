// As janelas de missão: o servidor diz qual chamado se abriu; aqui se guarda, se responde e se comemora.
#include "Zona.h"
#include "Leitura.h"
#include "Opcoes.h"

using namespace Leitura;

void ACardinalZona::ReceberJanela(const FObj& R)
{
	const FString Antes = Txt(Janela, TEXT("id"));
	Janela = Sub(R, TEXT("janela"));
	Chamados = Lista(R, TEXT("chamados"));
	const FString Agora_ = Txt(Janela, TEXT("id"));
	if (Agora_ != Respondida) Respondida.Empty();              // a resposta já chegou lá
	if (!Agora_.IsEmpty() && Agora_ != Antes)
	{
		JanelaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
		if (FOpcoes::Minhas().Janelas != 2) SomDaTela(TEXT("pagina"), 1.35f);
	}
}

bool ACardinalZona::JanelaAberta() const
{
	return Janela.IsValid() && FOpcoes::Minhas().Janelas != 2 && Painel == EPainel::Nenhum && !bCaido && Txt(Janela, TEXT("id")) != Respondida;
}

void ACardinalZona::ResponderJanela(bool bAceitar)
{
	if (!JanelaAberta()) return;
	const FString Id = Txt(Janela, TEXT("id")), Titulo = Txt(Janela, TEXT("titulo"));
	Respondida = Id;                                           // some já, sem esperar a rede
	PedirComChave(TEXT("/api/chamado"), TEXT(",\"id\":") + Aspas(Id) + (bAceitar ? TEXT(",\"aceitar\":true") : TEXT(",\"aceitar\":false")),
		[this, bAceitar, Titulo](const FObj& R)
		{
			Chamados = Lista(R, TEXT("chamados"));
			if (!bAceitar) return;
			Registrar(TEXT("Missão aceita: ") + Titulo + TEXT("."), FLinearColor(1.f, 0.82f, 0.45f));
			SomDaTela(TEXT("alvo"), 0.8f);
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); }, false);
}

void ACardinalZona::AbrirCumprida(const FString& Cabeca, const FString& Titulo, const FString& Texto, int32 Moedas)
{
	CumpridaCabeca = Cabeca;
	CumpridaTitulo = Titulo;
	CumpridaTexto = Texto;
	CumpridaMoedas = Moedas;
	CumpridaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
}

bool ACardinalZona::EventoDaJanela(const FString& Tipo, const FObj& E)
{
	if (Tipo != TEXT("chamado_cumprido")) return false;
	AbrirCumprida(TEXT("MISSÃO CUMPRIDA"), Txt(E, TEXT("titulo")), Txt(E, TEXT("texto")), Int(E, TEXT("moedas")));
	Registrar(FString::Printf(TEXT("%s: missão cumprida, %d moedas."), *Txt(E, TEXT("titulo")), Int(E, TEXT("moedas"))), FLinearColor(1.f, 0.82f, 0.45f));
	SomDaTela(TEXT("abate"), 1.1f);
	BuscarPerfil();
	return true;
}
