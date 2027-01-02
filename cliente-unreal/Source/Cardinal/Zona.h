// A ligação com o servidor.py (/api/zona/*). O servidor decide tudo: quem aparece, quem ataca, quem cai.
// Aqui só se mandam intenções e se desenha a resposta.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Types/SlateEnums.h"
#include "Zona.generated.h"

class AArtes;
class ACriatura;
class UFigura;
class AEfeitos;
class ACavaleiro;
class ACinzal;
class ARiscaChao;
class AForja;
class AAlquimia;
class AFundo;
class AMasmorra;
class AJogador;
class ACaravana;
class ATerras;
struct FForno;
struct FSinal;
struct FVeio;
class AMestra;
class APlayerController;
class FJsonObject;

struct FHabilidade
{
	FString Id, Nome, Efeito;
	FString Texto;
	float Recarga = 0.f, Conjuracao = 0.f, AlcanceMinimo = 0.f, AlcanceMaximo = 0.f, Custa = 0.f, Ganha = 0.f;
	/** Cura, salto ou defesa: não pede bicho nenhum. */
	bool SemBicho() const { return Efeito == TEXT("defesa") || Efeito == TEXT("passo") || Efeito == TEXT("recuo") || Efeito == TEXT("coro") || Efeito == TEXT("guarda") || Efeito == TEXT("folego") || Efeito == TEXT("reparo") || DeGente(); }
	bool DeGente() const { return Efeito == TEXT("cura") || Efeito == TEXT("repique") || Efeito == TEXT("chamar"); }
};

struct FFlutuante
{
	FString Texto;
	FVector Onde;
	FLinearColor Cor;
	float Nasceu = 0.f, Tamanho = 20.f;
};

/** As abas da caixa de conversa, na ordem em que aparecem. */
enum class EAba : uint8 { Tudo, Conversa, Grupo, Combate, Mundo, Quantas };

/** Uma linha da caixa: um aviso do jogo, ou uma fala já filtrada pelo servidor. */
struct FLinhaDoChat
{
	FString Texto;
	FLinearColor Cor = FLinearColor::White;
	float Nasceu = 0.f;
	/** Tudo: o que aconteceu com a própria pessoa. Mundo: só as notícias, que nunca aparecem em Tudo. */
	EAba Aba = EAba::Tudo;
	/** Miudeza: só aparece na aba dela, nunca em Tudo. */
	bool bDetalhe = false;
	/** Só nas falas: de quem, o nome, por onde veio, e o começo da linha ("[Grupo] Fulano:"). */
	FString De, Apelido, Canal, Cabeca;

	bool Aparece(EAba Onde) const
	{
		return Onde == EAba::Tudo ? !bDetalhe && Aba != EAba::Mundo : Onde == EAba::Conversa ? Aba == Onde || !Canal.IsEmpty() : Aba == Onde;
	}
};

enum class EPainel : uint8 { Nenhum, Personagem, Diario, Guilda, Vestigio, Opcoes, Grupo, Bolsa, Mapa, Fornalha, Casa, Informante, Pedreira, Arvores, Comercio, Escolha, Saida };

/** Algo que se pode examinar; o servidor só conta os que estão perto. */
struct FVestigio
{
	FString Id, Nome;
	FVector Onde = FVector::ZeroVector;
	bool bVisto = false, bAoAlcance = false;
};

/** Um campo de caça. */
struct FRegiao
{
	FString Id, Nome, Nativo;
	FVector Centro = FVector::ZeroVector;
	float Raio = 0.f;                 // cm
};

UCLASS(Config = Game)
class CARDINAL_API ACardinalZona : public AActor
{
	GENERATED_BODY()

public:
	ACardinalZona();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Motivo) override;

	UPROPERTY(Config) FString Servidor = TEXT("http://127.0.0.1:8765");
	UPROPERTY(Config) FString Preset = TEXT("aprendiz");
	UPROPERTY(Config) FString Apelido;
	UPROPERTY(Config) float Volume = 0.8f;

	// --- o que o HUD lê ---
	TArray<FHabilidade> Barra;
	TMap<FString, float> ProntoEm;
	TArray<FFlutuante> Flutuantes;
	FString Aviso, Erro, MeuApelido, NomeDaZona, Alvo, ConjurandoId;
	float ErroEm = -10.f, FeridoEm = -10.f, MeuTiroChega = -10.f, GravidadeDaFerida = 0.f, RecargaGlobalAte = 0.f, ConjuraDe = 0.f, ConjuraAte = 0.f, Vida = 100.f, VidaMaxima = 100.f, RenasceEm = 0.f, DuracaoDoPesado = 1.5f;
	bool bAtivo = false, bCaido = false;
	/** Em luta de chefe: quantas quedas ainda dá para ser socorrido (2, 1, 0); -1 fora de luta de chefe. */
	int32 LevantadasRestam = -1;
	/** Na terceira queda de uma luta de chefe: fora até a luta acabar. */
	bool bForaDaLuta = false;
	EPainel Painel = EPainel::Nenhum;
	TSharedPtr<FJsonObject> Perfil, Quadro;
	/** O passo de agora na jornada; vazio se acabou, se foi dispensada ou se você está debaixo da terra. */
	TSharedPtr<FJsonObject> Jornada;
	bool TemMarcaDaJornada(FVector& Onde, float& Raio) const;
	void SeguirJornada(bool bSeguir);
	// --- a conversa (ZonaConversa.cpp) ---
	TArray<FLinhaDoChat> Linhas;
	/** Quantas linhas chegaram a cada aba desde a última vez que ela foi vista. */
	int32 NovasPorAba[static_cast<int32>(EAba::Quantas)] = {};
	/** Há sussurro que ainda não foi visto. */
	bool bSussurroNovo = false;
	/** Quantas das linhas mais novas a pessoa deixou para baixo ao rolar. */
	int32 Rolagem = 0;
	/** Distância da borda de baixo da tela até a caixa, sem a escala: a linha de escrever é de outro sistema e precisa saber. */
	float FundoDoChat = 24.f;
	EAba AbaAtual() const;
	void EscolherAba(EAba Qual);
	void Rolar(int32 Quanto);
	void RecolherChat();
	/** Por onde sai o que se escreve: perto, grito, grupo ou sussurro. */
	FString Canal = TEXT("perto");
	FString NomeDoSussurro;
	/** O próximo canal que faz sentido agora. */
	void TrocarCanal();
	void SussurrarPara(const FString& Id, const FString& Nome);
	/** De quem esta pessoa aceita sussurro: todos, grupo ou ninguem. */
	FString Sussurros = TEXT("todos");
	void AceitarSussurros(const FString& De);
	/** Abre a linha de escrever assim que o botão do mouse subir. */
	void QuererEscrever() { bQuerEscrever = true; }
	TArray<TSharedPtr<FJsonObject>> Silenciados;
	/** De quem é o nome clicado na conversa; vazio se nenhum. */
	FString FalaAberta, NomeDaFala;
	bool Escrevendo() const { return Escrita.IsValid(); }
	void EscreverNaConversa();
	/** Sem motivo, só silencia; com motivo, denuncia também. */
	void NaoOuvir(const FString& Id, const FString& Motivo);
	/** Com id vazio, só pede a lista. */
	void VoltarAOuvir(const FString& Id);
	// --- as artes e os caminhos (ZonaArtes.cpp) ---
	/** O Calor do mago ou a Voz da sacerdotisa; vazio para quem não tem. */
	TSharedPtr<FJsonObject> Reserva;
	/** Quem você escolheu para curar, clicando na moldura; vazio: quem mais precisa. */
	FString AliadoEscolhido;
	bool EscolherAliado(const FString& Id);
	bool bEscolhendo = false;
	TArray<TSharedPtr<FJsonObject>> Caminhos;
	int32 CaminhoVisto = 0;
	void EscolherCaminho();
	void Acordar(const FString& Caminho);
	void TrocarDePersonagem();
	bool JaAndou(const FString& Caminho) const;
	// --- a estrada e as árvores (ZonaEstrada.cpp) ---
	/** Degrau, nível e quanto falta para o próximo, de 0 a 1. */
	TSharedPtr<FJsonObject> Estrada;
	/** O caminho em que você já clicou uma vez para escolher. */
	FString CaminhoCerto;
	/** Na janela T do Aprendiz: a aba das classes, a classe aberta e qual habilidade dela se lê. */
	bool bNasClasses = false;
	FString ClasseVista;
	int32 HabilidadeVista = 0;
	void VerClasse(const FString& Qual) { ClasseVista = Qual; HabilidadeVista = 0; SomDaTela(TEXT("alvo")); }
	void VerHabilidade(int32 Qual) { HabilidadeVista = Qual; SomDaTela(TEXT("alvo"), 1.15f); }
	void AbrirArvores();
	/** provar ou escolher. Provar "aprendiz" devolve o que foi emprestado. */
	void Trilhar(const FString& Acao, const FString& Caminho);
	// --- os atributos (ZonaEstrada.cpp, HudVoce.cpp) ---
	/** O aviso da classe que se acabou de escolher, até a pessoa ler; vazio se não há. */
	TSharedPtr<FJsonObject> ClasseNova;
	/** Pontos que ela pôs na janela e ainda não confirmou: ficam ali mesmo que ela feche a janela. */
	int32 PontosEm(const FString& Atributo) const { const int32* N = PorConfirmar.Find(Atributo); return N ? *N : 0; }
	int32 PontosPorConfirmar() const;
	/** Põe ou tira, sem passar do que está livre nem do que ela mesma pôs. */
	void MexerNosPontos(const FString& Atributo, int32 Quantos);
	/** Troca o que estava posto, e não confirmado, pela divisão de um jeito de crescer. */
	void UsarSugestao(const TSharedPtr<FJsonObject>& Pontos);
	bool bNosJeitos = false;
	void DesfazerPontos() { PorConfirmar.Empty(); }
	void ConfirmarPontos();
	/** A Mestra devolve todos, por moedas. O primeiro clique só pergunta. */
	void RefazerPontos();
	bool bQuerRefazer = false;
	float QuisRefazerEm = -100.f;
	/** Uma linha a mais no letreiro: os pontos que o nível novo trouxe. */
	FString LetreiroPontos;
	float LetreiroPontosEm = -200.f;
	bool LetreiroTemPontos() const { return !LetreiroPontos.IsEmpty() && LetreiroPontosEm == LetreiroEm; }
	float LetreiroFica() const { return LetreiroTemPontos() ? 6.5f : 4.5f; }
	// --- as janelas de missão (ZonaJanela.cpp) ---
	/** O chamado que se abriu aqui; vazio se não há nenhum. */
	TSharedPtr<FJsonObject> Janela;
	/** Os que você já atendeu e ainda não cumpriu. */
	TArray<TSharedPtr<FJsonObject>> Chamados;
	float JanelaEm = -100.f;
	bool JanelaAberta() const;
	void ResponderJanela(bool bAceitar);
	/** O que se acabou de cumprir. */
	FString CumpridaCabeca, CumpridaTitulo, CumpridaTexto;
	int32 CumpridaMoedas = 0;
	float CumpridaEm = -100.f;
	static constexpr float CumpridaFica = 9.f;
	/** A missão que se acabou de cumprir. Fica por dizer até a pessoa ver: na conversa com a Mestra, ou no meio da tela. */
	struct FFeito
	{
		FString Tarefa, Dito, Sabe, Falta, Letreiro, LetreiroMenor;
		int32 Moedas = 0;
		bool bFim = false, bPorDizer = false;
	};
	FFeito Feito;
	/** Uma janela ou uma bancada cobre o meio da tela. */
	bool TelaOcupada() const;
	// --- a conversa com quem dá missão: a Mestra e Ória (HudMestra.cpp) ---
	/** A guia está ligada: há passo ou oferta, e a pessoa não a recusou. */
	bool TemJornada() const;
	/** O que esta pessoa ("mestra" ou "oria") está oferecendo; vazio se nada. `bRecusada`: já ouviu um não, e só volta ao assunto se lhe perguntarem. */
	TSharedPtr<FJsonObject> OfertaDe(const TCHAR* Quem, bool& bRecusada) const;
	void ResponderOferta(bool bAceitar);
	/** Perguntaram de novo pela oferta recusada; e o que se ouve de quem acabou de levar um não. */
	bool bQuerOferta = false, bRespondendo = false;
	FString DitoDaRecusa;
	/** Dentro da janela da Guilda: a conversa, ou a página dos contratos. */
	bool bNosContratos = false;
	float GuildaEm = -100.f;
	/** O passo da jornada pelo nome dele no servidor: "mestra", "venda"... */
	bool NoPasso(const TCHAR* Qual) const;
	/** E na conversa: segue adiante, volta da página dos contratos, ou se despede. */
	void ContinuarNaConversa();
	/** O passo acabou de mudar, ou vai mudar porque se falou com ela, e o que o mundo diz disso ainda está a caminho. */
	bool RespostaVemAi() const;
	TSharedPtr<FJsonObject> Achado;
	TArray<FVestigio> Vestigios;
	/** O que o Caçador lê no chão (Ler o Rastro), e as armadilhas que ele deixou: só ele as recebe. */
	TArray<FVector> RastroLido, RastroUnico, MinhasArmadilhas;
	FString AvisoDaGuilda, Selos, Dica;
	int32 Dia = 0;
	/** Resposta de /api/grupo: "grupo" (ou nulo) e "convites". */
	TSharedPtr<FJsonObject> MeuGrupo;

	void Usar(int32 Indice);
	/** Começa o golpe comum no alvo; sem alvo, na criatura mais próxima. */
	void Atacar();
	/** Em quem o golpe comum está batendo, pelo servidor; vazio, em ninguém. */
	FString AtacandoId;
	bool bAoAlcance = false;
	void Fechar();
	void AbrirPersonagem();
	void AbrirGuilda();
	void AbrirDiario();
	void AbrirOpcoes();
	// --- outra zona ---
	AMasmorra* Deposito() const { return Masmorra; }
	void IrPara(const FString& Onde);
	void Tocar(const FString& Oque);
	// --- as terras do Andar (ZonaTerras.cpp) ---
	const ATerras* AsTerras() const { return Terras; }
	/** A fornalha ao alcance da mão, acesa ou não. */
	const FForno* Fornalha() const;
	/** E diante dela: acende, ou mostra para onde leva. */
	void NaFornalha();
	/** O veio de ferro ao alcance da picareta. */
	const FVeio* Veio() const;
	/** E diante dele: um golpe. O ferro é do mundo e volta com os dias. */
	void NoVeio();
	void Viajar(const FString& Para);
	// --- o casebre e o conserto (ZonaCasa.cpp) ---
	/** Resposta de /api/casebre. */
	TSharedPtr<FJsonObject> Casa;
	bool NaSoleira() const;
	/** ver, comprar, guardar ou tirar. */
	void NaCasa(const FString& Acao, const FString& Material = FString(), const FString& Raridade = FString(), int32 Quantos = 1);
	void Consertar(int32 Obra);
	bool LaminaPedeConserto() const;
	// --- a casa de leilões, as encomendas e a fundição (ZonaComercio.cpp, HudComercio.cpp) ---
	/** As últimas respostas de /api/leilao, /api/encomenda e /api/fundicao/ver. */
	TSharedPtr<FJsonObject> Leilao, Encomendas, Fundicao;
	/** 0 leilão, 1 encomendas, 2 fundição. */
	int32 AbaDoComercio = 0;
	/** A lâmina que a tela das armas mandou pôr à venda (0 = nenhuma). O vendedor só escolhe a duração e se aceita compre já: o preço é do servidor. */
	int32 ObraParaVender = 0, DiasDoLeilao = 6, PaginaDoLeilao = 0;
	/** Todas as janelas: o que o servidor respondeu (ou recusou) a um pedido da pessoa, e quantos pedidos estão no ar. A tela mostra "aguarde" e a caixa de recusa. */
	FString AvisoDaJanela;
	bool bAvisoRuim = false;
	int32 PedidosDaJanela = 0;
	float AvisoDaJanelaEm = -100.f, EsperandoDesde = 0.f;
	/** Origem: o painel de onde saiu o pedido recusado. A recusa que chega com a janela fechada espera (uma só, a mais nova) e sai na caixa quando esse painel abrir de novo. */
	void AvisarNaJanela(const FString& Texto, bool bRuim, EPainel Origem = EPainel::Nenhum);
	EPainel PainelDoAviso = EPainel::Nenhum;
	/** Frase inteira e legível: o servidor às vezes manda "sem resposta" ou um texto sem ponto. */
	static FString FraseDaJanela(const FString& Motivo);
	static FString SemMotivoTecnico(const FString& Motivo);
	FString FiltroDaPeca, FiltroDaRaridade;          // vazio = todas
	bool bCompreJa = true;
	/** O pedido que se escreve. O piso e o teto do ouro vêm do servidor. */
	FString EncReceita = TEXT("faca"), EncRaridade = TEXT("normal"), EncPara;
	int32 EncNota = 40, EncReagentes = 0, EncOuro = 0, EncPiso = 0, EncTeto = 0;
	void AbrirComercio(int32 Aba = 0);
	void MudarAbaDoComercio(int32 Aba);
	/** ver, lance, comprar, cancelar ou anunciar. */
	void NoLeilao(const FString& Acao, int32 Lote = 0, int32 Valor = 0);
	/** ver, publicar, aceitar, recusar, cancelar ou entregar. */
	void NasEncomendas(const FString& Acao, int32 Id = 0, int32 Obra = 0);
	/** Pergunta ao servidor o ouro mínimo e o máximo do pedido que está sendo escrito. */
	void PrecoDaEncomenda();
	void Fundir(const FString& Produto, int32 Vezes);
	/** A Mestra compra só isto, e não a mochila inteira. */
	void VenderMaterial(const FString& Material, const FString& Raridade, int32 Quantos);
	/** A Guilda compra a peça de lote. */
	void VenderLote(int32 Obra);
	/** Da tela das armas: abre o leilão com esta lâmina esperando a duração. */
	void PorNoLeilao(int32 Obra);
	// --- a informante do Pouso (ZonaInformante.cpp) ---
	/** Resposta de /api/informante. */
	TSharedPtr<FJsonObject> Conversa;
	bool PertoDaInformante() const;
	/** ouvir, comprar ou contar. */
	void NaInformante(const FString& Acao, const FString& Sobre = FString());
	// --- a pedreira e o primeiro Guardião (ZonaGuardiao.cpp) ---
	/** Resposta de /api/pedreira. */
	TSharedPtr<FJsonObject> Bloco;
	const AFundo* Pedreira() const { return Salao; }
	bool NoFundo() const;
	/** Debaixo da terra, em qualquer um dos lugares de lá. */
	bool Embaixo() const;
	bool PertoDaPedreira() const;
	/** ver, elo, nome ou receber. */
	void NaPedreira(const FString& Acao, int32 Obra = 0);
	const ACaravana* NaEstrada() const { return Caravana; }
	bool EventoDaCaravana(const TSharedPtr<FJsonObject>& E);
	// --- o Cavaleiro da Dívida (ZonaCavaleiro.cpp) ---
	const ACavaleiro* Cavaleiro() const { return Devedor; }
	/** De 0 a 1, o quanto a espada já subiu; negativo se não está subindo. */
	float Erguida() const;
	void GuardarOuSacar();
	bool bEmbainhada = false;
	/** Uma fala ou um acontecimento, por alguns segundos, embaixo da tela. */
	FString Fala;
	float FalaEm = -100.f;
	// --- o Cinzal (ZonaCinzal.cpp) ---
	/** O que a pessoa responde à loba: poupar ou terminar. */
	void Decidir(const FString& Oque);
	/** O rastro do Cinzal mais perto que ainda não se examinou; falso se não falta nenhum à vista. */
	bool RastroQueFalta(FVector& Onde) const;
	bool LutandoNoCinzal() const;
	/** Verdadeiro se é um dos rastros da missão, e não um vestígio que se descobre sozinho. */
	static bool EhDoCinzal(const FVestigio& Um);
	/** Tudo o que se usa com E e está perto, na ordem da tecla (ZonaSinais.cpp). */
	void Sinais(TArray<FSinal>& Achados) const;
	/** Sair da masmorra pede um sim: a janela, e a resposta. */
	void PerguntarSeSai();
	/** Está numa das saídas do Depósito ou do salão da pedreira. */
	bool NaSaidaDeBaixo() const;
	void SairDaMasmorra();
	const TArray<FVector>* ContornoDoCinzal(const FVestigio& Um, bool& bRoda) const;
	FString EscolhaDito, EscolhaSabe, EscolhaFalta;
	/** Quem caiu diante da loba acorda na beira do campo, e não na vila. */
	bool bAcordaPerto = false;
	float EscolhaEm = -100.f;
	/** s: as respostas demoram a aparecer, para um clique da luta não decidir. */
	static constexpr float EscolhaEspera = 1.2f;
	// --- a lâmina ---
	void AbrirArmas();
	void AbrirBolsa();
	// --- o mapa (ZonaMapa.cpp) ---
	void AbrirMapa();
	/** Resposta de /api/mapa: visto, lugares e o que se conta da caça. */
	TSharedPtr<FJsonObject> MapaVisto;
	TArray<FRegiao> Regioes;
	/** A bandeira que você mesmo põe no mapa. */
	FVector Bandeira = FVector::ZeroVector;
	bool bBandeira = false;
	/** O nome da região em que você acabou de entrar. */
	FString Letreiro, LetreiroMenor;
	float LetreiroEm = -100.f;
	/** A missão nova, no meio da tela: o nome, o que fazer e desde quando. */
	FString MissaoNome, MissaoFazer;
	float MissaoEm = -100.f;
	static constexpr float MissaoFica = 4.6f;
	/** Quando o anúncio começou: com missão cumprida a contar, ela vem primeiro, e a nova só em MissaoEm. */
	float AnuncioEm = -100.f;
	bool bAnunciaFeito = false, bAnunciaFim = false, bAnunciaNova = false;
	/** Alguém está contra você, ou acabou de ferir. */
	bool EmLuta() const;
	const FRegiao* Regiao(const FString& Id) const;
	/** Esta criatura conta para alguma missão que ainda não terminou? */
	bool Procurada(const FString& Monstro) const;
	/** As regiões que as missões abertas pedem; as que já deram conta não entram. */
	TSet<FString> RegioesDasMissoes() const;
	/** 0 guarda a lâmina e volta à espada comum. */
	void Empunhar(int32 Obra);
	void Engastar(int32 Obra, const FString& Material, const FString& Raridade);
	/** Prende um achado na arma; material vazio tira o que está nela. */
	void PrenderNaArma(int32 Obra, const FString& Material);
	int32 AbaDaBolsa = 0;                  // 0 tudo, 1 armas, 2 materiais, 3 utilidades
	int32 PaginaDaBolsa = 0;
	FString ItemVisto;                     // o item da ficha; vazio, a arma da mão
	// --- grupo (ZonaGrupo.cpp) ---
	void AbrirGrupo();
	/** Acao: convidar (Quem = apelido), aceitar ou recusar (Quem = grupo), sair, ou vazio para só reler. */
	void NoGrupo(const FString& Acao, const FString& Quem);
	/** Entrega uma arma sua a um companheiro do grupo; Obra 0 pede de volta a que ele usa. */
	void Armar(const FString& Quem, int32 Obra);
	/** A janela de escolher a arma está aberta para este companheiro (id público); vazio, fechada. */
	FString ArmandoQuem;
	int32 PaginaDeArmas = 0;
	/** O aliado caído mais perto, ao alcance da mão; nulo se não há. */
	const ACriatura* AliadoCaido(float Alcance) const;
	void Reanimar();
	void VoltarAVila();
	/** Alguém do grupo está de pé na zona: vale esperar. */
	bool TemQuemAjude() const;
	/** Uma preferência mudou: vale já e fica guardada. */
	void OpcoesMudaram();
	const FVestigio* VestigioAoAlcance() const;
	bool PertoDaForja() const;
	bool PertoDaAlquimia() const;
	AAlquimia* Alquimista() const { return Alquimia; }
	AForja* Oficina() const { return Forja; }
	void SomDaTela(FName Nome, float Altura = 1.f);
	void ObraPronta(const FString& Titulo, const TSharedPtr<FJsonObject>& Fim);
	void FrascoPronto(const FString& Titulo, const TSharedPtr<FJsonObject>& Fim);
	/** Guarda o perfil que veio do servidor e anota o fato na conversa. */
	void AtualizarPerfil(const TSharedPtr<FJsonObject>& Novo, const FString& Texto);
	/** aceitar, abandonar, entregar, vender ou vazio para só reler o quadro. */
	void NaGuilda(const FString& Acao, const FString& IdDoPedido);
	bool PertoDaMestra(float Folga = 1.f) const;
	const AMestra* QuemAtende() const { return Mestra; }
	const ARiscaChao* Risca() const { return DoRisca; }
	const AJogador* Voce() const { return Eu; }
	const FString& MeuIdPublico() const { return MeuId; }

	float Agora() const;
	ACriatura* Criatura(const FString& Id) const;
	const TMap<FString, TObjectPtr<ACriatura>>& Todas() const { return Criaturas; }
	const TMap<FString, TObjectPtr<ACriatura>>& Outros() const { return Jogadores; }

	using FResposta = TFunction<void(const TSharedPtr<FJsonObject>&)>;
	using FFalha = TFunction<void(const FString&)>;
	/** POST com a chave do personagem; `Campos` continua o objeto: ',"campo":valor'. */
	/** bDaJanela: conta como pedido da pessoa (véu "Aguarde" e recusa em caixa). Falso para o que o jogo pede sozinho: consulta do grupo, chat, sussurros. */
	void PedirComChave(const FString& Rota, const FString& Campos, FResposta Ok, FFalha Falhou, bool bDaJanela = true);

private:
	void Pedir(const FString& Rota, const FString& Corpo, FResposta Ok, FFalha Falhou, const TCHAR* Verbo = TEXT("POST"));

	void Entrar();
	void CriarPersonagem();
	void EntrarNaZona();
	void Comecar(const TSharedPtr<FJsonObject>& I);
	void SemServidor(const FString& Motivo);
	void Enviar();
	void Receber(const TSharedPtr<FJsonObject>& Retrato);
	void ReceberCriaturas(const TSharedPtr<FJsonObject>& Retrato);
	void ReceberJogadores(const TSharedPtr<FJsonObject>& Retrato);
	void Evento(const TSharedPtr<FJsonObject>& E);
	/** Verdadeiro se o evento era da masmorra. */
	bool EventoDaMasmorra(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	void EscreveuNaConversa(const FText& Texto, ETextCommit::Type Como);
	void FecharEscrita();
	void Dizer(const FString& Dito);
	void Ouvir(const TSharedPtr<FJsonObject>& E);
	TSharedPtr<class SWidget> Escrita;
	void Juntar(const FLinhaDoChat& Nova);
	/** Verdadeiro se o texto era um comando que já se cumpriu. */
	bool Comando(FString& Dito);
	FString SussurroPara, QuemSussurrou, NomeDeQuemSussurrou;
	/** A quem /r responde: decidido quando a linha se abre, e não quando a mensagem sai. */
	FString ResponderA, NomeDeResponder;
	bool bQuerEscrever = false, bVozEscolhida = false;
	float EscreveuEm = -10.f;
	UFigura* FiguraDe(const FString& Id) const;
	AActor* CorpoDe(const FString& Id) const;
	/** O golpe de quem fere de longe viaja; `Ao` espera ele chegar. Falso se esse golpe não viaja. */
	bool DeLonge(const FString& Quem, const FString& Fonte, ACriatura* Atingida, TFunction<void()> Ao);
	/** Faz daqui a tantos segundos; já, se não há o que esperar. */
	void Depois(float Espera, TFunction<void()> Ao);
	/** O som da lâmina no ar, que vem antes da pancada e não com ela. */
	void Zunir(const FString& Fonte, float Contato);
	bool EventoDasArtes(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	bool EventoDaJanela(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	void ReceberJanela(const TSharedPtr<FJsonObject>& R);
	void AbrirCumprida(const FString& Cabeca, const FString& Titulo, const FString& Texto, int32 Moedas);
	/** A janela que acabou de ser respondida, até o servidor saber. */
	FString Respondida;
	bool EventoDaJornada(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	bool EventoDaEstrada(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	void LerBarra(const TArray<TSharedPtr<FJsonObject>>& Habilidades);
	/** Troca os campos de caça pelos da lista do servidor (na entrada e ao cruzar para outro ladrilho). */
	void LerRegioes(const TArray<TSharedPtr<FJsonObject>>& Novas);
	bool EventoDoCavaleiro(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	void ReceberCinzal(const TSharedPtr<FJsonObject>& R);
	// --- o Risca-Chão (ZonaRisca.cpp) ---
	void ReceberUnico(const TSharedPtr<FJsonObject>& R);
	bool EventoDoUnico(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	void AbrirEscolha();
	/** Verdadeiro se o que se quer examinar é do Cinzal. */
	bool ExaminarNoCinzal(const FString& Id);
	bool EventoDoCinzal(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	/** Alguma criatura está para saltar em cima de você. */
	bool VaiSaltar() const;
	bool bEscolhaVista = false;
	/** O que se ouve assim que a tela ficar livre. */
	FString FalaGuardada;
	/** E diante do cavaleiro. Verdadeiro se a tecla era para ele. */
	bool TeclasDoCavaleiro(const APlayerController* C);
	void Falar(const FString& Texto);
	void EventoDoGrupo(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	FString NomeDe(const FString& Id) const;

	void Teclas();
	void Selecionar(const FString& Id);
	void ProximoAlvo();
	void AlvoNoCursor();
	/** A criatura viva neste ponto da tela; vazio, nenhuma. */
	FString CriaturaEm(float X, float Y) const;
	/** Botão direito: segurado, olha em volta; um toque numa criatura, ataca. */
	void BotaoDireito(const APlayerController* C);
	FVector2D OndeApertou = FVector2D::ZeroVector;
	float ApertouEm = -1.f, JaArrastado = 0.f;
	void BuscarPerfil();
	void BuscarMundo();
	void Examinar(const FString& Id);
	void Bater(int32 Vezes);
	void Dicas(float DeltaSeconds);
	void BuscarMapa();
	void OndeVocePisa();
	void AnunciarMissao();
	FString PassoAnunciado;
	/** O passo de agora, pelo nome; a oferta, pela parte. */
	FString NomeDoPasso() const;
	float PassoMudouEm = -100.f;
	bool bMissaoPorAnunciar = false;
	FString RegiaoAtual;
	TMap<FString, float> Anunciada;
	float ProximoMapa = 0.f;

	void Flutuar(const FString& Texto, const FVector& Onde, const FLinearColor& Cor, float Tamanho);
	void Registrar(const FString& Texto, const FLinearColor& Cor, EAba Aba = EAba::Tudo, bool bDetalhe = false);
	FString NomeDaHabilidade(const FString& Id) const;
	void MostrarErro(const FString& Texto);
	/** Verdadeiro enquanto a recusa de um pedido feito de dentro de uma janela é entregue: o erro vai para a caixa da janela, não para a linha solta. */
	bool bErroDeJanela = false;
	EPainel OrigemDoErro = EPainel::Nenhum;
	FVector OndeEsta(const FString& Id) const;
	FString ArquivoDaChave() const;
	ACriatura* Criar(bool bJogador);

	UPROPERTY(Transient) TMap<FString, TObjectPtr<ACriatura>> Criaturas;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<ACriatura>> Jogadores;
	UPROPERTY(Transient) TObjectPtr<AJogador> Eu;
	UPROPERTY(Transient) TObjectPtr<AEfeitos> Efeitos;
	UPROPERTY(Transient) TObjectPtr<AArtes> Artes;
	UPROPERTY(Transient) TObjectPtr<AMestra> Mestra;
	UPROPERTY(Transient) TObjectPtr<AForja> Forja;
	UPROPERTY(Transient) TObjectPtr<AAlquimia> Alquimia;
	UPROPERTY(Transient) TObjectPtr<AMasmorra> Masmorra;
	UPROPERTY(Transient) TObjectPtr<AFundo> Salao;
	UPROPERTY(Transient) TObjectPtr<ACavaleiro> Devedor;
	UPROPERTY(Transient) TObjectPtr<ACinzal> DoCinzal;
	UPROPERTY(Transient) TObjectPtr<ARiscaChao> DoRisca;
	UPROPERTY(Transient) TObjectPtr<ATerras> Terras;
	UPROPERTY(Transient) TObjectPtr<ACaravana> Caravana;
	bool bViajando = false;
	void AcharSoleira(const TSharedPtr<FJsonObject>& Regras);
	bool EventoDaCasa(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	FVector Soleira = FVector::ZeroVector;
	bool bTemSoleira = false;
	TMap<FString, int32> PorConfirmar;
	bool bNaCasa = false, bPerguntando = false, bNaPedreira = false, bNoComercio = false;
	void AbrirFundo(const TSharedPtr<FJsonObject>& I, bool bNoSalao);
	bool EventoDoGuardiao(const FString& Tipo, const TSharedPtr<FJsonObject>& E);
	float BolsaCheiaEm = -100.f;
	/** O que o servidor já sabe: há uma janela aberta, e a pessoa está lendo. Parada, bicho nenhum começa briga com ela. */
	bool bDisseQueLe = false;
	/** Um pedido ao comércio por vez: dois cliques seguidos não publicam duas vezes. Quem chama já escreveu o caminho todo. */
	void NoComercio(const FString& Rota, const FString& Campos, TFunction<void(const TSharedPtr<FJsonObject>&)> Ao);
	/** O pedido que chegou com outro no ar: roda quando o atual acaba, para a aba e a página não ficarem velhas. */
	TFunction<void()> RefazerDoComercio;
	/** Conta ao servidor se a pessoa aceita entrar nas contagens. */
	void Consentir();
	int32 ConsentiuComo = -1;                  // o que o servidor já sabe: -1 nada, 0 não, 1 sim
	float ErgueuEm = -1.f;

	TArray<FString> Fila;
	FString Chave, MeuId, ZonaViva, Lugar = TEXT("campo_aberto");
	bool bTrocando = false;
	double Inicio = 0.0;
	float ProximoEnvio = 0.f, ProximoMundo = 0.f, ProximoGrupo = 0.f;
	FString ConviteVisto;
	int32 Desde = 0, Salto = 0, UltimaNoticia = -1, UltimoTremor = -1;
	bool bEnviando = false, bOcupado = false;
	int32 BatidasQueFaltam = 0;
	float ProximaBatida = 0.f, ProximoBrilho = 0.f, ProximaCentelha = 0.f, DicaHa = 0.f, Caminhado = 0.f;
	/** Por onde você passou há pouco. O servidor sempre responde sobre o passado: se ele vê você num ponto daqui, está tudo certo. */
	struct FPegada { FVector2D Onde; float Quando = 0.f; };
	TArray<FPegada> Rastro;
	bool NoRastro(const FVector2D& Onde) const;
	FVector2D UltimaPosicao = FVector2D(9999.0, 9999.0);
};
