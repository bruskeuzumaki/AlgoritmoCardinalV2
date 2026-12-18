// A conversa: escrever, ouvir, silenciar e denunciar. Quem filtra é o servidor; aqui nada chega sem ter passado por ele.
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
	const FLinearColor Calmo(0.75f, 0.72f, 0.65f);

	FString NumaLinha(const FString& Texto)
	{
		FString Saida;
		for (int32 i = 0; i < Texto.Len() && Saida.Len() < MaximoDeLetras; ++i) Saida.AppendChar(Texto[i] < 32 ? TCHAR(' ') : Texto[i]);
		Saida.TrimStartAndEndInline();
		return Saida;
	}
}

void ACardinalZona::EscreverNaConversa()
{
	UGameViewportClient* Visor = GetWorld() ? GetWorld()->GetGameViewport() : nullptr;
	APlayerController* C = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!Visor || !C || Escrita.IsValid()) return;
	if (bFalaNoGrupo && !Sub(MeuGrupo, TEXT("grupo")).IsValid()) bFalaNoGrupo = false;
	C->FlushPressedKeys();                                     // quem corria para de correr: as teclas agora são letras
	const float Tamanho = FOpcoes::Minhas().Interface;
	TSharedPtr<SEditableTextBox> Linha;
	TSharedRef<SWidget> Tudo = SNew(SBox)
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(24.f * Tamanho, 0.f, 0.f, 222.f * Tamanho))
		.Visibility(EVisibility::SelfHitTestInvisible)
		[
			SNew(SBox)
			.WidthOverride(460.f * Tamanho)
			[
				SAssignNew(Linha, SEditableTextBox)
				.HintText(FText::FromString(FString(bFalaNoGrupo ? TEXT("Para o grupo. Comece com /p para falar a quem está perto") : TEXT("Para quem está perto. Comece com /g para falar ao grupo"))))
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

void ACardinalZona::Dizer(const FString& Dito)
{
	FString Resto = Dito;
	if (Resto.StartsWith(TEXT("/g"))) bFalaNoGrupo = true;
	else if (Resto.StartsWith(TEXT("/p"))) bFalaNoGrupo = false;
	if (Resto.StartsWith(TEXT("/g")) || Resto.StartsWith(TEXT("/p"))) Resto = Resto.Mid(2).TrimStartAndEnd();
	if (Resto.IsEmpty()) return;                               // só trocou de canal
	PedirComChave(TEXT("/api/conversa"), TEXT(",\"canal\":") + Aspas(bFalaNoGrupo ? TEXT("grupo") : TEXT("perto")) + TEXT(",\"texto\":") + Aspas(Resto),
		[this](const FObj& R) { if (Int(R, TEXT("perto")) == 0) Registrar(TEXT("Ninguém por perto para ouvir."), Calmo); },
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::Ouvir(const FObj& E)
{
	FFala F;
	F.De = Txt(E, TEXT("de"));
	F.Apelido = Txt(E, TEXT("apelido"));
	F.Texto = Txt(E, FOpcoes::Minhas().bCobrir ? TEXT("texto") : TEXT("cru"));
	F.bGrupo = Txt(E, TEXT("canal")) == TEXT("grupo");
	F.Nasceu = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (const TObjectPtr<ACriatura>* O = Jogadores.Find(F.De); O && *O)
	{
		(*O)->Fala = F.Texto;
		(*O)->FalaEm = F.Nasceu;
	}
	if (F.De != MeuId) SomDaTela(TEXT("alvo"), F.bGrupo ? 1.5f : 1.25f);
	Falas.Add(F);
	if (Falas.Num() > 60) Falas.RemoveAt(0);
}

void ACardinalZona::NaoOuvir(const FString& Id, const FString& Motivo)
{
	const FString Nome = NomeDaFala;
	FalaAberta.Empty();
	PedirComChave(Motivo.IsEmpty() ? TEXT("/api/conversa/silenciar") : TEXT("/api/conversa/denunciar"), TEXT(",\"id\":") + Aspas(Id) + (Motivo.IsEmpty() ? FString() : TEXT(",\"motivo\":") + Aspas(Motivo)),
		[this, Id, Nome, Motivo](const FObj& R)
		{
			Silenciados = Lista(R, TEXT("silenciados"));
			Falas.RemoveAll([&Id](const FFala& F) { return F.De == Id; });
			if (const TObjectPtr<ACriatura>* O = Jogadores.Find(Id); O && *O) (*O)->Fala.Empty();
			Registrar(Motivo.IsEmpty() ? TEXT("Você não ouve mais ") + Nome + TEXT(". Dá para desfazer no painel do grupo (G).") : TEXT("Denúncia enviada, com a conversa junto. Você não ouve mais ") + Nome + TEXT("."), Calmo);
		},
		[this](const FString& Erro_) { MostrarErro(Erro_); });
}

void ACardinalZona::VoltarAOuvir(const FString& Id)
{
	PedirComChave(TEXT("/api/conversa/silenciar"), Id.IsEmpty() ? FString() : TEXT(",\"silenciar\":false,\"id\":") + Aspas(Id),
		[this](const FObj& R) { Silenciados = Lista(R, TEXT("silenciados")); },
		[](const FString&) {});
}
