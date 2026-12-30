#include "CardinalHud.h"
#include "Caravana.h"
#include "Cavaleiro.h"
#include "Criatura.h"
#include "Forja.h"
#include "Alquimia.h"
#include "Terras.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Fundo.h"
#include "Masmorra.h"
#include "Mestra.h"
#include "Mundo.h"
#include "Opcoes.h"
#include "Zona.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Fonts/SlateFontInfo.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "Framework/Application/SlateApplication.h"
#include "TextureResource.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	const FLinearColor Fundo(0.012f, 0.013f, 0.020f, 0.78f), FundoCheio(0.016f, 0.014f, 0.018f, 0.94f), Borda(0.55f, 0.36f, 0.12f, 0.9f),
		Claro(0.93f, 0.88f, 0.76f), Dourado(0.95f, 0.65f, 0.2f), Suave(0.58f, 0.52f, 0.43f), Celeste(0.3f, 0.65f, 1.f), Verdinho(0.25f, 0.85f, 0.4f);

	FLinearColor CorDe(const ACriatura* C)
	{
		return C->bContraVoce ? FLinearColor(1.f, 0.15f, 0.1f) : C->bPacifica ? FLinearColor(0.85f, 0.8f, 0.65f) : FLinearColor(1.f, 0.62f, 0.1f);
	}
}

// --- peças -------------------------------------------------------------------------------------------

ACardinalZona* ACardinalHud::Zona()
{
	if (!Guardada.IsValid())
		for (TActorIterator<ACardinalZona> It(GetWorld()); It; ++It) { Guardada = *It; break; }
	return Guardada.Get();
}

UTexture2D* ACardinalHud::Textura(FName Nome)
{
	if (const TObjectPtr<UTexture2D>* Achada = Texturas.Find(Nome)) return Achada->Get();
	const FString N = Nome.ToString();
	UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Cena/Icones/%s.%s"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Texturas.Add(Nome, T);
	return T;
}

void ACardinalHud::Imagem(FName Nome, float X, float Y, float L, float A, const FLinearColor& Cor, float Giro)
{
	if (UTexture2D* T = Textura(Nome)) DrawTexture(T, X, Y, L, A, 0.f, 0.f, 1.f, 1.f, Cor, BLEND_Translucent, 1.f, false, Giro, FVector2D(0.5, 0.5));
}

void ACardinalHud::Escrever(const FString& Texto, float X, float Y, float Tamanho, const FLinearColor& Cor, bool bCentro)
{
	if (!Fonte) Fonte = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Fonte)
	{
		// sem a Roboto: a fonte de sistema do motor, menos bonita, mas sempre presente
		FCanvasTextItem Reserva(FVector2D(X, Y), FText::FromString(Texto), GEngine->GetMediumFont(), Cor);
		Reserva.bCentreX = bCentro;
		Reserva.Scale = FVector2D(Tamanho * S / 16.0);
		Canvas->DrawItem(Reserva);
		return;
	}
	FCanvasTextItem T(FVector2D(X, Y), FText::FromString(Texto), FSlateFontInfo(Fonte.Get(), FMath::Max(6.f, Tamanho * S * 0.75f), FName("Bold")), Cor);
	T.bCentreX = bCentro;
	T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, Cor.A), FVector2D(1.5, 1.5));
	Canvas->DrawItem(T);
}

float ACardinalHud::Paragrafo(const FString& Texto, float X, float Y, float Largura, float Tamanho, const FLinearColor& Cor, bool bSoMedir)
{
	const int32 Cabem = FMath::Max(10, FMath::RoundToInt32(Largura / (Tamanho * S * 0.53f)));
	TArray<FString> Palavras;
	Texto.ParseIntoArray(Palavras, TEXT(" "));
	FString Linha;
	float Usada = 0.f;
	const float Passo = Tamanho * S * 1.32f;
	for (const FString& P : Palavras)
	{
		if (Linha.Len() > 0 && Linha.Len() + 1 + P.Len() > Cabem)
		{
			if (!bSoMedir) Escrever(Linha, X, Y + Usada, Tamanho, Cor);
			Usada += Passo;
			Linha.Empty();
		}
		Linha += (Linha.Len() > 0 ? FString(TEXT(" ")) : FString()) + P;
	}
	if (Linha.Len() > 0)
	{
		if (!bSoMedir) Escrever(Linha, X, Y + Usada, Tamanho, Cor);
		Usada += Passo;
	}
	return Usada;
}

void ACardinalHud::Caixa(float X, float Y, float L, float A)
{
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.35f), X + 6.f * S, Y + 8.f * S, L, A);
	DrawRect(Borda, X - 2.f * S, Y - 2.f * S, L + 4.f * S, A + 4.f * S);
	DrawRect(FundoCheio, X, Y, L, A);
	if (MouseEm(X, Y, L, A)) bMouseNoChat = false;
	// o que ficou embaixo de um painel não se clica
	Botoes.RemoveAll([X, Y, L, A](const FBotao& B) { return B.X + B.L / 2.f > X && B.X + B.L / 2.f < X + L && B.Y + B.A / 2.f > Y && B.Y + B.A / 2.f < Y + A; });
	Areas.Add({X, Y, L, A, nullptr});
}

void ACardinalHud::Medidor(float X, float Y, float L, float A, float Cheio, const FLinearColor& Cor)
{
	DrawRect(Borda, X - 2.f * S, Y - 2.f * S, L + 4.f * S, A + 4.f * S);
	DrawRect(FLinearColor(0.02f, 0.02f, 0.03f, 1.f), X, Y, L, A);
	DrawRect(Cor, X, Y, L * FMath::Clamp(Cheio, 0.f, 1.f), A);
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.12f), X, Y, L * FMath::Clamp(Cheio, 0.f, 1.f), A * 0.45f);
}

bool ACardinalHud::MouseEm(float X, float Y, float L, float A) const
{
	return MouseX >= X && MouseX <= X + L && MouseY >= Y && MouseY <= Y + A;
}

void ACardinalHud::Botao(const FString& Texto, float X, float Y, float L, float A, bool bDestaque, TFunction<void()> Faz)
{
	const bool bEmCima = MouseEm(X, Y, L, A);
	DrawRect(Borda, X - 1.5f * S, Y - 1.5f * S, L + 3.f * S, A + 3.f * S);
	FLinearColor Cor = bDestaque ? FLinearColor(0.06f, 0.26f, 0.09f) : FLinearColor(0.13f, 0.08f, 0.05f);
	if (bEmCima) Cor = bDestaque ? FLinearColor(0.10f, 0.42f, 0.15f) : FLinearColor(0.28f, 0.16f, 0.08f);
	DrawRect(Cor, X, Y, L, A);
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.07f), X, Y, L, A * 0.45f);
	Escrever(Texto, X + L / 2.f, Y + (A - 20.f * S) / 2.f, 16.f, Claro, true);
	Botoes.Add({X, Y, L, A, MoveTemp(Faz)});
}

bool ACardinalHud::Clicar(float X, float Y)
{
	const auto Dentro = [X, Y](const FBotao& B) { return X >= B.X && X <= B.X + B.L && Y >= B.Y && Y <= B.Y + B.A; };
	for (int32 i = Botoes.Num() - 1; i >= 0; --i)
		if (Dentro(Botoes[i]))
		{
			const TFunction<void()> Faz = Botoes[i].Faz;      // a ação pode redesenhar a lista
			Faz();
			return true;
		}
	for (const FBotao& B : Areas) if (Dentro(B)) return true;
	return false;
}

bool ACardinalHud::Cobre(float X, float Y) const
{
	const auto Dentro = [X, Y](const FBotao& B) { return X >= B.X && X <= B.X + B.L && Y >= B.Y && Y <= B.Y + B.A; };
	for (const FBotao& B : Botoes) if (Dentro(B)) return true;
	for (const FBotao& B : Areas) if (Dentro(B)) return true;
	return false;
}

// --- no mundo ------------------------------------------------------------------------------------------

void ACardinalHud::Placa(const ACriatura* C, const FLinearColor& Cor, bool bAlvo, bool bProcurada)
{
	if (!C || C->Morta()) return;
	const FVector P = Project(C->Topo(), false);
	if (P.Z <= 0.0) return;
	const APawn* Meu = GetOwningPawn();
	const double D = Meu ? FVector::Dist(Meu->GetActorLocation(), C->GetActorLocation()) : 0.0;
	if (D > 4500.0 && !bAlvo) return;
	const float L = (bAlvo ? 120.f : 84.f) * S, X = static_cast<float>(P.X), Y = static_cast<float>(P.Y);
	if (X > Canvas->SizeX - (LarguraDaMissao + 40.f) * S && Y < 354.f * S + FMath::Max(AltoDaJornada, 46.f * S)) return;      // o canto do minimapa e da missão é só deles
	Escrever(C->Nome + (C->bVoltando ? TEXT(" (voltando)") : C->bCaido ? TEXT(" (no chão)") : TEXT("")), X, Y - 24.f * S, bAlvo ? 18.f : 15.f, Cor, true);
	if (bProcurada) Imagem(TEXT("mp_alvo"), X - 9.f * S, Y - 46.f * S, 18.f * S, 18.f * S);      // conta para uma missão sua
	if (C->bMarcada || C->bPresa || C->bLenta) Escrever(C->bPresa ? TEXT("preso") : C->bLenta ? TEXT("com frio") : TEXT("marcado"), X, Y + 11.f * S, 13.f, FLinearColor(1.f, 0.82f, 0.4f), true);
	if (C->Vida < 0.999f || bAlvo) Medidor(X - L / 2.f, Y, L, 7.f * S, C->Vida, Cor);
}

void ACardinalHud::PlacaDaMestra(ACardinalZona* Z)
{
	const AMestra* M = Z->QuemAtende();
	if (!M) return;
	const FVector P = Project(M->Topo(), false);
	const APawn* Meu = GetOwningPawn();
	if (P.Z <= 0.0 || !Meu || FVector::Dist(Meu->GetActorLocation(), M->GetActorLocation()) > 6000.0) return;
	const float X = static_cast<float>(P.X), Y = static_cast<float>(P.Y);
	Escrever(TEXT("Mestra da Guilda"), X, Y, 17.f, FLinearColor(0.35f, 0.9f, 0.45f), true);
	// "?" quando há algo pronto para entregar; "!" quando você ainda não pegou nenhum contrato
	bool bPronto = false;
	const TArray<FObj> Meus = Lista(Z->Quadro, TEXT("meus"));
	for (const FObj& Um : Meus) bPronto |= Sim(Um, TEXT("pronto"));
	if (!bPronto && Meus.Num() > 0) return;
	const float Pulo = 5.f * S * FMath::Sin(static_cast<float>(GetWorld()->GetTimeSeconds()) * 3.f);
	Escrever(bPronto ? TEXT("?") : TEXT("!"), X, Y - 62.f * S + Pulo, 54.f, FLinearColor(1.f, 0.78f, 0.1f), true);
}

// --- barra, minimapa e contratos -------------------------------------------------------------------------

void ACardinalHud::Barra(ACardinalZona* Z, float W, float H)
{
	const float Agora = Z->Agora(), Lado = 78.f * S, Vao = 10.f * S, Y = H - Lado - 46.f * S;
	float X = W / 2.f - (Z->Barra.Num() * (Lado + Vao) - Vao) / 2.f;
	int32 Apontada = INDEX_NONE;
	if (Z->Barra.Num() > 0)
	{
		// o golpe comum: começa sem gastar habilidade nenhuma
		const bool bBatendo = !Z->AtacandoId.IsEmpty();
		const float AX = FMath::Max(8.f * S, X - Lado - Vao * 2.5f);
		DrawRect(bBatendo ? FLinearColor(0.30f, 0.07f, 0.03f, 0.92f) : FLinearColor(0.06f, 0.06f, 0.08f, 0.85f), AX, Y, Lado, Lado);
		Escrever(TEXT("F"), AX + 9.f * S, Y + 5.f * S, 16.f, Claro);
		Escrever(!bBatendo ? TEXT("Atacar") : Z->bAoAlcance ? TEXT("Atacando") : TEXT("Chegue"), AX + Lado / 2.f, Y + (bBatendo && !Z->bAoAlcance ? 27.f : 34.f) * S, 15.f, bBatendo ? FLinearColor::White : Claro, true);
		if (bBatendo && !Z->bAoAlcance) Escrever(TEXT("mais perto"), AX + Lado / 2.f, Y + 45.f * S, 14.f, FLinearColor::White, true);
		Botoes.Add({AX, Y, Lado, Lado, [Z]() { Z->Atacar(); }});
	}
	for (int32 i = 0; i < Z->Barra.Num(); ++i, X += Lado + Vao)
	{
		const FHabilidade& B = Z->Barra[i];
		const float* Pronto = Z->ProntoEm.Find(B.Id);
		const float Propria = Pronto ? FMath::Max(0.f, *Pronto - Agora) : 0.f, Global = FMath::Max(0.f, Z->RecargaGlobalAte - Agora);
		if (Textura(FName(*B.Id))) Imagem(FName(*B.Id), X, Y, Lado, Lado);
		else
		{
			DrawRect(FLinearColor(0.12f, 0.10f, 0.16f), X, Y, Lado, Lado);
			Escrever(B.Nome.Left(2), X + Lado / 2.f, Y + 22.f * S, 30.f, Claro, true);
		}
		const float Falta = Propria > 0.f && B.Recarga > 0.f ? Propria / B.Recarga : Global / 1.5f;
		if (Falta > 0.f) DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.72f), X + 4.f * S, Y + 4.f * S, Lado - 8.f * S, (Lado - 8.f * S) * FMath::Min(1.f, Falta));
		if (B.Custa > 0.f && Num(Z->Reserva, TEXT("valor")) < B.Custa) DrawRect(FLinearColor(0.05f, 0.06f, 0.16f, 0.62f), X + 4.f * S, Y + 4.f * S, Lado - 8.f * S, Lado - 8.f * S);
		if (Propria > 0.05f) Escrever(FString::Printf(TEXT("%.1f"), Propria), X + Lado / 2.f, Y + 25.f * S, 25.f, FLinearColor::White, true);
		Escrever(FString::FromInt((i + 1) % 10), X + 9.f * S, Y + 5.f * S, 16.f, Claro);
		if (MouseEm(X, Y, Lado, Lado)) Apontada = i;
		Botoes.Add({X, Y, Lado, Lado, [Z, i]() { Z->Usar(i); }});
	}
	if (!Z->ConjurandoId.IsEmpty() && Z->ConjuraAte > Z->ConjuraDe)
		Medidor(W / 2.f - 150.f * S, Y - 44.f * S, 300.f * S, 18.f * S, (Agora - Z->ConjuraDe) / (Z->ConjuraAte - Z->ConjuraDe), FLinearColor(0.95f, 0.6f, 0.1f));
	if (Z->Barra.IsValidIndex(Apontada))
	{
		const FHabilidade& B = Z->Barra[Apontada];
		const float L = 400.f * S, A = (82.f + (B.Texto.Len() / 46 + 1) * 19.f) * S, CX = W / 2.f - L / 2.f, CY = Y - A - 70.f * S;
		Caixa(CX, CY, L, A);
		Escrever(B.Nome, CX + 14.f * S, CY + 9.f * S, 20.f, Dourado);
		Escrever(FString::Printf(TEXT("Recarga de %.1f s  ·  "), B.Recarga) + (B.Conjuracao > 0.f ? FString::Printf(TEXT("conjura em %.1f s"), B.Conjuracao) : FString(TEXT("na hora"))), CX + 14.f * S, CY + 35.f * S, 14.f, Claro);
		Paragrafo(B.Texto, CX + 14.f * S, CY + 79.f * S, L - 28.f * S, 14.f, Claro);
		if (B.Custa > 0.f || B.Ganha > 0.f) Escrever(FString::Printf(TEXT("%s %.0f"), B.Custa > 0.f ? TEXT("gasta") : TEXT("junta"), B.Custa > 0.f ? B.Custa : B.Ganha), CX + L - 96.f * S, CY + 11.f * S, 15.f, FLinearColor(1.f, 0.62f, 0.25f));
		Escrever(B.Efeito == TEXT("defesa") || B.Efeito == TEXT("passo") || B.Efeito == TEXT("recuo") || B.Efeito == TEXT("guarda") || B.Efeito == TEXT("folego") ? FString(TEXT("Em você")) : B.Efeito == TEXT("coro") ? FString(TEXT("Todos em volta")) : B.DeGente() ? FString::Printf(TEXT("Em quem mais precisa, até %.0f m"), B.AlcanceMaximo) : B.AlcanceMinimo > 0.f ? FString::Printf(TEXT("Alcance de %.0f a %.0f m"), B.AlcanceMinimo, B.AlcanceMaximo)
			: FString::Printf(TEXT("Alcance de %.1f m"), B.AlcanceMaximo), CX + 14.f * S, CY + 55.f * S, 14.f, Suave);
	}
}

void ACardinalHud::Minimapa(ACardinalZona* Z, float W)
{
	const AJogador* Eu = Z->Voce();
	if (!Eu) return;
	constexpr float Metros = 30.f;                      // raio mostrado
	const float R = 112.f * S, CX = W - 146.f * S, CY = 146.f * S;
	const FVector Aqui = Eu->GetActorLocation();
	// no miolo do vale da vila há uma imagem dele, mais nítida; fora, a do Andar inteiro. O norte fica para cima (Y do Unreal cresce para o sul)
	const bool bNoVale = FMath::Abs(Aqui.X) < 5000.0 && FMath::Abs(Aqui.Y) < 5000.0;
	const auto Uv = [&Aqui, bNoVale](double MX, double MY)
	{
		const double PX = Aqui.X / 100.0 + MX, PY = Aqui.Y / 100.0 + MY;
		return bNoVale ? FVector2D((PX + 80.0) / 160.0, (PY + 80.0) / 160.0) : FVector2D((PX + 512.0) / 1024.0, (PY + 80.0) / 1024.0);
	};
	UTexture2D* T = Textura(bNoVale ? TEXT("mapa") : TEXT("mapa_terras"));
	const AMasmorra* Fundo_ = Z->Deposito();
	const AFundo* Salao = Z->Pedreira();
	const bool bNoSalao = Salao && Salao->Dentro(), bMasmorra = bNoSalao || (Fundo_ && Fundo_->Dentro());
	constexpr int32 Fatias = 40;
	for (int32 i = 0; i < Fatias; ++i)
	{
		const float A0 = 2.f * PI * i / Fatias, A1 = 2.f * PI * (i + 1) / Fatias;
		const FVector2D D0(FMath::Cos(A0), FMath::Sin(A0)), D1(FMath::Cos(A1), FMath::Sin(A1)), Centro(CX, CY);
		if (!bMasmorra && T && T->GetResource())
		{
			FCanvasTriangleItem Fatia(Centro, Centro + D0 * R, Centro + D1 * R, Uv(0.0, 0.0), Uv(D0.X * Metros, D0.Y * Metros), Uv(D1.X * Metros, D1.Y * Metros), T->GetResource());
			Canvas->DrawItem(Fatia);
		}
	}
	if (bMasmorra)
	{
		Imagem(TEXT("ponto"), CX - R, CY - R, 2.f * R, 2.f * R, FLinearColor(0.012f, 0.010f, 0.010f));
		// lá embaixo o mapa é a planta: cada sala cortada no quadrado que cabe no círculo
		const FVector2D Meu = Mundo::ParaServidor(Aqui);
		const double Cabe = Metros * 0.70;
		for (const FVector4& Sala : bNoSalao ? Salao->Salas : Fundo_->Salas)
		{
			const double X0 = FMath::Clamp(Sala.X - Meu.X, -Cabe, Cabe), X1 = FMath::Clamp(Sala.Z - Meu.X, -Cabe, Cabe);
			const double Z0 = FMath::Clamp(Sala.Y - Meu.Y, -Cabe, Cabe), Z1 = FMath::Clamp(Sala.W - Meu.Y, -Cabe, Cabe);
			if (X1 - X0 < 0.05 || Z1 - Z0 < 0.05) continue;
			const float K = R / Metros;
			DrawRect(FLinearColor(0.16f, 0.12f, 0.09f), CX + static_cast<float>(X0) * K, CY - static_cast<float>(Z1) * K, static_cast<float>(X1 - X0) * K, static_cast<float>(Z1 - Z0) * K);
		}
	}
	const auto Marcar = [&](const FVector& Onde, const FLinearColor& Cor, float Tamanho, bool bNaBorda)
	{
		FVector2D D((Onde.X - Aqui.X) / 100.0, (Onde.Y - Aqui.Y) / 100.0);
		const double Longe = D.Size(), Limite = Metros * 0.93;
		if (Longe > Limite)
		{
			if (!bNaBorda) return;
			D *= Limite / Longe;
		}
		const float Lado = Tamanho * S;
		Imagem(TEXT("ponto"), CX + static_cast<float>(D.X) / Metros * R - Lado / 2.f, CY + static_cast<float>(D.Y) / Metros * R - Lado / 2.f, Lado, Lado, Cor);
	};
	for (const auto& Par : Z->Todas()) if (Par.Value && !Par.Value->Morta()) Marcar(Par.Value->GetActorLocation(), CorDe(Par.Value), Par.Key == Z->Alvo ? 19.f : 14.f, Par.Key == Z->Alvo);
	for (const auto& Par : Z->Outros()) if (Par.Value) Marcar(Par.Value->GetActorLocation(), Par.Value->bCaido && Par.Value->bDoGrupo ? FLinearColor(1.f, 0.2f, 0.1f) : Par.Value->bDoGrupo ? Verdinho : Celeste, 16.f, Par.Value->bDoGrupo);
	if (const AMestra* M = Z->QuemAtende()) Marcar(M->GetActorLocation(), FLinearColor(1.f, 0.75f, 0.08f), 18.f, true);
	if (const AForja* F = Z->Oficina()) Marcar(F->Bigorna(), FLinearColor(1.f, 0.28f, 0.05f), 16.f, false);
	if (const ATerras* Tr = Z->AsTerras()) for (const FVeio& Vo : Tr->Veios()) Marcar(Vo.Onde, Vo.Nivel == TEXT("seco") ? FLinearColor(0.35f, 0.38f, 0.42f) : FLinearColor(0.6f, 0.75f, 1.f), 14.f, false);
	if (const AAlquimia* Alq = Z->Alquimista()) Marcar(Alq->Bancada(), FLinearColor(0.35f, 0.9f, 0.5f), 16.f, false);
	if (bNoSalao) Marcar(Salao->OndeSeSai(), FLinearColor(0.75f, 0.35f, 1.f), 16.f, true);
	else if (Fundo_) Marcar(bMasmorra ? Fundo_->OndeSeSai() : Fundo_->OndeSeEntra(), FLinearColor(0.75f, 0.35f, 1.f), 16.f, true);
	if (const ACavaleiro* D = Z->Cavaleiro(); D && D->bChamando) Marcar(D->Altar, FLinearColor(0.72f, 0.76f, 0.85f), 18.f, true);
	for (const FVestigio& V : Z->Vestigios) if (!V.bVisto) Marcar(V.Onde, FLinearColor(0.25f, 0.65f, 1.f), 13.f, false);
	if (const ACaravana* C = Z->NaEstrada(); C && C->bVisivel) Marcar(C->GetActorLocation(), C->Estado == TEXT("atacada") ? FLinearColor(1.f, 0.25f, 0.1f) : FLinearColor(0.85f, 0.62f, 0.35f), 18.f, true);
	if (!bMasmorra)
	{
		for (const FString& Id : Z->RegioesDasMissoes())
			if (const FRegiao* G = Z->Regiao(Id); G && FVector::Dist2D(G->Centro, Aqui) > G->Raio) Marcar(G->Centro, FLinearColor(1.f, 0.72f, 0.12f), 22.f, true);
		FVector DaJornada;
		float Largura = 0.f;
		if (Z->TemMarcaDaJornada(DaJornada, Largura) && FVector::Dist2D(DaJornada, Aqui) > Largura) Marcar(DaJornada, FLinearColor(1.f, 0.9f, 0.55f), 24.f, true);
		if (Z->bBandeira) Marcar(Z->Bandeira, FLinearColor(1.f, 0.12f, 0.06f), 19.f, true);
	}
	Imagem(TEXT("seta"), CX - 12.f * S, CY - 12.f * S, 24.f * S, 24.f * S, FLinearColor::White, static_cast<float>(Eu->GetActorRotation().Yaw) + 90.f);
	const float Aro = R * 2.f * 256.f / 220.f;
	Imagem(TEXT("moldura_mapa"), CX - Aro / 2.f, CY - Aro / 2.f, Aro, Aro);
	Escrever(Z->NomeDaZona, CX, CY + R + 22.f * S, 20.f, Dourado, true);
	Escrever(FString::Printf(TEXT("Dia %d"), Z->Dia), CX, CY + R + 46.f * S, 15.f, Claro, true);
	if (!Z->Selos.IsEmpty()) Escrever(Z->Selos, CX, CY + R + 66.f * S, 15.f, FLinearColor(1.f, 0.3f, 0.12f), true);
}

void ACardinalHud::Contratos(ACardinalZona* Z, float W, float Y)
{
	const TArray<FObj> Meus = Lista(Z->Quadro, TEXT("meus"));
	if (Meus.Num() == 0) return;
	const float X = W - (LarguraDaMissao + 20.f) * S;
	Escrever(TEXT("Contratos"), X, Y, 18.f, Dourado);
	Y += 27.f * S;
	for (const FObj& M : Meus)
	{
		const bool bPronto = Sim(M, TEXT("pronto"));
		Y += Paragrafo(Txt(M, TEXT("titulo")), X, Y, LarguraDaMissao * S, 16.f, Claro);
		Escrever(bPronto ? FString(TEXT("Pronto: volte à Mestra da Guilda")) : Txt(M, TEXT("tipo")) == TEXT("caca") ? FString::Printf(TEXT("%d de %d abatidos"), Int(M, TEXT("feitos")), Int(M, TEXT("total")))
			: FString(TEXT("Encomenda da forja")), X + 10.f * S, Y, 15.f, bPronto ? FLinearColor(0.3f, 0.85f, 0.35f) : Suave);
		const TArray<TSharedPtr<FJsonValue>>* Rs = nullptr;
		if (!bPronto && M->TryGetArrayField(TEXT("regioes"), Rs) && Rs)
		{
			const FRegiao* G = nullptr;                        // o campo mais perto em que esse bicho vive
			const FVector Aqui = Z->Voce() ? Z->Voce()->GetActorLocation() : FVector::ZeroVector;
			for (const TSharedPtr<FJsonValue>& Id : *Rs)
				if (const FRegiao* Uma = Z->Regiao(Id->AsString()); Uma && (!G || FVector::Dist2D(Uma->Centro, Aqui) < FVector::Dist2D(G->Centro, Aqui))) G = Uma;
			if (G)
			{
				Y += 19.f * S;
				Escrever(G->Nome, X + 10.f * S, Y, 15.f, FLinearColor(1.f, 0.72f, 0.12f));
			}
		}
		Y += 26.f * S;
	}
}

// --- painéis -----------------------------------------------------------------------------------------------

void ACardinalHud::Personagem(ACardinalZona* Z, float H)
{
	const float L = 600.f * S, A = 720.f * S, X = 36.f * S, Y = (H - A) / 2.f - 20.f * S, M = 26.f * S;
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const FObj P = Z->Perfil;
	if (!P.IsValid())
	{
		Escrever(TEXT("Carregando..."), X + M, Y + 80.f * S, 18.f, Suave);
		return;
	}
	float C = Y + 78.f * S;
	Escrever(Z->MeuApelido, X + M, C, 28.f, Dourado);
	C += 36.f * S;
	Escrever(Txt(P, TEXT("nome")), X + M, C, 18.f, Claro);
	C += 25.f * S;
	C += Paragrafo(Txt(P, TEXT("texto")), X + M, C, L - 2.f * M, 14.f, Suave) + 14.f * S;

	const FString Rotulos[] = {TEXT("Poder"), TEXT("Experiência"), TEXT("Vitórias"), TEXT("Quedas")};
	const FString Valores[] = {FString::Printf(TEXT("%.2f"), Num(P, TEXT("poder"))), FString::Printf(TEXT("%.1f"), Num(P, TEXT("xp"))),
		FString::FromInt(Int(P, TEXT("vitorias"))), FString::FromInt(Int(P, TEXT("derrotas")))};
	const float Coluna = (L - 2.f * M) / 4.f;
	for (int32 i = 0; i < 4; ++i)
	{
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.04f), X + M + i * Coluna, C, Coluna - 8.f * S, 62.f * S);
		Escrever(Valores[i], X + M + i * Coluna + Coluna / 2.f - 4.f * S, C + 7.f * S, 24.f, Claro, true);
		Escrever(Rotulos[i], X + M + i * Coluna + Coluna / 2.f - 4.f * S, C + 38.f * S, 13.f, Suave, true);
	}
	C += 76.f * S;
	Imagem(TEXT("moeda"), X + M, C, 30.f * S, 30.f * S);
	Escrever(FString::Printf(TEXT("%d moedas"), Int(P, TEXT("moedas"))), X + M + 40.f * S, C + 4.f * S, 19.f, Dourado);
	Escrever(TEXT("Só você vê estes números."), X + L - 220.f * S, C + 8.f * S, 13.f, Suave);
	C += 46.f * S;

	const TArray<FObj> Obras = Lista(P, TEXT("obras"));
	if (Obras.Num() > 0)
	{
		Escrever(TEXT("Obras da forja"), X + M, C, 20.f, Dourado);
		C += 30.f * S;
		for (int32 i = Obras.Num() - 1; i >= FMath::Max(0, Obras.Num() - 3); --i)
		{
			const FObj& U = Obras[i];
			Escrever(Txt(U, TEXT("titulo")) + (Sim(U, TEXT("trincou")) ? FString(TEXT("  ·  trincada")) : TEXT("  ·  ") + Txt(U, TEXT("qualidade")) + FString::Printf(TEXT(", nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota")))))
				+ (Sim(U, TEXT("entregue")) ? TEXT("  ·  entregue") : TEXT("")), X + M, C, 15.f, Claro);
			C += 23.f * S;
		}
		C += 12.f * S;
	}

	const int32 Guardados = Lista(P, TEXT("inventario")).Num();
	Botao(Guardados > 0 ? FString::Printf(TEXT("Abrir a bolsa: %d itens (B)"), Guardados) : FString(TEXT("Abrir a bolsa (B)")), X + M, C + 6.f * S, 300.f * S, 42.f * S, true, [Z]() { Z->AbrirBolsa(); });
	Botao(TEXT("As suas árvores (T)"), X + M + 312.f * S, C + 6.f * S, 220.f * S, 42.f * S, true, [Z]() { Z->AbrirArvores(); });
}

void ACardinalHud::Guilda(ACardinalZona* Z, float W, float H)
{
	const float L = 860.f * S, A = 860.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 10.f * S, M = 28.f * S;
	Caixa(X, Y, L, A);
	Escrever(TEXT("Guilda de Aventureiros"), X + M, Y + 18.f * S, 30.f, Dourado);
	Botao(TEXT("Fechar (E)"), X + L - 140.f * S, Y + 20.f * S, 112.f * S, 34.f * S, false, [Z]() { Z->Fechar(); });
	Botao(TEXT("Leilão e encomendas"), X + L - 400.f * S, Y + 20.f * S, 240.f * S, 34.f * S, true, [Z]() { Z->AbrirComercio(0); });
	const FObj Q = Z->Quadro;
	if (!Q.IsValid())
	{
		Escrever(TEXT("Consultando o quadro..."), X + M, Y + 80.f * S, 18.f, Suave);
		return;
	}
	float C = Y + 62.f * S;
	C += Paragrafo(TEXT("\"") + Txt(Q, TEXT("fala")) + TEXT("\""), X + M, C, L - 2.f * M, 17.f, FLinearColor(1.f, 0.8f, 0.52f)) + 12.f * S;
	Imagem(TEXT("moeda"), X + M, C, 30.f * S, 30.f * S);
	Escrever(FString::Printf(TEXT("%d moedas"), Int(Q, TEXT("moedas"))), X + M + 40.f * S, C + 4.f * S, 19.f, Claro);
	Escrever(Z->AvisoDaGuilda, X + M + 210.f * S, C + 6.f * S, 15.f, FLinearColor(0.4f, 0.75f, 1.f));
	C += 46.f * S;

	const FObj Saque = Sub(Q, TEXT("saque"));
	const int32 Itens = Int(Saque, TEXT("itens"));
	Escrever(Itens > 0 ? FString::Printf(TEXT("Mochila: %d itens. A Guilda paga %d moedas."), Itens, Int(Saque, TEXT("valor"))) : FString(TEXT("Mochila: sem saque para vender.")), X + M, C + 6.f * S, 16.f, Claro);
	if (Itens > 0) Botao(TEXT("Vender saque"), X + L - 178.f * S, C, 150.f * S, 34.f * S, true, [Z]() { Z->NaGuilda(TEXT("vender"), FString()); });
	C += 48.f * S;

	const auto Secao = [&](const TCHAR* Titulo)
	{
		DrawRect(FLinearColor(0.55f, 0.36f, 0.12f, 0.5f), X + M, C + 26.f * S, L - 2.f * M, 1.5f * S);
		Escrever(Titulo, X + M, C, 19.f, Dourado);
		C += 36.f * S;
	};
	const TArray<FObj> Meus = Lista(Q, TEXT("meus"));
	Secao(TEXT("Seus pedidos"));
	if (Meus.Num() == 0)
	{
		Escrever(TEXT("Nenhum ainda. Aceite um contrato abaixo."), X + M, C, 15.f, Suave);
		C += 30.f * S;
	}
	for (const FObj& P : Meus)
	{
		const FString Id = Txt(P, TEXT("id"));
		const bool bPronto = Sim(P, TEXT("pronto")), bCaca = Txt(P, TEXT("tipo")) == TEXT("caca");
		Escrever(Txt(P, TEXT("titulo")), X + M, C, 16.f, Claro);
		Escrever((bCaca ? FString::Printf(TEXT("%d de %d abatidos"), Int(P, TEXT("feitos")), Int(P, TEXT("total"))) : bPronto ? FString(TEXT("obra pronta para entregar"))
			: FString::Printf(TEXT("forje com nota %d ou mais"), Int(P, TEXT("total")))) + FString::Printf(TEXT("  ·  %d moedas"), Int(P, TEXT("recompensa"))), X + M, C + 21.f * S, 14.f, bPronto ? FLinearColor(0.3f, 0.85f, 0.35f) : Suave);
		if (bPronto) Botao(TEXT("Entregar"), X + L - 278.f * S, C + 3.f * S, 120.f * S, 34.f * S, true, [Z, Id]() { Z->NaGuilda(TEXT("entregar"), Id); });
		Botao(TEXT("Abandonar"), X + L - 148.f * S, C + 3.f * S, 120.f * S, 34.f * S, false, [Z, Id]() { Z->NaGuilda(TEXT("abandonar"), Id); });
		C += 50.f * S;
	}
	const auto Item = [&](const FObj& P, const FString& Titulo, const FString& Texto)
	{
		const FString Id = Txt(P, TEXT("id"));
		const bool bMeu = Meus.ContainsByPredicate([&Id](const FObj& U) { return Txt(U, TEXT("id")) == Id; });
		const bool bDa = Sim(P, TEXT("disponivel"));
		Escrever(Titulo, X + M, C, 16.f, Claro);
		Escrever(bDa ? Texto : Txt(P, TEXT("motivo")), X + M, C + 21.f * S, 13.f, Suave);
		Escrever(FString::Printf(TEXT("%d moedas"), Int(P, TEXT("recompensa"))), X + L - 250.f * S, C + 9.f * S, 16.f, Dourado);
		if (bMeu) Escrever(TEXT("aceito"), X + L - 88.f * S, C + 9.f * S, 15.f, Suave, true);
		else if (bDa) Botao(TEXT("Aceitar"), X + L - 148.f * S, C + 3.f * S, 120.f * S, 34.f * S, true, [Z, Id]() { Z->NaGuilda(TEXT("aceitar"), Id); });
		C += 50.f * S;
	};
	Secao(TEXT("Contratos de caça"));
	for (const FObj& P : Lista(Q, TEXT("contratos"))) Item(P, Txt(P, TEXT("titulo")) + TEXT("  ·  ") + Txt(P, TEXT("requisito")), Txt(P, TEXT("texto")));
	Secao(TEXT("Pedidos do mundo"));
	const TArray<FObj> Pedidos = Lista(Q, TEXT("pedidos"));
	if (Pedidos.Num() == 0) Escrever(TEXT("O quadro do mundo está vazio agora: os outros aventureiros atendem rápido."), X + M, C, 15.f, Suave);
	for (const FObj& P : Pedidos)
	{
		if (C > Y + A - 52.f * S) break;
		Item(P, Txt(P, TEXT("emissor")) + TEXT(": ") + Txt(P, TEXT("requisito")), Txt(P, TEXT("texto")).Left(88));
	}
}

void ACardinalHud::Abas(ACardinalZona* Z, float X, float Y, float L)
{
	const EPainel Aqui = Z->Painel;
	Botao(TEXT("Você (C)"), X + 22.f * S, Y + 20.f * S, 92.f * S, 36.f * S, Aqui == EPainel::Personagem, [Z, Aqui]() { if (Aqui != EPainel::Personagem) Z->AbrirPersonagem(); });
	Botao(TEXT("Bolsa (B)"), X + 119.f * S, Y + 20.f * S, 96.f * S, 36.f * S, Aqui == EPainel::Bolsa, [Z, Aqui]() { if (Aqui != EPainel::Bolsa) Z->AbrirBolsa(); });
	Botao(TEXT("Armas (K)"), X + 220.f * S, Y + 20.f * S, 98.f * S, 36.f * S, Aqui == EPainel::Armas, [Z, Aqui]() { if (Aqui != EPainel::Armas) Z->AbrirArmas(); });
	Botao(TEXT("Diário (J)"), X + 323.f * S, Y + 20.f * S, 98.f * S, 36.f * S, Aqui == EPainel::Diario, [Z, Aqui]() { if (Aqui != EPainel::Diario) Z->AbrirDiario(); });
	Botao(TEXT("Opções (O)"), X + 426.f * S, Y + 20.f * S, 104.f * S, 36.f * S, false, [Z]() { Z->AbrirOpcoes(); });
	Botao(TEXT("X"), X + L - 60.f * S, Y + 20.f * S, 36.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
}

void ACardinalHud::Diario(ACardinalZona* Z, float H)
{
	const float L = 600.f * S, A = 720.f * S, X = 36.f * S, Y = (H - A) / 2.f - 20.f * S, M = 26.f * S;
	Caixa(X, Y, L, A);
	Abas(Z, X, Y, L);
	const FObj D = Sub(Z->Perfil, TEXT("diario"));
	const TArray<FObj> Palavras = Lista(D, TEXT("palavras")), Lugares = Lista(D, TEXT("vestigios"));
	float C = Y + 78.f * S;
	if (Lugares.Num() == 0)
	{
		Escrever(TEXT("Páginas em branco"), X + M, C, 24.f, Dourado);
		Paragrafo(TEXT("O que você examinar pelo mundo fica anotado aqui. Procure o que brilha em azul: quase sempre é algo que os outros deixaram de ler."), X + M, C + 40.f * S, L - 2.f * M, 16.f, Claro);
		return;
	}
	if (Palavras.Num() > 0)
	{
		Escrever(TEXT("Palavras que ninguém usa mais"), X + M, C, 20.f, Dourado);
		C += 34.f * S;
		for (const FObj& P : Palavras)
		{
			Escrever(Txt(P, TEXT("palavra")), X + M, C, 21.f, FLinearColor(0.45f, 0.75f, 1.f));
			const float Alto = Paragrafo(Txt(P, TEXT("palpite")), X + M + 110.f * S, C + 3.f * S, L - 2.f * M - 110.f * S, 16.f, Claro);
			C += FMath::Max(30.f * S, Alto + 8.f * S);
		}
		C += 12.f * S;
	}
	Escrever(TEXT("Lugares"), X + M, C, 20.f, Dourado);
	C += 32.f * S;
	for (int32 i = Lugares.Num() - 1; i >= 0; --i)
	{
		const FObj& U = Lugares[i];
		if (C > Y + A - 50.f * S) break;
		Escrever(Txt(U, TEXT("nome")), X + M, C, 16.f, Claro);
		C += 22.f * S;
		// o texto inteiro só se couber; relendo no lugar, ele volta completo
		const FString Texto = Txt(U, TEXT("texto"));
		const bool bCabe = C < Y + A - 130.f * S;
		C += Paragrafo(bCabe ? Texto : Texto.Left(64) + TEXT("..."), X + M + 10.f * S, C, L - 2.f * M - 20.f * S, 13.f, Suave) + 8.f * S;
	}
}

void ACardinalHud::Vestigio(ACardinalZona* Z, float W, float H)
{
	const FObj V = Z->Achado;
	const FString Inscricao = Txt(V, TEXT("inscricao")), Revelacao = Txt(V, TEXT("revelacao"));
	const float L = 780.f * S, A = (Revelacao.IsEmpty() ? (Txt(V, TEXT("momento")) == TEXT("paz") ? 440.f : Inscricao.IsEmpty() ? 320.f : 400.f) : 560.f) * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 40.f * S;
	Caixa(X, Y, L, A);
	const bool bDaMasmorra = !Txt(V, TEXT("tipo")).IsEmpty();        // o fim da masmorra usa a mesma página, mas não vai para o diário
	const FString Momento = Txt(V, TEXT("momento"));
	Escrever(Momento == TEXT("paz") ? FString(TEXT("A dívida está paga")) : Momento == TEXT("venceu") ? FString(TEXT("A conta se fechou")) : Txt(V, TEXT("tipo")) == TEXT("guardiao_vencido") ? FString(Sim(V, TEXT("eco")) ? TEXT("O salão se lembra") : TEXT("O caminho para baixo")) : bDaMasmorra ? FString(TEXT("O depósito se cala")) : Txt(V, TEXT("nome")), W / 2.f, Y + 28.f * S, 30.f, Dourado, true);
	float C = Y + 84.f * S;
	C += Paragrafo(Txt(V, TEXT("texto")), X + M, C, L - 2.f * M, 19.f, Claro) + 22.f * S;
	if (!Inscricao.IsEmpty())
	{
		DrawRect(FLinearColor(0.3f, 0.6f, 1.f, 0.07f), X + M, C, L - 2.f * M, 66.f * S);
		const float Brilho = 0.75f + 0.25f * FMath::Sin(static_cast<float>(GetWorld()->GetTimeSeconds()) * 2.f);
		Escrever(Inscricao, W / 2.f, C + 12.f * S, 32.f, FLinearColor(0.45f * Brilho, 0.75f * Brilho, 1.f * Brilho), true);
		C += 88.f * S;
	}
	if (!Revelacao.IsEmpty()) Paragrafo(Revelacao, X + M, C, L - 2.f * M, 19.f, FLinearColor(1.f, 0.8f, 0.52f));
	if (!bDaMasmorra) Escrever(TEXT("Está no seu diário (J)"), X + M, Y + A - 44.f * S, 14.f, Suave);
	Botao(TEXT("Fechar (E)"), X + L - M - 120.f * S, Y + A - 54.f * S, 120.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
}

void ACardinalHud::Opcoes(ACardinalZona* Z, float W, float H)
{
	FOpcoes& O = FOpcoes::Minhas();
	const float L = 640.f * S, A = 824.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 34.f * S;
	Caixa(X, Y, L, A);
	Escrever(TEXT("Opções"), X + M, Y + 22.f * S, 30.f, Dourado);
	Botao(TEXT("Fechar (O)"), X + L - M - 120.f * S, Y + 24.f * S, 120.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
	float C = Y + 92.f * S;
	const auto Regua = [&](const TCHAR* Nome, float* Valor, float De, float Ate, float Passo)
	{
		Escrever(Nome, X + M, C + 8.f * S, 18.f, Claro);
		const float BX = X + L - M - 280.f * S;
		Botao(TEXT("-"), BX, C, 40.f * S, 36.f * S, false, [Z, Valor, De, Passo]() { *Valor = FMath::Max(De, *Valor - Passo); Z->OpcoesMudaram(); });
		Medidor(BX + 52.f * S, C + 10.f * S, 126.f * S, 16.f * S, (*Valor - De) / (Ate - De), FLinearColor(0.85f, 0.45f, 0.1f));
		Botao(TEXT("+"), BX + 190.f * S, C, 40.f * S, 36.f * S, false, [Z, Valor, Ate, Passo]() { *Valor = FMath::Min(Ate, *Valor + Passo); Z->OpcoesMudaram(); });
		Escrever(FString::Printf(TEXT("%d%%"), FMath::RoundToInt32(*Valor * 100.f)), BX + 258.f * S, C + 9.f * S, 16.f, Suave, true);
		C += 54.f * S;
	};
	const auto Chave = [&](const TCHAR* Nome, bool* Valor)
	{
		Escrever(Nome, X + M, C + 8.f * S, 18.f, Claro);
		Botao(*Valor ? TEXT("Ligado") : TEXT("Desligado"), X + L - M - 130.f * S, C, 130.f * S, 36.f * S, *Valor, [Z, Valor]() { *Valor = !*Valor; Z->OpcoesMudaram(); });
		C += 54.f * S;
	};
	Regua(TEXT("Volume"), &O.Volume, 0.f, 1.f, 0.1f);
	Regua(TEXT("Velocidade da câmera"), &O.Camera, 0.3f, 2.5f, 0.1f);
	Regua(TEXT("Tamanho da interface"), &O.Interface, 0.8f, 1.3f, 0.05f);
	Chave(TEXT("Inverter a câmera na vertical"), &O.bInverterY);
	Chave(TEXT("Tremor da câmera nos golpes"), &O.bTremor);
	Chave(TEXT("Dicas"), &O.bDicas);
	Escrever(TEXT("Janelas de missão"), X + M, C + 8.f * S, 18.f, Claro);
	static const TCHAR* Modos[] = {TEXT("No canto"), TEXT("No ar"), TEXT("Sem elas")};
	for (int32 i = 0; i < 3; ++i) Botao(Modos[i], X + L - M - (3 - i) * 102.f * S + 6.f * S, C, 96.f * S, 36.f * S, O.Janelas == i, [Z, i]() { FOpcoes::Minhas().Janelas = i; Z->OpcoesMudaram(); });
	C += 54.f * S;
	Chave(TEXT("Pessoas em proporção real (piloto)"), &O.bRealista);
	Chave(TEXT("Cobrir palavrões na conversa"), &O.bCobrir);
	Chave(TEXT("Mostrar quadros por segundo"), &O.bQuadros);
	Chave(TEXT("Ajudar a melhorar o mundo"), &O.bObserva);
	Escrever(TEXT("Conta por onde se anda, o que se caça e onde se cai. Sem nome, e só somado com o de outras pessoas."), X + M, C - 14.f * S, 13.f, Suave);
	Botao(TEXT("Trocar de personagem"), X + L - M - 220.f * S, Y + A - 60.f * S, 220.f * S, 36.f * S, true, [Z]() { Z->TrocarDePersonagem(); });
	Botao(TEXT("Ver as dicas de novo"), X + M, Y + A - 60.f * S, 210.f * S, 36.f * S, false, [Z]() { FOpcoes::Minhas().DicasVistas = 0; FOpcoes::Minhas().bDicas = true; Z->OpcoesMudaram(); });
}

void ACardinalHud::LetreiroDaForja(ACardinalZona* Z)
{
	const AForja* F = Z->Oficina();
	const APawn* Meu = GetOwningPawn();
	if (!F || !Meu || FVector::Dist(Meu->GetActorLocation(), F->Bigorna()) > 3000.0) return;
	const FVector P = Project(F->Bigorna() + FVector(0.0, 0.0, 225.0), false);
	if (P.Z > 0.0) Escrever(TEXT("Oficina"), static_cast<float>(P.X), static_cast<float>(P.Y), 16.f, FLinearColor(1.f, 0.55f, 0.2f), true);
}

void ACardinalHud::LetreiroDaAlquimia(ACardinalZona* Z)
{
	const AAlquimia* A = Z->Alquimista();
	const APawn* Meu = GetOwningPawn();
	if (!A || !Meu || FVector::Dist(Meu->GetActorLocation(), A->Bancada()) > 3000.0) return;
	const FVector P = Project(A->Bancada() + FVector(0.0, 0.0, 200.0), false);
	if (P.Z > 0.0) Escrever(TEXT("Alquimista"), static_cast<float>(P.X), static_cast<float>(P.Y), 16.f, FLinearColor(0.45f, 0.9f, 0.55f), true);
}

// --- tudo junto -------------------------------------------------------------------------------------------------

void ACardinalHud::DrawHUD()
{
	Super::DrawHUD();
	Botoes.Reset();
	Areas.Reset();
	bMouseNoChat = false;
	ACardinalZona* Z = Zona();
	if (!Canvas || !Z) return;
	const float W = Canvas->ClipX, H = Canvas->ClipY;
	S = H / 1080.f * FOpcoes::Minhas().Interface;
	const float T = GetWorld()->GetTimeSeconds();
	const APlayerController* Quem = GetOwningPlayerController();
	if (!Quem || !Quem->GetMousePosition(MouseX, MouseY)) MouseX = MouseY = -1.f;

	if (!Z->Aviso.IsEmpty())
	{
		DrawRect(FLinearColor(0.01f, 0.01f, 0.02f, 0.82f), 0.f, H * 0.36f, W, H * 0.2f);
		Escrever(TEXT("VELDRAVA"), W / 2.f, H * 0.39f, 58.f, Dourado, true);
		Escrever(Z->Aviso, W / 2.f, H * 0.485f, 24.f, Claro, true);
	}
	if (FOpcoes::Minhas().bQuadros)
	{
		// a média esconde engasgo: mostra também o pior quadro dos últimos segundos
		const float Dt = FMath::Max(0.0001f, static_cast<float>(FApp::GetDeltaTime()));
		// com outra janela na frente o editor se freia sozinho: esses quadros não contam, nem os primeiros depois da volta
		if (!FSlateApplication::Get().IsActive()) SemFocoEm = T;
		const bool bVale = T - SemFocoEm > 1.f;
		QuadroMedio = QuadroMedio <= 0.f ? Dt : FMath::Lerp(QuadroMedio, Dt, 0.05f);
		if (!bVale) QuadroPior = QuadroMedio = Dt;
		else if (Dt > QuadroPior || T - PiorEm > 6.f)
		{
			if (Dt > 0.1f) UE_LOG(LogTemp, Warning, TEXT("Cardinal: engasgo de %.0f ms"), Dt * 1000.f);
			QuadroPior = Dt;
			PiorEm = T;
		}
		int32 Gente = 1;
		for (const auto& Par : Z->Outros()) if (Par.Value) ++Gente;
		Escrever(FString::Printf(TEXT("%d quadros por segundo  ·  pior %d  ·  %d na cena"), FMath::RoundToInt32(1.f / QuadroMedio), FMath::RoundToInt32(1.f / QuadroPior), Gente), W / 2.f, H - 34.f * S, 15.f, FLinearColor(0.6f, 0.9f, 0.6f), true);
	}
	if (Z->bEscolhendo)
	{
		Caminhos(Z, W, H);
		return;
	}
	if (!Z->bAtivo) return;
	if (AForja* F = Z->Oficina(); F && F->Aberta())
	{
		Forja(F, Z, W, H);
		return;
	}
	if (AAlquimia* Alq = Z->Alquimista(); Alq && Alq->Aberta())
	{
		Alquimia(Alq, Z, W, H);
		return;
	}

	for (const auto& Par : Z->Todas())
		if (const ACriatura* C = Par.Value) Placa(C, CorDe(C), Par.Key == Z->Alvo, Z->Procurada(C->Monstro));
	for (const auto& Par : Z->Outros()) if (Par.Value) Placa(Par.Value, Par.Value->bCaido ? FLinearColor(1.f, 0.3f, 0.16f) : Par.Value->bDoGrupo ? Verdinho : Celeste, false);
	for (const auto& Par : Z->Outros()) if (Par.Value) Balao(Par.Value);
	PlacaDaMestra(Z);
	LetreiroDaForja(Z);
	LetreiroDaAlquimia(Z);
	PlacaDaInformante(Z);
	RumoDaMissao(Z, W, H);

	for (const FFlutuante& F : Z->Flutuantes)
	{
		const float Idade = T - F.Nasceu;
		const FVector P = Project(F.Onde + FVector(0.f, 0.f, Idade * 75.f), false);
		if (P.Z <= 0.0) continue;
		FLinearColor Cor = F.Cor;
		Cor.A = FMath::Clamp((1.4f - Idade) / 0.5f, 0.f, 1.f);
		Escrever(F.Texto, static_cast<float>(P.X), static_cast<float>(P.Y), F.Tamanho * (1.f + 0.5f * FMath::Max(0.f, 1.f - Idade / 0.15f)), Cor, true);
	}

	// apanhou: as bordas da tela avermelham por um instante
	if (const float Dor = Z->GravidadeDaFerida * (1.f - (T - Z->FeridoEm) / 0.45f); Dor > 0.f)
		for (int32 i = 0; i < 10; ++i)
		{
			const float E = (i + 1) * 13.f * S;
			const FLinearColor Cor(0.7f, 0.02f, 0.01f, 0.055f * Dor);
			DrawRect(Cor, 0.f, 0.f, W, E);
			DrawRect(Cor, 0.f, H - E, W, E);
			DrawRect(Cor, 0.f, E, E, H - 2.f * E);
			DrawRect(Cor, W - E, E, E, H - 2.f * E);
		}

	// você
	const float PremioY = Z->Reserva.IsValid() ? 117.f : 95.f, AltoDeVoce = (Z->Reserva.IsValid() ? 100.f : 84.f) + (ProximoPremio(Z, 0.f, true) ? 20.f : 0.f);
	DrawRect(Fundo, 24.f * S, 24.f * S, 320.f * S, AltoDeVoce * S);
	SobVoce = (24.f + AltoDeVoce) * S;
	ProximoPremio(Z, PremioY * S, false);
	ReservaDoCaminho(Z);
	Escrever(Z->MeuApelido, 40.f * S, 34.f * S, 21.f, Claro);
	MeuNivel(Z);
	Medidor(40.f * S, 70.f * S, 288.f * S, 20.f * S, Z->Vida / Z->VidaMaxima, FLinearColor(0.1f, 0.5f, 0.12f));
	Escrever(FString::Printf(TEXT("%d / %d"), FMath::RoundToInt32(Z->Vida), FMath::RoundToInt32(Z->VidaMaxima)), 184.f * S, 70.f * S, 16.f, FLinearColor::White, true);
	if (Z->LevantadasRestam >= 0 || Z->bForaDaLuta)             // luta de chefe: quantas quedas ainda dá para ser socorrido
	{
		const float PY = SobVoce + 6.f * S;
		SobVoce = PY + 28.f * S;
		const bool bAcabou = Z->bForaDaLuta, bUltima = !bAcabou && Z->LevantadasRestam == 0;
		DrawRect(Fundo, 24.f * S, PY, 320.f * S, 28.f * S);
		const FString Frase = bAcabou ? FString(TEXT("Fora da luta até ela acabar")) : bUltima ? FString(TEXT("Sem socorro: a próxima queda tira você")) : FString::Printf(TEXT("Socorros nesta luta: %d"), Z->LevantadasRestam);
		Escrever(Frase, 40.f * S, PY + 5.f * S, 15.f, bAcabou || bUltima ? FLinearColor(1.f, 0.5f, 0.35f) : Claro);
		if (!bAcabou) for (int32 k = 0; k < 2; ++k) DrawRect(k < Z->LevantadasRestam ? FLinearColor(1.f, 0.76f, 0.34f) : FLinearColor(1.f, 1.f, 1.f, 0.18f), 300.f * S + k * 22.f * S, PY + 9.f * S, 16.f * S, 10.f * S);
	}

	// alvo
	if (const ACriatura* A = Z->Criatura(Z->Alvo); A && !A->Morta())
	{
		const float X = W / 2.f - 190.f * S;
		DrawRect(Fundo, X, 24.f * S, 380.f * S, (A->GolpePesado > 0.f ? 112.f : 76.f) * S);
		Escrever(A->Nome, W / 2.f, 32.f * S, 21.f, A->bContraVoce ? FLinearColor(1.f, 0.3f, 0.2f) : Claro, true);
		Medidor(X + 16.f * S, 66.f * S, 348.f * S, 18.f * S, A->Vida, FLinearColor(0.6f, 0.06f, 0.05f));
		if (A->GolpePesado > 0.f)
		{
			Medidor(X + 16.f * S, 104.f * S, 348.f * S, 18.f * S, 1.f - A->GolpePesado / Z->DuracaoDoPesado, FLinearColor(0.95f, 0.45f, 0.05f));
			Escrever(TEXT("Golpe pesado: interrompa!"), W / 2.f, 103.f * S, 15.f, FLinearColor::White, true);
		}
	}

	if (const AMasmorra* D = Z->Deposito(); D && D->Dentro())
	{
		const FString Objetivo = D->Objetivo();
		const float Largo = (Objetivo.Len() * 10.6f + 50.f) * S, OY = 158.f * S;
		DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.62f), W / 2.f - Largo / 2.f, OY, Largo, 36.f * S);
		Escrever(Objetivo, W / 2.f, OY + 7.f * S, 18.f, D->Rachada() ? FLinearColor(1.f, 0.6f, 0.15f) : Claro, true);
	}
	NoFundo(Z, W, H);
	Letreiro(Z, W, H);
	MissaoNova(Z, W, H);
	Divida(Z, W, H);
	NaEstrada(Z, W);
	Aliados(Z);
	Convite(Z, W);
	Minimapa(Z, W);
	Contratos(Z, W, ChamadosEmCurso(Z, W, PassoDaJornada(Z, W, 354.f * S)));
	Janelas(Z, W, H);
	Barra(Z, W, H);

	Conversa(Z, W, H);
	if (T - Z->ErroEm < 2.f) Escrever(Z->Erro, W / 2.f, H * 0.24f, 24.f, FLinearColor(1.f, 0.25f, 0.15f), true);
	if (Z->bCaido) TelaDeQueda(Z, W, H);
	else if (!Z->Dica.IsEmpty())
	{
		const float Larga = (Z->Dica.Len() * 10.6f + 50.f) * S, DY = H - 206.f * S;
		DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.66f), W / 2.f - Larga / 2.f, DY, Larga, 38.f * S);
		DrawRect(Borda, W / 2.f - Larga / 2.f, DY + 38.f * S, Larga, 1.5f * S);
		Escrever(Z->Dica, W / 2.f, DY + 7.f * S, 19.f, Claro, true);
	}

	if (Z->Painel == EPainel::Personagem) Personagem(Z, H);
	else if (Z->Painel == EPainel::Diario) Diario(Z, H);
	else if (Z->Painel == EPainel::Guilda) Guilda(Z, W, H);
	else if (Z->Painel == EPainel::Vestigio) Vestigio(Z, W, H);
	else if (Z->Painel == EPainel::Opcoes) Opcoes(Z, W, H);
	else if (Z->Painel == EPainel::Grupo) Grupo(Z, W, H);
	else if (Z->Painel == EPainel::Armas) Armas(Z, H);
	else if (Z->Painel == EPainel::Bolsa) Bolsa(Z, H);
	else if (Z->Painel == EPainel::Mapa) Mapa(Z, W, H);
	else if (Z->Painel == EPainel::Fornalha) Fornalha(Z, W, H);
	else if (Z->Painel == EPainel::Casa) Casa(Z, W, H);
	else if (Z->Painel == EPainel::Comercio) Comercio(Z, W, H);
	else if (Z->Painel == EPainel::Informante) Informante(Z, W, H);
	else if (Z->Painel == EPainel::Pedreira) PainelDaPedreira(Z, W, H);
	else if (Z->Painel == EPainel::Arvores) Arvores(Z, W, H);
	if (Z->Painel != EPainel::Nenhum) SobreAJanela(Z, W, H);
}
