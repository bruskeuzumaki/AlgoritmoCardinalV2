// A oficina da vila e a bancada da forja. O servidor esquenta, esfria e julga; daqui só sai o que a mão fez:
// a trajetória do martelo, o tempo segurando a tecla, o fole, o balde e a lixa (/api/forja/*).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Forja.generated.h"

class ACardinalZona;
class FJsonObject;
class UPointLightComponent;
class UStaticMeshComponent;

enum class EForja : uint8 { Fechada, Escolha, Bancada, Fim };
/** Que janela de materiais está aberta sobre a oficina. */
enum class ESeletor : uint8 { Nenhum, Metal, Complemento };

/** Um instante do martelo (ou da lixa): x ao longo da peça, y acima dela, t no relógio da forja. */
struct FInstante
{
	float X = 0.f, Y = 0.f, T = 0.f;
};

struct FRecado
{
	FString Texto;
	FLinearColor Cor;
	float X = 0.5f, Y = 0.5f, Resta = 1.7f;
};

struct FFagulha
{
	float X = 0.f, Y = 0.f, VX = 0.f, VY = 0.f, Resta = 0.f, Dura = 1.f;
};

UCLASS()
class CARDINAL_API AForja : public AActor
{
	GENERATED_BODY()

public:
	AForja();
	/** Há um pedido à forja no ar: a tela mostra "aguarde" e a pessoa não precisa apertar de novo. */
	bool Pedindo() const { return bPedindo; }
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void Abrir();
	void Fechar();
	void Escolher(const FString& Receita, const FString& Material);
	/** O complemento da peça que vai nascer; vazio = nenhum. */
	void EscolherComplemento(const FString& Material);
	void AbrirSeletor(ESeletor Qual);
	/** Entre a bigorna e o lote. Cada lado busca de novo o que pode ter mudado no outro. */
	void VerOLote(bool bLote);
	/** Pede ao servidor o que dá para fazer com o que está na mochila. */
	void BuscarOficina();
	/** Outra pessoa vai usar a bancada: nada da anterior fica. */
	void Esquecer();
	bool Procurando() const { return bProcurando; }
	void Acender();
	void AlternarFogo();
	void Fole(float Nivel);
	void Temperar(const TCHAR* Meio);
	void Normalizar();
	void AlternarRevenir();
	void Concluir();

	bool Aberta() const { return Estado != EForja::Fechada; }
	bool NaForja() const;
	bool NaBigorna() const;
	bool PodeRevenir() const;
	float Agora() const;
	FString Guia() const;
	FLinearColor CorDaPeca() const;
	FVector Bigorna() const { return GetActorLocation(); }

	static constexpr float Alcance = 330.f;

	// geometria da bancada.png, em pixels da imagem (1400 x 600)
	// (uma por linha: o compilador da Microsoft recusa várias na mesma declaração em classe exportada)
	static constexpr float PX0 = 400.f;
	static constexpr float PX1 = 1000.f;
	static constexpr float PTopo = 340.f;
	static constexpr float PAltura = 90.f;
	static constexpr float PCurso = 330.f;

	EForja Estado = EForja::Fechada;
	ESeletor Seletor = ESeletor::Nenhum;
	int32 PaginaDoSeletor = 0;
	/** A oficina mostra o lote em vez da peça feita na bigorna. */
	bool bEmLote = false;
	FString QualReceita, QualMaterial, QualComplemento, Titulo, Problema;
	TSharedPtr<FJsonObject> Catalogo, Inicio, Retrato, Resultado;
	TArray<float> Alvo, Perfil;
	TArray<FRecado> Recados;
	TArray<FFagulha> Fagulhas;
	float XDaTecla = 0.5f, Martelo = 0.f;
	/** Quanto a tecla Espaço já carregou, de 0 a 1; negativo = não está carregando. */
	float Carga() const;

	// onde a HUD desenhou a bancada: converte o mouse em posição na peça
	float TelaX = 0.f, TelaY = 0.f, TelaEscala = 1.f;

	TWeakObjectPtr<ACardinalZona> Zona;
	/** Quadro em que abriu ou fechou: a mesma tecla não pode abrir e fechar de uma vez. */
	uint64 MudouNoQuadro = 0;

	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<USceneComponent> Raiz;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UStaticMeshComponent> Oficina;
	UPROPERTY(VisibleAnywhere, Category = "Cardinal") TObjectPtr<UPointLightComponent> Brasa;

private:
	void Teclado();
	void Mirar();
	void Mouse();
	void Enviar();
	void Receber(const TSharedPtr<FJsonObject>& R);
	void Dizer(const FString& Texto, float X, float Y, const FLinearColor& Cor);
	void Faiscar(float X, int32 Quantas);
	void ComecarRevenir();
	void SoltarRevenir();
	void EncerrarToques();
	void Pedir_Fim();
	void CursorPreso(bool bPreso);
	/** A escolha tem de existir na lista; e, sem metal para ela, passa ao primeiro que baste. */
	void AcertarEscolha(bool bTrocarMetal);

	TArray<FString> Fila, Toques;
	TArray<FInstante> Traco, Lixa;
	FString IdDaForja, Pelicula;
	double Zero = 0.0;
	float ProximoEnvio = 0.f, CargaDesde = -1.f, RevenirDesde = -1.f, UltimoToque = 0.f, UltimaLixa = -1.f;
	bool bProcurando = false, bEnviando = false, bConcluindo = false, bTrazendo = false, bLixando = false, bPedindo = false;
	float MouseAntes = -1.f;                // a mira segue o mouse quando ele se mexe; parado, valem as setas
	bool bNoMeio = false;                   // saiu com a peça no fogo: ao voltar, ela continua lá
};
