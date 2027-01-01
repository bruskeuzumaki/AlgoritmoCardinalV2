#include "Jogador.h"
#include "Efeitos.h"
#include "Figura.h"
#include "Mundo.h"
#include "Opcoes.h"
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

FVector AJogador::EmPe(const FVector& Onde) const
{
	const float Pes = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	// o servidor conduz em linha reta, e o meio do caminho (ou o fim) pode cair dentro de uma árvore
	return Mundo::NoPiso(GetWorld(), Mundo::ForaDoTronco(Onde), GetActorLocation().Z - Pes) + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 3.f);
}

void AJogador::Corrigir(const FVector& Onde)
{
	if (FVector::Dist2D(Onde, GetActorLocation()) > 2600.0)
	{
		GetCharacterMovement()->StopMovementImmediately();
		SetActorLocation(EmPe(Onde), false, nullptr, ETeleportType::TeleportPhysics);
		return;
	}
	Percorrer({GetActorLocation(), Onde});
}

void AJogador::Percorrer(const TArray<FVector>& Pontos)
{
	if (Pontos.Num() < 2) return;
	GetCharacterMovement()->StopMovementImmediately();
	Trajeto = Pontos;
	Trajeto[0] = GetActorLocation();
	double Total = 0.0;
	for (int32 i = 1; i < Trajeto.Num(); ++i) Total += FVector::Dist2D(Trajeto[i - 1], Trajeto[i]);
	DeslizeHa = 0.f;
	DuracaoDoDeslize = FMath::Clamp(static_cast<float>(Total) / 3400.f, 0.1f, 0.9f);
}

void AJogador::Virar(float Rumo)
{
	Vista.Yaw = Rumo;
	Braco->SetWorldRotation(Vista);
	SetActorRotation(FRotator(0.f, Rumo, 0.f));
}

void AJogador::Tremer(float Forca)
{
	if (FOpcoes::Minhas().bTremor) Tremor = FMath::Max(Tremor, Forca);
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

	if (bMaosOcupadas)
	{
		Figura->Andando(0.f);
		Camera->SetRelativeLocation(FVector::ZeroVector);
		return;
	}
	if (C->IsInputKeyDown(EKeys::RightMouseButton))
	{
		float X = 0.f, Y = 0.f;
		C->GetInputMouseDelta(X, Y);
		const float Giro = 2.5f * FOpcoes::Minhas().Camera;
		Vista.Yaw += X * Giro;
		Vista.Pitch = FMath::Clamp(Vista.Pitch + Y * Giro * (FOpcoes::Minhas().bInverterY ? -1.0 : 1.0), -75.0, 8.0);
		Girado += FMath::Abs(X * Giro);
		Arrastado += FMath::Abs(X) + FMath::Abs(Y);
	}
	if (C->IsInputKeyDown(EKeys::Left)) Vista.Yaw -= 110.f * DeltaSeconds;
	if (C->IsInputKeyDown(EKeys::Right)) Vista.Yaw += 110.f * DeltaSeconds;
	if (!bRodaOcupada && C->WasInputKeyJustPressed(EKeys::MouseScrollUp)) Distancia -= 90.f;
	if (!bRodaOcupada && C->WasInputKeyJustPressed(EKeys::MouseScrollDown)) Distancia += 90.f;
	Distancia = FMath::Clamp(Distancia, 250.f, 1600.f);
	Braco->SetWorldRotation(Vista);
	Braco->TargetArmLength = FMath::FInterpTo(Braco->TargetArmLength, Distancia, DeltaSeconds, 10.f);

	Tremor *= FMath::Exp(-11.f * DeltaSeconds);
	if (Tremor < 0.05f) Tremor = 0.f;
	Camera->SetRelativeLocation(FVector(0.f, FMath::FRandRange(-Tremor, Tremor), FMath::FRandRange(-Tremor, Tremor)));

	if (Deslizando())
	{
		DeslizeHa += DeltaSeconds;
		double Total = 0.0;
		for (int32 i = 1; i < Trajeto.Num(); ++i) Total += FVector::Dist2D(Trajeto[i - 1], Trajeto[i]);
		double Falta = Total * FMath::Clamp(DeslizeHa / DuracaoDoDeslize, 0.f, 1.f);
		FVector Onde = Trajeto.Last(), Rumo = FVector::ZeroVector;
		for (int32 i = 1; i < Trajeto.Num(); ++i)
		{
			const double Trecho = FVector::Dist2D(Trajeto[i - 1], Trajeto[i]);
			Rumo = Trajeto[i] - Trajeto[i - 1];
			if (Trecho >= Falta)
			{
				Onde = FMath::Lerp(Trajeto[i - 1], Trajeto[i], Trecho > 0.01 ? static_cast<float>(Falta / Trecho) : 1.f);
				break;
			}
			Falta -= Trecho;
		}
		SetActorLocation(EmPe(Onde), false, nullptr, ETeleportType::TeleportPhysics);
		Rumo.Z = 0.0;
		if (Rumo.Size() > 100.0) SetActorRotation(Rumo.Rotation());
		Figura->Andando(1200.f);
		Ouvir();
		return;
	}

	if (C->WasInputKeyJustPressed(EKeys::V)) bLeveLigado = !bLeveLigado;
	bDeLeve = bLeveLigado || C->IsInputKeyDown(EKeys::LeftControl);
	GetCharacterMovement()->MaxWalkSpeed = bDeLeve ? 280.f : 700.f * Ligeireza;      // até 3,6 m/s o servidor não conta barulho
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
	Ouvir();
	if (Andado > 230.f && Figura->Realista()) Andado = 0.f;      // o corpo realista pisa com os próprios pés
	if (Andado > 230.f)                                    // o boneco: uma passada a cada 2,3 m
	{
		Andado = 0.f;
		Passada = (Passada + 1) % 3;
		if (Efeitos.IsValid() && !bDeLeve) Efeitos->Som(FName(*FString::Printf(TEXT("passo_%d"), Passada + 1)), GetActorLocation() - FVector(0.f, 0.f, 90.f));
	}

	// dentro de um tronco não se fica: sai pela casca mais próxima
	const FVector Aqui = GetActorLocation();
	if (FVector::Dist2D(Mundo::ForaDoTronco(Aqui), Aqui) > 1.0)
	{
		GetCharacterMovement()->StopMovementImmediately();
		SetActorLocation(EmPe(Aqui), false, nullptr, ETeleportType::TeleportPhysics);
	}

	// caiu para fora do mundo: volta para cima do terreno
	if (GetActorLocation().Z < -3000.0) Corrigir(GetActorLocation());
}

void AJogador::Ouvir()
{
	Figura->bFazBarulho = true;
	for (const UFigura::FRuido& R : Figura->Ruidos)
		if (Efeitos.IsValid() && !(R.bPasso && bDeLeve)) Efeitos->Som(R.Nome, R.Onde, R.Altura);
	Figura->Ruidos.Reset();
}
