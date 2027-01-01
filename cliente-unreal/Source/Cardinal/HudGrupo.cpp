// O grupo na tela: molduras dos aliados, convite, painel e a tela de quem caiu.
#include "CardinalHud.h"
#include "Criatura.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), DoGrupo(0.25f, 0.85f, 0.4f), Queda(1.f, 0.3f, 0.16f);

	FString DitoDoMetal(const FString& Metal)
	{
		return Metal == TEXT("aco") ? FString(TEXT("aço")) : Metal.Replace(TEXT("_"), TEXT(" "));
	}
}

void ACardinalHud::Aliados(ACardinalZona* Z)
{
	const FObj G = Sub(Z->MeuGrupo, TEXT("grupo"));
	if (!G.IsValid()) return;
	const APawn* Meu = GetOwningPawn();
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds()), X = 24.f * S, L = 250.f * S;
	float Y = SobVoce + 14.f * S;
	for (const FObj& M : Lista(G, TEXT("membros")))
	{
		const FString Id = Txt(M, TEXT("id"));
		if (Id == Z->MeuIdPublico()) continue;
		const TObjectPtr<ACriatura>* Achado = Z->Outros().Find(Id);
		const ACriatura* O = Achado ? Achado->Get() : nullptr;
		const bool bCaido = O && O->bCaido;
		const float Pisca = bCaido ? 0.5f + 0.5f * FMath::Sin(T * 6.f) : 0.f;
		DrawRect(FLinearColor(0.012f + 0.35f * Pisca, 0.013f, 0.02f, 0.78f), X, Y, L, 54.f * S);
		DrawRect(bCaido ? Queda : DoGrupo, X, Y, 4.f * S, 54.f * S);
		if (Z->AliadoEscolhido == Id) DrawRect(FLinearColor(1.f, 0.82f, 0.4f), X + L - 4.f * S, Y, 4.f * S, 54.f * S);
		Botoes.Add({X, Y, L, 54.f * S, [Z, Id]() { Z->EscolherAliado(Id); }});
		Escrever(Txt(M, TEXT("apelido")) + (Sim(M, TEXT("lider")) ? TEXT("  ·  líder") : TEXT("")), X + 14.f * S, Y + 5.f * S, 16.f, O ? Texto : Fraco);
		if (!O) Escrever(TEXT("longe daqui"), X + 14.f * S, Y + 28.f * S, 14.f, Fraco);
		else
		{
			if (Meu) Escrever(FString::Printf(TEXT("%d m"), FMath::RoundToInt32(FVector::Dist2D(Meu->GetActorLocation(), O->GetActorLocation()) / 100.0)), X + L - 48.f * S, Y + 6.f * S, 13.f, Fraco);
			if (bCaido) Escrever(TEXT("Caiu! Vá até lá"), X + 14.f * S, Y + 27.f * S, 15.f, Queda);
			else Medidor(X + 14.f * S, Y + 31.f * S, L - 28.f * S, 13.f * S, O->Vida, O->Vida < 0.35f ? FLinearColor(0.75f, 0.2f, 0.05f) : FLinearColor(0.1f, 0.5f, 0.12f));
		}
		Y += 62.f * S;
	}
}

void ACardinalHud::Convite(ACardinalZona* Z, float W)
{
	const TArray<FObj> Todos = Lista(Z->MeuGrupo, TEXT("convites"));
	if (Todos.Num() == 0 || Sub(Z->MeuGrupo, TEXT("grupo")).IsValid()) return;
	const FString Id = Txt(Todos[0], TEXT("grupo"));
	const float L = 440.f * S, A = 112.f * S, X = (W - L) / 2.f, Y = 150.f * S;
	Caixa(X, Y, L, A);
	Escrever(Txt(Todos[0], TEXT("de")) + TEXT(" chama você para o grupo"), W / 2.f, Y + 14.f * S, 20.f, Texto, true);
	Botao(TEXT("Aceitar (Y)"), X + 40.f * S, Y + 58.f * S, 170.f * S, 38.f * S, true, [Z, Id]() { Z->NoGrupo(TEXT("aceitar"), Id); });
	Botao(TEXT("Agora não (N)"), X + L - 210.f * S, Y + 58.f * S, 170.f * S, 38.f * S, false, [Z, Id]() { Z->NoGrupo(TEXT("recusar"), Id); });
}

void ACardinalHud::Grupo(ACardinalZona* Z, float W, float H)
{
	const FObj G = Sub(Z->MeuGrupo, TEXT("grupo"));
	int32 Simulados = 0;
	for (const FObj& U : Lista(G, TEXT("membros"))) Simulados += Sim(U, TEXT("companheiro")) ? 1 : 0;
	const float L = 640.f * S, A = FMath::Min(H - 20.f * S, (600.f + 104.f * static_cast<float>(FMath::Min(Simulados, 3))) * S), X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 32.f * S;
	Caixa(X, Y, L, A);
	FObj Armando;                                               // o companheiro para quem se escolhe uma arma agora
	Escrever(TEXT("Grupo"), X + M, Y + 22.f * S, 30.f, Titulo);
	Botao(TEXT("Fechar (G)"), X + L - M - 120.f * S, Y + 24.f * S, 120.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
	float C = Y + 80.f * S;
	TSet<FString> Dentro;
	int32 Quantos = 0;
	if (!G.IsValid())
		C += Paragrafo(TEXT("Juntos, vocês veem a vida um do outro, e quem cai pode ser levantado sem voltar à vila. Cada um ganha pelo que fez."), X + M, C, L - 2.f * M, 16.f, Texto) + 18.f * S;
	else
	{
		for (const FObj& U : Lista(G, TEXT("membros")))
		{
			const FString Id = Txt(U, TEXT("id"));
			Dentro.Add(Id);
			++Quantos;
			const bool bSimulado = Sim(U, TEXT("companheiro"));
			Escrever(Txt(U, TEXT("apelido")) + (Id == Z->MeuIdPublico() ? FString(TEXT("  (você)")) : bSimulado ? TEXT("  ·  ") + Txt(U, TEXT("classe")) : FString()), X + M, C, 19.f, DoGrupo);
			if (Sim(U, TEXT("lider"))) Escrever(TEXT("líder"), X + M + 320.f * S, C + 3.f * S, 15.f, Fraco);
			if (bSimulado)
			{
				if (Id == Z->ArmandoQuem) Armando = U;
				C += 30.f * S;
				EspacoDeMaterial(TEXT("Arma que usa"), ArmaDoCompanheiro(U), X + M, C, L - 2.f * M, Sub(U, TEXT("arma")).IsValid() ? TEXT("Trocar") : TEXT("Dar arma"),
					Lista(U, TEXT("pode_dar")).Num() > 0 || Sim(Sub(U, TEXT("arma")), TEXT("sua")) ? TFunction<void()>([Z, Id]()
					{
						Z->ArmandoQuem = Id;
						Z->PaginaDeArmas = 0;
					}) : TFunction<void()>());
				C += 64.f * S;
			}
			else if (Sim(G, TEXT("palavras")) && Id != Z->MeuIdPublico())
			{
				// só existe depois que alguém, em algum lugar, pagou uma dívida de verdade
				const FString Laco = Txt(U, TEXT("palavra"));
				const float BX = X + L - M - 190.f * S;
				if (Laco == TEXT("dada")) Escrever(TEXT("palavra dada"), BX + 20.f * S, C + 3.f * S, 15.f, FLinearColor(1.f, 0.72f, 0.3f));
				else if (Laco == TEXT("pedida")) Escrever(TEXT("esperando resposta"), BX + 20.f * S, C + 3.f * S, 15.f, Fraco);
				else Botao(Laco == TEXT("recebida") ? TEXT("Aceitar a palavra") : TEXT("Dar a palavra"), BX, C - 4.f * S, 190.f * S, 30.f * S, Laco == TEXT("recebida"), [Z, Id]() { Z->NoGrupo(TEXT("palavra"), Id); });
			}
			C += 32.f * S;
		}
		C += 14.f * S;
	}
	Escrever(TEXT("Por perto"), X + M, C, 20.f, Titulo);
	C += 34.f * S;
	const int32 Maximo = G.IsValid() ? Int(G, TEXT("maximo")) : 5;
	int32 Livres = 0;
	for (const auto& Par : Z->Outros())
	{
		const ACriatura* O = Par.Value;
		if (!O || Dentro.Contains(Par.Key)) continue;
		++Livres;
		if (C > Y + A - 210.f * S) break;
		const FString Nome = O->Nome;
		Escrever(Nome, X + M, C + 7.f * S, 18.f, Texto);
		if (Quantos < Maximo) Botao(TEXT("Convidar"), X + L - M - 130.f * S, C, 130.f * S, 36.f * S, true, [Z, Nome]() { Z->NoGrupo(TEXT("convidar"), Nome); });
		C += 46.f * S;
	}
	if (Livres == 0) Escrever(TEXT("Ninguém mais no campo agora."), X + M, C, 16.f, Fraco);
	Escrever(TEXT("Quem pode sussurrar para você"), X + M, Y + A - 142.f * S, 15.f, Texto);
	static const TCHAR* DeQuem[][2] = {{TEXT("Todos"), TEXT("todos")}, {TEXT("Grupo"), TEXT("grupo")}, {TEXT("Ninguém"), TEXT("ninguem")}};
	for (int32 i = 0; i < 3; ++i)
	{
		const FString Valor = DeQuem[i][1];
		Botao(DeQuem[i][0], X + L - M - (3 - i) * 96.f * S + 6.f * S, Y + A - 148.f * S, 90.f * S, 32.f * S, Z->Sussurros == Valor, [Z, Valor]() { Z->AceitarSussurros(Valor); });
	}
	if (Z->Silenciados.Num() > 0)
	{
		const FObj Ultimo = Z->Silenciados.Last();
		const FString Id = Txt(Ultimo, TEXT("id"));
		Escrever(TEXT("Você não ouve ") + Txt(Ultimo, TEXT("apelido")) + (Z->Silenciados.Num() > 1 ? FString::Printf(TEXT(" e mais %d"), Z->Silenciados.Num() - 1) : FString()), X + M, Y + A - 96.f * S, 15.f, Fraco);
		Botao(TEXT("Voltar a ouvir"), X + L - M - 150.f * S, Y + A - 102.f * S, 150.f * S, 32.f * S, false, [Z, Id]() { Z->VoltarAOuvir(Id); });
	}
	if (G.IsValid()) Botao(TEXT("Sair do grupo"), X + M, Y + A - 58.f * S, 160.f * S, 36.f * S, false, [Z]() { Z->NoGrupo(TEXT("sair"), FString()); });
	if (Armando.IsValid()) EscolherArmaDe(Z, Armando, W, H);
	else Z->ArmandoQuem.Empty();                                // ele saiu do grupo com a janela aberta
}

ACardinalHud::FMaterialNaTela ACardinalHud::ArmaDoCompanheiro(const FObj& Quem) const
{
	const FObj Dela = Sub(Quem, TEXT("arma"));
	const int32 Comum = Int(Quem, TEXT("dano_comum"));
	FMaterialNaTela O;
	if (Dela.IsValid())
	{
		O.Nome = Txt(Dela, TEXT("nome"));
		O.Raridade = Txt(Dela, TEXT("raridade"));
		O.Vista = Txt(Dela, TEXT("vista"));
		O.Proprio = Txt(Dela, TEXT("icone"));
		O.Linha = FString::Printf(TEXT("dano %d  ·  com a da estrada seria %d"), Int(Dela, TEXT("dano")), Comum);
		return O;
	}
	O.Nome = TEXT("Arma da estrada");
	O.Vista = Txt(Quem, TEXT("vista_comum"));
	O.bApagada = true;
	O.Linha = FString::Printf(TEXT("dano %d"), Comum) + (Lista(Quem, TEXT("pode_dar")).Num() > 0 ? TEXT("  ·  você tem uma que serve") : TEXT("  ·  forje uma espada ou uma faca para dar"));
	return O;
}

void ACardinalHud::EscolherArmaDe(ACardinalZona* Z, const FObj& Quem, float W, float H)
{
	const FString Id = Txt(Quem, TEXT("id"));
	const FObj Dela = Sub(Quem, TEXT("arma"));
	const int32 Comum = Int(Quem, TEXT("dano_comum")), Hoje = Dela.IsValid() ? Int(Dela, TEXT("dano")) : Comum;
	TArray<FMaterialNaTela> Escolhas;
	for (const FObj& U : Lista(Quem, TEXT("pode_dar")))
	{
		FMaterialNaTela O;
		const int32 Dano = Int(U, TEXT("dano"));
		O.Id = FString::FromInt(Int(U, TEXT("id")));
		O.Nome = Txt(U, TEXT("nome"));
		O.Raridade = Txt(U, TEXT("raridade"));
		O.Vista = Txt(U, TEXT("vista"));
		O.Proprio = Txt(U, TEXT("icone"));
		O.Linha = FString::Printf(TEXT("dano %d  (hoje %d)"), Dano, Hoje);
		O.bApagada = Dano <= Hoje;
		O.Detalhe = TEXT("de ") + DitoDoMetal(Txt(U, TEXT("material"))) + FString::Printf(TEXT(", nota %d"), FMath::RoundToInt32(Num(U, TEXT("nota"))));
		Escolhas.Add(O);
	}
	if (Sim(Dela, TEXT("sua")))
	{
		FMaterialNaTela O;
		O.Id = TEXT("0");
		O.Nome = TEXT("Pedir de volta");
		O.Vista = Txt(Quem, TEXT("vista_comum"));
		O.Linha = FString::Printf(TEXT("dano %d  (hoje %d)"), Comum, Hoje);
		O.bApagada = true;
		O.Detalhe = TEXT("volta para a sua bolsa");
		Escolhas.Add(O);
	}
	EscolherMaterial(TEXT("Uma arma para ") + Txt(Quem, TEXT("apelido")), Escolhas, FString(), Z->PaginaDeArmas, W, H,
		[Z, Id](const FString& Qual) { Z->Armar(Id, FCString::Atoi(*Qual)); }, [Z](int32 Para) { Z->PaginaDeArmas = Para; }, [Z]() { Z->ArmandoQuem.Empty(); });
}

void ACardinalHud::TelaDeQueda(ACardinalZona* Z, float W, float H)
{
	DrawRect(FLinearColor(0.25f, 0.f, 0.f, 0.25f), 0.f, 0.f, W, H);
	const int32 Faltam = FMath::CeilToInt32(Z->RenasceEm);
	if (Z->bForaDaLuta)                                         // a terceira queda da luta: ninguém mais levanta você aqui
	{
		Escrever(TEXT("Não dá mais para levantar você nesta luta"), W / 2.f, H * 0.40f, 34.f, Texto, true);
		Escrever(FString::Printf(TEXT("De volta à vila em %d s. O grupo segue sem você até acabar"), Faltam), W / 2.f, H * 0.40f + 48.f * S, 18.f, Fraco, true);
		Botao(TEXT("Voltar à vila (R)"), W / 2.f - 110.f * S, H * 0.40f + 92.f * S, 220.f * S, 40.f * S, false, [Z]() { Z->VoltarAVila(); });
		return;
	}
	if (!Z->TemQuemAjude())
	{
		if (Z->bAcordaPerto) Escrever(FString::Printf(TEXT("Você caiu. De pé outra vez, aqui perto, em %d s"), Faltam), W / 2.f, H * 0.42f, 34.f, Texto, true);
		else Escrever(FString::Printf(TEXT("Você caiu. De volta à vila em %d s"), Faltam), W / 2.f, H * 0.42f, 34.f, Texto, true);
		return;
	}
	FString Quem;
	for (const auto& Par : Z->Outros()) if (Par.Value && Par.Value->bDoGrupo && Par.Value->bReanimando) Quem = Par.Value->Nome;
	Escrever(Quem.IsEmpty() ? FString(TEXT("Está frio. Seu grupo ainda pode alcançar você")) : Quem + TEXT(" segura a sua mão"), W / 2.f, H * 0.40f, 34.f, Quem.IsEmpty() ? Texto : FLinearColor(1.f, 0.72f, 0.3f), true);
	Medidor(W / 2.f - 160.f * S, H * 0.40f + 56.f * S, 320.f * S, 12.f * S, Z->RenasceEm / 30.f, FLinearColor(0.95f, 0.45f, 0.08f));
	Escrever(FString::Printf(TEXT("%d s"), Faltam), W / 2.f, H * 0.40f + 76.f * S, 18.f, Fraco, true);
	Botao(Z->bAcordaPerto ? TEXT("Levantar aqui perto (R)") : TEXT("Voltar à vila (R)"), W / 2.f - 110.f * S, H * 0.40f + 112.f * S, 220.f * S, 40.f * S, false, [Z]() { Z->VoltarAVila(); });
}
