// A caixa de conversa: as linhas e as abas, escrever, ouvir, silenciar e denunciar. Quem filtra é o servidor; aqui nada chega sem ter passado por ele.
// A linha de escrever é do Slate, e não do HUD: só assim acento, colar e teclado de qualquer língua funcionam direito.
#include "Zona.h"
#include "Criatura.h"
#include "Leitura.h"
#include "Opcoes.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBox.h"

using namespace Leitura;

namespace
{
	constexpr int32 MaximoDeLetras = 180;
	const FLinearColor Calmo(0.75f, 0.72f, 0.65f), DePerto(0.62f, 0.82f, 1.f), DoGrupo_(0.45f, 0.92f, 0.55f), DoGrito(1.f, 0.50f, 0.32f), DoSussurro(1.f, 0.62f, 0.90f);
	constexpr int32 GuardaPorAba = 120;                         // o detalhe de uma luta longa não empurra a conversa para fora
	const TCHAR* Comandos = TEXT("/p perto, /g grupo, /b gritar, /s Nome sussurrar, /r responder");

	FString DicaDoCanal(const FString& Canal, const FString& Nome)
	{
		if (Canal == TEXT("grupo")) return TEXT("Para o grupo");
		if (Canal == TEXT("grito")) return TEXT("Um grito. Cuidado com quem mais escuta");
		if (Canal == TEXT("sussurro")) return TEXT("Só para ") + Nome;
		return TEXT("Para quem está perto");
	}

	FString NumaLinha(const FString& Texto)
	{
		FString Saida;
		for (int32 i = 0; i < Texto.Len() && Saida.Len() < MaximoDeLetras; ++i) Saida.AppendChar(Texto[i] < 32 ? TCHAR(' ') : Texto[i]);
		Saida.TrimStartAndEndInline();
		return Saida;
	}
}

EAba ACardinalZona::AbaAtual() const
{
	return static_cast<EAba>(FMath::Clamp(FOpcoes::Minhas().Aba, 0, static_cast<int32>(EAba::Quantas) - 1));
}

void ACardinalZona::Juntar(const FLinhaDoChat& Nova)
{
	Linhas.Add(Nova);
	Linhas.Last().Nasceu = static_cast<float>(GetWorld()->GetTimeSeconds());
	int32 Destas = 0;
	for (const FLinhaDoChat& L : Linhas) Destas += L.Aba == Nova.Aba && L.bDetalhe == Nova.bDetalhe ? 1 : 0;
	if (Destas > GuardaPorAba)
	{
		const int32 Velha = Linhas.IndexOfByPredicate([&Nova](const FLinhaDoChat& L) { return L.Aba == Nova.Aba && L.bDetalhe == Nova.bDetalhe; });
		if (Velha != INDEX_NONE) Linhas.RemoveAt(Velha);
	}
	const bool bRecolhido = FOpcoes::Minhas().bChatRecolhido;
	const bool bNaTela = Nova.Aparece(AbaAtual()) && !bRecolhido;
	if (bNaTela && Rolagem > 0) Rolar(1);                       // quem está lendo o que passou não é puxado para o fim
	if (bNaTela || Nova.bDetalhe || Nova.De == MeuId) return;
	if (Nova.Aba == EAba::Tudo) ++NovasPorAba[0];                // só mora em Tudo: é lá que se avisa
	for (int32 i = 1; i < static_cast<int32>(EAba::Quantas); ++i)
		if (Nova.Aparece(static_cast<EAba>(i)) && (bRecolhido || static_cast<EAba>(i) != AbaAtual())) ++NovasPorAba[i];
	if (Nova.Canal == TEXT("sussurro")) bSussurroNovo = true;
}

void ACardinalZona::EscolherAba(EAba Qual)
{
	FOpcoes& O = FOpcoes::Minhas();
	const EAba Antes = AbaAtual();
	bVozEscolhida = false;
	O.Aba = static_cast<int32>(Qual);
	O.bChatRecolhido = false;
	O.Guardar();
	Rolagem = 0;
	NovasPorAba[static_cast<int32>(Qual)] = 0;
	if (Qual == EAba::Tudo)                                      // Tudo mostra as outras, menos as notícias
		for (int32 i = 0; i < static_cast<int32>(EAba::Quantas); ++i) if (static_cast<EAba>(i) != EAba::Mundo) NovasPorAba[i] = 0;
	if (Qual == EAba::Tudo || Qual == EAba::Conversa) bSussurroNovo = false;
	// na aba do grupo se fala ao grupo; ao sair dela, volta-se à voz comum, para ninguém falar a quem não queria
	if (Qual == EAba::Grupo && Sub(MeuGrupo, TEXT("grupo")).IsValid()) Canal = TEXT("grupo");
	else if (Antes == EAba::Grupo && Qual != EAba::Grupo && Canal == TEXT("grupo")) Canal = TEXT("perto");
	SomDaTela(TEXT("alvo"), 1.1f);
}

void ACardinalZona::RecolherChat()
{
	FOpcoes& O = FOpcoes::Minhas();
	if (O.bChatRecolhido)
	{
		EscolherAba(AbaAtual());
		return;
	}
	O.bChatRecolhido = true;
	O.Guardar();
	SomDaTela(TEXT("alvo"), 0.8f);
}

void ACardinalZona::Rolar(int32 Quanto)
{
	int32 Tem = 0;
	for (const FLinhaDoChat& L : Linhas) Tem += L.Aparece(AbaAtual()) ? 1 : 0;
	Rolagem = FMath::Clamp(Rolagem + Quanto, 0, FMath::Max(0, Tem - 4));
}

void ACardinalZona::TrocarCanal()
{
	const bool bTemGrupo = Sub(MeuGrupo, TEXT("grupo")).IsValid();
	bVozEscolhida = true;
	if (Canal == TEXT("perto")) Canal = TEXT("grito");
	else if (Canal == TEXT("grito")) Canal = bTemGrupo ? TEXT("grupo") : SussurroPara.IsEmpty() ? TEXT("perto") : TEXT("sussurro");
	else if (Canal == TEXT("grupo") && !SussurroPara.IsEmpty()) Canal = TEXT("sussurro");
	else Canal = TEXT("perto");
}

void ACardinalZona::SussurrarPara(const FString& Id, const FString& Nome)
{
	bVozEscolhida = true;
	Canal = TEXT("sussurro");
	SussurroPara = Id;
	NomeDoSussurro = Nome;
	FalaAberta.Empty();
	QuererEscrever();
}

void ACardinalZona::AceitarSussurros(const FString& De)
{
	PedirComChave(TEXT("/api/conversa/sussurros"), TEXT(",\"de\":") + Aspas(De),
		[this](const FObj& R) { Sussurros = Txt(R, TEXT("sussurros")); },
		[this](const FString& Motivo) { MostrarErro(Motivo); }, false);
}

void ACardinalZona::EscreverNaConversa()
{
	UGameViewportClient* Visor = GetWorld() ? GetWorld()->GetGameViewport() : nullptr;
	APlayerController* C = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!Visor || !C || Escrita.IsValid()) return;
	const bool bTemGrupo = Sub(MeuGrupo, TEXT("grupo")).IsValid();
	if (Canal == TEXT("grupo") && !bTemGrupo) Canal = TEXT("perto");
	// com a aba do grupo aberta se fala ao grupo, mesmo que o jogo tenha acabado de abrir; só não se a pessoa escolheu outra voz
	if (bTemGrupo && !bVozEscolhida && AbaAtual() == EAba::Grupo) Canal = TEXT("grupo");
	ResponderA = QuemSussurrou;
	NomeDeResponder = NomeDeQuemSussurrou;
	if (Canal == TEXT("sussurro") && SussurroPara.IsEmpty()) Canal = TEXT("perto");
	C->FlushPressedKeys();                                     // quem corria para de correr: as teclas agora são letras
	const float Tamanho = FOpcoes::Minhas().Interface;
	TSharedPtr<SEditableTextBox> Linha;
	TSharedRef<SWidget> Tudo = SNew(SBox)
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(24.f * Tamanho, 0.f, 0.f, FundoDoChat * Tamanho))
		.Visibility(EVisibility::SelfHitTestInvisible)
		[
			SNew(SBox)
			.WidthOverride(476.f * Tamanho)
			[
				SAssignNew(Linha, SEditableTextBox)
				.HintText(FText::FromString(DicaDoCanal(Canal, NomeDoSussurro) + TEXT(".  / mostra as outras vozes")))
				.ClearKeyboardFocusOnCommit(false)
				.OnTextCommitted_UObject(this, &ACardinalZona::EscreveuNaConversa)
			]
		];
	Escrita = Tudo;
	Visor->AddViewportWidgetContent(Tudo, 50);
	FSlateApplication::Get().SetKeyboardFocus(Linha, EFocusCause::SetDirectly);
}

void ACardinalZona::EscreveuNaConversa(const FText& Texto, ETextCommit::Type Como)
{
	if (!Escrita.IsValid()) return;                            // fechar também avisa: uma vez basta
	const FString Dito = Como == ETextCommit::OnEnter ? NumaLinha(Texto.ToString()) : FString();
	FecharEscrita();
	if (!Dito.IsEmpty()) Dizer(Dito);
}

void ACardinalZona::FecharEscrita()
{
	if (!Escrita.IsValid()) return;
	const TSharedRef<SWidget> Antes = Escrita.ToSharedRef();
	Escrita.Reset();
	EscreveuEm = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.f;
	if (UGameViewportClient* Visor = GetWorld() ? GetWorld()->GetGameViewport() : nullptr) Visor->RemoveViewportWidgetContent(Antes);
	if (FSlateApplication::IsInitialized()) FSlateApplication::Get().SetAllUserFocusToGameViewport();
}

void ACardinalZona::EndPlay(const EEndPlayReason::Type Motivo)
{
	FecharEscrita();
	Super::EndPlay(Motivo);
}

bool ACardinalZona::Comando(FString& Dito)
{
	if (!Dito.StartsWith(TEXT("/"))) return false;
	FString Qual, Resto;
	if (!Dito.Split(TEXT(" "), &Qual, &Resto)) Qual = Dito;
	Qual = Qual.ToLower();
	Resto.TrimStartAndEndInline();
	bVozEscolhida = true;
	if (Qual == TEXT("/p") || Qual == TEXT("/perto")) Canal = TEXT("perto");
	else if (Qual == TEXT("/g") || Qual == TEXT("/grupo")) Canal = TEXT("grupo");
	else if (Qual == TEXT("/b") || Qual == TEXT("/grito")) Canal = TEXT("grito");
	else if (Qual == TEXT("/r"))
	{
		if (ResponderA.IsEmpty())
		{
			MostrarErro(TEXT("Ninguém sussurrou para você ainda"));
			return true;
		}
		Canal = TEXT("sussurro");
		SussurroPara = ResponderA;
		NomeDoSussurro = NomeDeResponder;
	}
	else if ((Qual == TEXT("/s") || Qual == TEXT("/sussurro")) && !Resto.IsEmpty())
	{
		// apelido pode ter espaço: vale o maior nome conhecido que caiba no começo; sem nenhum, a primeira palavra
		TSet<FString> Nomes;
		for (const auto& Par : Jogadores) if (Par.Value) Nomes.Add(Par.Value->Nome);
		for (const FObj& U : Lista(Sub(MeuGrupo, TEXT("grupo")), TEXT("membros"))) Nomes.Add(Txt(U, TEXT("apelido")));
		for (const FLinhaDoChat& L : Linhas) if (!L.Apelido.IsEmpty()) Nomes.Add(L.Apelido);
		FString Nome;
		for (const FString& N : Nomes)
			if (N.Len() > Nome.Len() && Resto.StartsWith(N) && (Resto.Len() == N.Len() || Resto[N.Len()] == TCHAR(' '))) Nome = N;
		if (Nome.IsEmpty() && !Resto.Split(TEXT(" "), &Nome, nullptr)) Nome = Resto;
		Canal = TEXT("sussurro");
		SussurroPara = NomeDoSussurro = Nome;
		Resto = Resto.Mid(Nome.Len()).TrimStartAndEnd();
	}
	else
	{
		MostrarErro(Comandos);
		return true;
	}
	Dito = Resto;
	return Dito.IsEmpty();                                     // só trocou de canal
}

void ACardinalZona::Dizer(const FString& Dito)
{
	FString Resto = Dito;
	if (Comando(Resto)) return;
	const bool bSussurro = Canal == TEXT("sussurro");
	PedirComChave(TEXT("/api/conversa"), TEXT(",\"canal\":") + Aspas(Canal) + (bSussurro ? TEXT(",\"para\":") + Aspas(SussurroPara) : FString()) + TEXT(",\"texto\":") + Aspas(Resto),
		[this](const FObj& R) { if (Int(R, TEXT("perto")) == 0) Registrar(TEXT("Ninguém por perto para ouvir."), Calmo, EAba::Conversa); },
		[this](const FString& Motivo) { MostrarErro(Motivo); }, false);
}

void ACardinalZona::Ouvir(const FObj& E)
{
	FLinhaDoChat F;
	F.De = Txt(E, TEXT("de"));
	F.Apelido = Txt(E, TEXT("apelido"));
	F.Texto = Txt(E, FOpcoes::Minhas().bCobrir ? TEXT("texto") : TEXT("cru"));
	F.Canal = Txt(E, TEXT("canal"));
	const bool bMinha = F.De == MeuId, bSussurro = F.Canal == TEXT("sussurro"), bGrupo = F.Canal == TEXT("grupo"), bGrito = F.Canal == TEXT("grito");
	F.Aba = bGrupo ? EAba::Grupo : EAba::Conversa;
	// o canal vai escrito, além da cor
	F.Cabeca = bSussurro ? (bMinha ? TEXT("Para ") + Txt(E, TEXT("com_nome")) + TEXT(":") : F.Apelido + TEXT(" sussurra:"))
		: bGrupo ? TEXT("[Grupo] ") + F.Apelido + TEXT(":") : bGrito ? F.Apelido + TEXT(" grita:") : F.Apelido + TEXT(":");
	F.Cor = bSussurro ? DoSussurro : bGrupo ? DoGrupo_ : bGrito ? DoGrito : DePerto;
	if (bSussurro && !bMinha)
	{
		QuemSussurrou = F.De;
		NomeDeQuemSussurrou = F.Apelido;
	}
	if (!bSussurro)                                            // sussurro não vira balão: quem olha a sua tela também não lê
		if (const TObjectPtr<ACriatura>* O = Jogadores.Find(F.De); O && *O)
		{
			(*O)->Fala = F.Texto;
			(*O)->FalaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
		}
	if (!bMinha) SomDaTela(TEXT("alvo"), bSussurro ? 1.8f : bGrupo ? 1.5f : 1.25f);
	Juntar(F);
}

void ACardinalZona::NaoOuvir(const FString& Id, const FString& Motivo)
{
	const FString Nome = NomeDaFala;
	FalaAberta.Empty();
	PedirComChave(Motivo.IsEmpty() ? TEXT("/api/conversa/silenciar") : TEXT("/api/conversa/denunciar"), TEXT(",\"id\":") + Aspas(Id) + (Motivo.IsEmpty() ? FString() : TEXT(",\"motivo\":") + Aspas(Motivo)),
		[this, Id, Nome, Motivo](const FObj& R)
		{
			Silenciados = Lista(R, TEXT("silenciados"));
			Linhas.RemoveAll([&Id](const FLinhaDoChat& F) { return F.De == Id; });
			Rolar(0);                                              // a rolagem conta linhas: com menos linhas, ela encurta
			if (const TObjectPtr<ACriatura>* O = Jogadores.Find(Id); O && *O) (*O)->Fala.Empty();
			Registrar(Motivo.IsEmpty() ? TEXT("Você não ouve mais ") + Nome + TEXT(". Dá para desfazer no painel do grupo (G).") : TEXT("Denúncia enviada, com a conversa junto. Você não ouve mais ") + Nome + TEXT("."), Calmo, EAba::Conversa);
		},
		[this](const FString& Erro_) { MostrarErro(Erro_); });
}

void ACardinalZona::VoltarAOuvir(const FString& Id)
{
	PedirComChave(TEXT("/api/conversa/silenciar"), Id.IsEmpty() ? FString() : TEXT(",\"silenciar\":false,\"id\":") + Aspas(Id),
		[this](const FObj& R)
		{
			Silenciados = Lista(R, TEXT("silenciados"));
			Sussurros = Txt(R, TEXT("sussurros"));
		},
		[](const FString&) {});
}
