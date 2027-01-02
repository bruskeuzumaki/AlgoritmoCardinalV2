"""Zona viva: o Campo Aberto como lugar compartilhado, não como duelo.

Várias criaturas do território e vários jogadores ao mesmo tempo, na mesma simulação:
  - as criaturas vagam perto do ponto de origem; entram em combate quando um jogador chega perto (raio cresce com o
    perigo; perigo 0, como o Coelho Chifrudo, é pacífico) ou quando são feridas;
  - cada criatura guarda a AMEAÇA de cada jogador (dano causado; chegar perto conta um pouco) e persegue quem tem
    mais ameaça entre os que estão de pé; a cada terceiro ataque (perigo 0,2 ou mais) prepara um GOLPE PESADO com aviso,
    que Investida (atordoa) ou Martelo de Batalha interrompem; puxada para longe do ponto (COLEIRA), desiste, volta
    e se cura;
  - ao morrer, reaparece depois de RENASCIMENTO s, escolhida de novo no território (o mundo decide quem volta);
  - RECOMPENSA SÓ PARA QUEM PARTICIPOU: cada jogador que causou dano à criatura ganha o seu XP (que cai contra
    monstros fracos para ele) e o seu próprio saque. Estar perto ou no mesmo grupo não basta: sem atalho de nível.

Jogadores usam as regras do combate clássico (`combate_classico.py`). Quem cai fica CAÍDO: sozinho, renasce na
vila em RENASCER_SOZINHO s; com um aliado de grupo de pé na zona, espera até CAIDO_MAX s para ser REANIMADO (canalização
de TEMPO_DE_REANIMAR s a até ALCANCE_DE_REANIMAR m, interrompida se quem reanima anda ou apanha) e pode pedir para
renascer na vila a qualquer momento.

Cada jogador tem um id público (`pid`) curto; o token nunca aparece para os outros. Eventos são públicos (o que todos
veem: dano, abates, criaturas) ou privados (`para`: o abate com a sua recompensa, falhas, o dano que você recebe).

A zona não é reproduzida do zero (pode durar horas): o servidor a avança num passo fixo e aplica cada entrada no seu
instante (ou no instante atual, se chegou um pouco atrasada). O mundo entra por funções que o serviço passa:
`escolher()` (que monstro ocupa um ponto agora), `ao_abater(criatura, pids)` (recompensa de cada participante e um
monstro a menos no território), `grupo_de(pid)` (id do grupo, ou None).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .artes import CALOR_DA_LUTA, CALOR_DO_GOLPE, LASCA_MAIS, LENTO, MAIS_AVISO, PARADO_PARA_TOCAR, SEM_ALVO, TONTO_FERE, Artes, de_gente
from .bestiario import Monstro
from .combate import ARMA_PADRAO, _aplicavel, bonus_da_habilidade, poder_do_monstro
from .combate_classico import (ALCANCE_CORPO, ALCANCE_DO_MONSTRO, FATOR_AUTOMATICO, FATOR_DE_DANO_DO_MONSTRO,
                               FOLGA_DE_MOVIMENTO, PRECISAO_CLASSICA, RECARGA_GLOBAL, REDUCAO_DA_COURACA,
                               TOLERANCIA_NA_CONJURACAO, VELOCIDADE_DA_ARMA, VELOCIDADE_DE_CORRIDA, VELOCIDADE_DO_MONSTRO,
                               recarga_de, tecnica)
from .combate_gestos import DANO_DO_JOGADOR, DANO_DO_MONSTRO, HP_DO_JOGADOR, NORMAL, VIDA_DO_MONSTRO, Combatente, Ritmo
from .constituicao import CONSTITUICAO
from .habilidades import HABILIDADES, Habilidade
from .historia import LEGENDA, dito_do_avanco
from .raridade import indice
from .terreno import Terreno, comprimento, cortar_no_fim

PASSO = 0.05
VAGAR = 1.6                     # m/s passeando
RAIO_DE_VAGAR = 5.0
COLEIRA = 35.0                  # m do ponto de origem
VOLTA = 9.0                     # m/s voltando para casa
RENASCIMENTO = 30.0             # s até um ponto vazio ganhar outra criatura
TEMPO_DO_GOLPE_PESADO = 1.5
FATOR_DO_GOLPE_PESADO = 2.2
INTERROMPEM = ("investida", "martelo_de_batalha", "nota_aguda")
CURA_FORA_DE_COMBATE = 6.0      # vida por segundo, depois de 3 s sem apanhar
RENASCER_SOZINHO = 5.0          # s caído sem aliado de grupo de pé na zona
QUEDAS_MAX = 3                # em luta de chefe, quantas quedas cada pessoa aguenta, seja levantada por aliado, seja renascendo sozinha; a terceira a tira de lá
CAIDO_MAX = 30.0                # s caído esperando reanimação (com aliado)
TEMPO_DE_REANIMAR = 3.0
ALCANCE_DE_REANIMAR = 4.0
VIDA_AO_REANIMAR = 0.4
OUVE_O_GRITO, VEM_AO_GRITO = 22.0, 3      # m, e quantos bichos bravos vêm ver quem gritou
AMEACA_DE_PROXIMIDADE = 1.0     # quem provoca chegando perto começa com um pouco de ameaça
PARADO_PARA_LER = 1.0                    # s sem sair do lugar, com uma janela aberta, para os bichos deixarem a pessoa ler
PONTO_DE_RENASCER = (0.0, -6.0)
INICIO_DO_JOGADOR = (0.0, 0.0)
AREA = (-38.0, 38.0, 16.0, 78.0)   # x0, x1, z0, z1 das criaturas (o campo ao norte da vila)
PONTOS = 9
LIMITE_DO_MAPA = 1000.0      # só o mínimo: quem vale é `ladrilhos.limite_do_mapa()`, que cresce com os ladrilhos que existem
RENDIDAS = ("mancando", "deitada")      # já não luta: não é alvo, não leva dano (cinzal.py)
VISTA_DOS_BICHOS = 130.0        # m: o que cada pessoa recebe no retrato
VISTA_DAS_PESSOAS = 170.0
SONO = 150.0                    # m: bicho sem ninguém por perto não gasta o servidor
MAX_EVENTOS = 600
MAX_ATRASO = 120.0              # s: depois de muito tempo sem ninguém, a zona pula para perto do agora
MAX_JOGADORES = 40
FOLGA_DO_SALTO = 0.5             # s: depois de uma investida, posições de longe de quem não manda "salto" são atrasadas
PERTO_DO_SALTO = 2.5
REFAZER_CAMINHO = 0.6            # s entre uma busca de caminho e outra
SEM_CAMINHO_MAX = 4.0            # s sem conseguir chegar ao alvo até a criatura desistir
MUITO_ACIMA = 2.0                 # bicho com este tanto do poder da pessoa leva a legenda de "muito mais forte"
FOLEGO = 0.7                      # s de corrida que se pode recuperar de uma vez, quando as posições chegam atrasadas
CHANCE_DE_FUGIR = 0.3             # dos bichos que sabem ter medo, quantos tentam fugir quando estão para morrer
VIDA_DE_FUGIR = 0.28
TEMPO_DE_FUGA = 6.0
VELOCIDADE_DE_FUGA = 4.6          # m/s: quem corre atrás alcança, quem deixa ir, deixa
DESVIO_DA_INVESTIDA = 1.35       # a investida contorna obstáculos até este tanto além do alcance


def raio_de_aggro(m: Monstro) -> float:
    return 0.0 if m.perigo <= 0 else 6.0 + 8.0 * m.perigo


def pontos_de_origem(semente: int, n: int = PONTOS, terreno: Optional[Terreno] = None,
                     circulo: Optional[tuple[tuple[float, float], float]] = None, longe_de: tuple = ()) -> list[tuple[float, float]]:
    """Pontos espalhados pelo campo (ou por um círculo dele), a pelo menos 9 m um do outro e em chão livre, com folga em volta."""
    rng = random.Random(semente)
    x0, x1, z0, z1 = AREA
    if circulo is not None:
        (cx, cz), r = circulo
        no_campo = x0 <= cx <= x1 and z0 <= cz <= z1          # perto da vila há um limite; nas terras largas, só o círculo
        x0, x1, z0, z1 = (max(x0, cx - r), min(x1, cx + r), max(z0, cz - r), min(z1, cz + r)) if no_campo else (cx - r, cx + r, cz - r, cz + r)
    pts: list[tuple[float, float]] = []
    tentativas = 0
    while len(pts) < n and tentativas < 5000:
        tentativas += 1
        p = (round(rng.uniform(x0, x1), 2), round(rng.uniform(z0, z1), 2))
        if circulo is not None and math.dist(p, circulo[0]) > circulo[1]:
            continue
        if terreno is not None and not all(terreno.livre((p[0] + a, p[1] + b)) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))):
            continue
        if all(math.dist(p, q) >= 9.0 for q in (*pts, *longe_de)):
            pts.append(p)
    return pts


_NOME_DA_RARIDADE = {"normal": "comum", "incomum": "incomum", "rara": "rara", "epica": "épica", "lendaria": "lendária"}


def _porque_nao_serve(h: Habilidade, arma: Any, calor: float) -> str:
    """O motivo dito de forma que a pessoa saiba o que fazer: qual arma falta, ou quanto calor."""
    arma = arma or ARMA_PADRAO                                # o mesmo que _aplicavel assume sem arma
    if h.exige_obra_propria and not arma.forjada_por_si:
        return f"{h.nome} só funciona com uma arma forjada por você"
    if h.arma_minima is not None and indice(arma.raridade) < indice(h.arma_minima):
        pede = _NOME_DA_RARIDADE.get(h.arma_minima, h.arma_minima)
        tem = _NOME_DA_RARIDADE.get(arma.raridade, arma.raridade)
        return f"{h.nome} pede uma arma {pede} ou melhor na mão (a sua é {tem})"
    return f"{h.nome} pede mais calor da forja ({calor:.0f} de {h.custo_calor:.0f})"



@dataclass
class Criatura:
    id: str
    ponto: tuple[float, float]
    monstro: Optional[Monstro] = None
    patamar: float = 1.0
    errante: bool = False
    pos: tuple[float, float] = (0.0, 0.0)
    vida: float = 0.0
    vida_total: float = 1.0
    estado: str = "morta"            # ociosa | combate | fugindo | voltando | morta
    renasce_em: float = 0.0
    destino: tuple[float, float] = (0.0, 0.0)
    proxima_vagada: float = 0.0
    proximo_ataque: float = 0.0
    ataques: int = 0
    pesado_ate: float = -1.0         # > t: preparando o golpe pesado
    atordoada_ate: float = -1.0
    atordoada_de: str = ""          # quem a deixou tonta: o bônus da combinação é dos outros
    tonta_ate: float = -1.0          # até quando vale o tonto do Guerreiro (a masmorra e o silêncio atordoam por conta própria)
    reunida_ate: float = -1.0        # o bando que a couraça do Guardião reuniu
    reunida_de: str = ""
    ameaca: dict[str, float] = field(default_factory=dict)   # pid -> ameaça
    participantes: set[str] = field(default_factory=set)     # pids que causaram dano nesta vida
    alvo: Optional[str] = None       # pid perseguido
    rota: list[tuple[float, float]] = field(default_factory=list)   # o que falta andar em volta dos obstáculos
    rota_ate: tuple[float, float] = (0.0, 0.0)
    rota_em: float = -99.0
    sem_caminho_desde: float = -1.0
    foge: bool = False               # vai tentar fugir quando estiver para morrer
    foge_ate: float = -1.0
    perseguida_por: set[str] = field(default_factory=set)    # quem ainda a feriu depois que ela fugiu
    surpresa: bool = False           # foi ela quem atacou primeiro
    dono: Optional[str] = None       # só esta pessoa a vê, a fere e é ferida por ela
    cobra: bool = False              # o golpe pesado devolve o que ela recebeu desde o último
    recebido: float = 0.0
    regiao: str = ""                 # o campo de caça a que o ponto dela pertence
    ordem: int = 0                   # qual ponto do campo de caça é o dela, a partir de 0
    lenta_ate: float = -1.0          # o que as artes fazem com ela (artes.py)
    presa_ate: float = -1.0
    marcada_ate: float = -1.0
    marcada_em: float = 0.0
    mao: float = 1.0                 # quanto pesam os golpes dela
    fraca_ate: float = -1.0          # esfriada: bate menos (artes.py, efeito lento)
    fraca_em: float = 0.0
    queima_ate: float = -1.0         # queimando: fere um pouco a cada segundo, em nome de quem a acendeu
    queima_de: str = ""
    queima_valor: float = 0.0
    posto: str = ""                  # rara, nomeada, elite ou chefe (historia.LEGENDA); vazio: uma como as outras
    queima_prox: float = 0.0
    piso: float = 0.0                # a vida dela não passa disto para baixo: quem criou a criatura decide o que vem depois
    trato: Any = None                # quem cuida dela no lugar da zona (cinzal.py): `passo(zona, c)` e `golpe(zona, c, j)`
    oculta_ate: float = -1.0         # sumida: ninguém a vê nem a fere
    deitada_ate: float = -1.0        # deitada por enquanto: não passeia, mas ainda repara em quem chega

    @property
    def viva(self) -> bool:
        return self.estado != "morta"


@dataclass
class Jogador:
    pid: str
    apelido: str
    cb: Combatente
    ritmo: Ritmo = NORMAL
    pos: tuple[float, float] = INICIO_DO_JOGADOR
    desejado: tuple[float, float] = INICIO_DO_JOGADOR
    folego: float = 0.0              # m que ainda pode andar agora: enche com o tempo, gasta andando
    hp: float = HP_DO_JOGADOR
    vida: float = HP_DO_JOGADOR       # a vida cheia: 100, mais a Vitalidade
    calor: float = 0.0
    gcd: float = 0.0
    recargas: dict[str, float] = field(default_factory=dict)
    conj: Optional[dict[str, Any]] = None
    alvo: Optional[str] = None       # criatura selecionada (Tab/clique)
    engajado: Optional[str] = None   # criatura do ataque automático
    atacando: Optional[str] = None   # a que a pessoa mandou atacar: não espera ela revidar, nem a deixa fugir
    prox_auto: float = 0.0
    defesa_ate: float = -1.0
    defesa_vale: float = REDUCAO_DA_COURACA      # quanto do golpe fica nela
    segunda_ate: float = -1.0        # a defesa mais fraca que espera a forte acabar
    segunda_vale: float = 0.0
    caido_ate: float = -1.0          # > t: caído
    ultimo_dano: float = -99.0
    passivo: float = 0.0
    salto: int = 0                   # quantas vezes o servidor mudou o jogador de lugar (investida, renascer)
    salto_em: float = -99.0
    trajeto: list[tuple[float, float]] = field(default_factory=list)   # por onde o último salto passou
    quedas: int = 0                  # vezes que caiu nesta luta de chefe
    fora_da_luta: bool = False       # caiu pela terceira vez: espera o fim lá fora
    derrubado_por: str = ""          # a criatura da última queda
    acorda_onde: Optional[tuple[float, float]] = None      # onde renasce desta vez, se não for no lugar de sempre
    embainhada: bool = False         # a espada está guardada
    lendo: bool = False              # está com uma janela do jogo aberta
    paz: Optional[tuple[float, float]] = None      # onde parou para ler em sossego; nada, se não há paz
    postura: str = ""                # o caminho da pessoa (o preset): o jogo escolhe a guarda por ele; a zona só o repassa
    arma: str = ""                   # a aparência da lâmina (obras.vista); a zona só a repassa

    # --- as artes (artes.py) ---
    reserva: float = 0.0             # o Calor do mago, a Voz da sacerdotisa
    apagado_ate: float = -1.0
    ligeiro_ate: float = -1.0        # a próxima habilidade de conjurar sai na hora
    ultimo_golpe: float = -99.0
    andou_em: float = -99.0
    rumo: float = -math.pi / 2       # para que lado andava
    repique_ate: float = -1.0
    repique_de: str = ""
    repique_vale: float = 0.0
    repique_mostra: float = 0.0
    repique_junta: float = 0.0
    # --- a árvore nova do degrau Normal (A1.2) ---
    jeito: dict[str, float] = field(default_factory=dict)   # nome -> multiplicador, já somado dos jeitos que a pessoa tem
    firme_ate: float = -1.0          # não é derrubada nem empurrada
    ficar_ate: float = -1.0          # não cai abaixo de um fio de vida
    protegido_por: str = ""          # quem toma para si parte do que ela apanha
    protegido_ate: float = -1.0
    protegido_parte: float = 0.0
    protegido_raio: float = 0.0
    escudo_ate: float = -1.0         # o escudo que segura o próximo golpe
    escudo_resta: float = 0.0
    escudo_de: str = ""
    rastro_ate: float = -1.0         # vê no mapa os bichos e os únicos por perto
    rastro_raio: float = 0.0
    lasca_ate: float = -1.0          # escapou com o Passo na hora certa: o próximo golpe pesa mais (a Lasca da Lâmina)
    pedra_gasta: bool = False        # a Pedra da Conta já segurou um empurrão nesta luta
    cura_em: float = -99.0           # a última cura que deu (a represa da sacerdotisa)

    def caido(self, t: float) -> bool:
        return t < self.caido_ate


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _rumo(de, para, passo, parar_a=0.0):
    d = _dist(de, para)
    anda = min(passo, max(0.0, d - parar_a))
    if d < 1e-9 or anda <= 0:
        return de
    return (de[0] + (para[0] - de[0]) * anda / d, de[1] + (para[1] - de[1]) * anda / d)


Escolher = Callable[..., Optional[tuple[Monstro, float, bool]]]           # -> (monstro, patamar, errante) ou None
AoAbater = Callable[[Criatura, list[str]], dict[str, dict[str, Any]]]     # -> {pid: {"xp":..., "drops": [...], ...}}


class ZonaViva(Artes):
    _sempre_velha = False             # o salão do Guardião: ninguém ali sente os atributos

    def __init__(self, zona: str, semente: int, escolher: Escolher, ao_abater: AoAbater,
                 ao_cair: Optional[Callable[[str], None]] = None, grupo_de: Optional[Callable[[str], Optional[str]]] = None,
                 terreno: Optional[Terreno] = None, regioes: tuple = (), por_regiao: int = 3,
                 quantas: Optional[Callable[[str], int]] = None, vazia_sem_regiao: bool = False, vida_do_campo: Optional[dict[str, float]] = None):
        """`regioes` (id, centro, raio): as criaturas nascem nelas, e `escolher` passa a receber o id de uma.
        `quantas(região)`: até onde os pontos dela estão em uso agora, de `por_regiao` que existem; sem isso, todos."""
        self.quantas = quantas
        self.vazia_sem_regiao = vazia_sem_regiao      # ladrilho sem região de caça: ninguém nasce nele (os pontos de origem de sempre são os do vale)
        self.zona = zona
        self.regioes, self.por_regiao = regioes, por_regiao
        self.vida_do_campo = vida_do_campo or {}       # campo -> quanta vida a mais têm os bichos dele (mapa.Regiao.vida)
        self.terreno = terreno
        self.escolher, self.ao_abater, self.ao_cair = escolher, ao_abater, ao_cair
        self.grupo_de = grupo_de or (lambda pid: None)
        self.ao_levantar: Optional[Callable[[str], None]] = None      # quem reanimou alguém
        self.rng = random.Random(semente)
        self.rng_do_medo = random.Random(semente ^ 0x5EED)            # à parte: ter medo não muda o resto do sorteio
        self.fogem = False                                             # o serviço liga no campo
        self.ao_poupar: Optional[Callable[[str], None]] = None         # deixou fugir quem já estava vencido
        self.ao_usar: Optional[Callable[[Jogador, str], Optional[str]]] = None       # None = valeu; senão, o motivo
        self.faro: dict[str, dict[str, float]] = {}                    # pid -> {campo: quanto o raio de lá vale para ela}
        self.mansos: dict[str, set[str]] = {}                          # pid -> bichos que não começam briga com ela
        self.unico: Any = None                                         # o bicho que é um só para todos (risca_chao.py): conta as quedas e diz quem está fora
        self.avisados: set[str] = set()                                # a quem nenhum bicho pega de surpresa
        self.ao_acontecer: Optional[Callable[[str, dict[str, Any]], None]] = None     # quem conta o que as pessoas vivem (a estrada)
        self.palavra_de: Callable[[str], Optional[str]] = lambda pid: None             # com quem esta pessoa tem a palavra dada
        self.ao_passar: Optional[Callable[["ZonaViva"], None]] = None    # o que anda sozinho na zona (a caravana)
        self.armadilhas: list[dict[str, Any]] = []                    # o que ficou no chão: {dono, pos, raio, ate, prende}
        self._contas_da_luta: dict[str, tuple[int, bool]] = {}         # quem saiu no meio de uma luta de chefe: quantas quedas já teve, e se ficou de fora
        self.chaos: list[dict[str, Any]] = []                         # o chão que queima por um tempo: {dono, pos, raio, ate, prox, valor, mult}
        self.t = 0.0
        self.jogadores: dict[str, Jogador] = {}
        self.chegada, self.ponto_de_renascer = INICIO_DO_JOGADOR, PONTO_DE_RENASCER
        self.criaturas = self._criar_criaturas(semente)
        self.eventos: list[dict[str, Any]] = []
        self._prox_evento = 1
        for c in self.criaturas:
            self._povoar(c)

    # --- o que uma masmorra faz diferente ------------------------------------------------------
    def _criar_criaturas(self, semente: int) -> list[Criatura]:
        if self.regioes:
            onde: list[tuple[tuple[float, float], str]] = []
            for k, (rid, centro, raio) in enumerate(self.regioes):
                onde += [(p, rid) for p in pontos_de_origem(semente + k, self.por_regiao, self.terreno, (centro, raio), tuple(q for q, _ in onde))]
            ordem = [sum(1 for _, o in onde[:i] if o == rid) for i, (_, rid) in enumerate(onde)]
            return [Criatura(f"c{i + 1}", p, regiao=rid, ordem=ordem[i]) for i, (p, rid) in enumerate(onde)]
        if self.vazia_sem_regiao:
            return []
        return [Criatura(f"c{i + 1}", p) for i, p in enumerate(pontos_de_origem(semente, terreno=self.terreno))]

    def _raio(self, c: Criatura) -> float:
        return raio_de_aggro(c.monstro)

    def _renascimento(self, c: Criatura) -> float:
        return RENASCIMENTO

    def _golpe_especial(self, c: Criatura, j: Jogador) -> bool:
        """No lugar do golpe pesado; verdadeiro se a zona cuidou dele."""
        return c.trato is not None and c.trato.golpe(self, c, j)

    def _golpe_armado(self, c: Criatura, j: Jogador) -> bool:
        """No lugar de um golpe comum; verdadeiro se a zona o armou, com aviso, e vai cuidar dele quando a hora chegar."""
        return False

    def _raio_para(self, c: Criatura, j: Jogador) -> float:
        """A que distância este bicho repara nesta pessoa. `faro`: o campo em que os bichos a conhecem, e quanto isso muda."""
        if c.monstro is not None and c.monstro.id in self.mansos.get(j.pid, ()):
            return 0.0
        if self._em_paz(j) and (self.unico is None or c.trato is not self.unico):
            return 0.0
        return self._raio(c) * self.faro.get(j.pid, {}).get(c.regiao, 1.0)

    def _em_paz(self, j: Jogador) -> bool:
        return j.paz is not None

    def _conferir_a_paz(self, j: Jogador) -> None:
        """Quem parou para ler, no campo aberto e longe de bicho bravo, lê em sossego: o bicho que passar por ali não começa briga.

        A paz nasce só onde ninguém já repararia na pessoa, e acaba se ela sai do lugar. Por isso não serve para atravessar um campo nem para descansar no meio dele."""
        if not (j.lendo and self.regioes and self.t - j.andou_em >= PARADO_PARA_LER and j.engajado is None and j.conj is None and not self.metido_em_luta(j.pid)):
            j.paz = None
        elif j.paz is not None and _dist(j.pos, j.paz) > 0.5:
            j.paz = None
        elif j.paz is None and not any(c.estado == "ociosa" and c.monstro is not None and _dist(c.pos, j.pos) <= self._raio_para(c, j) for c in self.criaturas):
            j.paz = j.pos

    def _forca(self, c: Criatura) -> float:
        return c.mao

    def usar(self, j: Jogador, oque: str) -> None:
        motivo = self.ao_usar(j, oque) if self.ao_usar is not None else "não há nada assim aqui"
        if motivo:
            self._ev("falhou", para=j.pid, id="usar", motivo=motivo)

    # --- jogadores entram e saem -------------------------------------------------------------
    def entrar(self, pid: str, cb: Combatente, apelido: str = "", ritmo: Ritmo = NORMAL) -> Jogador:
        if len(self.jogadores) >= MAX_JOGADORES and pid not in self.jogadores:
            raise ValueError("a zona está cheia")
        j = Jogador(pid, apelido or pid, cb, ritmo, pos=self.chegada, desejado=self.chegada, calor=cb.calor, hp=cb.vida, vida=cb.vida)
        j.passivo = sum(h.potencia for h in cb.habilidades if not h.ativa and _aplicavel(h, cb.arma, cb.calor))
        self._refazer_jeito(j)
        f = self.caminho(j).folego
        j.reserva = f.comeca if f is not None else 0.0
        j.quedas, j.fora_da_luta = self._contas_da_luta.get(pid, (0, False)) if self._luta_de_chefe() else (0, False)       # sair e voltar não zera a conta
        self.jogadores[pid] = j
        self._ev("chegou", jogador=pid, apelido=j.apelido)
        return j

    # tempos absolutos do relógio da zona: ao mudar de zona, todos andam o mesmo tanto (o que já passou continua passado, o que falta continua faltando)
    _TEMPOS = ("prox_auto", "gcd", "defesa_ate", "segunda_ate", "caido_ate", "ultimo_dano", "salto_em", "apagado_ate", "ligeiro_ate", "ultimo_golpe", "andou_em", "repique_ate",
               "firme_ate", "ficar_ate", "protegido_ate", "escudo_ate", "rastro_ate", "cura_em", "repique_mostra", "lasca_ate")

    def receber(self, j: Jogador, relogio_de_antes: float) -> None:
        """A mesma pessoa, com a vida, as recargas e o resto, vem de outra zona (A2.3b). Quem chama já tirou dela o alvo e a conjuração."""
        if len(self.jogadores) >= MAX_JOGADORES and j.pid not in self.jogadores:
            raise ValueError("a zona está cheia")
        d = self.t - relogio_de_antes
        for k in self._TEMPOS:
            setattr(j, k, getattr(j, k) + d)
        j.recargas = {k: v + d for k, v in j.recargas.items()}
        j.alvo = j.engajado = j.atacando = None
        j.conj, j.trajeto, j.quedas, j.fora_da_luta = None, [], 0, False
        self.jogadores[j.pid] = j
        self._ev("chegou", jogador=j.pid, apelido=j.apelido)

    def mudou(self, pid: str) -> None:
        """A pessoa aprendeu, ou trocou o que leva na mão: o que é dela se refaz sem sair do lugar."""
        j = self.jogadores.get(pid)
        if j is None:
            return
        j.passivo = sum(h.potencia for h in j.cb.habilidades if not h.ativa and _aplicavel(h, j.cb.arma, j.cb.calor))
        self._refazer_jeito(j)
        if j.vida != j.cb.vida:
            j.hp, j.vida = j.hp / j.vida * j.cb.vida, j.cb.vida        # a mesma parte da vida: mudar os pontos não cura nem derruba
        f = self.caminho(j).folego
        j.reserva = 0.0 if f is None else j.reserva or f.comeca

    def sair(self, pid: str) -> Optional[Jogador]:
        j = self.jogadores.pop(pid, None)
        if j is None:
            return None
        for c in self.criaturas:
            c.ameaca.pop(pid, None)
            if c.alvo == pid:
                c.alvo = None
        if self._luta_de_chefe() and (j.quedas or j.fora_da_luta):
            self._contas_da_luta[pid] = (j.quedas, j.fora_da_luta)
        self.armadilhas = [a for a in self.armadilhas if a["dono"] != pid]
        self.chaos = [a for a in self.chaos if a["dono"] != pid]
        self._ev("saiu", jogador=pid)
        return j

    # --- utilidades -------------------------------------------------------------------------
    def _ev(self, tipo: str, para: Optional[str] = None, fora: Optional[list[str]] = None, **k: Any) -> None:
        """`para`: só esse jogador vê; `fora`: todos menos esses (a versão pública de um evento privado)."""
        c = self.criatura(k.get("criatura"), para or k.get("jogador") or k.get("de")) if k.get("criatura") else None      # duas pessoas podem ter cada uma a sua, com o mesmo id
        if c is not None and c.dono is not None and para is None:
            if fora and c.dono in fora:
                return                                     # a versão pública do que só uma pessoa vê
            para, fora = c.dono, None
        e = {"n": self._prox_evento, "t": round(self.t, 3), "tipo": tipo, **k}
        if para is not None:
            e["para"] = para
        if fora:
            e["fora"] = list(fora)
        self.eventos.append(e)
        self._prox_evento += 1
        if self.ao_acontecer is not None:
            self.ao_acontecer(tipo, k)
        if len(self.eventos) > MAX_EVENTOS:
            del self.eventos[: len(self.eventos) - MAX_EVENTOS]

    def criatura(self, cid: Optional[str], pid: Optional[str] = None) -> Optional[Criatura]:
        achadas = [c for c in self.criaturas if c.id == cid]
        return next((c for c in achadas if pid is not None and c.dono == pid), achadas[0] if achadas else None)

    def _M(self, c: Criatura) -> float:
        return poder_do_monstro(c.monstro.perigo, c.patamar)

    def _golpe(self, j: Jogador, c: Criatura) -> float:
        M = self._M(c)
        return DANO_DO_JOGADOR * (p := self._poder(j, c.cobra)) * min(1.0, 1.2 * (p / M) ** 0.7) * (1.0 + c.marcada_em if self.t < c.marcada_ate else 1.0) * self._tonto(j, c) * j.jeito.get("dano", 1.0) * self._fio(j, c)

    def _poder(self, j: Jogador, de_antes: bool) -> float:
        """`de_antes`: lutas medidas com a regra velha da lâmina, de até 8% pela nota (o Guardião da Pedreira e o Cavaleiro da Dívida)."""
        return j.cb.poder * (1.0 + j.cb.tecnica) if de_antes else j.cb.poder

    def _fio(self, j: Jogador, c: Criatura) -> float:
        """O que a peça da mão (obras.fio) e o atributo principal somam ao golpe. Só ao golpe: quem apanha continua apanhando igual."""
        return 1.0 if c.cobra else j.cb.fio * j.cb.golpe

    # As lutas medidas com a regra velha (o Guardião da Pedreira e o Cavaleiro da Dívida) não sentem os atributos: o golpe fica de fora em `_fio`,
    # e quem tem mais vida apanha e se cura na mesma proporção. Mudar isto pede medir a luta inteira.
    def _regra_velha(self, j: Jogador) -> bool:
        return self._sempre_velha or any(c.cobra and c.dono == j.pid and c.viva for c in self.criaturas)

    def _medida(self, j: Jogador, velha: bool) -> float:
        """Quanto vale, na vida desta pessoa, um ponto das lutas medidas com 100."""
        return j.vida / HP_DO_JOGADOR if velha else 1.0

    def _tonto(self, j: Jogador, c: Criatura) -> float:
        """O bicho que a investida do Guerreiro deixou tonto apanha mais de quem não foi o Guerreiro."""
        if self.t < c.tonta_ate and not c.monstro.chefe and c.atordoada_de != j.pid:
            return 1.0 + TONTO_FERE
        return 1.0

    def _povoar(self, c: Criatura) -> None:
        vago = self.quantas is not None and c.regiao != "" and c.ordem >= self.quantas(c.regiao)
        esc = None if vago else self.escolher(c.regiao) if self.regioes else self.escolher()
        if esc is None:
            c.monstro = None                  # ponto vazio: nem o corpo do último fica
            c.estado, c.renasce_em = "morta", self.t + RENASCIMENTO
            return
        self._vestir_criatura(c, *esc)

    def _vida_de(self, c: Criatura) -> float:
        return VIDA_DO_MONSTRO * self._M(c) * (1.0 if c.dono is not None else self.vida_do_campo.get(c.regiao, 1.0))      # o encontro de uma pessoa só tem a medida dele

    def _vestir_criatura(self, c: Criatura, monstro: Monstro, patamar: float, errante: bool) -> None:
        c.monstro, c.patamar, c.errante = monstro, patamar, errante
        c.vida_total = self._vida_de(c)
        c.vida = c.vida_total
        c.pos = c.destino = c.ponto
        c.estado = "ociosa"
        c.ataques, c.pesado_ate, c.atordoada_ate = 0, -1.0, -1.0
        c.reunida_ate, c.atordoada_de, c.reunida_de, c.tonta_ate = -1.0, "", "", -1.0
        c.ameaca, c.participantes, c.alvo = {}, set(), None
        c.rota, c.rota_em, c.sem_caminho_desde = [], -99.0, -1.0
        c.lenta_ate = c.presa_ate = c.marcada_ate = c.fraca_ate = c.queima_ate = -1.0
        c.queima_de = ""
        c.proxima_vagada = self.t + self.rng.uniform(1.0, 4.0)
        c.foge = self.fogem and 0.0 < monstro.perigo <= 0.35 and self.rng_do_medo.random() < CHANCE_DE_FUGIR
        c.perseguida_por, c.surpresa, c.recebido = set(), False, 0.0
        self._ev("apareceu", para=c.dono, criatura=c.id, monstro=c.monstro.id)

    def _de_pe(self, pid: Optional[str]) -> Optional[Jogador]:
        j = self.jogadores.get(pid) if pid else None
        return j if j is not None and not j.caido(self.t) else None

    def em_combate(self, pid: str) -> bool:
        return any(c.estado == "combate" and c.alvo == pid for c in self.criaturas)

    def metido_em_luta(self, pid: str) -> bool:
        """Mais do que `em_combate`: também quem já feriu ou provocou o bicho que agora ataca outra pessoa."""
        return any(c.estado == "combate" and (c.alvo == pid or pid in c.ameaca or pid in c.participantes) for c in self.criaturas)

    def _aliados(self, pid: str) -> list[Jogador]:
        g = self.grupo_de(pid)
        if g is None:
            return []
        return [o for o in self.jogadores.values() if o.pid != pid and self.grupo_de(o.pid) == g]

    # --- entradas (de um jogador) ---------------------------------------------------------------
    def aplicar(self, pid: str, e: dict[str, Any]) -> None:
        j = self.jogadores.get(pid)
        if j is None:
            return
        if e["tipo"] == "posicao":
            p = (e["x"], e["z"])
            salto = e.get("salto")
            # posição de antes da investida que chegou depois dela: obedecer levaria o jogador de volta
            if salto is not None and salto != j.salto:
                return
            if salto is None and self.t < j.salto_em + FOLGA_DO_SALTO and _dist(p, j.pos) > PERTO_DO_SALTO:
                return
            j.desejado = p
        elif e["tipo"] == "janela":
            j.lendo = e["aberta"]
        elif e["tipo"] == "alvo":
            c = self._alvo_de(j, e.get("id"))
            j.alvo = c.id if c is not None and c.viva else None
            if j.engajado and j.alvo and c.estado == "combate" and pid in c.ameaca:
                j.engajado = c.id                                 # quem já luta e escolhe outro dos que o atacam passa a bater nele
        elif e["tipo"] == "atacar":
            self._atacar(j, e.get("alvo"))
        elif e["tipo"] == "arma":
            j.embainhada = e["guardada"]
            if e["guardada"]:
                j.engajado = None
        elif e["tipo"] == "cancelar":
            if j.conj is not None:
                self._ev("interrompida", para=pid, id=j.conj["id"], motivo="cancelada")
                j.conj = None
        elif e["tipo"] == "habilidade":
            self._tentar(j, HABILIDADES[e["id"]], e.get("alvo") or j.alvo)
        elif e["tipo"] == "reanimar":
            self._tentar_reanimar(j, e.get("alvo"))
        elif e["tipo"] == "usar":
            self.usar(j, e["id"])
        elif e["tipo"] == "renascer":
            if j.caido(self.t):
                self._renascer(j)

    def _atacar(self, j: Jogador, alvo_id: Optional[str]) -> None:
        """A ordem de atacar, sem gastar habilidade: saca a arma, e os golpes comuns saem assim que o alvo estiver ao alcance."""
        c = self._alvo_de(j, alvo_id)
        motivo = "você caiu" if j.caido(self.t) else "nenhum alvo" if c is None or not c.viva or c.estado == "voltando" else None
        if motivo:
            self._ev("falhou", para=j.pid, id="atacar", motivo=motivo)
            return
        j.embainhada = False
        j.alvo = j.engajado = j.atacando = c.id

    def _alcance_comum(self, j: Jogador) -> float:
        toque = self.caminho(j).toque
        return toque.alcance * j.jeito.get("alcance", 1.0) if toque else ALCANCE_CORPO

    def _tentar(self, j: Jogador, h: Habilidade, alvo_id: Optional[str]) -> None:
        tc = tecnica(h)
        c = self._alvo_de(j, alvo_id)
        motivo = None
        precisa_alvo = tc.efeito not in SEM_ALVO and not de_gente(tc)
        if j.caido(self.t):
            motivo = "você caiu"
        elif precisa_alvo and (c is None or not c.viva or c.estado == "voltando"):
            motivo = "nenhum alvo"
        elif precisa_alvo and self.t < c.oculta_ate:
            motivo = "sumiu na cinza"
        elif j.conj is not None:
            motivo = "já está conjurando"
        elif self.t + 1e-9 < j.gcd:
            motivo = "ainda não está pronto"
        elif self.t + 1e-9 < j.recargas.get(h.id, 0.0):
            motivo = "em recarga"
        elif not _aplicavel(h, j.cb.arma, j.calor):
            motivo = _porque_nao_serve(h, j.cb.arma, j.calor)
        elif precisa_alvo and _dist(j.pos, c.pos) > self._alcance_de(j, tc):
            motivo = "fora de alcance"
        elif precisa_alvo and _dist(j.pos, c.pos) < tc.alcance_min:
            motivo = "perto demais"
        elif tc.efeito == "investida" and self._rota_da_investida(j, c, tc.alcance_max) is None:
            motivo = "sem caminho até o alvo"
        else:
            motivo = self._arte_recusada(j, h, tc, c if precisa_alvo else None, alvo_id)
        if motivo:
            self._ev("falhou", para=j.pid, id=h.id, motivo=motivo)
            return
        j.gcd = self.t + RECARGA_GLOBAL
        j.embainhada = False
        j.calor -= h.custo_calor
        j.recargas[h.id] = self.t + (tc.recarga if self._regra_velha(j) else recarga_de(j.cb, h, tc))
        if precisa_alvo:
            j.engajado = c.id
            if not tc.a_distancia:
                self._provocar(c, j.pid, 0.0)                     # de longe, o bicho só repara quando é atingido
        conj = {"id": h.id, "alvo": c.id if precisa_alvo else alvo_id if de_gente(tc) else None, "inicio": round(self.t, 3),
                "fim": round(self.t + tc.conjuracao, 3), "de": j.pos}
        if precisa_alvo:
            conj["surpresa"] = c.estado == "ociosa"
            if tc.efeito == "area":
                conj["pos"] = c.pos                               # onde ele estava quando o chão se marcou
        if tc.conjuracao > 0 and self.t >= j.ligeiro_ate:
            j.conj = conj
            self._ev("conjurando", jogador=j.pid, id=h.id, fim=conj["fim"], **({"pos": [round(x, 2) for x in c.pos], "raio": round(self._raio_de(j, tc), 2)} if tc.raio and c is not None and precisa_alvo else {}))
        else:
            if tc.conjuracao > 0:
                j.ligeiro_ate = -1.0
            self._efeito(j, h, c if precisa_alvo else None, conj)

    def _tentar_reanimar(self, j: Jogador, alvo_pid: Optional[str]) -> None:
        o = self.jogadores.get(alvo_pid) if alvo_pid else None
        motivo = None
        if j.caido(self.t):
            motivo = "você caiu"
        elif o is None or not o.caido(self.t):
            motivo = "não há ninguém caído para levantar"
        elif o not in self._aliados(j.pid):
            motivo = "só dá para levantar alguém do seu grupo"
        elif _dist(j.pos, o.pos) > ALCANCE_DE_REANIMAR:
            motivo = "chegue mais perto para levantar"
        elif j.conj is not None:
            motivo = "já está conjurando"
        elif not self._levantavel(o):
            motivo = "não dá mais para levantar essa pessoa nesta luta"
        if motivo:
            self._ev("falhou", para=j.pid, id="reanimar", motivo=motivo)
            return
        j.conj = {"id": "reanimar", "alvo": o.pid, "inicio": round(self.t, 3), "fim": round(self.t + self._tempo_de_reanimar(j.pid, o.pid), 3),
                  "de": j.pos}
        self._ev("reanimando", jogador=j.pid, alvo=o.pid, fim=j.conj["fim"])

    # --- três quedas por pessoa em luta de chefe (A1.4, decisão do autor, 20/12/2026) ------------------------------
    def _luta_de_chefe(self) -> bool:
        """Há uma luta de chefe de masmorra ou de Andar em curso? O campo aberto nunca: bicho de campo não conta."""
        return False

    def _limite_da_luta(self) -> Optional[float]:
        """Até que z quem ficou de fora da luta pode andar enquanto ela dura. Sem limite, ninguém fica de fora."""
        return None

    def _fora_do_limite(self, j: Jogador, para: tuple[float, float]) -> bool:
        """Quem ficou de fora da luta não entra nela nem por investida, passo ou recuo."""
        lim = self._limite_da_luta()
        return j.fora_da_luta and lim is not None and self._luta_de_chefe() and para[1] > lim

    def _levantavel(self, o: Jogador) -> bool:
        return not (self._luta_de_chefe() and o.fora_da_luta) and not (self.unico is not None and self.unico.fora(o.pid))

    def _posto(self, c: Criatura, j: Jogador) -> str:
        """O que esta criatura é, se não é como as outras: rara (uma só no mundo), nomeada, elite ou chefe. Ou só forte demais para esta pessoa."""
        if c.monstro is None:
            return ""
        if c.posto or c.monstro.chefe:
            return c.posto or "chefe"
        return "forte" if self._M(c) >= MUITO_ACIMA * j.cb.poder else ""

    def _restam(self, o: Jogador) -> Optional[int]:
        return max(0, QUEDAS_MAX - 1 - o.quedas) if self._luta_de_chefe() else self.unico.restam(o.pid) if self.unico is not None and self.unico.por_perto(o.pos) else None

    def _erguer(self, quem: Jogador, o: Jogador, hp: float) -> None:
        """A única porta de levantar alguém: a mão de um aliado e o Chamar de Volta passam por aqui. Quem conta é a queda (`_sofrer`), não a volta."""
        o.caido_ate, o.hp, o.ultimo_dano, o.acorda_onde = -1.0, hp, self.t, None
        self._ev("reanimado", jogador=o.pid, por=quem.pid, **({} if self._restam(o) is None else {"restam": self._restam(o)}))
        if self.ao_levantar is not None:
            self.ao_levantar(quem.pid)

    def _contar_a_luta(self) -> None:
        """Acabou a luta (o chefe caiu, ou todos saíram): a conta zera, e quem esperava lá fora volta a andar."""
        if self._luta_de_chefe():
            lim = self._limite_da_luta()
            if lim is not None:
                for j in self.jogadores.values():
                    if j.fora_da_luta and j.desejado[1] > lim:
                        j.desejado = (j.desejado[0], lim)
            return
        self._contas_da_luta.clear()
        for j in self.jogadores.values():
            j.quedas, j.fora_da_luta = 0, False

    def _tempo_de_reanimar(self, pid: str, caido: str) -> float:
        return TEMPO_DE_REANIMAR * (0.5 if self.palavra_de(pid) == caido else 1.0)

    def _alvo_de(self, j: Jogador, cid: Optional[str]) -> Optional[Criatura]:
        c = self.criatura(cid, j.pid)
        return c if c is not None and c.dono in (None, j.pid) and c.estado not in RENDIDAS else None

    def _provocar(self, c: Criatura, pid: str, ameaca: float) -> None:
        c.ameaca[pid] = c.ameaca.get(pid, 0.0) + ameaca
        if c.estado == "ociosa":
            c.estado = "combate"
            c.proximo_ataque = self.t + 1.0
            self._ev("aggro", para=pid, criatura=c.id, jogador=pid, dito=dito_do_avanco(c.monstro.id, c.monstro.nome, int(self.t)) if c.monstro is not None else "")
        self._escolher_alvo(c)

    def gritar(self, pid: str) -> None:
        """Um grito chama quem já era bravo e estava por perto. Vêm atrás de quem gritou, e de mais ninguém."""
        j = self._de_pe(pid)
        if j is None:
            return                                                # quem está no chão pode pedir socorro em paz
        ouvem = sorted((_dist(c.pos, j.pos), c.id, c) for c in self.criaturas
                       if c.estado == "ociosa" and c.monstro is not None and self._raio_para(c, j) > 0 and c.dono in (None, pid)
                       and _dist(c.pos, j.pos) <= OUVE_O_GRITO and _dist(c.ponto, j.pos) <= COLEIRA and self._voz_passa(c, j))
        for _, _, c in ouvem[:VEM_AO_GRITO]:
            self._provocar(c, pid, AMEACA_DE_PROXIMIDADE)

    def _voz_passa(self, c: Criatura, j: Jogador) -> bool:
        return True

    def _escolher_alvo(self, c: Criatura) -> None:
        candidatos = [(a, pid) for pid, a in c.ameaca.items() if self._de_pe(pid) is not None]
        novo = max(candidatos)[1] if candidatos else None
        if novo != c.alvo:
            c.alvo = novo
            if novo is not None:
                self._ev("alvo_da_criatura", criatura=c.id, jogador=novo)

    def _defender(self, j: Jogador, ate: float, vale: float) -> None:
        """Duas defesas não se somam nem se estragam: vale a mais forte, e a outra fica com o tempo que lhe sobrar."""
        if self.t < j.defesa_ate and j.defesa_vale > vale:
            j.segunda_ate, j.segunda_vale = ate, vale
            return
        if self.t < j.defesa_ate and j.defesa_ate > ate:
            j.segunda_ate, j.segunda_vale = j.defesa_ate, j.defesa_vale
        j.defesa_ate, j.defesa_vale = ate, vale

    def _efeito(self, j: Jogador, h: Habilidade, c: Optional[Criatura], conj: Optional[dict[str, Any]] = None) -> None:
        if self._arte(j, h, c, conj or {}):
            return
        tc = tecnica(h)
        teto = 1.0 + 3.0 * (CONSTITUICAO.habilidade_potencia_max - 1.0)
        mult = min(teto, 1.0 + 3.0 * bonus_da_habilidade(h, j.cb.arma, PRECISAO_CLASSICA))
        if tc.efeito == "defesa":
            self._defender(j, self.t + tc.duracao, REDUCAO_DA_COURACA)
            self.reunir_o_bando(j, tc.duracao)
            aqui = [round(x, 2) for x in j.pos]
            self._ev("arte", id=h.id, jogador=j.pid, de=aqui, pos=aqui, raio=0.0)          # quem está perto vê a pessoa se fechar
            self._ev("efeito", para=j.pid, jogador=j.pid, id=h.id, ate=round(self.t + tc.duracao, 3))
            return
        if c is None or not c.viva:
            return
        if tc.efeito == "investida":
            rota = self._rota_da_investida(j, c, tc.alcance_max) or [j.pos, c.pos]
            rota = cortar_no_fim(rota, max(0.0, 1.8 - _dist(rota[-1], c.pos)))
            self._levar(j, rota[-1], rota)
            c.tonta_ate = self.t + tc.duracao
            c.atordoada_ate = max(c.atordoada_ate, c.tonta_ate)      # nunca encurta o que já o segurava: o chefe de braços erguidos não sai do lugar
            c.atordoada_de = j.pid
        if c.pesado_ate > self.t and (tc.efeito == "investida" or h.id in INTERROMPEM or h.id == "golpe_firme" and "mao_de_guerreiro" in j.cb.heranca):
            c.pesado_ate, c.recebido = -1.0, 0.0
            self._ev("interrompeu", criatura=c.id, id=h.id, jogador=j.pid)
        self._ferir(j, c, self._golpe(j, c) * mult, h.id)

    def _ferir(self, j: Jogador, c: Criatura, valor: float, fonte: str, em_tique: bool = False) -> None:
        """`em_tique`: a queima e o chão que queima. Ferem aos poucos, e não contam como golpe."""
        if c.estado in RENDIDAS or self.t < c.oculta_ate:
            return
        if self.unico is not None and c.trato is self.unico:
            if self.unico.fora(j.pid):
                return                                                # caiu três vezes: esta luta já não é dela
            if not self.unico.alcanca(j.pos):
                if not em_tique:
                    self._ev("falhou", para=j.pid, id=fonte, motivo="daqui o golpe não pega nele: chegue mais perto")
                return
            self.unico.feriu(j.pid, valor)
        if self.t < j.lasca_ate and not em_tique and not (c.cobra or self._sempre_velha):
            valor *= 1.0 + LASCA_MAIS
            j.lasca_ate = -1.0
            self._ev("lasca", para=j.pid, jogador=j.pid, criatura=c.id)
        c.vida = max(c.piso, c.vida - valor) if c.piso else c.vida - valor
        c.recebido += valor
        j.ultimo_golpe = self.t
        if c.estado == "fugindo":
            c.perseguida_por.add(j.pid)
        self._provocar(c, j.pid, valor)
        if c.foge and c.estado == "combate" and 0 < c.vida <= VIDA_DE_FUGIR * c.vida_total:
            c.estado, c.foge, c.foge_ate, c.pesado_ate = "fugindo", False, self.t + TEMPO_DE_FUGA, -1.0
            self._ev("fugiu", criatura=c.id)
            for o in self.jogadores.values():
                if o.atacando == c.id:
                    o.atacando = None                             # quem quiser ir atrás precisa mandar de novo: deixar ir é uma escolha
        c.participantes.add(j.pid)
        self._ev("dano", criatura=c.id, fonte=fonte, valor=round(valor, 1), de=j.pid)
        if c.vida <= 0:
            c.estado, c.renasce_em = "morta", self.t + self._renascimento(c)
            pids = sorted(p for p in c.participantes if p in self.jogadores)
            recompensas = self.ao_abater(c, pids)
            base = {"criatura": c.id, "monstro": c.monstro.id, "nome": c.monstro.nome, "participantes": pids,
                    "errante": c.errante}
            for pid in pids:      # quem participou: o abate com a SUA recompensa
                self._ev("abateu", para=pid, **base, **recompensas.get(pid, {}))
            self._ev("abatida", fora=pids, **base)       # quem só viu
            for o in self.jogadores.values():
                if o.engajado == c.id:
                    o.engajado = None
                if o.alvo == c.id:
                    o.alvo = None

    # --- o tempo --------------------------------------------------------------------------------
    def avancar(self, ate: float) -> None:
        if ate - self.t > MAX_ATRASO:
            self.t = ate - MAX_ATRASO
        while self.t + PASSO <= ate + 1e-9:
            self.t = round(self.t + PASSO, 6)
            self._passo()

    def _rota_da_investida(self, j: Jogador, c: Criatura, alcance: float) -> Optional[list[tuple[float, float]]]:
        """Em linha reta se der; senão contornando, desde que o desvio seja curto."""
        if self.terreno is None:
            return [j.pos, c.pos]
        rota = self.terreno.caminho(j.pos, c.pos)
        return rota if rota is not None and comprimento(rota) <= alcance * DESVIO_DA_INVESTIDA else None

    def _levar(self, j: Jogador, para: tuple[float, float], trajeto: Optional[list[tuple[float, float]]] = None) -> None:
        """O servidor muda o jogador de lugar; o que ele mandou antes de saber disso não vale mais."""
        j.pos = j.desejado = para
        j.folego = 0.0
        j.salto += 1
        j.salto_em = self.t
        j.trajeto = trajeto or []

    def _renascer(self, j: Jogador) -> None:
        j.caido_ate = -1.0
        j.hp = j.vida
        j.escudo_ate = j.ficar_ate = j.protegido_ate = -1.0
        onde, j.acorda_onde = j.acorda_onde or self.ponto_de_renascer, None
        self._levar(j, onde)
        self._ev("renasceu", para=j.pid, jogador=j.pid)
        self._ev("jogador_renasceu", fora=[j.pid], jogador=j.pid)

    def _passo(self) -> None:
        t = self.t
        if self.ao_passar is not None:
            self.ao_passar(self)
        self._contar_a_luta()
        for j in self.jogadores.values():
            if j.caido_ate > 0 and t >= j.caido_ate:
                self._renascer(j)
            if j.caido(t):
                continue
            # a média nunca passa da velocidade máxima, mas um atraso da rede ou do servidor se recupera na hora
            v = VELOCIDADE_DE_CORRIDA * FOLGA_DE_MOVIMENTO * j.jeito.get("corre", 1.0)
            j.folego = min(v * FOLEGO, j.folego + v * PASSO)
            antes, j.pos = j.pos, _rumo(j.pos, j.desejado, j.folego)
            andou = _dist(antes, j.pos)
            j.folego -= andou
            if andou > 0.02:
                j.andou_em, j.rumo = t, math.atan2(j.pos[1] - antes[1], j.pos[0] - antes[0])
            self._conferir_a_paz(j)
            self._passar_as_artes(j, PASSO)
            if t - j.ultimo_dano > 3.0 and not self.em_combate(j.pid) and j.hp < j.vida:
                j.hp = min(j.vida, j.hp + CURA_FORA_DE_COMBATE * self._medida(j, True) * PASSO)        # quem tem mais vida não espera mais para seguir
        self._passar_o_que_fica()
        for c in self.criaturas:
            self._passo_da_criatura(c)
        for j in list(self.jogadores.values()):
            if j.caido(t):
                continue
            self._passo_do_jogador(j)

    def _passo_do_jogador(self, j: Jogador) -> None:
        t = self.t
        if j.conj is not None:
            if _dist(j.pos, j.conj["de"]) > TOLERANCIA_NA_CONJURACAO:
                self._ev("interrompida", para=j.pid, id=j.conj["id"], motivo="você se moveu")
                j.conj = None
            elif t + 1e-9 >= j.conj["fim"]:
                conj, j.conj = j.conj, None
                if conj["id"] == "reanimar":
                    o = self.jogadores.get(conj["alvo"])
                    if o is not None and o.caido(t) and _dist(j.pos, o.pos) <= ALCANCE_DE_REANIMAR + 0.5 and self._levantavel(o):
                        self._erguer(j, o, o.vida * VIDA_AO_REANIMAR)
                    else:
                        self._ev("falhou", para=j.pid, id="reanimar", motivo="não deu para levantar")
                else:
                    h = HABILIDADES[conj["id"]]
                    alvo = self._alvo_de(j, conj["alvo"])
                    tc = tecnica(h)
                    if tc.efeito in SEM_ALVO or de_gente(tc):
                        self._efeito(j, h, None, conj)
                    elif alvo is None or not alvo.viva:
                        self._ev("falhou", para=j.pid, id=h.id, motivo="nenhum alvo")
                    elif _dist(j.pos, alvo.pos) > self._alcance_de(j, tc) + (tc.raio or 0.0) + (4.0 if tc.a_distancia else 0.0):
                        self._ev("falhou", para=j.pid, id=h.id, motivo="fora de alcance")
                    else:
                        self._efeito(j, h, alvo, conj)
        alvo = self._alvo_de(j, j.engajado)
        toque = self.caminho(j).toque
        if (j.conj is None and not j.embainhada and alvo is not None and t >= j.prox_auto
                and (alvo.estado == "combate" or (alvo.estado in ("ociosa", "fugindo") and j.atacando == alvo.id))
                and _dist(j.pos, alvo.pos) <= self._alcance_comum(j)):
            if toque is None:
                self._ferir(j, alvo, self._golpe(j, alvo) * FATOR_AUTOMATICO * (1.0 + j.passivo) * j.jeito.get("dano_um", 1.0), "automatico")
                if j.cb.heranca and j.cb.arma is not None and j.cb.arma.forjada_por_si:
                    j.calor = max(j.calor, min(CALOR_DA_LUTA, j.calor + CALOR_DO_GOLPE))      # a obra se lembra do fogo
                j.prox_auto = self._desde(j) + VELOCIDADE_DA_ARMA / self._depressa(j)
            elif t - j.andou_em >= PARADO_PARA_TOCAR and self._longe_ve(j.pos, alvo.pos):
                j.prox_auto = self._desde(j) + toque.cada / self._depressa(j)
                self._ganhar(j, toque.ganha)
                self._ferir(j, alvo, self._golpe(j, alvo) * toque.forca * (1.0 + j.passivo) * j.jeito.get("dano_um", 1.0), "automatico")

    def _desde(self, j: Jogador) -> float:
        """De onde se conta o próximo golpe comum: da hora em que este devia ter saído, e não do passo da zona em que saiu.
        Sem isso todo intervalo subia para o múltiplo seguinte de PASSO, e os primeiros pontos de Destreza não mudavam nada."""
        return j.prox_auto if 0.0 <= self.t - j.prox_auto < PASSO else self.t

    def _depressa(self, j: Jogador) -> float:
        """Quanto mais rápido sai o golpe comum: o jeito do nível 7 e a Destreza."""
        return j.jeito.get("ritmo", 1.0) * (1.0 if self._regra_velha(j) else j.cb.mao)

    def _andar(self, c: Criatura, para: tuple[float, float], passo: float, parar_a: float = 0.0) -> bool:
        """Um passo até `para`, contornando o que estiver no meio. Falso se não há passagem."""
        ter = self.terreno
        if ter is None or _dist(c.pos, para) <= parar_a or ter.reta(c.pos, para):
            c.rota = []
            c.pos = _rumo(c.pos, para, passo, parar_a)
            return True
        velha = self.t - c.rota_em >= REFAZER_CAMINHO
        if velha and (not c.rota or _dist(c.rota_ate, para) > 0.8):
            c.rota_em, c.rota_ate = self.t, para
            c.rota = (ter.caminho(c.pos, para) or [])[1:]
        if not c.rota:
            return False
        while len(c.rota) > 1 and (_dist(c.pos, c.rota[0]) < 0.2 or ter.reta(c.pos, c.rota[1])):
            c.rota.pop(0)
        c.pos = _rumo(c.pos, c.rota[0], passo)
        if _dist(c.pos, c.rota[0]) < 0.05:
            c.rota.pop(0)
        return True

    def _passo_da_criatura(self, c: Criatura) -> None:
        t = self.t
        if c.estado == "morta":
            if t >= c.renasce_em:
                self._povoar(c)
            return
        m = c.monstro
        self._queimar(c)
        if c.estado == "morta":
            return                                                    # a brasa acabou com ela
        if c.trato is not None and c.trato.passo(self, c):
            return
        if c.estado == "voltando":
            if not self._andar(c, c.ponto, VOLTA * PASSO):
                c.pos = _rumo(c.pos, c.ponto, VOLTA * PASSO)          # nunca fica presa longe de casa
            if _dist(c.pos, c.ponto) < 0.2:
                c.estado, c.vida, c.pesado_ate = "ociosa", c.vida_total, -1.0
                c.ameaca, c.participantes, c.alvo = {}, set(), None
                self._ev("voltou", para=c.dono, criatura=c.id)
            return
        if c.estado == "fugindo":
            j = self.jogadores.get(c.alvo) if c.alvo else None
            if j is not None:
                for giro in (0.0, 0.8, -0.8, 1.6, -1.6):              # para longe; se der numa pedra, desvia
                    a = math.atan2(c.pos[1] - j.pos[1], c.pos[0] - j.pos[0]) + giro
                    p = (c.pos[0] + math.cos(a) * VELOCIDADE_DE_FUGA * PASSO, c.pos[1] + math.sin(a) * VELOCIDADE_DE_FUGA * PASSO)
                    if self.terreno is None or self.terreno.livre(p):
                        c.pos = p
                        break
            if t >= c.foge_ate:
                poupou = [p for p in sorted(c.participantes - c.perseguida_por) if p in self.jogadores]
                c.estado, c.rota, c.rota_em = "voltando", [], -99.0
                for o in self.jogadores.values():
                    if o.engajado == c.id:
                        o.engajado = None
                self._ev("escapou", criatura=c.id)
                for p in poupou:
                    if self.ao_poupar is not None:
                        self.ao_poupar(p)
            return
        if c.estado == "ociosa":
            if not any(_dist(c.pos, j.pos) < SONO for j in self.jogadores.values()):
                return
            if t >= c.proxima_vagada:
                ang, r = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(0, RAIO_DE_VAGAR)
                d = (c.ponto[0] + r * math.cos(ang), c.ponto[1] + r * math.sin(ang))
                if self.terreno is None or self.terreno.reta(c.pos, d):
                    c.destino = d                             # passeia só por onde enxerga o caminho
                c.proxima_vagada = t + self.rng.uniform(3.0, 7.0)
            if t >= c.deitada_ate:
                c.pos = _rumo(c.pos, c.destino, VAGAR * PASSO)
            if self._raio(c) > 0:
                perto = [(_dist(c.pos, j.pos), j.pid, self._raio_para(c, j)) for j in self.jogadores.values() if not j.caido(t)]
                perto = [x[:2] for x in perto if 0 < x[2] and x[0] <= x[2]]
                if perto:
                    c.surpresa = True
                    self._provocar(c, min(perto)[1], AMEACA_DE_PROXIMIDADE)
            return
        # combate: persegue quem tem mais ameaça entre os que estão de pé
        self._escolher_alvo(c)
        j = self._de_pe(c.alvo)
        perdida = c.sem_caminho_desde >= 0 and t - c.sem_caminho_desde > SEM_CAMINHO_MAX
        if j is None or (_dist(c.pos, c.ponto) > COLEIRA and c.dono is None) or perdida:
            c.estado, c.rota, c.rota_em, c.sem_caminho_desde = "voltando", [], -99.0, -1.0
            for o in self.jogadores.values():
                if o.engajado == c.id and c.dono in (None, o.pid):
                    o.engajado = None
            self._ev("desistiu", para=c.dono, criatura=c.id)
            return
        if t < c.atordoada_ate:
            return
        d = _dist(c.pos, j.pos)
        if c.pesado_ate > 0:
            if t + 1e-9 >= c.pesado_ate:
                c.pesado_ate = -1.0
                if d <= ALCANCE_DO_MONSTRO + 1.0:
                    self._acertar(c, j, FATOR_DO_GOLPE_PESADO * self._juros(c), "golpe_pesado")
                c.recebido = 0.0
                c.proximo_ataque = t + self._intervalo(m, j)
            return
        if t < c.presa_ate:
            c.sem_caminho_desde = -1.0                            # presa pela pata: não anda, e também não desiste
        elif d > ALCANCE_DO_MONSTRO - 0.5:
            # o jogador pode estar em cima de uma pedra: ela vai até o chão mais perto dele
            ate = j.pos if self.terreno is None else self.terreno.livre_perto(j.pos) or j.pos
            andou = self._andar(c, ate, VELOCIDADE_DO_MONSTRO * (LENTO if t < c.lenta_ate else 1.0) * PASSO, ALCANCE_DO_MONSTRO - 0.7 if ate == j.pos else 0.0)
            d = _dist(c.pos, j.pos)
            chegou_sem_alcancar = ate != j.pos and _dist(c.pos, ate) < 0.1 and d > ALCANCE_DO_MONSTRO + 0.5
            if andou and not chegou_sem_alcancar:
                c.sem_caminho_desde = -1.0
            elif c.sem_caminho_desde < 0:
                c.sem_caminho_desde = t
        else:
            c.sem_caminho_desde = -1.0
        if j.ritmo.atacar and t >= c.proximo_ataque and d <= ALCANCE_DO_MONSTRO + 0.5:
            c.ataques += 1
            if m.perigo >= 0.2 and c.ataques % 3 == 0:
                if self._golpe_especial(c, j):
                    return
                c.pesado_ate = t + TEMPO_DO_GOLPE_PESADO + (MAIS_AVISO if t < c.marcada_ate else 0.0)
                self._ev("monstro_conjurando", criatura=c.id, nome="Golpe pesado", fim=round(c.pesado_ate, 3), jogador=j.pid)
                return
            if self._golpe_armado(c, j):
                return
            if c.surpresa and c.ataques == 1 and j.pid in self.avisados:
                self._ev("hesitou", para=j.pid, criatura=c.id)          # quem deve um golpe não leva o dos outros
            else:
                self._acertar(c, j, 1.0, "ataque")
            c.proximo_ataque = t + self._intervalo(m, j)

    @staticmethod
    def _juros(c: Criatura) -> float:
        """Devolvido com juros: quanto mais ele apanhou desde o último golpe, mais pesado é o próximo."""
        return 0.6 + 2.2 * min(1.0, c.recebido / (0.12 * c.vida_total)) if c.cobra else 1.0

    def _intervalo(self, m: Monstro, j: Jogador) -> float:
        return max(1.2, 2.8 - 1.0 * m.perigo + self.rng.uniform(-0.3, 0.3)) + j.ritmo.espaco_extra

    def _acertar(self, c: Criatura, j: Jogador, fator: float, tipo: str) -> None:
        dano = (DANO_DO_MONSTRO * self._M(c) / math.sqrt(max(0.5, self._poder(j, c.cobra))) * j.ritmo.dano
                * FATOR_DE_DANO_DO_MONSTRO * fator * self._forca(c) * self.caminho(j).fere)
        if self.t < c.fraca_ate:
            dano *= 1.0 - c.fraca_em                                   # esfriada, bate menos
        protetor = self._protetor_de(j)
        if protetor is not None:                                        # quem se pôs na frente toma a sua parte
            parte = dano * j.protegido_parte
            dano -= parte
            self._sofrer(c, protetor, parte, "protegido")
        self._sofrer(c, j, dano, tipo)

    def _sofrer(self, c: Criatura, j: Jogador, dano: float, tipo: str) -> None:
        """O que a pessoa leva, já com tudo o que o bicho decidiu: o escudo, a guarda e o jeito dela entram aqui."""
        if j.caido(self.t):
            return                                                      # quem já está no chão não cai de novo: nem conta, nem reinicia a espera
        dano *= j.jeito.get("toma", 1.0)
        if not (c.cobra or self._sempre_velha):
            dano /= j.cb.aguenta
        if self.t < j.escudo_ate and j.escudo_resta > 0:
            seguro = min(dano, j.escudo_resta)
            dano -= seguro
            j.escudo_ate, j.escudo_resta = -1.0, 0.0
            self._ev("escudou", jogador=j.pid, por=j.escudo_de, valor=round(seguro, 1))
            if dano <= 1e-9:
                j.ultimo_dano = self.t                                  # o golpe foi segurado inteiro: sem ferida, mas ainda é luta
                self._ev("acertou", criatura=c.id, jogador=j.pid, golpe=tipo)
                if j.conj is not None and j.conj["id"] == "reanimar":
                    self._ev("interrompida", para=j.pid, id="reanimar", motivo="você foi atingido")
                    j.conj = None
                return
        if self.t >= j.defesa_ate and self.t < j.segunda_ate:
            j.defesa_ate, j.defesa_vale, j.segunda_ate = j.segunda_ate, j.segunda_vale, -1.0
        if self.t < j.defesa_ate:
            self._ev("segurou", para=j.pid, jogador=j.pid, criatura=c.id, valor=round(dano * j.defesa_vale, 1), golpe=tipo)
            dano *= 1.0 - j.defesa_vale
        dano *= self._medida(j, c.cobra or self._sempre_velha)
        j.hp -= dano
        j.ultimo_dano = self.t
        if j.ritmo.piso_hp:
            j.hp = max(j.hp, 1.0)
        if self.t < j.ficar_ate and j.hp < 1.0:
            j.hp = 1.0                                                  # um fio de vida, e fica
            self._ev("ficou", para=j.pid, jogador=j.pid)
        self._ev("ferido", para=j.pid, criatura=c.id, golpe=tipo, valor=round(dano, 1))
        self._ev("acertou", criatura=c.id, jogador=j.pid, golpe=tipo)       # o que os outros veem
        if j.conj is not None and j.conj["id"] == "reanimar":
            self._ev("interrompida", para=j.pid, id="reanimar", motivo="você foi atingido")
            j.conj = None
        if j.hp <= 0:
            j.hp = 0.0
            tem_aliado = any(not o.caido(self.t) for o in self._aliados(j.pid))
            if self._luta_de_chefe():
                j.quedas += 1                                         # toda queda conta, venha a volta de um aliado ou de si mesma
                j.fora_da_luta = j.fora_da_luta or j.quedas >= QUEDAS_MAX
            fora_do_unico = self.unico is not None and self.unico.caiu_alguem(j.pid, c.id)
            sem_volta = fora_do_unico or j.fora_da_luta and self._luta_de_chefe()      # a última: ninguém mais a levanta nesta luta
            j.caido_ate = self.t + (CAIDO_MAX if tem_aliado and not sem_volta else RENASCER_SOZINHO)
            j.conj, j.engajado, j.alvo = None, None, None
            espera = round(j.caido_ate - self.t, 1)
            self._ev("derrota", para=j.pid, jogador=j.pid, criatura=c.id, espera=espera, **({"sem_levantar": True} if sem_volta else {}))
            self._ev("jogador_caiu", fora=[j.pid], jogador=j.pid, espera=espera, **({"criatura": c.id} if c.dono is None else {}))      # quem derrubou pode ser só dela; a queda, o grupo tem de saber
            j.derrubado_por = c.id
            if self.ao_cair:
                self.ao_cair(j.pid)

    # --- o que cada jogador vê -------------------------------------------------------------------
    def retrato(self, pid: str, desde: int = 0) -> dict[str, Any]:
        t = self.t
        j = self.jogadores[pid]
        conj = j.conj or {}
        caido = j.caido(t)
        g = self.grupo_de(pid)
        longe = {c.id for c in self.criaturas if c.dono is None and c.alvo != pid and _dist(c.pos, j.pos) > VISTA_DOS_BICHOS}
        luta = self._alvo_de(j, j.engajado)
        if luta is not None and luta.estado == "fugindo" and j.atacando != luta.id:
            luta = None                                           # ninguém está batendo em quem foge
        return {
            "t": round(t, 3),
            "jogador": {"id": pid, "apelido": j.apelido, "hp": round(j.hp, 1), "hp_max": round(j.vida, 1),
                        "calor": round(j.calor, 1), "pos": [round(j.pos[0], 3), round(j.pos[1], 3)], "salto": j.salto,
                        "trajeto": [[round(x, 2), round(z, 2)] for x, z in j.trajeto], "caido": caido, "levantadas_restam": self._restam(j), "fora_da_luta": j.fora_da_luta or self.unico is not None and self.unico.fora(j.pid) and self.unico.por_perto(j.pos),
                        "renasce_em": round(max(0.0, j.caido_ate - t), 2) if caido else 0.0, "acorda_perto": j.acorda_onde is not None,
                        "alvo": j.alvo or "", "atacando": luta.id if luta is not None and not j.embainhada else "",
                        "ao_alcance": luta is not None and _dist(j.pos, luta.pos) <= self._alcance_comum(j), "em_combate": self.em_combate(pid),
                        "conjurando": {"id": conj.get("id", ""), "alvo": conj.get("alvo") or "",
                                       "inicio": conj.get("inicio", 0.0), "fim": conj.get("fim", 0.0)},
                        "recarga_global": round(max(0.0, j.gcd - t), 2),
                        "recargas_lista": [{"id": k, "resta": round(v - t, 2)} for k, v in j.recargas.items() if v > t],
                        "defesa": round(max(0.0, j.defesa_ate - t, j.segunda_ate - t), 2), "grupo": g or "", "arma": j.arma, "embainhada": j.embainhada, "postura": j.postura,
                        "reserva": self._ver_reserva(j), "estados": self._ver_estados(j)},
            "outros": [{"id": o.pid, "apelido": o.apelido, "pos": [round(o.pos[0], 3), round(o.pos[1], 3)],
                        "vida": round(o.hp / o.vida, 3), "caido": o.caido(t), "levantavel": self._levantavel(o),
                        "grupo": g is not None and self.grupo_de(o.pid) == g,
                        "conjurando": (o.conj or {}).get("id", ""), "arma": o.arma, "embainhada": o.embainhada, "postura": o.postura, "chama": self._ver_chama(o)}
                       for o in self.jogadores.values() if o.pid != pid and (_dist(o.pos, j.pos) <= VISTA_DAS_PESSOAS or (g is not None and self.grupo_de(o.pid) == g))],
            "criaturas": [{"id": c.id, "monstro": c.monstro.id if c.monstro else "", "nome": c.monstro.nome if c.monstro else "",
                           "pos": [round(c.pos[0], 3), round(c.pos[1], 3)], "estado": c.estado,
                           "vida": round(max(0.0, c.vida) / c.vida_total, 4) if c.viva else 0.0,
                           "contra_voce": c.estado == "combate" and c.alvo == pid, "alvo_de": c.alvo or "",
                           "pacifica": bool(c.monstro and c.monstro.perigo <= 0), "posto": (posto := self._posto(c, j)), "legenda": LEGENDA.get(posto, ""), "forte": bool(posto), "errante": c.errante,
                           "golpe_pesado": round(max(0.0, c.pesado_ate - t), 2) if c.pesado_ate > t else 0.0,
                           "atordoada": round(max(0.0, c.atordoada_ate - t), 2), "lenta": t < c.lenta_ate, "presa": t < c.presa_ate, "marcada": t < c.marcada_ate, "reunida": t < c.reunida_ate and c.estado == "combate",
                           "queimando": t < c.queima_ate, "fraca": t < c.fraca_ate,
                           "oculta": t < c.oculta_ate, "deitada": c.estado == "deitada" or c.estado == "ociosa" and t < c.deitada_ate}
                          for c in self.criaturas if c.monstro is not None and c.dono in (None, pid) and (_dist(c.pos, j.pos) <= VISTA_DOS_BICHOS or c.alvo == pid)],
            "rastro": self._ver_rastro(j), "armadilhas": self._ver_armadilhas(j), "chao": self._ver_chao(j),
            "eventos": [e for e in self.eventos[max(0, desde + 1 - self.eventos[0]["n"]) if self.eventos else 0:] if e["n"] > desde and e.get("para", pid) == pid
                        and pid not in e.get("fora", ())
                        and (e.get("criatura") not in longe or "para" in e or e["tipo"] == "jogador_caiu")],       # luta que não se vê não chega
        }


# --- entradas do cliente --------------------------------------------------------------------
class ErroDaZona(Exception):
    """Entrada malformada ou impossível."""


MAX_ENTRADAS_POR_LOTE = 200


def _num(v: Any, nome: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ErroDaZona(f"{nome} inválido")
    return float(v)


def traduzir(entradas: Any, cb: Combatente) -> list[dict[str, Any]]:
    """posicao {t,x,z,salto?} · alvo {t,id|null} · habilidade {t,id,alvo?} · cancelar {t} · reanimar {t,alvo} · renascer {t} · usar {t,id} · arma {t,guardada}.
    Ordenadas no tempo."""
    if not isinstance(entradas, list) or len(entradas) > MAX_ENTRADAS_POR_LOTE:
        raise ErroDaZona("entradas malformadas")
    ids = {h.id for h in cb.habilidades if h.ativa}
    out = []
    for e in entradas:
        if not isinstance(e, dict):
            raise ErroDaZona("entrada malformada")
        t = _num(e.get("t"), "t")
        if t < 0:
            raise ErroDaZona("tempo negativo")
        tipo = e.get("tipo")
        alvo = e.get("alvo", e.get("id")) if tipo == "alvo" else e.get("alvo")
        if alvo is not None and not (isinstance(alvo, str) and len(alvo) <= 12):
            raise ErroDaZona("alvo malformado")
        if tipo == "posicao":
            x, z = _num(e.get("x"), "x"), _num(e.get("z"), "z")
            from .ladrilhos import limite_do_mapa      # aqui dentro: ladrilhos -> mapa -> masmorra -> zona_viva fecharia um círculo
            limite = limite_do_mapa()
            if abs(x) > limite or abs(z) > limite:
                raise ErroDaZona("posição fora do mapa")
            out.append({"t": t, "tipo": "posicao", "x": x, "z": z})
            if "salto" in e:
                salto = e["salto"]
                if isinstance(salto, bool) or not isinstance(salto, int) or salto < 0:
                    raise ErroDaZona("salto inválido")
                out[-1]["salto"] = salto
        elif tipo == "alvo":
            out.append({"t": t, "tipo": "alvo", "id": alvo})
        elif tipo == "atacar":
            if alvo is None:
                raise ErroDaZona("atacar quem?")
            out.append({"t": t, "tipo": "atacar", "alvo": alvo})
        elif tipo == "habilidade":
            if e.get("id") not in ids:
                raise ErroDaZona("habilidade que este personagem não tem")
            out.append({"t": t, "tipo": "habilidade", "id": e["id"], "alvo": alvo})
        elif tipo == "reanimar":
            if alvo is None:
                raise ErroDaZona("reanimar quem?")
            out.append({"t": t, "tipo": "reanimar", "alvo": alvo})
        elif tipo == "usar":
            if not (isinstance(e.get("id"), str) and 0 < len(e["id"]) <= 12):
                raise ErroDaZona("usar o quê?")
            out.append({"t": t, "tipo": "usar", "id": e["id"]})
        elif tipo == "arma":
            if not isinstance(e.get("guardada"), bool):
                raise ErroDaZona("arma guardada ou não?")
            out.append({"t": t, "tipo": "arma", "guardada": e["guardada"]})
        elif tipo == "janela":
            if not isinstance(e.get("aberta"), bool):
                raise ErroDaZona("janela aberta ou não?")
            out.append({"t": t, "tipo": "janela", "aberta": e["aberta"]})
        elif tipo in ("cancelar", "renascer"):
            out.append({"t": t, "tipo": tipo})
        else:
            raise ErroDaZona("tipo de entrada desconhecido")
    out.sort(key=lambda a: a["t"])
    return out
