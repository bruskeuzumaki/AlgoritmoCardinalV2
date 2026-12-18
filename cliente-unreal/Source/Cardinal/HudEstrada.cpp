// As duas árvores, lado a lado: a de combate e a de ofício. Só se vê por onde já se andou; o resto é véu.
#include "CardinalHud.h"
#include "Leitura.h"
#include "Zona.h"

using namespace Leitura;

namespace
{
	const FLinearColor PapelDaArvore(0.94f, 0.91f, 0.83f), ChamaDaArvore(1.f, 0.76f, 0.34f), PalidoDaArvore(0.62f, 0.58f, 0.50f);
}

void ACardinalHud::MeuNivel(ACardinalZona* Z)
{
	const FObj E = Z->Estrada;
	if (!E.IsValid()) return;
	Escrever(FString::Printf(TEXT("nível %d"), Int(E, TEXT("nivel"))), 274.f * S, 40.f * S, 14.f, ChamaDaArvore);
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.12f), 40.f * S, 63.f * S, 288.f * S, 3.f * S);
	DrawRect(ChamaDaArvore, 40.f * S, 63.f * S, 288.f * S * FMath::Clamp(static_cast<float>(Num(E, TEXT("parte"))), 0.f, 1.f), 3.f * S);
}

float ACardinalHud::Arvore(const FString& Titulo, const TArray<TSharedPtr<FJsonObject>>& Nos, const FString& Vazia, float X, float Y, float L)
{
	Escrever(Titulo, X, Y, 22.f, ChamaDaArvore);
	float C = Y + 40.f * S;
	if (Nos.Num() == 0) return C + Paragrafo(Vazia, X, C, L, 15.f, PalidoDaArvore);
	for (int32 i = 0; i < Nos.Num(); ++i)
	{
		const FObj N = Nos[i];
		const FString Como = Txt(N, TEXT("situacao"));
		const bool bVeu = Como == TEXT("veu"), bAgora = Como == TEXT("agora");
		if (i > 0)                                              // o tronco entre um e outro
		{
			DrawRect(bVeu ? FLinearColor(1.f, 1.f, 1.f, 0.10f) : ChamaDaArvore, X + 26.f * S, C, 3.f * S, 18.f * S);
			C += 18.f * S;
		}
		const TArray<TSharedPtr<FJsonValue>>* Traz = nullptr;
		N->TryGetArrayField(TEXT("traz"), Traz);
		const int32 Quantas = Traz ? Traz->Num() : 0;
		const float A = (bVeu ? 46.f : Quantas > 0 ? 118.f : 70.f) * S;
		DrawRect(bAgora ? FLinearColor(0.20f, 0.10f, 0.04f, 0.95f) : FLinearColor(0.05f, 0.045f, 0.045f, 0.9f), X, C, L, A);
		DrawRect(bAgora ? ChamaDaArvore : FLinearColor(1.f, 1.f, 1.f, bVeu ? 0.06f : 0.25f), X, C, 4.f * S, A);
		if (bVeu) Escrever(TEXT("O que vem depois, ninguém conta."), X + 18.f * S, C + 13.f * S, 14.f, PalidoDaArvore);
		else
		{
			const FString Degrau = Txt(N, TEXT("degrau"));
			Escrever(Txt(N, TEXT("nome")) + (Degrau.IsEmpty() || Degrau == TEXT("aprendiz") ? FString() : TEXT("  ·  ") + Degrau), X + 18.f * S, C + 9.f * S, 19.f, bAgora ? ChamaDaArvore : PapelDaArvore);
			const int32 Nivel = Int(N, TEXT("nivel")), Ate = FMath::Min(Int(N, TEXT("ate")), 12);
			for (int32 k = 0; k < Ate; ++k) DrawRect(k < Nivel ? ChamaDaArvore : FLinearColor(1.f, 1.f, 1.f, 0.16f), X + 18.f * S + k * 20.f * S, C + 42.f * S, 14.f * S, 5.f * S);
			Escrever(FString::Printf(TEXT("nível %d"), Nivel), X + L - 78.f * S, C + 12.f * S, 14.f, PalidoDaArvore);
			for (int32 k = 0; k < Quantas; ++k) Imagem(FName(*(*Traz)[k]->AsString()), X + 18.f * S + k * 54.f * S, C + 60.f * S, 46.f * S, 46.f * S);
		}
		C += A;
	}
	return C;
}

void ACardinalHud::Arvores(ACardinalZona* Z, float W, float H)
{
	const float L = FMath::Min(1160.f * S, W - 40.f * S), A = 880.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f, M = 30.f * S, Col = (L - 3.f * M) / 2.f;
	Caixa(X, Y, L, A);
	Escrever(TEXT("As suas árvores"), X + M, Y + 20.f * S, 28.f, ChamaDaArvore);
	Botao(TEXT("X"), X + L - 60.f * S, Y + 20.f * S, 36.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
	const FObj E = Sub(Z->Perfil, TEXT("estrada"));
	if (!E.IsValid())
	{
		Escrever(TEXT("Carregando..."), X + M, Y + 80.f * S, 18.f, PalidoDaArvore);
		return;
	}
	const bool bPronto = Sim(E, TEXT("pronto"));
	Arvore(TEXT("Combate"), Lista(E, TEXT("combate")), FString(), X + M, Y + 72.f * S, Col);
	Arvore(TEXT("Ofício"), Lista(E, TEXT("oficio")), bPronto ? FString(TEXT("Este personagem é de antes da estrada. Continua como sempre foi.")) : FString(TEXT("A primeira peça inteira que você terminar na forja planta esta árvore.")), X + 2.f * M + Col, Y + 72.f * S, Col);

	const TArray<FObj> Quais = Lista(E, TEXT("caminhos"));
	if (Quais.Num() == 0) return;
	const bool bProva = Sim(E, TEXT("pode_provar")), bEscolhe = Sim(E, TEXT("pode_escolher"));
	const float CY = Y + 478.f * S, Larga = (L - 2.f * M - 4.f * 12.f * S) / 5.f, Alta = 320.f * S;
	Escrever(TEXT("Os caminhos"), X + M, CY, 22.f, ChamaDaArvore);
	Escrever(bEscolhe ? TEXT("Escolha um. Daqui em diante, ele é seu.") : bProva ? TEXT("Prove quantos quiser. No nível 8, um deles fica.") : TEXT("No nível 6 você pode provar cada um. No 8, escolher."), X + M + 170.f * S, CY + 5.f * S, 15.f, PalidoDaArvore);
	const FString Provando = Txt(E, TEXT("prova"));
	for (int32 i = 0; i < FMath::Min(Quais.Num(), 5); ++i)
	{
		const FObj K = Quais[i];
		const FString Id = Txt(K, TEXT("id"));
		const bool bEste = Id == Provando;
		const float KX = X + M + i * (Larga + 12.f * S), KY = CY + 38.f * S;
		DrawRect(bEste ? FLinearColor(0.20f, 0.10f, 0.04f, 0.95f) : FLinearColor(0.05f, 0.045f, 0.045f, 0.9f), KX, KY, Larga, Alta);
		DrawRect(bEste ? ChamaDaArvore : FLinearColor(1.f, 1.f, 1.f, 0.12f), KX, KY, Larga, 3.f * S);
		Escrever(Txt(K, TEXT("nome")), KX + 12.f * S, KY + 14.f * S, 17.f, bEste ? ChamaDaArvore : PapelDaArvore);
		Paragrafo(Txt(K, TEXT("dom")), KX + 12.f * S, KY + 44.f * S, Larga - 24.f * S, 13.f, PalidoDaArvore);
		const TArray<TSharedPtr<FJsonValue>>* Sabe = nullptr;
		if (K->TryGetArrayField(TEXT("habilidades"), Sabe) && Sabe)
			for (int32 k = 0; k < Sabe->Num(); ++k) Imagem(FName(*(*Sabe)[k]->AsString()), KX + 12.f * S + k * 50.f * S, KY + 164.f * S, 44.f * S, 44.f * S);
		if (bProva) Botao(bEste ? FString(TEXT("Devolver")) : FString(TEXT("Provar")), KX + 12.f * S, KY + 222.f * S, Larga - 24.f * S, 36.f * S, false, [Z, Id, bEste]() { Z->Trilhar(TEXT("provar"), bEste ? FString(TEXT("aprendiz")) : Id); });
		if (bEscolhe)
		{
			const bool bCerteza = Z->CaminhoCerto == Id;            // não tem volta: pede dois cliques
			Botao(bCerteza ? FString(TEXT("Tenho certeza")) : FString(TEXT("Escolher")), KX + 12.f * S, KY + 268.f * S, Larga - 24.f * S, 38.f * S, true, [Z, Id, bCerteza]()
			{
				if (bCerteza) Z->Trilhar(TEXT("escolher"), Id);
				else Z->CaminhoCerto = Id;
			});
		}
	}
}
