// A hora de decidir: o que se vê, e duas respostas do mesmo tamanho e da mesma cor. O jogo não diz qual é a certa.
#include "CardinalHud.h"
#include "Jogador.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

void ACardinalHud::EscolhaNoCinzal(ACardinalZona* Z, float W, float H)
{
	const FLinearColor Dito(1.f, 0.84f, 0.60f), Titulo(0.95f, 0.65f, 0.2f), Apagado(0.62f, 0.56f, 0.47f);
	const float L = 620.f * S, M = 28.f * S, Largo = L - 2.f * M, X = (W - L) / 2.f;
	const float Alto = Paragrafo(Z->EscolhaDito, 0.f, 0.f, Largo, 18.f, Dito, true);
	const float AltoDoSaber = SabeEFalta(Z->EscolhaSabe, Z->EscolhaFalta, 0.f, 0.f, Largo, true);
	const float A = 78.f * S + Alto + 14.f * S + AltoDoSaber + 160.f * S, Y = H * 0.56f - A / 2.f;      // um pouco abaixo do meio: ela continua à vista
	Caixa(X, Y, L, A);
	Escrever(TEXT("A loba manca"), X + M, Y + 18.f * S, 26.f, Titulo);
	Paragrafo(Z->EscolhaDito, X + M, Y + 62.f * S, Largo, 18.f, Dito);
	SabeEFalta(Z->EscolhaSabe, Z->EscolhaFalta, X + M, Y + 76.f * S + Alto, Largo);
	const float C = Y + A - 136.f * S;
	if (static_cast<float>(GetWorld()->GetTimeSeconds()) - Z->EscolhaEm < ACardinalZona::EscolhaEspera)
	{
		Escrever(TEXT("..."), X + L / 2.f, C + 38.f * S, 22.f, Apagado, true);
		return;
	}
	EscolhaDaConversa(TEXT("Guardar a espada"), FString(), X + M, C, Largo, false, [Z]() { Z->Decidir(TEXT("poupar")); });
	EscolhaDaConversa(TEXT("Terminar"), FString(), X + M, C + 58.f * S, Largo, false, [Z]() { Z->Decidir(TEXT("terminar")); });
}

float ACardinalHud::SabeEFalta(const FString& Sabe, const FString& Falta, float X, float Y, float Largura, bool bSoMedir)
{
	if (Sabe.IsEmpty() && Falta.IsEmpty()) return 0.f;
	const FLinearColor Certo(0.70f, 0.96f, 0.72f), Aberto(0.45f, 0.78f, 1.f), Rotulo(0.62f, 0.56f, 0.47f);
	float C = Y;
	const auto Linha = [&](const TCHAR* Nome, const FString& Texto, const FLinearColor& Cor)
	{
		if (Texto.IsEmpty()) return;
		if (!bSoMedir) Escrever(Nome, X, C, 14.f, Rotulo);
		C += 19.f * S;
		C += Paragrafo(Texto, X, C, Largura, 19.f, Cor, bSoMedir) + 8.f * S;
	};
	Linha(TEXT("Você sabe"), Sabe, Certo);
	Linha(TEXT("Falta saber"), Falta, Aberto);
	return C - Y;
}

namespace
{
	double Giro(const FVector2D& O, const FVector2D& A, const FVector2D& B) { return (A.X - O.X) * (B.Y - O.Y) - (A.Y - O.Y) * (B.X - O.X); }

	/** O menor laço que fecha todos os pontos, em ordem. */
	TArray<FVector2D> Laco(TArray<FVector2D> P)
	{
		if (P.Num() < 3) return P;
		P.Sort([](const FVector2D& A, const FVector2D& B) { return A.X < B.X || (A.X == B.X && A.Y < B.Y); });
		TArray<FVector2D> R;
		for (int32 Lado = 0; Lado < 2; ++Lado)
		{
			const int32 Base = R.Num();
			for (int32 i = 0; i < P.Num(); ++i)
			{
				const FVector2D& Q = Lado == 0 ? P[i] : P[P.Num() - 1 - i];
				while (R.Num() >= Base + 2 && Giro(R[R.Num() - 2], R[R.Num() - 1], Q) <= 0.0) R.RemoveAt(R.Num() - 1);
				R.Add(Q);
			}
			R.RemoveAt(R.Num() - 1);                              // a ponta é a primeira do outro lado
		}
		return R;
	}
}

void ACardinalHud::Tracejar(const FVector2D& De, const FVector2D& Ate, const FLinearColor& Cor, float Grossura, float& Andado)
{
	const float Traco = 12.f * S, Volta = 19.f * S, Tudo = static_cast<float>(FVector2D::Distance(De, Ate));
	if (Tudo < 0.01f || Tudo > 4000.f) return;                    // perto demais da câmera a conta estoura
	const FVector2D Rumo = (Ate - De) / Tudo;
	float Aqui = 0.f;
	while (Aqui < Tudo)
	{
		const float Fase = FMath::Fmod(Andado, Volta), Passo = FMath::Min(FMath::Max((Fase < Traco ? Traco : Volta) - Fase, 0.5f), Tudo - Aqui);
		if (Fase < Traco)
		{
			const FVector2D A = De + Rumo * Aqui, B = De + Rumo * (Aqui + Passo);
			DrawLine(static_cast<float>(A.X), static_cast<float>(A.Y), static_cast<float>(B.X), static_cast<float>(B.Y), Cor, Grossura);
		}
		Aqui += Passo;
		Andado += Passo;
	}
}

void ACardinalHud::Contornar(const TArray<FVector>& Pontos, bool bRoda, bool bPerto)
{
	TArray<FVector2D> Tela;
	TArray<bool> Vale;
	for (const FVector& Um : Pontos)
	{
		const FVector P = Project(Um, false);
		if (P.Z <= 0.0 && !bRoda) return;                          // metade atrás da câmera: não há contorno que preste
		Tela.Add(FVector2D(P.X, P.Y));
		Vale.Add(P.Z > 0.0);
	}
	if (!bRoda)
	{
		Tela = Laco(Tela);
		if (Tela.Num() < 3) return;
		FVector2D Meio = FVector2D::ZeroVector;
		for (const FVector2D& P : Tela) Meio += P;
		Meio /= static_cast<double>(Tela.Num());
		double Maior = 1.0;
		for (const FVector2D& P : Tela) Maior = FMath::Max(Maior, FVector2D::Distance(P, Meio));
		// folga em volta, e um tamanho mínimo: de longe, uma tira de couro teria três pontos
		const double Escala = FMath::Max((Maior + 9.0 * S) / Maior, 22.0 * S / Maior);
		for (FVector2D& P : Tela) P = Meio + (P - Meio) * Escala;
		Vale.Init(true, Tela.Num());
	}
	const FLinearColor Ouro = bPerto ? FLinearColor(1.f, 0.95f, 0.55f) : FLinearColor(1.f, 0.80f, 0.16f), Sombra(0.f, 0.f, 0.f, 0.55f);
	const float Comeca = static_cast<float>(FMath::Fmod(GetWorld()->GetTimeSeconds() * 12.0, 19.0)) * S;      // o traço anda devagar em volta
	for (int32 Mao = 0; Mao < 2; ++Mao)                           // uma sombra por baixo, para aparecer na cinza clara e na sombra
	{
		float Andado = 19.f * S - Comeca;
		for (int32 i = 0; i < Tela.Num(); ++i)
		{
			const int32 k = (i + 1) % Tela.Num();
			if (Vale[i] && Vale[k]) Tracejar(Tela[i], Tela[k], Mao == 0 ? Sombra : Ouro, (Mao == 0 ? 5.5f : bPerto ? 3.4f : 2.6f) * S, Andado);
		}
	}
}

void ACardinalHud::SinaisDoCinzal(ACardinalZona* Z)
{
	// o que a missão manda examinar tem nome na cena; de perto, diz a tecla
	const AJogador* Eu = Z->Voce();
	if (!Eu || Z->Painel != EPainel::Nenhum || Z->bCaido || Z->LutandoNoCinzal()) return;
	const FLinearColor Azul(0.45f, 0.78f, 1.f), Tecla(1.f, 0.90f, 0.62f);
	for (const FVestigio& Um : Z->Vestigios)
	{
		if (Um.bVisto || !ACardinalZona::EhDoCinzal(Um) || FVector::Dist2D(Um.Onde, Eu->GetActorLocation()) > 4500.0) continue;
		bool bRoda = false;
		if (const TArray<FVector>* Pontos = Z->ContornoDoCinzal(Um, bRoda)) Contornar(*Pontos, bRoda, Um.bAoAlcance);
		const FVector P = Project(Um.Onde + FVector(0.0, 0.0, 50.0), false);
		if (P.Z <= 0.0) continue;
		const float X = static_cast<float>(P.X), Y = static_cast<float>(P.Y);
		Escrever(Um.Nome, X, Y - 12.f * S, 18.f, Azul, true);
		if (Um.bAoAlcance) Escrever(TEXT("E   examinar"), X, Y + 12.f * S, 20.f, Tecla, true);
	}
}
