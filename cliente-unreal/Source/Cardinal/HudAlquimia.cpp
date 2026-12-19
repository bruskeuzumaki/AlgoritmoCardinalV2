// A bancada do alquimista na tela: escolher a receita, pôr um lote na fila, preparar ao vivo e ouvir o que o mestre achou.
// O que a tela mostra do frasco é só o que se vê de fora (aspecto, textura, volume, cheiro). Temperatura e nota ficam no servidor.
#include "CardinalHud.h"
#include "Alquimia.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor CorTexto(0.90f, 0.93f, 0.82f), CorTitulo(0.55f, 0.92f, 0.60f), CorFraca(0.52f, 0.58f, 0.48f), CorAviso(0.4f, 0.75f, 1.f), CorQueima(1.f, 0.35f, 0.2f);

	FLinearColor CorDoLiquido(const FString& Aspecto)
	{
		if (Aspecto == TEXT("vapor")) return FLinearColor(0.80f, 0.62f, 0.22f);
		if (Aspecto == TEXT("bolhas")) return FLinearColor(0.85f, 0.55f, 0.15f);
		if (Aspecto == TEXT("fervura")) return FLinearColor(0.90f, 0.42f, 0.10f);
		if (Aspecto == TEXT("fumaça")) return FLinearColor(0.20f, 0.17f, 0.15f);
		return FLinearColor(0.62f, 0.55f, 0.28f);
	}
}

void ACardinalHud::Alquimia(AAlquimia* A, ACardinalZona* Z, float W, float H)
{
	DrawRect(FLinearColor(0.004f, 0.006f, 0.005f, 0.93f), 0.f, 0.f, W, H);
	Areas.Add({0.f, 0.f, W, H, nullptr});
	const float Q = FMath::Min(S, FMath::Min(W / 1480.f, H / 1010.f));       // cabe em telas estreitas e com a interface maior
	const float AntesS = S;
	S = Q;
	if (A->Estado == EAlquimia::Escolha) AlquimiaEscolha(A, Z, W, H);
	else if (A->Estado == EAlquimia::Bancada) AlquimiaBancada(A, W, H);
	else AlquimiaFim(A, W, H);
	S = AntesS;
}

void ACardinalHud::AlquimiaEscolha(AAlquimia* A, ACardinalZona* Z, float W, float H)
{
	const float L = 1000.f * S, Alt = FMath::Min(820.f * S, H - 20.f * S), X = (W - L) / 2.f, Y = (H - Alt) / 2.f, M = 32.f * S;
	Caixa(X, Y, L, Alt);
	Escrever(TEXT("A bancada do alquimista"), X + M, Y + 20.f * S, 32.f, CorTitulo);
	Botao(TEXT("Sair (E)"), X + L - 140.f * S, Y + 22.f * S, 110.f * S, 34.f * S, false, [A]() { A->Fechar(); });
	float C = Y + 70.f * S;
	C += Paragrafo(TEXT("Aqui o frasco sai da sua mão: você mói no pilão, derrama, ajusta a chama e mexe. Quem já fez uma peça ao vivo pode pôr um lote na fila, que anda com os dias do mundo, com você aqui ou longe. Frascos pedem ingredientes da caça; ferradura, faca e espada curta pedem ferro bruto. Raridade maior pede o gesto feito ao vivo antes."), X + M, C, L - 2.f * M, 16.f, CorTexto) + 8.f * S;

	// receitas
	Escrever(TEXT("Receita"), X + M, C, 18.f, CorTitulo);
	C += 28.f * S;
	const TArray<FObj> Receitas = A->Fila.IsValid() ? Lista(A->Fila, TEXT("receitas")) : TArray<FObj>();
	if (Receitas.Num() == 0) C += Paragrafo(TEXT("Procurando as receitas..."), X + M, C, L - 2.f * M, 15.f, CorFraca);
	for (const FObj& R : Receitas)
	{
		const FString Id = Txt(R, TEXT("id"));
		const FString Feito = Sim(R, TEXT("aberta")) ? TEXT("já feita ao vivo: ") + Txt(R, TEXT("provada")) : FString(TEXT("ainda não feita ao vivo"));
		Botao(Txt(R, TEXT("titulo")) + TEXT("  ·  ") + Feito, X + M, C, L - 2.f * M, 40.f * S, A->QualReceita == Id, [A, Id]() { A->Escolher(Id); });
		C += 48.f * S;
		if (A->QualReceita == Id)
		{
			TArray<FString> Nomes;
			const TArray<TSharedPtr<FJsonValue>>* Ids = nullptr;
			if (R->TryGetArrayField(TEXT("ingredientes"), Ids) && Ids)
				for (const TSharedPtr<FJsonValue>& Item : *Ids) if (Item.IsValid()) Nomes.Add(A->NomeDe(Item->AsString()));
			const bool bForja = Txt(R, TEXT("oficio")) == TEXT("forja");
			const FString Leva = bForja ? FString::Printf(TEXT("Leva %d de ferro bruto, do veio ou dos monstros. A peça ao vivo se faz na bigorna; aqui só o lote."), Nomes.Num())
				: TEXT("Leva: ") + FString::Join(Nomes, TEXT(", ")) + TEXT(". Os ingredientes saem da caça.");
			C += Paragrafo(Leva, X + M + 12.f * S, C, L - 2.f * M - 12.f * S, 14.f, CorFraca) + 4.f * S;
		}
	}
	C += 6.f * S;
	if (A->DaForja()) Escrever(TEXT("Peça de forja: o gesto ao vivo é na bigorna."), X + M, C + 12.f * S, 16.f, CorFraca);
	else Botao(TEXT("Preparar ao vivo"), X + M, C, 260.f * S, 46.f * S, true, [A]() { A->Preparar(); });

	// lotes
	C += 70.f * S;
	Escrever(TEXT("Lote na fila"), X + M, C, 18.f, CorTitulo);
	if (A->Fila.IsValid()) Escrever(FString::Printf(TEXT("%d vaga(s)"), Int(A->Fila, TEXT("vagas"))), X + L - M, C + 2.f * S, 15.f, CorFraca, true);
	C += 30.f * S;
	Botao(TEXT("-5"), X + M, C, 54.f * S, 36.f * S, false, [A]() { A->MaisPecas(-5); });
	Botao(TEXT("-1"), X + M + 60.f * S, C, 54.f * S, 36.f * S, false, [A]() { A->MaisPecas(-1); });
	Escrever(FString::Printf(TEXT("%d peças"), A->Pecas), X + M + 190.f * S, C + 6.f * S, 18.f, CorTexto, true);
	Botao(TEXT("+1"), X + M + 262.f * S, C, 54.f * S, 36.f * S, false, [A]() { A->MaisPecas(1); });
	Botao(TEXT("+5"), X + M + 322.f * S, C, 54.f * S, 36.f * S, false, [A]() { A->MaisPecas(5); });
	Botao(TEXT("Pôr na fila"), X + M + 400.f * S, C, 200.f * S, 36.f * S, true, [A]() { A->IniciarLote(); });
	C += 48.f * S;
	int32 Mostrados = 0;
	if (A->Fila.IsValid())
		for (const FObj& J : Lista(A->Fila, TEXT("fila")))
		{
			if (++Mostrados > 5) { Escrever(TEXT("... e mais lotes na fila."), X + M, C + 6.f * S, 14.f, CorFraca); break; }
			const int32 Pos = Int(J, TEXT("posicao")), Prontas = Int(J, TEXT("prontas")), Falta = Int(J, TEXT("falta_dias"));
			const FString Linha = FString::Printf(TEXT("%s: %d peças  ·  %d prontas  ·  %d retiradas  ·  %s"), *A->NomeDe(Txt(J, TEXT("receita"))), Int(J, TEXT("pecas")), Prontas, Int(J, TEXT("retiradas")),
				Falta > 0 ? *FString::Printf(TEXT("faltam %d dia(s)"), Falta) : TEXT("tudo pronto"));
			Escrever(Linha, X + M, C + 6.f * S, 15.f, CorTexto);
			if (Prontas > 0) Botao(TEXT("Retirar"), X + L - M - 250.f * S, C, 120.f * S, 32.f * S, true, [A, Pos]() { A->RetirarLote(Pos); });
			if (Falta > 0) Botao(TEXT("Cancelar"), X + L - M - 120.f * S, C, 120.f * S, 32.f * S, false, [A, Pos]() { A->CancelarLote(Pos); });
			C += 40.f * S;
		}
	// o que a bancada tem a dizer: recusa em caixa avermelhada e grande, perto do fim; "..." é só espera e fica discreto
	if (!A->Problema.IsEmpty())
	{
		const bool bEspera = A->Problema.EndsWith(TEXT("..."));
		const FString Fala = A->Problema.Left(1).ToUpper() + A->Problema.Mid(1);
		const float PL = L - 2.f * M, Texto = Paragrafo(Fala, 0.f, 0.f, PL - 40.f * S, bEspera ? 16.f : 19.f, CorTexto, true);
		const float PA = Texto + 26.f * S, PY = Y + Alt - M - PA;
		DrawRect(bEspera ? FLinearColor(0.35f, 0.5f, 0.7f, 0.9f) : FLinearColor(0.9f, 0.4f, 0.2f, 0.95f), X + M - 2.f * S, PY - 2.f * S, PL + 4.f * S, PA + 4.f * S);
		DrawRect(bEspera ? FLinearColor(0.05f, 0.09f, 0.14f, 0.97f) : FLinearColor(0.14f, 0.06f, 0.04f, 0.97f), X + M, PY, PL, PA);
		Paragrafo(Fala, X + M + 20.f * S, PY + 13.f * S, PL - 40.f * S, bEspera ? 16.f : 19.f, bEspera ? CorAviso : CorTexto);
	}
	if (A->Pedindo())
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f), X, Y + 70.f * S, L, Alt - 70.f * S);
		const float BL = 420.f * S, BA = 92.f * S, BX = X + L / 2.f - BL / 2.f, BY = Y + Alt / 2.f - BA / 2.f;
		DrawRect(FLinearColor(0.55f, 0.92f, 0.60f, 0.9f), BX - 2.f * S, BY - 2.f * S, BL + 4.f * S, BA + 4.f * S);
		DrawRect(FLinearColor(0.03f, 0.06f, 0.04f, 0.98f), BX, BY, BL, BA);
		Escrever(FString(TEXT("Aguarde")) + FString::ChrN(static_cast<int32>(GetWorld()->GetTimeSeconds() * 3.f) % 4, TEXT('.')), X + L / 2.f, BY + 14.f * S, 26.f, CorTitulo, true);
		Escrever(TEXT("A bancada está respondendo. Não aperte de novo."), X + L / 2.f, BY + 54.f * S, 16.f, CorTexto, true);
	}
}

void ACardinalHud::AlquimiaBancada(AAlquimia* A, float W, float H)
{
	const float L = 1400.f * S, Alt = 600.f * S, X = (W - L) / 2.f, Y = (H - Alt) / 2.f - 4.f * S, T = static_cast<float>(GetWorld()->GetTimeSeconds());
	const auto PX = [&](float I) { return X + I * S; };
	const auto PY = [&](float I) { return Y + I * S; };
	const FObj R = A->Retrato;
	const FString Aspecto = Txt(R, TEXT("aspecto"));
	const bool bQueima = Sim(R, TEXT("cheiro_de_queimado"));
	const float Chama = FMath::Clamp(static_cast<float>(Num(R, TEXT("chama"))), 0.f, 1.f), Volume = FMath::Clamp(static_cast<float>(Num(R, TEXT("volume"))) / 4.f, 0.f, 1.f);

	Escrever(A->Titulo, W / 2.f, Y - 108.f * S, 30.f, CorTitulo, true);
	Escrever(FString::Printf(TEXT("%s   ·   chama %d%%"), Aspecto.IsEmpty() ? TEXT("frasco vazio") : *Aspecto, FMath::RoundToInt32(Chama * 100.f)), W / 2.f, Y - 70.f * S, 15.f, CorFraca, true);
	Escrever(A->Guia(), W / 2.f, Y - 44.f * S, 18.f, bQueima ? CorQueima : CorTexto, true);

	DrawRect(FLinearColor(0.20f, 0.42f, 0.24f, 0.9f), X - 3.f * S, Y - 3.f * S, L + 6.f * S, Alt + 6.f * S);
	DrawRect(FLinearColor(0.025f, 0.03f, 0.026f), X, Y, L, Alt);
	DrawRect(FLinearColor(0.10f, 0.07f, 0.045f), X, PY(440.f), L, 160.f * S);              // o tampo da mesa
	DrawRect(FLinearColor(0.17f, 0.12f, 0.07f), X, PY(436.f), L, 8.f * S);

	// a chama e o frasco, no meio
	const float FX = 700.f, FBase = 436.f, FL = 150.f, FA = 220.f;
	const float Alta = Chama * (60.f + 10.f * FMath::Sin(T * 13.f));
	if (Chama > 0.01f)
	{
		Imagem(TEXT("brilho"), PX(FX - 150.f), PY(FBase - 120.f - Alta), 300.f * S, 260.f * S, FLinearColor(1.f, 0.4f, 0.08f, 0.5f * Chama));
		for (int32 i = 0; i < 5; ++i)
		{
			const float Fase = T * (3.f + 0.4f * i) + i * 1.9f, Lado = (26.f - 3.f * i) * (0.6f + Chama);
			Imagem(TEXT("brilho"), PX(FX - 50.f + i * 25.f - Lado / 2.f + 4.f * FMath::Sin(Fase * 2.f)), PY(FBase - 20.f - Alta * FMath::Frac(Fase * 0.4f) - Lado / 2.f), Lado * S, Lado * S, FLinearColor(1.f, 0.55f - 0.25f * FMath::Frac(Fase * 0.4f), 0.1f, 0.85f * (1.f - FMath::Frac(Fase * 0.4f))));
		}
	}
	DrawRect(FLinearColor(0.07f, 0.07f, 0.08f), PX(FX - FL / 2.f - 20.f), PY(FBase - 14.f), (FL + 40.f) * S, 14.f * S);       // o tripé
	const float Topo = FBase - 14.f - FA;
	DrawRect(FLinearColor(0.55f, 0.75f, 0.70f, 0.55f), PX(FX - FL / 2.f - 3.f), PY(Topo) - 3.f * S, (FL + 6.f) * S, (FA + 3.f) * S);
	DrawRect(FLinearColor(0.02f, 0.03f, 0.03f), PX(FX - FL / 2.f), PY(Topo), FL * S, FA * S);
	const float Cheio = FA * Volume;
	if (Cheio > 1.f)
	{
		const FLinearColor Cor = CorDoLiquido(Aspecto);
		DrawRect(Cor, PX(FX - FL / 2.f), PY(FBase - 14.f - Cheio), FL * S, Cheio * S);
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.14f), PX(FX - FL / 2.f), PY(FBase - 14.f - Cheio), FL * S, 5.f * S);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.22f), PX(FX - FL / 2.f), PY(FBase - 14.f - Cheio * 0.3f), FL * S, Cheio * 0.3f * S);
	}
	for (const FBolha& B : A->Bolhas)
	{
		const float K = B.Resta / B.Dura;
		Imagem(TEXT("brilho"), PX(FX - FL / 2.f + B.X * FL) - 5.f * S, PY(FBase - 14.f - Cheio + B.Y) - 5.f * S, 10.f * S, 10.f * S, FLinearColor(1.f, 0.9f, 0.6f, 0.6f * K));
	}
	if (Aspecto == TEXT("vapor") || Aspecto == TEXT("bolhas") || Aspecto == TEXT("fervura") || Aspecto == TEXT("fumaça"))
		for (int32 i = 0; i < 4; ++i)
		{
			const float Fase = FMath::Frac(T * 0.35f + i * 0.25f);
			const FLinearColor Fumo = Aspecto == TEXT("fumaça") ? FLinearColor(0.1f, 0.1f, 0.1f, 0.5f * (1.f - Fase)) : FLinearColor(0.9f, 0.9f, 0.9f, 0.22f * (1.f - Fase));
			Imagem(TEXT("brilho"), PX(FX - 30.f + 20.f * FMath::Sin(T + i * 2.f)), PY(Topo - 30.f - Fase * 120.f), 70.f * S, 70.f * S, Fumo);
		}

	// o pilão, à esquerda: o pilão sobe e desce conforme o ritmo dos toques
	const bool bMoendo = A->Gesto == EGestoAlq::Moer;
	const float Bate = A->Balanco * 24.f;
	DrawRect(FLinearColor(0.35f, 0.31f, 0.27f), PX(210.f), PY(FBase - 70.f), 130.f * S, 70.f * S);
	DrawRect(FLinearColor(0.08f, 0.07f, 0.06f), PX(220.f), PY(FBase - 70.f), 110.f * S, 18.f * S);
	if (bMoendo) DrawRect(FLinearColor(0.58f, 0.52f, 0.44f), PX(265.f), PY(FBase - 200.f + Bate), 20.f * S, 150.f * S);
	// a colher, à direita
	if (A->Gesto == EGestoAlq::Mexer)
	{
		const float Giro = FMath::Sin(T * 7.f) * 50.f * A->Balanco;
		DrawRect(FLinearColor(0.55f, 0.40f, 0.22f), PX(FX + 10.f + Giro), PY(Topo - 70.f), 12.f * S, 150.f * S);
	}

	// os ingredientes, na prateleira da direita
	const FObj MoidoDe = Sub(R, TEXT("textura"));
	Escrever(TEXT("Ingredientes"), PX(1010.f), PY(40.f), 18.f, CorTitulo);
	for (int32 i = 0; i < A->Ingredientes.Num(); ++i)
	{
		const FString Id = A->Ingredientes[i], Tex = Txt(MoidoDe, *Id);
		const bool bEste = A->Qual == i;
		Botao(FString::Printf(TEXT("%d  %s"), i + 1, *A->NomeDe(Id)), PX(1010.f), PY(70.f + i * 54.f), 340.f * S, 44.f * S, bEste, [A, i]() { A->Ingrediente(i); });
		Escrever(Tex.IsEmpty() ? FString(TEXT("")) : Tex, PX(1360.f), PY(82.f + i * 54.f), 13.f, CorFraca, true);
	}
	if (bQueima) Escrever(TEXT("cheiro de queimado"), PX(FX), PY(Topo - 70.f), 20.f, CorQueima, true);

	for (const FAviso& Av : A->Avisos)
	{
		FLinearColor C = Av.Cor;
		C.A = FMath::Clamp(Av.Resta / 0.5f, 0.f, 1.f);
		Escrever(Av.Texto, PX(Av.X * 1400.f), PY(Av.Y * 600.f), 19.f, C, true);
	}

	// os botões seguem a ordem do trabalho
	struct FAcao { FString Nome; float Largura; bool bDestaque; TFunction<void()> Faz; };
	TArray<FAcao> Acoes;
	Acoes.Add({TEXT("← Toque"), 100.f, false, [A]() { A->Toque(-1); }});
	Acoes.Add({TEXT("Toque →"), 100.f, false, [A]() { A->Toque(1); }});
	Acoes.Add({TEXT("M  Mexer"), 104.f, A->Gesto == EGestoAlq::Mexer, [A]() { A->QuerMexer(); }});
	Acoes.Add({A->bDespejando ? TEXT("D  Parar de derramar") : TEXT("D  Derramar"), 190.f, A->bDespejando, [A]() { A->AlternarDespejo(); }});
	Acoes.Add({TEXT("Z  Apagar"), 100.f, false, [A]() { A->Chama(0.f); }});
	Acoes.Add({TEXT("X  Fraca"), 92.f, false, [A]() { A->Chama(0.35f); }});
	Acoes.Add({TEXT("C  Média"), 96.f, false, [A]() { A->Chama(0.7f); }});
	Acoes.Add({TEXT("V  Forte"), 96.f, false, [A]() { A->Chama(1.f); }});
	Acoes.Add({TEXT("Enter  Engarrafar"), 170.f, true, [A]() { A->Concluir(); }});
	Acoes.Add({TEXT("Desistir"), 100.f, false, [A]() { A->Desistir(); }});
	Acoes.Add({TEXT("E  Sair"), 92.f, false, [A]() { A->Fechar(); }});
	float Soma = 0.f;
	for (const FAcao& B : Acoes) Soma += (B.Largura + 10.f) * S;
	float BX = (W - Soma) / 2.f;
	const float BY = Y + Alt + 26.f * S;
	for (FAcao& B : Acoes)
	{
		Botao(B.Nome, BX, BY, B.Largura * S, 42.f * S, B.bDestaque, MoveTemp(B.Faz));
		BX += (B.Largura + 10.f) * S;
	}
}

void ACardinalHud::AlquimiaFim(AAlquimia* A, float W, float H)
{
	const float L = 780.f * S, Alt = 600.f * S, X = (W - L) / 2.f, Y = (H - Alt) / 2.f, M = 36.f * S;
	const FObj R = A->Resultado;
	const bool bQueimou = Sim(R, TEXT("queimou"));
	Caixa(X, Y, L, Alt);
	const FString Raridade = Txt(R, TEXT("raridade"));
	Escrever(bQueimou ? FString(TEXT("O frasco queimou")) : FString::Printf(TEXT("%s  ·  nota %d"), *Txt(R, TEXT("qualidade")), FMath::RoundToInt32(Num(R, TEXT("nota")))), W / 2.f, Y + 26.f * S, 36.f, bQueimou ? CorQueima : CorTitulo, true);
	Escrever(Txt(R, TEXT("titulo")) + (Raridade.IsEmpty() ? FString() : TEXT("   ·   ") + Raridade), W / 2.f, Y + 76.f * S, 17.f, CorFraca, true);
	float C = Y + 120.f * S;
	if (!bQueimou) C += Paragrafo(FString::Printf(TEXT("Devolve cerca de %d%% do fio de uma lâmina. A Guilda paga %d moedas por ele."), FMath::RoundToInt32(Num(R, TEXT("repara")) * 100.0), Int(R, TEXT("venda"))), X + M, C, L - 2.f * M, 18.f, CorTexto) + 14.f * S;
	else C += Paragrafo(TEXT("Queimado, ele quase não serve: dá para vender por pouco ou gastar num conserto fraco."), X + M, C, L - 2.f * M, 18.f, CorTexto) + 14.f * S;
	const TArray<FObj> Defeitos = Lista(R, TEXT("defeitos"));
	Escrever(Defeitos.Num() > 0 ? TEXT("O que o mestre alquimista diria") : TEXT("Preparo limpo. O mestre alquimista só assentiria com a cabeça."), X + M, C, 17.f, CorTitulo);
	C += 30.f * S;
	for (const FObj& D : Defeitos)
	{
		if (C > Y + Alt - 130.f * S) break;
		C += Paragrafo(Txt(D, TEXT("mensagem")), X + M + 12.f * S, C, L - 2.f * M - 12.f * S, 15.f, CorTexto) + 5.f * S;
	}
	Escrever(A->Problema, X + M, Y + Alt - 118.f * S, 15.f, CorAviso);
	const bool bTemLamina = A->Zona.IsValid() && Int(A->Zona->Perfil, TEXT("empunhada")) > 0;
	const float BW = 220.f * S, BY = Y + Alt - 74.f * S;
	Botao(TEXT("Vender à Guilda"), X + M, BY, BW, 44.f * S, false, [A]() { A->Vender(); });
	if (bTemLamina) Botao(TEXT("Untar a lâmina"), X + M + BW + 10.f * S, BY, BW, 44.f * S, true, [A]() { A->Usar(); });
	Botao(TEXT("Preparar outro"), X + L - M - 2.f * BW - 10.f * S + (bTemLamina ? 0.f : BW + 10.f * S), BY, BW, 44.f * S, !bTemLamina, [A]() { A->Estado = EAlquimia::Escolha; A->BuscarFila(); });
	Botao(TEXT("Sair (E)"), X + L - M - BW, BY - 52.f * S, BW, 36.f * S, false, [A]() { A->Fechar(); });
}
