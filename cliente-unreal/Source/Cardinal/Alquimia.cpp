#include "Alquimia.h"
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
	const FLinearColor Creme(0.93f, 0.88f, 0.76f), Verde(0.45f, 0.85f, 0.45f), Alarme(1.f, 0.3f, 0.2f);
	constexpr float PausaDoGesto = 0.7f;      // parou de tocar por isto: o gesto acabou e vai para o servidor
}

AAlquimia::AAlquimia()
{
	PrimaryActorTick.bCanEverTick = true;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	SetRootComponent(Raiz);
	Mesa = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesa"));
	Mesa->SetupAttachment(Raiz);
	Mesa->SetRelativeLocation(FVector(0.f, 0.f, 45.f));
	Mesa->SetRelativeScale3D(FVector(1.5f, 0.8f, 0.9f));
	Luz = CreateDefaultSubobject<UPointLightComponent>(TEXT("Luz"));
	Luz->SetupAttachment(Raiz);
	Luz->SetRelativeLocation(FVector(0.f, 0.f, 150.f));
	Luz->SetLightColor(FLinearColor(0.45f, 0.9f, 0.55f));
	Luz->SetAttenuationRadius(600.f);
	Luz->SetCastShadows(false);
}

void AAlquimia::BeginPlay()
{
	Super::BeginPlay();
	SetActorLocation(Mundo::NoChao(GetWorld(), Mundo::DoServidor(14.0, 4.5)));
	// uma mesa de formas simples até haver o modelo da bancada (o montar_cena.py o põe em /Game/Cena/Modelos)
	UStaticMesh* Forma = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Cena/Modelos/bancada_alquimia.bancada_alquimia"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Forma) Forma = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Mesa->SetStaticMesh(Forma);
	Mundo::Solidificar(Mesa);
}

float AAlquimia::Agora() const { return static_cast<float>(FPlatformTime::Seconds() - Zero); }

float AAlquimia::TAgora() const
{
	const double Limite = Num(Retrato, TEXT("limite"));
	return Limite > 1.0 ? FMath::Min(Agora(), static_cast<float>(Limite) - 0.01f) : Agora();
}

FString AAlquimia::NomeDe(const FString& Id) const
{
	FString Nome = Id.Replace(TEXT("_"), TEXT(" "));
	if (Nome.Len() > 0) Nome[0] = FChar::ToUpper(Nome[0]);
	return Nome;
}

// --- abrir, escolher, preparar --------------------------------------------------------------------------------

void AAlquimia::Abrir()
{
	MudouNoQuadro = GFrameCounter;
	Estado = bNoMeio ? EAlquimia::Bancada : EAlquimia::Escolha;      // sair no meio e voltar: a bancada ainda está lá
	bNoMeio = false;
	Problema.Empty();
	ProximoEnvio = 0.f;
	if (Estado == EAlquimia::Escolha) BuscarFila();
	if (APlayerController* C = GetWorld()->GetFirstPlayerController())
	{
		FInputModeGameAndUI Modo;
		Modo.SetHideCursorDuringCapture(false);
		C->SetInputMode(Modo);
		C->bShowMouseCursor = true;
	}
}

void AAlquimia::Fechar()
{
	MudouNoQuadro = GFrameCounter;
	bNoMeio = Estado == EAlquimia::Bancada;                  // a bancada fica no servidor; abrir de novo a retoma
	if (bNoMeio && !bFechado)
	{
		// quem sai deixa a chama apagada: o servidor continua contando o tempo, e fogo esquecido queima o frasco
		EncerrarToques();
		SoltarDespejo();
		Entradas.Add(FString::Printf(TEXT("{\"tipo\":\"chama\",\"t\":%.3f,\"nivel\":0}"), TAgora()));
		if (!bEnviando) Enviar();
	}
	Toques.Empty();
	Entradas.Empty();                                        // o que sobrou no ar se perde: gesto velho o servidor recusa
	bDespejando = bConcluindo = false;
	DespejoDesde = -1.f;
	Estado = EAlquimia::Fechada;
	if (APlayerController* C = GetWorld()->GetFirstPlayerController())
	{
		FInputModeGameAndUI Modo;
		Modo.SetHideCursorDuringCapture(true);
		C->SetInputMode(Modo);
		C->bShowMouseCursor = true;
	}
}

bool AAlquimia::DaForja() const
{
	if (Fila.IsValid())
		for (const FObj& R : Lista(Fila, TEXT("receitas")))
			if (Txt(R, TEXT("id")) == QualReceita) return Txt(R, TEXT("oficio")) == TEXT("forja");
	return false;
}

void AAlquimia::Escolher(const FString& Receita)
{
	if (!Receita.IsEmpty()) QualReceita = Receita;
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("alvo"));
}

void AAlquimia::Preparar()
{
	if (DaForja()) return;                                   // a peça de forja ao vivo é na bigorna
	if (!Zona.IsValid() || bPedindo) return;
	TArray<FString> Ids;
	if (Fila.IsValid())
		for (const FObj& R : Lista(Fila, TEXT("receitas")))
			if (Txt(R, TEXT("id")) == QualReceita)
			{
				const TArray<TSharedPtr<FJsonValue>>* Lista_ = nullptr;
				if (R->TryGetArrayField(TEXT("ingredientes"), Lista_) && Lista_)
					for (const TSharedPtr<FJsonValue>& Id : *Lista_) if (Id.IsValid()) Ids.Add(Id->AsString());
			}
	if (Ids.Num() == 0)
	{
		Problema = TEXT("Ainda procurando a receita. Espere um instante.");
		BuscarFila();
		return;
	}
	bPedindo = true;
	Problema = TEXT("Acendendo a chama...");
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/alquimia/iniciar"), FString::Printf(TEXT(",\"receita\":\"%s\",\"dispositivo\":\"mouse\""), *QualReceita),
		[Eu, Ids](const FObj& I)
		{
			AAlquimia* A = Eu.Get();
			if (!A) return;
			A->bPedindo = false;
			if (A->Estado != EAlquimia::Escolha) return;
			A->Inicio = I;
			A->IdDaBancada = Txt(I, TEXT("bancada"));
			A->Titulo = Txt(Sub(I, TEXT("receita")), TEXT("titulo"));
			A->Zero = FPlatformTime::Seconds();
			A->Entradas.Empty();
			A->Toques.Empty();
			A->Avisos.Empty();
			A->Resultado.Reset();
			A->Ingredientes = Ids;
			A->Qual = 0;
			A->Gesto = EGestoAlq::Moer;
			A->ProximoEnvio = 0.f;
			A->Retrato.Reset();
			A->DespejoDesde = -1.f;
			A->bDespejando = A->bEnviando = A->bConcluindo = A->bFechado = false;
			A->Problema.Empty();
			A->bNoMeio = false;
			A->Estado = EAlquimia::Bancada;
			A->Receber(Sub(I, TEXT("retrato")));
		},
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) { A->bPedindo = false; A->Problema = ACardinalZona::FraseDaJanela(Motivo); } });
}

// --- o que se faz na bancada ----------------------------------------------------------------------------------

void AAlquimia::Ingrediente(int32 Indice)
{
	if (Estado != EAlquimia::Bancada || bDespejando || bFechado || bConcluindo || !Ingredientes.IsValidIndex(Indice)) return;
	EncerrarToques();
	Qual = Indice;
	Gesto = EGestoAlq::Moer;
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("alvo"));
}

void AAlquimia::QuerMexer()
{
	if (Estado != EAlquimia::Bancada || bDespejando || bFechado || bConcluindo) return;
	EncerrarToques();
	Gesto = EGestoAlq::Mexer;
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("alvo"));
}

void AAlquimia::Toque(int32 Lado)
{
	if (Estado != EAlquimia::Bancada || bDespejando || bFechado || bConcluindo) return;
	Toques.Add(FString::Printf(TEXT("[%.3f,%d]"), TAgora(), Lado < 0 ? -1 : 1));
	UltimoToque = Agora();
	Balanco = 1.f;
	if (Zona.IsValid()) Zona->SomDaTela(Gesto == EGestoAlq::Moer ? TEXT("pilao") : TEXT("lixa"), Lado < 0 ? 0.85f : 1.0f);
	if (Toques.Num() >= 40) EncerrarToques();
}

void AAlquimia::EncerrarToques()
{
	if (Toques.Num() >= 2 && Ingredientes.IsValidIndex(Qual))
	{
		const FString Quem = Gesto == EGestoAlq::Moer ? FString::Printf(TEXT(",\"ing\":\"%s\""), *Ingredientes[Qual]) : FString();
		Entradas.Add(FString::Printf(TEXT("{\"tipo\":\"%s\"%s,\"toques\":["), Gesto == EGestoAlq::Moer ? TEXT("moer") : TEXT("mexer"), *Quem) + FString::Join(Toques, TEXT(",")) + TEXT("]}"));
		ProximoEnvio = 0.f;                                    // o gesto fechou: vai já, antes que fique velho
	}
	Toques.Empty();
}

void AAlquimia::AlternarDespejo()
{
	if (Estado != EAlquimia::Bancada || bFechado || bConcluindo || !Ingredientes.IsValidIndex(Qual)) return;
	if (bDespejando) { SoltarDespejo(); return; }
	EncerrarToques();                                       // uma mão só: o que vinha antes fecha primeiro
	DespejoDesde = TAgora();
	bDespejando = true;
}

void AAlquimia::SoltarDespejo()
{
	if (!bDespejando) return;
	bDespejando = false;
	const float T = TAgora(), De = FMath::Max(DespejoDesde, T - 9.9f);
	DespejoDesde = -1.f;
	if (T - De < 0.2f || !Ingredientes.IsValidIndex(Qual)) return;              // um toque rápido demais não derrama nada
	Entradas.Add(FString::Printf(TEXT("{\"tipo\":\"despejar\",\"ing\":\"%s\",\"t0\":%.3f,\"t\":%.3f}"), *Ingredientes[Qual], De, T));
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("borbulha"), 1.0f);
}

void AAlquimia::Chama(float Nivel)
{
	if (Estado != EAlquimia::Bancada || bFechado || bConcluindo) return;
	EncerrarToques();
	if (bDespejando) SoltarDespejo();
	Entradas.Add(FString::Printf(TEXT("{\"tipo\":\"chama\",\"t\":%.3f,\"nivel\":%.2f}"), TAgora(), Nivel));
	if (Zona.IsValid()) Zona->SomDaTela(TEXT("fole"), 0.7f + 0.5f * Nivel);
}

void AAlquimia::Concluir()
{
	if (Estado != EAlquimia::Bancada || bConcluindo) return;
	EncerrarToques();
	if (bDespejando) SoltarDespejo();
	bool bNaFila = bFechado;                                // o frasco só se fecha uma vez; depois, só se pede o resultado de novo
	for (const FString& E : Entradas) if (E.Contains(TEXT("engarrafar"))) bNaFila = true;
	if (!bNaFila) Entradas.Add(FString::Printf(TEXT("{\"tipo\":\"engarrafar\",\"t\":%.3f}"), TAgora()));
	bConcluindo = true;                                     // o Tick manda o último lote e então pede o resultado
}

void AAlquimia::Desistir()
{
	if (Estado != EAlquimia::Bancada) return;
	Toques.Empty();
	Entradas.Empty();
	bDespejando = bConcluindo = bFechado = bNoMeio = false;
	DespejoDesde = -1.f;
	Estado = EAlquimia::Escolha;                            // o servidor descarta a bancada sem gastar nada ao abrir outra
	Problema = TEXT("Nada foi gasto. A bancada anterior foi deixada de lado.");
	BuscarFila();
}

void AAlquimia::Teclado()
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	if (!C || GFrameCounter == MudouNoQuadro) return;
	if (C->WasInputKeyJustPressed(EKeys::E))
	{
		Fechar();
		return;
	}
	if (Estado != EAlquimia::Bancada) return;
	if (C->WasInputKeyJustPressed(EKeys::Enter)) Concluir();
	if (C->WasInputKeyJustPressed(EKeys::One)) Ingrediente(0);
	if (C->WasInputKeyJustPressed(EKeys::Two)) Ingrediente(1);
	if (C->WasInputKeyJustPressed(EKeys::Three)) Ingrediente(2);
	if (C->WasInputKeyJustPressed(EKeys::Four)) Ingrediente(3);
	if (C->WasInputKeyJustPressed(EKeys::M)) QuerMexer();
	if (C->WasInputKeyJustPressed(EKeys::D)) AlternarDespejo();
	if (C->WasInputKeyJustPressed(EKeys::Z)) Chama(0.f);
	if (C->WasInputKeyJustPressed(EKeys::X)) Chama(0.35f);
	if (C->WasInputKeyJustPressed(EKeys::C)) Chama(0.7f);
	if (C->WasInputKeyJustPressed(EKeys::V)) Chama(1.f);
	if (C->WasInputKeyJustPressed(EKeys::Left)) Toque(-1);
	if (C->WasInputKeyJustPressed(EKeys::Right)) Toque(1);
}

// --- conversa com o servidor ----------------------------------------------------------------------------------

void AAlquimia::Enviar()
{
	if (!Zona.IsValid()) return;
	bEnviando = true;
	const FString Campos = FString::Printf(TEXT(",\"bancada\":\"%s\",\"entradas\":["), *IdDaBancada) + FString::Join(Entradas, TEXT(",")) + TEXT("]");
	const bool bComFecho = Campos.Contains(TEXT("engarrafar"));
	Entradas.Empty();
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/alquimia/entradas"), Campos,
		[Eu, bComFecho](const FObj& R)
		{
			if (AAlquimia* A = Eu.Get())
			{
				A->bEnviando = false;
				if (bComFecho) A->bFechado = true;
				A->Receber(R);
			}
		},
		[Eu](const FString& Motivo)
		{
			AAlquimia* A = Eu.Get();
			if (!A) return;
			A->bEnviando = false;
			if (Motivo.Contains(TEXT("desconhecida")) && A->Aberta())
			{
				A->Estado = EAlquimia::Escolha;
				A->Problema = TEXT("A chama apagou. Acenda de novo.");
				A->BuscarFila();
			}
			else
			{
				A->bConcluindo = false;                 // o servidor recusou o lote inteiro: nada dele ficou, nem o fecho
				A->Dizer(Motivo, Alarme);
			}
		});
}

void AAlquimia::Receber(const FObj& R)
{
	if (!R.IsValid() || Estado != EAlquimia::Bancada) return;
	Retrato = R;
	for (const FObj& S : Lista(R, TEXT("respostas")))
	{
		const FString Fala = Txt(S, TEXT("resposta"));
		if (!Fala.IsEmpty()) Dizer(Fala, Creme);
	}
}

void AAlquimia::PedirFim()
{
	if (!Zona.IsValid()) return;
	bEnviando = true;
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/alquimia/concluir"), FString::Printf(TEXT(",\"bancada\":\"%s\""), *IdDaBancada),
		[Eu](const FObj& R)
		{
			AAlquimia* A = Eu.Get();
			if (!A) return;
			A->bEnviando = A->bConcluindo = false;
			A->Resultado = R;
			A->bNoMeio = false;
			if (A->Estado == EAlquimia::Bancada) A->Estado = EAlquimia::Fim;
			if (A->Zona.IsValid()) A->Zona->SomDaTela(TEXT("frasco"), 1.0f);
			if (A->Zona.IsValid()) A->Zona->FrascoPronto(A->Titulo, R);
		},
		[Eu](const FString& Motivo)
		{
			if (AAlquimia* A = Eu.Get())
			{
				A->bEnviando = A->bConcluindo = false;             // faltou ingrediente ou mochila cheia: a bancada continua aberta
				A->Dizer(Motivo, Alarme);
			}
		});
}

void AAlquimia::Vender()
{
	if (!Zona.IsValid() || !Resultado.IsValid() || bPedindo) return;
	bPedindo = true;
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/alquimia/vender"), FString::Printf(TEXT(",\"frasco\":%d"), Int(Resultado, TEXT("frasco"))),
		[Eu](const FObj& R)
		{
			AAlquimia* A = Eu.Get();
			if (!A || !A->Zona.IsValid()) return;
			A->bPedindo = false;
			A->Zona->AtualizarPerfil(Sub(R, TEXT("jogador")), FString::Printf(TEXT("A Guilda comprou o frasco por %d moedas."), Int(R, TEXT("moedas"))));
			A->Resultado.Reset();
			if (A->Estado == EAlquimia::Fim) A->Estado = EAlquimia::Escolha;      // quem já saiu da tela não a vê reabrir
			A->BuscarFila();
		},
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) { A->bPedindo = false; A->Problema = ACardinalZona::FraseDaJanela(Motivo); } });
}

void AAlquimia::Usar()
{
	if (!Zona.IsValid() || !Resultado.IsValid() || bPedindo) return;
	bPedindo = true;
	const int32 Obra = Int(Zona->Perfil, TEXT("empunhada"));
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/alquimia/usar"), FString::Printf(TEXT(",\"frasco\":%d,\"obra\":%d"), Int(Resultado, TEXT("frasco")), Obra),
		[Eu](const FObj& P)
		{
			AAlquimia* A = Eu.Get();
			if (!A || !A->Zona.IsValid()) return;
			A->bPedindo = false;
			A->Zona->AtualizarPerfil(P, TEXT("O óleo fez efeito: a arma está menos gasta."));
			A->Resultado.Reset();
			if (A->Estado == EAlquimia::Fim) A->Estado = EAlquimia::Escolha;      // quem já saiu da tela não a vê reabrir
			A->BuscarFila();
		},
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) { A->bPedindo = false; A->Problema = ACardinalZona::FraseDaJanela(Motivo); } });
}

// --- a fila de lotes ------------------------------------------------------------------------------------------

void AAlquimia::BuscarFila()
{
	if (!Zona.IsValid()) return;
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/producao"), FString(),
		[Eu](const FObj& R) { if (AAlquimia* A = Eu.Get()) A->Fila = R; },
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) A->Problema = ACardinalZona::FraseDaJanela(Motivo); });
}

void AAlquimia::MaisPecas(int32 Passo)
{
	Pecas = FMath::Clamp(Pecas + Passo, 1, 30);
}

void AAlquimia::AposFila(const FObj& R)
{
	Fila = R;
	bPedindo = false;
	if (Zona.IsValid() && Sub(R, TEXT("jogador")).IsValid()) Zona->Perfil = Sub(R, TEXT("jogador"));
}

void AAlquimia::IniciarLote(const FString& Receita)
{
	if (!Zona.IsValid() || bPedindo) return;
	bPedindo = true;
	Problema = TEXT("Pondo o lote na fila...");
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/producao/iniciar"), FString::Printf(TEXT(",\"receita\":\"%s\",\"pecas\":%d"), *Receita, Pecas),
		[Eu](const FObj& R)
		{
			AAlquimia* A = Eu.Get();
			if (!A) return;
			A->AposFila(R);
			A->Problema = TEXT("Lote na fila. Ele anda com os dias do mundo, com você aqui ou longe.");
		},
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) { A->bPedindo = false; A->Problema = ACardinalZona::FraseDaJanela(Motivo); } });
}

void AAlquimia::RetirarLote(int32 Posicao)
{
	if (!Zona.IsValid() || bPedindo) return;
	bPedindo = true;
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/producao/retirar"), FString::Printf(TEXT(",\"lote\":%d"), Posicao),
		[Eu](const FObj& R)
		{
			AAlquimia* A = Eu.Get();
			if (!A) return;
			A->AposFila(R);
			const int32 Quantas = Int(R, TEXT("retirados"));
			A->Problema = R->HasField(TEXT("obras")) ? FString::Printf(TEXT("%d peças foram para a sua lista de obras."), Quantas) : FString::Printf(TEXT("%d frascos foram para a sua mochila."), Quantas);
			if (A->Zona.IsValid()) A->Zona->SomDaTela(TEXT("abate"), 0.9f);
		},
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) { A->bPedindo = false; A->Problema = ACardinalZona::FraseDaJanela(Motivo); } });
}

void AAlquimia::CancelarLote(int32 Posicao)
{
	if (!Zona.IsValid() || bPedindo) return;
	bPedindo = true;
	const TWeakObjectPtr<AAlquimia> Eu(this);
	Zona->PedirComChave(TEXT("/api/producao/cancelar"), FString::Printf(TEXT(",\"lote\":%d"), Posicao),
		[Eu](const FObj& R)
		{
			AAlquimia* A = Eu.Get();
			if (!A) return;
			A->AposFila(R);
			A->Problema = FString::Printf(TEXT("Lote cancelado. Voltaram %d ingredientes para a mochila."), Int(R, TEXT("devolvidos")));
		},
		[Eu](const FString& Motivo) { if (AAlquimia* A = Eu.Get()) { A->bPedindo = false; A->Problema = ACardinalZona::FraseDaJanela(Motivo); } });
}

// --- o relógio ------------------------------------------------------------------------------------------------

void AAlquimia::Dizer(const FString& Texto, const FLinearColor& Cor)
{
	FAviso A;
	A.Texto = Texto;
	A.Cor = Cor;
	A.X = 0.5f;
	A.Y = 0.62f;
	Avisos.Add(A);
	if (Avisos.Num() > 5) Avisos.RemoveAt(0);
}

void AAlquimia::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Segundos = static_cast<float>(GetWorld()->GetTimeSeconds());
	Luz->SetIntensity(1800.f + 300.f * FMath::Sin(Segundos * 3.f) + 200.f * FMath::Sin(Segundos * 8.1f));
	if (!Aberta()) return;
	Balanco = FMath::Max(0.f, Balanco - DeltaSeconds * 3.f);
	for (int32 i = Avisos.Num() - 1; i >= 0; --i)
	{
		Avisos[i].Resta -= DeltaSeconds;
		Avisos[i].Y -= DeltaSeconds * 0.04f;
		if (Avisos[i].Resta <= 0.f) Avisos.RemoveAt(i);
	}
	for (int32 i = Bolhas.Num() - 1; i >= 0; --i)
	{
		FBolha& B = Bolhas[i];
		B.Resta -= DeltaSeconds;
		B.Y += B.VY * DeltaSeconds;
		if (B.Resta <= 0.f) Bolhas.RemoveAt(i);
	}
	if (Estado == EAlquimia::Bancada)
	{
		const FString Asp = Txt(Retrato, TEXT("aspecto"));
		if ((Asp == TEXT("bolhas") || Asp == TEXT("fervura")) && FMath::FRand() < DeltaSeconds * (Asp == TEXT("fervura") ? 14.f : 6.f))
		{
			FBolha B;
			B.X = FMath::FRandRange(0.1f, 0.9f);
			B.VY = FMath::FRandRange(-60.f, -25.f);
			B.Dura = B.Resta = FMath::FRandRange(0.6f, 1.2f);
			Bolhas.Add(B);
		}
	}
	Teclado();
	if (Estado != EAlquimia::Bancada) return;
	if (Toques.Num() > 0 && Agora() - UltimoToque > PausaDoGesto) EncerrarToques();
	if (bEnviando) return;
	if (bConcluindo && Entradas.Num() == 0) PedirFim();
	else if (Agora() >= ProximoEnvio)
	{
		ProximoEnvio = Agora() + 0.2f;
		Enviar();
	}
}

FString AAlquimia::Guia() const
{
	if (Estado != EAlquimia::Bancada) return FString();
	if (bDespejando) return TEXT("Derramando no frasco. Aperte D de novo para parar: quanto mais tempo, mais entra.");
	if (Sim(Retrato, TEXT("cheiro_de_queimado"))) return TEXT("Cheiro de queimado! Baixe a chama (Z apaga). Isso já não se desfaz.");
	if (Gesto == EGestoAlq::Mexer) return TEXT("Mexendo com a colher: alterne ← e → num ritmo parelho. Troque de ingrediente para voltar ao pilão.");
	const FString Nome = Ingredientes.IsValidIndex(Qual) ? NomeDe(Ingredientes[Qual]) : FString();
	return FString::Printf(TEXT("Pilão: %s. Alterne ← e → num ritmo parelho para moer. D derrama no frasco, M mexe, Z X C V mudam a chama."), *Nome);
}
