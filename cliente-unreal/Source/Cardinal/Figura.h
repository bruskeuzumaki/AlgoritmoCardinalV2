// O corpo de alguém do mundo: o cavaleiro (você e os outros jogadores) ou o lobo. Escolhe o clipe certo para o que acontece.
#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "BonecoAnim.h"
#include "Lamina.h"
#include "Figura.generated.h"

class UAnimSequence;

/** O que a pessoa leva na mão direita. Quem não é da espada leva a lâmina na cintura. */
enum class ENaMao : uint8 { Espada, Cajado, Arco, Baculo };

class UBonecoAnim;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UProceduralMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class CARDINAL_API UFigura : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	UFigura();

	bool VestirCavaleiro(float AlturaEmMetros);
	/** A preferência de corpo mudou? Troca na hora, com a mesma arma na mão. */
	void Conferir();
	/** O clarão de um golpe por cima do corpo e da armadura (nulo tira). */
	void Cobrir(UMaterialInterface* Tinta);
	bool VestirMestra(float AlturaEmMetros);
	bool VestirLobo(float AlturaEmMetros);

	/** Quanto o corpo andou, em cm/s: decide entre parado e correndo. */
	void Andando(float Velocidade) { Passo = Velocidade; }
	/** Falso: um gesto de habilidade ainda manda no corpo, e o golpe comum não saiu. */
	bool Golpe(const FString& Habilidade);
	void Ferido();
	/** O caminho da pessoa, que o servidor informa: cada um tem a sua guarda. */
	void Postura(const FString& Caminho);
	/** Fere de longe: o golpe sai da arma e viaja. */
	bool DeLonge() const { return NaMaoDele != ENaMao::Espada; }
	ENaMao OQueLeva() const { return NaMaoDele; }
	/** De onde saem brasas, flechas e notas. */
	FVector PontaDaArma() const;
	/** De 0 a 1, o calor que um mago guarda: a brasa do cajado acende com ele. */
	void Aquecer(float Quanto) { Chama = Quanto; }
	/** Segundos até a lâmina encostar no alvo: é quando o som e as faíscas devem vir. */
	float AteOContato() const;
	void Caido(bool bSim) { bCaido = bSim; }
	/** A habilidade que se prepara; vazia, nenhuma. */
	void Conjurar(const FString& Qual)
	{
		bConjurando = !Qual.IsEmpty();
		Conjura_ = Qual;
	}
	void NoAr(bool bSim) { bNoAr = bSim; }

	/** O que o corpo fez barulho desde a última olhada: pé no chão, peça da armadura, mão na lâmina. Só se alguém pediu. */
	struct FRuido { FName Nome; FVector Onde = FVector::ZeroVector; float Altura = 1.f; bool bPasso = false; };
	TArray<FRuido> Ruidos;
	bool bFazBarulho = false;
	bool Realista() const { return bReal; }

	/** A lâmina na mão, pela vista que o servidor manda. Vazio: a espada comum. */
	void Empunhar(const FString& Vista);
	/** Guardada (na cintura; no boneco, nas costas) ou na mão. */
	void Embainhar(bool bSim);
	bool Embainhada() const { return bEmbainhada; }
	/** Confere se a lâmina está onde o servidor diz (mão ou cintura) e a leva para lá se não estiver. */
	void ConferirAArma();
	/** A Batida: por um instante, a lâmina responde. */
	void Pulsar() { Pulso = 1.f; }
	/** Um ponto qualquer da lâmina que brilha; falso se ela não solta centelhas. */
	bool Centelha(FVector& Onde, FString& Encanto) const;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	bool Vestir(const TCHAR* Malha, const TCHAR* Material, float AlturaEmMetros, float Giro);
	void Guardar(FName Nome, const TCHAR* Caminho);
	UAnimSequence* Clipe(FName Nome) const;
	void Acao(FName Nome, float DuracaoMaxima);
	UBonecoAnim* Anim() const;
	void Gestos();
	void Espada();
	// --- o piloto realista (FiguraReal.cpp) ---
	bool VestirReal();
	void Armadura();
	void Empunhadura();
	void Balancar(float DeltaTime);
	/** Escuta os pés de verdade: o som sai quando um deles para de descer. */
	void Pisar(float DeltaTime);
	struct FPe { float Topo = 0.f, Antes = 0.f, Quando = -1.f; };
	FPe Pes[2];
	float TempoNoAr = 0.f;
	int32 UltimaPisada = 0, BatidasOuvidas = 0;
	void PorNaCintura(USceneComponent* Espada_);
	FTransform NoCorpo(FName Osso) const;
	void Despir();
	// --- o que cada caminho leva (FiguraCaminho.cpp) ---
	void Apetrechar();
	void PorOApetrecho();
	void Arder(float DeltaTime);
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Apetrecho;
	/** Capuz, túnica e saiote: o que se veste no lugar do metal. */
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Panos;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Nucleo;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> LuzDoNucleo;
	ENaMao NaMaoDele = ENaMao::Espada;
	float Chama = 0.f, ChamaVista = 0.f;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PecasDoCorpo;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Capa;
	FVector Assento = FVector::ZeroVector, LugarNaMao = FVector::ZeroVector;
	FTransform CapaParada;
	float BalancoDaCapa = 0.f, AlturaPedida = 1.9f, Oscila = 0.f;
	/** O rastro que a lâmina deixa no ar enquanto corta. */
	void Rastrear();
	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Rastro;
	struct FTraco { FVector Base, Ponta; float Quando; };
	TArray<FTraco> Tracos;
	EGuarda MinhaGuarda = EGuarda::Guerreiro;
	bool bPessoa = false, bReal = false, bQuisReal = false;
	UStaticMeshComponent* Peca(const FString& Modelo, const FVector& Onde, float Comprimento);
	UMaterialInstanceDynamic* Tinta(UStaticMeshComponent* C, int32 Parte, const TCHAR* Material);

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clipes;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> NaMao;
	/** A lâmina forjada: o eixo na mão, as peças e as tintas que mudam com o pulso. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Eixo;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pecas;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> TintaDaLamina;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> TintasDasPalavras;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Halo;
	FLamina Lamina;
	FString VistaAtual = TEXT("?");                             // nenhuma ainda: até a espada comum precisa ser montada
	FName Encaixe;
	FQuat GiroDaLamina = FQuat::Identity;
	void PorNasCostas(USceneComponent* Espada_, double ParaCima);
	bool bEmbainhada = false;
	bool bDesistiuDeConferir = false;
	bool bPackParaCima = true;
	float TamanhoDaLamina = 1.f, CaboAbaixo = -28.f, Pulso = 0.f;
	FString Conjura_;
	float Passo = 0.f, AcaoAte = 0.f, Escala = 1.f, AlturaDoCorpo = 1.f, PassoDoClipe = 450.f;
	bool bCaido = false, bConjurando = false, bNoAr = false;
};
