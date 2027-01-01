#include "Figura.h"
#include "BonecoAnim.h"
#include "Cinzal.h"
#include "ProceduralMeshComponent.h"
#include "Opcoes.h"
#include "Animation/AnimSequence.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/Paths.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	const TCHAR* Cav = TEXT("/Game/Cena/Bonecos/Cavaleiro/Anims/");

	template <class T>
	T* Carregar(const FString& Caminho)
	{
		// "/Game/Pasta/Nome" -> "/Game/Pasta/Nome.Nome"
		const FString Nome = FPaths::GetCleanFilename(Caminho);
		T* Achado = LoadObject<T>(nullptr, *(Caminho + TEXT(".") + Nome), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Achado) UE_LOG(LogTemp, Warning, TEXT("Cardinal: não achei %s. Rode o menu Cardinal > Montar mundo."), *Caminho);
		return Achado;
	}
}

UFigura::UFigura()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetGenerateOverlapEvents(false);
}

bool UFigura::Vestir(const TCHAR* Malha, const TCHAR* Material, float AlturaEmMetros, float Giro)
{
	USkeletalMesh* M = Carregar<USkeletalMesh>(Malha);
	if (!M) return false;
	SetSkeletalMeshAsset(M);
	SetAnimInstanceClass(UBonecoAnim::StaticClass());
	if (UMaterialInterface* Pele = Carregar<UMaterialInterface>(Material))
		for (int32 i = 0; i < GetNumMaterials(); ++i) SetMaterial(i, Pele);
	const FBoxSphereBounds B = M->GetBounds();
	AlturaDoCorpo = AlturaEmMetros;
	Escala = AlturaEmMetros * 100.f / FMath::Max(1.f, static_cast<float>(B.BoxExtent.Z) * 2.f);
	SetRelativeScale3D(FVector(Escala));
	SetRelativeRotation(FRotator(0.f, Giro, 0.f));
	FVector P = GetRelativeLocation();
	P.Z -= (B.Origin.Z - B.BoxExtent.Z) * Escala;        // pés no chão
	SetRelativeLocation(P);
	return true;
}

void UFigura::Conferir()
{
	if (!bPessoa || bQuisReal == FOpcoes::Minhas().bRealista) return;
	const FString Arma = VistaAtual;
	const bool bGuardada = bEmbainhada;
	Despir();
	VestirCavaleiro(AlturaPedida);
	Apetrechar();
	VistaAtual = TEXT("?");                                     // obriga a montar a lâmina de novo no corpo novo
	Empunhar(Arma);
	Embainhar(bGuardada);
}

void UFigura::Despir()
{
	for (UStaticMeshComponent* C : Pecas) if (C) C->DestroyComponent();
	for (UStaticMeshComponent* C : PecasDoCorpo) if (C) C->DestroyComponent();
	if (Rastro) Rastro->DestroyComponent();
	Rastro = nullptr;
	Tracos.Empty();
	if (NaMao) NaMao->DestroyComponent();
	if (Halo) Halo->DestroyComponent();
	if (Eixo) Eixo->DestroyComponent();
	Pecas.Empty();
	PecasDoCorpo.Empty();
	TintasDasPalavras.Empty();
	TintaDaLamina = nullptr;
	NaMao = nullptr;
	Halo = nullptr;
	Eixo = nullptr;
	Capa = nullptr;
	Panos.Empty();
	if (Apetrecho) Apetrecho->DestroyComponent();
	if (LuzDoNucleo) LuzDoNucleo->DestroyComponent();
	Apetrecho = nullptr;
	LuzDoNucleo = nullptr;
	Nucleo = nullptr;
	Clipes.Empty();
	Encaixe = NAME_None;
	LugarNaMao = FVector::ZeroVector;
	bEmbainhada = false;
	bDesistiuDeConferir = false;
	bReal = false;
	AcaoAte = 0.f;
	// o corpo novo começa a contar do zero
	Ruidos.Reset();
	Pes[0] = FPe();
	Pes[1] = FPe();
	TempoNoAr = 0.f;
	BatidasOuvidas = 0;
	SetAnimInstanceClass(nullptr);                              // o clipe antigo é de outro esqueleto: não pode sobrar nenhum
	EmptyOverrideMaterials();
	SetRelativeLocation(Assento);
}

bool UFigura::VestirCavaleiro(float AlturaEmMetros)
{
	if (!bPessoa) Assento = GetRelativeLocation();
	bPessoa = true;
	AlturaPedida = AlturaEmMetros;
	bQuisReal = FOpcoes::Minhas().bRealista;
	if (bQuisReal && VestirReal()) return true;                 // sem os arquivos da Epic, fica o boneco
	if (!Vestir(TEXT("/Game/Cena/Bonecos/Cavaleiro/Knight"), TEXT("/Game/Cena/Materiais/M_cavaleiro"), AlturaEmMetros, -90.f)) return false;
	Gestos();
	Espada();
	return true;
}

bool UFigura::VestirMestra(float AlturaEmMetros)
{
	// sem o modelo dela, o cavaleiro atende no balcão
	if (!Vestir(TEXT("/Game/Cena/Bonecos/Mestra/Mage"), TEXT("/Game/Cena/Materiais/M_mestra"), AlturaEmMetros, -90.f)) return VestirCavaleiro(AlturaEmMetros);
	Gestos();
	return true;
}

void UFigura::Gestos()
{
	PassoDoClipe = 560.f;
	Guardar("parado", TEXT("Rig_Medium_General_Idle_A"));
	Guardar("correndo", TEXT("Rig_Medium_MovementBasic_Running_A"));
	Guardar("andando", TEXT("Rig_Medium_MovementBasic_Walking_A"));
	Guardar("no_ar", TEXT("Rig_Medium_MovementBasic_Jump_Idle"));
	Guardar("ferido", TEXT("Rig_Medium_General_Hit_A"));
	Guardar("caido", TEXT("Rig_Medium_General_Death_A"));
	Guardar("conjurando", TEXT("Rig_Medium_CombatRanged_Ranged_Magic_Spellcasting"));
	Guardar("golpe", TEXT("Rig_Medium_CombatMelee_Melee_1H_Attack_Slice_Diagonal"));
	Guardar("golpe_firme", TEXT("Rig_Medium_CombatMelee_Melee_1H_Attack_Chop"));
	Guardar("investida", TEXT("Rig_Medium_CombatMelee_Melee_1H_Attack_Stab"));
	Guardar("lamina_ressoante", TEXT("Rig_Medium_CombatMelee_Melee_1H_Attack_Slice_Horizontal"));
	Guardar("brasa_na_lamina", TEXT("Rig_Medium_CombatMelee_Melee_1H_Attack_Jump_Chop"));
	Guardar("martelo_de_batalha", TEXT("Rig_Medium_CombatMelee_Melee_2H_Attack_Chop"));
	Guardar("olhar_do_armeiro", TEXT("Rig_Medium_CombatMelee_Melee_2H_Attack_Stab"));
	Guardar("couraca_de_ferro", TEXT("Rig_Medium_CombatMelee_Melee_Block_Hit"));
	Guardar("conversa", TEXT("Rig_Medium_General_Interact"));
}

bool UFigura::VestirLobo(float AlturaEmMetros)
{
	if (!Vestir(TEXT("/Game/Cena/Bonecos/Lobo/Wolf"), TEXT("/Game/Cena/Materiais/M_pelo_cinza"), AlturaEmMetros, 0.f)) return false;
	PassoDoClipe = 150.f;
	Clipes.Add(FName("parado"), Carregar<UAnimSequence>(TEXT("/Game/Cena/Bonecos/Lobo/Wolf_Anim_WolfArmature_Idle")));
	Clipes.Add(FName("correndo"), Carregar<UAnimSequence>(TEXT("/Game/Cena/Bonecos/Lobo/Wolf_Anim_WolfArmature_Walking")));
	return true;
}

void UFigura::Guardar(FName Nome, const TCHAR* Arquivo)
{
	if (UAnimSequence* S = Carregar<UAnimSequence>(FString(Cav) + Arquivo)) Clipes.Add(Nome, S);
}

void UFigura::Espada()
{
	UStaticMesh* M = Carregar<UStaticMesh>(TEXT("/Game/Cena/Bonecos/Espada/sword_1handed"));
	FName Mao = NAME_None;
	for (const FName Tentativa : {FName("handslot.r"), FName("handslot_r")})
		if (DoesSocketExist(Tentativa)) Mao = Tentativa;
	if (!M || Mao.IsNone() || !GetOwner()) return;
	NaMao = NewObject<UStaticMeshComponent>(GetOwner());
	NaMao->SetStaticMesh(M);
	if (UMaterialInterface* Pele = GetMaterial(0)) NaMao->SetMaterial(0, Pele);
	NaMao->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	NaMao->SetupAttachment(this, Mao);
	NaMao->RegisterComponent();
	// A escala do corpo não serve para a espada: cada FBX chega na sua unidade. Vale a proporção entre os dois
	// modelos do KayKit: espada de 1,775 para um cavaleiro de 2,543 de altura.
	const float Comprimento = AlturaDoCorpo * 100.f * 1.775f / 2.543f;
	const float Tamanho = Comprimento / FMath::Max(0.001f, static_cast<float>(M->GetBounds().BoxExtent.Z) * 2.f);
	NaMao->SetAbsolute(false, false, true);
	NaMao->SetRelativeRotation(FRotator(0.f, 0.f, -90.f));
	NaMao->SetWorldScale3D(FVector(Tamanho));

	// As lâminas forjadas seguem o mesmo encaixe. A espada do pacote diz para que lado aponta, onde fica a face e onde acaba o cabo.
	const FBoxSphereBounds B = M->GetBounds();
	const bool bParaCima = B.Origin.Z >= 0.0;
	bPackParaCima = bParaCima;
	Encaixe = Mao;
	TamanhoDaLamina = 1.12f * AlturaDoCorpo / 1.9f;
	GiroDaLamina = FRotator(0.f, 0.f, -90.f).Quaternion() * FQuat(FVector(1.0, 0.0, 0.0), bParaCima ? 0.0 : UE_DOUBLE_PI) * FQuat(FVector(0.0, 0.0, 1.0), B.BoxExtent.X >= B.BoxExtent.Y ? 0.0 : UE_DOUBLE_PI / 2.0);
	const double Fim = bParaCima ? B.Origin.Z - B.BoxExtent.Z : -(B.Origin.Z + B.BoxExtent.Z);
	CaboAbaixo = FMath::Clamp(static_cast<float>(Fim) * Tamanho / TamanhoDaLamina, -28.f, -9.f);
	UE_LOG(LogTemp, Display, TEXT("Cardinal: cavaleiro em escala %.3f, espada em escala %.3f"), Escala, Tamanho);
}

UStaticMeshComponent* UFigura::Peca(const FString& Modelo, const FVector& Onde, float Comprimento)
{
	UStaticMesh* M = Carregar<UStaticMesh>(TEXT("/Game/Cena/Modelos/") + Modelo);
	if (!M) return nullptr;
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
	C->SetStaticMesh(M);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetupAttachment(Eixo);
	C->SetRelativeLocation(Onde);
	C->SetRelativeScale3D(FVector(1.0, 1.0, Comprimento));
	C->RegisterComponent();
	Pecas.Add(C);
	return C;
}

UMaterialInstanceDynamic* UFigura::Tinta(UStaticMeshComponent* C, int32 Parte, const TCHAR* Material)
{
	UMaterialInterface* Base = C ? Carregar<UMaterialInterface>(FString(TEXT("/Game/Cena/Materiais/")) + Material) : nullptr;
	if (!Base) return nullptr;
	UMaterialInstanceDynamic* T = UMaterialInstanceDynamic::Create(Base, this);
	C->SetMaterial(Parte, T);
	return T;
}

void UFigura::Empunhar(const FString& Vista)
{
	if (Vista == VistaAtual || Encaixe.IsNone() || !GetOwner()) return;
	VistaAtual = Vista;
	const FString Mostra = Vista.IsEmpty() && bReal && !NaMao && !DeLonge() ? FString(TEXT("espada_curta|ferro_refinado|55|normal|10||")) : Vista;       // a espada comum, na medida de gente
	for (UStaticMeshComponent* C : Pecas) if (C) C->DestroyComponent();
	Pecas.Empty();
	TintasDasPalavras.Empty();
	TintaDaLamina = nullptr;
	if (Halo) Halo->SetVisibility(false);
	const bool bForjada = FLamina::Ler(Mostra, Lamina);
	if (NaMao) NaMao->SetVisibility(!bForjada && !DeLonge());
	if (!bForjada) return;
	if (!Eixo)
	{
		Eixo = NewObject<USceneComponent>(GetOwner());
		Eixo->SetupAttachment(this, Encaixe);
		Eixo->RegisterComponent();
		Eixo->SetAbsolute(false, false, true);
		Eixo->SetRelativeLocationAndRotation(LugarNaMao, GiroDaLamina);
		Eixo->SetWorldScale3D(FVector(TamanhoDaLamina));
	}
	const TCHAR* Guardas[] = {TEXT("guarda_reta"), TEXT("guarda_lua"), TEXT("guarda_asas"), TEXT("guarda_disco")};
	const TCHAR* Punhos[] = {TEXT("punho_bola"), TEXT("punho_gota"), TEXT("punho_argola")};
	const bool bFaca = Lamina.Receita == TEXT("faca");
	const float Comprimento = bFaca ? 0.52f : 1.f;
	const FVector Guarda(0.0, 0.0, CaboAbaixo + 29.0);          // o fim do cabo fica onde o da espada do pacote ficava
	UStaticMeshComponent* Fio = Peca(TEXT("lamina_") + FLamina::NomeDaForma(Lamina.Forma), Guarda, Comprimento);
	if (!Fio)
	{
		if (NaMao) NaMao->SetVisibility(!DeLonge());            // modelos ainda não importados: melhor a espada comum que mão vazia
		return;
	}
	TintaDaLamina = Tinta(Fio, 0, TEXT("M_lamina"));
	if (TintaDaLamina)
	{
		TintaDaLamina->SetVectorParameterValue("Cor", Lamina.Aco);
		TintaDaLamina->SetVectorParameterValue("Veio", Lamina.Veio);
		TintaDaLamina->SetVectorParameterValue("Brilho", Lamina.Brilho);
		TintaDaLamina->SetScalarParameterValue("Desenho", Lamina.Desenho);
		TintaDaLamina->SetScalarParameterValue("Aspereza", Lamina.Aspereza);
		TintaDaLamina->SetScalarParameterValue("Forca", Lamina.Forca);
	}
	if (UStaticMeshComponent* G = Peca(Guardas[Lamina.Guarda], Guarda, 1.f))
	{
		if (bFaca) G->SetRelativeScale3D(FVector(0.55, 0.8, 0.8));
		if (UMaterialInstanceDynamic* T = Tinta(G, 0, TEXT("M_guarnicao"))) T->SetVectorParameterValue("Cor", Lamina.Metal);
	}
	if (UMaterialInstanceDynamic* T = Tinta(Peca(Punhos[Lamina.Punho], Guarda, 1.f), 1, TEXT("M_guarnicao"))) T->SetVectorParameterValue("Cor", Lamina.Metal);
	if (Lamina.Complemento == TEXT("couro_da_loba"))
	{
		// a tira enrolada no meio do cabo, com o nó para fora
		const FLinearColor Couro(0.23f, 0.12f, 0.055f);
		Pecas.Add(ACinzal::Peca(GetOwner(), Eixo, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), Couro, Guarda + FVector(0.0, 0.0, -11.0), FRotator::ZeroRotator, FVector(7.0, 7.0, 6.0)));
		Pecas.Add(ACinzal::Peca(GetOwner(), Eixo, TEXT("/Engine/BasicShapes/Sphere.Sphere"), Couro, Guarda + FVector(3.6, 0.0, -11.0), FRotator::ZeroRotator, FVector(4.0, 4.0, 4.0)));
	}
	else if (Lamina.Complemento == TEXT("lasca_da_lamina"))
	{
		// a lasca amarrada ao cabo, de ponta para baixo
		Pecas.Add(ACinzal::Peca(GetOwner(), Eixo, TEXT("/Engine/BasicShapes/Cube.Cube"), FLinearColor(0.50f, 0.54f, 0.60f), Guarda + FVector(4.0, 0.0, -13.0), FRotator(8.0, 0.0, 0.0), FVector(1.4, 4.0, 13.0)));
		Pecas.Add(ACinzal::Peca(GetOwner(), Eixo, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), FLinearColor(0.23f, 0.12f, 0.055f), Guarda + FVector(0.0, 0.0, -10.0), FRotator::ZeroRotator, FVector(7.0, 7.0, 3.0)));
	}
	else if (Lamina.Complemento == TEXT("pedra_da_conta"))
	{
		Pecas.Add(ACinzal::Peca(GetOwner(), Eixo, TEXT("/Engine/BasicShapes/Sphere.Sphere"), FLinearColor(0.20f, 0.19f, 0.18f), Guarda + FVector(4.6, 0.0, -11.0), FRotator::ZeroRotator, FVector(6.5, 6.5, 6.5)));
		Pecas.Add(ACinzal::Peca(GetOwner(), Eixo, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), FLinearColor(0.23f, 0.12f, 0.055f), Guarda + FVector(0.0, 0.0, -11.0), FRotator::ZeroRotator, FVector(7.0, 7.0, 3.0)));
	}
	float Altura = 12.f;
	for (const FString& Palavra : Lamina.Palavras)
	{
		if (UMaterialInstanceDynamic* T = Tinta(Peca(TEXT("runa_") + Palavra.ToLower(), Guarda + FVector(0.0, 0.0, Altura * Comprimento), Comprimento), 0, TEXT("M_runa")))
		{
			T->SetVectorParameterValue("Brilho", Lamina.Raridade > 0 ? Lamina.Brilho : FLinearColor(0.45f, 0.75f, 1.f));
			T->SetScalarParameterValue("Forca", 3.f);
			TintasDasPalavras.Add(T);
		}
		Altura += 10.f;
	}
	if (Lamina.Raridade >= 2)
	{
		if (!Halo)
		{
			Halo = NewObject<UPointLightComponent>(GetOwner());
			Halo->SetupAttachment(Eixo);
			Halo->RegisterComponent();
			Halo->SetCastShadows(false);
			Halo->SetAttenuationRadius(260.f);
		}
		Halo->SetRelativeLocation(Guarda + FVector(0.0, 0.0, 45.0 * Comprimento));
		Halo->SetLightColor(Lamina.Brilho);
		Halo->SetIntensity(34.f * static_cast<float>(Lamina.Raridade));
		Halo->SetVisibility(true);
	}
	if (Nucleo && Lamina.Raridade >= 2)
	{
		// o cajado bebe da lâmina que a pessoa forjou: o fogo dele pega a cor dela
		const FLinearColor Dele = NaMaoDele == ENaMao::Cajado ? FLinearColor(1.f, 0.34f, 0.05f) : FLinearColor(1.f, 0.80f, 0.42f);
		Nucleo->SetVectorParameterValue(FName("Brilho"), FLinearColor(0.5f * (Dele.R + Lamina.Brilho.R), 0.5f * (Dele.G + Lamina.Brilho.G), 0.5f * (Dele.B + Lamina.Brilho.B)));
	}
	if (bEmbainhada || DeLonge()) PorNasCostas(Eixo, 1.0);      // quem leva cajado, arco ou báculo tem a lâmina na cintura
	Pulso = 0.6f;                                               // ao ser empunhada, ela se mostra
}

void UFigura::PorNasCostas(USceneComponent* Espada_, double ParaCima)
{
	if (bReal)
	{
		PorNaCintura(Espada_);
		return;
	}
	// Não dependo de como os ossos do pacote estão virados: calculo o lugar no mundo, pelas costas de quem veste, e prendo ali.
	const FName Peito_ = DoesSocketExist(FName("chest")) ? FName("chest") : DoesSocketExist(FName("spine")) ? FName("spine") : NAME_None;
	if (!Espada_ || !GetOwner() || Peito_.IsNone()) return;
	const FVector Frente = GetOwner()->GetActorForwardVector(), Lado = GetOwner()->GetActorRightVector(), Alto(0.0, 0.0, 1.0);
	const double H = AlturaDoCorpo * 100.0;
	const FVector Punho = GetSocketLocation(Peito_) - Frente * H * 0.17 + Lado * H * 0.16 + Alto * H * 0.17;
	const FVector Ponta = (-Alto * 0.82 - Lado * 0.57).GetSafeNormal();
	const FQuat Giro = FRotationMatrix::MakeFromZX(Ponta * ParaCima, Frente ^ Ponta).ToQuat();
	Espada_->AttachToComponent(this, FAttachmentTransformRules::KeepWorldTransform, Peito_);
	Espada_->SetWorldLocationAndRotation(Punho, Giro);
}

void UFigura::Embainhar(bool bSim)
{
	if (bSim == bEmbainhada || Encaixe.IsNone()) return;
	bEmbainhada = bSim;
	if (UBonecoAnim* A = Anim()) A->FecharAMao(!bSim);
	if (DeLonge())
	{
		PorOApetrecho();
		return;
	}
	if (bSim)
	{
		PorNasCostas(NaMao, bPackParaCima ? 1.0 : -1.0);
		PorNasCostas(Eixo, 1.0);
		return;
	}
	const auto NaMaoDeNovo = [this](USceneComponent* C, const FQuat& Giro)
	{
		if (!C) return;
		C->AttachToComponent(this, FAttachmentTransformRules::KeepWorldTransform, Encaixe);
		C->SetRelativeLocationAndRotation(FVector::ZeroVector, Giro);
	};
	NaMaoDeNovo(NaMao, FRotator(0.f, 0.f, -90.f).Quaternion());
	NaMaoDeNovo(Eixo, GiroDaLamina);
	if (Eixo) Eixo->SetRelativeLocation(LugarNaMao);
}

void UFigura::ConferirAArma()
{
	if (Encaixe.IsNone()) return;
	if (DeLonge())
	{
		// cajado e arco: na mão com a arma sacada, e guardados com ela guardada
		if (Apetrecho && (Apetrecho->GetAttachSocketName() == Encaixe) == bEmbainhada) PorOApetrecho();
		return;
	}
	if (bDesistiuDeConferir) return;
	for (USceneComponent* C : {static_cast<USceneComponent*>(NaMao.Get()), Eixo.Get()})
	{
		if (!C) continue;
		const bool bNaMao = C->GetAttachSocketName() == Encaixe;
		if (bNaMao == !bEmbainhada) continue;
		// a lâmina ficou onde não devia (a cintura com a espada sacada, ou a mão com ela guardada): refaz o gesto
		bEmbainhada = !bEmbainhada;
		Embainhar(!bEmbainhada);
		bDesistiuDeConferir = (C->GetAttachSocketName() == Encaixe) != !bEmbainhada;   // o corpo não tem onde pôr a lâmina: não insiste a cada quadro
		return;
	}
}

bool UFigura::Centelha(FVector& Onde, FString& Encanto) const
{
	if (!Eixo || Pecas.Num() == 0 || Lamina.Encanto.IsEmpty() || bCaido) return false;
	const double Longe = CaboAbaixo + 29.0 + FMath::FRandRange(12.f, 76.f) * (Lamina.Receita == TEXT("faca") ? 0.52f : 1.f);
	Onde = Eixo->GetComponentLocation() + Eixo->GetUpVector() * Longe * TamanhoDaLamina;
	Encanto = Lamina.Encanto;
	return FMath::FRand() < 0.3f + 0.17f * static_cast<float>(Lamina.Raridade);
}

UBonecoAnim* UFigura::Anim() const
{
	return Cast<UBonecoAnim>(GetAnimInstance());
}

UAnimSequence* UFigura::Clipe(FName Nome) const
{
	const TObjectPtr<UAnimSequence>* Achado = Clipes.Find(Nome);
	return Achado ? Achado->Get() : nullptr;
}

void UFigura::Acao(FName Nome, float DuracaoMaxima)
{
	UAnimSequence* S = Clipe(Nome);
	UBonecoAnim* A = Anim();
	if (!S || !A || bCaido) return;
	const float Ritmo = FMath::Max(1.f, S->GetPlayLength() / DuracaoMaxima);
	A->Tocar(S, false, Ritmo, 0.08f);
	AcaoAte = GetWorld()->GetTimeSeconds() + S->GetPlayLength() / Ritmo - 0.05f;
}

namespace
{
	/** O gesto que é só desta habilidade; Nenhum para as que não têm um. */
	EGolpe GestoDe(const FString& Habilidade)
	{
		static const TMap<FString, EGolpe> Gestos = {
			{TEXT("golpe_firme"), EGolpe::Firme}, {TEXT("investida"), EGolpe::Arremeter}, {TEXT("lamina_ressoante"), EGolpe::Ressoar}, {TEXT("brasa_na_lamina"), EGolpe::Acender},
			{TEXT("martelo_de_batalha"), EGolpe::Martelar}, {TEXT("couraca_de_ferro"), EGolpe::Aparar}, {TEXT("guarda"), EGolpe::Aparar}, {TEXT("folego"), EGolpe::Respirar},
			{TEXT("reparo_de_campo"), EGolpe::Consertar}, {TEXT("chuva_de_forja"), EGolpe::Erguer}, {TEXT("ultima_fornalha"), EGolpe::Erguer}, {TEXT("colher_o_calor"), EGolpe::Colher},
			{TEXT("olho_de_ferreiro"), EGolpe::Estocada}, {TEXT("olhar_do_armeiro"), EGolpe::Arremeter}, {TEXT("forja_de_campo"), EGolpe::Martelar}, {TEXT("golpe_de_forja"), EGolpe::Martelar},
			{TEXT("tempera_em_batalha"), EGolpe::Acender}, {TEXT("juramento_de_aco"), EGolpe::Firme}, {TEXT("heranca_da_forja_primordial"), EGolpe::Ressoar}, {TEXT("lamina_eterna"), EGolpe::Ressoar},
			{TEXT("dardo_de_brasa"), EGolpe::Brasa}, {TEXT("flecha_certeira"), EGolpe::Mirar}, {TEXT("nota_aguda"), EGolpe::Nota},
			{TEXT("laco"), EGolpe::Lacar}, {TEXT("canto_morno"), EGolpe::Acalmar}, {TEXT("repique"), EGolpe::Repicar}, {TEXT("coro"), EGolpe::Coralizar}, {TEXT("chamar_de_volta"), EGolpe::Chamar},
			// a árvore do Normal (A1.6b): gestos que já existem, escolhidos pelo jeito do corpo; pose própria de cada uma fica para depois
			{TEXT("golpe_de_abertura"), EGolpe::Martelar}, {TEXT("corte_baixo"), EGolpe::Arremeter}, {TEXT("firmar_o_pe"), EGolpe::Firme}, {TEXT("golpe_no_pesado"), EGolpe::Arremeter},
			{TEXT("brecha"), EGolpe::Martelar}, {TEXT("desafio"), EGolpe::Erguer}, {TEXT("por_se_na_frente"), EGolpe::Aparar}, {TEXT("muralha"), EGolpe::Aparar},
			{TEXT("pancada_no_escudo"), EGolpe::Arremeter}, {TEXT("ficar"), EGolpe::Firme}, {TEXT("brasa_lenta"), EGolpe::Brasa}, {TEXT("esfriar"), EGolpe::Acalmar},
			{TEXT("muro_de_calor"), EGolpe::Erguer}, {TEXT("calor_emprestado"), EGolpe::Colher}, {TEXT("armadilha"), EGolpe::Lacar}, {TEXT("flecha_que_atravessa"), EGolpe::Mirar},
			{TEXT("ler_o_rastro"), EGolpe::Respirar}, {TEXT("nota_grave"), EGolpe::Nota}, {TEXT("sino_de_alerta"), EGolpe::Repicar}, {TEXT("silencio_antes_da_cura"), EGolpe::Acalmar}};
		const EGolpe* G = Gestos.Find(Habilidade);
		return G ? *G : EGolpe::Nenhum;
	}

	EPreparo PreparoDe(const FString& Habilidade)
	{
		static const TMap<FString, EPreparo> Poses = {
			{TEXT("lamina_ressoante"), EPreparo::Ressoar}, {TEXT("juramento_de_aco"), EPreparo::Ressoar}, {TEXT("lamina_eterna"), EPreparo::Ressoar}, {TEXT("tempera_em_batalha"), EPreparo::Ressoar},
			{TEXT("martelo_de_batalha"), EPreparo::Martelar}, {TEXT("golpe_de_forja"), EPreparo::Martelar}, {TEXT("heranca_da_forja_primordial"), EPreparo::Martelar},
			{TEXT("reparo_de_campo"), EPreparo::Consertar}, {TEXT("forja_de_campo"), EPreparo::Consertar}, {TEXT("reanimar"), EPreparo::Socorrer}};
		const EPreparo* P = Poses.Find(Habilidade);
		return P ? *P : EPreparo::Nenhum;
	}
}

bool UFigura::Golpe(const FString& Habilidade)
{
	const FName Nome(*Habilidade);
	if (bReal)
	{
		UBonecoAnim* A = Anim();
		if (!A || bCaido) return false;
		if (Nome == FName("passo_de_cinza") || Nome == FName("salto_para_tras") || Nome == FName("marcar_a_presa")) return false;
		if (const EGolpe Gesto = GestoDe(Habilidade); Gesto != EGolpe::Nenhum) A->Golpear(Gesto);
		else return A->GolpeComum();                            // dois iguais seguidos parecem máquina: cada caminho alterna os seus
		return true;
	}
	if (Nome == FName("folego") || Nome == FName("reparo_de_campo")) return false;      // o boneco de antes não tem esses gestos
	if (Nome == FName("guarda"))
	{
		Acao(FName("couraca_de_ferro"), 0.8f);
		return true;
	}
	Acao(Clipes.Contains(Nome) ? Nome : FName("golpe"), Habilidade == TEXT("conversa") ? 1.4f : 0.8f);
	return true;
}

void UFigura::Ferido()
{
	if (bReal)
	{
		if (UBonecoAnim* A = Anim()) A->Somar(Clipe("ferido"));
		return;
	}
	// apanhar não corta o próprio golpe no meio
	if (GetWorld()->GetTimeSeconds() >= AcaoAte && Passo < 50.f) Acao("ferido", 0.5f);
}

void UFigura::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	if (UBonecoAnim* A = Anim())
	{
		if (bCaido)
		{
			if (A->Clipe() != Clipe("caido")) A->Tocar(Clipe("caido"), false, 1.f, 0.1f);
			AcaoAte = 0.f;
		}
		else if (GetWorld()->GetTimeSeconds() >= AcaoAte)
		{
			if (bNoAr && Clipe("no_ar")) A->Tocar(Clipe("no_ar"), true, 1.f, 0.12f);
			else if (bConjurando && Clipe("conjurando")) A->Tocar(Clipe("conjurando"), true, 1.f, 0.15f);
			else if (Passo > 30.f) A->Tocar(Clipe("correndo"), true, FMath::Clamp(Passo / PassoDoClipe, 0.6f, 4.f), 0.15f);
			else A->Tocar(Clipe("parado"), true, 1.f, 0.2f);
		}
	}
	if (bReal)
	{
		if (UBonecoAnim* A = Anim())
		{
			const EPreparo Preparo = PreparoDe(Conjura_);
			const bool bSocorre = Preparo == EPreparo::Socorrer;
			A->Conjurando(bConjurando, Preparo);
			if (bCaido) A->Desistir();
			// quem se prepara segura a pose da habilidade; e para levantar alguém não é preciso ter a espada na mão
			A->EmGuarda(MinhaGuarda, (!bEmbainhada || bSocorre) && !bCaido && !bNoAr && (!bConjurando || DeLonge() || Preparo != EPreparo::Nenhum), Passo);
		}
		Balancar(DeltaTime);
		Rastrear();
		if (bFazBarulho) Pisar(DeltaTime);
	}
	if (DeLonge()) Arder(DeltaTime);
	if (Pulso > 0.f)
	{
		Pulso = FMath::Max(0.f, Pulso - DeltaTime * 0.8f);
		const float Onda = Pulso * Pulso;
		// só responde quem tem palavra ou raridade: uma lâmina comum continua comum
		if (TintaDaLamina && (Lamina.Raridade > 0 || Lamina.Palavras.Num() > 0)) TintaDaLamina->SetScalarParameterValue("Forca", Lamina.Forca + 2.5f * Onda);
		for (UMaterialInstanceDynamic* T : TintasDasPalavras) if (T) T->SetScalarParameterValue("Forca", 3.f + 22.f * Onda);
	}
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
}
