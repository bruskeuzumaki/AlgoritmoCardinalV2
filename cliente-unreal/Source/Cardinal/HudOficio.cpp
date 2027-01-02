// As peças de tela de todo ofício: a lista de receitas com o nível de maestria, o que a receita pede, o lote com as chances e a fila.
// Regra do autor (01/01/2027): toda profissão, as de hoje e as que vierem, usa estas mesmas peças. Um ofício novo escreve só o que é só dele.
// Nada aqui conta quantas qualidades existem: aparecem as que a pessoa já alcançou, e o servidor é quem diz quais são.
#include "CardinalHud.h"
#include "Alquimia.h"
#include "Lamina.h"
#include "Leitura.h"
#include "Engine/Canvas.h"

using namespace Leitura;

namespace
{
	const FLinearColor OcTexto(0.95f, 0.93f, 0.88f);
	const FLinearColor OcFraco(0.72f, 0.69f, 0.61f);
	const FLinearColor OcBom(0.45f, 0.82f, 0.38f);
	const FLinearColor OcFalta(1.f, 0.55f, 0.42f);
	const FLinearColor OcBorda(0.30f, 0.21f, 0.11f, 0.95f);
	const FLinearColor OcEscuro(0.012f, 0.009f, 0.008f);

	FString OcDeMaestria(const FObj& Receita)
	{
		const FObj Maestria = Sub(Receita, TEXT("maestria"));
		return Maestria.IsValid() ? Txt(Maestria, TEXT("raridade")) : FString();
	}

	/** Os lotes de um ofício só: a fila é uma por pessoa, e cada oficina mostra o que é dela. */
	TArray<FObj> OcDoOficio(const TArray<FObj>& Lotes, const FString& Oficio)
	{
		TArray<FObj> Dele;
		for (const FObj& J : Lotes) if (Txt(J, TEXT("oficio")) == Oficio) Dele.Add(J);
		return Dele;
	}

	/** "cerda de ferro", "fel de lobo e cerda de ferro": o que ainda falta para uma. */
	FString OcFaltam(const FObj& Receita)
	{
		TArray<FString> Nomes;
		int32 Quantas = 0;
		for (const FObj& Um : Lista(Receita, TEXT("materiais")))
		{
			const int32 Falta = Int(Um, TEXT("pede")) - Int(Um, TEXT("tem"));
			if (Falta <= 0) continue;
			Nomes.Add(Txt(Um, TEXT("nome")).ToLower());
			Quantas += Falta;
		}
		if (Nomes.Num() == 0) return FString();
		FString Saida = Nomes[0];
		for (int32 i = 1; i < Nomes.Num(); ++i) Saida += (i + 1 == Nomes.Num() ? TEXT(" e ") : TEXT(", ")) + Nomes[i];
		return (Quantas == 1 ? TEXT("Falta ") : TEXT("Faltam ")) + Saida + TEXT(".");
	}
}

void ACardinalHud::BotaoDoOficio(const FString& Texto, float X, float Y, float L, float A, bool bVale, TFunction<void()> Faz)
{
	if (bVale)
	{
		Botao(Texto, X, Y, L, A, true, MoveTemp(Faz));
		return;
	}
	DrawRect(OcBorda, X - 1.5f * S, Y - 1.5f * S, L + 3.f * S, A + 3.f * S);
	DrawRect(FLinearColor(0.03f, 0.026f, 0.022f), X, Y, L, A);
	Escrever(Texto, X + L / 2.f, Y + (A - 20.f * S) / 2.f, 16.f, FLinearColor(0.50f, 0.47f, 0.41f), true);
}

void ACardinalHud::NivelDeMaestria(const FString& Raridade, float X, float Y, float Tamanho, float Pino)
{
	if (Raridade.IsEmpty())
	{
		Escrever(TEXT("Nenhum"), X, Y, Tamanho, OcFraco);
		return;
	}
	const FLinearColor Cor = FLamina::CorDaRaridade(Raridade);
	// só os que já alcançou: nenhum espaço vazio à espera, para não contar quantos há
	const int32 Ate = Pino > 0.f ? FLamina::QualRaridade(Raridade) + 1 : 0;
	for (int32 i = 0; i < Ate; ++i) DrawRect(Cor, X + static_cast<float>(i) * (Pino + 4.f) * S, Y + 6.f * S, Pino * S, 10.f * S);
	Escrever(FLamina::NomeDaRaridade(Raridade), X + (Ate > 0 ? (static_cast<float>(Ate) * (Pino + 4.f) + 8.f) * S : 0.f), Y, Tamanho, Cor);
}

float ACardinalHud::ListaDeReceitas(const TArray<TSharedPtr<FJsonObject>>& Receitas, const TCHAR* Campo, const TArray<FGrupoDeReceitas>& Grupos, const FString& Escolhida,
	float X, float Y, float L, float A, const FTomDoOficio& Tom, TFunction<void(const FString&)> Pegar, bool bDizOQueFalta)
{
	// o que vai na lista, em ordem: o título de cada grupo e as receitas dele
	struct FLinha
	{
		const TCHAR* Grupo = nullptr;
		FObj Receita;
	};
	TArray<FLinha> Linhas;
	for (const FGrupoDeReceitas& G : Grupos)
	{
		bool bPrimeira = true;
		for (const FObj& R : Receitas)
		{
			if (Txt(R, Campo) != G.Id) continue;
			if (bPrimeira && G.Nome)
			{
				FLinha Titulo;
				Titulo.Grupo = G.Nome;
				Linhas.Add(Titulo);
				bPrimeira = false;
			}
			FLinha Uma;
			Uma.Receita = R;
			Linhas.Add(Uma);
		}
	}
	const bool bLarga = L > 450.f * S;
	const float M = 14.f * S, AltaDaLinha = 50.f * S, AltaDoGrupo = 30.f * S, NX = X + L - (bLarga ? 250.f : 154.f) * S;
	float C = Y + 14.f * S;
	Escrever(TEXT("Receitas"), X + M, C, bLarga ? 18.f : 16.f, Tom.Titulo);
	Escrever(TEXT("Nível de maestria"), NX, C, bLarga ? 18.f : 16.f, Tom.Titulo);
	C += 34.f * S;

	// as páginas: uma lista que cresce não passa por cima do que vem embaixo
	const float Cabe = A - 48.f * S - 44.f * S;
	TArray<int32> Comeca{0};
	float Usado = 0.f;
	for (int32 i = 0; i < Linhas.Num(); ++i)
	{
		const float Desta = Linhas[i].Grupo ? AltaDoGrupo : AltaDaLinha;
		if (Usado + Desta > Cabe && i > Comeca.Last())
		{
			Comeca.Add(i);
			Usado = 0.f;
		}
		Usado += Desta;
	}
	const int32 Pagina = FMath::Clamp(PaginaDasReceitas, 0, Comeca.Num() - 1);
	const int32 Ate = Comeca.IsValidIndex(Pagina + 1) ? Comeca[Pagina + 1] : Linhas.Num();
	for (int32 i = Comeca[Pagina]; i < Ate; ++i)
	{
		if (Linhas[i].Grupo)
		{
			Escrever(Linhas[i].Grupo, X + M, C + 7.f * S, 14.f, OcFraco);
			C += AltaDoGrupo;
			continue;
		}
		const FObj R = Linhas[i].Receita;
		const FString Id = Txt(R, TEXT("id"));
		const bool bEsta = Id == Escolhida, bFalta = bDizOQueFalta && R->HasField(TEXT("da")) && !Sim(R, TEXT("da"));
		const float BX = X + 8.f * S, BL = L - 16.f * S, BA = AltaDaLinha - 6.f * S;
		const bool bEmCima = MouseEm(BX, C, BL, BA);
		DrawRect(bEsta ? Tom.Titulo : OcBorda, BX - 1.5f * S, C - 1.5f * S, BL + 3.f * S, BA + 3.f * S);
		DrawRect(bEsta ? Tom.Aceso : bEmCima ? FLinearColor(0.035f, 0.028f, 0.022f) : OcEscuro, BX, C, BL, BA);
		Escrever(Txt(R, TEXT("titulo")), X + M + 4.f * S, C + (bFalta ? 4.f : 12.f) * S, 17.f, OcTexto);
		if (bFalta) Escrever(TEXT("falta material"), X + M + 4.f * S, C + 25.f * S, 13.f, OcFalta);
		NivelDeMaestria(OcDeMaestria(R), NX, C + 12.f * S, 17.f, bLarga ? 16.f : 0.f);
		Botoes.Add({BX, C, BL, BA, [Pegar, Id]() { Pegar(Id); }});
		C += AltaDaLinha;
	}
	if (Comeca.Num() > 1)
	{
		const int32 Seguinte = (Pagina + 1) % Comeca.Num();
		Botao(FString::Printf(TEXT("Mais receitas (%d de %d)"), Pagina + 1, Comeca.Num()), X + 8.f * S, C + 4.f * S, L - 16.f * S, 34.f * S, false, [this, Seguinte]() { PaginaDasReceitas = Seguinte; });
		C += 44.f * S;
	}
	return C;
}

float ACardinalHud::QuadroDoMaterial(const FString& Nome, const FString& Onde, int32 Pede, int32 Tem, float X, float Y, float L)
{
	const bool bBasta = Tem >= Pede;
	DrawRect(bBasta ? OcBom : OcFalta, X - 2.f * S, Y - 2.f * S, L + 4.f * S, 50.f * S);
	DrawRect(OcEscuro, X, Y, L, 46.f * S);
	Escrever(bBasta ? FString::Printf(TEXT("precisa %d, tem %d"), Pede, Tem) : Pede - Tem == 1 ? FString(TEXT("falta 1")) : FString::Printf(TEXT("faltam %d"), Pede - Tem), X + 12.f * S, Y + 13.f * S, 16.f, bBasta ? OcBom : OcFalta);
	Escrever(Nome, X, Y + 54.f * S, 15.f, OcTexto);
	if (!Onde.IsEmpty()) Escrever(Onde, X, Y + 74.f * S, 14.f, OcFraco);
	return 96.f * S;
}

float ACardinalHud::LoteDaReceita(AAlquimia* A, const TSharedPtr<FJsonObject>& Receita, float X, float Y, float L, const FTomDoOficio& Tom)
{
	const FObj Lote = Sub(Receita, TEXT("lote"));
	const TArray<FObj> NaFila = Lista(A->Fila, TEXT("fila"));
	const int32 Livres = FMath::Max(0, Int(A->Fila, TEXT("vagas")) - NaFila.Num());
	float C = Y;
	Escrever(TEXT("Lote"), X, C, 17.f, Tom.Titulo);
	// sem vaga e sem lote à vista aqui, diz quem a ocupa: senão parece defeito
	const FString DesteOficio = Txt(Receita, TEXT("oficio"));
	const bool bDeFora = Livres == 0 && OcDoOficio(NaFila, DesteOficio).Num() == 0;
	Escrever(bDeFora ? FString(DesteOficio == TEXT("forja") ? TEXT("vaga ocupada por um lote da alquimia") : TEXT("vaga ocupada por um lote da forja"))
		: Livres == 0 ? FString(TEXT("nenhuma vaga livre")) : Livres == 1 ? FString(TEXT("1 vaga livre")) : FString::Printf(TEXT("%d vagas livres"), Livres), X + 80.f * S, C + 2.f * S, 15.f, OcFraco);
	C += 30.f * S;
	const FString Fechado = Txt(Lote, TEXT("fechado"));
	if (!Lote.IsValid() || !Fechado.IsEmpty()) return C + Paragrafo(Fechado, X, C, L, 15.f, OcTexto) + 10.f * S;

	const int32 Da = Int(Lote, TEXT("da"));
	const auto Passo = [&](const TCHAR* Rotulo, float PX, int32 Quanto) { Botao(Rotulo, X + PX * S, C, 48.f * S, 42.f * S, false, [A, Quanto]() { A->MaisPecas(Quanto); }); };
	Passo(TEXT("-5"), 0.f, -5);
	Passo(TEXT("-1"), 56.f, -1);
	Escrever(A->Pecas == 1 ? FString(TEXT("1 peça")) : FString::Printf(TEXT("%d peças"), A->Pecas), X + 156.f * S, C + 11.f * S, 18.f, OcTexto, true);
	Passo(TEXT("+1"), 208.f, 1);
	Passo(TEXT("+5"), 264.f, 5);
	const FString Id = Txt(Receita, TEXT("id"));
	BotaoDoOficio(TEXT("Pôr na fila"), X + 328.f * S, C, 170.f * S, 42.f * S, Livres > 0 && Da >= A->Pecas, [A, Id]() { A->IniciarLote(Id); });
	C += 52.f * S;
	if (Da < A->Pecas)
	{
		Escrever(Da == 0 ? FString(TEXT("O material não dá para nenhuma.")) : Da == 1 ? FString(TEXT("O material só dá para 1.")) : FString::Printf(TEXT("O material só dá para %d."), Da), X, C, 15.f, OcFalta);
		C += 24.f * S;
	}

	// as chances do servidor, pela conta que ele usa no sorteio: mudam quando o lote passa a gastar material melhor
	FObj Faixa;
	for (const FObj& Uma : Lista(Lote, TEXT("chances")))
	{
		Faixa = Uma;
		if (A->Pecas <= Int(Uma, TEXT("ate"))) break;
	}
	const TArray<FObj> Partes = Lista(Faixa, TEXT("partes"));
	if (Partes.Num() > 0)
	{
		Escrever(TEXT("Chance de cada peça do lote"), X, C, 15.f, OcTexto);
		C += 24.f * S;
	}
	const float BX = X + 96.f * S, BL = L - 96.f * S - 60.f * S;
	for (int32 i = Partes.Num() - 1; i >= 0; --i)
	{
		const FLinearColor Cor = FLamina::CorDaRaridade(Txt(Partes[i], TEXT("raridade")));
		const int32 EmCem = Int(Partes[i], TEXT("em_cem"));
		Escrever(Txt(Partes[i], TEXT("dito")), X, C, 16.f, Cor);
		DrawRect(OcBorda, BX - 1.f * S, C + 4.f * S, BL + 2.f * S, 14.f * S);
		DrawRect(OcEscuro, BX, C + 5.f * S, BL, 12.f * S);
		DrawRect(Cor, BX, C + 5.f * S, BL * static_cast<float>(FMath::Clamp(EmCem, 0, 100)) / 100.f, 12.f * S);
		Escrever(FString::Printf(TEXT("%d%%"), EmCem), BX + BL + 12.f * S, C, 16.f, Cor);
		C += 26.f * S;
	}
	Escrever(TEXT("A fila anda mesmo com você longe."), X, C + 2.f * S, 15.f, OcFraco);
	return C + 30.f * S;
}

void ACardinalHud::FilaDeLotes(AAlquimia* A, const FString& Oficio, float X, float Y, float L, float Fim, const FTomDoOficio& Tom)
{
	const TArray<FObj> NaFila = OcDoOficio(Lista(A->Fila, TEXT("fila")), Oficio);
	if (NaFila.Num() == 0) return;
	DrawRect(OcBorda, X, Y, L, 1.5f * S);
	float C = Y + 12.f * S;
	Escrever(TEXT("Na fila"), X, C, 17.f, Tom.Titulo);
	C += 28.f * S;
	for (int32 i = 0; i < NaFila.Num(); ++i)
	{
		if (C + 42.f * S > Fim)
		{
			Escrever(FString::Printf(TEXT("e mais %d"), NaFila.Num() - i), X + 90.f * S, Y + 14.f * S, 14.f, OcFraco);
			return;
		}
		const FObj& J = NaFila[i];
		const int32 Pos = Int(J, TEXT("posicao")), Prontas = Int(J, TEXT("prontas")), Falta = Int(J, TEXT("falta_dias")), Pecas = Int(J, TEXT("pecas"));
		Escrever(Txt(J, TEXT("titulo")) + (Pecas == 1 ? FString(TEXT(", 1 peça")) : FString::Printf(TEXT(", %d peças"), Pecas)), X, C, 16.f, OcTexto);
		const FString Pronto = Prontas == 0 ? FString(TEXT("nenhuma pronta")) : Prontas == 1 ? FString(TEXT("1 pronta")) : FString::Printf(TEXT("%d prontas"), Prontas);
		Escrever(Falta <= 0 ? FString(TEXT("tudo pronto")) : Pronto + (Falta == 1 ? FString(TEXT(", falta 1 dia")) : FString::Printf(TEXT(", faltam %d dias"), Falta)), X, C + 20.f * S, 14.f, Falta <= 0 ? OcBom : OcFraco);
		if (Prontas > 0) Botao(TEXT("Retirar"), X + L - 226.f * S, C + 2.f * S, 108.f * S, 34.f * S, true, [A, Pos]() { A->RetirarLote(Pos); });
		if (Falta > 0) Botao(TEXT("Cancelar"), X + L - 108.f * S, C + 2.f * S, 108.f * S, 34.f * S, false, [A, Pos]() { A->CancelarLote(Pos); });
		C += 48.f * S;
	}
}

void ACardinalHud::FichaDoOficio(AAlquimia* A, const TSharedPtr<FJsonObject>& Receita, float X, float Y, float L, float Alt, const FTomDoOficio& Tom, const TCHAR* Verbo, TFunction<void()> Faz, const FString& Recado)
{
	const float M = 24.f * S, X0 = X + M, Dentro = L - 2.f * M;
	float C = Y + 18.f * S;
	const auto Divisa = [&]()
	{
		DrawRect(OcBorda, X0, C, Dentro, 1.5f * S);
		C += 12.f * S;
	};
	Escrever(Txt(Receita, TEXT("titulo")), X0, C, 26.f, OcTexto);
	C += 42.f * S;
	Escrever(TEXT("Nível de maestria"), X0, C, 15.f, OcFraco);
	NivelDeMaestria(OcDeMaestria(Receita), X0 + 144.f * S, C - 2.f * S, 17.f, 26.f);
	C += 28.f * S;
	C += Paragrafo(Txt(Sub(Receita, TEXT("maestria")), TEXT("nota")), X0, C, Dentro, 15.f, OcTexto) + 10.f * S;
	Divisa();

	Escrever(TEXT("Para fazer uma"), X0, C, 17.f, Tom.Titulo);
	C += 32.f * S;
	const TArray<FObj> Materiais = Lista(Receita, TEXT("materiais"));
	const float Vao = 14.f * S, QL = (Dentro - 2.f * Vao) / 3.f;
	float Linha = 0.f;
	for (int32 i = 0; i < Materiais.Num(); ++i)
	{
		if (i > 0 && i % 3 == 0) C += Linha + 6.f * S;
		const FObj& Um = Materiais[i];
		Linha = QuadroDoMaterial(Txt(Um, TEXT("nome")), Txt(Um, TEXT("onde")), Int(Um, TEXT("pede")), Int(Um, TEXT("tem")), X0 + static_cast<float>(i % 3) * (QL + Vao), C, QL);
	}
	C += Linha + 8.f * S;
	if (Faz)
	{
		const FString Falta = OcFaltam(Receita);
		BotaoDoOficio(Verbo, X0, C, 190.f * S, 46.f * S, Falta.IsEmpty(), MoveTemp(Faz));
		if (!Falta.IsEmpty()) Paragrafo(Falta, X0 + 208.f * S, C + 13.f * S, Dentro - 208.f * S, 15.f, OcFalta);
		C += 60.f * S;
	}
	else if (!Recado.IsEmpty()) C += Paragrafo(Recado, X0, C + 2.f * S, Dentro, 16.f, FLinearColor(1.f, 0.82f, 0.5f)) + 16.f * S;
	Divisa();

	C = LoteDaReceita(A, Receita, X0, C, Dentro, Tom);
	FilaDeLotes(A, Txt(Receita, TEXT("oficio")), X0, C, Dentro, Y + Alt - 10.f * S, Tom);
}
