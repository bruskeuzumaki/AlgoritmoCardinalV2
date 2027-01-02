// O mapa aberto: pergaminho em branco que se enche por onde você anda, com as missões marcadas por região.
#include "CardinalHud.h"
#include "Criatura.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Fundo.h"
#include "Masmorra.h"
#include "Mundo.h"
#include "Zona.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"

using namespace Leitura;

namespace
{
	const FLinearColor Texto(0.93f, 0.88f, 0.76f), Titulo(0.95f, 0.65f, 0.2f), Fraco(0.58f, 0.52f, 0.43f), Ouro(1.f, 0.72f, 0.12f), Pronta(0.3f, 0.85f, 0.35f), DoGrupo(0.25f, 0.85f, 0.4f);
	constexpr double Mundo_ = 102400.0, ValeX = -51200.0, ValeY = -8000.0;       // cm: o lado de um ladrilho e o canto noroeste do vale (o ladrilho de origem) no Unreal
}

void ACardinalHud::Letreiro(ACardinalZona* Z, float W, float H)
{
	const float Idade = static_cast<float>(GetWorld()->GetTimeSeconds()) - Z->LetreiroEm;
	const float Fica = Z->LetreiroFica();
	if (Idade > Fica || Z->Painel != EPainel::Nenhum) return;
	const float Alfa = FMath::Clamp(FMath::Min(Idade / 0.7f, (Fica - Idade) / 1.3f), 0.f, 1.f), Y = H * 0.215f;
	Escrever(Z->Letreiro, W / 2.f, Y, 46.f, FLinearColor(1.f, 0.86f, 0.55f, Alfa), true);
	DrawRect(FLinearColor(0.95f, 0.65f, 0.2f, 0.7f * Alfa), W / 2.f - 130.f * S, Y + 64.f * S, 260.f * S, 2.f * S);
	Escrever(Z->LetreiroMenor, W / 2.f, Y + 74.f * S, 19.f, FLinearColor(0.93f, 0.88f, 0.76f, Alfa), true);
	if (Z->LetreiroTemPontos()) Escrever(Z->LetreiroPontos, W / 2.f, Y + 104.f * S, 20.f, FLinearColor(1.f, 0.76f, 0.34f, Alfa), true);
}

void ACardinalHud::PedacoDoMundo(FName Nome, const FVector2D& Canto, double Lado, const FVector2D& Janela, double Vista, float MX, float MY, float Tela)
{
	UTexture2D* T = Textura(Nome);
	const double X0 = FMath::Max(Canto.X, Janela.X), Y0 = FMath::Max(Canto.Y, Janela.Y), X1 = FMath::Min(Canto.X + Lado, Janela.X + Vista), Y1 = FMath::Min(Canto.Y + Lado, Janela.Y + Vista);
	if (!T || X1 <= X0 || Y1 <= Y0) return;
	const double K = Tela / Vista;
	DrawTexture(T, MX + static_cast<float>((X0 - Janela.X) * K), MY + static_cast<float>((Y0 - Janela.Y) * K), static_cast<float>((X1 - X0) * K), static_cast<float>((Y1 - Y0) * K),
		static_cast<float>((X0 - Canto.X) / Lado), static_cast<float>((Y0 - Canto.Y) / Lado), static_cast<float>((X1 - X0) / Lado), static_cast<float>((Y1 - Y0) / Lado), FLinearColor::White, BLEND_Opaque);
}

void ACardinalHud::Mapa(ACardinalZona* Z, float W, float H)
{
	const float Lado = FMath::Min(H - 190.f * S, 860.f * S), Faixa = 372.f * S, M = 24.f * S;
	const float L = Lado + Faixa + 3.f * M, A = Lado + 2.f * M + 44.f * S, X = (W - L) / 2.f, Y = (H - A) / 2.f - 14.f * S;
	Caixa(X, Y, L, A);
	const float MX = X + M, MY = Y + M + 44.f * S, T = static_cast<float>(GetWorld()->GetTimeSeconds());
	Escrever(TEXT("O primeiro Andar"), MX, Y + 18.f * S, 28.f, Titulo);
	Escrever(TEXT("clique para pôr ou tirar uma bandeira"), MX + 250.f * S, Y + 30.f * S, 14.f, Fraco);
	Botao(TEXT("Perto"), MX + Lado - 248.f * S, Y + 18.f * S, 78.f * S, 34.f * S, VistaDoMapa < 30000.0, [this]() { VistaDoMapa = 18000.0; });
	Botao(TEXT("Longe"), MX + Lado - 164.f * S, Y + 18.f * S, 78.f * S, 34.f * S, VistaDoMapa >= 30000.0 && VistaDoMapa < 90000.0, [this]() { VistaDoMapa = 42000.0; });
	Botao(TEXT("Tudo"), MX + Lado - 80.f * S, Y + 18.f * S, 80.f * S, 34.f * S, VistaDoMapa > 90000.0, [this]() { VistaDoMapa = Mundo_; });
	Botao(TEXT("Fechar (M)"), X + L - M - 120.f * S, Y + 18.f * S, 120.f * S, 36.f * S, false, [Z]() { Z->Fechar(); });
	// a janela segue você, sem sair da borda do Andar; lá embaixo, na masmorra, ela para na boca do Depósito
	const AMasmorra* Fundo_ = Z->Deposito();
	const bool bEmbaixo = Z->Embaixo();
	const double Vista = VistaDoMapa;
	const FVector Foco = Z->NoFundo() ? Z->Pedreira()->OndeSeEntra() : bEmbaixo ? Fundo_->OndeSeEntra() : Z->Voce() ? Z->Voce()->GetActorLocation() : FVector::ZeroVector;
	// o ladrilho que o servidor desenhou: `canto` é o sudoeste dele em metros do Andar (x, z); o noroeste, no Unreal, é x e z mais o lado, com `Mundo::Recuo`
	double MundoX = ValeX, MundoY = ValeY;
	const TArray<TSharedPtr<FJsonValue>>* CantoDoLadrilho = nullptr;
	if (Z->MapaVisto.IsValid() && Z->MapaVisto->TryGetArrayField(TEXT("canto"), CantoDoLadrilho) && CantoDoLadrilho && CantoDoLadrilho->Num() >= 2)
	{
		// sem `Mundo::Desvio` de propósito: embaixo (masmorra e salão) ele não é zero, e o mapa segue preso ao ladrilho como antes
		MundoX = (*CantoDoLadrilho)[0]->AsNumber() * 100.0;
		MundoY = (Mundo::Recuo - ((*CantoDoLadrilho)[1]->AsNumber() + Mundo_ / 100.0)) * 100.0;
	}
	const FVector2D Janela(FMath::Clamp(Foco.X - Vista / 2.0, MundoX, MundoX + Mundo_ - Vista), FMath::Clamp(Foco.Y - Vista / 2.0, MundoY, MundoY + Mundo_ - Vista));
	PedacoDoMundo(TEXT("mapa_terras"), FVector2D(ValeX, ValeY), Mundo_, Janela, Vista, MX, MY, Lado);
	if (Vista < 60000.0) PedacoDoMundo(TEXT("mapa"), FVector2D(-8000.0, -8000.0), 16000.0, Janela, Vista, MX, MY, Lado);
	const auto Na = [&](const FVector& P) { return FVector2D(MX + (P.X - Janela.X) / Vista * Lado, MY + (P.Y - Janela.Y) / Vista * Lado); };
	const auto NaJanela = [&](const FVector2D& P, float Folga) { return P.X > MX + Folga && P.X < MX + Lado - Folga && P.Y > MY + Folga && P.Y < MY + Lado - Folga; };

	// o que falta ver: pergaminho, com a borda desfeita entre uma célula e outra
	TArray<FString> Visto;
	const TArray<TSharedPtr<FJsonValue>>* Lidas = nullptr;
	if (Z->MapaVisto.IsValid() && Z->MapaVisto->TryGetArrayField(TEXT("visto"), Lidas) && Lidas)
		for (const TSharedPtr<FJsonValue>& Linha : *Lidas) Visto.Add(Linha->AsString());
	const int32 N = Visto.Num();
	const auto Viu = [&](int32 I, int32 J) { return I >= 0 && J >= 0 && J < N && I < Visto[J].Len() && Visto[J][I] == TEXT('1') ? 1.f : 0.f; };
	UTexture2D* Papel = Textura(TEXT("pergaminho"));
	constexpr int32 Partes = 128;
	const float P_ = Lado / Partes;
	for (int32 V = 0; V < Partes; ++V)
	{
		int32 De = 0;
		float Anterior = -1.f;
		for (int32 U = 0; U <= Partes; ++U)
		{
			float Alfa = -1.f;
			if (U < Partes)
			{
				Alfa = 1.f;
				if (N > 0)
				{
					// J cresce para o norte; V, para o sul
					const float FI = static_cast<float>((Janela.X + (U + 0.5) / Partes * Vista - MundoX) / Mundo_ * N - 0.5);
					const float FJ = static_cast<float>((1.0 - (Janela.Y + (V + 0.5) / Partes * Vista - MundoY) / Mundo_) * N - 0.5);
					const int32 I = FMath::FloorToInt32(FI), J = FMath::FloorToInt32(FJ);
					const float A_ = FI - I, B_ = FJ - J;
					Alfa = 1.f - FMath::Lerp(FMath::Lerp(Viu(I, J), Viu(I + 1, J), A_), FMath::Lerp(Viu(I, J + 1), Viu(I + 1, J + 1), A_), B_);
					Alfa = FMath::RoundToFloat(Alfa * Alfa * (3.f - 2.f * Alfa) * 16.f) / 16.f;       // degraus iguais se juntam num retângulo só
				}
			}
			if (Alfa == Anterior) continue;
			if (Anterior > 0.01f)
			{
				const float QX = MX + De * P_, QL = (U - De) * P_;
				if (Papel) DrawTexture(Papel, QX, MY + V * P_, QL, P_, static_cast<float>(De) / Partes, static_cast<float>(V) / Partes, static_cast<float>(U - De) / Partes, 1.f / Partes, FLinearColor(1.f, 1.f, 1.f, Anterior), BLEND_Translucent);
				else DrawRect(FLinearColor(0.30f, 0.22f, 0.13f, Anterior), QX, MY + V * P_, QL, P_);
			}
			De = U;
			Anterior = Alfa;
		}
	}
	Botoes.Add({MX, MY, Lado, Lado, [this, Z, MX, MY, Lado, Janela, Vista]()
	{
		const FVector Onde(Janela.X + static_cast<double>((MouseX - MX) / Lado) * Vista, Janela.Y + static_cast<double>((MouseY - MY) / Lado) * Vista, 0.0);
		Z->bBandeira = !(Z->bBandeira && FVector::Dist2D(Z->Bandeira, Onde) < Vista * 0.03);
		Z->Bandeira = Onde;
		Z->SomDaTela(TEXT("alvo"));
	}});

	// regiões: as das missões em ouro, sempre; as outras só depois de vistas
	FString Ficha, FichaMenor, FichaCaca;
	const TSet<FString> Pedidas = Z->RegioesDasMissoes();
	const FObj Fartura = Sub(Z->MapaVisto, TEXT("fartura"));
	for (const FRegiao& R : Z->Regioes)
	{
		const bool bPedida = Pedidas.Contains(R.Id);
		const int32 CI = FMath::FloorToInt32((R.Centro.X - MundoX) / Mundo_ * N), CJ = FMath::FloorToInt32((1.0 - (R.Centro.Y - MundoY) / Mundo_) * N);
		if (!bPedida && Viu(CI, CJ) < 0.5f) continue;
		const FVector2D P = Na(R.Centro);
		const float Raio = R.Raio / static_cast<float>(Vista) * Lado, PX = static_cast<float>(P.X), PY = static_cast<float>(P.Y);
		if (!NaJanela(P, Raio * 0.6f)) continue;
		const float Respira = bPedida ? 0.82f + 0.18f * FMath::Sin(T * 2.4f) : 0.42f;
		Imagem(TEXT("mp_area"), PX - Raio, PY - Raio, 2.f * Raio, 2.f * Raio, bPedida ? FLinearColor(Ouro.R, Ouro.G, Ouro.B, Respira) : FLinearColor(1.f, 0.95f, 0.8f, Respira));
		Escrever(R.Nome, PX, PY - 14.f * S, bPedida ? 20.f : 16.f, bPedida ? FLinearColor(1.f, 0.88f, 0.5f) : Texto, true);
		if (FVector2D::Distance(P, FVector2D(MouseX, MouseY)) < Raio)
		{
			Ficha = R.Nome;
			FichaMenor = TEXT("Terra de ") + R.Nativo;
			FichaCaca = Txt(Fartura, *R.Id);
		}
	}
	for (const FObj& U : Lista(Z->MapaVisto, TEXT("lugares")))
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (!U->TryGetArrayField(TEXT("pos"), V) || !V || V->Num() < 2) continue;
		// o servidor fala em metros a partir da vila, que fica 40 m ao sul do centro
		const FVector2D P = Na(FVector((*V)[0]->AsNumber() * 100.0, (40.0 - (*V)[1]->AsNumber()) * 100.0, 0.0));
		if (!NaJanela(P, 10.f * S)) continue;
		const FString Icone = Txt(U, TEXT("icone"));
		const float I = (Icone == TEXT("mp_vestigio") ? 24.f : Icone == TEXT("mp_boato") ? 58.f : 38.f) * S, PX = static_cast<float>(P.X) - I / 2.f, PY = static_cast<float>(P.Y) - I / 2.f;
		Imagem(FName(*Icone), PX, PY, I, I);
		if (MouseEm(PX, PY, I, I))
		{
			Ficha = Txt(U, TEXT("nome"));
			FichaMenor = Icone == TEXT("mp_vestigio") ? TEXT("Você já examinou. Está no diário (J)") : Icone == TEXT("mp_fornalha") ? TEXT("Acesa. De outra fornalha se chega aqui") : Icone == TEXT("mp_fornalha_fria") ? TEXT("Está fria") : Icone == TEXT("mp_boato") ? TEXT("Boato. Pode ser por aqui, ou não") : Icone == TEXT("mp_certo") ? TEXT("Ória garante que é aqui") : Icone == TEXT("mp_ouvido") ? TEXT("Compra e vende o que se viu") : TEXT("");
			FichaCaca.Empty();
		}
	}
	FVector DaJornada;
	float Largura = 0.f;
	if (Z->TemMarcaDaJornada(DaJornada, Largura) && NaJanela(Na(DaJornada), 10.f * S))
	{
		// uma luz que respira: o próximo passo
		const FVector2D P = Na(DaJornada);
		const float I = (40.f + 8.f * FMath::Sin(T * 3.f)) * S;
		Imagem(TEXT("ponto"), static_cast<float>(P.X) - I / 2.f, static_cast<float>(P.Y) - I / 2.f, I, I, FLinearColor(1.f, 0.9f, 0.55f, 0.55f));
	}
	// Ler o Rastro: os bichos de longe, e em outra cor e maiores os que são únicos
	const auto Pontilhar = [&](const TArray<FVector>& Quais, const FLinearColor& Cor, float Tamanho)
	{
		for (const FVector& Um : Quais)
		{
			const FVector2D P = Na(Um);
			if (NaJanela(P, 4.f * S)) Imagem(TEXT("ponto"), static_cast<float>(P.X) - Tamanho / 2.f, static_cast<float>(P.Y) - Tamanho / 2.f, Tamanho, Tamanho, Cor);
		}
	};
	Pontilhar(Z->RastroLido, FLinearColor(0.62f, 0.85f, 0.35f), 13.f * S);
	Pontilhar(Z->RastroUnico, FLinearColor(1.f, 0.35f, 0.9f), 21.f * S);
	if (Z->bBandeira && NaJanela(Na(Z->Bandeira), 4.f * S))
	{
		const FVector2D P = Na(Z->Bandeira);
		Imagem(TEXT("mp_marca"), static_cast<float>(P.X) - 13.f * S, static_cast<float>(P.Y) - 34.f * S, 38.f * S, 38.f * S);
	}
	if (!bEmbaixo)
	{
		for (const auto& Par : Z->Outros())
			if (Par.Value && Par.Value->bDoGrupo)
			{
				const FVector2D P = Na(Par.Value->GetActorLocation());
				if (!NaJanela(P, 6.f * S)) continue;
				Imagem(TEXT("ponto"), static_cast<float>(P.X) - 10.f * S, static_cast<float>(P.Y) - 10.f * S, 20.f * S, 20.f * S, DoGrupo);
				Escrever(Par.Value->Nome, static_cast<float>(P.X), static_cast<float>(P.Y) + 10.f * S, 13.f, DoGrupo, true);
			}
		if (const AJogador* Eu = Z->Voce())
		{
			const FVector2D P = Na(Eu->GetActorLocation());
			Imagem(TEXT("seta"), static_cast<float>(P.X) - 16.f * S, static_cast<float>(P.Y) - 16.f * S, 32.f * S, 32.f * S, FLinearColor::White, static_cast<float>(Eu->GetActorRotation().Yaw) + 90.f);
		}
	}

	// ao lado: o que você tem para fazer, e onde
	const float FX = MX + Lado + M;
	float C = MY;
	if (bEmbaixo) C += Paragrafo(TEXT("Você está debaixo da terra. Daqui, este mapa só serve para lembrar o caminho de volta."), FX, C, Faixa, 16.f, FLinearColor(0.75f, 0.5f, 1.f)) + 16.f * S;
	if (Z->TemJornada())
	{
		Escrever(Txt(Z->Jornada, TEXT("titulo")), FX, C, 22.f, Titulo);
		C += 34.f * S;
		C += Paragrafo(Txt(Z->Jornada, TEXT("texto")), FX, C, Faixa, 15.f, Texto) + 8.f * S;
		Botao(TEXT("Esconder a missão principal"), FX, C, 270.f * S, 32.f * S, false, [Z]() { Z->SeguirJornada(false); });
		C += 52.f * S;
	}
	else if (!bEmbaixo)
	{
		Botao(TEXT("Mostrar a missão principal"), FX, C, 270.f * S, 32.f * S, false, [Z]() { Z->SeguirJornada(true); });
		C += 48.f * S;
	}
	Escrever(TEXT("Suas missões"), FX, C, 22.f, Titulo);
	C += 38.f * S;
	const TArray<FObj> Meus = Lista(Z->Quadro, TEXT("meus"));
	if (Meus.Num() == 0) C += Paragrafo(TEXT("Nenhuma por enquanto. A Mestra da Guilda, na vila, sempre tem trabalho."), FX, C, Faixa, 16.f, Fraco);
	for (const FObj& U : Meus)
	{
		const bool bPronto = Sim(U, TEXT("pronto")), bCaca = Txt(U, TEXT("tipo")) == TEXT("caca");
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.04f), FX - 8.f * S, C - 6.f * S, Faixa + 8.f * S, 84.f * S);
		DrawRect(bPronto ? Pronta : Ouro, FX - 8.f * S, C - 6.f * S, 3.f * S, 84.f * S);
		Escrever(Txt(U, TEXT("titulo")).Left(44), FX + 4.f * S, C, 16.f, Texto);
		Escrever(bPronto ? FString(TEXT("Feito")) : bCaca ? FString::Printf(TEXT("%d de %d"), Int(U, TEXT("feitos")), Int(U, TEXT("total"))) : FString(TEXT("Encomenda")), FX + 4.f * S, C + 25.f * S, 14.f, bPronto ? Pronta : Fraco);
		FString Onde = bPronto ? FString(TEXT("Volte à Mestra da Guilda")) : bCaca ? FString() : FString(TEXT("Forje na oficina da vila"));
		const TArray<TSharedPtr<FJsonValue>>* Rs = nullptr;
		if (!bPronto && U->TryGetArrayField(TEXT("regioes"), Rs) && Rs && Rs->Num() > 0)
		{
			// o mesmo bicho vive em mais de um lugar: conta o nome do mais perto
			const FRegiao* Uma = nullptr;
			for (const TSharedPtr<FJsonValue>& Id : *Rs)
				if (const FRegiao* G = Z->Regiao(Id->AsString()); G && (!Uma || FVector::Dist2D(G->Centro, Foco) < FVector::Dist2D(Uma->Centro, Foco))) Uma = G;
			Onde = Uma ? Uma->Nome + (Rs->Num() > 1 ? TEXT(", entre outros lugares") : TEXT("")) : FString();
		}
		Escrever(Onde, FX + 4.f * S, C + 47.f * S, 15.f, bPronto ? Pronta : Ouro);
		C += 96.f * S;
		if (C > MY + Lado - 190.f * S) break;
	}
	if (!Ficha.IsEmpty())
	{
		const float FY = MY + Lado - 132.f * S;
		DrawRect(FLinearColor(0.35f, 0.24f, 0.10f, 0.35f), FX - 8.f * S, FY - 10.f * S, Faixa + 8.f * S, 142.f * S);
		Escrever(Ficha, FX + 4.f * S, FY, 21.f, Titulo);
		Escrever(FichaMenor, FX + 4.f * S, FY + 31.f * S, 15.f, Texto);
		Paragrafo(FichaCaca, FX + 4.f * S, FY + 58.f * S, Faixa - 8.f * S, 14.f, Fraco);
	}
}
