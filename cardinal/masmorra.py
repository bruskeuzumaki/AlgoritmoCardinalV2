"""O Depósito do Rei Golem: uma masmorra para um grupo, sobre a mesma simulação da zona viva.

Cada grupo (ou quem entra sozinho) tem a sua, que some quando o último sai. A PLANTA daqui é a única: dela saem o chão do
servidor e a geometria que o jogador vê (cliente-unreal/Fonte/gerar_cena.py).

  1. Sala do minério: três trabalhadores de pedra. Vencidos, a porta abre.
  2. Sala das medidas: três placas com sinais. A porta diz a ordem em letras; errar chama companhia.
  3. Salão do capataz: o Rei Golem. A couraça dele quase não cede; a pancada no chão tem aviso e derruba o que estiver no
     caminho, inclusive as colunas, e é embaixo de uma coluna que a couraça racha.

Há outro jeito de passar pelo capataz. Ele fica só aqui no servidor: nenhuma resposta, erro ou rota o denuncia.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Optional

from .bestiario import BESTIARIO
from .terreno import Terreno
from .zona_viva import Criatura, Jogador, ZonaViva, _dist

MONSTROS = {m.id: m for m in BESTIARIO}

# --- a planta, em metros (x = leste, z = para dentro) ------------------------------------------------------
SALAS = ((-5.0, -6.0, 5.0, 8.0), (-2.0, 8.0, 2.0, 16.0), (-12.0, 16.0, 12.0, 38.0), (-2.0, 38.0, 2.0, 42.0), (-9.0, 42.0, 9.0, 58.0),
         (-2.0, 58.0, 2.0, 66.0), (-16.0, 66.0, 16.0, 98.0))
ENTULHO = ((-4.0, 24.0, -1.0, 27.0), (4.0, 30.0, 7.0, 33.0), (-10.5, 31.0, -7.5, 34.0))       # montes de minério
COLUNAS = ((-8.0, 75.0), (8.0, 75.0), (-8.0, 90.0), (8.0, 90.0))
RAIO_DA_COLUNA = 1.1
PLACAS = {"VEL": (-6.0, 50.0), "KAR": (6.0, 50.0), "ANDRO": (0.0, 54.0)}
GONGO = (0.0, 96.0)
PORTAS = {"minerio": 40.0, "medidas": 62.0}                  # z de cada porta, nos vãos de 4 m
CHEGADA = (0.0, -2.0)
SAIDA = (0.0, -5.0)                                           # de onde se volta ao campo
FUNDO = (0.0, 93.0)                                           # atalho de volta, depois da vitória
BOCA = (21.5, 1.0)                                            # no Campo Aberto: onde se entra
DIANTE_DA_BOCA = (18.5, 1.0)                                  # no Campo Aberto: onde se reaparece
CORPO = 0.42                                                  # meia largura de quem anda
CELULA = 0.5

ALCANCE_DE_USAR = 3.4
AGGRO = 0.55                      # o teto baixo abafa o barulho: eles notam de mais perto que no campo
MAIS_VIDA_POR_PESSOA = 0.7
COURACA = 0.35                    # quanto do golpe passa pela couraça inteira
RACHADA = 1.6                     # e quando ela racha
TEMPO_RACHADA = 9.0
TONTO = 4.0
RAIO_DA_PANCADA = 4.5
AVISO_DA_PANCADA = 1.8
FORCA_DA_PANCADA = 2.8
FORCA_DO_REI = 0.6                # os golpes comuns dele são lentos e descuidados: o perigo é a pancada
VIDA_DAQUI, MAO_DAQUI = 1.5, 1.2      # quanto os bichos de lá têm e batem, comparados aos do campo. Provisório (01/01/2027): veja docs/modulos/combate.md
CHAMADOS = (0.6, 0.3)             # frações de vida em que ele chama trabalhadores

REI = "rei"
POSTOS = {"t1": ("golem_de_minerio", (-8.0, 21.0)), "t2": ("golem_de_minerio", (8.5, 26.0)), "t3": ("golem_de_minerio", (0.0, 35.0)),
          "brasa": ("elemental_de_brasa", (0.0, 47.0)), REI: ("rei_golem", (0.0, 84.0)),
          "a1": ("golem_de_minerio", (-13.0, 82.0)), "a2": ("golem_de_minerio", (13.0, 82.0))}
DA_SALA_DO_MINERIO = ("t1", "t2", "t3")
AJUDANTES = ("a1", "a2")


def _dentro(x: float, z: float) -> bool:
    return any(x0 <= x <= x1 and z0 <= z <= z1 for x0, z0, x1, z1 in SALAS)


LUZES = ((-4.2, -4.8), (4.2, -4.8), (-11.0, 17.0), (11.0, 17.0), (-11.0, 37.0), (11.0, 37.0), (-8.2, 43.0), (8.2, 57.0), (-8.2, 57.0),
         (-15.0, 67.2), (15.0, 67.2), (-15.0, 82.0), (15.0, 82.0), (-7.0, 97.0), (7.0, 97.0))            # braseiros


def planta_publica() -> dict[str, Any]:
    """O que o cliente precisa para montar o lugar. Nada do que se descobre jogando."""
    return {"salas": [list(s) for s in SALAS], "colunas": [list(c) for c in COLUNAS], "portas": [[0.0, z] for z in PORTAS.values()],
            "gongo": list(GONGO), "saida": list(SAIDA), "fundo": list(FUNDO), "luzes": [list(p) for p in LUZES]}


def terreno_da_planta() -> Terreno:
    """O chão livre, já com a folga do corpo."""
    ox, oz = -18.0, -8.0
    linhas = []
    for i in range(216):
        z = oz + (i + 0.5) * CELULA
        linha = []
        for j in range(72):
            x = ox + (j + 0.5) * CELULA
            ok = all(_dentro(x + a, z + b) for a in (-CORPO, CORPO) for b in (-CORPO, CORPO))
            ok = ok and not any(x0 - CORPO < x < x1 + CORPO and z0 - CORPO < z < z1 + CORPO for x0, z0, x1, z1 in ENTULHO)
            ok = ok and all(math.dist((x, z), c) > RAIO_DA_COLUNA + CORPO for c in COLUNAS)
            ok = ok and all(math.dist((x, z), c) > 0.6 + CORPO for c in PLACAS.values())
            ok = ok and not (abs(x - GONGO[0]) < 1.7 + CORPO and abs(z - GONGO[1]) < 0.4 + CORPO)
            linha.append(ok)
        linhas.append(linha)
    return Terreno((ox, oz), CELULA, linhas)


def _em_volta(ter: Terreno, onde: tuple[float, float]) -> list[tuple[int, int]]:
    """As células que só uma coluna ocupa: nada mais do salão encosta nelas."""
    r = RAIO_DA_COLUNA + CORPO
    (i0, j0), (i1, j1) = ter._celula((onde[0] - r, onde[1] - r)), ter._celula((onde[0] + r, onde[1] + r))
    return [(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1) if math.dist(ter._centro((i, j)), onde) <= r]


def por_colunas(ter: Terreno, colunas: list[bool]) -> None:
    """Põe no chão livre só as colunas de pé. A que caiu não segura passo, nem flecha, nem magia: na tela ela já não está lá."""
    for onde, inteira in zip(COLUNAS, colunas):
        for i, j in _em_volta(ter, onde):
            ter.linhas[i][j] = not inteira


class Masmorra(ZonaViva):
    paredes = True

    def __init__(self, semente: int, ao_abater: Callable[..., Any], ao_cair: Optional[Callable[[str], None]] = None,
                 grupo_de: Optional[Callable[[str], Optional[str]]] = None,
                 ao_vencer: Optional[Callable[[list[str], bool], dict[str, dict[str, Any]]]] = None):
        self.portas = {p: False for p in PORTAS}
        self.acesas: list[str] = []
        self.colunas = [True] * len(COLUNAS)
        self.pancadas: list[dict[str, Any]] = []
        self.rachada_ate = -1.0
        self.chamados = 0
        self.vencida = False
        self._toques: list[float] = []
        self._ouviu_em = -99.0
        self.ao_vencer = ao_vencer
        super().__init__("dungeon", semente, lambda: None, ao_abater, ao_cair, grupo_de, terreno_da_planta())
        self.chegada = self.ponto_de_renascer = CHEGADA
        self.ordem = list(PLACAS)
        self.rng.shuffle(self.ordem)

    # --- quem mora aqui ------------------------------------------------------------------------------------
    def _criar_criaturas(self, semente: int) -> list[Criatura]:
        return [Criatura(cid, p, renasce_em=math.inf) for cid, (_, p) in POSTOS.items()]

    def _povoar(self, c: Criatura) -> None:
        if c.id in AJUDANTES:
            c.renasce_em = math.inf                    # só vêm quando o capataz chama
            return
        self._por(c)

    def _por(self, c: Criatura) -> None:
        self._vestir_criatura(c, MONSTROS[POSTOS[c.id][0]], MONSTROS[POSTOS[c.id][0]].patamar, False)
        c.renasce_em = math.inf

    def _vida_de(self, c: Criatura) -> float:
        return super()._vida_de(c) * VIDA_DAQUI

    def _raio(self, c: Criatura) -> float:
        return 12.0 if c.id == REI else super()._raio(c) * AGGRO

    def _renascimento(self, c: Criatura) -> float:
        return math.inf

    def _provocar(self, c: Criatura, pid: str, ameaca: float) -> None:
        self._crescer(c)
        super()._provocar(c, pid, ameaca)

    # --- o que se toca --------------------------------------------------------------------------------------
    def usar(self, j: Jogador, oque: str) -> None:
        motivo = None
        if j.caido(self.t):
            motivo = "você caiu"
        elif oque in PLACAS:
            if _dist(j.pos, PLACAS[oque]) > ALCANCE_DE_USAR:
                motivo = "chegue mais perto"
            elif self.portas["medidas"]:
                motivo = "a porta já está aberta"
        elif oque == "gongo":
            if _dist(j.pos, GONGO) > ALCANCE_DE_USAR:
                motivo = "chegue mais perto"
        else:
            motivo = "não há nada assim aqui"
        if motivo:
            self._ev("falhou", para=j.pid, id="usar", motivo=motivo)
        elif oque == "gongo":
            self._tocar()
        else:
            self._pisar_na_placa(oque)

    def _pisar_na_placa(self, palavra: str) -> None:
        if palavra in self.acesas:
            return
        if palavra == self.ordem[len(self.acesas)]:
            self.acesas.append(palavra)
            self._ev("placa", palavra=palavra, certa=True)
            if len(self.acesas) == len(self.ordem):
                self._abrir("medidas")
            return
        self.acesas = []
        self._ev("placa", palavra=palavra, certa=False)
        c = self.criatura("brasa")
        if not c.viva:
            self._por(c)

    def _tocar(self) -> None:
        self._ev("gongo", pos=list(GONGO))
        rei = self.criatura(REI)
        if self.vencida or not rei.viva:
            return
        if rei.estado == "combate" and self.t - self._ouviu_em > 6.0:
            rei.atordoada_ate = max(rei.atordoada_ate, self.t + 2.0)      # ele para, e escuta
            self._ouviu_em = self.t
        if self._toques and not 0.9 <= self.t - self._toques[-1] <= 2.6:
            self._toques = []
        self._toques.append(self.t)
        if len(self._toques) >= 3:
            rei.estado, rei.alvo, rei.renasce_em = "morta", None, math.inf
            self._vencer(sorted(self.jogadores), em_paz=True)

    def _abrir(self, porta: str) -> None:
        if not self.portas[porta]:
            self.portas[porta] = True
            self._ev("porta", porta=porta)

    def _vencer(self, pids: list[str], em_paz: bool) -> None:
        self.vencida = True
        self.pancadas = []
        for cid in AJUDANTES:
            c = self.criatura(cid)
            if c.viva:
                c.estado, c.alvo = "morta", None
        for j in self.jogadores.values():
            j.alvo = j.engajado = None
        ganhos = self.ao_vencer(pids, em_paz) if self.ao_vencer is not None else {}
        for pid in self.jogadores:
            self._ev("masmorra_vencida", para=pid, em_paz=em_paz, **ganhos.get(pid, {}))

    # --- a luta com o capataz ----------------------------------------------------------------------------------
    def _luta_de_chefe(self) -> bool:
        return not self.vencida and self.criatura(REI).estado == "combate"

    def _limite_da_luta(self) -> Optional[float]:
        return PORTAS["medidas"] - 0.5                                # quem ficou de fora espera antes do salão do capataz

    def _crescer(self, c: Criatura) -> None:
        """A vida do bicho acompanha quantas pessoas desceram, guardando a parte que ele já perdeu. Parado, refaz a conta; em luta, só cresce.

        Roda ANTES de o golpe ser descontado. Até 01/01/2027 rodava depois: quem ferisse de longe um bicho parado o deixava com a vida de uma
        pessoa só dentro de uma barra de três, e o primeiro golpe parecia quase matar."""
        total = self._vida_de(c) * (1.0 + MAIS_VIDA_POR_PESSOA * (len(self.jogadores) - 1))
        if c.vida > 0 and (c.estado == "ociosa" or c.estado == "combate" and total > c.vida_total + 1e-6):
            c.vida, c.vida_total = c.vida / c.vida_total * total, total

    def _ferir(self, j: Jogador, c: Criatura, valor: float, fonte: str) -> None:
        self._crescer(c)
        if c.id == REI:
            valor *= RACHADA if self.t < self.rachada_ate else COURACA
        super()._ferir(j, c, valor, fonte)
        if c.id == REI and c.viva and self.chamados < len(CHAMADOS) and c.vida / c.vida_total <= CHAMADOS[self.chamados]:
            a = self.criatura(AJUDANTES[self.chamados])
            self.chamados += 1
            if not a.viva:
                self._por(a)
                self._provocar(a, j.pid, 1.0)
                self._ev("chamado", criatura=a.id)
        if c.id == REI and not c.viva:
            self._vencer(sorted(c.participantes & set(self.jogadores)), em_paz=False)
        if c.id in DA_SALA_DO_MINERIO and not any(self.criatura(x).viva for x in DA_SALA_DO_MINERIO):
            self._abrir("minerio")

    def _porta_no_meio(self, a: tuple[float, float], b: tuple[float, float]) -> bool:
        return any(not self.portas[p] and min(a[1], b[1]) < z <= max(a[1], b[1]) for p, z in PORTAS.items())

    def _pode_levar(self, j: Jogador, para: tuple[float, float]) -> bool:
        return not self._porta_no_meio(j.pos, para) and not self._fora_do_limite(j, para)

    def _longe_ve(self, a: tuple[float, float], b: tuple[float, float]) -> bool:
        return not self._porta_no_meio(a, b) and super()._longe_ve(a, b)

    def _voz_passa(self, c: Criatura, j: Jogador) -> bool:
        return not self._porta_no_meio(c.pos, j.pos)              # porta fechada abafa até grito

    def _golpe_especial(self, c: Criatura, j: Jogador) -> bool:
        if c.id != REI:
            return False
        ate = self.t + AVISO_DA_PANCADA
        self.pancadas.append({"pos": j.pos, "ate": ate})
        c.atordoada_ate = max(c.atordoada_ate, ate)                       # ergue os braços e não anda
        c.proximo_ataque = ate + self._intervalo(c.monstro, j)
        self._ev("pancada", criatura=c.id, pos=[round(j.pos[0], 2), round(j.pos[1], 2)], raio=RAIO_DA_PANCADA, ate=round(ate, 3), jogador=j.pid)
        return True

    def _forca(self, c: Criatura) -> float:
        return MAO_DAQUI * (FORCA_DO_REI if c.id == REI else 1.0)

    def _cair_a_pancada(self, p: dict[str, Any]) -> None:
        rei = self.criatura(REI)
        self._ev("pancada_caiu", pos=[round(p["pos"][0], 2), round(p["pos"][1], 2)])
        for j in list(self.jogadores.values()):
            if not j.caido(self.t) and _dist(j.pos, p["pos"]) <= RAIO_DA_PANCADA:
                self._acertar(rei, j, FORCA_DA_PANCADA / FORCA_DO_REI, "pancada")
        for i, (inteira, onde) in enumerate(zip(self.colunas, COLUNAS)):
            if inteira and _dist(onde, p["pos"]) <= RAIO_DA_PANCADA + RAIO_DA_COLUNA:
                self.colunas[i] = False
                por_colunas(self.terreno, self.colunas)
                self.rachada_ate = self.t + TEMPO_RACHADA
                rei.atordoada_ate = self.t + TONTO
                self._ev("coluna", qual=i)
                break                                                      # uma por pancada: as outras ainda servem

    def _passo(self) -> None:
        rei = self.criatura(REI)
        for j in self.jogadores.values():                                   # porta fechada não se atravessa
            for p, z in PORTAS.items():
                if not self.portas[p] and j.pos[1] < z and j.desejado[1] > z - 1.0:
                    j.desejado = (j.desejado[0], z - 1.0)
        antes = rei.estado
        super()._passo()
        for p in [p for p in self.pancadas if self.t + 1e-9 >= p["ate"]]:
            self.pancadas.remove(p)
            if rei.viva:
                self._cair_a_pancada(p)
        if antes == "combate" and rei.estado == "voltando":                  # ninguém de pé: ele arruma a casa e espera
            self.colunas = [True] * len(COLUNAS)
            por_colunas(self.terreno, self.colunas)
            self.pancadas, self.chamados, self.rachada_ate, self._toques = [], 0, -1.0, []
            for cid in AJUDANTES:
                self.criatura(cid).estado = "morta"
            self._ev("refez")

    # --- o que se vê ---------------------------------------------------------------------------------------------
    def retrato(self, pid: str, desde: int = 0) -> dict[str, Any]:
        r = super().retrato(pid, desde)
        rei = self.criatura(REI)
        r["masmorra"] = {
            "portas": [{"id": p, "aberta": a} for p, a in self.portas.items()],
            "inscricao": " · ".join(self.ordem), "placas": [{"palavra": p, "pos": list(onde), "acesa": p in self.acesas} for p, onde in PLACAS.items()],
            "colunas": list(self.colunas), "rachada": round(max(0.0, self.rachada_ate - self.t), 2) if rei.viva else 0.0,
            "pancadas": [{"pos": [round(p["pos"][0], 2), round(p["pos"][1], 2)], "raio": RAIO_DA_PANCADA,
                          "resta": round(max(0.0, p["ate"] - self.t), 2), "total": AVISO_DA_PANCADA} for p in self.pancadas],
            "vencida": self.vencida, "restam": sum(self.criatura(x).viva for x in DA_SALA_DO_MINERIO)}
        return r
