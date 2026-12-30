// A caixa de conversa na tela: moldura, abas, histórico, o balão sobre quem falou, e o que fazer com quem incomoda.
#include "CardinalHud.h"
#include "Criatura.h"
#include "Opcoes.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

namespace
{
	const FLinearColor Papel(0.94f, 0.91f, 0.83f), Palido(0.62f, 0.58f, 0.50f), Dourada(0.86f, 0.62f, 0.28f), Rosa(1.f, 0.62f, 0.90f), DaMoldura(0.36f, 0.25f, 0.13f, 0.85f);
	const TCHAR* NomesDasAbas[] = {TEXT("Tudo"), TEXT("Conversa"), TEXT("Grupo"), TEXT("Combate"), TEXT("Mundo")};
	constexpr float FicaNoBalao = 7.f, FicaDePassagem = 7.f;

	FString NomeDoCanal(const ACardinalZona* Z)
	{
		return Z->Canal == TEXT("grupo") ? FString(TEXT("Grupo")) : Z->Canal == TEXT("grito") ? FString(TEXT("Grito")) : Z->Canal == TEXT("sussurro") ? TEXT("A ") + Z->NomeDoSussurro.Left(12) : FString(TEXT("Perto"));
	}
}

void ACardinalHud::Conversa(ACardinalZona* Z, float W, float H)
{
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), X = 24.f * S, L = 484.f * S, DaAba = 28.f * S, DoPe = 32.f * S;
	const bool bRecolhido = FOpcoes::Minhas().bChatRecolhido && !Z->Escrevendo();
	// com muitas habilidades a barra chega até aqui: a caixa sobe e deixa o lugar dela
	const float ComecoDaBarra = W / 2.f - (Z->Barra.Num() * 44.f + 103.f) * S;
	Z->FundoDoChat = Z->Barra.Num() > 0 && ComecoDaBarra < X + L + 8.f * S ? 136.f : 24.f;
	const float Fim = H - Z->FundoDoChat * S, A = (bRecolhido ? 28.f : 276.f) * S, Y = Fim - A;
	const EAba Atual = Z->AbaAtual();

	// em repouso é quase só o texto sobre o mundo; com o mouse em cima, ou ao escrever, a caixa aparece inteira
	const float Quer = Z->Escrevendo() || MouseEm(X, Y, L, A) ? 1.f : 0.f;
	FundoDaConversa = FMath::FInterpTo(FundoDaConversa, Quer, GetWorld()->GetDeltaSeconds(), 8.f);
	const float Forte = FundoDaConversa;
	const FLinearColor Beira(DaMoldura.R, DaMoldura.G, DaMoldura.B, DaMoldura.A * Forte);
	DrawRect(Beira, X - 2.f * S, Y - 2.f * S, L + 4.f * S, 2.f * S);
	DrawRect(Beira, X - 2.f * S, Fim, L + 4.f * S, 2.f * S);
	DrawRect(Beira, X - 2.f * S, Y, 2.f * S, A);
	DrawRect(Beira, X + L, Y, 2.f * S, A);
	DrawRect(FLinearColor(0.012f, 0.013f, 0.02f, FMath::Lerp(0.34f, 0.80f, Forte)), X, Y, L, A);
	Areas.Add({X, Y, L, A, nullptr});
	bMouseNoChat = !bRecolhido && MouseEm(X, Y, L, A);

	// abas: a escolhida tem o traço dourado; novidade mostra quantas
	constexpr int32 Quantas = static_cast<int32>(EAba::Quantas);
	const float LA = (L - DaAba) / Quantas;
	for (int32 i = 0; i < Quantas; ++i)
	{
		const float AX = X + i * LA;
		const bool bEsta = static_cast<int32>(Atual) == i && !bRecolhido, bEmCima = MouseEm(AX, Y, LA, DaAba);
		DrawRect(bEsta ? FLinearColor(0.20f, 0.12f, 0.06f, FMath::Lerp(0.40f, 0.95f, Forte)) : bEmCima ? FLinearColor(0.15f, 0.10f, 0.06f, 0.9f) : FLinearColor(0.05f, 0.04f, 0.04f, 0.8f * Forte), AX, Y, LA - 1.5f * S, DaAba);
		if (bEsta) DrawRect(Dourada, AX, Y + DaAba - 2.5f * S, LA - 1.5f * S, 2.5f * S);
		const int32 N = Z->NovasPorAba[i];
		Escrever(NomesDasAbas[i], AX + LA / 2.f - (N > 0 ? 9.f * S : 0.f), Y + 5.f * S, 15.f, bEsta ? Papel : N > 0 ? Dourada : Palido, true);
		if (N > 0)
		{
			const bool bSussurro = i == static_cast<int32>(EAba::Conversa) && Z->bSussurroNovo;
			DrawRect(bSussurro ? Rosa : Dourada, AX + LA - 25.f * S, Y + 6.f * S, 21.f * S, 16.f * S);
			Escrever(N > 99 ? FString(TEXT("99")) : FString::FromInt(N), AX + LA - 14.5f * S, Y + 6.f * S, 12.f, FLinearColor::White, true);
		}
		Botoes.Add({AX, Y, LA, DaAba, [Z, i]() { Z->EscolherAba(static_cast<EAba>(i)); }});
	}
	const float RX = X + L - DaAba;
	DrawRect(MouseEm(RX, Y, DaAba, DaAba) ? FLinearColor(0.28f, 0.16f, 0.08f) : FLinearColor(0.10f, 0.07f, 0.05f), RX, Y, DaAba, DaAba);
	Escrever(bRecolhido ? TEXT("+") : TEXT("-"), RX + DaAba / 2.f, Y + 3.f * S, 18.f, Papel, true);
	Botoes.Add({RX, Y, DaAba, DaAba, [Z]() { Z->RecolherChat(); }});

	// o que não está na aba aberta, mas não pode passar batido, aparece acima por uns segundos
	float Acima = Y - 8.f * S;
	int32 Passam = bRecolhido ? 5 : 3;
	for (int32 i = Z->Linhas.Num() - 1; i >= 0 && Passam > 0; --i)
	{
		const FLinhaDoChat& F = Z->Linhas[i];
		const float Some = FMath::Clamp((FicaDePassagem - (T - F.Nasceu)) / 1.5f, 0.f, 1.f);
		if (Some < 0.02f) break;
		if (F.bDetalhe || F.Aba == EAba::Mundo || (!bRecolhido && (F.Aparece(Atual) || !(F.Aba == EAba::Combate || F.Aba == EAba::Grupo || F.Canal == TEXT("sussurro"))))) continue;
		FLinearColor Cor = F.Cor;
		Cor.A = Some;
		const FString Inteira = F.Cabeca.IsEmpty() ? F.Texto : F.Cabeca + TEXT(" ") + F.Texto;
		Acima -= Paragrafo(Inteira, X, Acima, L, 16.f, Cor, true) + 3.f * S;
		Paragrafo(Inteira, X, Acima, L, 16.f, Cor);
		--Passam;
	}

	if (!bRecolhido)
	{
		const float Alto = Y + DaAba + 6.f * S, PX = X + 10.f * S, PL = L - 20.f * S;
		float PY = Fim - DoPe - 6.f * S;
		if (Z->Escrevendo())
		{
			// para quem vai, sempre à vista: a dica da linha some na primeira letra
			PY -= 22.f * S;
			Escrever(TEXT("Falando:  ") + NomeDoCanal(Z), PX, PY + 2.f * S, 15.f, Dourada);
		}
		int32 Pular = Z->Rolagem;
		bool bVazia = true;
		for (int32 i = Z->Linhas.Num() - 1; i >= 0; --i)
		{
			const FLinhaDoChat& F = Z->Linhas[i];
			if (!F.Aparece(Atual)) continue;
			bVazia = false;
			if (Pular-- > 0) continue;
			const bool bFala = !F.Cabeca.IsEmpty();
			const FString Inteira = bFala ? F.Cabeca + TEXT(" ") + F.Texto : F.Texto;
			const float Alta = Paragrafo(Inteira, PX, PY, PL, 15.f, F.Cor, true);
			if (PY - Alta < Alto) break;
			PY -= Alta + 2.f * S;
			Paragrafo(Inteira, PX, PY, PL, 15.f, bFala ? Papel : F.Cor);
			if (!bFala) continue;
			Escrever(F.Cabeca, PX, PY, 15.f, F.Cor);              // por cima: o começo tem a cor do canal
			if (F.De != Z->MeuIdPublico())
				Botoes.Add({PX, PY, (F.Cabeca.Len() + 1) * 8.f * S, 19.f * S, [Z, De = F.De, Nome = F.Apelido]()
				{
					Z->FalaAberta = Z->FalaAberta == De ? FString() : De;
					Z->NomeDaFala = Nome;
				}});
		}
		if (bVazia) Escrever(Atual == EAba::Grupo ? TEXT("Nada do grupo por aqui. G mostra quem está por perto.") : TEXT("Nada por aqui ainda."), PX, Alto + 4.f * S, 15.f, Palido);
		const float BY = Fim - DoPe + 2.f * S, BA = DoPe - 5.f * S;
		if (!Z->Escrevendo())
		{
			Botao(NomeDoCanal(Z), X + 3.f * S, BY, 128.f * S, BA, false, [Z]() { Z->TrocarCanal(); });
			Botao(TEXT("Escrever (Enter)"), X + 136.f * S, BY, 164.f * S, BA, true, [Z]() { Z->QuererEscrever(); });
			if (Z->Rolagem > 0) Botao(TEXT("Agora"), X + L - 148.f * S, BY, 72.f * S, BA, true, [Z]() { Z->Rolar(-100000); });
			Botao(TEXT("^"), X + L - 71.f * S, BY, 32.f * S, BA, false, [Z]() { Z->Rolar(3); });
			Botao(TEXT("v"), X + L - 35.f * S, BY, 32.f * S, BA, false, [Z]() { Z->Rolar(-3); });
		}
	}
	if (Z->FalaAberta.IsEmpty()) return;
	const float CX = 524.f * S, CY = H - 520.f * S, CL = 300.f * S;
	Caixa(CX, CY, CL, 304.f * S);
	Escrever(Z->NomeDaFala, CX + 16.f * S, CY + 12.f * S, 19.f, Papel);
	const FString Id = Z->FalaAberta;
	const FString NomeDele = Z->NomeDaFala;
	Botao(TEXT("Sussurrar"), CX + 16.f * S, CY + 46.f * S, 130.f * S, 34.f * S, true, [Z, Id, NomeDele]() { Z->SussurrarPara(Id, NomeDele); });
	Botao(TEXT("Convidar"), CX + 154.f * S, CY + 46.f * S, 130.f * S, 34.f * S, false, [Z, NomeDele]()
	{
		Z->FalaAberta.Empty();
		Z->NoGrupo(TEXT("convidar"), NomeDele);
	});
	Botao(TEXT("Não ouvir mais"), CX + 16.f * S, CY + 88.f * S, CL - 32.f * S, 34.f * S, true, [Z, Id]() { Z->NaoOuvir(Id, FString()); });
	Escrever(TEXT("Denunciar (a conversa vai junto):"), CX + 16.f * S, CY + 134.f * S, 14.f, Palido);
	static const TCHAR* Motivos[][2] = {{TEXT("Ofensa"), TEXT("ofensa")}, {TEXT("Assédio"), TEXT("assedio")}, {TEXT("Anúncio"), TEXT("anuncio")}, {TEXT("Dado pessoal"), TEXT("dado_pessoal")}};
	for (int32 i = 0; i < 4; ++i)
	{
		const FString Motivo = Motivos[i][1];
		Botao(Motivos[i][0], CX + (16.f + (i % 2) * 138.f) * S, CY + (158.f + (i / 2) * 42.f) * S, 130.f * S, 34.f * S, false, [Z, Id, Motivo]() { Z->NaoOuvir(Id, Motivo); });
	}
	Botao(TEXT("Deixar assim"), CX + 16.f * S, CY + 254.f * S, CL - 32.f * S, 34.f * S, false, [Z]() { Z->FalaAberta.Empty(); });
}

void ACardinalHud::Balao(const ACriatura* C)
{
	const float Idade = static_cast<float>(GetWorld()->GetTimeSeconds()) - C->FalaEm;
	const APawn* Meu = GetOwningPawn();
	if (C->Fala.IsEmpty() || Idade > FicaNoBalao || !Meu || FVector::Dist(Meu->GetActorLocation(), C->GetActorLocation()) > 3400.0) return;
	const FVector P = Project(C->Topo(), false);
	if (P.Z <= 0.0) return;
	const float Some = FMath::Clamp((FicaNoBalao - Idade) / 0.8f, 0.f, 1.f), L = FMath::Min(280.f, C->Fala.Len() * 8.6f + 12.f) * S;
	const float Alta = Paragrafo(C->Fala, 0.f, 0.f, L, 15.f, Papel, true), X = static_cast<float>(P.X) - L / 2.f, Y = static_cast<float>(P.Y) - 40.f * S - Alta;
	DrawRect(FLinearColor(0.02f, 0.02f, 0.03f, 0.72f * Some), X - 9.f * S, Y - 6.f * S, L + 18.f * S, Alta + 12.f * S);
	DrawRect(FLinearColor(1.f, 0.76f, 0.34f, 0.8f * Some), X - 9.f * S, Y + Alta + 6.f * S, L + 18.f * S, 1.5f * S);
	Paragrafo(C->Fala, X, Y, L, 15.f, FLinearColor(Papel.R, Papel.G, Papel.B, Some));
}
