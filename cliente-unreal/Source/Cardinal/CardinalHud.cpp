#include "CardinalHud.h"
#include "Criatura.h"
#include "Zona.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Fonts/SlateFontInfo.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	const FLinearColor Fundo(0.012f, 0.013f, 0.020f, 0.78f), Borda(0.55f, 0.36f, 0.12f, 0.9f), Claro(0.93f, 0.88f, 0.76f);
}

ACardinalZona* ACardinalHud::Zona()
{
	if (!Guardada.IsValid())
		for (TActorIterator<ACardinalZona> It(GetWorld()); It; ++It) { Guardada = *It; break; }
	return Guardada.Get();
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

void ACardinalHud::Medidor(float X, float Y, float L, float A, float Cheio, const FLinearColor& Cor)
{
	DrawRect(Borda, X - 2.f * S, Y - 2.f * S, L + 4.f * S, A + 4.f * S);
	DrawRect(FLinearColor(0.02f, 0.02f, 0.03f, 1.f), X, Y, L, A);
	DrawRect(Cor, X, Y, L * FMath::Clamp(Cheio, 0.f, 1.f), A);
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.12f), X, Y, L * FMath::Clamp(Cheio, 0.f, 1.f), A * 0.45f);
}

void ACardinalHud::Placa(const ACriatura* C, const FLinearColor& Cor, bool bAlvo)
{
	if (!C || C->Morta()) return;
	const FVector P = Project(C->Topo(), false);
	if (P.Z <= 0.0) return;
	const APawn* Meu = GetOwningPawn();
	const double D = Meu ? FVector::Dist(Meu->GetActorLocation(), C->GetActorLocation()) : 0.0;
	if (D > 4500.0 && !bAlvo) return;
	const float L = (bAlvo ? 120.f : 84.f) * S, X = static_cast<float>(P.X), Y = static_cast<float>(P.Y);
	Escrever(C->Nome + (C->bVoltando ? TEXT(" (voltando)") : TEXT("")), X, Y - 24.f * S, bAlvo ? 18.f : 15.f, Cor, true);
	if (C->Vida < 0.999f || bAlvo) Medidor(X - L / 2.f, Y, L, 7.f * S, C->Vida, Cor);
}

void ACardinalHud::DrawHUD()
{
	Super::DrawHUD();
	ACardinalZona* Z = Zona();
	if (!Canvas || !Z) return;
	const float W = Canvas->ClipX, H = Canvas->ClipY;
	S = H / 1080.f;
	const float T = GetWorld()->GetTimeSeconds(), Agora = Z->Agora();

	if (!Z->Aviso.IsEmpty())
	{
		DrawRect(FLinearColor(0.01f, 0.01f, 0.02f, 0.82f), 0.f, H * 0.36f, W, H * 0.2f);
		Escrever(TEXT("VELDRAVA"), W / 2.f, H * 0.39f, 58.f, FLinearColor(0.95f, 0.65f, 0.2f), true);
		Escrever(Z->Aviso, W / 2.f, H * 0.485f, 24.f, Claro, true);
	}
	if (!Z->bAtivo) return;

	for (const auto& Par : Z->Todas())
		if (const ACriatura* C = Par.Value)
			Placa(C, C->bContraVoce ? FLinearColor(1.f, 0.15f, 0.1f) : C->bPacifica ? FLinearColor(0.85f, 0.8f, 0.65f) : FLinearColor(1.f, 0.62f, 0.1f), Par.Key == Z->Alvo);
	for (const auto& Par : Z->Outros()) Placa(Par.Value, FLinearColor(0.3f, 0.65f, 1.f), false);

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
	DrawRect(Fundo, 24.f * S, 24.f * S, 320.f * S, 84.f * S);
	Escrever(Z->MeuApelido, 40.f * S, 34.f * S, 21.f, Claro);
	Medidor(40.f * S, 70.f * S, 288.f * S, 20.f * S, Z->Vida / Z->VidaMaxima, FLinearColor(0.1f, 0.5f, 0.12f));
	Escrever(FString::Printf(TEXT("%d / %d"), FMath::RoundToInt32(Z->Vida), FMath::RoundToInt32(Z->VidaMaxima)), 184.f * S, 70.f * S, 16.f, FLinearColor::White, true);
	Escrever(Z->NomeDaZona, W - 250.f * S, 30.f * S, 24.f, FLinearColor(0.95f, 0.65f, 0.2f));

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

	// barra de habilidades
	const float Lado = 74.f * S, Vao = 10.f * S, Y = H - Lado - 46.f * S;
	float X = W / 2.f - (Z->Barra.Num() * (Lado + Vao) - Vao) / 2.f;
	for (int32 i = 0; i < Z->Barra.Num(); ++i, X += Lado + Vao)
	{
		const FHabilidade& B = Z->Barra[i];
		const float* Pronto = Z->ProntoEm.Find(B.Id);
		const float Propria = Pronto ? FMath::Max(0.f, *Pronto - Agora) : 0.f, Global = FMath::Max(0.f, Z->RecargaGlobalAte - Agora);
		DrawRect(Borda, X - 2.f * S, Y - 2.f * S, Lado + 4.f * S, Lado + 4.f * S);
		DrawRect(FLinearColor::MakeFromHSV8(static_cast<uint8>((i * 47 + 10) % 255), 170, 95), X, Y, Lado, Lado);
		FString Iniciais;
		TArray<FString> Palavras;
		B.Nome.ParseIntoArray(Palavras, TEXT(" "));
		for (const FString& P : Palavras) if (P.Len() > 2 && Iniciais.Len() < 2) Iniciais += P.Left(1);
		Escrever(Iniciais, X + Lado / 2.f, Y + 18.f * S, 30.f, Claro, true);
		const float Falta = Propria > 0.f && B.Recarga > 0.f ? Propria / B.Recarga : Global / 1.5f;
		if (Falta > 0.f) DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.68f), X, Y, Lado, Lado * FMath::Min(1.f, Falta));
		if (Propria > 0.05f) Escrever(FString::Printf(TEXT("%.1f"), Propria), X + Lado / 2.f, Y + 24.f * S, 24.f, FLinearColor::White, true);
		Escrever(FString::FromInt((i + 1) % 10), X + 5.f * S, Y + 2.f * S, 15.f, FLinearColor(0.95f, 0.65f, 0.2f));
		Escrever(B.Nome, X + Lado / 2.f, Y + Lado + 8.f * S, 11.f, Claro, true);
	}
	if (!Z->ConjurandoId.IsEmpty() && Z->ConjuraAte > Z->ConjuraDe)
		Medidor(W / 2.f - 150.f * S, Y - 44.f * S, 300.f * S, 18.f * S, (Agora - Z->ConjuraDe) / (Z->ConjuraAte - Z->ConjuraDe), FLinearColor(0.95f, 0.6f, 0.1f));

	// registro e avisos
	float L = H - 40.f * S;
	for (int32 i = Z->Registros.Num() - 1; i >= 0; --i)
	{
		FLinearColor Cor = Z->Registros[i].Cor;
		Cor.A = FMath::Clamp((22.f - (T - Z->Registros[i].Nasceu)) / 3.f, 0.f, 1.f);
		if (Cor.A < 0.02f) break;            // as mais antigas já sumiram
		L -= 24.f * S;
		Escrever(Z->Registros[i].Texto, 28.f * S, L, 16.f, Cor);
	}
	if (T - Z->ErroEm < 2.f) Escrever(Z->Erro, W / 2.f, H * 0.24f, 24.f, FLinearColor(1.f, 0.25f, 0.15f), true);
	if (Z->bCaido)
	{
		DrawRect(FLinearColor(0.25f, 0.f, 0.f, 0.25f), 0.f, 0.f, W, H);
		Escrever(FString::Printf(TEXT("Você caiu. De volta à vila em %d s"), FMath::CeilToInt32(Z->RenasceEm)), W / 2.f, H * 0.42f, 34.f, Claro, true);
	}
	else if (T < 25.f)
		Escrever(TEXT("WASD anda  ·  botão direito gira a câmera  ·  Tab escolhe o alvo  ·  1, 2, 3 atacam  ·  Espaço pula"), W / 2.f, H - 168.f * S, 17.f, Claro, true);
}
