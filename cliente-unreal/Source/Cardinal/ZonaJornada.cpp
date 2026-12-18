// A jornada: o servidor diz o passo de agora; aqui se guarda, se comemora e se dispensa.
#include "Zona.h"
#include "Leitura.h"
#include "Mundo.h"
#include "Opcoes.h"

using namespace Leitura;

bool ACardinalZona::TemMarcaDaJornada(FVector& Onde, float& Raio) const
{
	const FObj M = Sub(Jornada, TEXT("marca"));
	const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
	if (!M.IsValid() || !M->TryGetArrayField(TEXT("pos"), P) || !P || P->Num() < 2) return false;
	Onde = Mundo::DoServidor((*P)[0]->AsNumber(), (*P)[1]->AsNumber());
	Raio = static_cast<float>(Num(M, TEXT("raio"))) * 100.f;
	return true;
}

bool ACardinalZona::EventoDaJornada(const FString& Tipo, const FObj& E)
{
	if (Tipo != TEXT("jornada")) return false;
	AbrirCumprida(TEXT("JORNADA"), Sim(E, TEXT("fim")) ? TEXT("O último passo") : TEXT("Mais um passo"), Txt(E, TEXT("texto")), Int(E, TEXT("moedas")));
	if (FOpcoes::Minhas().Janelas == 2) Falar(Txt(E, TEXT("texto")));
	SomDaTela(TEXT("pagina"), Sim(E, TEXT("fim")) ? 0.8f : 1.1f);
	if (Sim(E, TEXT("fim")))
	{
		Letreiro = TEXT("Você já sabe andar sozinho");
		LetreiroMenor = FString::Printf(TEXT("A Guilda deixou %d moedas em seu nome"), Int(E, TEXT("moedas")));
		LetreiroEm = static_cast<float>(GetWorld()->GetTimeSeconds());
		BuscarPerfil();
	}
	return true;
}

void ACardinalZona::SeguirJornada(bool bSeguir)
{
	PedirComChave(TEXT("/api/jornada"), bSeguir ? TEXT(",\"seguir\":true") : TEXT(",\"seguir\":false"),
		[this, bSeguir](const FObj& R)
		{
			const FLinearColor Areia(0.85f, 0.76f, 0.58f);
			if (!bSeguir) Registrar(TEXT("Você segue por conta própria. No mapa (M) dá para chamar a jornada de volta."), Areia);
			else if (Sim(R, TEXT("acabou"))) Registrar(TEXT("A jornada já terminou. Daqui em diante, o rumo é seu."), Areia);
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); });
}
