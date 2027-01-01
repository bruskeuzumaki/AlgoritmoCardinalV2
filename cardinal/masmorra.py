"""O Depósito do Rei Golem: uma masmorra para um grupo, sobre a mesma simulação da zona viva.

Cada grupo (ou quem entra sozinho) tem a sua, que some quando o último sai. A PLANTA daqui é a única: dela saem o chão do
servidor e a geometria que o jogador vê (cliente-unreal/Fonte/gerar_cena.py).

  1. Sala do minério: três trabalhadores de pedra. Vencidos, a porta abre.
  2. Sala das medidas: três placas com sinais. A porta diz a ordem em letras; errar chama companhia.
  3. Salão do capataz: o Rei Golem. A couraça dele quase não cede; a pancada no chão tem aviso e derruba o que estiver no
     caminho, inclusive as colunas, e é embaixo de uma coluna que a couraça racha. Ferido, ele também faz o teto descer no salão
     inteiro: só escapa quem tem uma coluna de pé entre si e ele.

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
MARTELO = (5.6, 97.0)                                         # contra a parede do fundo: só se vê com o capataz resolvido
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
VIDA_DAQUI, MAO_DAQUI = 1.6, 1.2      # quanto os bichos de lá têm e batem, comparados aos do campo. Medido em 01/01/2027 com as cinco classes: veja docs/modulos/combate.md
# Conta fechada, o golpe que derruba de vida cheia: ele ergue os braços, as tochas se apagam, e o teto desce em todo o salão (aprovado em 01/01/2027)
CONTA_DEPOIS_DE = 2 / 3           # a primeira vem quando ele já perdeu um terço da vida
ENTRE_CONTAS = 45.0               # s entre uma e outra
AVISO_DA_CONTA = 4.0              # s de aviso, no mínimo; se a coluna que resta está longe, o tempo de chegar lá
PASSO_DE_QUEM_FOGE = 5.0          # m/s com que se conta esse tempo: menos do que se corre
SUSTO = 1.0                       # s para entender o que está acontecendo
SOMBRA = RAIO_DA_COLUNA + 0.35    # m: meia largura do que uma coluna protege
ABRIGO = (2.7, 1.3)               # (a que distância da coluna, com que raio) a tela mostra o lugar seguro
SALAO = 66.0                      # z de onde começa o salão dele
# A braçada: um golpe comum em cada quatro. Joga para trás quem está perto; quem firmou o pé não sai do lugar
ALCANCE_DA_BRACADA = 4.2
AVISO_DA_BRACADA = 1.0
EMPURRA = 4.0
CHAMADOS = (0.6, 0.3)             # frações de vida em que ele chama trabalhadores

REI = "rei"
POSTOS = {"t1": ("golem_de_minerio", (-8.0, 21.0)), "t2": ("golem_de_minerio", (8.5, 26.0)), "t3": ("golem_de_minerio", (0.0, 35.0)),
          "brasa": ("elemental_de_brasa", (0.0, 47.0)), REI: ("rei_golem", (0.0, 84.0)),
          "a1": ("golem_de_minerio", (-13.0, 82.0)), "a2": ("golem_de_minerio", (13.0, 82.0))}
DA_SALA_DO_MINERIO = ("t1", "t2", "t3")
AJUDANTES = ("a1", "a2")
ELITES = ("brasa",)               # quem guarda sozinho uma sala: leva a caveira, como o Rei (historia.LEGENDA)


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


def abrigado(dele: tuple[float, float], onde: tuple[float, float], colunas: list[bool]) -> bool:
    """Há uma coluna de pé entre ele e este ponto? É a conta do servidor, e a mesma que a dupla faz."""
    dx, dz = onde[0] - dele[0], onde[1] - dele[1]
    d = math.hypot(dx, dz)
    for (x, z), inteira in zip(COLUNAS, colunas):
        if inteira and d > 1e-6:
            ao_longo = ((x - dele[0]) * dx + (z - dele[1]) * dz) / d
            if 0.0 < ao_longo < d and abs((x - dele[0]) * dz - (z - dele[1]) * dx) / d <= SOMBRA:
                return True
    return False


def abrigos(dele: tuple[float, float], colunas: list[bool]) -> list[tuple[float, float]]:
    """O lugar seguro atrás de cada coluna de pé, visto de onde ele está."""
    return [(x + (x - dele[0]) * ABRIGO[0] / d, z + (z - dele[1]) * ABRIGO[0] / d)
            for (x, z), inteira in zip(COLUNAS, colunas) if inteira and (d := math.hypot(x - dele[0], z - dele[1])) > 1e-6]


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
        self.ao_dizer: Optional[Callable[[str], None]] = None      # o que dá à dupla motivo para falar: "tochas", "perdeu", "acabou"
        self.conta_ate, self.conta_total, self.conta_em = -1.0, AVISO_DA_CONTA, -1.0
        self.conta_de: tuple[float, float] = (0.0, 0.0)            # de onde ele fechou a conta: é desse ponto que se mede o abrigo
        self.conta_quem: set[str] = set()                          # quem estava de pé no salão quando ele ergueu os braços: só esses o teto pega
        self.viram: set[str] = set()                               # quem já viu a conta se fechar nesta descida: a primeira é lição
        self.bracada_ate = -1.0
        self._todos_no_chao = False
        super().__init__("dungeon", semente, lambda: None, ao_abater, ao_cair, grupo_de, terreno_da_planta())
        self.chegada = self.ponto_de_renascer = CHEGADA
        self.ordem = list(PLACAS)
        self.rng.shuffle(self.ordem)

    # --- quem mora aqui ------------------------------------------------------------------------------------
    def _criar_criaturas(self, semente: int) -> list[Criatura]:
        return [Criatura(cid, p, renasce_em=math.inf, posto="chefe" if cid == REI else "elite" if cid in ELITES else "") for cid, (_, p) in POSTOS.items()]

    def _povoar(self, c: Criatura) -> None:
        if c.id in AJUDANTES:
            c.renasce_em = math.inf                    # só vêm quando o capataz chama
            return
        self._por(c)

    def _por(self, c: Criatura) -> None:
        self._vestir_criatura(c, MONSTROS[POSTOS[c.id][0]], MONSTROS[POSTOS[c.id][0]].patamar, False)
        c.renasce_em = math.inf

    medida_de_teste = 1.0              # menos que 1, só em mundo de teste: para ver o fim sem depender da luta

    def _vida_de(self, c: Criatura) -> float:
        return super()._vida_de(c) * VIDA_DAQUI * self.medida_de_teste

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
        self.pancadas, self.conta_ate, self.bracada_ate = [], -1.0, -1.0
        for cid in AJUDANTES:
            c = self.criatura(cid)
            if c.viva:
                c.estado, c.alvo = "morta", None
        for j in self.jogadores.values():
            j.alvo = j.engajado = None
        ganhos = self.ao_vencer(pids, em_paz) if self.ao_vencer is not None else {}
        for pid in self.jogadores:
            self._ev("masmorra_vencida", para=pid, em_paz=em_paz, **ganhos.get(pid, {}))
        self._dizer("acabou")

    def _dizer(self, quando: str) -> None:
        if self.ao_dizer is not None:
            self.ao_dizer(quando)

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

    def _ferir(self, j: Jogador, c: Criatura, valor: float, fonte: str, em_tique: bool = False) -> None:
        self._crescer(c)
        if c.id == REI:
            valor *= RACHADA if self.t < self.rachada_ate else COURACA
        super()._ferir(j, c, valor, fonte, em_tique)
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

    def _sob_golpe(self, j: Jogador) -> bool:
        rei = self.criatura(REI)
        return super()._sob_golpe(j) or any(_dist(p["pos"], j.pos) <= RAIO_DA_PANCADA for p in self.pancadas) or self.bracada_ate > self.t and _dist(rei.pos, j.pos) <= ALCANCE_DA_BRACADA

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

    def _golpe_armado(self, c: Criatura, j: Jogador) -> bool:
        if c.id != REI or c.ataques % 6 != 4:                             # dos seis golpes, dois são a pancada; dos quatro comuns, este
            return False
        self.bracada_ate = self.t + AVISO_DA_BRACADA
        c.atordoada_ate = max(c.atordoada_ate, self.bracada_ate)          # recua o braço e não anda
        c.proximo_ataque = self.bracada_ate + self._intervalo(c.monstro, j)
        self._ev("bracada", criatura=c.id, raio=ALCANCE_DA_BRACADA, ate=round(self.bracada_ate, 3))
        return True

    def _cair_a_bracada(self) -> None:
        rei, self.bracada_ate = self.criatura(REI), -1.0
        for j in list(self.jogadores.values()):
            if j.caido(self.t) or _dist(j.pos, rei.pos) > ALCANCE_DA_BRACADA:
                continue
            self._acertar(rei, j, 1.0, "bracada")
            if j.caido(self.t):
                continue
            d = _dist(j.pos, rei.pos)
            ux, uz = ((j.pos[0] - rei.pos[0]) / d, (j.pos[1] - rei.pos[1]) / d) if d > 1e-6 else (0.0, -1.0)
            ate = next((p for k in range(8, 0, -1) if self.terreno.livre(p := (j.pos[0] + ux * EMPURRA * k / 8, j.pos[1] + uz * EMPURRA * k / 8)) and self.terreno.reta(j.pos, p)
                        and self._pode_levar(j, p)), None)                # para na parede, na coluna ou na porta
            if ate is not None and self._empurrar(j, ate, [j.pos, ate]):
                self._ev("empurrou", criatura=rei.id, jogador=j.pid)

    def _fechar_a_conta(self) -> None:
        """Ergue os dois braços. Só com coluna de pé: sem nenhuma, ninguém teria como escapar."""
        rei = self.criatura(REI)
        aqui = self._no_salao()
        self.conta_de, self.conta_quem = rei.pos, {j.pid for j in aqui}
        longe = max((min(_dist(j.pos, a) for a in abrigos(self.conta_de, self.colunas)) for j in aqui), default=0.0)
        self.conta_total = max(AVISO_DA_CONTA, SUSTO + longe / PASSO_DE_QUEM_FOGE)
        self.conta_ate = self.t + self.conta_total
        rei.atordoada_ate = max(rei.atordoada_ate, self.conta_ate)
        rei.proximo_ataque = max(rei.proximo_ataque, self.conta_ate + 1.5)
        self._ev("conta", criatura=rei.id, ate=round(self.conta_ate, 3), total=round(self.conta_total, 2))
        if len(self.viram) == 0:
            self._dizer("tochas")

    def _no_salao(self) -> list[Jogador]:
        return [j for j in self.jogadores.values() if not j.caido(self.t) and j.pos[1] >= SALAO]

    def _cair_a_conta(self) -> None:
        rei, aqui = self.criatura(REI), [j for j in self.jogadores.values() if j.pid in self.conta_quem and not j.caido(self.t)]
        self.conta_ate, self.conta_em = -1.0, self.t + ENTRE_CONTAS
        seguros = {j.pid for j in aqui if abrigado(self.conta_de, j.pos, self.colunas)}
        rachou = bool(seguros)
        self._ev("conta_caiu", seguros=sorted(seguros), rachou=rachou)
        for j in aqui:
            primeira = j.pid not in self.viram
            self.viram.add(j.pid)
            if j.pid in seguros:
                continue
            if primeira:                                                   # a lição: metade da vida, e continua de pé
                tirou = max(0.0, min(j.hp - 1.0, j.vida / 2))
                j.hp, j.ultimo_dano = j.hp - tirou, self.t
                self._ev("ferido", para=j.pid, criatura=rei.id, golpe="licao", valor=round(tirou, 1))
                self._ev("acertou", criatura=rei.id, jogador=j.pid, golpe="conta")
            else:                                                          # nem escudo nem guarda seguram um teto; quem sabe ficar de pé, fica
                j.escudo_ate = j.defesa_ate = j.segunda_ate = -1.0
                j.hp = min(j.hp, 0.5)
                self._sofrer(rei, j, j.vida, "conta")
        if rachou:                                                         # o teto cai nele também, e a coluna que abrigou continua de pé
            self.rachada_ate = self.t + TEMPO_RACHADA
            rei.atordoada_ate = self.t + TONTO

    def _hora_da_conta(self, rei: Criatura) -> bool:
        return (rei.viva and rei.estado == "combate" and any(self.colunas) and rei.vida <= rei.vida_total * CONTA_DEPOIS_DE and self.t >= self.conta_em and self.conta_ate < 0
                and not self.pancadas and self.bracada_ate < 0 and self.t >= max(self.rachada_ate, rei.atordoada_ate) and bool(self._no_salao()))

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
        if self.conta_ate > 0:
            rei.atordoada_ate = max(rei.atordoada_ate, self.conta_ate)      # nada o tira do lugar enquanto fecha a conta
        super()._passo()
        self.conta_quem -= {j.pid for j in self.jogadores.values() if j.caido(self.t)}      # quem caiu, e foi levantado ou renasceu, não leva o teto desta vez
        for p in [p for p in self.pancadas if self.t + 1e-9 >= p["ate"]]:
            self.pancadas.remove(p)
            if rei.viva:
                self._cair_a_pancada(p)
        if self.bracada_ate > 0 and self.t + 1e-9 >= self.bracada_ate:
            if rei.viva and rei.estado == "combate":
                self._cair_a_bracada()
            self.bracada_ate = -1.0
        if self.conta_ate > 0 and self.t + 1e-9 >= self.conta_ate:
            if rei.viva and rei.estado == "combate":
                self._cair_a_conta()
            self.conta_ate = -1.0
        elif self._hora_da_conta(rei):
            self._fechar_a_conta()
        no_chao = bool(self.jogadores) and all(j.caido(self.t) for j in self.jogadores.values())
        if no_chao and not self._todos_no_chao and antes == "combate":      # o que eles dizem é sobre o capataz
            self._dizer("perdeu")
        self._todos_no_chao = no_chao
        if antes == "combate" and rei.estado == "voltando":                  # ninguém de pé: ele arruma a casa e espera
            self.colunas = [True] * len(COLUNAS)
            por_colunas(self.terreno, self.colunas)
            self.pancadas, self.chamados, self.rachada_ate, self._toques = [], 0, -1.0, []
            self.conta_ate = self.conta_em = self.bracada_ate = -1.0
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
            "conta": {"resta": round(max(0.0, self.conta_ate - self.t), 2), "total": round(self.conta_total, 2), "raio": ABRIGO[1],
                      "abrigos": [[round(x, 2), round(z, 2)] for x, z in abrigos(self.conta_de, self.colunas)],
                      "seguro": pid not in self.conta_quem or abrigado(self.conta_de, self.jogadores[pid].pos, self.colunas)}
            if self.conta_ate > 0 else None,
            "bracada": {"pos": [round(rei.pos[0], 2), round(rei.pos[1], 2)], "raio": ALCANCE_DA_BRACADA, "resta": round(max(0.0, self.bracada_ate - self.t), 2),
                        "total": AVISO_DA_BRACADA} if self.bracada_ate > 0 else None,
            **({"martelo": list(MARTELO)} if self.vencida else {}),
            "vencida": self.vencida, "restam": sum(self.criatura(x).viva for x in DA_SALA_DO_MINERIO)}
        return r
