#include "Figura.h"
#include "BonecoAnim.h"
#include "Animation/AnimSequence.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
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

bool UFigura::VestirCavaleiro(float AlturaEmMetros)
{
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
	UE_LOG(LogTemp, Display, TEXT("Cardinal: cavaleiro em escala %.3f, espada em escala %.3f"), Escala, Tamanho);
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

void UFigura::Golpe(const FString& Habilidade)
{
	const FName Nome(*Habilidade);
	Acao(Clipes.Contains(Nome) ? Nome : FName("golpe"), Habilidade == TEXT("conversa") ? 1.4f : 0.8f);
}

void UFigura::Ferido()
{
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
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
}
