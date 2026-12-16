// A ligação com o servidor.py (/api/zona/*). O servidor decide tudo: quem aparece, quem ataca, quem cai.
// Aqui só se mandam intenções e se desenha a resposta.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Zona.generated.h"

class ACriatura;
class AEfeitos;
class AJogador;
class FJsonObject;

struct FHabilidade
{
	FString Id, Nome, Efeito;
	float Recarga = 0.f;
};

struct FFlutuante
{
	FString Texto;
	FVector Onde;
	FLinearColor Cor;
	float Nasceu = 0.f, Tamanho = 20.f;
};

struct FLinhaDeRegistro
{
	FString Texto;
	FLinearColor Cor;
	float Nasceu = 0.f;
};

UCLASS(Config = Game)
class CARDINAL_API ACardinalZona : public AActor
{
	GENERATED_BODY()

public:
	ACardinalZona();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(Config) FString Servidor = TEXT("http://127.0.0.1:8765");
	UPROPERTY(Config) FString Preset = TEXT("guerreiro");
	UPROPERTY(Config) FString Apelido;
	UPROPERTY(Config) float Volume = 0.8f;

	// --- o que o HUD lê ---
	TArray<FHabilidade> Barra;
	TMap<FString, float> ProntoEm;
	TArray<FFlutuante> Flutuantes;
	TArray<FLinhaDeRegistro> Registros;
	FString Aviso, Erro, MeuApelido, NomeDaZona, Alvo, ConjurandoId;
	float ErroEm = -10.f, FeridoEm = -10.f, GravidadeDaFerida = 0.f, RecargaGlobalAte = 0.f, ConjuraDe = 0.f, ConjuraAte = 0.f, Vida = 100.f, VidaMaxima = 100.f, RenasceEm = 0.f, DuracaoDoPesado = 1.5f;
	bool bAtivo = false, bCaido = false;

	float Agora() const;
	ACriatura* Criatura(const FString& Id) const;
	const TMap<FString, TObjectPtr<ACriatura>>& Todas() const { return Criaturas; }
	const TMap<FString, TObjectPtr<ACriatura>>& Outros() const { return Jogadores; }

private:
	using FResposta = TFunction<void(const TSharedPtr<FJsonObject>&)>;
	using FFalha = TFunction<void(const FString&)>;
	void Pedir(const FString& Rota, const FString& Corpo, FResposta Ok, FFalha Falhou);

	void Entrar();
	void CriarPersonagem();
	void EntrarNaZona();
	void Comecar(const TSharedPtr<FJsonObject>& I);
	void SemServidor(const FString& Motivo);
	void Enviar();
	void Receber(const TSharedPtr<FJsonObject>& Retrato);
	void ReceberCriaturas(const TSharedPtr<FJsonObject>& Retrato);
	void ReceberJogadores(const TSharedPtr<FJsonObject>& Retrato);
	void Evento(const TSharedPtr<FJsonObject>& E);

	void Teclas();
	void Selecionar(const FString& Id);
	void ProximoAlvo();
	void AlvoNoCursor();
	void Usar(int32 Indice);

	void Flutuar(const FString& Texto, const FVector& Onde, const FLinearColor& Cor, float Tamanho);
	void Registrar(const FString& Texto, const FLinearColor& Cor);
	void MostrarErro(const FString& Texto);
	FVector OndeEsta(const FString& Id) const;
	FString ArquivoDaChave() const;
	ACriatura* Criar(bool bJogador);

	UPROPERTY(Transient) TMap<FString, TObjectPtr<ACriatura>> Criaturas;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<ACriatura>> Jogadores;
	UPROPERTY(Transient) TObjectPtr<AJogador> Eu;
	UPROPERTY(Transient) TObjectPtr<AEfeitos> Efeitos;

	TArray<FString> Fila;
	FString Chave, MeuId, ZonaViva;
	double Inicio = 0.0;
	float ProximoEnvio = 0.f;
	int32 Desde = 0, Salto = 0;
	bool bEnviando = false, bOcupado = false;
	FVector2D UltimaPosicao = FVector2D(9999.0, 9999.0);
};
