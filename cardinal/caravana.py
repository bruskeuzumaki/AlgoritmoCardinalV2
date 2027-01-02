"""A caravana: uma carroça e dois carregadores entre a vila e o Pouso, indo e voltando pela estrada.

Quem anda ao lado ouve histórias, e é quem ela tem quando os lobos saem do mato. Se ninguém vai junto, ela vai assim mesmo, e às
vezes não chega. Ninguém é obrigado, nada se aceita num quadro: acompanhar é andar perto, desistir é parar de andar.
A que vem do Pouso traz ferro para a vila; o serviço cuida disso (no máximo uma vez por dia do mundo, para a estrada não virar mina).
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Optional

from . import andar
from .bestiario import BESTIARIO
from .historia import CARAVANA_ATAQUE, CARAVANA_CHEGOU, CARAVANA_CONVERSA, CARAVANA_PARTE, CARAVANA_PERDEU, CARAVANA_SALVA
from .zona_viva import PASSO, Criatura, ZonaViva

ROTA: tuple[andar.Ponto, ...] = ((-4, -22), *(p for p in andar.ESTRADA if p[1] > -716), (17, -712))
TRECHOS = [math.dist(a, b) for a, b in zip(ROTA, ROTA[1:])]
COMPRIMENTO = sum(TRECHOS)
VELOCIDADE = 3.4                 # m/s: dá para acompanhar sem correr o tempo todo
DESCANSO = 75.0                  # s parada em cada ponta
PERTO = 16.0                     # m: está acompanhando
DEFENDE = 45.0                   # m: conta como alguém por perto na hora do ataque
PARTE_DO_CAMINHO = 0.4           # quanto é preciso ter andado junto para dividir o pagamento
LOBOS = (2, 5)                   # de quantos a quantos
SAQUE = 0.011                    # da carga, por segundo, por lobo em cima da carroça
DESISTEM = 80.0                  # s até os lobos cansarem
CHANCE_SOZINHA = 0.5             # de chegar, quando é atacada sem ninguém por perto
EMBOSCADAS = (0.30, 0.78)        # entre que pontos do caminho
ENTRE_HISTORIAS = (28.0, 46.0)   # s


def ponto(s: float) -> tuple[andar.Ponto, andar.Ponto]:
    """(onde, para que lado) a `s` metros da vila."""
    s = max(0.0, min(COMPRIMENTO - 1e-6, s))
    for (a, b), d in zip(zip(ROTA, ROTA[1:]), TRECHOS):
        if s <= d:
            k = s / d
            return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        s -= d
    raise AssertionError("fora da rota")


class Caravana:
    def __init__(self, semente: int, ao_chegar: Callable[[str, float, list[str]], None], ao_perder: Callable[[str, list[str]], None]):
        """`ao_chegar(destino, carga, pids)` e `ao_perder(destino, pids)`: o que isso muda fora da estrada é com quem chamou."""
        self.rng = random.Random(semente)
        self.ao_chegar, self.ao_perder = ao_chegar, ao_perder
        self.s, self.sentido = 0.0, 1                    # metros da vila; 1 = descendo para o Pouso
        self.estado, self.ate = "parada", DESCANSO
        self.carga = 1.0
        self.emboscada: Optional[float] = None
        self.lobos: list[Criatura] = []
        self.juntos: dict[str, float] = {}               # pid -> metros andados ao lado, só nesta viagem: é o que diz quem a trouxe
        self.andados: dict[str, float] = {}              # pid -> metros ao lado em todas as viagens: as missões somam a diferença, e quem guarda é a pessoa
        self.proxima_historia = 0.0
        self.historias: list[str] = []
        self.do_dia: Callable[[], tuple[str, ...]] = tuple      # o que os carregadores têm a contar por causa do que anda pelo Andar
        self._n = 0

    # --- o que se vê ------------------------------------------------------------------------------
    @property
    def destino(self) -> str:
        return "pouso" if self.sentido > 0 else "vila"

    @property
    def pos(self) -> andar.Ponto:
        return ponto(self.s)[0]

    def retrato(self, viva: ZonaViva, pid: str) -> Optional[dict[str, Any]]:
        (x, z), (dx, dz) = ponto(self.s)
        if math.dist(viva.jogadores[pid].pos, (x, z)) > 170.0:
            return None
        return {"pos": [round(x, 2), round(z, 2)], "rumo": [round(dx * self.sentido, 3), round(dz * self.sentido, 3)], "estado": self.estado, "carga": round(self.carga, 2),
                "destino": self.destino, "junto": math.dist(viva.jogadores[pid].pos, (x, z)) <= PERTO,
                "parte_em": round(max(0.0, self.ate - viva.t), 1) if self.estado == "parada" else 0.0,
                "andou": round(min(1.0, self.juntos.get(pid, 0.0) / (COMPRIMENTO * PARTE_DO_CAMINHO)), 2)}

    # --- a cada passo da zona -----------------------------------------------------------------------
    def passar(self, viva: ZonaViva) -> None:
        t, onde = viva.t, self.pos
        perto = [p for p, j in viva.jogadores.items() if not j.caido(t) and math.dist(j.pos, onde) <= PERTO]
        self._limpar(viva)
        if self.estado == "parada":
            if t >= self.ate:
                self._partir(viva, perto)
        elif self.estado == "andando":
            self.s += VELOCIDADE * PASSO * self.sentido
            for p in perto:
                self.juntos[p] = self.juntos.get(p, 0.0) + VELOCIDADE * PASSO
                self.andados[p] = self.andados.get(p, 0.0) + VELOCIDADE * PASSO
            if self.emboscada is not None and (self.s - self.emboscada) * self.sentido >= 0:
                self.emboscada = None
                self._emboscar(viva)
            elif perto and t >= self.proxima_historia:
                self._contar(viva, perto)
            if not 0.0 < self.s < COMPRIMENTO:
                self._chegar(viva)
        else:
            self._resistir(viva)

    def _dizer(self, viva: ZonaViva, momento: str, texto: str, ate: float = 60.0) -> None:
        onde = self.pos
        for p, j in viva.jogadores.items():
            if math.dist(j.pos, onde) <= ate:
                viva._ev("caravana", para=p, momento=momento, texto=texto, destino=self.destino)

    def _partir(self, viva: ZonaViva, perto: list[str]) -> None:
        self.estado, self.carga, self.juntos = "andando", 1.0, {}
        self.emboscada = COMPRIMENTO * self.rng.uniform(*EMBOSCADAS)
        self.proxima_historia = viva.t + 12.0
        self._dizer(viva, "parte", self.rng.choice(CARAVANA_PARTE))

    def _contar(self, viva: ZonaViva, perto: list[str]) -> None:
        if not self.historias:
            self.historias = [*CARAVANA_CONVERSA, *("" for _ in self.do_dia())]      # a do dia se escolhe na hora de contar: até lá, ela pode ter mudado
            self.rng.shuffle(self.historias)
        texto = self.historias.pop()
        if not texto:
            texto = self.rng.choice(self.do_dia() or CARAVANA_CONVERSA)
        for p in perto:
            viva._ev("caravana", para=p, momento="conversa", texto=texto, destino=self.destino)
        self.proxima_historia = viva.t + self.rng.uniform(*ENTRE_HISTORIAS)

    def _emboscar(self, viva: ZonaViva) -> None:
        onde = self.pos
        defesa = [p for p, j in viva.jogadores.items() if not j.caido(viva.t) and math.dist(j.pos, onde) <= DEFENDE]
        if not defesa:
            if self.rng.random() > CHANCE_SOZINHA:
                self._perder(viva)
            return
        lobo = next(m for m in BESTIARIO if m.id == "lobo_cinzento")
        quantos = max(LOBOS[0], min(LOBOS[1], 1 + len(defesa)))
        for k in range(quantos):
            for _ in range(24):
                a, r = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(11.0, 17.0)
                p = (onde[0] + r * math.cos(a), onde[1] + r * math.sin(a))
                if viva.terreno is None or (viva.terreno.livre(p) and viva.terreno.caminho(p, onde) is not None):
                    break
            else:
                continue
            self._n += 1
            c = Criatura(f"cv{self._n}", p)
            viva.criaturas.append(c)
            viva._vestir_criatura(c, lobo, lobo.patamar, True)           # de passagem: não conta no território
            c.foge = False
            self.lobos.append(c)
        if not self.lobos:
            return
        self.estado, self.ate = "atacada", viva.t + DESISTEM
        self._dizer(viva, "ataque", self.rng.choice(CARAVANA_ATAQUE))

    def _resistir(self, viva: ZonaViva) -> None:
        onde = self.pos
        vivos = [c for c in self.lobos if c.viva]
        for c in vivos:
            if c.estado == "ociosa":                                      # escolhe quem estiver mais perto; sem ninguém, rói a carga
                alvos = [(math.dist(j.pos, c.pos), p) for p, j in viva.jogadores.items() if not j.caido(viva.t)]
                if alvos and min(alvos)[0] < 26.0:
                    viva._provocar(c, min(alvos)[1], 1.0)
            if math.dist(c.pos, onde) < 18.0:
                self.carga = max(0.0, self.carga - SAQUE * PASSO)
        if self.carga <= 0.0:
            self._perder(viva)
        elif not vivos or viva.t >= self.ate:
            self._dispersar(viva)
            self.estado, self.proxima_historia = "andando", viva.t + 14.0
            self._dizer(viva, "salva", self.rng.choice(CARAVANA_SALVA))

    def _perder(self, viva: ZonaViva) -> None:
        """Sem carga não há pagamento, mas a carroça segue: a estrada não fica sem caravana."""
        self._dispersar(viva)
        self.carga, self.estado = 0.0, "andando"
        self._dizer(viva, "perdeu", self.rng.choice(CARAVANA_PERDEU))
        self.ao_perder(self.destino, sorted(self.juntos))

    def _chegar(self, viva: ZonaViva) -> None:
        self.s = COMPRIMENTO if self.sentido > 0 else 0.0
        onde = self.pos
        if self.carga > 0.0:
            vieram = sorted(p for p, m in self.juntos.items() if m >= COMPRIMENTO * PARTE_DO_CAMINHO and p in viva.jogadores and math.dist(viva.jogadores[p].pos, onde) <= 60.0)
            self._dizer(viva, "chegou", self.rng.choice(CARAVANA_CHEGOU))
            self.ao_chegar(self.destino, self.carga, vieram)
        self.sentido, self.estado, self.ate = -self.sentido, "parada", viva.t + DESCANSO
        self.carga, self.juntos, self.emboscada = 1.0, {}, None

    def _dispersar(self, viva: ZonaViva) -> None:
        for c in self.lobos:
            if c.viva:
                for j in viva.jogadores.values():
                    if j.engajado == c.id:
                        j.engajado = None
                viva.criaturas = [o for o in viva.criaturas if o is not c]
        self.lobos = [c for c in self.lobos if not c.viva]

    def _limpar(self, viva: ZonaViva) -> None:
        """Lobo de emboscada não renasce: fica um instante caído e some."""
        for c in self.lobos:
            if not c.viva and c.renasce_em < math.inf:
                c.renasce_em, c.proxima_vagada = math.inf, viva.t + 4.0
        sai = {id(c) for c in self.lobos if not c.viva and viva.t >= c.proxima_vagada and c.renasce_em == math.inf}
        if sai:
            viva.criaturas = [c for c in viva.criaturas if id(c) not in sai]
            self.lobos = [c for c in self.lobos if id(c) not in sai]
