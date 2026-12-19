// A casa de leilões, as encomendas entre jogadores e a fundição. Quem decide preço, prazo e imposto é o servidor; aqui se pede e se mostra.
#include "Zona.h"
#include "Leitura.h"

using namespace Leitura;

namespace
{
	const FLinearColor CorDoComercio(1.f, 0.8f, 0.4f);
}

namespace
{
	/** Frase inteira e legível: o servidor às vezes manda "sem resposta" ou um texto sem ponto. */
	FString CmLegivel(const FString& Motivo)
	{
		FString T = Motivo.TrimStartAndEnd();
		if (T.IsEmpty() || T == TEXT("sem resposta"))
			return TEXT("A Guilda não respondeu a tempo. Veja se o servidor está ligado e tente de novo em instantes.");
		T = T.Left(1).ToUpper() + T.Mid(1);
		if (!T.EndsWith(TEXT(".")) && !T.EndsWith(TEXT("!")) && !T.EndsWith(TEXT("?"))) T += TEXT(".");
		return T;
	}
}

void ACardinalZona::AvisarNoComercio(const FString& Texto, bool bRuim)
{
	AvisoDoComercio = Texto;
	bAvisoRuim = bRuim;
	AvisoDoComercioEm = GetWorld()->GetTimeSeconds();
}

void ACardinalZona::NoComercio(const FString& Rota, const FString& Campos, TFunction<void(const TSharedPtr<FJsonObject>&)> Ao)
{
	if (bNoComercio)
	{
		// só o "ver" se guarda para depois: uma ação (lance, compra) perdida é melhor que repetida sem a pessoa ver
		if (Rota == TEXT("/api/leilao") || Rota == TEXT("/api/encomenda") || Rota == TEXT("/api/fundicao/ver"))
			RefazerDoComercio = [this, Rota, Campos, Ao]() { NoComercio(Rota, Campos, Ao); };
		return;
	}
	bNoComercio = true;
	bEsperandoComercio = true;
	if (Rota != TEXT("/api/leilao") && Rota != TEXT("/api/encomenda") && Rota != TEXT("/api/fundicao/ver")) AvisoDoComercio.Empty();   // ação nova: o aviso da anterior sai
	EsperandoComercioDesde = GetWorld()->GetTimeSeconds();
	const auto Seguir = [this]()
	{
		bNoComercio = false;
		bEsperandoComercio = false;
		if (TFunction<void()> Outro = MoveTemp(RefazerDoComercio)) { RefazerDoComercio = nullptr; Outro(); }
	};
	PedirComChave(Rota, Campos,
		[this, Ao, Seguir](const FObj& R)
		{
			if (const FObj P = Sub(R, TEXT("jogador")); P.IsValid()) Perfil = P;
			if (Ao) Ao(R);
			Seguir();
		},
		[this, Seguir](const FString& Motivo)
		{
			AvisarNoComercio(CmLegivel(Motivo), true);
			SomDaTela(TEXT("erro"));
			Seguir();
		});
}

void ACardinalZona::AbrirComercio(int32 Aba)
{
	if (Painel != EPainel::Comercio) PaginaDoLeilao = 0;
	Painel = EPainel::Comercio;
	SomDaTela(TEXT("pagina"), 0.8f);
	MudarAbaDoComercio(Aba);
}

void ACardinalZona::MudarAbaDoComercio(int32 Aba)
{
	AbaDoComercio = FMath::Clamp(Aba, 0, 2);
	if (AbaDoComercio == 0) NoLeilao(TEXT("ver"));
	else if (AbaDoComercio == 1) NasEncomendas(TEXT("ver"));
	else NoComercio(TEXT("/api/fundicao/ver"), FString(), [this](const FObj& R) { Fundicao = R; });
}

void ACardinalZona::PorNoLeilao(int32 Obra)
{
	ObraParaVender = Obra;
	AbrirComercio(0);
}

void ACardinalZona::NoLeilao(const FString& Acao, int32 Lote, int32 Valor)
{
	if (Acao == TEXT("ver"))
	{
		NoComercio(TEXT("/api/leilao"), FString::Printf(TEXT(",\"pagina\":%d,\"receita\":%s,\"raridade\":%s"), PaginaDoLeilao, *Aspas(FiltroDaPeca), *Aspas(FiltroDaRaridade)),
			[this](const FObj& R)
			{
				Leilao = R;
				PaginaDoLeilao = Int(R, TEXT("pagina"));
			});
		return;
	}
	FString Rota, Campos, Dito;
	if (Acao == TEXT("lance"))
	{
		Rota = TEXT("/api/leilao/lance");
		Campos = FString::Printf(TEXT(",\"lote\":%d,\"valor\":%d"), Lote, Valor);
		Dito = TEXT("Lance feito. Se alguém cobrir, as moedas voltam na hora.");
	}
	else if (Acao == TEXT("comprar"))
	{
		Rota = TEXT("/api/leilao/comprar");
		Campos = FString::Printf(TEXT(",\"lote\":%d"), Lote);
		Dito = TEXT("Comprada. A peça está na sua lista de obras.");
	}
	else if (Acao == TEXT("cancelar"))
	{
		Rota = TEXT("/api/leilao/cancelar");
		Campos = FString::Printf(TEXT(",\"lote\":%d"), Lote);
		Dito = TEXT("A peça voltou para as suas mãos.");
	}
	else if (Acao == TEXT("anunciar"))
	{
		Rota = TEXT("/api/leilao/anunciar");
		Campos = FString::Printf(TEXT(",\"obra\":%d,\"dias\":%d,\"compre_ja\":%s"), Lote, DiasDoLeilao, bCompreJa ? TEXT("true") : TEXT("false"));
		Dito = TEXT("A peça está no leilão. O preço é o da Guilda; você só escolhe o prazo.");
	}
	else return;
	NoComercio(Rota, Campos,
		[this, Acao, Dito](const FObj&)
		{
			if (Acao == TEXT("anunciar")) ObraParaVender = 0;
			Registrar(Dito, CorDoComercio);
			AvisarNoComercio(Dito, false);
			SomDaTela(TEXT("abate"), 0.9f);
			NoLeilao(TEXT("ver"));
		});
}

void ACardinalZona::PrecoDaEncomenda()
{
	// só pergunta, não muda nada no mundo: pode correr ao lado de outro pedido
	PedirComChave(TEXT("/api/encomenda/preco"),
		FString::Printf(TEXT(",\"receita\":%s,\"nota_min\":%d,\"raridade_min\":%s,\"reagentes\":%d"), *Aspas(EncReceita), EncNota, *Aspas(EncRaridade), EncReagentes),
		[this](const FObj& R)
		{
			EncPiso = Int(R, TEXT("piso"));
			EncTeto = Int(R, TEXT("teto"));
			EncOuro = FMath::Clamp(EncOuro <= 0 ? EncPiso : EncOuro, EncPiso, EncTeto);
		},
		[this](const FString& Motivo) { AvisarNoComercio(CmLegivel(Motivo), true); });
}

void ACardinalZona::NasEncomendas(const FString& Acao, int32 Id, int32 Obra)
{
	if (Acao == TEXT("ver"))
	{
		NoComercio(TEXT("/api/encomenda"), FString(),
			[this](const FObj& R)
			{
				Encomendas = R;
				if (EncPiso <= 0) PrecoDaEncomenda();
			});
		return;
	}
	FString Rota, Campos, Dito;
	if (Acao == TEXT("publicar"))
	{
		Rota = TEXT("/api/encomenda/publicar");
		Campos = FString::Printf(TEXT(",\"receita\":%s,\"nota_min\":%d,\"raridade_min\":%s,\"reagentes\":%d,\"ouro\":%d,\"reabrir\":true"),
			*Aspas(EncReceita), EncNota, *Aspas(EncRaridade), EncReagentes, EncOuro);
		if (!EncPara.IsEmpty()) Campos += TEXT(",\"para\":") + Aspas(EncPara);
		Dito = TEXT("Encomenda publicada. O ouro e o ferro ficam guardados até alguém entregar, ou voltam para você.");
	}
	else if (Acao == TEXT("aceitar"))
	{
		Rota = TEXT("/api/encomenda/aceitar");
		Campos = FString::Printf(TEXT(",\"id\":%d"), Id);
		Dito = TEXT("Aceita. Forje a peça e entregue em até sete dias.");
	}
	else if (Acao == TEXT("recusar"))
	{
		Rota = TEXT("/api/encomenda/recusar");
		Campos = FString::Printf(TEXT(",\"id\":%d"), Id);
		Dito = TEXT("Você recusou a encomenda.");
	}
	else if (Acao == TEXT("cancelar"))
	{
		Rota = TEXT("/api/encomenda/cancelar");
		Campos = FString::Printf(TEXT(",\"id\":%d"), Id);
		Dito = TEXT("Cancelada. O ouro e o ferro voltaram para você.");
	}
	else if (Acao == TEXT("entregar"))
	{
		Rota = TEXT("/api/encomenda/entregar");
		Campos = FString::Printf(TEXT(",\"id\":%d,\"obra\":%d"), Id, Obra);
		Dito = TEXT("Entregue. A Guilda pagou o combinado, menos o imposto.");
	}
	else return;
	NoComercio(Rota, Campos,
		[this, Dito](const FObj&)
		{
			Registrar(Dito, CorDoComercio);
			AvisarNoComercio(Dito, false);
			SomDaTela(TEXT("abate"), 0.9f);
			NasEncomendas(TEXT("ver"));
		});
}

void ACardinalZona::Fundir(const FString& Produto, int32 Vezes)
{
	NoComercio(TEXT("/api/fundicao"), FString::Printf(TEXT(",\"produto\":%s,\"vezes\":%d"), *Aspas(Produto), Vezes),
		[this, Vezes](const FObj& R)
		{
			const FString Dito = FString::Printf(TEXT("Você fundiu %d. O carvão custou %d moedas."), Vezes, Int(R, TEXT("carvao")));
			Registrar(Dito, CorDoComercio);
			AvisarNoComercio(Dito, false);
			SomDaTela(TEXT("bigorna"), 0.9f);
		});
}

void ACardinalZona::VenderLote(int32 Obra)
{
	NoComercio(TEXT("/api/obra/vender"), FString::Printf(TEXT(",\"obra\":%d"), Obra),
		[this](const FObj& R)
		{
			const FString Dito = FString::Printf(TEXT("A Guilda pagou %d moedas pela peça de lote."), Int(R, TEXT("moedas")));
			Registrar(Dito, CorDoComercio);
			AvisarNoComercio(Dito, false);
			SomDaTela(TEXT("abate"), 0.9f);
		});
}
