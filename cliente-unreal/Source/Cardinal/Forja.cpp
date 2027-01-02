#include "Forja.h"
#include "Alquimia.h"
#include "Efeitos.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Zona.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "UObject/UObjectGlobals.h"

using namespace Leitura;

namespace
{
	const FLinearColor Creme(0.93f, 0.88f, 0.76f), Brilhante(0.95f, 0.65f, 0.2f), Alarme(1.f, 0.2f, 0.12f), Apagado(0.6f, 0.54f, 0.45f);

	struct FTom { const TCHAR* Nome; FLinearColor Cor; bool bQuente; };
	const FTom Tons[] = {
		{TEXT("fria"), FLinearColor(0.070f, 0.069f, 0.078f), false}, {TEXT("vermelho escuro"), FLinearColor(0.147f, 0.010f, 0.005f), false},
		{TEXT("vermelho cereja"), FLinearColor(0.392f, 0.014f, 0.010f), false}, {TEXT("vermelho claro"), FLinearColor(0.687f, 0.056f, 0.023f), true},
		{TEXT("laranja"), FLinearColor(0.871f, 0.195f, 0.013f), true}, {TEXT("amarelo"), FLinearColor(0.931f, 0.539f, 0.034f), true},
		{TEXT("amarelo claro"), FLinearColor(0.965f, 0.784f, 0.254f), true}, {TEXT("branco"), FLinearColor(1.f, 0.939f, 0.807f), true}};

	struct FOxido { const TCHAR* Nome; const TCHAR* Dito; float Graus; FLinearColor Cor; };
	const FOxido Oxidos[] = {
		{TEXT("palha_clara"), TEXT("palha clara"), 220.f, FLinearColor(0.807f, 0.694f, 0.352f)}, {TEXT("palha"), TEXT("palha"), 240.f, FLinearColor(0.694f, 0.479f, 0.144f)},
		{TEXT("marrom"), TEXT("marrom"), 260.f, FLinearColor(0.392f, 0.147f, 0.045f)}, {TEXT("purpura"), TEXT("púrpura"), 280.f, FLinearColor(0.195f, 0.045f, 0.195f)},
		{TEXT("azul"), TEXT("azul"), 300.f, FLinearColor(0.042f, 0.102f, 0.392f)}, {TEXT("azul_claro"), TEXT("azul-claro"), 320.f, FLinearColor(0.144f, 0.323f, 0.687f)}};

	const FTom& TomDe(const FString& Nome)
	{
		for (const FTom& T : Tons) if (Nome == T.Nome) return T;
		return Tons[0];
	}

	TArray<float> Numeros(const FObj& O, const TCHAR* Campo)
	{
		TArray<float> Saida;
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (O.IsValid() && O->TryGetArrayField(Campo, V) && V)
			for (const TSharedPtr<FJsonValue>& Item : *V) Saida.Add(Item.IsValid() ? static_cast<float>(Item->AsNumber()) : 0.f);
		return Saida;
	}

	FString Pontos(const TArray<FInstante>& Lista_)
	{
		TArray<FString> Partes;
		for (const FInstante& P : Lista_) Partes.Add(FString::Printf(TEXT("[%.4f,%.4f,%.4f]"), P.X, P.Y, P.T));
		return TEXT("[") + FString::Join(Partes, TEXT(",")) + TEXT("]");
	}
}

AForja::AForja()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
	Oficina = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Oficina"));
	Oficina->SetupAttachment(Raiz);
	Brasa = CreateDefaultSubobject<UPointLightComponent>(TEXT("Brasa"));
	Brasa->SetupAttachment(Raiz);
	Brasa->SetRelativeLocation(FVector(170.f, 10.f, 90.f));
	Brasa->SetLightColor(FLinearColor(1.f, 0.38f, 0.1f));
	Brasa->SetAttenuationRadius(900.f);
	Brasa->SetCastShadows(false);
}

void AForja::BeginPlay()
{
	Super::BeginPlay();
	SetActorLocation(Mundo::NoChao(GetWorld(), Mundo::DoServidor(7.5, 4.5)));
	Oficina->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/oficina.oficina"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	Mundo::Solidificar(Oficina);
}

float AForja::Agora() const { return static_cast<float>(FPlatformTime::Seconds() - Zero); }
bool AForja::NaForja() const { return Estado == EForja::Bancada && Txt(Retrato, TEXT("fase")) == TEXT("forja"); }
bool AForja::NaBigorna() const { return NaForja() && Txt(Retrato, TEXT("onde")) == TEXT("bigorna"); }
bool AForja::PodeRevenir() const { return Estado == EForja::Bancada && Sim(Retrato, TEXT("temperada")) && !Sim(Retrato, TEXT("revenida")) && !Sim(Retrato, TEXT("trincou")); }

float AForja::Carga() const
{
	if (CargaDesde < 0.f) return -1.f;
	const float Plena = FMath::Max(0.1f, static_cast<float>(Num(Sub(Inicio, TEXT("regras")), TEXT("carga_plena"))));
	return FMath::Clamp((Agora() - CargaDesde) / Plena, 0.f, 1.f);
}

// --- abrir, escolher, acender ----------------------------------------------------------------------------

void AForja::CursorPreso(bool bPreso)
{
	// na bancada o martelo segue o cursor mesmo com o botão apertado; fora dela, segurar o botão gira a câmera
	if (APlayerController* C = GetWorld()->GetFirstPlayerController())
	{
		FInputModeGameAndUI Modo;
		Modo.SetHideCursorDuringCapture(bPreso);
		C->SetInputMode(Modo);
		C->bShowMouseCursor = true;
	}
}

void AForja::Abrir()
{
	MudouNoQuadro = GFrameCounter;
	Estado = bNoMeio ? EForja::Bancada : EForja::Escolha;
	bNoMeio = false;
	Problema.Empty();
	CursorPreso(false);
	Seletor = ESeletor::Nenhum;
	bEmLote = false;
	if (Estado != EForja::Escolha) return;
	Catalogo.Reset();                                    // a mochila mudou desde a última vez: melhor esperar que mostrar a de antes
	BuscarOficina();
}

void AForja::Esquecer()
{
	Catalogo.Reset();
	QualReceita.Empty();
	QualMaterial.Empty();
	QualComplemento.Empty();
	bNoMeio = false;
}

void AForja::BuscarOficina()
{
	if (!Zona.IsValid() || bProcurando) return;
	bProcurando = true;
	const TWeakObjectPtr<AForja> Eu(this);
	Zona->PedirComChave(TEXT("/api/forja/oficina"), FString(),
		[Eu](const FObj& R)
		{
			AForja* F = Eu.Get();
			if (!F) return;
			F->bProcurando = false;
			F->Problema.Empty();
			F->Catalogo = R;
			F->AcertarEscolha(true);
		},
		[Eu](const FString& Motivo)
		{
			AForja* F = Eu.Get();
			if (!F) return;
			F->bProcurando = false;
			F->Problema = Motivo.Contains(TEXT("encontrad")) ? FString(TEXT("O servidor é mais antigo que o jogo. Feche-o, atualize e abra de novo.")) : ACardinalZona::FraseDaJanela(Motivo);
		});
}

void AForja::AcertarEscolha(bool bTrocarMetal)
{
	const TArray<FObj> Receitas = Lista(Catalogo, TEXT("receitas"));
	if (Receitas.Num() == 0) return;
	FObj Minha;
	for (const FObj& R : Receitas) if (Txt(R, TEXT("id")) == QualReceita) Minha = R;
	if (!Minha.IsValid())
	{
		// a primeira vez: a arma da pessoa que já dá para fazer; a lista vem com as dela na frente
		Minha = Receitas[0];
		for (const FObj& R : Receitas)
			if (Txt(R, TEXT("grupo")) == TEXT("sua") && Sim(R, TEXT("da"))) { Minha = R; break; }
		QualReceita = Txt(Minha, TEXT("id"));
	}
	bool bBasta = false, bExiste = false;
	const TArray<FObj> Metais = Lista(Minha, TEXT("metais"));
	for (const FObj& M : Metais)
		if (Txt(M, TEXT("id")) == QualMaterial)
		{
			bExiste = true;
			bBasta = Txt(M, TEXT("falta")).IsEmpty();
		}
	if (Metais.Num() > 0 && (!bExiste || (bTrocarMetal && !bBasta)))
	{
		if (!bExiste) QualMaterial = Txt(Metais[0], TEXT("id"));
		for (const FObj& M : Metais)
			if (Txt(M, TEXT("falta")).IsEmpty()) { QualMaterial = Txt(M, TEXT("id")); break; }
	}
	bool bTem = false;
	for (const FObj& U : Lista(Catalogo, TEXT("complementos"))) bTem |= Txt(U, TEXT("id")) == QualComplemento;
	if (!bTem || Txt(Minha, TEXT("arma")).IsEmpty()) QualComplemento.Empty();
}

void AForja::EscolherComplemento(const FString& Material)
{
	QualComplemento = Material;
	Problema.Empty();
	AbrirSeletor(ESeletor::Nenhum);
}

void AForja::AbrirSeletor(ESeletor Qual)
{
	Seletor = Qual;
	PaginaDoSeletor = 0;
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("alvo"));
}

void AForja::VerOLote(bool bLote)
{
	if (bEmLote == bLote || !Zona.IsValid()) return;
	bEmLote = bLote;
	Seletor = ESeletor::Nenhum;
	Problema.Empty();
	if (bLote)
	{
		if (AAlquimia* DoLote = Zona->Alquimista())
		{
			DoLote->Problema.Empty();
			DoLote->BuscarFila();
		}
	}
	else BuscarOficina();
	Zona->SomDaTela(TEXT("alvo"));
}

void AForja::Fechar()
{
	MudouNoQuadro = GFrameCounter;
	bNoMeio = Estado == EForja::Bancada;
	SoltarRevenir();
	CargaDesde = -1.f;
	bTrazendo = bLixando = false;
	Estado = EForja::Fechada;
	CursorPreso(true);
}

void AForja::Escolher(const FString& Receita, const FString& Material)
{
	if (!Receita.IsEmpty()) QualReceita = Receita;
	if (!Material.IsEmpty()) QualMaterial = Material;
	Seletor = ESeletor::Nenhum;
	Problema.Empty();
	AcertarEscolha(Material.IsEmpty());
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("alvo"));
}

void AForja::Acender()
{
	if (!Zona.IsValid() || bPedindo || bProcurando || !Catalogo.IsValid()) return;
	bPedindo = true;
	Problema = TEXT("Acendendo...");
	const TWeakObjectPtr<AForja> Eu(this);
	Zona->PedirComChave(TEXT("/api/forja/iniciar"), FString::Printf(TEXT(",\"receita\":\"%s\",\"material\":\"%s\",\"dispositivo\":\"mouse\",\"complemento\":\"%s\""), *QualReceita, *QualMaterial, *QualComplemento),
		[Eu](const FObj& I)
		{
			AForja* F = Eu.Get();
			if (F) F->bPedindo = false;
			if (!F || F->Estado != EForja::Escolha) return;
			F->Inicio = I;
			F->IdDaForja = Txt(I, TEXT("forja"));
			F->Titulo = Txt(Sub(I, TEXT("receita")), TEXT("titulo")) + TEXT("  ·  ") + Txt(I, TEXT("material")).Replace(TEXT("_"), TEXT(" "));
			F->Alvo = Numeros(Sub(I, TEXT("receita")), TEXT("perfil_alvo"));
			F->Zero = FPlatformTime::Seconds();
			F->Fila.Empty();
			F->Toques.Empty();
			F->Traco.Empty();
			F->Lixa.Empty();
			F->Recados.Empty();
			F->Pelicula.Empty();
			F->Resultado.Reset();
			F->CargaDesde = F->RevenirDesde = -1.f;
			F->XDaTecla = 0.5f;
			F->ProximoEnvio = 0.f;
			F->bEnviando = F->bConcluindo = F->bTrazendo = F->bLixando = false;
			F->Problema.Empty();
			F->Estado = EForja::Bancada;
			F->Receber(Sub(I, TEXT("retrato")));
		},
		[Eu](const FString& Motivo)
		{
			if (AForja* F = Eu.Get())
			{
				F->bPedindo = false;
				const FString Frase = ACardinalZona::FraseDaJanela(Motivo);
				F->Problema = TEXT("Não deu para acender: ") + Frase.Left(1).ToLower() + Frase.Mid(1);
			}
		});
}

// --- o que se faz na bancada --------------------------------------------------------------------------------

void AForja::AlternarFogo()
{
	if (!NaForja()) return;
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"peca\",\"t\":%.3f,\"onde\":\"%s\"}"), Agora(), Txt(Retrato, TEXT("onde")) == TEXT("fogo") ? TEXT("bigorna") : TEXT("fogo")));
}

void AForja::Fole(float Nivel)
{
	if (!NaForja()) return;
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"fole\",\"t\":%.3f,\"nivel\":%.2f}"), Agora(), Nivel));
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("fole"), 0.8f + 0.4f * Nivel);
}

void AForja::Temperar(const TCHAR* Meio)
{
	if (NaForja()) Fila.Add(FString::Printf(TEXT("{\"tipo\":\"temperar\",\"t\":%.3f,\"meio\":\"%s\"}"), Agora(), Meio));
}

void AForja::Normalizar()
{
	if (NaForja()) Fila.Add(FString::Printf(TEXT("{\"tipo\":\"normalizar\",\"t\":%.3f}"), Agora()));
}

void AForja::ComecarRevenir()
{
	if (PodeRevenir() && RevenirDesde < 0.f) RevenirDesde = Agora();
}

void AForja::SoltarRevenir()
{
	if (RevenirDesde < 0.f) return;
	const double Maximo = Num(Sub(Sub(Inicio, TEXT("regras")), TEXT("revenir")), TEXT("max"));
	const float Ate = FMath::Min(Agora(), RevenirDesde + (Maximo > 0.0 ? static_cast<float>(Maximo) : 40.f));
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"revenir\",\"t0\":%.3f,\"t\":%.3f}"), RevenirDesde, Ate));
	RevenirDesde = -1.f;
}

void AForja::AlternarRevenir()
{
	if (RevenirDesde < 0.f) ComecarRevenir();
	else SoltarRevenir();
}

void AForja::EncerrarToques()
{
	if (Toques.Num() >= 2) Fila.Add(TEXT("{\"tipo\":\"lixa_tecla\",\"toques\":[") + FString::Join(Toques, TEXT(",")) + TEXT("]}"));
	Toques.Empty();
}

void AForja::Teclado()
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	if (!C || GFrameCounter == MudouNoQuadro) return;
	if (C->WasInputKeyJustPressed(EKeys::E))
	{
		if (Estado == EForja::Escolha && Seletor != ESeletor::Nenhum) AbrirSeletor(ESeletor::Nenhum);      // um passo de cada vez
		else Fechar();
		return;
	}
	if (Estado == EForja::Escolha && Seletor == ESeletor::Nenhum && !bEmLote && C->WasInputKeyJustPressed(EKeys::Enter)) Acender();
	if (Estado != EForja::Bancada) return;
	if (C->WasInputKeyJustPressed(EKeys::Enter) && Int(Retrato, TEXT("golpes")) > 0) Concluir();      // o Enter que acendeu a forja, apertado duas vezes, não termina a peça crua
	if (C->WasInputKeyJustPressed(EKeys::F)) AlternarFogo();
	if (C->WasInputKeyJustPressed(EKeys::One)) Fole(0.3f);
	if (C->WasInputKeyJustPressed(EKeys::Two)) Fole(0.6f);
	if (C->WasInputKeyJustPressed(EKeys::Three)) Fole(0.9f);
	if (C->WasInputKeyJustPressed(EKeys::Z)) Temperar(TEXT("ar"));
	if (C->WasInputKeyJustPressed(EKeys::X)) Temperar(TEXT("oleo"));
	if (C->WasInputKeyJustPressed(EKeys::C)) Temperar(TEXT("agua"));
	if (C->WasInputKeyJustPressed(EKeys::N)) Normalizar();
	if (C->WasInputKeyJustPressed(EKeys::R)) ComecarRevenir();
	if (C->WasInputKeyJustReleased(EKeys::R)) SoltarRevenir();
	for (const int32 Lado : {-1, 1})
	{
		if (!C->WasInputKeyJustPressed(Lado < 0 ? EKeys::Left : EKeys::Right)) continue;
		if (NaForja())
		{
			XDaTecla = FMath::Clamp(XDaTecla + Lado / 16.f, 1.f / 32.f, 31.f / 32.f);
			continue;
		}
		Toques.Add(FString::Printf(TEXT("[%.3f,%d]"), Agora(), Lado));
		UltimoToque = Agora();
		if (Zona.IsValid()) Zona->SomDaTela(TEXT("lixa"), Lado < 0 ? 0.94f : 1.06f);
		if (Toques.Num() >= 40) EncerrarToques();
	}
	if (C->WasInputKeyJustPressed(EKeys::SpaceBar) && NaBigorna() && CargaDesde < 0.f) CargaDesde = Agora();
	if (C->WasInputKeyJustReleased(EKeys::SpaceBar) && CargaDesde >= 0.f)
	{
		const float T = Agora(), Maxima = FMath::Max(0.2f, static_cast<float>(Num(Sub(Inicio, TEXT("regras")), TEXT("carga_maxima"))));
		if (T - CargaDesde >= 0.05f && NaBigorna())
		{
			Fila.Add(FString::Printf(TEXT("{\"tipo\":\"batida_carregada\",\"t0\":%.3f,\"t\":%.3f,\"x\":%.4f}"), FMath::Max(CargaDesde, T - Maxima), T, XDaTecla));
			Martelo = 1.f;
		}
		CargaDesde = -1.f;
	}
}

void AForja::Mirar()
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	float MX = 0.f, MY = 0.f;
	if (!C || !NaBigorna() || TelaEscala <= 0.f || !C->GetMousePosition(MX, MY)) return;
	if (FMath::Abs(MX - MouseAntes) < 1.f) return;
	MouseAntes = MX;
	XDaTecla = FMath::Clamp(((MX - TelaX) / TelaEscala - PX0) / (PX1 - PX0), 0.f, 1.f);
}

void AForja::Mouse()
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	float MX = 0.f, MY = 0.f;
	if (!C || TelaEscala <= 0.f || !C->GetMousePosition(MX, MY)) return;
	const float IX = (MX - TelaX) / TelaEscala, IY = (MY - TelaY) / TelaEscala, T = Agora();
	const FInstante Aqui{FMath::Clamp((IX - PX0) / (PX1 - PX0), -0.5f, 1.5f), FMath::Clamp((PTopo - IY) / PCurso, -0.3f, 1.5f), T};
	const bool bDentro = IX > 0.f && IX < 1400.f && IY > 0.f && IY < 600.f;
	if (C->WasInputKeyJustPressed(EKeys::LeftMouseButton) && bDentro)
	{
		if (NaBigorna()) { Traco.Empty(); Traco.Add(Aqui); bTrazendo = true; }
		else if (!NaForja()) { Lixa.Empty(); Lixa.Add(Aqui); bLixando = true; }
	}
	if (!C->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		bTrazendo = false;                               // um balanço que não encostou é só uma finta
		if (bLixando && Lixa.Num() >= 2 && Lixa.Last().T - Lixa[0].T > 0.2f) Fila.Add(TEXT("{\"tipo\":\"lixa\",\"pontos\":") + Pontos(Lixa) + TEXT("}"));
		bLixando = false;
		return;
	}
	if (bTrazendo && Traco.Num() > 0 && T - Traco.Last().T >= 0.004f)
	{
		const float Antes = Traco.Last().Y;
		Traco.Add(Aqui);
		if (Traco.Num() > 400) Traco.RemoveAt(0, 100);
		if (Aqui.Y <= 0.f && Antes > 0.f)
		{
			Fila.Add(TEXT("{\"tipo\":\"batida\",\"pontos\":") + Pontos(Traco) + TEXT("}"));
			Traco.Empty();
			Traco.Add({Aqui.X, 0.f, T});
		}
	}
	else if (bLixando && T - Lixa.Last().T >= 0.004f)
	{
		Lixa.Add(Aqui);
		if (T - UltimaLixa > 0.28f && FMath::Abs(Aqui.X - Lixa[Lixa.Num() - 2].X) > 0.004f)
		{
			UltimaLixa = T;
			if (Zona.IsValid()) Zona->SomDaTela(TEXT("lixa"), FMath::FRandRange(0.92f, 1.08f));
		}
		if (Lixa.Num() >= 560)
		{
			Fila.Add(TEXT("{\"tipo\":\"lixa\",\"pontos\":") + Pontos(Lixa) + TEXT("}"));
			Lixa.Empty();
			Lixa.Add(Aqui);
		}
	}
}

// --- conversa com o servidor ------------------------------------------------------------------------------------

void AForja::Enviar()
{
	if (!Zona.IsValid()) return;
	bEnviando = true;
	const FString Campos = FString::Printf(TEXT(",\"forja\":\"%s\",\"entradas\":["), *IdDaForja) + FString::Join(Fila, TEXT(",")) + TEXT("]");
	Fila.Empty();
	const TWeakObjectPtr<AForja> Eu(this);
	Zona->PedirComChave(TEXT("/api/forja/entradas"), Campos,
		[Eu](const FObj& R)
		{
			if (AForja* F = Eu.Get())
			{
				F->bEnviando = false;
				F->Receber(R);
			}
		},
		[Eu](const FString& Motivo)
		{
			AForja* F = Eu.Get();
			if (!F) return;
			F->bEnviando = false;
			if (Motivo.Contains(TEXT("desconhecida")))
			{
				F->Estado = EForja::Escolha;
				F->Problema = TEXT("O fogo apagou. Acenda de novo.");
			}
			else F->Dizer(Motivo, 0.5f, 0.6f, Alarme);
		});
}

void AForja::Receber(const FObj& R)
{
	if (!R.IsValid() || Estado != EForja::Bancada) return;
	Retrato = R;
	Perfil = Numeros(R, TEXT("perfil"));
	for (const FObj& S : Lista(R, TEXT("respostas")))
	{
		const FString Tipo = Txt(S, TEXT("tipo")), Fala = Txt(S, TEXT("resposta"));
		if (Tipo == TEXT("martelar"))
		{
			const float Forca = static_cast<float>(Num(S, TEXT("forca"))), X = static_cast<float>(Num(S, TEXT("posicao")));
			const bool bCedeu = Fala.StartsWith(TEXT("o metal")), bFrio = Fala.StartsWith(TEXT("frio"));
			Dizer(FString::Printf(TEXT("%d%%  ·  "), FMath::RoundToInt32(Forca * 100.f)) + Fala, X, 0.36f, bCedeu ? Brilhante : bFrio ? Alarme : Creme);
			Faiscar(X, bFrio ? 3 : 6 + FMath::RoundToInt32(Forca * 22.f));
			if (Zona.IsValid()) Zona->SomDaTela(TEXT("bigorna"), (bFrio ? 1.25f : 1.f) * FMath::FRandRange(0.97f, 1.03f));
			continue;
		}
		if (Tipo == TEXT("temperar") && Zona.IsValid()) Zona->SomDaTela(TEXT("chiado"));
		if (Tipo == TEXT("revenir")) Pelicula = Txt(S, TEXT("cor"));
		if (!Fala.IsEmpty()) Dizer(Fala, 0.5f, 0.5f, Sim(S, TEXT("trincou")) ? Alarme : Creme);
	}
}

void AForja::Concluir()
{
	if (Estado != EForja::Bancada || bConcluindo) return;
	EncerrarToques();
	bConcluindo = true;                                  // o Tick espera o último lote e então pede o resultado
}

void AForja::Pedir_Fim()
{
	if (!Zona.IsValid()) return;
	bEnviando = true;
	const TWeakObjectPtr<AForja> Eu(this);
	Zona->PedirComChave(TEXT("/api/forja/concluir"), FString::Printf(TEXT(",\"forja\":\"%s\""), *IdDaForja),
		[Eu](const FObj& R)
		{
			AForja* F = Eu.Get();
			if (!F) return;
			F->bEnviando = F->bConcluindo = false;
			F->Resultado = R;
			F->bNoMeio = false;
			if (F->Estado == EForja::Bancada) F->Estado = EForja::Fim;
			if (F->Zona.IsValid()) F->Zona->ObraPronta(F->Titulo, R);
		},
		[Eu](const FString& Motivo)
		{
			if (AForja* F = Eu.Get())
			{
				F->bEnviando = F->bConcluindo = false;
				F->Dizer(Motivo, 0.5f, 0.6f, Alarme);
			}
		});
}

// --- o relógio ----------------------------------------------------------------------------------------------------

void AForja::Dizer(const FString& Texto, float X, float Y, const FLinearColor& Cor)
{
	FRecado R;
	R.Texto = Texto;
	R.X = X;
	R.Y = Y;
	R.Cor = Cor;
	Recados.Add(R);
	if (Recados.Num() > 6) Recados.RemoveAt(0);
}

void AForja::Faiscar(float X, int32 Quantas)
{
	for (int32 i = 0; i < Quantas; ++i)
	{
		FFagulha F;
		F.X = PX0 + FMath::Clamp(X, 0.f, 1.f) * (PX1 - PX0);
		F.Y = PTopo + 20.f;
		F.VX = FMath::FRandRange(-420.f, 420.f);
		F.VY = FMath::FRandRange(-520.f, -90.f);
		F.Dura = F.Resta = FMath::FRandRange(0.25f, 0.7f);
		Fagulhas.Add(F);
	}
	if (Fagulhas.Num() > 160) Fagulhas.RemoveAt(0, Fagulhas.Num() - 160);
}

void AForja::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Segundos = static_cast<float>(GetWorld()->GetTimeSeconds());
	Brasa->SetIntensity(5200.f + 900.f * FMath::Sin(Segundos * 7.f) + 600.f * FMath::Sin(Segundos * 17.3f));
	if (!Aberta()) return;
	Martelo = FMath::Max(0.f, Martelo - DeltaSeconds * 5.f);
	for (int32 i = Recados.Num() - 1; i >= 0; --i)
	{
		Recados[i].Resta -= DeltaSeconds;
		Recados[i].Y += DeltaSeconds * 0.10f;
		if (Recados[i].Resta <= 0.f) Recados.RemoveAt(i);
	}
	for (int32 i = Fagulhas.Num() - 1; i >= 0; --i)
	{
		FFagulha& F = Fagulhas[i];
		F.Resta -= DeltaSeconds;
		F.VY += 1500.f * DeltaSeconds;
		F.X += F.VX * DeltaSeconds;
		F.Y += F.VY * DeltaSeconds;
		if (F.Resta <= 0.f) Fagulhas.RemoveAt(i);
	}
	if (Estado == EForja::Bancada) Mirar();              // antes do teclado: soltar Espaço bate onde o mouse está agora
	Teclado();
	if (Estado != EForja::Bancada) return;
	Mouse();
	if (Toques.Num() > 0 && Agora() - UltimoToque > 0.7f) EncerrarToques();
	if (bEnviando) return;
	if (bConcluindo && Fila.Num() == 0) Pedir_Fim();
	else if (Agora() >= ProximoEnvio)
	{
		ProximoEnvio = Agora() + 0.2f;
		Enviar();
	}
}

// --- o que a peça mostra --------------------------------------------------------------------------------------------

FLinearColor AForja::CorDaPeca() const
{
	if (RevenirDesde >= 0.f)
	{
		const FObj R = Sub(Sub(Inicio, TEXT("regras")), TEXT("revenir"));
		const float Graus = static_cast<float>(Num(R, TEXT("inicio")) + Num(R, TEXT("taxa")) * (Agora() - RevenirDesde));
		FLinearColor Cor(0.25f, 0.27f, 0.30f);
		for (const FOxido& O : Oxidos) if (Graus >= O.Graus - 5.f) Cor = O.Cor;
		return Cor;
	}
	if (Txt(Retrato, TEXT("fase")) == TEXT("forja")) return TomDe(Txt(Retrato, TEXT("cor"))).Cor;
	if (Sim(Retrato, TEXT("trincou"))) return FLinearColor(0.10f, 0.093f, 0.08f);
	for (const FOxido& O : Oxidos) if (Pelicula == O.Nome) return O.Cor;
	return FLinearColor(0.25f, 0.27f, 0.30f);
}

FString AForja::Guia() const
{
	if (RevenirDesde >= 0.f)
	{
		const FObj R = Sub(Sub(Inicio, TEXT("regras")), TEXT("revenir"));
		const float Graus = static_cast<float>(Num(R, TEXT("inicio")) + Num(R, TEXT("taxa")) * (Agora() - RevenirDesde));
		const TCHAR* Qual = nullptr;
		for (const FOxido& O : Oxidos) if (Graus >= O.Graus - 5.f) Qual = O.Dito;
		return Qual ? FString::Printf(TEXT("A película está %s. Solte R na cor que você quer."), Qual) : FString(TEXT("Esquentando devagar... ainda sem cor."));
	}
	if (Txt(Retrato, TEXT("fase")) == TEXT("forja"))
	{
		const FString Cor = Txt(Retrato, TEXT("cor"));
		const bool bQuente = TomDe(Cor).bQuente;
		if (Txt(Retrato, TEXT("onde")) == TEXT("fogo"))
			return bQuente ? TEXT("Está ") + Cor + TEXT(": tire do fogo (F) e martele. Branco queima o ferro.") : FString(TEXT("No fogo. Espere o laranja; o fole forte (3) esquenta mais rápido."));
		float Folga = 0.f;
		for (int32 i = 0; i < FMath::Min(Perfil.Num(), Alvo.Num()); ++i) Folga = FMath::Max(Folga, Perfil[i] - Alvo[i]);
		if (Folga < 0.03f)
		{
			if (!Sim(Sub(Inicio, TEXT("receita")), TEXT("requer_tempera"))) return TEXT("A forma está pronta! Normalize (N) e termine (Enter).");
			const FString Banho = Txt(Sub(Inicio, TEXT("conselho")), TEXT("banho"));
			return TEXT("A forma está pronta! Aqueça até vermelho claro. ") + (Banho.IsEmpty() ? FString(TEXT("Depois mergulhe: óleo (X) perdoa mais que água (C).")) : Banho);
		}
		if (!bQuente) return TEXT("A peça está ") + Cor + TEXT(": martelar agora só tensiona e trinca. Volte ao fogo (F).");
		return TEXT("Mire com o mouse onde o metal passa da linha dourada, segure Espaço e solte para bater.");
	}
	const FString Depois = Txt(Sub(Inicio, TEXT("conselho")), TEXT("depois"));
	if (PodeRevenir() && !Depois.IsEmpty()) return Depois;
	if (PodeRevenir()) return TEXT("Temperada, e quebradiça. Segure R e solte na cor: de palha a marrom para uma lâmina.");
	return TEXT("Lixe: segure o botão e passe de um lado ao outro da peça (ou alterne ← →). Enter termina.");
}
