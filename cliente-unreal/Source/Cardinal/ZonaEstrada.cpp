// A estrada: nível, ferramentas, provar e escolher uma classe. Quem decide tudo é o servidor; aqui se pede e se comemora.
#include "Zona.h"
#include "Jogador.h"
#include "Leitura.h"
#include "Terras.h"

using namespace Leitura;

void ACardinalZona::LerBarra(const TArray<TSharedPtr<FJsonObject>>& Habilidades)
{
	Barra.Empty();
	for (const FObj& H : Habilidades)
	{
		FHabilidade Nova;
		Nova.Id = Txt(H, TEXT("id"));
		Nova.Nome = Txt(H, TEXT("nome"));
		Nova.Efeito = Txt(H, TEXT("efeito"));
		Nova.Recarga = static_cast<float>(Num(H, TEXT("recarga")));
		Nova.Conjuracao = static_cast<float>(Num(H, TEXT("conjuracao")));
		Nova.AlcanceMinimo = static_cast<float>(Num(H, TEXT("alcance_min")));
		Nova.AlcanceMaximo = static_cast<float>(Num(H, TEXT("alcance_max")));
		Nova.Custa = static_cast<float>(Num(H, TEXT("custa")));
		Nova.Ganha = static_cast<float>(Num(H, TEXT("ganha")));
		Nova.Texto = Txt(H, TEXT("texto"));
		Barra.Add(Nova);
	}
}

bool ACardinalZona::EventoDaEstrada(const FString& Tipo, const FObj& E)
{
	if (Tipo == TEXT("segurou"))
	{
		if (Eu) Flutuar(FString::Printf(TEXT("Segurou %d"), FMath::RoundToInt32(Num(E, TEXT("valor")))), Eu->GetActorLocation() + FVector(0.0, 0.0, 120.0), FLinearColor(0.65f, 0.82f, 1.f), 21.f);
		SomDaTela(TEXT("bigorna"), 1.5f);
		return true;
	}
	if (Tipo == TEXT("borda"))
	{
		// Quem encostou no fim das terras (ou na borda de onde não se cruza em luta) ouve por quê: uma frase curta sobre o personagem e a inteira na caixa. O servidor só manda uma a cada 8 s.
		const FLinearColor Chama(0.95f, 0.80f, 0.50f);
		if (Eu) Flutuar(Txt(E, TEXT("curto")), Eu->GetActorLocation() + FVector(0.0, 0.0, 120.0), Chama, 21.f);
		Registrar(Txt(E, TEXT("texto")), Chama, EAba::Mundo);
		return true;
	}
	if (Tipo == TEXT("ladrilho"))
	{
		// Quem cruzou para outro ladrilho recebe o que ele tem: campos, fornalhas e veios (a lista de antes só vinha ao entrar no jogo). As fornalhas e os veios só se
		// acrescentam e se atualizam: ficam onde estão no mundo, e o servidor é quem decide o que está ao alcance. Campo de caça é por ladrilho e se troca.
		if (Terras)
		{
			Terras->Receber(Lista(E, TEXT("fornalhas")));
			Terras->ReceberVeios(Lista(E, TEXT("veios")));
		}
		LerRegioes(Lista(E, TEXT("regioes")));
		RegiaoAtual.Empty();
		const FString Nome = Txt(E, TEXT("nome"));
		if (!Nome.IsEmpty()) Registrar(FString::Printf(TEXT("Você chega a %s."), *Nome), FLinearColor(0.95f, 0.80f, 0.50f), EAba::Mundo);
		return true;
	}
	if (Tipo != TEXT("estrada")) return false;
	LerBarra(Lista(E, TEXT("barra")));
	FString Aprendeu;
	const TArray<TSharedPtr<FJsonValue>>* Novas = nullptr;
	if (E->TryGetArrayField(TEXT("aprendeu"), Novas) && Novas)
		for (const TSharedPtr<FJsonValue>& N : *Novas) Aprendeu += (Aprendeu.IsEmpty() ? TEXT("") : TEXT(", ")) + N->AsString();
	const FLinearColor Chama(1.f, 0.76f, 0.34f);
	Letreiro = Txt(E, TEXT("titulo"));
	LetreiroMenor = Aprendeu.IsEmpty() ? Txt(E, TEXT("texto")) : TEXT("Você aprendeu: ") + Aprendeu;
	LetreiroEm = static_cast<float>(GetWorld()->GetTimeSeconds());
	Registrar(Letreiro + TEXT(". ") + Txt(E, TEXT("texto")), Chama);
	if (!Aprendeu.IsEmpty()) Registrar(LetreiroMenor + TEXT("."), Chama);
	SomDaTela(TEXT("batida"), 1.2f);
	BuscarPerfil();
	return true;
}

void ACardinalZona::AbrirArvores()
{
	if (Painel == EPainel::Arvores)
	{
		Fechar();
		return;
	}
	Painel = EPainel::Arvores;
	CaminhoCerto.Empty();
	SomDaTela(TEXT("pagina"), 0.9f);
	BuscarPerfil();
}

void ACardinalZona::Trilhar(const FString& Acao, const FString& Caminho)
{
	PedirComChave(TEXT("/api/estrada"), TEXT(",\"acao\":") + Aspas(Acao) + TEXT(",\"caminho\":") + Aspas(Caminho),
		[this, Acao](const FObj& P)
		{
			Perfil = P;
			CaminhoCerto.Empty();
			if (Acao != TEXT("provar") && Acao != TEXT("jeito")) Fechar();                 // o letreiro conta o que aconteceu; o jeito se troca sem sair da tela
		},
		[this](const FString& Motivo) { MostrarErro(Motivo); SomDaTela(TEXT("erro")); });
}
