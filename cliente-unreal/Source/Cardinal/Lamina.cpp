#include "Lamina.h"

namespace
{
	const TCHAR* Formas[] = {TEXT("reta"), TEXT("folha"), TEXT("larga"), TEXT("onda"), TEXT("curva")};
	const TCHAR* Raridades[] = {TEXT("normal"), TEXT("incomum"), TEXT("rara"), TEXT("epica"), TEXT("lendaria")};
	const FLinearColor Cores[] = {FLinearColor(1.f, 1.f, 1.f), FLinearColor(0.25f, 0.85f, 0.36f), FLinearColor(0.26f, 0.58f, 1.f), FLinearColor(0.72f, 0.42f, 1.f), FLinearColor(1.f, 0.56f, 0.05f)};
	const float Forcas[] = {0.f, 0.12f, 0.3f, 0.5f, 0.85f};
	const FLinearColor Guarnicoes[] = {FLinearColor(0.50f, 0.30f, 0.08f), FLinearColor(0.30f, 0.13f, 0.05f), FLinearColor(0.05f, 0.05f, 0.06f), FLinearColor(0.55f, 0.56f, 0.60f), FLinearColor(0.44f, 0.16f, 0.07f)};

	struct FTomDeAco { const TCHAR* Nome; FLinearColor Cor; float Aspereza; };
	const FTomDeAco Acos[] = {{TEXT("ferro_bruto"), FLinearColor(0.17f, 0.15f, 0.14f), 0.72f}, {TEXT("ferro_refinado"), FLinearColor(0.34f, 0.34f, 0.36f), 0.5f}, {TEXT("aco"), FLinearColor(0.50f, 0.55f, 0.63f), 0.34f}};

	struct FTomDeEncanto { const TCHAR* Nome; FLinearColor Cor; };
	const FTomDeEncanto Encantos[] = {{TEXT("uivo"), FLinearColor(0.35f, 0.75f, 1.f)}, {TEXT("furia"), FLinearColor(1.f, 0.16f, 0.06f)}, {TEXT("terra"), FLinearColor(0.75f, 0.62f, 0.18f)},
		{TEXT("brasa"), FLinearColor(1.f, 0.36f, 0.04f)}, {TEXT("runa"), FLinearColor(0.2f, 0.95f, 0.75f)}, {TEXT("abismo"), FLinearColor(0.5f, 0.12f, 1.f)}, {TEXT("primordial"), FLinearColor(1.f, 0.9f, 0.65f)}, {TEXT("silencio"), FLinearColor(0.55f, 0.72f, 1.f)}};
}

int32 FLamina::QualRaridade(const FString& Nome)
{
	for (int32 i = 0; i < 5; ++i) if (Nome == Raridades[i]) return i;
	return 0;
}

FLinearColor FLamina::CorDaRaridade(int32 Qual) { return Cores[FMath::Clamp(Qual, 0, 4)]; }
FString FLamina::NomeDaRaridade(const FString& Nome)
{
	const TCHAR* NaTela[] = {TEXT("Comum"), TEXT("Incomum"), TEXT("Raro"), TEXT("Épico"), TEXT("Lendário")};
	return FString(NaTela[FMath::Clamp(QualRaridade(Nome), 0, 4)]);
}
FString FLamina::NomeDaForma(int32 Qual) { return FString(Formas[FMath::Clamp(Qual, 0, 4)]); }

bool FLamina::Ler(const FString& Vista, FLamina& Saida)
{
	TArray<FString> Partes;
	Vista.ParseIntoArray(Partes, TEXT("|"), false);
	if (Partes.Num() < 7) return false;
	Saida = FLamina();
	Saida.Receita = Partes[0];
	Saida.Nota = FMath::Clamp(FCString::Atoi(*Partes[2]), 0, 100);
	Saida.Raridade = QualRaridade(Partes[3]);
	Saida.Encanto = Partes[5];
	if (Partes.Num() > 7) Saida.Complemento = Partes[7];
	Partes[6].ParseIntoArray(Saida.Palavras, TEXT(","), true);

	// o número de nascença escolhe as peças; cada divisão usa um pedaço diferente dele
	const uint64 N = static_cast<uint64>(FMath::Max<int64>(0, FCString::Atoi64(*Partes[4])));
	Saida.Forma = static_cast<int32>(N % 5);
	Saida.Guarda = static_cast<int32>(N / 5 % 4);
	Saida.Punho = static_cast<int32>(N / 20 % 3);
	Saida.Metal = Guarnicoes[N / 60 % 5];
	Saida.Desenho = 3.f + 1.5f * static_cast<float>(N / 300 % 8);
	const float Tom = static_cast<float>(N / 2400 % 100) / 100.f - 0.5f;

	const FTomDeAco* Aco = &Acos[1];
	for (const FTomDeAco& Um : Acos) if (Partes[1] == Um.Nome) Aco = &Um;
	const float Capricho = static_cast<float>(Saida.Nota) / 100.f;
	Saida.Aco = FLinearColor(Aco->Cor.R * (1.f + 0.22f * Tom), Aco->Cor.G, Aco->Cor.B * (1.f - 0.22f * Tom));
	// quanto melhor a forja, mais limpo o aço e mais nítido o desenho das dobras
	const float Contraste = 0.75f - 0.45f * Capricho;
	Saida.Veio = FLinearColor(Saida.Aco.R * Contraste, Saida.Aco.G * Contraste, Saida.Aco.B * Contraste);
	Saida.Aspereza = FMath::Clamp(Aco->Aspereza + 0.25f * (1.f - Capricho), 0.2f, 0.95f);

	Saida.Brilho = CorDaRaridade(Saida.Raridade);
	for (const FTomDeEncanto& E : Encantos) if (Saida.Encanto == E.Nome) Saida.Brilho = E.Cor;
	Saida.Forca = Forcas[Saida.Raridade];
	return true;
}
