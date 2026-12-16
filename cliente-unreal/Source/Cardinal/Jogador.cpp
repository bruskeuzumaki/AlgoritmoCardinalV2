#include "Jogador.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Mundo.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"

AJogador::AJogador()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(34.f, 95.f);
	bUseControllerRotationYaw = false;

	UCharacterMovementComponent* M = GetCharacterMovement();
	M->bOrientRotationToMovement = true;
	M->RotationRate = FRotator(0.f, 720.f, 0.f);
	M->MaxWalkSpeed = 700.f;                              // VELOCIDADE_DE_CORRIDA do servidor: 7 m/s
	M->MaxAcceleration = 5000.f;
	M->BrakingDecelerationWalking = 5000.f;
	M->JumpZVelocity = 520.f;
	M->AirControl = 1.f;
	M->SetWalkableFloorAngle(55.f);

	Figura = CreateDefaultSubobject<UFigura>(TEXT("Figura"));
	Figura->SetupAttachment(GetCapsuleComponent());

	Braco = CreateDefaultSubobject<USpringArmComponent>(TEXT("Braco"));
	Braco->SetupAttachment(GetCapsuleComponent());
	Braco->SetRelativeLocation(FVector(0.f, 0.f, 65.f));
	Braco->SetUsingAbsoluteRotation(true);
	Braco->TargetArmLength = 620.f;
	Braco->bEnableCameraLag = true;
	Braco->CameraLagSpeed = 14.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Braco, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(70.f);
}

void AJogador::BeginPlay()
{
	Super::BeginPlay();
	Figura->SetRelativeLocation(FVector(0.f, 0.f, -95.f));
	Figura->VestirCavaleiro(1.9f);
	Braco->SetWorldRotation(Vista);
}

FVector AJogador::NoChaoEmPe(const FVector& Onde) const
{
	return Mundo::NoChao(GetWorld(), Onde) + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 3.f);
}

void AJogador::Corrigir(const FVector& Onde)
{
	const double D = FVector::Dist2D(Onde, GetActorLocation());
	GetCharacterMovement()->StopMovementImmediately();
	if (D > 2600.0)
	{
		SetActorLocation(NoChaoEmPe(Onde), false, nullptr, ETeleportType::TeleportPhysics);
		return;
	}
	DeslizeDe = GetActorLocation();
	DeslizeAte = NoChaoEmPe(Onde);
	DeslizeHa = 0.f;
	DuracaoDoDeslize = FMath::Clamp(static_cast<float>(D) / 4500.f, 0.1f, 0.5f);
}

void AJogador::Olhar(const FVector& Ponto)
{
	FVector D = Ponto - GetActorLocation();
	D.Z = 0.0;
	if (!D.IsNearlyZero()) SetActorRotation(D.Rotation());
}

void AJogador::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* C = Cast<APlayerController>(GetController());
	if (!C) return;

	if (C->IsInputKeyDown(EKeys::RightMouseButton))
	{
		float X = 0.f, Y = 0.f;
		C->GetInputMouseDelta(X, Y);
		Vista.Yaw += X * 2.5f;
		Vista.Pitch = FMath::Clamp(Vista.Pitch + Y * 2.5, -75.0, 8.0);
	}
	if (C->IsInputKeyDown(EKeys::Left)) Vista.Yaw -= 110.f * DeltaSeconds;
	if (C->IsInputKeyDown(EKeys::Right)) Vista.Yaw += 110.f * DeltaSeconds;
	if (C->WasInputKeyJustPressed(EKeys::MouseScrollUp)) Distancia -= 90.f;
	if (C->WasInputKeyJustPressed(EKeys::MouseScrollDown)) Distancia += 90.f;
	Distancia = FMath::Clamp(Distancia, 250.f, 1600.f);
	Braco->SetWorldRotation(Vista);
	Braco->TargetArmLength = FMath::FInterpTo(Braco->TargetArmLength, Distancia, DeltaSeconds, 10.f);

	Tremor *= FMath::Exp(-11.f * DeltaSeconds);
	if (Tremor < 0.05f) Tremor = 0.f;
	Camera->SetRelativeLocation(FVector(0.f, FMath::FRandRange(-Tremor, Tremor), FMath::FRandRange(-Tremor, Tremor)));

	if (Deslizando())
	{
		DeslizeHa += DeltaSeconds;
		SetActorLocation(FMath::Lerp(DeslizeDe, DeslizeAte, FMath::Clamp(DeslizeHa / DuracaoDoDeslize, 0.f, 1.f)), false, nullptr, ETeleportType::TeleportPhysics);
		Figura->Andando(1200.f);
		return;
	}

	if (bPodeAndar)
	{
		const FRotationMatrix Giro(FRotator(0.f, Vista.Yaw, 0.f));
		FVector Rumo = FVector::ZeroVector;
		if (C->IsInputKeyDown(EKeys::W)) Rumo += Giro.GetUnitAxis(EAxis::X);
		if (C->IsInputKeyDown(EKeys::S)) Rumo -= Giro.GetUnitAxis(EAxis::X);
		if (C->IsInputKeyDown(EKeys::D)) Rumo += Giro.GetUnitAxis(EAxis::Y);
		if (C->IsInputKeyDown(EKeys::A)) Rumo -= Giro.GetUnitAxis(EAxis::Y);
		if (!Rumo.IsNearlyZero()) AddMovementInput(Rumo.GetSafeNormal(), 1.f);
		if (C->WasInputKeyJustPressed(EKeys::SpaceBar)) Jump();
		else StopJumping();
	}
	Figura->Andando(static_cast<float>(GetVelocity().Size2D()));
	Figura->NoAr(GetCharacterMovement()->IsFalling());
	if (!GetCharacterMovement()->IsFalling()) Andado += static_cast<float>(GetVelocity().Size2D()) * DeltaSeconds;
	if (Andado > 230.f)                                    // uma passada a cada 2,3 m
	{
		Andado = 0.f;
		Passada = (Passada + 1) % 3;
		if (Efeitos.IsValid()) Efeitos->Som(FName(*FString::Printf(TEXT("passo_%d"), Passada + 1)), GetActorLocation() - FVector(0.f, 0.f, 90.f));
	}

	// caiu para fora do mundo: volta para cima do terreno
	if (GetActorLocation().Z < -3000.0) Corrigir(GetActorLocation());
}
