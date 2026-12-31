"""O Cavaleiro da Dívida: um golpe oferecido hoje, e devolvido um ano do mundo depois.

É um encontro de uma pessoa só: cada jogador tem o seu, e os outros não o veem. O que fica guardado no personagem é o dicionário
`divida`; o `Encontro` é o que acontece enquanto ele está no campo.

  (nada) ─ conduta ─▶ oferta ─ golpe ─▶ devida ─ um ano ─▶ cobranca ─▶ ajoelhar: paz
                        └ ir embora                             ├──────▶ cruzar espadas: duelo
                                                                └──────▶ não aparecer: ele vem buscar

O caminho até ele é segredo. Nenhuma rota, erro ou documento público diz o que o traz: só as pistas do mundo dizem.
Todo fim salda a conta e deixa o personagem livre para tudo, inclusive para encontrá-lo de novo.
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Optional

from .bestiario import Monstro
from .historia import (CAVALEIRO_COBROU, CAVALEIRO_DIA, CAVALEIRO_DUELO, CAVALEIRO_ERGUEU, CAVALEIRO_FUGIU, CAVALEIRO_GOLPE, CAVALEIRO_OFERTA,
                       CAVALEIRO_PAZ, CAVALEIRO_RECUSA, CAVALEIRO_VENCIDO, CAVALEIRO_VISTO)
from .zona_viva import Criatura, Jogador, ZonaViva, _dist

ANO = 360                          # dias do mundo entre o golpe e a cobrança
CAPELA = (-24.0, -29.0, -16.5, -23.0)  # x0, z0, x1, z1, por dentro das paredes; a abertura é a leste
ALTAR = (-21.4, -26.0)              # onde ele se ajoelha, e onde espera
DIANTE = (-19.4, -26.0)
PERTO = 3.4
LONGE_DEMAIS = 11.0                # sair daqui durante a oferta é recusar
ESPERA_NA_CAPELA = 8.0             # s parado, de espada guardada, diante do altar, antes de ele se ajoelhar
TEMPO_DE_ERGUER = 2.5              # s até a espada chegar ao alto
DESCANSO = 3                       # dias até ele voltar a se oferecer, depois de uma recusa
PRAZO_DO_DIA = 300.0               # s de jogo, depois de vencida a conta, até ele ir buscar quem não veio
TEMPO_DE_JOELHOS = 5.0
VISITA_CADA, VISITA_DURA = 50.0, 14.0
DISTANCIA_NO_COMECO, DISTANCIA_NO_FIM = 42.0, 9.0
# no duelo, a força dele em relação à de quem o golpeou: quem bateu leve enfrenta um homem cansado
# paredes e altar, em metros do servidor: o gerador da cena as ergue, e o mapa de chão as respeita
PAREDES = ((-24.6, -29.6, -23.9, -22.4), (-24.6, -29.6, -16.0, -28.9), (-24.6, -23.1, -16.0, -22.4), (-16.7, -29.6, -16.0, -27.4),
           (-16.7, -24.6, -16.0, -22.4), (-23.4, -26.9, -22.5, -25.1))
FORCA_MINIMA, FORCA_DO_GOLPE, FORCA_DE_QUEM_FUGIU = 0.62, 0.5, 1.2
VIDA_NO_DUELO = 4.5                # é uma luta para ser lembrada, não um abate
MAO = 0.5                          # os golpes comuns dele são medidos; o que pesa é a devolução
PERIGO = 0.45
ID = "cavaleiro"
MONSTRO = "cavaleiro_da_divida"


def na_capela(p: tuple[float, float]) -> bool:
    return CAPELA[0] <= p[0] <= CAPELA[2] and CAPELA[1] <= p[1] <= CAPELA[3]


def nova() -> dict[str, Any]:
    return {"fase": "", "levantou": False, "acompanhou": False, "forca": 0.0, "vence": 0, "espera": 0, "sem_vir": 0.0, "vezes": 0}


def lida(guardada: dict[str, Any]) -> dict[str, Any]:
    """A conta que veio do banco: chaves que o código já não conhece saem (as condutas antigas não valem mais, e não ficam guardadas)."""
    d = nova()
    d.update({k: v for k, v in guardada.items() if k in d})
    return d


def anotar(d: dict[str, Any], o_que: str, sim: bool = True) -> None:
    """A conduta que ele observa. Só conta enquanto não há conta aberta."""
    if d["fase"] == "":
        d[o_que] = sim


class Encontro:
    """`ao_saldar(pid, como)` com como = paz | venceu | caiu. Em `paz`, devolve o texto a mais que o mundo tem a dizer."""

    def __init__(self, divida: dict[str, Any], ano: int, ao_saldar: Callable[[str, str], str]):
        self.d, self.ano, self.ao_saldar = divida, max(1, ano), ao_saldar
        self.rng = random.Random()
        self.pos = ALTAR
        self.some_em = -1.0                # ele ainda está à vista depois do golpe, até este instante
        self.ergueu = self.ajoelhou = None
        self.de_joelhos_em = DIANTE
        self.visita: Optional[tuple[float, float]] = None
        self.visita_ate = -1.0
        self.proxima_visita = 12.0
        self.ja_viu = False
        self.antes: Optional[float] = None
        self.quieto = 0.0                  # s que a pessoa está parada na capela, de espada guardada
        self.onde_estava: Optional[tuple[float, float]] = None
        if divida["fase"] in ("joelhos", "duelo"):      # a conexão caiu no meio: ele ainda espera
            divida["fase"] = "cobranca"
        elif divida["fase"] == "oferta":
            divida["fase"] = ""

    # --- o que anda sozinho --------------------------------------------------------------------------------
    def passar(self, viva: ZonaViva, j: Jogador, dia: int) -> None:
        d, t = self.d, viva.t
        dt = min(1.0, t - self.antes) if self.antes is not None else 0.0
        self.antes = t
        fase = d["fase"]
        quieta = j.embainhada and na_capela(j.pos) and _dist(j.pos, ALTAR) <= 6.0 and not j.caido(t) and not viva.em_combate(j.pid)
        if not quieta or self.onde_estava is None or _dist(j.pos, self.onde_estava) > 0.5:     # andar de leve, ou rondar, recomeça a espera
            self.onde_estava, self.quieto = (j.pos if quieta else None), 0.0
        else:
            self.quieto += dt
        if fase == "":
            if (d["levantou"] and d["acompanhou"] and dia >= d["espera"] and self.quieto >= ESPERA_NA_CAPELA
                    and not j.caido(t) and not viva.em_combate(j.pid)):
                d["fase"] = "oferta"
                self._dizer(viva, j, "oferta", CAVALEIRO_OFERTA)
        elif fase == "oferta":
            if _dist(j.pos, ALTAR) > LONGE_DEMAIS or j.caido(t):
                d["fase"], d["espera"], self.ergueu = "", dia + DESCANSO, None
                self._dizer(viva, j, "recusa", CAVALEIRO_RECUSA)
        elif fase == "devida":
            if dia >= d["vence"]:
                d["fase"], d["sem_vir"], self.visita = "cobranca", 0.0, None
                self._dizer(viva, j, "dia", CAVALEIRO_DIA)
            else:
                self._visitar(viva, j, dia)
        elif fase == "cobranca":
            d["sem_vir"] += dt
            if d["sem_vir"] >= PRAZO_DO_DIA and not j.caido(t):
                self._dizer(viva, j, "fugiu", CAVALEIRO_FUGIU)
                self._duelar(viva, j, perto_de=j.pos, castigo=FORCA_DE_QUEM_FUGIU)
        elif fase == "joelhos":
            if _dist(j.pos, self.de_joelhos_em) > 0.9 or not j.embainhada:
                self._dizer(viva, j, "ergueu", CAVALEIRO_ERGUEU)
                self._duelar(viva, j)
            elif t >= self.ajoelhou + TEMPO_DE_JOELHOS:
                j.hp = max(1.0, j.hp * (1.0 - d["forca"]))
                j.ultimo_dano = t
                self.some_em = t + 7.0
                self._saldar(viva, j, "paz", CAVALEIRO_PAZ)
        elif fase == "duelo":
            c = viva.criatura(ID, j.pid)
            c = c if c is not None and c.dono == j.pid else None
            if c is None:
                d["fase"] = "cobranca"
            elif not c.viva:
                self._tirar(viva, j.pid)
                self._saldar(viva, j, "venceu", CAVALEIRO_VENCIDO)
            elif j.caido(t):
                self._tirar(viva, j.pid)
                self._saldar(viva, j, "caiu", CAVALEIRO_COBROU)

    # --- o que a pessoa faz --------------------------------------------------------------------------------
    def usar(self, viva: ZonaViva, j: Jogador, oque: str, dia: int) -> Optional[str]:
        """None se valeu; senão, o motivo (o mesmo para tudo o que não cabe agora)."""
        d, t = self.d, viva.t
        if j.caido(t):
            return "você caiu"
        perto = _dist(j.pos, ALTAR) <= PERTO
        if oque == "erguer" and d["fase"] == "oferta" and perto:
            self.ergueu, j.embainhada = t, False
        elif oque == "golpear" and d["fase"] == "oferta" and self.ergueu is not None and perto:
            d["forca"] = round(max(0.1, min(1.0, (t - self.ergueu) / TEMPO_DE_ERGUER)), 3)
            d["fase"], d["vence"], d["levantou"], d["acompanhou"], self.ergueu = "devida", dia + self.ano, False, False, None
            self.some_em, self.proxima_visita = t + 6.0, t + 25.0
            self._dizer(viva, j, "golpe", CAVALEIRO_GOLPE, forca=d["forca"])
        elif oque == "ajoelhar" and d["fase"] == "cobranca" and perto:
            if not j.embainhada:
                return "a sua mão ainda está na espada"
            d["fase"], self.ajoelhou, self.de_joelhos_em = "joelhos", t, j.pos
            viva._ev("cavaleiro", para=j.pid, momento="joelhos", texto="")
        elif oque == "desafiar" and d["fase"] == "cobranca" and perto and not j.embainhada:
            self._dizer(viva, j, "duelo", CAVALEIRO_DUELO)
            self._duelar(viva, j)
        else:
            return "não há nada assim aqui"
        return None

    def mudou_de_zona(self, t: float) -> None:
        """A pessoa passou para outra zona, de relógio próprio: o que o Cavaleiro media no tempo da outra recomeça agora (`t` é o da zona nova)."""
        self.antes, self.visita, self.visita_ate, self.some_em, self.proxima_visita = None, None, -1.0, -1.0, t + 12.0

    def sair(self, viva: ZonaViva, pid: str) -> None:
        """A pessoa deixou a zona: o duelo, se havia, fica para quando ela voltar."""
        self._tirar(viva, pid)

    # --- por dentro ----------------------------------------------------------------------------------------
    def _dizer(self, viva: ZonaViva, j: Jogador, momento: str, texto: str, **k: Any) -> None:
        viva._ev("cavaleiro", para=j.pid, momento=momento, texto=texto, **k)

    def _saldar(self, viva: ZonaViva, j: Jogador, como: str, texto: str) -> None:
        vezes = self.d["vezes"] + 1
        self.d.clear()
        self.d.update(nova(), vezes=vezes)
        extra = self.ao_saldar(j.pid, como)
        self._dizer(viva, j, como, f"{texto} {extra}".strip())

    def _visitar(self, viva: ZonaViva, j: Jogador, dia: int) -> None:
        """De vez em quando ele aparece ao longe, parado, olhando. A cada estação, um pouco mais perto."""
        t = viva.t
        if self.visita is not None:
            if t >= self.visita_ate or _dist(j.pos, self.visita) < 0.55 * self._distancia(dia):
                self.visita, self.proxima_visita = None, t + VISITA_CADA * self.rng.uniform(0.7, 1.3)
            return
        if t < self.proxima_visita or j.caido(t) or viva.em_combate(j.pid):
            return
        for _ in range(16):
            a, r = self.rng.uniform(0, 2 * math.pi), self._distancia(dia)
            p = (round(j.pos[0] + r * math.cos(a), 2), round(j.pos[1] + r * math.sin(a), 2))
            if viva.terreno is None or viva.terreno.livre(p):
                self.visita, self.visita_ate = p, t + VISITA_DURA
                if not self.ja_viu:
                    self.ja_viu = True
                    self._dizer(viva, j, "visto", CAVALEIRO_VISTO)
                return
        self.proxima_visita = t + 5.0

    def _distancia(self, dia: int) -> float:
        falta = max(0.0, min(1.0, (self.d["vence"] - dia) / self.ano))
        return DISTANCIA_NO_FIM + (DISTANCIA_NO_COMECO - DISTANCIA_NO_FIM) * falta

    def _duelar(self, viva: ZonaViva, j: Jogador, perto_de: Optional[tuple[float, float]] = None, castigo: float = 1.0) -> None:
        self._tirar(viva, j.pid)
        ponto = ALTAR
        if perto_de is not None:
            ponto = (perto_de[0] + 4.0, perto_de[1])
            if viva.terreno is not None:
                ponto = viva.terreno.livre_perto(ponto) or perto_de
        poder = viva._poder(j, True) * (FORCA_MINIMA + FORCA_DO_GOLPE * self.d["forca"]) * castigo
        m = Monstro(MONSTRO, "O Cavaleiro da Dívida", viva.zona, PERIGO, (), "normal", True, 1.0)
        c = Criatura(ID, ponto, dono=j.pid, cobra=True, mao=MAO)
        viva.criaturas.append(c)
        viva._vestir_criatura(c, m, poder / (0.8 + 3.2 * PERIGO), True)
        c.vida_total *= VIDA_NO_DUELO
        c.vida = c.vida_total
        j.hp = max(j.hp, 100.0)                     # ele não luta com quem já chegou caindo
        j.embainhada = False
        viva._provocar(c, j.pid, 1.0)
        c.proximo_ataque = viva.t + 2.0
        self.d["fase"] = "duelo"

    @staticmethod
    def _tirar(viva: ZonaViva, pid: str) -> None:
        viva.criaturas = [c for c in viva.criaturas if not (c.id == ID and c.dono == pid)]

    # --- o que se vê ---------------------------------------------------------------------------------------
    def retrato(self, viva: ZonaViva, j: Jogador, dia: int) -> dict[str, Any]:
        d, t = self.d, viva.t
        fase = d["fase"]
        pos, postura, pode = None, "", ""
        perto = _dist(j.pos, ALTAR) <= PERTO
        if t < self.some_em and fase in ("devida", ""):
            pos, postura = ALTAR, "ajoelhado" if fase == "devida" else "de_pe"
        elif fase == "oferta":
            pos, postura, pode = ALTAR, "ajoelhado", "golpear" if perto else ""
        elif fase == "devida" and self.visita is not None:
            pos, postura = self.visita, "de_pe"
        elif fase == "cobranca":
            pos, postura = ALTAR, "espada"
            pode = "" if not perto else "ajoelhar" if j.embainhada else "desafiar"
        elif fase == "joelhos":
            pos, postura = ALTAR, "golpe"
        marca = fase in ("devida", "cobranca", "joelhos", "duelo")
        return {"pos": list(pos) if pos else None, "postura": postura, "pode": pode, "marca": marca, "chamando": fase == "cobranca",
                "capela": list(ALTAR) if fase == "cobranca" else None,
                "passou": round(1.0 - max(0.0, min(1.0, (d["vence"] - dia) / self.ano)), 3) if marca else 0.0,
                "ajoelhado": fase == "joelhos"}
