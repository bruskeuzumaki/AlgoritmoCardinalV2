// Interface desenhada direto na tela: vida, alvo, habilidades, minimapa, contratos e os painéis do personagem e da Guilda.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "CardinalHud.generated.h"

class ACardinalZona;
class ACriatura;
class AForja;
class AAlquimia;
class UFont;
class UTexture2D;

UCLASS()
class CARDINAL_API ACardinalHud : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;
	/** Clique do mouse: verdadeiro se caiu na interface (e não deve escolher um alvo no mundo). */
	bool Clicar(float X, float Y);
	/** Há interface neste ponto. */
	bool Cobre(float X, float Y) const;
	/** O mouse está sobre a caixa de conversa: a roda serve a ela. */
	bool bMouseNoChat = false;

private:
	struct FBotao { float X, Y, L, A; TFunction<void()> Faz; };

	void Escrever(const FString& Texto, float X, float Y, float Tamanho, const FLinearColor& Cor, bool bCentro = false);
	/** Quebra em linhas; devolve a altura usada. */
	float Paragrafo(const FString& Texto, float X, float Y, float Largura, float Tamanho, const FLinearColor& Cor, bool bSoMedir = false);
	/** O mesmo, com cada linha centrada. */
	float ParagrafoNoMeio(const FString& Texto, float Meio, float Y, float Largura, float Tamanho, const FLinearColor& Cor, bool bSoMedir = false);
	void Caixa(float X, float Y, float L, float A);
	void Medidor(float X, float Y, float L, float A, float Cheio, const FLinearColor& Cor);
	void Imagem(FName Nome, float X, float Y, float L, float A, const FLinearColor& Cor = FLinearColor::White, float Giro = 0.f);
	void Botao(const FString& Texto, float X, float Y, float L, float A, bool bDestaque, TFunction<void()> Faz);
	bool MouseEm(float X, float Y, float L, float A) const;
	UTexture2D* Textura(FName Nome);
	ACardinalZona* Zona();

	void Placa(const ACriatura* C, const FLinearColor& Cor, bool bAlvo, bool bProcurada = false);
	void PlacaDaMestra(ACardinalZona* Z);
	void Barra(ACardinalZona* Z, float W, float H);
	void Minimapa(ACardinalZona* Z, float W);
	void Contratos(ACardinalZona* Z, float W, float Y);
	/** Desenha o passo da jornada e devolve a altura em que ele acaba. */
	float PassoDaJornada(ACardinalZona* Z, float W, float Y);
	/** A missão nova no meio da tela, que depois desce para o painel. */
	void MissaoNova(ACardinalZona* Z, float W, float H);
	/** A marca sobre o lugar da missão ou, fora da vista, a seta que aponta para ele. */
	void RumoDaMissao(ACardinalZona* Z, float W, float H);
	// --- HudCaminhos.cpp ---
	void Caminhos(ACardinalZona* Z, float W, float H);
	void ReservaDoCaminho(ACardinalZona* Z);
	// --- HudEstrada.cpp ---
	void Arvores(ACardinalZona* Z, float W, float H);
	/** Uma árvore, de cima para baixo; devolve onde acabou. */
	float Arvore(const FString& Titulo, const TArray<TSharedPtr<FJsonObject>>& Nos, const FString& Vazia, float X, float Y, float L);
	/** Nível e experiência, na sua moldura. */
	void MeuNivel(ACardinalZona* Z);
	/** O próximo prêmio da subida, em uma linha. Falso se não há nenhum a mostrar. */
	bool ProximoPremio(ACardinalZona* Z, float Y, bool bSoVer);
	// --- HudClasses.cpp ---
	/** As cinco classes, para quem ainda é Aprendiz: conhecer, provar e escolher. */
	void Classes(ACardinalZona* Z, float W, float H);
	/** A última pergunta: escolher a classe não tem volta. */
	void CertezaDaClasse(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Q, float W, float H);
	void AbasDasArvores(ACardinalZona* Z, float X, float Y, float L);
	// --- HudMestra.cpp ---
	/** A janela da Mestra: a conversa, com poucas escolhas, ou a página dos contratos. */
	void Guilda(ACardinalZona* Z, float W, float H);
	void ConversaDaMestra(ACardinalZona* Z, float W, float H);
	/** Missão cumprida, próxima missão, oferta e recusa: o que vem antes de qualquer outro assunto. Falso se não há nada disso a dizer. */
	bool ConversaDaMissao(ACardinalZona* Z, float W, float H, const TCHAR* Quem, const FString& Nome, bool bSemResposta);
	void QuadroDeContratos(ACardinalZona* Z, float W, float H);
	/** Uma escolha da conversa: o que ela faz, à esquerda, e o que se ganha ou a tecla, à direita. */
	void EscolhaDaConversa(const FString& Texto, const FString& Lado, float X, float Y, float L, bool bAcesa, TFunction<void()> Faz);
	// --- HudConversa.cpp ---
	/** Quanto o fundo da conversa aparece: quase nada em repouso, inteiro com o mouse em cima ou ao escrever. */
	float FundoDaConversa = 0.f;
	void Conversa(ACardinalZona* Z, float W, float H);
	void Balao(const ACriatura* C);
	// --- HudJanela.cpp ---
	void Janelas(ACardinalZona* Z, float W, float H);
	/** Os chamados já atendidos, abaixo da jornada; devolve a altura em que acabam. */
	float ChamadosEmCurso(ACardinalZona* Z, float W, float Y);
	/** A moldura de uma janela, que se abre de uma linha de luz. Verdadeiro quando já dá para escrever nela. */
	bool Moldura(const FString& Cabeca, const FLinearColor& Cor, float X, float Y, float L, float A, float Idade);
	void OndeFicaAJanela(const ACardinalZona* Z, float W, float H, float L, float A, float& X, float& Y);
	FVector2D JanelaOnde = FVector2D::ZeroVector;
	float JanelaVistaEm = -100.f;
	// --- HudVoce.cpp ---
	/** A janela "Você": os atributos, e o que muda antes de confirmar. */
	void Personagem(ACardinalZona* Z, float W, float H);
	/** As sugestões: cada jeito de crescer da classe, com o que se ganha e o que se perde. */
	void JeitosDeCrescer(ACardinalZona* Z, const TSharedPtr<FJsonObject>& At, float W, float H);
	/** Logo depois de escolher a classe: o nível volta a 1, os pontos ficam, e a conta deles. */
	void ClasseEscolhida(ACardinalZona* Z, float W, float H);
	/** Embaixo da moldura da pessoa, enquanto houver ponto livre. */
	void PontosLivres(ACardinalZona* Z);
	void IconeDoAtributo(const FString& Id, float X, float Y, float Lado, const FLinearColor& Cor);
	void Diario(ACardinalZona* Z, float H);
	void Vestigio(ACardinalZona* Z, float W, float H);
	void Opcoes(ACardinalZona* Z, float W, float H);
	// --- HudCinzal.cpp ---
	void EscolhaNoCinzal(ACardinalZona* Z, float W, float H);
	void SinaisDoCinzal(ACardinalZona* Z);
	/** Contorno tracejado do que a missão manda examinar, só com o cursor em cima. `bRoda`: os pontos já dão a volta no chão. `bNoNome`: o cursor está no nome, e vale igual. Devolve se traçou. */
	bool Contornar(const TArray<FVector>& Pontos, bool bRoda, bool bPerto, bool bNoNome);
	/** Um trecho do tracejado. `Andado` é o quanto já se traçou, para o traço continuar na quina. */
	void Tracejar(const FVector2D& De, const FVector2D& Ate, const FLinearColor& Cor, float Grossura, float& Andado);
	/** "Você sabe" e "Falta saber". Devolve a altura; nada, se o servidor não mandou. */
	float SabeEFalta(const FString& Sabe, const FString& Falta, float X, float Y, float Largura, bool bSoMedir = false);
	// --- HudRisca.cpp ---
	void NoRisca(ACardinalZona* Z, float W, float H);
	void PaginaDoRisca(ACardinalZona* Z, float W, float H);
	// --- HudSinais.cpp ---
	/** O contorno de tudo o que se usa com E: fica no que está ao alcance da mão, e aparece com o cursor no resto. */
	void SinaisDoMundo(ACardinalZona* Z);
	void SaidaDaMasmorra(ACardinalZona* Z, float W, float H);
	// --- HudCavaleiro.cpp ---
	void Divida(ACardinalZona* Z, float W, float H);
	// --- HudMapa.cpp ---
	void Mapa(ACardinalZona* Z, float W, float H);
	void Fornalha(ACardinalZona* Z, float W, float H);
	// --- HudComercio.cpp ---
	void Comercio(ACardinalZona* Z, float W, float H);
	// --- HudAviso.cpp: o padrão de toda janela e tela de ofício ---
	/** Por cima de qualquer painel: "Aguarde" enquanto o servidor responde (e nada por baixo responde ao clique), a caixa de recusa com "Entendi" e o aviso de sucesso. */
	void SobreAJanela(ACardinalZona* Z, float W, float H);
	/** Tela de ofício (forja, bancada) que tem o próprio estado: recusa em caixa avermelhada perto do fim; texto que termina em "..." é só espera, em azul. */
	void AvisoDaBancada(const FString& Problema, float X, float YFim, float L);
	/** O mesmo "Aguarde" para a tela de ofício, sobre a área (X, Y, L, A). */
	void EsperaDaBancada(const TCHAR* Quem, float X, float Y, float L, float A);
	// --- HudCasa.cpp ---
	void Casa(ACardinalZona* Z, float W, float H);
	// --- HudInformante.cpp ---
	void PlacaDaInformante(ACardinalZona* Z);
	void Informante(ACardinalZona* Z, float W, float H);
	// --- HudGuardiao.cpp ---
	void NoFundo(ACardinalZona* Z, float W, float H);
	void PainelDaPedreira(ACardinalZona* Z, float W, float H);
	void NaEstrada(ACardinalZona* Z, float W);
	/** Um pedaço de uma imagem do mundo, cortado na janela do mapa. Tudo em cm do Unreal. */
	void PedacoDoMundo(FName Nome, const FVector2D& Canto, double Lado, const FVector2D& Janela, double Vista, float MX, float MY, float Tela);
	double VistaDoMapa = 42000.0;      // cm de mundo na janela do mapa
	/** O nome do lugar, grande, quando você entra nele. */
	void Letreiro(ACardinalZona* Z, float W, float H);
	// --- HudBolsa.cpp ---
	/** O quadrado de um item: fundo, brilho, o que estiver dentro (Desenho) e a borda da raridade. Verdadeiro se o mouse está nele. */
	bool Espaco(float X, float Y, float Lado, const FString& Raridade, bool bUnica, TFunction<void()> Desenho);
	/** O ícone de uma lâmina, montado com as mesmas peças que aparecem na mão; ou o desenho próprio das que vieram da história. */
	void IconeDaLamina(const FString& Vista, const FString& Proprio, float X, float Y, float Lado);
	// --- HudMateriais.cpp: serve a qualquer ofício ---
	/** Um material na tela: o que está no espaço, ou uma opção da janela de escolha. */
	struct FMaterialNaTela
	{
		FString Id, Nome, Linha, Detalhe;
		FName Icone;
		FString Vista, Proprio;             // se for uma arma: o desenho dela (obras.vista), ou o ícone próprio de uma peça única
		FLinearColor Tinta = FLinearColor::White;
		FString Raridade;                   // se tiver, o nome sai na cor dela
		bool bBasta = true;                 // há o suficiente para usar agora
		bool bApagada = false;              // a linha não é boa nem má notícia
	};
	void EspacoDeMaterial(const FString& Rotulo, const FMaterialNaTela& O, float X, float Y, float L, const FString& Acao, TFunction<void()> Faz);
	void EscolherMaterial(const FString& Titulo, const TArray<FMaterialNaTela>& Escolhas, const FString& Escolhido, int32 Pagina, float W, float H,
		TFunction<void(const FString&)> Pegar, TFunction<void(int32)> Virar, TFunction<void()> Voltar);
	// --- HudOficio.cpp: a tela de toda profissão, as de hoje e as que vierem ---
	/** As duas cores que mudam de um ofício para o outro; o resto é igual em todos. */
	struct FTomDoOficio
	{
		FLinearColor Titulo, Aceso;
	};
	struct FGrupoDeReceitas
	{
		FString Id;
		const TCHAR* Nome;                  // nulo: a lista não diz o grupo
	};
	int32 PaginaDasReceitas = 0;
	/** O botão principal do ofício; apagado quando ainda não dá. */
	void BotaoDoOficio(const FString& Texto, float X, float Y, float L, float A, bool bVale, TFunction<void()> Faz);
	/** O nível alcançado, na cor da qualidade. Nunca mostra os que faltam. `Pino`: largura de cada marca, ou 0 para só o nome. */
	void NivelDeMaestria(const FString& Raridade, float X, float Y, float Tamanho, float Pino);
	/** Receitas e nível de maestria, em grupos (`Campo` é o campo da receita que diz o grupo). Devolve onde acabou. */
	float ListaDeReceitas(const TArray<TSharedPtr<FJsonObject>>& Receitas, const TCHAR* Campo, const TArray<FGrupoDeReceitas>& Grupos, const FString& Escolhida,
		float X, float Y, float L, float A, const FTomDoOficio& Tom, TFunction<void(const FString&)> Pegar, bool bDizOQueFalta = true);
	/** Quanto pede, quanto a pessoa tem e de onde vem. Devolve a altura. */
	float QuadroDoMaterial(const FString& Nome, const FString& Onde, int32 Pede, int32 Tem, float X, float Y, float L);
	/** Quantas peças, a chance de cada qualidade e o botão de pôr na fila. Devolve onde acabou. */
	float LoteDaReceita(AAlquimia* A, const TSharedPtr<FJsonObject>& Receita, float X, float Y, float L, const FTomDoOficio& Tom);
	/** Só os lotes deste ofício. */
	void FilaDeLotes(AAlquimia* A, const FString& Oficio, float X, float Y, float L, float Fim, const FTomDoOficio& Tom);
	/** A receita escolhida, inteira: maestria, materiais, o botão de fazer (ou um recado no lugar dele), o lote e a fila. */
	void FichaDoOficio(AAlquimia* A, const TSharedPtr<FJsonObject>& Receita, float X, float Y, float L, float Alt, const FTomDoOficio& Tom, const TCHAR* Verbo, TFunction<void()> Faz, const FString& Recado);
	void IconeDaReceita(const FString& Receita, const FLinearColor& Metal, float X, float Y, float Lado);
	// --- HudEquipamento.cpp ---
	/** O que você usa, a bolsa em grade e a ficha do item escolhido. */
	void Equipamento(ACardinalZona* Z, float W, float H);
	void EquipamentoEmUso(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Arma, float X, float Y, float L, float Fim);
	/** O dano da arma ao lado do da sua, e de onde ele vem. Devolve onde acabou. */
	float FichaDaArma(const TSharedPtr<FJsonObject>& Arma, int32 MeuDano, float X, float Y, float L, float Limite);
	/** Os botões, presos ao pé da ficha. Devolve onde começam: o texto não passa dali. */
	float BotoesDaArma(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Arma, float X, float L, float Fim);
	/** O botão grande do pé da ficha; apagado, se não vale agora. */
	void AcaoDaFicha(const FString& Texto, float X, float Y, float L, bool bVale, TFunction<void()> Faz);
	static TArray<FString> JuntarPalavras(const FString& Vista);
	// --- HudGrupo.cpp ---
	void Aliados(ACardinalZona* Z);
	void Convite(ACardinalZona* Z, float W);
	FMaterialNaTela ArmaDoCompanheiro(const TSharedPtr<FJsonObject>& Quem) const;
	void EscolherArmaDe(ACardinalZona* Z, const TSharedPtr<FJsonObject>& Quem, float W, float H);
	void Grupo(ACardinalZona* Z, float W, float H);
	void TelaDeQueda(ACardinalZona* Z, float W, float H);
	void Abas(ACardinalZona* Z, float X, float Y, float L);
	void LetreiroDaForja(ACardinalZona* Z);
	void LetreiroDaAlquimia(ACardinalZona* Z);
	void Alquimia(AAlquimia* A, ACardinalZona* Z, float W, float H);
	void AlquimiaEscolha(AAlquimia* A, ACardinalZona* Z, float W, float H);
	void AlquimiaBancada(AAlquimia* A, float W, float H);
	void AlquimiaFim(AAlquimia* A, float W, float H);
	void Forja(AForja* F, ACardinalZona* Z, float W, float H);
	void ForjaEscolha(AForja* F, ACardinalZona* Z, float W, float H);
	void ForjaBancada(AForja* F, float W, float H);
	void ForjaFim(AForja* F, float W, float H);

	/** O texto do Canvas só aparece com uma fonte que seja arquivo do motor ou do projeto. */
	UPROPERTY(Transient) TObjectPtr<UFont> Fonte;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UTexture2D>> Texturas;
	TWeakObjectPtr<ACardinalZona> Guardada;
	TArray<FBotao> Botoes, Areas;
	float AltoDaJornada = 0.f;
	/** A coluna das missões, à direita, sem a escala: cabe uma tarefa em letra grande. */
	static constexpr float LarguraDaMissao = 340.f;
	/** Onde acaba o que está sob a moldura da pessoa; o grupo começa daí. */
	float SobVoce = 0.f;
	/** O ponto da missão no chão. Procurar o chão custa: só se refaz de vez em quando. */
	FVector ChaoDaMissao = FVector::ZeroVector, AlvoDaMissao = FVector::ZeroVector;
	float ChaoVistoEm = -100.f;
	float QuadroMedio = 0.f, QuadroPior = 0.f, PiorEm = 0.f, SemFocoEm = -10.f;
	float S = 1.f;            // escala: 1 em 1080p
	float MouseX = -1.f, MouseY = -1.f;
};
