"""O fundo da pedreira: a luta com o Guardião do primeiro Andar, em três fases de uma tentativa só.

Desce um ASSALTO: de dez a quarenta pessoas, de vários grupos, no mesmo salão, e a luta se mede por quantos
desceram quando a passagem se fecha. Se ele já luta ou encheu, abre-se outra cópia. A VIDA é de cada tentativa: se todos caem, o
silêncio volta, e com ele as feridas se fecham. Quem o derruba o derruba inteiro, e o prêmio é só de quem estava lá (decisão do
autor, 17/12/2026). Ninguém é barrado na porta por ser pouco: quem barra é o PESO.

  O PESO. De tempos em tempos ele solta do teto três blocos, em três lugares distantes. Cada um só para no ar se houver gente bastante
  embaixo. O que cai sem mãos esmaga o salão inteiro. Poucos descem para espiar; para vencer, é preciso um mundo.

  1. ELE ESCUTA. Caça quem faz mais barulho: correr, bater e usar habilidade. Quem ele persegue quase não o fere; os outros,
     mais. Nas Batidas ele tapa os ouvidos, e é a hora. Uma corrente puxada o leva para longe.
  2. ELE PEDE. Tudo da primeira; o salão repete cada habilidade no lugar em que ela foi usada; e, quando ele pede silêncio,
     quem faz barulho é atingido. Quem cala recupera o fôlego.
  3. ELE NÃO OUVE MAIS. A regra se inverte: procura quem está quieto. E grita: só uma pedra entre os dois segura o grito, e
     cada grito derruba uma. Depois dele, fica exausto.

Cair aqui é ficar de fora até a tentativa acabar, se ninguém levantar a pessoa: a passagem se fecha enquanto ele luta.
Há outro fim. Ele fica só aqui no servidor: nenhuma resposta, erro ou rota o denuncia.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Optional

from .bestiario import Monstro
from .historia import (GUARDIAO_ACORDA, GUARDIAO_BATIDA, GUARDIAO_CALA, GUARDIAO_DE_OUTROS, GUARDIAO_FASES, GUARDIAO_GRITO, GUARDIAO_PEDE, GUARDIAO_PESO, GUARDIAO_RECOLHE)
from .terreno import Terreno
from .zona_viva import PASSO, Criatura, Jogador, ZonaViva, _dist

ELE = "silencio"
MONSTRO = Monstro(ELE, "O Que Pediu Silêncio", "fundo", 0.95, (), "lendaria", chefe=True, patamar=1.0)

# --- a planta, em metros (x = leste, z = para dentro) ------------------------------------------------------
SALAS = ((-4.0, -6.0, 4.0, 6.0), (-2.0, 6.0, 2.0, 14.0), (-20.0, 14.0, 20.0, 54.0))
PASSAGEM = 13.0                                              # daqui para dentro, só com ele quieto
DO_SALAO = 14.5
ABRIGOS = ((-10.0, 23.0), (10.0, 23.0), (-14.0, 36.0), (14.0, 36.0), (-8.0, 46.0), (8.0, 46.0))        # as pedras que ninguém terminou de cortar
MEIO_ABRIGO = (1.7, 1.0)                                     # meia largura e meia fundura
CORRENTES = {"corrente1": (-18.0, 28.0), "corrente2": (18.0, 28.0), "corrente3": (0.0, 52.5)}
TRONO = (0.0, 34.0)
CHEGADA, SAIDA = (0.0, 1.0), (0.0, -5.0)
LUZES = ((-3.3, -4.8), (3.3, -4.8), (-18.8, 15.2), (18.8, 15.2), (-19.0, 40.0), (19.0, 40.0), (-12.0, 53.0), (12.0, 53.0))
CORPO, CELULA = 0.42, 0.5

# --- o barulho, de 0 a 100 --------------------------------------------------------------------------------------
OUVE = 25.0                     # acima disto, ele escuta
ANDAR_DE_LEVE = 3.6             # m/s: até aqui o passo não soa
CORRENDO = 60.0                 # a 7 m/s
DA_HABILIDADE, DO_GOLPE, DE_APANHAR = 45.0, 30.0, 10.0
DO_GRITO = 100.0
SOSSEGA = 40.0                  # por segundo
ESQUECE = 2.5                   # s que ele ainda segue o último som

FORCA = 1.4                     # o peso geral da mão dele (calibrado em estudos/guardiao.py)
PASSA_DE_FRENTE, PASSA_DE_LADO, PASSA_ABERTO = 0.2, 0.6, 1.5        # quanto do golpe entra: em quem ele caça, nos outros, e quando está aberto
BATIDA_CADA, BATIDA_DURA = (26.0, 30.0), (7.0, 5.5)                  # por fase (1 e 2)
AVISO_DA_BATIDA = 2.5
PEDIDO_CADA, AVISO_DO_PEDIDO, PEDIDO_DURA = 21.0, 2.6, 3.0
ECO_EM, RAIO_DO_ECO = 3.5, 2.6
GRITO_CADA, AVISO_DO_GRITO, EXAUSTO = 17.0, 3.4, 6.0
TROCA_DE_FASE = 5.0
FOLEGO_DE_QUEM_CALA, FOLEGO_ATRAS_DA_PEDRA = 15.0, 10.0
CORRENTE_SOA, CORRENTE_DESCANSA = 5.0, 25.0
VELOCIDADE = (4.6, 5.2, 5.8)
ENTRE_GOLPES = (2.3, 2.0, 1.7)
ALCANCE = 3.5
GOLPES = {"mao": (4.5, 1.5, 3.4), "pedra": (3.0, 1.4, 2.2), "eco": (RAIO_DO_ECO, ECO_EM, 1.6), "impeto": (6.0, 1.4, 3.0)}              # raio, aviso, força
DO_PEDIDO, DO_GRITO = 3.6, 8.5       # a força do que se evita calando, e do que só uma pedra segura
IMPACIENCIA = 0.10              # quanto a mão dele pesa a mais a cada minuto da mesma tentativa
TATO = 3.2                      # m: tão perto assim, ele nem precisa ouvir
MENOR, MAIOR = 10, 40           # para quantas pessoas a luta pode ser medida; quem desce com menos enfrenta a de dez
VIDA_POR_LUGAR = 4600.0         # a vida inteira dele, por pessoa do assalto (medida em estudos/guardiao.py)
COMECO = {1: 1.0, 2: 0.66, 3: 0.33}                  # a parte da vida em que cada fase começa; só o mundo de teste começa depois da primeira
DO_ECO = 5                      # a lembrança é de um grupo
FECHA_EM = 12.0                 # s entre ele acordar e a passagem se fechar: o tempo de o assalto inteiro entrar

# --- o peso: o que separa um grupo de um mundo
PESOS = ((-12.0, 29.5), (12.0, 29.5), (0.0, 43.0))
RAIO_DO_PESO, PESO_CADA, AVISO_DO_PESO = 3.6, (38.0, 36.0, 32.0), 8.0
MAOS_POR_PESSOA = 0.15          # em cada bloco, quanto do assalto precisa estar embaixo
DO_PESO = 9.0                   # a força de UM bloco que cai sem ninguém; três são o fim
CANSA_SEGURAR = 0.5
PEDRAS_CADA = 5.0               # com muita gente, ele não atira uma pedra só

# --- o outro fim
PAZ_SEGUNDOS, PAZ_PESSOAS, PAZ_MINIMA, PAZ_LONGE = 75.0, 3, 8.0, 20.0        # num assalto de quarenta, dez pessoas no mínimo


def _dentro(x: float, z: float) -> bool:
    return any(x0 <= x <= x1 and z0 <= z <= z1 for x0, z0, x1, z1 in SALAS)


def planta_publica() -> dict[str, Any]:
    return {"tipo": "fundo", "salas": [list(s) for s in SALAS], "abrigos": [list(a) for a in ABRIGOS], "meio_abrigo": list(MEIO_ABRIGO), "saida": list(SAIDA),
            "correntes": [{"id": k, "pos": list(p)} for k, p in CORRENTES.items()], "luzes": [list(p) for p in LUZES], "passagem": PASSAGEM}


def terreno_da_planta() -> Terreno:
    ox, oz = -22.0, -8.0
    linhas = []
    for i in range(128):
        z = oz + (i + 0.5) * CELULA
        linha = []
        for j in range(88):
            x = ox + (j + 0.5) * CELULA
            ok = all(_dentro(x + a, z + b) for a in (-CORPO, CORPO) for b in (-CORPO, CORPO))
            linha.append(ok and not any(abs(x - ax) < MEIO_ABRIGO[0] + CORPO and abs(z - az) < MEIO_ABRIGO[1] + CORPO for ax, az in ABRIGOS))
        linhas.append(linha)
    return Terreno((ox, oz), CELULA, linhas)


def fase_de(vida: float, total: float) -> int:
    f = vida / total if total > 0 else 0.0
    return 1 if f > 2 / 3 else 2 if f > 1 / 3 else 3


def atras_da_pedra(de: tuple[float, float], ate: tuple[float, float], abrigo: tuple[float, float]) -> bool:
    """A linha reta entre os dois passa pela pedra?"""
    t0, t1 = 0.0, 1.0
    for k in (0, 1):
        d, meio = ate[k] - de[k], MEIO_ABRIGO[k]
        a, b = abrigo[k] - meio - de[k], abrigo[k] + meio - de[k]
        if abs(d) < 1e-9:
            if a > 0 or b < 0:
                return False
            continue
        e, s = sorted((a / d, b / d))
        t0, t1 = max(t0, e), min(t1, s)
    return t0 <= t1


class Silencio(ZonaViva):
    _sempre_velha = True              # a luta dele foi medida com 100 de vida e sem atributos (zona_viva._regra_velha)

    def __init__(self, semente: int, mundo: dict[str, Any], ao_ferir: Callable[[str, float], None], ao_vencer: Callable[[list[str], bool], dict[str, dict[str, Any]]],
                 ao_cair: Optional[Callable[[str], None]] = None, grupo_de: Optional[Callable[[str], Optional[str]]] = None, eco: bool = False,
                 ao_chegar_a: Optional[Callable[[float, bool], None]] = None, por_lugar: float = VIDA_POR_LUGAR):
        """`mundo`: o que os salões partilham: {"fim", "ensaio", "comeco"}. `ao_chegar_a(parte que resta, acabou)` avisa até onde um assalto chegou."""
        self.mundo, self.ao_ferir, self.ao_vencer, self.eco = mundo, ao_ferir, ao_vencer, eco
        self.ao_chegar_a, self.por_lugar = ao_chegar_a or (lambda resta, acabou: None), por_lugar
        self.fixo = DO_ECO if eco else int(mundo.get("ensaio", DO_ECO) or 0)      # 0: segue quem descer
        self.comeco = int(mundo.get("comeco", 1))
        self.vida = self.vida_total = 0.0
        self._medir_para(self.fixo or MENOR)
        self._inteiro()
        self.fizeram: set[str] = set()                       # quem fez alguma coisa nesta tentativa
        self.agiram: set[str] = set()                        # quem fez alguma coisa nesta fase (só o outro fim olha)
        self.barulho: dict[str, float] = {}
        self.agito: dict[str, float] = {}                    # o barulho médio dos últimos segundos, para a terceira fase
        self._passo_de: dict[str, float] = {}
        self._antes: dict[str, tuple[tuple[float, float], int]] = {}
        self.vencida = False
        super().__init__("fundo", semente, lambda: None, lambda c, p: {}, ao_cair, grupo_de, terreno_da_planta())
        self.chegada = self.ponto_de_renascer = CHEGADA
        self.ele = self.criaturas[0]
        self._limpar()

    def _medir_para(self, quantos: int) -> None:
        self.tamanho = self.fixo or max(MENOR, min(MAIOR, quantos))
        self.maos = max(1, round(self.tamanho * MAOS_POR_PESSOA))
        total = self.por_lugar * self.tamanho                 # quem ainda entra aumenta a vida; a parte já tirada fica igual
        self.vida, self.vida_total = (self.vida / self.vida_total * total if self.vida_total else total), total

    def _inteiro(self) -> None:
        self.vida = self.vida_total * COMECO[self.comeco]
        self.fase = self.comeco

    def _criar_criaturas(self, semente: int) -> list[Criatura]:
        return [Criatura(ELE, TRONO, renasce_em=math.inf)]

    def _povoar(self, c: Criatura) -> None:
        self._vestir_criatura(c, MONSTRO, MONSTRO.patamar, False)
        c.renasce_em = math.inf

    def _vida_de(self, c: Criatura) -> float:
        return self.vida_total

    def _forca(self, c: Criatura) -> float:
        return FORCA * (1.0 + IMPACIENCIA * max(0.0, self.t - self.acordou_em) / 60.0)

    def _poder(self, j: Jogador, de_antes: bool) -> float:
        return super()._poder(j, True)              # a vida dele foi medida com a regra velha da lâmina. Mudar isto pede medir a luta inteira

    def _fio(self, j: Jogador, c: Criatura) -> float:
        return 1.0

    def _limpar(self) -> None:
        self.abrigos = [True] * len(ABRIGOS)
        self.acordou_em = self.t
        self._vai_levantar = False
        self.pancadas: list[dict[str, Any]] = []
        self.rastro: Optional[dict[str, Any]] = None         # {pid ou None, pos, t}
        self.soando: Optional[dict[str, Any]] = None         # a corrente puxada: {pos, ate}
        self.prontas = {k: 0.0 for k in CORRENTES}
        self.parado_ate = self.batida_ate = self.exausto_ate = -1.0
        self.batida_em = self.pedido_em = self.grito_em = math.inf
        self._avisou_batida = self._avisou_pedido = self._avisou_grito = False
        self._atingidos: set[str] = set()
        self._procura_em = self._pedra_em = 0.0
        self.peso_em, self.peso_ate, self._chuva_em = math.inf, -1.0, math.inf
        self._vazio_desde = self._calados_desde = -1.0
        self._sinal_da_paz = 0

    def _marcar_relogios(self) -> None:
        t, k = self.t, min(self.fase, 2) - 1
        self.batida_em = t + BATIDA_CADA[k] * 0.6 if self.fase < 3 else math.inf
        self.pedido_em = t + PEDIDO_CADA * 0.5 if self.fase == 2 else math.inf
        self.grito_em = t + GRITO_CADA * 0.8 if self.fase == 3 else math.inf
        self._avisou_batida = self._avisou_pedido = self._avisou_grito = False
        self.batida_ate = self.exausto_ate = self.peso_ate = -1.0
        self.peso_em, self._chuva_em = t + PESO_CADA[self.fase - 1] * 0.7, t + PEDRAS_CADA

    # --- quem está lá dentro ---------------------------------------------------------------------------------
    def no_salao(self) -> list[Jogador]:
        return [j for j in self.jogadores.values() if not j.caido(self.t) and j.pos[1] > DO_SALAO]

    def _luta_de_chefe(self) -> bool:
        return not self.vencida and self.ele.estado == "combate"

    def _limite_da_luta(self) -> Optional[float]:
        return PASSAGEM - 0.5

    def em_combate(self, pid: str) -> bool:
        j = self.jogadores.get(pid)
        return self.ele.estado == "combate" and j is not None and j.pos[1] > PASSAGEM

    def entrar(self, pid: str, cb, apelido: str = "", ritmo=None) -> Jogador:
        j = super().entrar(pid, cb, apelido)                  # sem a folga de quem está aprendendo: aqui ninguém está
        self.barulho[pid] = self.agito[pid] = 0.0
        return j

    # --- o barulho ---------------------------------------------------------------------------------------------
    def soar(self, j: Jogador, quanto: float) -> None:
        self.barulho[j.pid] = min(100.0, self.barulho.get(j.pid, 0.0) + quanto)

    def gritar(self, pid: str) -> None:
        """Aqui embaixo, gritar é oferecer-se: ele vai atrás do som mais alto."""
        if pid in self.jogadores and not self.jogadores[pid].caido(self.t):
            self.soar(self.jogadores[pid], DO_GRITO)

    def _medir_passos(self) -> None:
        for pid, j in self.jogadores.items():
            antes, salto = self._antes.get(pid, (j.pos, j.salto))
            v = _dist(antes, j.pos) / PASSO if salto == j.salto else 0.0
            self._antes[pid] = (j.pos, j.salto)
            m = self._passo_de[pid] = self._passo_de.get(pid, 0.0) * 0.92 + v * 0.08           # as posições chegam aos punhados: média de meio segundo
            do_passo = CORRENDO * min(1.0, max(0.0, (m - ANDAR_DE_LEVE) / (7.0 - ANDAR_DE_LEVE)))
            b = max(do_passo, self.barulho.get(pid, 0.0) - SOSSEGA * PASSO) if not j.caido(self.t) else 0.0
            self.barulho[pid] = b
            self.agito[pid] = self.agito.get(pid, 0.0) * 0.975 + b * 0.025
        for d in (self.barulho, self.agito, self._passo_de, self._antes):
            for pid in [p for p in d if p not in self.jogadores]:
                del d[pid]

    def _tentar(self, j: Jogador, h: Any, alvo_id: Optional[str]) -> None:
        antes = j.gcd
        super()._tentar(j, h, alvo_id)
        if j.gcd != antes:
            self.soar(j, DA_HABILIDADE * self.caminho(j).barulho)
            if self.fase == 2 and self.ele.estado == "combate" and j.pos[1] > DO_SALAO and sum(p["tipo"] == "eco" for p in self.pancadas) < 5 and self._longe_de_outro_eco(j.pos):
                self._cair_em("eco", j.pos)

    def _longe_de_outro_eco(self, pos: tuple[float, float]) -> bool:
        return all(p["tipo"] != "eco" or _dist(p["pos"], pos) > RAIO_DO_ECO * 0.6 for p in self.pancadas)

    def _efeito(self, j: Jogador, h: Any, c: Optional[Criatura], conj: Optional[dict[str, Any]] = None) -> None:
        antes = self.ele.atordoada_ate
        super()._efeito(j, h, c, conj)
        self.ele.atordoada_ate = antes                        # nada que uma pessoa faça o atordoa

    paredes = True                                           # as pedras do salão também param flechas

    def _curou(self, j: Jogador, o: Jogador, quanto: float) -> None:
        if self.ele.estado == "combate":
            self.fizeram.add(j.pid)
            self.agiram.add(j.pid)

    def _pode_levar(self, j: Jogador, para: tuple[float, float]) -> bool:
        return (not self._fechada() or (j.pos[1] > PASSAGEM) == (para[1] > PASSAGEM)) and not self._fora_do_limite(j, para)

    def _provocar(self, c: Criatura, pid: str, ameaca: float) -> None:
        self._acordar()

    def _escolher_alvo(self, c: Criatura) -> None:
        """Quem decide é o som (ou a falta dele), não a ameaça."""

    def aplicar(self, pid: str, e: dict[str, Any]) -> None:
        super().aplicar(pid, e)
        j = self.jogadores.get(pid)
        if j is not None and e["tipo"] == "arma" and not e["guardada"] and self.ele.estado == "combate" and j.pos[1] > DO_SALAO:
            j.engajado = ELE                                  # quem guardou para calar volta à luta só de sacar

    def usar(self, j: Jogador, oque: str) -> None:
        motivo = None
        if j.caido(self.t):
            motivo = "você caiu"
        elif oque not in CORRENTES:
            motivo = "não há nada assim aqui"
        elif _dist(j.pos, CORRENTES[oque]) > 3.4:
            motivo = "chegue mais perto"
        elif self.t < self.prontas[oque]:
            motivo = "a corrente ainda balança"
        if motivo:
            self._ev("falhou", para=j.pid, id="usar", motivo=motivo)
            return
        self.prontas[oque] = self.t + CORRENTE_DESCANSA
        self.soando = {"pos": CORRENTES[oque], "ate": self.t + CORRENTE_SOA}
        self.fizeram.add(j.pid)
        self.agiram.add(j.pid)
        self._ev("corrente", qual=oque, pos=list(CORRENTES[oque]), jogador=j.pid)
        if self.fase < 3:
            self._acordar()

    # --- ferir -----------------------------------------------------------------------------------------------------
    def _aberto(self) -> bool:
        return self.t < self.batida_ate or self.t < self.exausto_ate

    def _ferir(self, j: Jogador, c: Criatura, valor: float, fonte: str, em_tique: bool = False) -> None:
        if self.vencida or not c.viva:
            return
        if fonte == "automatico":
            self.soar(j, DO_GOLPE * self.caminho(j).barulho)
        self._acordar()
        if self.t < self.parado_ate:
            valor = 0.0                                       # enquanto muda, nada entra
        else:
            valor *= PASSA_ABERTO if self._aberto() else PASSA_DE_FRENTE if c.alvo == j.pid else PASSA_DE_LADO
        valor = min(valor, self.vida)
        self.vida -= valor
        c.vida = self.vida
        c.participantes.add(j.pid)
        self._ev("dano", criatura=c.id, fonte=fonte, valor=round(valor, 1), de=j.pid)
        if valor > 0:
            self.fizeram.add(j.pid)
            self.agiram.add(j.pid)
            self.ao_ferir(j.pid, valor)
        if self.vida <= 0:
            self._vencer(em_paz=False)

    def _vencer(self, em_paz: bool, outros: bool = False) -> None:
        """`outros`: quem o venceu foi outro assalto, noutro salão. Aqui a luta só acaba: o feito não é de quem está aqui."""
        self.vencida, self.pancadas = True, []
        self.ele.estado, self.ele.alvo = "morta", None
        for j in self.jogadores.values():
            j.alvo = j.engajado = None
        if outros:
            for pid in self.jogadores:
                self._ev("guardiao_vencido", para=pid, em_paz=em_paz, eco=False, outros=True, texto=GUARDIAO_DE_OUTROS)
            return
        quem = sorted(p for p in self.jogadores if em_paz or p in self.fizeram)
        ganhos = self.ao_vencer(quem, em_paz)
        for pid in self.jogadores:
            self._ev("guardiao_vencido", para=pid, em_paz=em_paz, eco=self.eco, outros=False, **ganhos.get(pid, {}))

    # --- o corpo dele ------------------------------------------------------------------------------------------------
    def _acordar(self) -> None:
        if self.ele.estado == "ociosa" and not self.vencida:
            self.ele.estado = "combate"
            self.ele.proximo_ataque = self.t + 1.5
            self.acordou_em = self.t
            self.fizeram, self.agiram = set(), set()
            self._marcar_relogios()
            self._ev("guardiao_fala", oque="acorda", texto=GUARDIAO_ACORDA[self.fase - 1])

    def _recolher(self) -> None:
        """Ninguém de pé: ele arruma o salão e volta a escutar, inteiro."""
        c = self.ele
        self.ao_chegar_a(self.vida / self.vida_total, True)
        self._inteiro()
        c.vida = self.vida
        c.estado, c.pos, c.alvo, c.participantes = "ociosa", c.ponto, None, set()
        for j in self.jogadores.values():
            j.engajado = None
        self._limpar()
        self._ev("guardiao_fala", oque="recolhe", texto=GUARDIAO_RECOLHE)

    def _cair_em(self, tipo: str, pos: tuple[float, float]) -> None:
        raio, aviso, _ = GOLPES[tipo]
        self.pancadas.append({"tipo": tipo, "pos": pos, "raio": raio, "total": aviso, "ate": self.t + aviso})
        self._ev("pancada", criatura=ELE, golpe=tipo, pos=[round(pos[0], 2), round(pos[1], 2)], raio=raio, ate=round(self.t + aviso, 3))

    def _fechada(self) -> bool:
        return self.ele.estado == "combate" and self.t >= self.acordou_em + FECHA_EM

    def _passo(self) -> None:
        if self.ele.estado != "combate" or self.t < self.acordou_em + FECHA_EM:
            self._medir_para(len(self.jogadores))             # enquanto dá para entrar, a medida acompanha; depois, quem cair não a alivia
        self.ele.vida_total = self.vida_total
        if self._fechada():                                     # a passagem se fecha para quem está fora
            for j in self.jogadores.values():
                if j.pos[1] < PASSAGEM and j.desejado[1] > PASSAGEM - 0.5:
                    j.desejado = (j.desejado[0], PASSAGEM - 0.5)
        super()._passo()
        self._medir_passos()
        for p in [p for p in self.pancadas if self.t + 1e-9 >= p["ate"]]:
            self.pancadas.remove(p)
            self._ev("pancada_caiu", golpe=p["tipo"], pos=[round(p["pos"][0], 2), round(p["pos"][1], 2)])
            for j in self.no_salao():
                if _dist(j.pos, p["pos"]) <= p["raio"]:
                    self._bater(j, GOLPES[p["tipo"]][2], p["tipo"])

    def _bater(self, j: Jogador, forca: float, tipo: str) -> None:
        self._acertar(self.ele, j, forca, tipo)
        self.soar(j, DE_APANHAR)

    def _passo_da_criatura(self, c: Criatura) -> None:
        if c.estado == "morta" or self.vencida:
            return
        t = self.t
        self._queimar(c)                                          # a brasa fere por ele também: passa pelas regras do _ferir dele
        if self.vencida:
            return
        c.vida = self.vida
        if not self.eco and self.mundo.get("fim"):               # outro assalto terminou, em outro salão
            self._vencer(em_paz=self.mundo["fim"] == "paz", outros=True)
            return
        dentro = self.no_salao()
        nova = fase_de(self.vida, self.vida_total)
        if nova > self.fase:
            self.fase = nova
            self.ao_chegar_a(self.vida / self.vida_total, False)
            if c.estado == "combate":
                self.pancadas, self.rastro, self.soando, c.alvo = [], None, None, None
                self.parado_ate = t + TROCA_DE_FASE
                self.agiram = set()
                self._marcar_relogios()
                self._ev("fase", n=nova, texto=GUARDIAO_FASES[nova - 2])
        if self._em_paz(dentro):
            return
        if c.estado == "ociosa":
            if self.fase == 3 and any(j.pos[1] > 20.0 for j in dentro) or any(self.barulho.get(j.pid, 0.0) > OUVE for j in dentro):
                self._acordar()
            return
        if not dentro:
            if self._vazio_desde < 0:
                self._vazio_desde = t
            elif t - self._vazio_desde > 2.5:
                self._recolher()
            return
        self._vazio_desde = -1.0
        if t < self.parado_ate:
            return
        self._pesar(dentro)
        self._apedrejar(c, dentro)
        if self.fase < 3:
            self._escutando(c, dentro)
        else:
            self._surdo(c, dentro)

    # --- o que pede muita gente ----------------------------------------------------------------------------------------
    def _debaixo(self, k: int, dentro: list[Jogador]) -> list[Jogador]:
        return [j for j in dentro if _dist(j.pos, PESOS[k]) <= RAIO_DO_PESO]

    def _pesar(self, dentro: list[Jogador]) -> None:
        t = self.t
        if self.peso_ate > 0:
            if t < self.peso_ate:
                return
            self.peso_ate, self.peso_em = -1.0, t + PESO_CADA[self.fase - 1]
            faltou = 0.0
            for k in range(len(PESOS)):
                embaixo = self._debaixo(k, dentro)
                faltou += max(0.0, 1.0 - len(embaixo) / self.maos)
                for j in embaixo:
                    self.fizeram.add(j.pid)
                    self.agiram.add(j.pid)
                    self._acertar(self.ele, j, CANSA_SEGURAR, "peso")
            if faltou > 0:
                for j in dentro:
                    self._acertar(self.ele, j, DO_PESO * faltou, "peso")
            self._ev("peso_caiu", seguraram=faltou == 0)
            return
        if t < self.peso_em:
            return
        if self._avisou_batida or t < self.batida_ate or self._avisou_pedido or self._avisou_grito or t < self.exausto_ate:
            self.peso_em = t + 1.0                                   # as grandes coisas vêm uma de cada vez
            return
        fim = t + AVISO_DO_PESO
        self.peso_ate = fim
        self.batida_em, self.pedido_em, self.grito_em = (max(x, fim + 3.5) for x in (self.batida_em, self.pedido_em, self.grito_em))
        self._ev("guardiao_fala", oque="peso", texto=GUARDIAO_PESO)

    def _apedrejar(self, c: Criatura, dentro: list[Jogador]) -> None:
        """Num assalto grande, o som (ou a falta dele) de cada um conta, e não só o do mais barulhento."""
        quantas = self.tamanho // 10 if self.fase < 3 else self.tamanho // 20
        if quantas == 0 or self.t < self._chuva_em or self._aberto() or self.peso_ate > 0:
            return
        self._chuva_em = self.t + PEDRAS_CADA
        if self.fase < 3:
            alvos = sorted((j for j in dentro if self.barulho[j.pid] > OUVE), key=lambda j: (-self.barulho[j.pid], j.pid))
        else:
            alvos = sorted(dentro, key=lambda j: (self.agito[j.pid], j.pid))
        for j in alvos:
            if quantas and all(_dist(p["pos"], j.pos) > 7.0 for p in self.pancadas):           # nunca uma em cima da outra: de cada uma dá para sair
                self._cair_em("pedra", j.pos)
                quantas -= 1

    # --- primeira e segunda fases: o som ------------------------------------------------------------------------------
    def _escutando(self, c: Criatura, dentro: list[Jogador]) -> None:
        t, k = self.t, self.fase - 1
        if self.fase == 2 and self._pedindo(dentro):
            c.alvo = None
            return
        if t < self.batida_ate:
            self._levantar(c, self.batida_ate)                   # de joelhos, com as mãos nos ouvidos
            return
        if t >= self.batida_em:
            self.batida_ate, self.batida_em, self._avisou_batida = t + BATIDA_DURA[k], t + BATIDA_DURA[k] + BATIDA_CADA[k], False
            self.rastro, c.alvo = None, None
            self._vai_levantar = False
            self._ev("batida_no_fundo", dura=BATIDA_DURA[k])
            return
        if t >= self.batida_em - AVISO_DA_BATIDA and not self._avisou_batida:
            self._avisou_batida = True
            self._ev("guardiao_fala", oque="batida", texto=GUARDIAO_BATIDA)
        if self.soando is not None and t >= self.soando["ate"]:
            self.soando = None
        ouvidos = [(self.barulho[j.pid] * (1.0 - 0.5 * min(1.0, _dist(c.pos, j.pos) / 45.0)), j.pid) for j in dentro]
        alto, quem = max(ouvidos)
        if self.soando is not None:
            self.rastro = {"pid": None, "pos": self.soando["pos"], "t": t}
        elif alto > OUVE:
            self.rastro = {"pid": quem, "pos": self.jogadores[quem].pos, "t": t}
        elif self.rastro is not None and t - self.rastro["t"] > ESQUECE:
            self.rastro = None
        if self.rastro is None:
            perto, quem = min((_dist(c.pos, j.pos), j.pid) for j in dentro)
            if perto <= TATO:
                self.rastro = {"pid": quem, "pos": self.jogadores[quem].pos, "t": t}
        self._mirar(c, self.rastro["pid"] if self.rastro else None)
        if self.rastro is not None:
            self._perseguir(c, self.rastro["pos"], self._de_pe(self.rastro["pid"]))

    def _pedindo(self, dentro: list[Jogador]) -> bool:
        """Verdadeiro enquanto ele pede: não anda, não bate, só escuta quem não atendeu."""
        t, ini = self.t, self.pedido_em
        if t < ini:
            return False
        if t < self.batida_ate or (not self._avisou_pedido and self.batida_em - t < AVISO_DO_PEDIDO + PEDIDO_DURA):
            self.pedido_em = max(self.batida_ate, self.batida_em + BATIDA_DURA[1]) + 4.0           # as duas coisas nunca vêm juntas
            return False
        if not self._avisou_pedido:
            self._avisou_pedido, self._atingidos = True, set()
            self._ev("guardiao_fala", oque="pede", texto=GUARDIAO_PEDE[self.rng.randrange(len(GUARDIAO_PEDE))])
        if t < ini + AVISO_DO_PEDIDO:
            return True
        for j in dentro:
            if j.pid not in self._atingidos and self.barulho[j.pid] > OUVE:
                self._atingidos.add(j.pid)
                self._bater(j, DO_PEDIDO, "pedido")
        if t >= ini + AVISO_DO_PEDIDO + PEDIDO_DURA:
            calados = [j for j in dentro if j.pid not in self._atingidos]
            for j in calados:
                j.hp = min(j.vida, j.hp + FOLEGO_DE_QUEM_CALA * self._medida(j, True))
            self._ev("pedido_fim", calados=[j.pid for j in calados])
            self.pedido_em, self._avisou_pedido = t + PEDIDO_CADA, False
            return False
        return True

    # --- terceira fase: a falta dele -------------------------------------------------------------------------------------
    def _surdo(self, c: Criatura, dentro: list[Jogador]) -> None:
        t = self.t
        if t < self.exausto_ate:
            self._levantar(c, self.exausto_ate)
            return
        if t >= self.grito_em:
            c.alvo = None
            if not self._avisou_grito:
                self._avisou_grito = True
                self._ev("guardiao_fala", oque="grito", texto=GUARDIAO_GRITO)
            if t >= self.grito_em + AVISO_DO_GRITO:
                self._gritar(c, dentro)
            return
        if t >= self._procura_em or self._de_pe(c.alvo) is None:
            self._procura_em = t + 3.5
            self._mirar(c, min((self.agito[j.pid], j.pid) for j in dentro)[1])
        j = self._de_pe(c.alvo)
        if j is not None:
            self._perseguir(c, j.pos, j)

    def _gritar(self, c: Criatura, dentro: list[Jogador]) -> None:
        usados: dict[int, int] = {}
        salvos = []
        for j in dentro:
            atras = [i for i, a in enumerate(ABRIGOS) if self.abrigos[i] and atras_da_pedra(c.pos, j.pos, a)]
            if atras:
                i = min(atras, key=lambda i: _dist(ABRIGOS[i], j.pos))
                usados[i] = usados.get(i, 0) + 1
                salvos.append(j)
            else:
                self._bater(j, DO_GRITO, "grito")
        for j in salvos:
            j.hp = min(j.vida, j.hp + FOLEGO_ATRAS_DA_PEDRA * self._medida(j, True))
        de_pe = [i for i, a in enumerate(self.abrigos) if a]
        caiu = max(usados, key=lambda i: usados[i]) if usados else min(de_pe, key=lambda i: _dist(ABRIGOS[i], c.pos)) if de_pe else None
        if caiu is not None:
            self.abrigos[caiu] = False
        self._ev("gritou", pos=[round(c.pos[0], 2), round(c.pos[1], 2)], abrigo=-1 if caiu is None else caiu, salvos=[j.pid for j in salvos])
        self._vai_levantar = False
        self.exausto_ate = t = self.t + EXAUSTO
        self.grito_em, self._avisou_grito = t + GRITO_CADA, False

    def _levantar(self, c: Criatura, ate: float) -> None:
        """Quem bateu até o último instante está perto demais quando ele se levanta."""
        if self.t >= ate - GOLPES["impeto"][1] and not self._vai_levantar:
            self._vai_levantar = True
            self._cair_em("impeto", c.pos)

    # --- mover e bater -------------------------------------------------------------------------------------------------------
    def _mirar(self, c: Criatura, pid: Optional[str]) -> None:
        if pid != c.alvo:
            c.alvo = pid
            if pid is not None:
                self._ev("alvo_da_criatura", criatura=c.id, jogador=pid)

    def _perseguir(self, c: Criatura, pos: tuple[float, float], j: Optional[Jogador]) -> None:
        t, k = self.t, self.fase - 1
        d = _dist(c.pos, pos)
        if d > ALCANCE - 0.7:
            ate = self.terreno.livre_perto(pos) or pos
            self._andar(c, ate, VELOCIDADE[k] * PASSO, ALCANCE - 0.9 if ate == pos else 0.0)
            d = _dist(c.pos, pos)
        if t < c.proximo_ataque:
            return
        if d <= ALCANCE:
            c.ataques += 1
            c.proximo_ataque = t + ENTRE_GOLPES[k]
            if c.ataques % 3 == 0:
                self._cair_em("mao", pos)
                c.proximo_ataque += GOLPES["mao"][1] * 0.6
            elif j is not None and _dist(c.pos, j.pos) <= ALCANCE + 0.4:
                parado = self.fase == 3 and self.barulho[j.pid] < OUVE
                self._bater(j, 1.6 if parado else 1.0, "soco")
        elif d > 11.0 and t >= self._pedra_em:
            self._pedra_em = t + 6.0
            self._cair_em("pedra", pos)

    # --- o outro fim ----------------------------------------------------------------------------------------------------------------
    def _em_paz(self, dentro: list[Jogador]) -> bool:
        calados = (self.fase == 2 and len(dentro) >= max(PAZ_PESSOAS, self.tamanho // 4) and len(dentro) == len(self.jogadores) and self.t >= self.parado_ate
                   and all(j.embainhada and self.barulho.get(j.pid, 0.0) < OUVE and PAZ_MINIMA <= _dist(j.pos, self.ele.pos) <= PAZ_LONGE and j.pid not in self.agiram
                       for j in dentro))
        if not calados:
            self._calados_desde, self._sinal_da_paz = -1.0, 0
            return False
        if self._calados_desde < 0:
            self._calados_desde = self.t
        ha = self.t - self._calados_desde
        if self._sinal_da_paz < len(GUARDIAO_CALA) and ha >= PAZ_SEGUNDOS * (self._sinal_da_paz + 1) / (len(GUARDIAO_CALA) + 1):
            self._ev("guardiao_fala", oque="cala", texto=GUARDIAO_CALA[self._sinal_da_paz])
            self._sinal_da_paz += 1
        if ha >= PAZ_SEGUNDOS:
            self._vencer(em_paz=True)
            return True
        return False

    # --- o que se vê ---------------------------------------------------------------------------------------------------------------------
    def retrato(self, pid: str, desde: int = 0) -> dict[str, Any]:
        r, t = super().retrato(pid, desde), self.t
        luta = self.ele.estado == "combate"
        pedindo = luta and self._avisou_pedido and t >= self.pedido_em
        gritando = luta and self._avisou_grito and t >= self.grito_em
        resta = lambda x: round(max(0.0, x - t), 2)
        r["guardiao"] = {
            "fase": self.fase, "luta": luta, "vencido": self.vencida, "eco": self.eco, "vida": round(self.vida / self.vida_total, 4),
            "barulho": round(self.barulho.get(pid, 0.0) / 100.0, 3), "ouve": OUVE / 100.0,
            "barulhos": [{"id": p, "barulho": round(b / 100.0, 2)} for p, b in self.barulho.items() if p != pid],
            "tapando": resta(self.batida_ate), "exausto": resta(self.exausto_ate), "mudando": resta(self.parado_ate),
            "pedido": {"aviso": resta(self.pedido_em + AVISO_DO_PEDIDO) if pedindo else 0.0, "resta": resta(self.pedido_em + AVISO_DO_PEDIDO + PEDIDO_DURA) if pedindo else 0.0},
            "grito": {"resta": resta(self.grito_em + AVISO_DO_GRITO) if gritando else 0.0, "total": AVISO_DO_GRITO},
            "abrigos": list(self.abrigos), "correntes": [{"id": k, "pronta": t >= q and self.fase < 3} for k, q in self.prontas.items()],
            "peso": {"resta": resta(self.peso_ate), "total": AVISO_DO_PESO, "precisa": self.maos, "raio": RAIO_DO_PESO,
                     "lugares": [{"pos": list(p), "ha": len(self._debaixo(k, self.no_salao()))} for k, p in enumerate(PESOS)]} if luta and self.peso_ate > t else {"resta": 0.0},
            "quantos": len(self.no_salao()), "tamanho": self.tamanho,
            "fechada": self._fechada(),
            "pancadas": [{"pos": [round(p["pos"][0], 2), round(p["pos"][1], 2)], "raio": p["raio"], "resta": resta(p["ate"]), "total": p["total"], "tipo": p["tipo"]} for p in self.pancadas]}
        return r
