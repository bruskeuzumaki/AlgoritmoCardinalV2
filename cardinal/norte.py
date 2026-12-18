"""O norte: o Cardinal lê as nossas inspirações, veste a pele de quem joga e diz o que falta.

Até aqui ele só olhava o que as pessoas FIZERAM (observatório, conselho). Isto responde antes de haver gente: se eu fosse esta pessoa,
neste momento do jogo, o que eu teria para fazer?
  - INSPIRACOES: os princípios do estudo da história e das obras que seguimos, cada um escrito como uma regra que se pode cobrar.
  - PESSOAS: quem joga, e o que cada uma veio buscar. Ninguém é uma média.
  - PERGUNTAS: o que cada uma pergunta em cada momento, o que se conta no jogo para responder, e quanto seria bastante.
O `inventario` vem de fora, contado no próprio código do jogo (norte.py, na raiz): aqui só se pensa.
Ele não propõe regra, não muda nada e não lê dado de ninguém. As metas (`basta`) são palpites nossos para a primeira temporada: servem para
pôr em ordem o que falta, não para dizer que o jogo está bom.
"""

from __future__ import annotations

from dataclasses import dataclass

MOMENTOS = ("primeira hora", "primeira semana", "primeiro mês", "temporada")
PESO_DO_MOMENTO = {"primeira hora": 4.0, "primeira semana": 3.0, "primeiro mês": 2.0, "temporada": 1.5}      # quem sai na primeira hora não vê o resto


@dataclass(frozen=True)
class Inspiracao:
    id: str
    de_onde: str
    principio: str


INSPIRACOES = (
    Inspiracao("feito_de_todos", "Sword Art Online", "O chefe do Andar é de um exército que se preparou. Um grupo só espia."),
    Inspiracao("segredo_e_regra", "Shangri-La Frontier", "O segredo é regra do mundo, e descobrir vira profissão."),
    Inspiracao("entender_o_ser", "Shangri-La Frontier", "Nível alto não basta: cada ser se vence entendendo."),
    Inspiracao("oficio_e_lenda", "Overgeared", "Quem trabalha com as mãos pode ser a lenda do mundo, tanto quanto quem luta."),
    Inspiracao("mundo_responde", "Overgeared", "O que ninguém atende piora, e o mundo muda por causa disso."),
    Inspiracao("sempre_ha_o_que_fazer", "World of Warcraft", "Em qualquer noite, com qualquer tempo, há uma coisa clara para fazer, e outra depois dela."),
    Inspiracao("terra_de_viagem", "World of Warcraft e Guild Wars 2", "O caminho até o lugar já vale a saída de casa."),
    Inspiracao("historia_nos_objetos", "Dark Souls", "A história mora nos objetos e nos lugares. Quem quer, lê."),
    Inspiracao("escolha_sem_resposta", "The Witcher", "A escolha boa faz largar o controle e andar pela sala."),
    Inspiracao("os_dois_lados_ganham", "Asheron's Call", "Se os jogadores defenderem o monstro, isso também é jogar."),
)
_INSPIRACAO = {i.id: i for i in INSPIRACOES}


@dataclass(frozen=True)
class Pessoa:
    id: str
    quem: str
    busca: str


PESSOAS = (
    Pessoa("chegou", "Quem acabou de chegar", "entender onde está e sentir que escolheu bem"),
    Pessoa("luta", "Quem veio lutar", "desafio que melhora junto com ela"),
    Pessoa("ofício", "Quem veio trabalhar", "ser procurada pelo que sabe fazer"),
    Pessoa("descobre", "Quem veio descobrir", "achar o que ninguém achou"),
    Pessoa("gente", "Quem veio pela companhia", "ter com quem, e motivo para voltar amanhã"),
    Pessoa("história", "Quem veio pela história", "querer saber o que acontece depois"),
    Pessoa("sozinha", "Quem joga sozinho", "ir longe sem depender de companhia"),
    Pessoa("vinte_minutos", "Quem tem vinte minutos por noite", "fechar o jogo tendo feito alguma coisa"),
)
_PESSOA = {p.id: p for p in PESSOAS}


@dataclass(frozen=True)
class Pergunta:
    pessoa: str
    momento: str
    pergunta: str
    conta: str                    # a chave do inventário
    basta: int
    inspiracao: str
    faria: str                    # o primeiro passo


PERGUNTAS = (
    Pergunta("chegou", "primeira hora", "Alguém me diz qual é o meu próximo passo?", "passos_da_jornada", 8, "sempre_ha_o_que_fazer", "uma jornada guiada, do acordar na estrada até a primeira lâmina"),
    Pergunta("chegou", "primeira semana", "Depois da vila, para onde vou?", "passos_da_jornada", 30, "sempre_ha_o_que_fazer", "a jornada do primeiro Andar, lugar por lugar, até a pedreira"),
    Pergunta("luta", "primeira semana", "Encontro bichos diferentes, que pedem coisas diferentes?", "bichos_em_jogo", 12, "entender_o_ser", "cada campo com o seu bicho, e cada bicho com o seu jeito"),
    Pergunta("luta", "primeiro mês", "Há masmorra para a semana, e outra para a semana que vem?", "masmorras_em_jogo", 4, "entender_o_ser", "as masmorras que já existem na simulação, uma por vez"),
    Pergunta("luta", "temporada", "O chefe do Andar pede um mundo inteiro?", "pessoas_no_assalto", 40, "feito_de_todos", "a luta de quarenta, com golpes que só muita gente segura"),
    Pergunta("ofício", "primeira semana", "Há mais de uma coisa para eu fazer com as mãos?", "receitas", 12, "oficio_e_lenda", "mais peças na forja, a começar pela armadura"),
    Pergunta("ofício", "primeiro mês", "Outra pessoa pode comprar o que eu faço?", "mercado_entre_pessoas", 1, "oficio_e_lenda", "abrir aos jogadores o mercado que a simulação já tem"),
    Pergunta("ofício", "temporada", "Há outro ofício, se a forja não for para mim?", "oficios", 3, "oficio_e_lenda", "um segundo ofício de que a forja precise"),
    Pergunta("descobre", "primeira semana", "Há o que achar fora da estrada?", "coisas_a_descobrir", 40, "segredo_e_regra", "vestígios no Andar inteiro: hoje quase todos estão em volta da vila"),
    Pergunta("descobre", "temporada", "Há um segredo que o mundo inteiro ainda não resolveu?", "seres_unicos", 2, "segredo_e_regra", "o segundo dos que juraram"),
    Pergunta("gente", "primeira hora", "Consigo falar com quem está ao meu lado?", "canais_de_conversa", 3, "sempre_ha_o_que_fazer", "conversa por perto e no grupo, já nascendo com filtro, silenciar e denunciar"),
    Pergunta("gente", "primeira semana", "Há um lugar para ser de uma turma?", "companhias", 1, "feito_de_todos", "companhias de jogadores: nome, cofre, e até oito grupos num assalto"),
    Pergunta("história", "primeira semana", "Há uma história que me leva pela mão?", "passos_da_jornada", 30, "historia_nos_objetos", "a jornada do primeiro Andar também é a história dele"),
    Pergunta("história", "primeira semana", "Há gente no mundo com quem conversar?", "gente_que_fala", 12, "historia_nos_objetos", "moradores com nome, rotina e opinião, no Pouso e na vila"),
    Pergunta("história", "primeiro mês", "Alguma escolha minha custou alguma coisa?", "escolhas_com_preco", 6, "escolha_sem_resposta", "pedidos com dois lados, em que os dois têm meia razão"),
    Pergunta("sozinha", "primeira semana", "Há o que fazer hoje sem chamar ninguém?", "pedidos_de_hoje", 10, "sempre_ha_o_que_fazer", "pedidos do dia, escritos a partir do que falta ao mundo"),
    Pergunta("sozinha", "primeiro mês", "Há masmorra em que eu entre só?", "masmorras_para_um", 4, "entender_o_ser", "as masmorras que já existem na simulação, uma por vez, com medida para um"),
    Pergunta("luta", "temporada", "Há um jeito de lutar que seja o meu?", "caminhos", 18, "entender_o_ser", "a segunda leva de classes: Cavaleiro Pesado, Mestre Espadachim e Passo Mudo"),
    Pergunta("gente", "primeiro mês", "O que eu faço muda o que o outro faz?", "combinacoes", 9, "feito_de_todos", "combinações entre caminhos: uma arte que prepara, e a de outra pessoa que aproveita"),
    Pergunta("vinte_minutos", "primeira semana", "O que dá para terminar hoje?", "pedidos_de_hoje", 10, "sempre_ha_o_que_fazer", "pedidos do dia, escritos a partir do que falta ao mundo"),
    Pergunta("vinte_minutos", "primeiro mês", "O mundo aconteceu enquanto eu estava fora?", "acontecimentos", 6, "mundo_responde", "trazer para o jogo a maré e o estouro, que hoje só a simulação vive"),
    Pergunta("gente", "temporada", "O lugar em que eu jogo muda porque estivemos aqui?", "mudancas_para_sempre", 3, "os_dois_lados_ganham", "cada temporada termina com uma coisa no mundo que não volta atrás"),
    Pergunta("descobre", "primeiro mês", "Viajar vale a pena?", "lugares_com_nome", 24, "terra_de_viagem", "um motivo para parar a cada meio minuto de estrada"),
)


@dataclass(frozen=True)
class Resposta:
    pergunta: Pergunta
    ha: int

    @property
    def parte(self) -> float:
        return min(1.0, self.ha / self.pergunta.basta)

    @property
    def falta(self) -> float:
        """O tamanho do buraco: quanto falta, e quão cedo a pessoa esbarra nele."""
        return round((1.0 - self.parte) * PESO_DO_MOMENTO[self.pergunta.momento], 3)


def olhar(inventario: dict[str, int]) -> list[Resposta]:
    """Cada pergunta com o que o jogo tem hoje, do maior buraco ao menor. Uma conta que não veio é um erro de quem contou, não um zero."""
    return sorted((Resposta(p, int(inventario[p.conta])) for p in PERGUNTAS), key=lambda r: (-r.falta, MOMENTOS.index(r.pergunta.momento), r.pergunta.conta))


def por_pessoa(respostas: list[Resposta]) -> dict[str, float]:
    """Quanto do que cada pessoa pergunta já tem resposta, de 0 a 1, com o começo pesando mais."""
    out = {}
    for p in PESSOAS:
        dela = [(r.parte, PESO_DO_MOMENTO[r.pergunta.momento]) for r in respostas if r.pergunta.pessoa == p.id]
        out[p.id] = round(sum(a * b for a, b in dela) / sum(b for _, b in dela), 3)
    return out


def a_fazer(respostas: list[Resposta], quantos: int = 5) -> list[dict[str, object]]:
    """Os próximos passos: o mesmo trabalho que fecha o buraco de várias pessoas vem antes."""
    juntos: dict[str, dict[str, object]] = {}
    for r in respostas:
        if r.falta <= 0:
            continue
        d = juntos.setdefault(r.pergunta.conta, {"conta": r.pergunta.conta, "ha": r.ha, "basta": 0, "falta": 0.0, "faria": r.pergunta.faria, "quem": [], "inspiracao": _INSPIRACAO[r.pergunta.inspiracao]})
        d["basta"] = max(d["basta"], r.pergunta.basta)
        d["falta"] = round(d["falta"] + r.falta, 3)
        if _PESSOA[r.pergunta.pessoa].quem not in d["quem"]:
            d["quem"].append(_PESSOA[r.pergunta.pessoa].quem)
    return sorted(juntos.values(), key=lambda d: (-d["falta"], d["conta"]))[:quantos]
