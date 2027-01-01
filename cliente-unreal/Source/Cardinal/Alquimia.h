// A bancada do alquimista e a fila de lotes. O servidor aquece, mistura, guarda o segredo (temperatura e nota) e julga;
// daqui só sai o que a mão fez: os toques do pilão e da colher, o tempo despejando, a chama e o frasco fechado (/api/alquimia/*).
// A fila de lotes (/api/producao/*) anda com os dias do mundo, com a pessoa dentro do jogo ou fora dele.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Alquimia.generated.h"

class ACardinalZona;
class FJsonObject;
class UPointLightComponent;
class UStaticMeshComponent;

enum class EAlquimia : uint8 { Fechada, Escolha, Bancada, Fim };
enum class EGestoAlq : uint8 { Moer, Mexer };

struct FAviso
{
	FString Texto;
	FLinearColor Cor;
	float X = 0.5f, Y = 0.5f, Resta = 1.9f;
};

struct FBolha
{
	float X = 0.f, Y = 0.f, VY = 0.f, Resta = 0.f, Dura = 1.f;
};

UCLASS()
class CARDINAL_API AAlquimia : public AActor
{
	GENERATED_BODY()

public:
	/** Há um pedido à bancada no ar: a tela mostra "aguarde" e a pessoa não precisa apertar de novo. */
	bool Pedindo() const { return bPedindo; }
	AAlquimia();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void Abrir();
	void Fechar();
	void Escolher(const FString& Receita);
	void Preparar();
	void Ingrediente(int32 Indice);
	void QuerMexer();
	void Toque(int32 Lado);
	void AlternarDespejo();
	void Chama(float Nivel);
	void Concluir();
	/** Volta à tela da receita sem fechar o frasco: nada se gasta. */
	void Desistir();
	void Vender();
	void Usar();

	// a fila de lotes
	void BuscarFila();
	void MaisPecas(int32 Passo);
	void IniciarLote(const FString& Receita);
	void RetirarLote(int32 Posicao);
	void CancelarLote(int32 Posicao);

	bool Aberta() const { return Estado != EAlquimia::Fechada; }
	float Agora() const;
	/** O relógio da bancada, parado no fim da sessão: depois dele o servidor só aceita fechar o frasco. */
	float TAgora() const;
	FString Guia() const;
	FVector Bancada() const { return GetActorLocation(); }
	FString NomeDe(const FString& Id) const;

	static constexpr float Alcance = 330.f;

	EAlquimia Estado = EAlquimia::Fechada;
	EGestoAlq Gesto = EGestoAlq::Moer;
	/** A receita escolhida é de forja: o lote usa ferro bruto, e a prova ao vivo se faz na bigorna, não aqui. */
	bool DaForja() const;
	FString QualReceita = TEXT("oleo_de_lamina"), Titulo, Problema;
	TSharedPtr<FJsonObject> Inicio, Retrato, Resultado, Fila;
	TArray<FString> Ingredientes;
	TArray<FAviso> Avisos;
	TArray<FBolha> Bolhas;
	int32 Qual = 0, Pecas = 5;

	TWeakObjectPtr<ACardinalZona> Zona;
	/** Quadro em que abriu ou fechou: a mesma tecla não pode abrir e fechar de uma vez. */
	uint64 MudouNoQuadro = 0;

	/** Quanto o pilão ou a colher trabalharam há pouco, de 0 a 1: só serve para a mão da tela balançar. */
	float Balanco = 0.f;
	bool bDespejando = false;

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Mesa;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UPointLightComponent> Luz;

private:
	void Teclado();
	void Enviar();
	void Receber(const TSharedPtr<FJsonObject>& R);
	void Dizer(const FString& Texto, const FLinearColor& Cor);
	void EncerrarToques();
	void SoltarDespejo();
	void PedirFim();
	void AposFila(const TSharedPtr<FJsonObject>& R);

	TArray<FString> Entradas, Toques;
	FString IdDaBancada;
	double Zero = 0.0;
	float ProximoEnvio = 0.f, DespejoDesde = -1.f, UltimoToque = 0.f;
	bool bEnviando = false, bConcluindo = false, bPedindo = false, bNoMeio = false, bFechado = false;
};
