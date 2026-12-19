// A bancada da forja na tela: escolher a peça, trabalhar o metal e ouvir o que o mestre ferreiro achou.
#include "CardinalHud.h"
#include "Forja.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor CorTexto(0.93f, 0.88f, 0.76f), CorTitulo(0.95f, 0.65f, 0.2f), CorFraca(0.58f, 0.52f, 0.43f);
}

void ACardinalHud::Forja(AForja* F, ACardinalZona* Z, float W, float H)
{
	DrawRect(FLinearColor(0.006f, 0.004f, 0.004f, 0.93f), 0.f, 0.f, W, H);
	Areas.Add({0.f, 0.f, W, H, nullptr});
	const float Q = FMath::Min(S, FMath::Min(W / 1480.f, H / 1010.f));       // cabe em telas estreitas e com a interface maior
	const float AntesS = S;
	S = Q;
	if (F->Estado == EForja::Escolha) ForjaEscolha(F, Z, W, H);
	else if (F->Estado == EForja::Bancada) ForjaBancada(F, W, H);
	else ForjaFim(F, W, H);
	S = AntesS;
}

void ACardinalHud::ForjaEscolha(AForja* F, ACardinalZona* Z, float W, float H)
{
	const float L = 900.f * S, A = 560.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 32.f * S;
	Caixa(X, Y, L, A);
	Escrever(TEXT("A oficina da vila"), X + M, Y + 22.f * S, 32.f, CorTitulo);
	Botao(TEXT("Sair (E)"), X + L - 140.f * S, Y + 24.f * S, 110.f * S, 34.f * S, false, [F]() { F->Fechar(); });
	float C = Y + 74.f * S;
	C += Paragrafo(TEXT("O fogo nunca apaga de todo aqui. Escolha a peça e o metal: você sopra o fole, bate e decide a hora do balde. A obra fica com você e pode atender encomendas da Guilda. Se precisar sair no meio, a peça espera por você, esfriando."), X + M, C, L - 2.f * M, 16.f, CorTexto);
	for (const FObj& P : Lista(Z->Quadro, TEXT("meus")))
		if (Txt(P, TEXT("tipo")) == TEXT("encomenda"))
			C += Paragrafo(TEXT("Encomenda: ") + Txt(P, TEXT("titulo")) + FString::Printf(TEXT(" (nota %d ou mais)"), Int(P, TEXT("total"))), X + M, C, L - 2.f * M, 15.f, FLinearColor(0.4f, 0.75f, 1.f));
	struct FEscolha { const TCHAR* Id; const TCHAR* Nome; const TCHAR* Nota; };
	const FEscolha Pecas[] = {{TEXT("ferradura"), TEXT("Ferradura"), TEXT("Só forma. Boa para começar.")}, {TEXT("faca"), TEXT("Faca"), TEXT("Pede têmpera e revenido.")}, {TEXT("espada_curta"), TEXT("Espada curta"), TEXT("Longa, e trinca fácil.")}};
	const FEscolha Metais[] = {{TEXT("ferro_bruto"), TEXT("Ferro bruto"), TEXT("Barato e teimoso.")}, {TEXT("ferro_refinado"), TEXT("Ferro refinado"), TEXT("Obedece melhor.")}, {TEXT("aco"), TEXT("Aço"), TEXT("Fica duro. Não perdoa.")}};
	const float Cada = (L - 2.f * M - 24.f * S) / 3.f;
	C = Y + 210.f * S;
	Escrever(TEXT("Peça"), X + M, C, 18.f, CorTitulo);
	for (int32 i = 0; i < 3; ++i)
	{
		const float BX = X + M + i * (Cada + 12.f * S);
		const FString Id = Pecas[i].Id;
		Botao(Pecas[i].Nome, BX, C + 28.f * S, Cada, 44.f * S, F->QualReceita == Id, [F, Id]() { F->Escolher(Id, FString()); });
		Escrever(Pecas[i].Nota, BX + Cada / 2.f, C + 78.f * S, 13.f, CorFraca, true);
	}
	C += 118.f * S;
	Escrever(TEXT("Metal"), X + M, C, 18.f, CorTitulo);
	for (int32 i = 0; i < 3; ++i)
	{
		const float BX = X + M + i * (Cada + 12.f * S);
		const FString Id = Metais[i].Id;
		Botao(Metais[i].Nome, BX, C + 28.f * S, Cada, 44.f * S, F->QualMaterial == Id, [F, Id]() { F->Escolher(FString(), Id); });
		Escrever(Metais[i].Nota, BX + Cada / 2.f, C + 78.f * S, 13.f, CorFraca, true);
	}
	Botao(TEXT("Acender a forja"), X + L - M - 240.f * S, Y + A - 74.f * S, 240.f * S, 48.f * S, true, [F]() { F->Acender(); });
	AvisoDaBancada(F->Problema, X + M, Y + A - 86.f * S, L - 2.f * M);
	if (F->Pedindo()) EsperaDaBancada(TEXT("A forja"), X, Y + 70.f * S, L, A - 70.f * S);
}

void ACardinalHud::ForjaBancada(AForja* F, float W, float H)
{
	const float L = 1400.f * S, A = 600.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 4.f * S, T = static_cast<float>(GetWorld()->GetTimeSeconds());
	F->TelaX = X;
	F->TelaY = Y;
	F->TelaEscala = S;
	const auto PX = [&](float I) { return X + I * S; };
	const auto PY = [&](float I) { return Y + I * S; };
	const FObj R = F->Retrato;

	Escrever(F->Titulo, W / 2.f, Y - 108.f * S, 30.f, CorTitulo, true);
	const bool bForja = F->NaForja(), bFogo = Txt(R, TEXT("onde")) == TEXT("fogo") && bForja;
	const FString Estado = bForja ? Txt(R, TEXT("cor")) : Sim(R, TEXT("trincou")) ? FString(TEXT("trincada")) : Sim(R, TEXT("revenida")) ? FString(TEXT("revenida")) : Sim(R, TEXT("temperada")) ? FString(TEXT("temperada")) : FString(TEXT("fria"));
	Escrever(FString::Printf(TEXT("%s   ·   fole %d%%   ·   %d golpes"), *Estado, FMath::RoundToInt32(Num(R, TEXT("fole")) * 100.0), Int(R, TEXT("golpes"))), W / 2.f, Y - 70.f * S, 15.f, CorFraca, true);
	Escrever(F->Guia(), W / 2.f, Y - 44.f * S, 18.f, CorTexto, true);

	DrawRect(FLinearColor(0.55f, 0.36f, 0.12f, 0.9f), X - 3.f * S, Y - 3.f * S, L + 6.f * S, A + 6.f * S);
	DrawRect(FLinearColor(0.02f, 0.014f, 0.012f), X, Y, L, A);
	Imagem(TEXT("bancada"), X, Y, L, A);

	// a fornalha respira com o fole
	const float Sopro = static_cast<float>(Num(R, TEXT("fole"))), Vivo = 0.45f + 0.75f * Sopro + 0.07f * FMath::Sin(T * 9.f) + 0.05f * FMath::Sin(T * 23.f);
	Imagem(TEXT("brilho"), PX(140.f - 190.f), PY(470.f - 190.f), 380.f * S, 380.f * S, FLinearColor(1.f, 0.25f, 0.04f, FMath::Clamp(0.55f * Vivo, 0.f, 1.f)));
	for (int32 i = 0; i < 7; ++i)
	{
		const float Fase = T * (2.1f + 0.3f * i) + i * 1.7f, Sobe = FMath::Frac(Fase * 0.45f), Lado = 56.f * (1.f - Sobe) * (0.6f + Vivo * 0.5f);
		Imagem(TEXT("brilho"), PX(84.f + i * 18.f - Lado / 2.f + 5.f * FMath::Sin(Fase * 2.f)), PY(505.f - Sobe * 130.f * Vivo - Lado / 2.f), Lado * S, Lado * S, FLinearColor(1.f, 0.5f - 0.3f * Sobe, 0.08f, 0.85f * (1.f - Sobe)));
	}

	// a peça: oito trechos, cada um com a sua espessura
	const FLinearColor Cor = F->CorDaPeca();
	const float Calor = static_cast<float>(Num(R, TEXT("incandescencia")));
	const float E = bFogo ? 0.25f : 1.f, X0 = bFogo ? 140.f - 300.f * E : AForja::PX0, Base = bFogo ? 512.f : AForja::PTopo + AForja::PAltura, Trecho = (AForja::PX1 - AForja::PX0) * E / 8.f;
	if (Calor > 0.02f) Imagem(TEXT("brilho"), PX(X0 - 120.f * E), PY(Base - 190.f * E), (8.f * Trecho + 240.f * E) * S, 320.f * E * S, FLinearColor(Cor.R, Cor.G, Cor.B, 0.55f * FMath::Min(1.f, Calor)));
	for (int32 i = 0; i < F->Perfil.Num(); ++i)
	{
		const float Alto = FMath::Max(2.f, F->Perfil[i] * AForja::PAltura * E), TX = X0 + i * Trecho;
		DrawRect(FLinearColor(0.01f, 0.008f, 0.01f), PX(TX) - 2.f * S, PY(Base - Alto) - 3.f * S, (Trecho + 1.f) * S + 4.f * S, Alto * S + 5.f * S);
		DrawRect(Cor, PX(TX), PY(Base - Alto), (Trecho + 1.f) * S, Alto * S);
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.16f), PX(TX), PY(Base - Alto), (Trecho + 1.f) * S, FMath::Min(6.f * E, Alto) * S);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.22f), PX(TX), PY(Base - Alto * 0.28f), (Trecho + 1.f) * S, Alto * 0.28f * S);
	}
	if (!bFogo)
		for (int32 i = 0; i < F->Alvo.Num(); ++i)
		{
			const bool bSobra = F->Perfil.IsValidIndex(i) && F->Perfil[i] - F->Alvo[i] > 0.03f;
			DrawRect(bSobra ? FLinearColor(1.f, 0.72f, 0.2f, 0.95f) : FLinearColor(0.25f, 0.9f, 0.35f, 0.9f), PX(X0 + i * Trecho) + 2.f * S, PY(Base - F->Alvo[i] * AForja::PAltura) - 1.5f * S, Trecho * S - 4.f * S, 3.f * S);
		}

	for (const FFagulha& G : F->Fagulhas)
	{
		const float K = G.Resta / G.Dura, Lado = (5.f + 9.f * K) * S;
		Imagem(TEXT("brilho"), PX(G.X) - Lado, PY(G.Y) - Lado, Lado * 2.f, Lado * 2.f, FLinearColor(1.f, 0.45f + 0.4f * K, 0.15f, K));
	}

	// martelo no mouse, ou erguido sobre a mira enquanto Espaço carrega
	if (F->NaBigorna() || !bForja)
	{
		const float Carga = F->Carga();
		float MX = MouseX, MY = FMath::Min(MouseY, PY(AForja::PTopo));
		if (Carga >= 0.f || F->Martelo > 0.f)
		{
			MX = PX(AForja::PX0 + F->XDaTecla * (AForja::PX1 - AForja::PX0));
			MY = PY(AForja::PTopo) - (Carga >= 0.f ? 190.f * Carga : 0.f) * S;
		}
		const bool bDentro = MX > X && MX < X + L && MouseY > Y && MouseY < Y + A;
		if (bDentro || Carga >= 0.f || F->Martelo > 0.f) Imagem(TEXT("martelo"), MX - 64.f * S, MY - 124.f * S, 128.f * S, 128.f * S, bForja ? FLinearColor::White : FLinearColor(0.72f, 0.58f, 0.42f));
		if (F->NaBigorna())
		{
			const float KX = PX(AForja::PX0 + F->XDaTecla * (AForja::PX1 - AForja::PX0));
			DrawRect(FLinearColor(1.f, 0.85f, 0.5f, 0.35f), KX - 1.f * S, PY(AForja::PTopo - 26.f), 2.f * S, (AForja::PAltura + 36.f) * S);
			Imagem(TEXT("seta"), KX - 11.f * S, PY(AForja::PTopo + AForja::PAltura + 14.f), 22.f * S, 22.f * S, CorTitulo);
			if (Carga >= 0.f) Medidor(KX - 70.f * S, PY(AForja::PTopo + AForja::PAltura + 44.f), 140.f * S, 12.f * S, Carga, FLinearColor(1.f, 0.35f + 0.4f * Carga, 0.06f));
		}
	}
	if (!bForja)
	{
		const float Polido = static_cast<float>(Num(R, TEXT("acabamento")));
		Medidor(PX(AForja::PX0), PY(AForja::PTopo + AForja::PAltura + 24.f), (AForja::PX1 - AForja::PX0) * S, 14.f * S, Polido, FLinearColor(0.75f, 0.8f, 0.9f));
		Escrever(Polido >= 0.99f ? TEXT("Polimento completo") : TEXT("Polimento"), PX(700.f), PY(AForja::PTopo + AForja::PAltura + 42.f), 15.f, CorTexto, true);
	}
	for (const FRecado& D : F->Recados)
	{
		FLinearColor C = D.Cor;
		C.A = FMath::Clamp(D.Resta / 0.5f, 0.f, 1.f);
		Escrever(D.Texto, PX(AForja::PX0 + D.X * (AForja::PX1 - AForja::PX0)), PY(AForja::PTopo - D.Y * AForja::PCurso), 19.f, C, true);
	}

	// os botões seguem a ordem do trabalho; os que não servem agora ficam apagados
	struct FAcao { const TCHAR* Nome; float Largura; bool bServe; TFunction<void()> Faz; };
	const bool bRevenir = F->PodeRevenir();
	TArray<FAcao> Acoes;
	Acoes.Add({bFogo ? TEXT("F  Bigorna") : TEXT("F  Fogo"), 124.f, bForja, [F]() { F->AlternarFogo(); }});
	Acoes.Add({TEXT("1  Sopro leve"), 124.f, bForja, [F]() { F->Fole(0.3f); }});
	Acoes.Add({TEXT("2  Sopro"), 110.f, bForja, [F]() { F->Fole(0.6f); }});
	Acoes.Add({TEXT("3  Sopro forte"), 130.f, bForja, [F]() { F->Fole(0.9f); }});
	Acoes.Add({TEXT("Z  Ar"), 84.f, bForja, [F]() { F->Temperar(TEXT("ar")); }});
	Acoes.Add({TEXT("X  Óleo"), 96.f, bForja, [F]() { F->Temperar(TEXT("oleo")); }});
	Acoes.Add({TEXT("C  Água"), 96.f, bForja, [F]() { F->Temperar(TEXT("agua")); }});
	Acoes.Add({TEXT("N  Normalizar"), 132.f, bForja, [F]() { F->Normalizar(); }});
	Acoes.Add({TEXT("R  Revenir"), 116.f, bRevenir, [F]() { F->AlternarRevenir(); }});
	Acoes.Add({TEXT("Enter  Terminar"), 146.f, true, [F]() { F->Concluir(); }});
	Acoes.Add({TEXT("E  Sair"), 92.f, true, [F]() { F->Fechar(); }});
	float Soma = 0.f;
	for (const FAcao& B : Acoes) Soma += (B.Largura + 10.f) * S;
	float BX = (W - Soma) / 2.f;
	const float BY = Y + A + 26.f * S;
	for (FAcao& B : Acoes)
	{
		const float BL = B.Largura * S;
		if (B.bServe) Botao(B.Nome, BX, BY, BL, 42.f * S, false, MoveTemp(B.Faz));
		else
		{
			DrawRect(FLinearColor(0.05f, 0.04f, 0.035f, 0.9f), BX, BY, BL, 42.f * S);
			Escrever(B.Nome, BX + BL / 2.f, BY + 11.f * S, 16.f, FLinearColor(0.3f, 0.27f, 0.22f), true);
		}
		BX += BL + 10.f * S;
	}
}

void ACardinalHud::ForjaFim(AForja* F, float W, float H)
{
	const float L = 760.f * S, A = 600.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 36.f * S;
	const FObj R = F->Resultado, I = Sub(R, TEXT("item"));
	const bool bTrincou = Sim(I, TEXT("trincou"));
	Caixa(X, Y, L, A);
	Escrever(bTrincou ? FString(TEXT("A peça trincou")) : FString::Printf(TEXT("%s  ·  nota %d"), *Txt(I, TEXT("qualidade")), FMath::RoundToInt32(Num(I, TEXT("nota")))), W / 2.f, Y + 26.f * S, 36.f, CorTitulo, true);
	const FString NomeDaObra = Txt(R, TEXT("nome"));
	Escrever(NomeDaObra.IsEmpty() ? F->Titulo : NomeDaObra + TEXT("   ·   ") + F->Titulo, W / 2.f, Y + 76.f * S, 17.f, CorFraca, true);
	float C = Y + 122.f * S;
	C += Paragrafo(Txt(R, TEXT("eco")), X + M, C, L - 2.f * M, 19.f, FLinearColor(1.f, 0.8f, 0.52f)) + 18.f * S;
	const TCHAR* Nomes[] = {TEXT("Forma"), TEXT("Dureza"), TEXT("Resistência"), TEXT("Acabamento")};
	const double Valores[] = {Num(I, TEXT("forma")), FMath::Clamp(Num(I, TEXT("dureza")) / 65.0, 0.0, 1.0), Num(I, TEXT("tenacidade")), Num(I, TEXT("acabamento"))};
	for (int32 i = 0; i < 4; ++i)
	{
		Escrever(Nomes[i], X + M, C, 15.f, CorTexto);
		Medidor(X + M + 130.f * S, C + 3.f * S, L - 2.f * M - 130.f * S, 13.f * S, static_cast<float>(Valores[i]), FLinearColor(0.85f, 0.42f, 0.08f));
		C += 30.f * S;
	}
	C += 14.f * S;
	const TArray<FObj> Defeitos = Lista(R, TEXT("defeitos"));
	Escrever(Defeitos.Num() > 0 ? TEXT("O que o mestre ferreiro diria") : TEXT("Peça limpa. O mestre ferreiro só assentiria com a cabeça."), X + M, C, 17.f, CorTitulo);
	C += 30.f * S;
	for (const FObj& D : Defeitos)
	{
		if (C > Y + A - 112.f * S) break;
		C += Paragrafo(Txt(D, TEXT("mensagem")), X + M + 12.f * S, C, L - 2.f * M - 12.f * S, 15.f, CorTexto) + 5.f * S;
	}
	if (Sim(R, TEXT("de_empunhar")) && F->Zona.IsValid())
	{
		// a recompensa na hora: sai da bancada com ela na mão
		ACardinalZona* Z = F->Zona.Get();
		const int32 Obra = Int(R, TEXT("obra"));
		Botao(TEXT("Empunhar"), W / 2.f - 315.f * S, Y + A - 70.f * S, 200.f * S, 44.f * S, true, [F, Z, Obra]() { Z->Empunhar(Obra); F->Fechar(); });
		Botao(TEXT("Forjar outra"), W / 2.f - 100.f * S, Y + A - 70.f * S, 200.f * S, 44.f * S, false, [F]() { F->Abrir(); });
		Botao(TEXT("Sair (E)"), W / 2.f + 115.f * S, Y + A - 70.f * S, 200.f * S, 44.f * S, false, [F]() { F->Fechar(); });
		return;
	}
	Botao(TEXT("Forjar outra"), W / 2.f - 210.f * S, Y + A - 70.f * S, 200.f * S, 44.f * S, true, [F]() { F->Abrir(); });
	Botao(TEXT("Sair (E)"), W / 2.f + 10.f * S, Y + A - 70.f * S, 200.f * S, 44.f * S, false, [F]() { F->Fechar(); });
}
