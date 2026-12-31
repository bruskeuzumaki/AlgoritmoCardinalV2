// A missão na tela: o que fazer agora em letra grande, quanto falta, e para onde ir.
#include "CardinalHud.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Zona.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

using namespace Leitura;

namespace
{
	const FLinearColor Papel(0.93f, 0.88f, 0.76f), Chama(1.f, 0.72f, 0.28f), Palido(0.72f, 0.67f, 0.57f);
	constexpr float TopoDoPainel = 354.f;
}

float ACardinalHud::PassoDaJornada(ACardinalZona* Z, float W, float Y)
{
	if (!Z->TemJornada())
	{
		AltoDaJornada = 0.f;
		return Y;
	}
	const float X = W - (LarguraDaMissao + 20.f) * S, L = LarguraDaMissao * S, Comeco = Y;
	// folhas e nomes de bicho passavam por trás do texto: o fundo tem a altura que ele ocupou no quadro anterior
	if (AltoDaJornada > 0.f) DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.50f), X - 14.f * S, Y - 10.f * S, L + 24.f * S, AltoDaJornada + 8.f * S);
	// a missão acabou de descer do meio da tela: o painel brilha um instante, para o olho achar onde ela foi parar
	const float Pousou = static_cast<float>(GetWorld()->GetTimeSeconds()) - Z->MissaoEm - ACardinalZona::MissaoFica;
	if (Pousou > 0.f && Pousou < 1.5f) DrawRect(FLinearColor(Chama.R, Chama.G, Chama.B, 0.28f * (1.f - Pousou / 1.5f)), X - 14.f * S, Y - 10.f * S, L + 24.f * S, AltoDaJornada + 8.f * S);
	// um ponto aceso para cada passo já dado: dá para ver que a jornada é curta
	const int32 Passo = Int(Z->Jornada, TEXT("passo")), Total = FMath::Min(Int(Z->Jornada, TEXT("total")), 20);
	for (int32 i = 0; i < Total; ++i) DrawRect(i < Passo - 1 ? Chama : i == Passo - 1 ? Papel : FLinearColor(1.f, 1.f, 1.f, 0.16f), X + i * 16.f * S, Y, 11.f * S, 4.f * S);
	Y += 13.f * S;
	// primeiro a tarefa, sem rodeio; a história vem depois. Um servidor de antes não manda a tarefa: fica o título do passo
	const FString Fazer = Txt(Z->Jornada, TEXT("fazer"));
	Y += Paragrafo(Fazer.IsEmpty() ? Txt(Z->Jornada, TEXT("titulo")) : Fazer, X, Y, L, 22.f, Chama) + 4.f * S;
	const int32 Feitos = Int(Z->Jornada, TEXT("feitos")), De = Int(Z->Jornada, TEXT("total_do_passo"));
	if (De > 1)
	{
		Medidor(X, Y + 3.f * S, 220.f * S, 12.f * S, static_cast<float>(Feitos) / De, Chama);
		if (De <= 20) Escrever(FString::Printf(TEXT("%d de %d"), Feitos, De), X + 234.f * S, Y - 3.f * S, 18.f, Papel);      // a estrada se mede pela barra
		Y += 24.f * S;
	}
	FVector Onde;
	float Raio = 0.f;
	if (const AJogador* Eu = Z->Voce(); Eu && Z->TemMarcaDaJornada(Onde, Raio))
	{
		const FVector Falta = Onde - Eu->GetActorLocation();
		const double Metros = FMath::Max(0.0, Falta.Size2D() - Raio) / 100.0;
		// o norte do mundo é o -Y daqui
		static const TCHAR* Lados[] = {TEXT("a leste"), TEXT("a nordeste"), TEXT("ao norte"), TEXT("a noroeste"), TEXT("a oeste"), TEXT("a sudoeste"), TEXT("ao sul"), TEXT("a sudeste")};
		const int32 Lado = (FMath::RoundToInt32(FMath::Atan2(-Falta.Y, Falta.X) / (PI / 4.0)) + 8) % 8;
		Escrever(Metros < 6.0 ? FString(Raio > 0.f ? TEXT("É aqui") : TEXT("Bem perto")) : FString::Printf(TEXT("%d m, %s"), FMath::RoundToInt32(Metros), Lados[Lado]), X, Y, 16.f, Papel);
		Y += 26.f * S;
	}
	// a pergunta em aberto: é por ela que se segue adiante
	if (const FString Pergunta = Txt(Z->Jornada, TEXT("pergunta")); !Pergunta.IsEmpty()) Y += SabeEFalta(FString(), Pergunta, X, Y, L);
	// com um chamado aberto no canto, a história cede o lugar para os contratos não ficarem atrás da janela
	if (!Z->JanelaAberta()) Y += Paragrafo(Txt(Z->Jornada, TEXT("texto")), X, Y, L, 15.f, Palido) + 4.f * S;
	AltoDaJornada = Y - Comeco;
	return Y + 14.f * S;
}

void ACardinalHud::MissaoNova(ACardinalZona* Z, float W, float H)
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), Idade = T - Z->MissaoEm;
	if (T < Z->AnuncioEm || Idade > ACardinalZona::MissaoFica || Z->Painel != EPainel::Nenhum || (!Z->Jornada.IsValid() && !Z->bAnunciaFim) || Z->EmLuta()) return;
	if (Z->LetreiroEm > Z->AnuncioEm) return;                   // outro letreiro chegou por cima: o painel já tem a tarefa
	if (Idade < 0.f)
	{
		// primeiro o que acabou, com o que o mundo diz disso
		const float Desde = T - Z->AnuncioEm, Brilho = FMath::Clamp(FMath::Min(Desde / 0.4f, -Idade / 0.4f), 0.f, 1.f), Largura = 760.f * S, FY = H * 0.215f;
		const float AltoDoDito = ParagrafoNoMeio(Z->Feito.Dito, 0.f, 0.f, Largura, 17.f, Papel, true);
		const float AltoDaTarefa = ParagrafoNoMeio(Z->Feito.Tarefa, 0.f, 0.f, Largura, 26.f, Papel, true);
		const FString Sabe = Z->Feito.Sabe.IsEmpty() ? FString() : TEXT("Você sabe: ") + Z->Feito.Sabe, Falta = Z->Feito.Falta.IsEmpty() ? FString() : TEXT("Falta saber: ") + Z->Feito.Falta;
		const float AltoDoSabe = Sabe.IsEmpty() ? 0.f : ParagrafoNoMeio(Sabe, 0.f, 0.f, Largura, 19.f, Papel, true) + 8.f * S;
		const float AltoDoFalta = Falta.IsEmpty() ? 0.f : ParagrafoNoMeio(Falta, 0.f, 0.f, Largura, 21.f, Papel, true) + 6.f * S;
		const float Largo = Largura + 60.f * S;
		DrawRect(FLinearColor(0.010f, 0.020f, 0.013f, 0.62f * Brilho), W / 2.f - Largo / 2.f, FY - 14.f * S, Largo, 58.f * S + AltoDaTarefa + AltoDoDito + AltoDoSabe + AltoDoFalta);
		Escrever(Z->Feito.Moedas > 0 ? FString::Printf(TEXT("Missão cumprida  ·  +%d moedas"), Z->Feito.Moedas) : FString(TEXT("Missão cumprida")), W / 2.f, FY, 19.f, FLinearColor(0.50f, 0.90f, 0.56f, Brilho), true);
		ParagrafoNoMeio(Z->Feito.Tarefa, W / 2.f, FY + 26.f * S, Largura, 26.f, FLinearColor(0.70f, 0.96f, 0.72f, Brilho));
		ParagrafoNoMeio(Z->Feito.Dito, W / 2.f, FY + 34.f * S + AltoDaTarefa, Largura, 17.f, FLinearColor(Papel.R, Papel.G, Papel.B, Brilho));
		const float SabeY = FY + 42.f * S + AltoDaTarefa + AltoDoDito;
		if (!Sabe.IsEmpty()) ParagrafoNoMeio(Sabe, W / 2.f, SabeY, Largura, 19.f, FLinearColor(0.70f, 0.96f, 0.72f, Brilho));
		if (!Falta.IsEmpty()) ParagrafoNoMeio(Falta, W / 2.f, SabeY + AltoDoSabe, Largura, 21.f, FLinearColor(0.45f, 0.78f, 1.f, Brilho));
		return;
	}
	if (!Z->bAnunciaNova) return;                               // cumpriu, e a próxima parte já tinha sido recusada
	constexpr float Desce = 0.6f;
	const float Entra = FMath::Clamp(Idade / 0.5f, 0.f, 1.f), Vai = Z->bAnunciaFim ? 0.f : FMath::Clamp((Idade - ACardinalZona::MissaoFica + Desce) / Desce, 0.f, 1.f), Suave_ = Vai * Vai * (3.f - 2.f * Vai);
	const float Meio = FMath::Lerp(W / 2.f, W - (LarguraDaMissao / 2.f + 20.f) * S, Suave_), Y = FMath::Lerp(H * 0.215f, TopoDoPainel * S, Suave_), Alfa = Entra * (1.f - 0.7f * Suave_) * (Z->bAnunciaFim ? FMath::Clamp((ACardinalZona::MissaoFica - Idade) / 0.8f, 0.f, 1.f) : 1.f);
	const FString Tarefa = Z->MissaoFazer.IsEmpty() ? Z->MissaoNome : Z->MissaoFazer;
	if (Vai <= 0.f)
	{
		const float Largo = FMath::Max(Z->MissaoNome.Len() * 24.f, Tarefa.Len() * 14.5f) + 90.f;
		DrawRect(FLinearColor(0.012f, 0.013f, 0.020f, 0.62f * Alfa), Meio - Largo / 2.f * S, Y - 14.f * S, Largo * S, 128.f * S);
		Escrever(Z->MissaoNome, Meio, Y, 44.f, FLinearColor(1.f, 0.86f, 0.55f, Alfa), true);
		DrawRect(FLinearColor(0.95f, 0.65f, 0.2f, 0.7f * Alfa), Meio - 130.f * S, Y + 60.f * S, 260.f * S, 2.f * S);
	}
	Escrever(Tarefa, Meio, Y + 70.f * S * (1.f - Suave_), FMath::Lerp(26.f, 18.f, Suave_), FLinearColor(0.96f, 0.92f, 0.82f, Alfa), true);
}

void ACardinalHud::RumoDaMissao(ACardinalZona* Z, float W, float H)
{
	FVector Onde;
	float Raio = 0.f;
	const AJogador* Eu = Z->Voce();
	const APlayerController* C = GetOwningPlayerController();
	if (!Eu || !C || !C->PlayerCameraManager || Z->Painel != EPainel::Nenhum || Z->bCaido || !Z->TemJornada() || !Z->TemMarcaDaJornada(Onde, Raio)) return;
	if (Z->LutandoNoCinzal()) return;                              // a seta apontaria o meio do campo, e não a loba
	// dentro do campo a marca larga já não ajuda: a seta passa a apontar o rastro mais perto que falta
	if (FVector::Dist2D(Onde, Eu->GetActorLocation()) <= Raio && Z->RastroQueFalta(Onde)) Raio = 0.f;
	const FVector Falta = Onde - Eu->GetActorLocation();
	const double Metros = FMath::Max(0.0, Falta.Size2D() - Raio) / 100.0;
	if (Metros < (Raio > 0.f ? 1.0 : 2.5)) return;              // já chegou: daqui em diante os olhos servem melhor
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (T - ChaoVistoEm > 0.5f && (FVector::Dist2D(Onde, AlvoDaMissao) > 50.0 || T - ChaoVistoEm > 5.f))
	{
		ChaoDaMissao = Mundo::NoChao(GetWorld(), Onde);
		AlvoDaMissao = Onde;
		ChaoVistoEm = T;
	}
	const FLinearColor Cor(1.f, 0.80f, 0.36f, 0.95f);
	const FString Longe = FString::Printf(TEXT("%d m"), FMath::RoundToInt32(Metros));
	const FVector P = Project(ChaoDaMissao + FVector(0.0, 0.0, 220.0), false);
	const float X = static_cast<float>(P.X), Y = static_cast<float>(P.Y) - 104.f * S;      // acima do nome e do sinal de quem estiver ali
	const bool bSobOPainel = X > W - (LarguraDaMissao + 60.f) * S && Y < TopoDoPainel * S + AltoDaJornada + 20.f * S;
	if (P.Z > 0.0 && X > 40.f * S && X < W - 40.f * S && Y > 150.f * S && Y < H - 190.f * S && !bSobOPainel)
	{
		const float Pulo = 5.f * S * FMath::Sin(T * 3.f);
		Imagem(TEXT("seta"), X - 20.f * S, Y - 20.f * S + Pulo, 40.f * S, 40.f * S, Cor, 180.f);
		Escrever(Longe, X, Y - 44.f * S, 17.f, Papel, true);
		return;
	}
	// fora da vista: para cima é em frente, para baixo é atrás, como numa bússola presa à câmera
	const double Rumo = FMath::DegreesToRadians(FMath::RadiansToDegrees(FMath::Atan2(Falta.Y, Falta.X)) - C->PlayerCameraManager->GetCameraRotation().Yaw);
	const float RX = FMath::Max(W * 0.5f - (LarguraDaMissao + 90.f) * S, 160.f * S), RY = H * 0.26f;
	const float SX = W / 2.f + RX * static_cast<float>(FMath::Sin(Rumo)), SY = H * 0.5f - RY * static_cast<float>(FMath::Cos(Rumo));
	Imagem(TEXT("seta"), SX - 23.f * S, SY - 23.f * S, 46.f * S, 46.f * S, Cor, static_cast<float>(FMath::RadiansToDegrees(Rumo)));
	Escrever(Longe, SX, SY > H * 0.5f ? SY - 48.f * S : SY + 26.f * S, 17.f, Papel, true);
}
