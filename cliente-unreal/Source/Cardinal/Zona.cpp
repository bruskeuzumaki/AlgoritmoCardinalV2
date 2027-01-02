#include "Zona.h"
#include "TimerManager.h"
#include "Caravana.h"
#include "CardinalHud.h"
#include "Cavaleiro.h"
#include "Cinzal.h"
#include "RiscaChao.h"
#include "Criatura.h"
#include "Artes.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Forja.h"
#include "Alquimia.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Fundo.h"
#include "Masmorra.h"
#include "Mestra.h"
#include "Mundo.h"
#include "Opcoes.h"
#include "Terras.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "HttpModule.h"
#include "InputCoreTypes.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

using namespace Leitura;

namespace
{
	const FLinearColor Ouro(0.95f, 0.65f, 0.20f), Branco(1.f, 1.f, 1.f), Rubro(1.f, 0.16f, 0.10f), Azul(0.35f, 0.70f, 1.f),
		Verde(0.20f, 0.75f, 0.35f), Areia(0.65f, 0.55f, 0.42f), Cinza(0.45f, 0.52f, 0.60f);

	/** Um par [x, z] do servidor, já no mapa do Unreal. */
	FVector Posicao(const FObj& O, const TCHAR* Campo)
	{
		const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
		if (O.IsValid() && O->TryGetArrayField(Campo, V) && V && V->Num() >= 2) return Mundo::DoServidor((*V)[0]->AsNumber(), (*V)[1]->AsNumber());
		return Mundo::DoServidor(0.0, 0.0);
	}
}

ACardinalZona::ACardinalZona()
{
	PrimaryActorTick.bCanEverTick = true;
}

void ACardinalZona::BeginPlay()
{
	Super::BeginPlay();
	Mundo::PrepararColisao(GetWorld());
	if (APlayerController* C = GetWorld()->GetFirstPlayerController())
	{
		// cursor livre para escolher alvos; segurar um botão prende o mouse na câmera
		FInputModeGameAndUI Modo;
		Modo.SetHideCursorDuringCapture(true);
		C->SetInputMode(Modo);
		C->bShowMouseCursor = true;
	}
	Efeitos = GetWorld()->SpawnActor<AEfeitos>(AEfeitos::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	Artes = GetWorld()->SpawnActor<AArtes>(AArtes::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (Artes) Artes->Efeitos = Efeitos;
	Mestra = GetWorld()->SpawnActor<AMestra>(AMestra::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	Forja = GetWorld()->SpawnActor<AForja>(AForja::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (Forja) Forja->Zona = this;
	Alquimia = GetWorld()->SpawnActor<AAlquimia>(AAlquimia::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (Alquimia) Alquimia->Zona = this;
	Mundo::Desvio = 0.0;
	Masmorra = GetWorld()->SpawnActor<AMasmorra>(AMasmorra::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	Salao = GetWorld()->SpawnActor<AFundo>(AFundo::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	Terras = GetWorld()->SpawnActor<ATerras>(ATerras::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (Terras) Terras->Efeitos = Efeitos.Get();
	Caravana = GetWorld()->SpawnActor<ACaravana>(ACaravana::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	Devedor = GetWorld()->SpawnActor<ACavaleiro>(ACavaleiro::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	DoCinzal = GetWorld()->SpawnActor<ACinzal>(ACinzal::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	DoRisca = GetWorld()->SpawnActor<ARiscaChao>(ARiscaChao::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	FOpcoes::Minhas() = FOpcoes();
	FOpcoes::Minhas().Volume = FMath::Clamp(Volume, 0.f, 1.f);
	FOpcoes::Minhas().Ler();
	if (Efeitos) Efeitos->Volume = FOpcoes::Minhas().Volume;
	if (!Servidor.StartsWith(TEXT("http://")) || Servidor.Len() < 10)
	{
		UE_LOG(LogTemp, Warning, TEXT("Cardinal: endereço do servidor inválido (%s); usando o padrão. Ele precisa de aspas em DefaultGame.ini."), *Servidor);
		Servidor = TEXT("http://127.0.0.1:8765");
	}
	UE_LOG(LogTemp, Display, TEXT("Cardinal: servidor em %s"), *Servidor);
	Inicio = FPlatformTime::Seconds();
	if (!FOpcoes::Minhas().Caminho.IsEmpty()) Preset = FOpcoes::Minhas().Caminho;
	Entrar();
}

float ACardinalZona::Agora() const
{
	return static_cast<float>(FPlatformTime::Seconds() - Inicio);
}

// --- rede ------------------------------------------------------------------------------------------

void ACardinalZona::Pedir(const FString& Rota, const FString& Corpo, FResposta Ok, FFalha Falhou, const TCHAR* Verbo)
{
	const TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Pedido = FHttpModule::Get().CreateRequest();
	Pedido->SetURL(Servidor + Rota);
	Pedido->SetVerb(Verbo);
	if (!Corpo.IsEmpty())
	{
		Pedido->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
		Pedido->SetContentAsString(Corpo);
	}
	Pedido->SetTimeout(10.f);
	Pedido->OnProcessRequestComplete().BindWeakLambda(this, [Ok, Falhou](FHttpRequestPtr, FHttpResponsePtr Resposta, bool bChegou)
	{
		if (!bChegou || !Resposta.IsValid())
		{
			Falhou(TEXT("sem resposta"));
			return;
		}
		FObj Dados;
		const TSharedRef<TJsonReader<TCHAR>> Leitor = TJsonReaderFactory<TCHAR>::Create(Resposta->GetContentAsString());
		FJsonSerializer::Deserialize(Leitor, Dados);
		if (Resposta->GetResponseCode() >= 400 || !Dados.IsValid())
		{
			const FString Motivo = Txt(Dados, TEXT("erro"));
			Falhou(Motivo.IsEmpty() ? FString::Printf(TEXT("erro %d"), Resposta->GetResponseCode()) : Motivo);
			return;
		}
		Ok(Dados);
	});
	Pedido->ProcessRequest();
}

FString ACardinalZona::ArquivoDaChave() const
{
	return FPaths::ProjectSavedDir() / (TEXT("personagem_") + Preset + TEXT(".txt"));
}

void ACardinalZona::SemServidor(const FString& Motivo)
{
	bOcupado = false;
	bAtivo = false;
	Aviso = TEXT("Sem servidor (") + Motivo + TEXT("). Rode:  py servidor.py   e aperte Enter.");
}

void ACardinalZona::Entrar()
{
	if (bOcupado) return;
	if (FOpcoes::Minhas().Caminho.IsEmpty() && !JaAndou(Preset))
	{
		EscolherCaminho();                                      // ninguém acordou ainda nesta máquina
		return;
	}
	bOcupado = true;
	Aviso = TEXT("Conectando ao servidor...");
	FString Salva;
	FFileHelper::LoadFileToString(Salva, *ArquivoDaChave());
	Salva.TrimStartAndEndInline();
	if (Salva.IsEmpty())
	{
		CriarPersonagem();
		return;
	}
	Pedir(TEXT("/api/perfil"), TEXT("{\"token\":") + Aspas(Salva) + TEXT("}"),
		[this, Salva](const FObj& P)
		{
			Chave = Salva;
			Registrar(FString::Printf(TEXT("Bem-vindo de volta: %d moedas, %d vitórias."), FMath::RoundToInt32(Num(P, TEXT("moedas"))), FMath::RoundToInt32(Num(P, TEXT("vitorias")))), Ouro);
			EntrarNaZona();
		},
		[this](const FString& Motivo)
		{
			if (Motivo.Contains(TEXT("desconhecido"))) CriarPersonagem();      // este servidor não conhece a chave: cria outro
			else SemServidor(Motivo);
		});
}

void ACardinalZona::CriarPersonagem()
{
	// todos acordam como aprendiz; `Preset` é só o nome do arquivo em que este personagem fica guardado
	Pedir(TEXT("/api/jogador"), TEXT("{\"preset\":\"aprendiz\"}"),
		[this](const FObj& P)
		{
			Chave = Txt(P, TEXT("token"));
			// a chave é o personagem: a de antes nunca se joga fora, porque o servidor que a conhece pode voltar
			FString Antiga, Todas;
			const FString Guardadas = FPaths::ProjectSavedDir() / TEXT("personagens_anteriores.txt");
			if (FFileHelper::LoadFileToString(Antiga, *ArquivoDaChave()) && !Antiga.TrimStartAndEnd().IsEmpty())
			{
				FFileHelper::LoadFileToString(Todas, *Guardadas);
				FFileHelper::SaveStringToFile(Todas + Antiga.TrimStartAndEnd() + TEXT("\n"), *Guardadas);
			}
			FFileHelper::SaveStringToFile(Chave, *ArquivoDaChave());
			EntrarNaZona();
		},
		[this](const FString& Motivo) { SemServidor(Motivo); });
}

void ACardinalZona::EntrarNaZona()
{
	const auto Vai = [this]()
	{
		Pedir(TEXT("/api/zona/entrar"), TEXT("{\"token\":") + Aspas(Chave) + TEXT(",\"zona\":") + Aspas(Lugar) + TEXT("}"),
			[this](const FObj& I) { Comecar(I); },
			[this](const FString& Motivo)
			{
				bTrocando = false;
				if (Lugar != TEXT("campo_aberto") && Motivo != TEXT("sem resposta"))
				{
					// a masmorra não existe mais (o servidor reiniciou): volta para o campo
					Lugar = TEXT("campo_aberto");
					EntrarNaZona();
				}
				else SemServidor(Motivo);
			});
	};
	const FString Nome = Apelido.TrimStartAndEnd();
	if (Nome.IsEmpty())
	{
		Vai();
		return;
	}
	Pedir(TEXT("/api/apelido"), TEXT("{\"token\":") + Aspas(Chave) + TEXT(",\"apelido\":") + Aspas(Nome) + TEXT("}"),
		[Vai](const FObj&) { Vai(); },
		[this, Vai](const FString& Motivo) { Registrar(TEXT("Apelido não aceito: ") + Motivo + TEXT("."), Rubro); Vai(); });
}

void ACardinalZona::Comecar(const FObj& I)
{
	Inicio = FPlatformTime::Seconds();
	bOcupado = false;
	bEnviando = false;
	bTrocando = false;
	bAtivo = true;
	bDisseQueLe = false;
	Painel = EPainel::Nenhum;
	Aviso.Empty();
	Desde = 0;
	Alvo.Empty();
	Fila.Empty();
	ProntoEm.Empty();
	Barra.Empty();
	ClasseNova.Reset();
	ProximoEnvio = 0.f;
	RecargaGlobalAte = 0.f;
	for (const auto& Par : Criaturas) if (Par.Value) Par.Value->Destroy();
	for (const auto& Par : Jogadores) if (Par.Value) Par.Value->Destroy();
	Rastro.Empty();
	Criaturas.Empty();
	Jogadores.Empty();

	const bool bMudouDeLugar = ZonaViva.Len() > 0 && (Sub(I, TEXT("planta")).IsValid() != (Mundo::Desvio > 0.0));
	Lugar = Txt(I, TEXT("zona"));
	const FObj Planta = Sub(I, TEXT("planta"));
	const bool bNoSalao = Txt(Planta, TEXT("tipo")) == TEXT("fundo");
	Mundo::Desvio = bNoSalao ? AFundo::Longe : Planta.IsValid() ? AMasmorra::Longe : 0.0;
	AbrirFundo(I, bNoSalao);
	if (Masmorra)
	{
		Masmorra->Abrir(bNoSalao ? FObj() : Planta);
		const FObj Regras = Sub(I, TEXT("regras"));
		const TArray<TSharedPtr<FJsonValue>>* Boca = nullptr;
		if (Regras.IsValid() && Regras->TryGetArrayField(TEXT("boca"), Boca) && Boca && Boca->Num() >= 2) Masmorra->PorABoca(Posicao(Regras, TEXT("boca")));
	}
	if (Terras)
	{
		const FObj Regras = Sub(I, TEXT("regras"));
		Terras->Receber(Lista(Regras, TEXT("fornalhas")));
		Terras->ReceberVeios(Lista(Regras, TEXT("veios")));
		const TArray<TSharedPtr<FJsonValue>>* Posto = nullptr;
		if (Regras.IsValid() && Regras->TryGetArrayField(TEXT("informante"), Posto) && Posto && Posto->Num() >= 2) Terras->PorOuvinte(Posicao(Regras, TEXT("informante")));
	}
	AcharSoleira(Sub(I, TEXT("regras")));
	bViajando = bNaCasa = bPerguntando = bNaPedreira = bNoComercio = false;
	PedidosDaJanela = 0;
	AvisoDaJanela.Empty();
	RegiaoAtual.Empty();
	const TArray<FObj> Novas = Lista(Sub(I, TEXT("regras")), TEXT("regioes"));
	if (Novas.Num() > 0) LerRegioes(Novas);                   // debaixo da terra não há regiões: o mapa continua mostrando as do campo
	if (MeuId != Txt(I, TEXT("id"))) PorConfirmar.Empty();       // outro personagem; quem só mudou de lugar guarda o que pôs
	MeuId = Txt(I, TEXT("id"));
	MeuApelido = Txt(I, TEXT("apelido"));
	ZonaViva = Txt(I, TEXT("zona_viva"));
	NomeDaZona = Txt(I, TEXT("nome"));
	LerBarra(Lista(I, TEXT("barra")));
	const double Pesado = Num(Sub(I, TEXT("regras")), TEXT("golpe_pesado"));
	if (Pesado > 0.0) DuracaoDoPesado = static_cast<float>(Pesado);

	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	Eu = C ? Cast<AJogador>(C->GetPawn()) : nullptr;
	const FObj R = Sub(I, TEXT("retrato"));
	Salto = FMath::RoundToInt32(Num(Sub(R, TEXT("jogador")), TEXT("salto")));
	if (Eu)
	{
		Eu->Efeitos = Efeitos.Get();
		Eu->Figura->Conferir();
		const FVector Onde = Mundo::ForaDoTronco(Posicao(Sub(R, TEXT("jogador")), TEXT("pos")));
		Eu->SetActorLocation(Mundo::NoPiso(GetWorld(), Onde, Mundo::NoChao(GetWorld(), Onde).Z) + FVector(0.0, 0.0, 100.0), false, nullptr, ETeleportType::TeleportPhysics);
		UltimaPosicao = Mundo::ParaServidor(Eu->GetActorLocation());
		if (bMudouDeLugar) Eu->Virar(Planta.IsValid() ? -90.f : 180.f);          // para dentro; ou para a vila
	}
	Registrar(TEXT("Você entrou em ") + NomeDaZona + TEXT("."), Ouro);
	Receber(R);
	ProximoMundo = ProximoGrupo = 0.f;
	MeuGrupo.Reset();
	UltimaNoticia = UltimoTremor = -1;
	NaGuilda(FString(), FString());
	BuscarPerfil();
	ConsentiuComo = -1;
	Consentir();
}

bool ACardinalZona::NoRastro(const FVector2D& Onde) const
{
	for (const FPegada& P : Rastro) if (FVector2D::Distance(P.Onde, Onde) < 1.5) return true;
	return false;
}

void ACardinalZona::LerRegioes(const TArray<FObj>& Novas)
{
	Regioes.Empty();
	for (const FObj& G : Novas)
	{
		FRegiao Nova;
		Nova.Id = Txt(G, TEXT("id"));
		Nova.Nome = Txt(G, TEXT("nome"));
		Nova.Nativo = Txt(G, TEXT("nativo"));
		Nova.Centro = Posicao(G, TEXT("pos"));
		Nova.Raio = static_cast<float>(Num(G, TEXT("raio"))) * 100.f;
		Regioes.Add(Nova);
	}
}

void ACardinalZona::Enviar()
{
	bEnviando = true;
	const FString Corpo = TEXT("{\"token\":") + Aspas(Chave) + TEXT(",\"zona_viva\":") + Aspas(ZonaViva) +
		FString::Printf(TEXT(",\"desde\":%d,\"entradas\":["), Desde) + FString::Join(Fila, TEXT(",")) + TEXT("]}");
	Fila.Empty();
	const FString Sessao = ZonaViva;
	Pedir(TEXT("/api/zona/entradas"), Corpo,
		[this, Sessao](const FObj& R)
		{
			if (bTrocando || Sessao != ZonaViva) return;            // resposta da zona de onde você já saiu
			bEnviando = false;
			Receber(R);
		},
		[this, Sessao](const FString& Motivo)
		{
			if (bTrocando || Sessao != ZonaViva) return;
			bEnviando = false;
			UltimaPosicao = FVector2D(9999.0, 9999.0);           // o que ia neste pedido se perdeu
			bDisseQueLe = !TelaOcupada();                        // e a janela também: diz de novo
			if (Motivo.Contains(TEXT("desconhecid")))
			{
				bAtivo = false;
				Aviso = TEXT("A zona fechou. Enter para entrar de novo.");
			}
			else if (Motivo == TEXT("sem resposta")) SemServidor(Motivo);
			else MostrarErro(Motivo);
		});
}

// --- o que o servidor contou -----------------------------------------------------------------------

void ACardinalZona::Receber(const FObj& R)
{
	if (!R.IsValid() || !bAtivo) return;
	const FObj J = Sub(R, TEXT("jogador"));
	const float T = static_cast<float>(Num(R, TEXT("t")));
	const float Agorinha = Agora();

	Vida = static_cast<float>(Num(J, TEXT("hp")));
	VidaMaxima = FMath::Max(1.f, static_cast<float>(Num(J, TEXT("hp_max"))));
	bCaido = Sim(J, TEXT("caido"));
	LevantadasRestam = J.IsValid() && J->HasTypedField<EJson::Number>(TEXT("levantadas_restam")) ? Int(J, TEXT("levantadas_restam")) : -1;
	bForaDaLuta = Sim(J, TEXT("fora_da_luta"));
	RenasceEm = static_cast<float>(Num(J, TEXT("renasce_em")));
	bAcordaPerto = Sim(J, TEXT("acorda_perto"));
	Reserva = Sub(J, TEXT("reserva"));
	RecargaGlobalAte = Agorinha + static_cast<float>(Num(J, TEXT("recarga_global")));
	ProntoEm.Empty();
	for (const FObj& Rc : Lista(J, TEXT("recargas_lista"))) ProntoEm.Add(Txt(Rc, TEXT("id")), Agorinha + static_cast<float>(Num(Rc, TEXT("resta"))));
	const FObj Conj = Sub(J, TEXT("conjurando"));
	ConjurandoId = Txt(Conj, TEXT("id"));
	AtacandoId = Txt(J, TEXT("atacando"));
	bAoAlcance = Sim(J, TEXT("ao_alcance"));
	ConjuraDe = Agorinha + static_cast<float>(Num(Conj, TEXT("inicio"))) - T;
	ConjuraAte = Agorinha + static_cast<float>(Num(Conj, TEXT("fim"))) - T;

	RastroLido.Reset();
	RastroUnico.Reset();
	for (const FObj& Um : Lista(R, TEXT("rastro"))) (Sim(Um, TEXT("unico")) ? RastroUnico : RastroLido).Add(Posicao(Um, TEXT("pos")));
	MinhasArmadilhas.Reset();
	for (const FObj& Uma : Lista(R, TEXT("armadilhas"))) MinhasArmadilhas.Add(Posicao(Uma, TEXT("pos")));

	if (Eu)
	{
		const float Corre = static_cast<float>(Num(Sub(J, TEXT("estados")), TEXT("corre")));
		Eu->Ligeireza = Corre > 0.f ? FMath::Clamp(Corre, 0.5f, 1.5f) : 1.f;
		Eu->bPodeAndar = !bCaido;
		Eu->bMaosOcupadas = (Forja && Forja->Aberta()) || (Alquimia && Alquimia->Aberta());
		Eu->Figura->Caido(bCaido);
		Eu->Figura->Empunhar(Txt(J, TEXT("arma")));
		bEmbainhada = Sim(J, TEXT("embainhada"));
		Eu->Figura->Embainhar(bEmbainhada);
		Eu->Figura->ConferirAArma();
		Eu->Figura->Postura(Txt(J, TEXT("postura")));
		Eu->Figura->Conjurar(ConjurandoId);
		Eu->Figura->Aquecer(static_cast<float>(Num(Reserva, TEXT("valor"))) / 100.f);
		const FVector Onde = Posicao(J, TEXT("pos"));
		// Investida ou renascimento: o servidor mudou você de lugar, vai direto para lá.
		// Fora isso, só se corrige quem está onde nunca esteve. Um servidor atrasado vê você onde você estava,
		// e puxar de volta para lá seria punir quem corre pelo atraso dos outros.
		const int32 NovoSalto = FMath::RoundToInt32(Num(J, TEXT("salto")));
		const bool bLevado = NovoSalto != Salto;
		Salto = NovoSalto;
		const FVector2D La = Mundo::ParaServidor(Onde);
		const double Longe = FVector::Dist2D(Onde, Eu->GetActorLocation());
		if (!bLevado && Longe > 60.0 && NoRastro(La)) UltimaPosicao = FVector2D(9999.0, 9999.0);       // ele ainda não sabe: conta de novo onde você está
		else if (bLevado || (!Eu->Deslizando() && Longe > 220.0))
		{
			TArray<FVector> Pontos;
			const TArray<TSharedPtr<FJsonValue>>* Lidos = nullptr;
			if (bLevado && J.IsValid() && J->TryGetArrayField(TEXT("trajeto"), Lidos) && Lidos)
				for (const TSharedPtr<FJsonValue>& Um : *Lidos)
				{
					const TArray<TSharedPtr<FJsonValue>>* Par = nullptr;
					if (Um.IsValid() && Um->TryGetArray(Par) && Par && Par->Num() >= 2) Pontos.Add(Mundo::DoServidor((*Par)[0]->AsNumber(), (*Par)[1]->AsNumber()));
				}
			if (Pontos.Num() >= 2) Eu->Percorrer(Pontos);
			else Eu->Corrigir(Onde);
			UltimaPosicao = La;
			Rastro.Empty();
		}
	}
	if (Devedor)
	{
		Devedor->Olhando = Eu.Get();
		Devedor->Receber(Sub(R, TEXT("cavaleiro")));
		if (Devedor->Pode != TEXT("golpear")) ErgueuEm = -1.f;
	}
	if (Masmorra) Masmorra->Receber(Sub(R, TEXT("masmorra")));
	if (Salao) Salao->Receber(Sub(R, TEXT("guardiao")));
	if (Caravana) Caravana->Receber(Sub(R, TEXT("caravana")));
	Jornada = Sub(R, TEXT("jornada"));
	Estrada = Sub(R, TEXT("estrada"));
	ReceberJanela(R);
	ReceberJogadores(R);
	ReceberCriaturas(R);
	Vestigios.Reset();
	for (const FObj& V : Lista(R, TEXT("vestigios")))
	{
		FVestigio Um;
		Um.Id = Txt(V, TEXT("id"));
		Um.Nome = Txt(V, TEXT("nome"));
		Um.Onde = Mundo::NoPiso(GetWorld(), Posicao(V, TEXT("pos")), Eu ? Eu->GetActorLocation().Z - 95.0 : 0.0) + FVector(0.0, 0.0, 110.0);
		Um.bVisto = Sim(V, TEXT("visto"));
		Um.bAoAlcance = Sim(V, TEXT("ao_alcance"));
		Vestigios.Add(Um);
	}
	ReceberCinzal(R);
	ReceberUnico(R);
	for (const FObj& E : Lista(R, TEXT("eventos"))) Evento(E);
	if (const ACriatura* A = Criatura(Alvo); !Alvo.IsEmpty() && (!A || A->Morta())) Alvo.Empty();
	for (const auto& Par : Criaturas) Par.Value->Anel->SetVisibility(Par.Key == Alvo);
}

ACriatura* ACardinalZona::Criar(bool bJogador)
{
	FActorSpawnParameters Regras;
	Regras.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACriatura* Nova = GetWorld()->SpawnActor<ACriatura>(ACriatura::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, Regras);
	if (Nova) Nova->bJogador = bJogador;
	return Nova;
}

void ACardinalZona::ReceberCriaturas(const FObj& R)
{
	// o servidor só conta os bichos que estão perto; quem ficou para trás sai da cena
	TSet<FString> Vistas;
	for (const FObj& D : Lista(R, TEXT("criaturas"))) Vistas.Add(Txt(D, TEXT("id")));
	for (auto It = Criaturas.CreateIterator(); It; ++It)
		if (!Vistas.Contains(It.Key()))
		{
			if (It.Value()) It.Value()->Destroy();
			It.RemoveCurrent();
		}
	for (const FObj& D : Lista(R, TEXT("criaturas")))
	{
		const FString Id = Txt(D, TEXT("id")), Estado = Txt(D, TEXT("estado"));
		const FVector Onde = Posicao(D, TEXT("pos"));
		FString Traje = Txt(D, TEXT("monstro"));
		if (Traje == TEXT("rei_golem") && Masmorra && Masmorra->Rachada()) Traje = TEXT("rei_golem_rachado");
		if (Traje == TEXT("silencio")) Traje = FString::Printf(TEXT("guardiao_%d"), Salao ? Salao->Fase : 1);
		if (Traje == TEXT("cavaleiro_da_divida")) Traje = Num(D, TEXT("golpe_pesado")) > 0.0 ? TEXT("cavaleiro_golpe") : TEXT("cavaleiro_luta");
		const bool bMorta = Estado == TEXT("morta"), bOculta = Sim(D, TEXT("oculta"));
		ACriatura* C = Criatura(Id);
		if (!C)
		{
			if (bMorta) continue;
			C = Criar(false);
			if (!C) continue;
			C->Id = Id;
			Criaturas.Add(Id, C);
			C->Vestir(Traje);
			C->Aparecer(Onde);
		}
		if (bMorta)
		{
			C->Morrer();
			continue;
		}
		if (C->Morta())
		{
			C->Vestir(Traje);
			C->Aparecer(Onde);
		}
		if (bOculta != C->bOculta)                              // some onde estava e reaparece onde está: o caminho entre os dois ninguém vê
		{
			if (bOculta && DoCinzal) DoCinzal->Levantar(C->GetActorLocation());
			C->bOculta = bOculta;
			if (bOculta) C->SetActorHiddenInGame(true);
			else
			{
				C->Aparecer(Onde);
				if (DoCinzal) DoCinzal->Levantar(C->GetActorLocation(), 0.7f);
			}
		}
		C->bDeitada = Sim(D, TEXT("deitada"));
		C->bRendida = Estado == TEXT("mancando") || Estado == TEXT("deitada");
		C->Vestir(Traje);
		C->Nome = Txt(D, TEXT("nome"));
		C->Vida = static_cast<float>(Num(D, TEXT("vida")));
		C->GolpePesado = static_cast<float>(Num(D, TEXT("golpe_pesado")));
		C->DuracaoDoPesado = DuracaoDoPesado;
		C->bContraVoce = Sim(D, TEXT("contra_voce"));
		C->bPacifica = Sim(D, TEXT("pacifica"));
		C->bMarcada = Sim(D, TEXT("marcada"));
		C->bPresa = Sim(D, TEXT("presa"));
		C->Posto = Txt(D, TEXT("posto"));
		C->Legenda = Txt(D, TEXT("legenda"));
		C->bCravada = Traje == TEXT("risca_chao") && Num(D, TEXT("atordoada")) > 0.0;
		C->bLenta = Sim(D, TEXT("lenta"));
		C->bVoltando = Estado == TEXT("voltando");
		C->AlvoDe = Txt(D, TEXT("alvo_de"));
		C->IrPara(Onde);
		C->Olhando = nullptr;
		if (C->bContraVoce || (Traje == TEXT("loba_manca") && Estado == TEXT("ociosa"))) C->Olhando = Eu.Get();      // antes de lutar, ela conta os seus passos
		else if (!C->AlvoDe.IsEmpty())
			if (const TObjectPtr<ACriatura>* Quem = Jogadores.Find(C->AlvoDe)) C->Olhando = Quem->Get();
	}
}

void ACardinalZona::ReceberJogadores(const FObj& R)
{
	TSet<FString> Vistos;
	for (const FObj& D : Lista(R, TEXT("outros")))
	{
		const FString Id = Txt(D, TEXT("id"));
		Vistos.Add(Id);
		const FVector Onde = Posicao(D, TEXT("pos"));
		ACriatura* O = nullptr;
		if (const TObjectPtr<ACriatura>* Conhecido = Jogadores.Find(Id)) O = Conhecido->Get();
		if (!O)
		{
			O = Criar(true);
			if (!O) continue;
			O->Id = Id;
			Jogadores.Add(Id, O);
			O->Vestir(TEXT("jogador"));
			O->Aparecer(Onde);
		}
		O->Nome = Txt(D, TEXT("apelido"));
		O->Vida = static_cast<float>(Num(D, TEXT("vida")));
		O->bDoGrupo = Sim(D, TEXT("grupo"));
		O->bCaido = Sim(D, TEXT("caido"));
		O->bLevantavel = !D->HasField(TEXT("levantavel")) || Sim(D, TEXT("levantavel"));
		O->bReanimando = Txt(D, TEXT("conjurando")) == TEXT("reanimar");
		O->Figura->Caido(O->bCaido);
		O->Figura->Empunhar(Txt(D, TEXT("arma")));
		O->Figura->Embainhar(Sim(D, TEXT("embainhada")));
		O->Figura->ConferirAArma();
		O->Figura->Postura(Txt(D, TEXT("postura")));
		O->Figura->Conjurar(Txt(D, TEXT("conjurando")));
		O->Figura->Aquecer(static_cast<float>(Num(D, TEXT("chama"))));
		O->IrPara(Onde);
	}
	for (auto It = Jogadores.CreateIterator(); It; ++It)
		if (!Vistos.Contains(It.Key()))
		{
			if (It.Value()) It.Value()->Destroy();
			It.RemoveCurrent();
		}
}

void ACardinalZona::Depois(float Espera, TFunction<void()> Ao)
{
	if (Espera <= 0.02f)
	{
		Ao();
		return;
	}
	FTimerHandle Relogio;
	GetWorldTimerManager().SetTimer(Relogio, FTimerDelegate::CreateWeakLambda(this, [Ao = MoveTemp(Ao)]() { Ao(); }), Espera, false);
}

void ACardinalZona::Zunir(const FString& Fonte, float Contato)
{
	const bool bPesado = Fonte == TEXT("golpe_firme") || Fonte == TEXT("martelo_de_batalha"), bDuplo = Fonte == TEXT("lamina_ressoante");
	const float Pico = bPesado ? 0.14f : 0.09f;                  // quando o som é mais forte, medido no arquivo
	const FName Qual(bPesado ? TEXT("zunido_grave") : TEXT("zunido"));
	const float Tom = Fonte == TEXT("investida") ? 1.2f : 1.f;
	const auto Toca = [this, Qual, Tom]() { if (Efeitos && Eu) Efeitos->Som(Qual, Eu->Figura->PontaDaArma(), Tom); };
	if (Fonte == TEXT("brasa_na_lamina") && Efeitos && Eu) Efeitos->Som(TEXT("chiado"), Eu->Figura->PontaDaArma(), 1.2f);      // a palma corre a lâmina e ela acende
	if (Contato <= 0.02f) return;                                // o boneco de antes não diz quando acerta: zunido sem hora é pior que nenhum
	Depois(Contato - Pico, Toca);
	if (bDuplo) Depois(Contato + 0.38f - Pico, Toca);      // a volta da Ressoante acerta 0,38 s depois da ida
}

void ACardinalZona::Evento(const FObj& E)
{
	const int32 N = FMath::RoundToInt32(Num(E, TEXT("n")));
	if (N <= Desde) return;
	Desde = N;
	const FString Tipo = Txt(E, TEXT("tipo")), Quem = Txt(E, TEXT("criatura"));
	const float Valor = static_cast<float>(Num(E, TEXT("valor")));
	ACriatura* C = Criatura(Quem);
	const FVector Meio = C ? C->Peito() : Eu ? Eu->GetActorLocation() : FVector::ZeroVector;
	const FString NomeDela = C ? C->Nome : TEXT("A criatura");

	if (Tipo == TEXT("caravana") && EventoDaCaravana(E)) return;
	if (Tipo == TEXT("fala"))
	{
		Ouvir(E);
		return;
	}
	if (EventoDasArtes(Tipo, E)) return;
	if (Tipo == TEXT("dano"))
	{
		const FString De = Txt(E, TEXT("de")), Fonte = Txt(E, TEXT("fonte"));
		const bool bAuto = Fonte == TEXT("automatico"), bMeu = De.IsEmpty() || De == MeuId;
		if (!bMeu && !C) return;                           // uma luta longe daqui: sem o bicho na cena, o número cairia em cima de você
		if (bMeu)
		{
			bool bSaiu = true;
			if (Eu)
			{
				if (C && Eu->GetVelocity().Size2D() < 50.0) Eu->Olhar(C->GetActorLocation());
				if (!Eu->Figura->DeLonge()) bSaiu = Eu->Figura->Golpe(bAuto ? FString() : Fonte);
			}
			// o impacto espera a lâmina encostar; o dano já valeu no servidor
			const FVector Alto = OndeEsta(Quem);
			const auto Impacto = [this, Valor, Alto, bAuto, bSaiu, Meio, Fonte, Ferida = NomeDela, Atingida = TWeakObjectPtr<ACriatura>(C)]()
			{
				Flutuar(FString::FromInt(NaTela(Valor)), Alto, bAuto ? Branco : Ouro, bAuto ? 22.f : 32.f);
				Registrar(NomeDaHabilidade(Fonte) + TEXT(" acerta ") + Ferida + FString::Printf(TEXT(": %d."), NaTela(Valor)), bAuto ? Areia : Ouro, EAba::Combate, true);
				// cada habilidade pesa, brilha e soa do seu jeito
				const bool bMartelo = Fonte == TEXT("martelo_de_batalha"), bFirme = Fonte == TEXT("golpe_firme"), bAzul = Fonte == TEXT("lamina_ressoante") || Fonte == TEXT("investida");
				if (Eu && !bAuto) Eu->Tremer(bMartelo ? 11.f : bFirme ? 7.f : 5.f);
				if (!Efeitos || !bSaiu) return;                  // o corpo estava em outro gesto: fica o número, sem pancada de golpe que ninguém viu
				Efeitos->Som(bAuto ? TEXT("golpe") : TEXT("forte"), Meio, bMartelo ? 0.72f : bFirme ? 0.88f : bAzul ? 1.3f : 1.f);
				Efeitos->Faiscas(Meio, bAuto || bFirme ? ETipoDeFaisca::Ouro : bAzul ? ETipoDeFaisca::Azul : ETipoDeFaisca::Fogo, bAuto ? 10 : bMartelo ? 46 : 30, bAuto ? 0.8f : 1.2f);
				if (Atingida.IsValid()) Efeitos->Clarao(Atingida->CorpoVisivel(), FLinearColor(1.f, 0.93f, 0.8f), bAuto ? 0.6f : 1.f);
			};
			const float Espera = Eu ? Eu->Figura->AteOContato() : 0.f;
			if (DeLonge(MeuId, Fonte, C, Impacto)) return;
			if (bSaiu && Eu && !Eu->Figura->DeLonge()) Zunir(Fonte, Espera);
			Depois(Espera, Impacto);
		}
		else
		{
			if (const TObjectPtr<ACriatura>* O = Jogadores.Find(De); O && *O)
			{
				(*O)->Olhando = C;
				if (!(*O)->Figura->DeLonge()) (*O)->Figura->Golpe(bAuto ? FString() : Fonte);
			}
			if (DeLonge(De, Fonte, C, [this, Valor, Ali = OndeEsta(Quem)]() { Flutuar(FString::FromInt(NaTela(Valor)), Ali, Cinza, 16.f); })) return;
			Flutuar(FString::FromInt(NaTela(Valor)), OndeEsta(Quem), Cinza, 16.f);
			if (Efeitos) Efeitos->Faiscas(Meio, ETipoDeFaisca::Azul, 6, 0.7f);      // discreto e sem som: o seu golpe se destaca
		}
	}
	else if (Tipo == TEXT("ferido"))
	{
		if (C) C->Bote();
		const FString Golpe = Txt(E, TEXT("golpe"));
		const bool bPesado = Golpe == TEXT("golpe_pesado") || Golpe == TEXT("salto") || Golpe == TEXT("conta") || Golpe == TEXT("licao") || Golpe == TEXT("risco") || Golpe == TEXT("risco_licao");
		if (Eu)
		{
			Eu->Figura->Ferido();
			Eu->Tremer(bPesado ? 16.f : 3.5f);
			FeridoEm = GetWorld()->GetTimeSeconds();
			GravidadeDaFerida = bPesado ? 1.f : 0.45f;
			if (Efeitos)
			{
				Efeitos->Som(TEXT("ferido"), Eu->GetActorLocation(), bPesado ? 0.78f : 1.f);
				Efeitos->Clarao(Eu->Figura, FLinearColor(1.f, 0.16f, 0.1f), bPesado ? 1.f : 0.6f);
				if (bPesado) Efeitos->Faiscas(Eu->GetActorLocation(), ETipoDeFaisca::Fogo, 26, 1.1f);
			}
			Flutuar(TEXT("-") + FString::FromInt(NaTela(Valor)), Eu->GetActorLocation() + FVector(0.0, 0.0, 120.0), Rubro, bPesado ? 32.f : 24.f);
		}
		if (Golpe == TEXT("licao")) Registrar(TEXT("O teto levou metade da sua vida. Da próxima vez, ele derruba."), Rubro, EAba::Combate);
		else if (Golpe == TEXT("risco_licao")) Registrar(NomeDela + TEXT(" passou por cima de você e levou metade da sua vida. Da próxima vez, ele derruba."), Rubro, EAba::Combate);
		else if (Golpe == TEXT("risco")) Registrar(NomeDela + TEXT(" passou por cima de você."), Rubro, EAba::Combate);
		else if (Golpe == TEXT("conta")) Registrar(TEXT("O teto caiu em cima de você."), Rubro, EAba::Combate);
		else if (bPesado) Registrar(NomeDela + TEXT(" acertou um golpe pesado: ") + FString::FromInt(NaTela(Valor)) + TEXT("."), Rubro, EAba::Combate);
		else Registrar(NomeDela + FString::Printf(TEXT(" acerta você: %d."), NaTela(Valor)), Rubro, EAba::Combate, true);
	}
	else if (Tipo == TEXT("acertou"))
	{
		const FString Atingido = Txt(E, TEXT("jogador"));
		if (Atingido == MeuId) return;                     // o seu já veio como "ferido"
		if (C) C->Bote();
		if (const TObjectPtr<ACriatura>* O = Jogadores.Find(Atingido); O && *O)
		{
			(*O)->Figura->Ferido();
			if (Efeitos) Efeitos->Clarao((*O)->CorpoVisivel(), FLinearColor(1.f, 0.16f, 0.1f), 0.5f);
		}
	}
	else if (Tipo == TEXT("abateu"))
	{
		// o registro conta como o mundo contaria; o número sobe de quem caiu, e some
		const FString Dito = Txt(E, TEXT("dito"));
		Registrar(Dito.IsEmpty() ? Txt(E, TEXT("nome")) + TEXT(" caiu.") : Dito, Verde, EAba::Combate);
		Registrar(FString::Printf(TEXT("Experiência: +%.1f."), Num(E, TEXT("xp"))), Verde, EAba::Combate, true);
		Flutuar(FString::Printf(TEXT("+%.1f XP"), Num(E, TEXT("xp"))), OndeEsta(Txt(E, TEXT("criatura"))), Verde, 20.f);
		NaGuilda(FString(), FString());                     // o contrato pode ter andado
		if (Painel == EPainel::Personagem || Painel == EPainel::Bolsa) BuscarPerfil();
		const float Falta = FMath::Max(Eu ? Eu->Figura->AteOContato() : 0.f, MeuTiroChega - static_cast<float>(GetWorld()->GetTimeSeconds()));
		Depois(Falta + 0.06f, [this]() { SomDaTela(TEXT("abate")); });      // depois da pancada que o derrubou
	}
	else if (!C && (Tipo == TEXT("monstro_conjurando") || Tipo == TEXT("interrompeu"))) return;
	else if (Tipo == TEXT("monstro_conjurando"))
	{
		C->bVaiSaltar = Txt(E, TEXT("nome")) == TEXT("Salto");
		Flutuar(C->bVaiSaltar ? TEXT("Vai saltar!") : Txt(E, TEXT("nome")) == TEXT("Cabeçada") ? TEXT("Cabeçada! Saia de perto") : TEXT("Golpe pesado!"), OndeEsta(Quem), Ouro, C->bVaiSaltar ? 28.f : 22.f);
		if (Efeitos) Efeitos->Som(TEXT("aviso"), Meio);
	}
	else if (Tipo == TEXT("interrompeu"))
	{
		Flutuar(TEXT("Interrompido!"), OndeEsta(Quem), Azul, 26.f);
		if (Efeitos)
		{
			Efeitos->Som(TEXT("interrompido"), Meio);
			Efeitos->Faiscas(Meio, ETipoDeFaisca::Azul, 28, 1.1f);
		}
	}
	else if (Tipo == TEXT("aggro")) 
	{
		const FString Dito = Txt(E, TEXT("dito"));
		Registrar(Dito.IsEmpty() ? NomeDela + TEXT(" avança contra você.") : Dito, Ouro, EAba::Combate);
	}
	else if (Tipo == TEXT("desistiu") && !C) return;
	else if (Tipo == TEXT("desistiu")) Registrar(NomeDela + TEXT(" desistiu e voltou para o seu canto."), Areia, EAba::Combate);
	else if (Tipo == TEXT("falhou"))
	{
		MostrarErro(Txt(E, TEXT("motivo")));
		if (Efeitos) Efeitos->SomDaTela(TEXT("erro"));
	}
	else if (Tipo == TEXT("interrompida")) MostrarErro(TEXT("Interrompida: ") + Txt(E, TEXT("motivo")));
	else if (EventoDaMasmorra(Tipo, E) || EventoDoCavaleiro(Tipo, E) || EventoDoCinzal(Tipo, E) || EventoDoUnico(Tipo, E) || EventoDaCasa(Tipo, E) || EventoDaJornada(Tipo, E) || EventoDaEstrada(Tipo, E) || EventoDaJanela(Tipo, E) || EventoDoGuardiao(Tipo, E)) return;
	else if (!C && (Tipo == TEXT("fugiu") || Tipo == TEXT("escapou"))) return;
	else if (Tipo == TEXT("fugiu"))
	{
		Flutuar(TEXT("Foge!"), OndeEsta(Quem), Azul, 22.f);
		Registrar(NomeDela + TEXT(" não quer mais lutar e foge, mancando."), Areia, EAba::Combate);
	}
	else if (Tipo == TEXT("escapou")) Registrar(NomeDela + TEXT(" olhou para trás uma vez, e sumiu no mato."), Areia, EAba::Combate);
	else if (Tipo == TEXT("hesitou")) Flutuar(TEXT("Hesitou"), OndeEsta(Quem), Azul, 20.f);
	else if (Tipo == TEXT("lamina"))
	{
		Registrar(Txt(E, TEXT("nome")) + TEXT(": ") + Txt(E, TEXT("texto")), FLinearColor(0.5f, 0.8f, 1.f));
		Bater(1);
		BuscarPerfil();
	}
	else if (Tipo == TEXT("jogador_caiu") || Tipo == TEXT("reanimando") || Tipo == TEXT("reanimado")) EventoDoGrupo(Tipo, E);
	else if (Tipo == TEXT("chegou") && Txt(E, TEXT("jogador")) != MeuId) Registrar(Txt(E, TEXT("apelido")) + TEXT(" chegou ao campo."), Azul, EAba::Mundo, true);
}

// --- teclas e alvo -----------------------------------------------------------------------------------

void ACardinalZona::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float T = GetWorld()->GetTimeSeconds();
	Flutuantes.RemoveAll([T](const FFlutuante& F) { return T - F.Nasceu > 1.4f; });
	Teclas();
	if (bAtivo && Agora() >= ProximoMundo)
	{
		ProximoMundo = Agora() + 5.f;
		BuscarMundo();
	}
	if (bAtivo && Agora() >= ProximoGrupo)
	{
		ProximoGrupo = Agora() + 2.f;
		NoGrupo(FString(), FString());
	}
	if (Painel == EPainel::Guilda && !PertoDaMestra(1.5f)) Painel = EPainel::Nenhum;
	if (Painel == EPainel::Fornalha && !Fornalha()) Painel = EPainel::Nenhum;
	if (BatidasQueFaltam > 0 && T >= ProximaBatida)
	{
		--BatidasQueFaltam;
		ProximaBatida = T + 1.5f;
		if (Efeitos) Efeitos->SomDaTela(TEXT("batida"));
		if (Eu)
		{
			Eu->Tremer(11.f);
			Eu->Figura->Pulsar();                  // as lâminas ouvem
		}
		for (const auto& Par : Jogadores) if (Par.Value) Par.Value->Figura->Pulsar();
	}
	if (Efeitos && T >= ProximaCentelha)
	{
		ProximaCentelha = T + 0.12f;
		const auto Soltar = [this](const UFigura* F)
		{
			FVector Onde;
			FString Encanto;
			if (!F || !F->Centelha(Onde, Encanto)) return;
			const bool bFogo = Encanto == TEXT("furia") || Encanto == TEXT("brasa"), bOuro = Encanto == TEXT("terra") || Encanto == TEXT("primordial");
			Efeitos->Faiscas(Onde, bFogo ? ETipoDeFaisca::Fogo : bOuro ? ETipoDeFaisca::Ouro : ETipoDeFaisca::Azul, 1, 0.10f);
		};
		if (Eu) Soltar(Eu->Figura);
		for (const auto& Par : Jogadores) if (Par.Value) Soltar(Par.Value->Figura);
	}
	if (Efeitos && T >= ProximoBrilho)
	{
		// o que ainda não foi examinado solta um brilho azul de vez em quando; o contorno é de tudo o que se usa com E (HudSinais.cpp)
		ProximoBrilho = T + 0.55f;
		for (const FVestigio& V : Vestigios) if (!V.bVisto && !EhDoCinzal(V)) Efeitos->Faiscas(V.Onde, ETipoDeFaisca::Azul, 3, 0.28f);
		if (Masmorra && Masmorra->CampoAceso()) Efeitos->Faiscas(Masmorra->OndeDoCampo() + FVector(FMath::FRandRange(-140.0, 140.0), FMath::FRandRange(-140.0, 140.0), 40.0), ETipoDeFaisca::Ouro, 3, 0.35f);
	}
	if (bAtivo) Dicas(DeltaSeconds);
	if (T - CumpridaEm < CumpridaFica && TelaOcupada()) CumpridaEm += DeltaSeconds;      // coberto por uma janela, o aviso espera
	if (bAtivo) AnunciarMissao();
	if (bAtivo) OndeVocePisa();
	if (bAtivo && Terras && bTemSoleira) Terras->Morar(Soleira, Sim(Perfil, TEXT("casa")));
	if (bAtivo && Eu)
	{
		Rastro.RemoveAll([T](const FPegada& P) { return T - P.Quando > 2.5f; });
		Rastro.Add({Mundo::ParaServidor(Eu->GetActorLocation()), T});
	}
	if (!bAtivo || bTrocando || bEnviando || Agora() < ProximoEnvio) return;
	if (Eu && !Eu->Deslizando() && !bCaido)
	{
		const FVector2D P = Mundo::ParaServidor(Eu->GetActorLocation());
		if (FVector2D::Distance(P, UltimaPosicao) > 0.05)
		{
			Fila.Add(FString::Printf(TEXT("{\"tipo\":\"posicao\",\"t\":%.3f,\"x\":%.3f,\"z\":%.3f,\"salto\":%d}"), Agora(), P.X, P.Y, Salto));
			UltimaPosicao = P;
		}
	}
	if (const bool bLe = TelaOcupada(); bLe != bDisseQueLe)
	{
		Fila.Add(FString::Printf(TEXT("{\"tipo\":\"janela\",\"t\":%.3f,\"aberta\":%s}"), Agora(), bLe ? TEXT("true") : TEXT("false")));
		bDisseQueLe = bLe;
	}
	ProximoEnvio = Agora() + 0.1f;
	Enviar();
}

void ACardinalZona::Teclas()
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	if (!C) return;
	if (!bAtivo)
	{
		float EX = 0.f, EY = 0.f;
		ACardinalHud* Escolha = Cast<ACardinalHud>(C->GetHUD());
		if (bEscolhendo && Escolha && C->WasInputKeyJustPressed(EKeys::LeftMouseButton) && C->GetMousePosition(EX, EY)) Escolha->Clicar(EX, EY);
		else if (!bEscolhendo && C->WasInputKeyJustPressed(EKeys::Enter)) Entrar();
		return;
	}
	if ((Forja && (Forja->Aberta() || GFrameCounter == Forja->MudouNoQuadro)) || (Alquimia && (Alquimia->Aberta() || GFrameCounter == Alquimia->MudouNoQuadro)))
	{
		// na bancada, o teclado é da forja ou da alquimia; daqui só os botões da tela
		float FX = 0.f, FY = 0.f;
		ACardinalHud* DaForja = Cast<ACardinalHud>(C->GetHUD());
		if (C->WasInputKeyJustPressed(EKeys::LeftMouseButton) && DaForja && C->GetMousePosition(FX, FY)) DaForja->Clicar(FX, FY);
		return;
	}
	ACardinalHud* DoChat = Cast<ACardinalHud>(C->GetHUD());
	const bool bNoChat = DoChat && DoChat->bMouseNoChat;
	if (Eu) Eu->bRodaOcupada = bNoChat;                         // com o mouse na caixa, a roda é dela, e não da câmera
	if (bNoChat && C->WasInputKeyJustPressed(EKeys::MouseScrollUp)) Rolar(3);
	if (bNoChat && C->WasInputKeyJustPressed(EKeys::MouseScrollDown)) Rolar(-3);
	if (Escrevendo()) return;                                   // as teclas são letras
	if (bQuerEscrever && !C->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		bQuerEscrever = false;
		EscreverNaConversa();
		return;
	}
	if (C->WasInputKeyJustPressed(EKeys::Enter) && GetWorld()->GetTimeSeconds() - EscreveuEm > 0.2)
	{
		EscreverNaConversa();
		return;
	}
	if (C->WasInputKeyJustPressed(EKeys::Tab)) ProximoAlvo();
	if (C->WasInputKeyJustPressed(EKeys::F)) Atacar();
	BotaoDireito(C);
	if (C->WasInputKeyJustPressed(EKeys::LeftMouseButton))
	{
		float X = 0.f, Y = 0.f;
		ACardinalHud* Tela = Cast<ACardinalHud>(C->GetHUD());
		if (!Tela || !C->GetMousePosition(X, Y) || !Tela->Clicar(X, Y)) AlvoNoCursor();
	}
	if (C->WasInputKeyJustPressed(EKeys::M)) AbrirMapa();
	if (C->WasInputKeyJustPressed(EKeys::C)) AbrirPersonagem();
	if (C->WasInputKeyJustPressed(EKeys::J)) AbrirDiario();
	if (C->WasInputKeyJustPressed(EKeys::K)) AbrirArmas();
	if (C->WasInputKeyJustPressed(EKeys::B)) AbrirBolsa();
	if (C->WasInputKeyJustPressed(EKeys::O)) AbrirOpcoes();
	if (C->WasInputKeyJustPressed(EKeys::G)) AbrirGrupo();
	if (C->WasInputKeyJustPressed(EKeys::T)) AbrirArvores();
	if (C->WasInputKeyJustPressed(EKeys::X)) GuardarOuSacar();
	if (TeclasDoCavaleiro(C)) return;
	if (bCaido && C->WasInputKeyJustPressed(EKeys::R)) VoltarAVila();
	const TArray<FObj> Convites = Lista(MeuGrupo, TEXT("convites"));
	if (Painel == EPainel::Saida)
	{
		if (C->WasInputKeyJustPressed(EKeys::Y)) SairDaMasmorra();
		else if (C->WasInputKeyJustPressed(EKeys::N)) Fechar();
	}
	else if (Convites.Num() > 0 && !Sub(MeuGrupo, TEXT("grupo")).IsValid())
	{
		if (C->WasInputKeyJustPressed(EKeys::Y)) NoGrupo(TEXT("aceitar"), Txt(Convites[0], TEXT("grupo")));
		if (C->WasInputKeyJustPressed(EKeys::N)) NoGrupo(TEXT("recusar"), Txt(Convites[0], TEXT("grupo")));
	}
	else if (JanelaAberta())
	{
		if (C->WasInputKeyJustPressed(EKeys::Y)) ResponderJanela(true);
		else if (C->WasInputKeyJustPressed(EKeys::N)) ResponderJanela(false);
	}
	if (C->WasInputKeyJustPressed(EKeys::E))
	{
		// E serve para tudo: fecha o que está aberto ou fala com o que está perto
		const FVestigio* V = VestigioAoAlcance();
		if (AliadoCaido(400.f)) Reanimar();           // quem caiu vem antes de tudo
		else if (Painel == EPainel::Guilda || Painel == EPainel::Informante) ContinuarNaConversa();
		else if (Painel == EPainel::Grupo && !ArmandoQuem.IsEmpty()) ArmandoQuem.Empty();      // um passo de cada vez
		else if (Painel != EPainel::Nenhum) Fechar();
		else if (PertoDaMestra()) AbrirGuilda();
		else if (PertoDaForja()) Forja->Abrir();
		else if (PertoDaAlquimia()) Alquimia->Abrir();
		else if (Masmorra && Eu && !Masmorra->AoAlcance(Eu->GetActorLocation()).IsEmpty()) Tocar(Masmorra->AoAlcance(Eu->GetActorLocation()));
		else if (Salao && Eu && !Salao->AoAlcance(Eu->GetActorLocation()).IsEmpty()) Tocar(Salao->AoAlcance(Eu->GetActorLocation()));
		else if (Salao && Eu && Salao->NaSaida(Eu->GetActorLocation())) PerguntarSeSai();
		else if (PertoDaPedreira()) NaPedreira(TEXT("ver"));
		else if (Fornalha()) NaFornalha();
		else if (Veio()) NoVeio();
		else if (NaSoleira()) NaCasa(TEXT("ver"));
		else if (PertoDaInformante()) NaInformante(TEXT("ouvir"));
		else if (DoCinzal && DoCinzal->Pode == TEXT("decidir")) AbrirEscolha();
		else if (V) Examinar(V->Id);
		else if (Masmorra && Eu && Masmorra->NaSaida(Eu->GetActorLocation())) PerguntarSeSai();
		else if (Masmorra && Eu && !Masmorra->Dentro() && Masmorra->NaBoca(Eu->GetActorLocation())) IrPara(TEXT("dungeon"));
	}
	const FKey Numeros[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero};
	for (int32 i = 0; i < 10; ++i)
		if (C->WasInputKeyJustPressed(Numeros[i])) Usar(i);
}

void ACardinalZona::Selecionar(const FString& Id)
{
	if (Efeitos && !Id.IsEmpty() && Id != Alvo) Efeitos->SomDaTela(TEXT("alvo"));
	Alvo = Id;
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"alvo\",\"t\":%.3f,\"id\":%s}"), Agora(), Id.IsEmpty() ? TEXT("null") : *Aspas(Id)));
	for (const auto& Par : Criaturas) Par.Value->Anel->SetVisibility(Par.Key == Alvo);
}

void ACardinalZona::ProximoAlvo()
{
	if (!Eu) return;
	struct FOpcao { FString Id; double Ordem; };
	TArray<FOpcao> Opcoes;
	for (const auto& Par : Criaturas)
	{
		const ACriatura* C = Par.Value;
		if (!C || C->Morta() || C->bVoltando || C->ForaDeAlcance()) continue;
		const double D = FVector::Dist2D(C->GetActorLocation(), Eu->GetActorLocation());
		if (D < 4000.0) Opcoes.Add({Par.Key, D - (C->bContraVoce ? 100000.0 : 0.0)});      // primeiro quem está contra você
	}
	if (Opcoes.Num() == 0)
	{
		MostrarErro(TEXT("Nenhuma criatura por perto"));
		return;
	}
	Opcoes.Sort([](const FOpcao& A, const FOpcao& B) { return A.Ordem < B.Ordem; });
	const int32 Atual = Opcoes.IndexOfByPredicate([this](const FOpcao& O) { return O.Id == Alvo; });
	Selecionar(Opcoes[(Atual + 1) % Opcoes.Num()].Id);
}

void ACardinalZona::AlvoNoCursor()
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	float X = 0.f, Y = 0.f;
	if (!C || !C->GetMousePosition(X, Y)) return;
	const FString Melhor = CriaturaEm(X, Y);
	if (!Melhor.IsEmpty()) Selecionar(Melhor);
}

FString ACardinalZona::CriaturaEm(float X, float Y) const
{
	const APlayerController* C = GetWorld()->GetFirstPlayerController();
	FString Melhor;
	if (!C) return Melhor;
	double Perto = 1.0;
	for (const auto& Par : Criaturas)
	{
		const ACriatura* Uma = Par.Value;
		FVector2D Cima, Baixo;
		if (!Uma || Uma->Morta() || Uma->ForaDeAlcance()) continue;
		const FVector Alto = Uma->Topo(), Pe(Alto.X, Alto.Y, Uma->GetActorLocation().Z);
		if (!C->ProjectWorldLocationToScreen(Alto, Cima) || !C->ProjectWorldLocationToScreen(Pe, Baixo)) continue;
		// o corpo inteiro vale, do chão ao alto; de perto ele ocupa mais tela, e o alvo cresce junto
		const double Longe = FMath::PointDistToSegment(FVector(X, Y, 0.0), FVector(Cima.X, Cima.Y, 0.0), FVector(Baixo.X, Baixo.Y, 0.0));
		const double Cabe = Longe / FMath::Max(55.0, FVector2D::Distance(Cima, Baixo) * 0.45);
		if (Cabe < Perto)
		{
			Perto = Cabe;
			Melhor = Par.Key;
		}
	}
	return Melhor;
}

void ACardinalZona::BotaoDireito(const APlayerController* C)
{
	const float Ja = static_cast<float>(GetWorld()->GetTimeSeconds());
	if (C->WasInputKeyJustPressed(EKeys::RightMouseButton))
	{
		float X = 0.f, Y = 0.f;
		const ACardinalHud* Tela = Cast<ACardinalHud>(C->GetHUD());
		const bool bNoMundo = C->GetMousePosition(X, Y) && !(Tela && Tela->Cobre(X, Y));
		ApertouEm = bNoMundo ? Ja : -1.f;
		OndeApertou = FVector2D(X, Y);
		JaArrastado = Eu ? Eu->Arrastado : 0.f;
	}
	if (!C->WasInputKeyJustReleased(EKeys::RightMouseButton) || ApertouEm < 0.f) return;
	const bool bToque = Ja - ApertouEm < 0.35f && Eu && Eu->Arrastado - JaArrastado < 1.f;      // uns 14 pontos da tela: mais que isso é olhar em volta
	ApertouEm = -1.f;
	if (!bToque || bCaido || (Devedor && Devedor->bAjoelhado)) return;
	const FString Ali = CriaturaEm(static_cast<float>(OndeApertou.X), static_cast<float>(OndeApertou.Y));
	if (!Ali.IsEmpty())
	{
		if (Ali != Alvo) Selecionar(Ali);
		Atacar();
	}
	// errou o bicho que já está em cima de você: vale assim mesmo. Bicho quieto ou espada guardada, não: ninguém puxa briga nem saca sem querer
	else if (const ACriatura* Dele = Criatura(Alvo); Dele && Dele->bContraVoce && !bEmbainhada) Atacar();
}

void ACardinalZona::Atacar()
{
	if (Alvo.IsEmpty()) ProximoAlvo();
	if (Alvo.IsEmpty() || bCaido) return;
	if (const ACriatura* C = Criatura(Alvo); C && Eu) Eu->Olhar(C->GetActorLocation());
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"atacar\",\"t\":%.3f,\"alvo\":%s}"), Agora(), *Aspas(Alvo)));
}

void ACardinalZona::Usar(int32 Indice)
{
	if (!Barra.IsValidIndex(Indice)) return;
	const FHabilidade& H = Barra[Indice];
	const bool bSemBicho = H.SemBicho();
	if (Alvo.IsEmpty() && !bSemBicho)
	{
		ProximoAlvo();                                          // sem alvo, serve o mais perto: ninguém devia perder a luta por esquecer o Tab
		if (Alvo.IsEmpty()) return;
	}
	if (const ACriatura* C = Criatura(Alvo); C && Eu && !bSemBicho) Eu->Olhar(C->GetActorLocation());
	if (bSemBicho)
	{
		const FString Para = H.DeGente() ? AliadoEscolhido : FString();
		Fila.Add(FString::Printf(TEXT("{\"tipo\":\"habilidade\",\"t\":%.3f,\"id\":%s,\"alvo\":%s}"), Agora(), *Aspas(H.Id), Para.IsEmpty() ? TEXT("null") : *Aspas(Para)));
		return;
	}
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"habilidade\",\"t\":%.3f,\"id\":%s,\"alvo\":%s}"), Agora(), *Aspas(H.Id), Alvo.IsEmpty() ? TEXT("null") : *Aspas(Alvo)));
}

// --- painéis ------------------------------------------------------------------------------------------

bool ACardinalZona::PertoDaMestra(float Folga) const
{
	return Eu && Mestra && FVector::Dist2D(Eu->GetActorLocation(), Mestra->GetActorLocation()) < AMestra::Alcance * Folga;
}

void ACardinalZona::Fechar()
{
	bNosJeitos = false;
	ArmandoQuem.Empty();
	if (Painel == EPainel::Personagem) ClasseNova.Reset();       // fechou depois de ler o aviso da classe
	Painel = EPainel::Nenhum;
	ObraParaVender = 0;
	AvisoDaJanela.Empty();
	if (Efeitos) Efeitos->SomDaTela(TEXT("alvo"), 0.8f);
}

void ACardinalZona::AbrirPersonagem()
{
	if (Painel == EPainel::Personagem)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Personagem;
	bNosJeitos = false;
	if (Efeitos) Efeitos->SomDaTela(TEXT("alvo"));
	BuscarPerfil();
}

void ACardinalZona::AbrirGuilda()
{
	Painel = EPainel::Guilda;
	bNosContratos = bQuerOferta = bQuerRefazer = false;
	DitoDaRecusa.Empty();
	GuildaEm = static_cast<float>(GetWorld()->GetTimeSeconds());
	AvisoDaGuilda.Empty();
	if (Mestra) Mestra->Cumprimentar();
	if (Efeitos) Efeitos->SomDaTela(TEXT("alvo"));
	NaGuilda(FString(), FString());
}

void ACardinalZona::AbrirDiario()
{
	if (Painel == EPainel::Diario)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Diario;
	SomDaTela(TEXT("pagina"));
	BuscarPerfil();
}

void ACardinalZona::AbrirOpcoes()
{
	if (Painel == EPainel::Opcoes)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Opcoes;
	SomDaTela(TEXT("alvo"));
}

void ACardinalZona::OpcoesMudaram()
{
	FOpcoes::Minhas().Guardar();
	Consentir();
	if (Eu) Eu->Figura->Conferir();
	for (const auto& Par : Jogadores) if (Par.Value) Par.Value->Figura->Conferir();
	if (Efeitos) Efeitos->Volume = FOpcoes::Minhas().Volume;
	SomDaTela(TEXT("alvo"));
}

void ACardinalZona::SomDaTela(FName Nome, float Altura)
{
	if (Efeitos) Efeitos->SomDaTela(Nome, Altura);
}

bool ACardinalZona::PertoDaForja() const
{
	return Eu && Forja && FVector::Dist2D(Eu->GetActorLocation(), Forja->Bigorna()) < AForja::Alcance;
}

bool ACardinalZona::PertoDaAlquimia() const
{
	return Eu && Alquimia && FVector::Dist2D(Eu->GetActorLocation(), Alquimia->Bancada()) < AAlquimia::Alcance;
}

const FVestigio* ACardinalZona::VestigioAoAlcance() const
{
	const FVestigio* Melhor = nullptr;
	double Perto = 1.0e9;
	for (const FVestigio& V : Vestigios)
	{
		const double D = Eu ? FVector::Dist2D(Eu->GetActorLocation(), V.Onde) : 0.0;
		if (V.bAoAlcance && D < Perto)
		{
			Perto = D;
			Melhor = &V;
		}
	}
	return Melhor;
}

void ACardinalZona::Bater(int32 Vezes)
{
	BatidasQueFaltam = FMath::Max(BatidasQueFaltam, Vezes);
	ProximaBatida = static_cast<float>(GetWorld()->GetTimeSeconds()) + 0.9f;
}

void ACardinalZona::Examinar(const FString& Id)
{
	if (ExaminarNoCinzal(Id)) return;
	PedirComChave(TEXT("/api/vestigios/examinar"), TEXT(",\"zona_viva\":") + Aspas(ZonaViva) + TEXT(",\"vestigio\":") + Aspas(Id),
		[this](const FObj& V)
		{
			Achado = V;
			Painel = EPainel::Vestigio;
			SomDaTela(TEXT("pagina"));
			if (Sim(V, TEXT("novo"))) Registrar(TEXT("Anotado no diário: ") + Txt(V, TEXT("nome")) + TEXT("."), Azul);
			if (Int(V, TEXT("batidas")) > 0) Bater(Int(V, TEXT("batidas")));
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::ObraPronta(const FString& Titulo, const FObj& Fim)
{
	const FObj I = Sub(Fim, TEXT("item"));
	const bool bTrincou = Sim(I, TEXT("trincou"));
	Registrar(TEXT("Forja: ") + Titulo + (bTrincou ? FString(TEXT(", trincada.")) : FString::Printf(TEXT(", nota %d."), FMath::RoundToInt32(Num(I, TEXT("nota"))))), Ouro);
	SomDaTela(bTrincou ? TEXT("erro") : TEXT("abate"), bTrincou ? 0.7f : 0.9f);
	if (Sim(Fim, TEXT("respondeu"))) Bater(1);
	NaGuilda(FString(), FString());
	BuscarPerfil();
}

void ACardinalZona::FrascoPronto(const FString& Titulo, const FObj& Fim)
{
	const bool bQueimou = Sim(Fim, TEXT("queimou"));
	Registrar(TEXT("Alquimia: ") + Titulo + (bQueimou ? FString(TEXT(", queimado.")) : FString::Printf(TEXT(", nota %d."), FMath::RoundToInt32(Num(Fim, TEXT("nota"))))), Ouro);
	SomDaTela(bQueimou ? TEXT("erro") : TEXT("abate"), bQueimou ? 0.7f : 1.1f);
	if (const FObj Novo = Sub(Fim, TEXT("jogador")); Novo.IsValid()) Perfil = Novo;
}

void ACardinalZona::AtualizarPerfil(const FObj& Novo, const FString& Texto)
{
	if (Novo.IsValid()) Perfil = Novo;
	if (!Texto.IsEmpty()) Registrar(Texto, Ouro);
	SomDaTela(TEXT("abate"), 1.2f);
}

// Uma dica por vez, só quando ela serve, e nunca mais depois que você fez aquilo uma vez.
void ACardinalZona::Dicas(float DeltaSeconds)
{
	enum : int32 { Andou = 1, Girou = 2, Falou = 4, Mirou = 8, Bateu = 16, Examinou = 32, Forjou = 64, Agrupou = 128, Empunhou = 256, Guardou = 512 };
	FOpcoes& O = FOpcoes::Minhas();
	const int32 Antes = O.DicasVistas;
	if (!Eu) return;
	Caminhado += static_cast<float>(Eu->GetVelocity().Size2D()) * DeltaSeconds;
	bool bCriaturaPerto = false;
	for (const auto& Par : Criaturas) bCriaturaPerto |= Par.Value && !Par.Value->Morta() && FVector::Dist2D(Par.Value->GetActorLocation(), Eu->GetActorLocation()) < 2600.0;
	if (Caminhado > 700.f) O.DicasVistas |= Andou;
	if (Eu->Girado > 60.f) O.DicasVistas |= Girou;
	if (Painel == EPainel::Guilda) O.DicasVistas |= Falou;
	if (!Alvo.IsEmpty()) O.DicasVistas |= Mirou;
	if (ProntoEm.Num() > 0 || !AtacandoId.IsEmpty()) O.DicasVistas |= Bateu;
	if (Painel == EPainel::Vestigio) O.DicasVistas |= Examinou;
	if (Forja && Forja->Estado == EForja::Bancada) O.DicasVistas |= Forjou;
	if (Painel == EPainel::Grupo || Sub(MeuGrupo, TEXT("grupo")).IsValid()) O.DicasVistas |= Agrupou;
	if (Int(Perfil, TEXT("empunhada")) > 0) O.DicasVistas |= Empunhou;
	if (bEmbainhada) O.DicasVistas |= Guardou;
	if (O.DicasVistas != Antes) O.Guardar();

	const int32 V = O.DicasVistas;
	const FVestigio* Vestigio = VestigioAoAlcance();
	bool bAlgoBrilha = false;
	for (const FVestigio& Um : Vestigios) bAlgoBrilha |= !Um.bVisto && !EhDoCinzal(Um);
	Dica.Empty();
	if (Painel == EPainel::Saida && (bCaido || !NaSaidaDeBaixo())) Painel = EPainel::Nenhum;      // andou para longe, ou caiu: não quer mais sair
	if (const ACriatura* Caido = AliadoCaido(400.f))
	{
		Dica = ConjurandoId == TEXT("reanimar") ? FString(TEXT("Segurando a mão de ")) + Caido->Nome + TEXT(". Não se mexa") : TEXT("E   levantar ") + Caido->Nome;
		return;
	}
	if (Painel != EPainel::Nenhum) return;
	// o que está ao alcance da mão sempre aparece
	const FString DoCavaleiro = Devedor ? Devedor->Pode : FString();
	const int32 Lado = VaiSaltar() ? Barra.IndexOfByPredicate([](const FHabilidade& B) { return B.Id == TEXT("passo_para_o_lado"); }) : INDEX_NONE;
	if (Lado != INDEX_NONE) Dica = FString::Printf(TEXT("%d   Passo para o Lado"), (Lado + 1) % 10);
	else if (VaiSaltar()) Dica = TEXT("Corra de lado");
	else if (Devedor && Devedor->bAjoelhado) Dica = TEXT("Não se mexa");
	else if (DoCavaleiro == TEXT("golpear")) Dica = Erguida() >= 0.f ? TEXT("Solte E para golpear") : TEXT("Segure E para erguer a arma. Quanto mais alto, mais forte. Ou vá embora");
	else if (DoCavaleiro == TEXT("ajoelhar")) Dica = TEXT("E   ajoelhar diante dele");
	else if (DoCavaleiro == TEXT("desafiar")) Dica = TEXT("E   cruzar espadas com ele");
	else if (PertoDaMestra()) Dica = TEXT("E   falar com a Mestra da Guilda");
	else if (PertoDaForja()) Dica = LaminaPedeConserto() ? TEXT("E   usar a bigorna        K   consertar a sua arma") : TEXT("E   usar a bigorna");
	else if (PertoDaAlquimia()) Dica = TEXT("E   usar a bancada do alquimista");
	else if (Masmorra && !Masmorra->AoAlcance(Eu->GetActorLocation()).IsEmpty())
		Dica = Masmorra->AoAlcance(Eu->GetActorLocation()) == TEXT("gongo") ? TEXT("E   tocar o gongo") : TEXT("E   pressionar a placa");
	else if (Salao && !Salao->AoAlcance(Eu->GetActorLocation()).IsEmpty()) Dica = Salao->Fase < 3 ? TEXT("E   puxar a corrente: o barulho o leva para lá") : TEXT("E   puxar a corrente");
	else if (Salao && Salao->NaSaida(Eu->GetActorLocation())) Dica = TEXT("E   subir de volta à pedreira");
	else if (PertoDaPedreira()) Dica = TEXT("E   olhar o bloco na corda");
	else if (NoFundo() && Salao->bFechada && Mundo::ParaServidor(Eu->GetActorLocation()).Y < 14.0) Dica = TEXT("A passagem se fechou. Espere a tentativa acabar");
	else if (NoFundo() && !Salao->bLuta && !Salao->bVencido) Dica = Salao->Fase < 3 ? TEXT("Ctrl anda sem barulho. Ele está escutando") : TEXT("Ele não ouve mais. Não fique parado");
	else if (const FForno* F = Fornalha()) Dica = F->bAcesa ? FString(TEXT("E   olhar para dentro do fogo")) : TEXT("E   acender a ") + F->Nome;
	else if (const FVeio* Vo = Veio()) Dica = Vo->Nivel == TEXT("seco") ? FString(TEXT("E   tentar o veio (está seco, volta com os dias)")) : TEXT("E   bater no veio (") + Vo->Nivel + TEXT(")");
	else if (NaSoleira()) Dica = Sim(Perfil, TEXT("casa")) ? TEXT("E   entrar em casa") : TEXT("E   olhar o casebre à venda");
	else if (PertoDaInformante()) Dica = TEXT("E   falar com Ória, a que escuta");
	else if (DoCinzal && DoCinzal->Pode == TEXT("decidir")) Dica = TEXT("E   decidir o que fazer com ela");
	else if (Vestigio) Dica = TEXT("E   examinar: ") + Vestigio->Nome;
	else if (Masmorra && Masmorra->NaSaida(Eu->GetActorLocation())) Dica = TEXT("E   sair do Depósito, de volta ao campo");
	else if (Masmorra && !Masmorra->Dentro() && Masmorra->NaBoca(Eu->GetActorLocation())) Dica = TEXT("E   descer ao Depósito do Rei Golem");
	else if (!O.bDicas) return;
	else if (!(V & Andou)) Dica = TEXT("W A S D para andar");
	else if (!(V & Girou)) Dica = TEXT("Segure o botão direito e mova o mouse para olhar em volta");
	else if (!(V & Mirou) && bCriaturaPerto) Dica = TEXT("Tab escolhe a criatura mais próxima");
	else if (!(V & Bateu) && !Alvo.IsEmpty()) Dica = TEXT("Botão direito na criatura, ou F, começa o ataque. Os números do teclado usam as suas habilidades");
	else if (!(V & Empunhou) && Lista(Perfil, TEXT("armas")).Num() > 0) Dica = TEXT("Você tem uma arma que você mesmo forjou. K para empunhar");
	else if (!(V & Agrupou) && Jogadores.Num() > 0) Dica = TEXT("Tem mais gente no campo. G mostra quem está por perto e convida para um grupo");
	else if (!(V & Examinou) && bAlgoBrilha) Dica = TEXT("Alguma coisa brilha em azul aqui perto. Vá olhar");
	else if (!(V & Falou)) Dica = TEXT("A Mestra da Guilda, ao lado do quadro de avisos, tem trabalho para você");
	else if (Embaixo()) return;
	else if (!(V & Guardou) && !bCriaturaPerto && (V & Bateu)) Dica = TEXT("X guarda e saca a arma. Nem todo lugar pede uma na mão");
	else if (!(V & Forjou) && FVector::Dist2D(Eu->GetActorLocation(), Forja ? Forja->Bigorna() : FVector::ZeroVector) < 1800.0) Dica = TEXT("A oficina da vila está aberta. O fogo é de quem quiser usar");
}

void ACardinalZona::PedirComChave(const FString& Rota, const FString& Campos, FResposta Ok, FFalha Falhou, bool bDaJanela)
{
	const FString Corpo = TEXT("{\"token\":") + Aspas(Chave) + Campos + TEXT("}");
	if (Painel == EPainel::Nenhum || !bDaJanela)
	{
		Pedir(Rota, Corpo, MoveTemp(Ok), MoveTemp(Falhou));
		return;
	}
	// pedido feito de dentro de uma janela: a tela mostra "aguarde" até a resposta e a recusa sai na caixa da janela
	if (PedidosDaJanela == 0) EsperandoDesde = GetWorld()->GetTimeSeconds();
	++PedidosDaJanela;
	const EPainel Origem = Painel;
	Pedir(Rota, Corpo,
		[this, Ok = MoveTemp(Ok)](const FObj& R)
		{
			PedidosDaJanela = FMath::Max(0, PedidosDaJanela - 1);
			if (Ok) Ok(R);
		},
		[this, Origem, Falhou = MoveTemp(Falhou)](const FString& Motivo)
		{
			PedidosDaJanela = FMath::Max(0, PedidosDaJanela - 1);
			bErroDeJanela = true;
			OrigemDoErro = Origem;
			if (Falhou) Falhou(Motivo);
			bErroDeJanela = false;
		});
}

// o motivo que só interessa a quem programa (servico.py, MOTIVO_TECNICO) não vai para a tela: fica no registro do Unreal e no terminal do servidor
FString ACardinalZona::SemMotivoTecnico(const FString& Motivo)
{
	static const TCHAR* const Marcas[] = {TEXT("desconhecid"), TEXT("malformad"), TEXT("ação do futuro"), TEXT("ação antiga demais"), TEXT("entradas demais")};
	for (const TCHAR* const Marca : Marcas)
		if (Motivo.Contains(Marca))
		{
			UE_LOG(LogTemp, Warning, TEXT("Cardinal: o servidor recusou: %s"), *Motivo);
			return TEXT("Alguma coisa deu errado. Tente de novo.");
		}
	return Motivo;
}

FString ACardinalZona::FraseDaJanela(const FString& Motivo)
{
	FString T = SemMotivoTecnico(Motivo).TrimStartAndEnd();
	if (T.IsEmpty() || T == TEXT("sem resposta"))
		return TEXT("O servidor não respondeu a tempo. Veja se ele está ligado e tente de novo em instantes.");
	T = T.Left(1).ToUpper() + T.Mid(1);
	if (!T.EndsWith(TEXT(".")) && !T.EndsWith(TEXT("!")) && !T.EndsWith(TEXT("?"))) T += TEXT(".");
	return T;
}

void ACardinalZona::AvisarNaJanela(const FString& Texto, bool bRuim, EPainel Origem)
{
	if (!bRuim && Painel == EPainel::Nenhum) return;  // sucesso com a janela fechada já foi dito no registro; a recusa, não, e espera
	PainelDoAviso = bRuim ? Origem : EPainel::Nenhum;
	AvisoDaJanela = Texto;
	bAvisoRuim = bRuim;
	AvisoDaJanelaEm = GetWorld()->GetTimeSeconds();
}

void ACardinalZona::IrPara(const FString& Onde)
{
	if (bTrocando || bCaido) return;
	bTrocando = true;
	SomDaTela(TEXT("batida"), 1.3f);
	Pedir(TEXT("/api/zona/entrar"), TEXT("{\"token\":") + Aspas(Chave) + TEXT(",\"zona\":") + Aspas(Onde) + TEXT("}"),
		[this](const FObj& I) { Comecar(I); },
		[this](const FString& Motivo)
		{
			bTrocando = false;
			bEnviando = false;
			MostrarErro(Motivo);
		});
}

void ACardinalZona::Tocar(const FString& Oque)
{
	Fila.Add(FString::Printf(TEXT("{\"tipo\":\"usar\",\"t\":%.3f,\"id\":\"%s\"}"), Agora(), *Oque));
}

bool ACardinalZona::EventoDaMasmorra(const FString& Tipo, const FObj& E)
{
	const FLinearColor Aviso_(1.f, 0.72f, 0.3f);
	if (Tipo == TEXT("porta"))
	{
		Registrar(TEXT("Pedra arrasta em pedra. Uma porta se abriu."), Ouro);
		SomDaTela(TEXT("desaba"), 0.75f);
		if (Eu) Eu->Tremer(6.f);
	}
	else if (Tipo == TEXT("placa"))
	{
		const bool bCerta = Sim(E, TEXT("certa"));
		SomDaTela(bCerta ? TEXT("bigorna") : TEXT("erro"), bCerta ? 1.3f : 0.6f);
		if (!bCerta) Registrar(TEXT("As placas se apagam. Alguma coisa quente acordou."), Rubro, EAba::Combate);
	}
	else if (Tipo == TEXT("gongo"))
	{
		if (Masmorra) Masmorra->Balancar();
		if (Efeitos) Efeitos->Som(TEXT("gongo"), Posicao(E, TEXT("pos")) + FVector(0.0, 0.0, 170.0));
	}
	else if (Tipo == TEXT("pancada"))
	{
		if (Efeitos) Efeitos->SomDaTela(TEXT("aviso"), 0.7f);
	}
	else if (Tipo == TEXT("pancada_caiu"))
	{
		const FVector Onde = Posicao(E, TEXT("pos"));
		if (Efeitos)
		{
			Efeitos->Som(TEXT("batida"), Onde, 1.2f);
			Efeitos->Faiscas(Onde + FVector(0.0, 0.0, 20.0), ETipoDeFaisca::Fogo, 60, 1.5f);
		}
		if (Eu) Eu->Tremer(FVector::Dist2D(Eu->GetActorLocation(), Onde) < 1200.0 ? 16.f : 7.f);
	}
	else if (Tipo == TEXT("coluna"))
	{
		Registrar(TEXT("A coluna desabou sobre o Rei Golem. A couraça rachou!"), Aviso_, EAba::Combate);
		SomDaTela(TEXT("desaba"));
		if (Eu) Eu->Tremer(18.f);
	}
	else if (Tipo == TEXT("bracada"))
	{
		if (Efeitos) Efeitos->SomDaTela(TEXT("aviso"), 1.1f);
	}
	else if (Tipo == TEXT("empurrou"))
	{
		if (Txt(E, TEXT("jogador")) == MeuId && Eu) Eu->Tremer(14.f);
	}
	else if (Tipo == TEXT("conta"))
	{
		Registrar(TEXT("O Rei Golem ergue os dois braços, e as tochas começam a se apagar."), Rubro, EAba::Combate);
		if (Efeitos) Efeitos->SomDaTela(TEXT("aviso"), 0.5f);
		SomDaTela(TEXT("gongo"), 0.5f);
	}
	else if (Tipo == TEXT("conta_caiu"))
	{
		const bool bRachou = Sim(E, TEXT("rachou"));
		Registrar(bRachou ? TEXT("O teto desceu, e caiu nele também. A couraça rachou!") : TEXT("O teto desceu no salão inteiro. Ninguém estava atrás de uma coluna."), bRachou ? Aviso_ : Rubro, EAba::Combate);
		SomDaTela(TEXT("desaba"));
		if (Eu) Eu->Tremer(24.f);
	}
	else if (Tipo == TEXT("chamado")) Registrar(TEXT("O Rei Golem bate no peito, e um trabalhador larga a carga e vem."), Rubro, EAba::Combate);
	else if (Tipo == TEXT("refez")) Registrar(TEXT("O Rei Golem ergue as colunas de volta, uma por uma, e retoma o trabalho."), Areia, EAba::Combate);
	else if (Tipo == TEXT("masmorra_vencida"))
	{
		if (Sim(E, TEXT("em_paz")))
			for (const auto& Par : Criaturas) if (Par.Value && Par.Value->Monstro.StartsWith(TEXT("rei_golem"))) Par.Value->Adormecer();
		Achado = E;
		Painel = EPainel::Vestigio;
		SomDaTela(TEXT("gongo"), 0.7f);
		BuscarPerfil();
	}
	else return false;
	return true;
}

void ACardinalZona::AbrirArmas()
{
	// a mesma janela da bolsa, já nas armas
	if (Painel == EPainel::Bolsa && AbaDaBolsa == 1)
	{
		Fechar();
		return;
	}
	if (Painel != EPainel::Bolsa) AbrirBolsa();
	AbaDaBolsa = 1;
	PaginaDaBolsa = 0;
}

void ACardinalZona::AbrirBolsa()
{
	if (Painel == EPainel::Bolsa)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Bolsa;
	AbaDaBolsa = PaginaDaBolsa = 0;
	ItemVisto.Empty();
	SomDaTela(TEXT("pagina"), 0.8f);
	BuscarPerfil();
}

void ACardinalZona::Empunhar(int32 Obra)
{
	PedirComChave(TEXT("/api/arma/empunhar"), FString::Printf(TEXT(",\"obra\":%d"), Obra),
		[this, Obra](const FObj& P)
		{
			Perfil = P;
			SomDaTela(TEXT("bigorna"), Obra > 0 ? 1.5f : 0.8f);
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::Engastar(int32 Obra, const FString& Material, const FString& Raridade)
{
	PedirComChave(TEXT("/api/arma/engastar"), FString::Printf(TEXT(",\"obra\":%d,\"material\":"), Obra) + Aspas(Material) + TEXT(",\"raridade\":") + Aspas(Raridade),
		[this](const FObj& P)
		{
			Perfil = P;
			SomDaTela(TEXT("chiado"));
			Registrar(TEXT("O núcleo se desfez na arma, e ficou."), FLinearColor(1.f, 0.72f, 0.3f));
			if (Eu) Eu->Figura->Pulsar();
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::PrenderNaArma(int32 Obra, const FString& Material)
{
	const bool bTirar = Material.IsEmpty();
	PedirComChave(TEXT("/api/arma/complemento"), FString::Printf(TEXT(",\"obra\":%d,\"material\":"), Obra) + Aspas(Material),
		[this, bTirar](const FObj& P)
		{
			Perfil = P;
			SomDaTela(TEXT("alvo"));
			Registrar(bTirar ? TEXT("Complemento removido. Ele voltou inteiro para a mochila.") : TEXT("Complemento equipado na arma."), FLinearColor(1.f, 0.72f, 0.3f));
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::BuscarPerfil()
{
	Pedir(TEXT("/api/perfil"), TEXT("{\"token\":") + Aspas(Chave) + TEXT("}"),
		[this](const FObj& P)
		{
			Perfil = P;
			if (const FString Chegou = Txt(P, TEXT("chegou")); !Chegou.IsEmpty())      // o que a caixa do leilão e das encomendas guardou
			{
				Registrar(Chegou, FLinearColor(1.f, 0.8f, 0.4f));
				Falar(Chegou);
				SomDaTela(TEXT("pagina"), 0.9f);
			}
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}

void ACardinalZona::NaGuilda(const FString& Acao, const FString& IdDoPedido)
{
	const FString Rota = Acao.IsEmpty() ? FString(TEXT("/api/guilda")) : TEXT("/api/guilda/") + Acao;
	const FString Corpo = TEXT("{\"token\":") + Aspas(Chave) + (IdDoPedido.IsEmpty() ? FString() : TEXT(",\"pedido\":") + Aspas(IdDoPedido)) + TEXT("}");
	Pedir(Rota, Corpo,
		[this, Acao, IdDoPedido](const FObj& Q)
		{
			Quadro = Q;
			if (Acao == TEXT("aceitar"))
				for (const FObj& Minha : Lista(Q, TEXT("meus")))
				{
					const TArray<TSharedPtr<FJsonValue>>* Onde = nullptr;
					if (Txt(Minha, TEXT("id")) != IdDoPedido || !Minha->TryGetArrayField(TEXT("regioes"), Onde) || !Onde || Onde->Num() == 0) continue;
					const FRegiao* Uma = Regiao((*Onde)[0]->AsString());
					Registrar(Onde->Num() > 1 ? FString(TEXT("Marcado no mapa (M): qualquer campo de caça serve.")) : TEXT("Marcado no mapa (M): ") + (Uma ? Uma->Nome : FString()) + TEXT("."), Ouro);
				}
			FString Nova;
			if (const FObj Entregue = Sub(Q, TEXT("entregue")); Entregue.IsValid())
			{
				Nova = FString::Printf(TEXT("Entregue! +%d moedas. "), Int(Entregue, TEXT("recompensa"))) + Txt(Entregue, TEXT("mudanca"));
				if (Efeitos) Efeitos->SomDaTela(TEXT("abate"), 1.12f);
			}
			if (const FObj Venda = Sub(Q, TEXT("venda")); Venda.IsValid() && Int(Venda, TEXT("itens")) > 0)
			{
				Nova = FString::Printf(TEXT("Saque vendido: %d itens por %d moedas."), Int(Venda, TEXT("itens")), Int(Venda, TEXT("moedas")));
				if (Efeitos) Efeitos->SomDaTela(TEXT("abate"), 1.25f);
			}
			if (Acao == TEXT("risca"))
			{
				AvisoDaGuilda.Empty();                        // o que ela disse está na fala do quadro
				if (!IdDoPedido.IsEmpty()) BuscarPerfil();
				SomDaTela(TEXT("pagina"), 0.8f);
			}
			if (Nova.IsEmpty()) return;
			AvisoDaGuilda = Nova;
			Registrar(TEXT("Guilda: ") + Nova, Ouro);
		},
		[this](const FString& Motivo)
		{
			AvisoDaGuilda = Motivo.Left(1).ToUpper() + Motivo.Mid(1) + TEXT(".");
			if (Painel == EPainel::Guilda && Efeitos) Efeitos->SomDaTela(TEXT("erro"));
		});
}

void ACardinalZona::BuscarMundo()
{
	Pedir(TEXT("/api/mundo"), FString(),
		[this](const FObj& M)
		{
			Dia = Int(M, TEXT("dia"));
			Selos.Empty();
			for (const FObj& Z : Lista(M, TEXT("zonas")))
			{
				if (Txt(Z, TEXT("id")) != TEXT("campo_aberto")) continue;
				if (Sim(Z, TEXT("mare"))) Selos += TEXT("Maré de monstros  ");
				if (Sim(Z, TEXT("estouro"))) Selos += TEXT("Estouro!  ");
			}
			// a Batida que veio de longe não tem notícia: só o chão conta
			const int32 Tremores = Int(M, TEXT("tremores"));
			if (UltimoTremor >= 0 && Tremores > UltimoTremor) Bater(2);
			UltimoTremor = Tremores;
			// as notícias do mundo entram no registro; ao chegar, só a mais recente
			const TArray<FObj> Noticias = Lista(M, TEXT("eventos"));
			const int32 Antes = UltimaNoticia;
			for (int32 i = 0; i < Noticias.Num(); ++i)
			{
				const int32 N = Int(Noticias[i], TEXT("id"));
				if (N <= Antes) continue;
				UltimaNoticia = FMath::Max(UltimaNoticia, N);
				const FString Dita = Txt(Noticias[i], TEXT("texto"));
				if (i >= Noticias.Num() - (Antes < 0 ? 1 : 3)) Registrar(Dita, Areia, EAba::Mundo);
				if (Antes >= 0 && Sim(Noticias[i], TEXT("batida"))) Bater(2);       // o chão treme junto com a notícia
			}
		},
		[](const FString&) {}, TEXT("GET"));
}

// --- ajudas --------------------------------------------------------------------------------------------

ACriatura* ACardinalZona::Criatura(const FString& Id) const
{
	const TObjectPtr<ACriatura>* C = Criaturas.Find(Id);
	return C ? C->Get() : nullptr;
}

FVector ACardinalZona::OndeEsta(const FString& Id) const
{
	if (const ACriatura* C = Criatura(Id)) return C->Topo();
	return Eu ? Eu->GetActorLocation() + FVector(0.0, 0.0, 120.0) : FVector::ZeroVector;
}

void ACardinalZona::Flutuar(const FString& Texto, const FVector& Onde, const FLinearColor& Cor, float Tamanho)
{
	Flutuantes.Add({Texto, Onde + FVector(FMath::FRandRange(-25.0, 25.0), FMath::FRandRange(-25.0, 25.0), 0.0), Cor, static_cast<float>(GetWorld()->GetTimeSeconds()), Tamanho});
}

FString ACardinalZona::NomeDaHabilidade(const FString& Id) const
{
	for (const FHabilidade& H : Barra) if (H.Id == Id) return H.Nome;
	return TEXT("Você");
}

void ACardinalZona::Registrar(const FString& Texto, const FLinearColor& Cor, EAba Aba, bool bDetalhe)
{
	FLinhaDoChat Nova;
	Nova.Texto = Texto;
	Nova.Cor = Cor;
	Nova.Aba = Aba;
	Nova.bDetalhe = bDetalhe;
	Juntar(Nova);
}

void ACardinalZona::MostrarErro(const FString& Texto)
{
	if (bErroDeJanela)
	{
		AvisarNaJanela(FraseDaJanela(Texto), true, OrigemDoErro);
		if (Painel == EPainel::Nenhum)                // a janela já fechou: o motivo espera, e a linha avisa que existe
		{
			Erro = TEXT("Pedido recusado. Abra a janela de novo para ver o motivo.");
			ErroEm = GetWorld()->GetTimeSeconds();
		}
		return;
	}
	Erro = SemMotivoTecnico(Texto);
	Erro = Erro.Left(1).ToUpper() + Erro.Mid(1);
	ErroEm = GetWorld()->GetTimeSeconds();
}
