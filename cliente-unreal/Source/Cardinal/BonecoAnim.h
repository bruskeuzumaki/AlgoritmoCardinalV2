// Toca um clipe por vez no boneco, misturando a pose antiga com a nova na troca. Sem Blueprint de animação.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "BonecoAnim.generated.h"

class UAnimSequence;

/** Um golpe de espada é desenhado aqui, por cima do que as pernas fazem: dá para golpear correndo. */
enum class EGolpe : uint8 { Nenhum, Descendente, Reves, Estocada, Arco, Lancar, Erguer, Colher, Atirar, Cantar, Firme, Arremeter, Ressoar, Volta, Acender, Martelar, Brasa, Mirar, Nota, Aparar, Respirar, Consertar, Lacar, Acalmar, Repicar, Coralizar, Chamar };

/** O que o corpo segura enquanto uma habilidade da espada se prepara. */
enum class EPreparo : uint8 { Nenhum, Ressoar, Martelar, Consertar, Socorrer };

/** Onde o golpe está agora, no espaço do corpo (cm; frente +Y, lado direito -X). */
struct FPasso
{
	float Giro = 0.f;            // tronco, em graus
	float Inclina = 0.f;         // tronco para a frente, em graus
	float Peso = 0.f;            // 0: os braços são do clipe; 1: são da esgrima
	float Corte = 0.f;           // quanto o fio procura a direção do corte
	FVector Quadril = FVector::ZeroVector;
	FVector Mao = FVector(-30.0, 20.0, 110.0);
	FVector Lamina = FVector(0.0, 1.0, 0.0);
	FVector Outra = FVector(30.0, 10.0, 105.0);
	FVector Plano = FVector(1.0, 0.0, 0.0);      // a normal do plano em que a lâmina corta
};

/** O jeito de cada caminho segurar a espada. Na ordem da tabela em BonecoAnim.cpp. */
enum class EGuarda : uint8 { Aprendiz, Guerreiro, Ferreiro, Guardiao, Mago, Cacador, Sacerdotisa };

UCLASS(Transient, NotBlueprintable)
class CARDINAL_API UBonecoAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Tocar(UAnimSequence* Novo, bool bRepetir, float Ritmo = 1.f, float Mistura = 0.15f);
	bool Terminou() const;
	UAnimSequence* Clipe() const { return Atual; }
	/** Uma reação por cima do que o corpo já faz (só clipes aditivos). */
	void Somar(UAnimSequence* Reacao);
	/** O esqueleto humano do Unreal: raiz presa no lugar e, com a espada na mão, dedos fechados como os deste clipe. */
	void SerHumano(UAnimSequence* MaoFechada);
	/** O golpe de uma habilidade. O comum que chegar logo depois espera a vez: era ele que apagava o gesto de todas. */
	void Golpear(EGolpe Qual);
	/** Quem cai larga o gesto no meio. */
	void Desistir()
	{
		QualGolpe = EGolpe::Nenhum;
		bProprio = false;
	}
	/** Para onde a lâmina aponta, visto da mão direita. */
	void SegurarEspada(const FVector& Lamina, const FVector& Fio)
	{
		LaminaNaMao = Lamina;
		FioNaMao = Fio;
	}
	/** O golpe comum do caminho, que alterna entre os dois que ele mais usa. Falso: o gesto de uma habilidade ainda manda, e ele não saiu. */
	bool GolpeComum();
	void EmGuarda(EGuarda Qual, bool bArmado, float Velocidade);
	/** Quanto falta, em segundos, para a lâmina encostar; zero se não há golpe a caminho. */
	float AteOContato() const;
	/** A lâmina está no trecho que corta: é quando ela deixa rastro. */
	bool Cortando() const;
	void FecharAMao(bool bSim) { bMaoFechada = bSim; }
	/** Está conjurando: o corpo segura o gesto até a hora de soltar. */
	void Conjurando(bool bSim, EPreparo Como)
	{
		bConjura = bSim;
		if (bSim) Preparo = Como;                        // ao soltar, o corpo ainda sai da pose em que estava
	}
	void MudarRitmo(float Ritmo) { RitmoAtual = Ritmo; }

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Atual;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Antes;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Reacao_;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Punho;
	float TempoDaReacao = 0.f;
	FPasso Golpe, GolpeDeOnde;
	EGuarda Guarda = EGuarda::Guerreiro;
	int32 Alterna = 0;
	bool bConjura = false, bProprio = false;
	EPreparo Preparo = EPreparo::Nenhum;
	/** Quantas vezes a mão já bateu na lâmina: quem faz o som olha se mudou. */
	int32 Batidas = 0;
	float PesoDaConjura = 0.f;
	float Folego = -1.f;                            // o relógio da respiração; cada pessoa começa num ponto
	float PesoDaGuarda = 0.f, Firme = 0.f, GuardaPedida = 0.f, FirmePedido = 0.f;
	FVector PeEsquerdo = FVector::ZeroVector, PeDireito = FVector::ZeroVector;
	EGolpe QualGolpe = EGolpe::Nenhum;
	float TempoDoGolpe = 0.f;
	FVector LaminaNaMao = FVector(0.0, 0.0, 1.0);
	FVector FioNaMao = FVector(1.0, 0.0, 0.0);
	bool bHumano = false, bMaoFechada = true;
	float TempoAtual = 0.f, TempoAntes = 0.f, RitmoAtual = 1.f, RitmoAntes = 1.f, Peso = 1.f, DuracaoDaMistura = 0.f;
	bool bRepeteAtual = true, bRepeteAntes = true;

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
};
