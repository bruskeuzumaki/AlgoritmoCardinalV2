"""O Risca-Chão: um javali enorme com uma lâmina quebrada nas costas. É um só, para todo mundo, e cai uma vez.

Nenhuma missão manda ninguém até ele. Fica num descampado, risca o chão à volta, e muda de lugar enquanto ninguém o vence.
  - O golpe dele: toma distância, risca o chão até a pessoa e dispara pela linha, ganhando força enquanto corre. Quem foge lhe dá o espaço
    de que precisa. Escapa quem corre na direção dele e passa antes de ele embalar (`SEM_FORCA`). Aí a lâmina crava, e ele fica preso.
  - Em cada tentativa, o primeiro risco de cada pessoa é lição: tira metade da vida e não derruba. Quem tem a Marca não recebe lição.
  - Perder para ele, na primeira vez, deixa a Marca do Risco: os javalis comuns não começam briga, mas ele reconhece a pessoa de longe.
  - A luta é de grupo: três quedas por pessoa, um limite de tempo, e a vida volta inteira se ninguém o vence.
  - O paradeiro dele (`Paradeiro`) mora no serviço e sai do relógio: nada disso se grava. O que o mundo guarda é a queda.
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Optional

from .bestiario import Monstro
from .historia import RISCA_CRAVOU, RISCA_LICAO, RISCA_PARTIU, RISCA_PERIGO, RISCA_VISTO
from .zona_viva import ALCANCE_DO_MONSTRO, PASSO, QUEDAS_MAX, Criatura, Jogador, ZonaViva, _dist, _rumo

ID, MONSTRO, NOME = "risca", "risca_chao", "Risca-Chão"
JAVALI = "javali_de_ferro"
# (onde, como se diz): descampados longe da estrada e dos campos da história. O primeiro é onde ele começa sempre que o servidor abre
LUGARES: tuple[tuple[tuple[float, float], str], ...] = (
    ((236.0, -214.0), "atrás do Barranco Vermelho"),
    ((-36.0, -280.0), "ao sul da Charneca do Vento"),
    ((-276.0, -328.0), "a oeste do Bosque das Mães"),
    ((-336.0, -568.0), "para lá do Bosque, do lado do lago"),
    ((312.0, -712.0), "a leste do Pouso, bem longe"),
)
ARENA = 36.0                     # m do meio: até onde ele luta
LARGA_A = 62.0                   # m do meio: quem se afasta tanto saiu da luta
PERIGO_A = 58.0                  # m: a tela avisa
VE_A = 50.0                      # m: dá para ver o que ele é
REPARA_A, REPARA_NA_MARCA = 15.0, 46.0
VISTA = 130.0                    # m: os riscos no chão aparecem
MUDA_CADA, MUDA_DEPOIS = 3600.0, 240.0           # s de relógio: de quanto em quanto muda, e quanto fica depois de vencer alguém
LIMITE = 600.0                   # s de luta

PERIGO, PATAMAR = 0.35, 1.0      # os do javali comum: é com eles que a vida e a mão foram medidas
VIDA_DE = ((3, 34000.0), (5, 46000.0))           # (até quantas pessoas, vida). Abrir a luta para quem vai só é pôr uma linha antes destas
MAIS_POR_PESSOA = 9000.0         # da última linha em diante
MAO = 4.2                        # um golpe comum tira um quinto da vida
FATOR_DA_CABECADA, AVISO_DA_CABECADA, EMPURRA = 2.4, 1.6, 5.0
PARTICIPOU = 0.01                # da vida dele: quem feriu menos que isto passava por ali

PRIMEIRO_RISCO, ENTRE_RISCOS = 9.0, 14.0         # s
FURIA, ENTRE_RISCOS_NA_FURIA = 0.4, 9.0          # abaixo desta parte da vida, risca mais
TOMA_DISTANCIA, AFASTA_EM, AFASTA_V = 19.0, 2.2, 15.0                # m, s, m/s
AVISO = 2.4                      # s: o fogo corre pelo chão
SEM_FORCA = 9.0                  # m: o começo da corrida, em que ele ainda não derruba ninguém
V0, VMAX, EMBALA = 7.0, 24.0, 16.0               # m/s, m/s, m/s²
LARGO = 2.1                      # m para cada lado
PASSA, CORRE_ATE = 9.0, 75.0     # m: quanto segue depois de alcançar quem mirou, e o mais que corre
PRESO, ABERTURA = 5.0, 0.5       # s com a lâmina cravada, e quanto a mais ele apanha
ENSINA = 6                       # a primeira derrota vale a experiência de tantos javalis comuns
UNGUENTO = ("gordura_de_coelho", "fel_de_lobo")
VAI_EMBORA = 8.0                 # s correndo à vista, quando muda de lugar com gente olhando


def nova() -> dict[str, Any]:
    """O que fica com cada pessoa."""
    return {"viu": False, "marca": False, "licao": False, "perdeu": False, "venceu": False}


def vida_para(n: int) -> float:
    """Quanta vida ele tem para `n` pessoas na luta."""
    for ate, vida in VIDA_DE:
        if n <= ate:
            return vida
    ate, vida = VIDA_DE[-1]
    return vida + MAIS_POR_PESSOA * (n - ate)


def riscos_de(lugar: int) -> list[list[float]]:
    """Os riscos em volta de onde ele está: [x0, z0, x1, z1]. Sempre os mesmos para o mesmo lugar."""
    (cx, cz), rng = LUGARES[lugar][0], random.Random(lugar * 77 + 5)
    out = []
    for k in range(6):
        a, perto, longe = k * math.pi / 3 + rng.uniform(-0.25, 0.25), rng.uniform(7.0, 12.0), rng.uniform(30.0, 42.0)
        b = a + rng.uniform(-0.12, 0.12)
        out.append([round(v, 2) for v in (cx + perto * math.cos(a), cz + perto * math.sin(a), cx + longe * math.cos(b), cz + longe * math.sin(b))])
    return out


def rastro_para(de: int, para: int) -> list[list[float]]:
    """Os riscos frescos do lugar que ele deixou: todos na direção do novo."""
    (x, z), (px, pz) = LUGARES[de][0], LUGARES[para][0]
    d = math.dist((x, z), (px, pz))
    ux, uz = (px - x) / d, (pz - z) / d
    return [[round(v, 2) for v in (x - uz * lado + ux * ini, z + ux * lado + uz * ini, x - uz * lado + ux * fim, z + ux * lado + uz * fim)]
            for lado, ini, fim in ((-3.0, 2.0, 34.0), (0.0, 8.0, 46.0), (3.5, 0.0, 30.0))]


class Paradeiro:
    """Onde ele está agora. Um só para o mundo inteiro, no relógio do serviço: dorme a zona, e ele continua a andar."""

    def __init__(self, relogio: Callable[[], float], rng: Optional[random.Random] = None):
        self.relogio, self.rng = relogio, rng or random.Random()
        self.lugar, self.antes = 0, -1
        self.cada = MUDA_CADA
        self.muda_em = relogio() + self.cada
        self.segura = False                      # há luta: ele não sai do meio dela

    def olhar(self) -> None:
        if not self.segura and self.relogio() >= self.muda_em:
            self.mudar()

    def mudar(self, para: Optional[int] = None) -> None:
        novo = para if para is not None else self.rng.choice([k for k in range(len(LUGARES)) if k != self.lugar])
        if novo != self.lugar:
            self.antes, self.lugar = self.lugar, novo
        self.muda_em = self.relogio() + self.cada

    def apressar(self) -> None:
        self.muda_em = min(self.muda_em, self.relogio() + MUDA_DEPOIS)

    @property
    def onde(self) -> tuple[float, float]:
        return LUGARES[self.lugar][0]

    @property
    def dito(self) -> str:
        return LUGARES[self.lugar][1]


class RiscaChao:
    """`trato` da criatura, e o que anda sozinho na zona. `dela(pid)`: o que a pessoa guarda dele (`nova()`), ou None para quem não conta (companheiros).
    `ao_perder(pid)`: a primeira derrota. `ao_vencer(pids)`: caiu, para sempre. `caiu()`: o mundo já o venceu? (o lugar, ou None)."""

    def __init__(self, paradeiro: Paradeiro, dela: Callable[[str], Optional[dict[str, Any]]], caiu: Callable[[], Optional[int]],
                 ao_perder: Callable[[str], None], ao_vencer: Callable[[list[str]], None], rng: Optional[random.Random] = None, facil: bool = False):
        self.p, self.dela, self.caiu, self.ao_perder, self.ao_vencer = paradeiro, dela, caiu, ao_perder, ao_vencer
        self.rng, self.facil = rng or random.Random(), facil
        self.risco: Optional[dict[str, Any]] = None
        self.preso_ate = -1.0
        self.proximo = 0.0
        self.comecou = -1.0
        self.gente = 1
        self.quedas: dict[str, int] = {}
        self.feito: dict[str, float] = {}         # quanto cada um já tirou dele, mais o que curou de quem luta
        self.lidos: set[str] = set()              # quem já levou a lição nesta tentativa
        self.por_acordar: set[str] = set()        # quem caiu, e ainda não acordou na vila
        self.avisados: set[str] = set()
        self.some_em = -1.0

    # --- o que anda sozinho ------------------------------------------------------------------------------------
    def passar(self, viva: ZonaViva) -> None:
        self._marcar_quem_acordou(viva)
        caido = self.caiu() is not None
        for pid in viva.jogadores:
            d = self.dela(pid)
            if d is not None and d["marca"] and not caido:
                viva.mansos[pid] = {JAVALI}
            else:
                viva.mansos.pop(pid, None)
        c = self.bicho(viva)
        if caido:
            if c is not None and c.estado != "deitada":
                self._tirar(viva)
            elif c is not None and viva.t >= self.some_em:
                self._tirar(viva)
            return
        lutando = c is not None and c.estado == "combate"
        self.p.segura = lutando or self.some_em > 0
        antes = self.p.lugar
        if c is not None and not lutando and self.some_em < 0 and self.p.relogio() >= self.p.muda_em and self._alguem(viva, self.p.onde, VISTA):
            self._partir(viva, c)                                                       # há quem veja: ele vai embora correndo
        else:
            self.p.olhar()
        if self.some_em > 0 and viva.t >= self.some_em:
            self.some_em = -1.0
            self._tirar(viva)
            self.p.segura = False
            self.p.mudar()
        if c is not None and (self.p.lugar != antes or c.ponto != self.p.onde and not lutando and self.some_em < 0):
            self._tirar(viva)
        if self.bicho(viva) is None:
            self._por(viva)
        self._reparar(viva)

    def bicho(self, viva: ZonaViva) -> Optional[Criatura]:
        return next((c for c in viva.criaturas if c.id == ID), None)

    def _alguem(self, viva: ZonaViva, onde: tuple[float, float], ate: float) -> bool:
        return any(_dist(j.pos, onde) <= ate for j in viva.jogadores.values())

    def _tirar(self, viva: ZonaViva) -> None:
        viva.criaturas = [c for c in viva.criaturas if c.id != ID]
        for j in viva.jogadores.values():
            for campo in ("alvo", "engajado", "atacando"):
                if getattr(j, campo) == ID:
                    setattr(j, campo, None)
        self._zerar()

    def _zerar(self) -> None:
        self.risco, self.preso_ate, self.comecou, self.gente = None, -1.0, -1.0, 1
        self.quedas, self.lidos, self.feito = {}, set(), {}

    def _por(self, viva: ZonaViva) -> None:
        c = Criatura(ID, self.p.onde, posto="rara", mao=MAO * (0.25 if self.facil else 1.0), trato=self)
        viva.criaturas.append(c)
        viva._vestir_criatura(c, Monstro(MONSTRO, NOME, viva.zona, PERIGO, (), "normal", True, 1.0), PATAMAR, True)
        self._inteiro(c)
        self.avisados.clear()

    def _inteiro(self, c: Criatura) -> None:
        c.vida = c.vida_total = self._vida(1)
        c.piso, c.foge = 1.0, False

    def _vida(self, n: int) -> float:
        return vida_para(n) * (0.03 if self.facil else 1.0)

    def _reparar(self, viva: ZonaViva) -> None:
        """Quem chega à vista dele ouve o que é; quem ele conhece, ele vem buscar."""
        c = self.bicho(viva)
        for j in viva.jogadores.values():
            d = self.dela(j.pid)
            if d is None or j.caido(viva.t):
                continue
            longe = _dist(j.pos, c.pos)
            if longe > PERIGO_A + 20.0:
                self.avisados.discard(j.pid)
            elif longe <= PERIGO_A and j.pid not in self.avisados and c.estado == "ociosa":
                self.avisados.add(j.pid)
                self._dizer(viva, j.pid, "perigo", RISCA_PERIGO)
            if longe <= VE_A and not d["viu"]:
                d["viu"] = True
                self._dizer(viva, j.pid, "viu", RISCA_VISTO)

    def _partir(self, viva: ZonaViva, c: Criatura) -> None:
        a = self.rng.uniform(0, 2 * math.pi)
        for k in range(12):
            b = a + k * math.pi / 6
            p = (c.pos[0] + 90.0 * math.cos(b), c.pos[1] + 90.0 * math.sin(b))
            if viva.terreno is None or viva.terreno.reta(c.pos, _rumo(c.pos, p, 30.0)):
                break
        c.estado, c.destino, self.some_em, self.risco = "mancando", p, viva.t + VAI_EMBORA, None      # "mancando": não é alvo e não leva dano
        c.pesado_ate, c.ameaca, c.alvo = -1.0, {}, None
        for j in viva.jogadores.values():
            if _dist(j.pos, c.pos) <= VISTA:
                self._dizer(viva, j.pid, "partiu", RISCA_PARTIU)

    def _dizer(self, viva: ZonaViva, pid: str, momento: str, texto: str, **k: Any) -> None:
        viva._ev("unico", para=pid, momento=momento, texto=texto, **k)

    # --- quem está na luta ---------------------------------------------------------------------------------------
    def na_luta(self, pid: str) -> bool:
        return self.comecou >= 0 and pid in self.quedas

    def fora(self, pid: str) -> bool:
        return self.quedas.get(pid, 0) >= QUEDAS_MAX

    def alcanca(self, pos: tuple[float, float]) -> bool:
        """De fora da arena ninguém o fere: seria bater sem nunca ser mirado."""
        return _dist(pos, self.p.onde) <= LARGA_A

    def feriu(self, pid: str, valor: float) -> None:
        self.feito[pid] = self.feito.get(pid, 0.0) + valor

    def curou(self, pid: str, de_quem: str, quanto: float) -> None:
        """Quem só cura também venceu."""
        if self.na_luta(de_quem) and not self.fora(pid):
            self.feriu(pid, quanto)

    def participou(self, c: Criatura) -> list[str]:
        return [p for p, quanto in self.feito.items() if quanto >= PARTICIPOU * c.vida_total]

    def por_perto(self, pos: tuple[float, float]) -> bool:
        """Perto bastante para a conta das quedas interessar: quem acordou na vila e foi caçar não a vê."""
        return _dist(pos, self.p.onde) <= VISTA

    def mira(self, pid: str) -> bool:
        """O risco vem nesta pessoa, e ele já está a caminho."""
        return self.risco is not None and self.risco["quem"] == pid and self.risco["fase"] != "afasta"

    def restam(self, pid: str) -> Optional[int]:
        return max(0, QUEDAS_MAX - 1 - self.quedas[pid]) if self.na_luta(pid) else None

    def caiu_alguem(self, pid: str, de_quem: str) -> bool:
        """Conta a queda. Verdadeiro se foi a última: ninguém mais a levanta nesta luta. Cair para outro bicho não é com ele."""
        if de_quem != ID:
            return False
        self.por_acordar.add(pid)
        if not self.na_luta(pid):
            return False
        self.quedas[pid] += 1
        return self.fora(pid)

    def _marcar_quem_acordou(self, viva: ZonaViva) -> None:
        """Quem é levantado ali mesmo não acordou na vila: a derrota só se conta quando ela acorda lá."""
        for pid in list(self.por_acordar):
            j = viva.jogadores.get(pid)
            if j is not None and j.caido_ate > 0:                # ainda no chão; a zona a acorda um passo depois de o tempo acabar
                continue
            self.por_acordar.discard(pid)
            d = self.dela(pid)
            if j is None or d is None or _dist(j.pos, viva.ponto_de_renascer) > 12.0:
                continue
            if not d["marca"] and not d["perdeu"] and self.caiu() is None:
                d["marca"] = d["perdeu"] = True
                self.ao_perder(pid)

    def _fim_da_tentativa(self, viva: ZonaViva, c: Criatura, venceu_alguem: bool) -> None:
        if venceu_alguem:
            self.p.apressar()
        self._zerar()
        c.ponto, c.estado, c.pesado_ate, c.atordoada_ate, c.marcada_ate = self.p.onde, "voltando", -1.0, -1.0, -1.0
        for j in viva.jogadores.values():
            if j.engajado == ID:
                j.engajado = None
        viva._ev("desistiu", criatura=c.id)

    # --- como ele luta ---------------------------------------------------------------------------------------------
    def passo(self, viva: ZonaViva, c: Criatura) -> bool:
        t = viva.t
        if c.estado == "mancando":
            p = _rumo(c.pos, c.destino, 11.0 * PASSO)
            if viva.terreno is None or viva.terreno.livre(p):
                c.pos = p
            return True
        if c.estado == "deitada":
            return True
        if c.estado == "ociosa":
            if self.comecou >= 0:
                self._zerar()
            if c.vida_total != self._vida(1) or c.vida < c.vida_total or c.piso != 1.0:
                self._inteiro(c)
            for j in viva.jogadores.values():
                d = self.dela(j.pid)
                if not j.caido(t) and _dist(j.pos, c.pos) <= (REPARA_NA_MARCA if d is not None and d["marca"] else REPARA_A):
                    viva._provocar(c, j.pid, 1.0)
                    return True
            return False
        if c.estado != "combate":
            return False
        if self.comecou < 0:
            self.comecou, self.proximo = t, t + PRIMEIRO_RISCO
        if self.risco is not None and c.vida > c.piso + 1e-6:                 # o risco começado vai até o fim: fugir para longe não o desfaz
            self._riscar(viva, c)
            return True
        for pid in [p for p in c.ameaca if p in viva.jogadores and (self.fora(p) or _dist(viva.jogadores[p].pos, self.p.onde) > LARGA_A and not viva.jogadores[p].caido(t))]:
            c.ameaca.pop(pid)
        for pid in c.ameaca:
            self.quedas.setdefault(pid, 0)
        self._crescer(c)
        if c.vida <= c.piso + 1e-6:
            self._cair(viva, c)
            return True
        de_pe = [viva.jogadores[p] for p in c.ameaca if viva._de_pe(p) is not None]
        if not de_pe:
            self._fim_da_tentativa(viva, c, bool(self.quedas) and any(self.quedas.values()))
            return True
        if t - self.comecou > LIMITE:
            self._fim_da_tentativa(viva, c, False)
            self._partir(viva, c)
            return True
        if t >= self.preso_ate:
            c.atordoada_ate = min(c.atordoada_ate, t)                      # nada que uma pessoa faça o deixa tonto
        else:
            c.atordoada_ate = self.preso_ate
            return True
        if c.pesado_ate > 0:
            if t + 1e-9 >= c.pesado_ate:
                self._cabecada(viva, c)
            return True
        if t >= self.proximo:
            self._comecar_o_risco(viva, c, de_pe)
            return True
        if _dist(c.pos, self.p.onde) > ARENA:                                # foi puxado para longe: volta ao meio, sem perder a conta da luta
            c.pos = _rumo(c.pos, self.p.onde, 9.0 * PASSO)
            return True
        c.ponto = c.pos                                                      # a coleira de sempre não vale: a dele é a de cima
        c.sem_caminho_desde = -1.0
        return False

    def _crescer(self, c: Criatura) -> None:
        self.gente = max(self.gente, len(self.participou(c)))                 # um tapa de quem passa não o deixa mais forte
        total = self._vida(self.gente)
        if total > c.vida_total + 1e-6:
            c.vida, c.vida_total = c.vida / c.vida_total * total, total

    def golpe(self, viva: ZonaViva, c: Criatura, j: Jogador) -> bool:
        """No lugar do golpe pesado: a cabeçada, que atira longe. Dá para interromper."""
        c.pesado_ate = viva.t + AVISO_DA_CABECADA
        viva._ev("monstro_conjurando", criatura=c.id, nome="Cabeçada", fim=round(c.pesado_ate, 3), jogador=j.pid)
        return True

    def _cabecada(self, viva: ZonaViva, c: Criatura) -> None:
        c.pesado_ate = -1.0
        j = viva._de_pe(c.alvo)
        if j is None:
            return
        c.proximo_ataque = viva.t + viva._intervalo(c.monstro, j)
        if _dist(j.pos, c.pos) > ALCANCE_DO_MONSTRO + 1.2:
            return
        viva._acertar(c, j, FATOR_DA_CABECADA, "golpe_pesado")
        if j.caido(viva.t):
            return
        d = _dist(j.pos, c.pos) or 1.0
        ux, uz = (j.pos[0] - c.pos[0]) / d, (j.pos[1] - c.pos[1]) / d
        for m in (EMPURRA, EMPURRA * 0.6, EMPURRA * 0.3):
            p = (j.pos[0] + ux * m, j.pos[1] + uz * m)
            if viva.terreno is None or viva.terreno.livre(p) and viva.terreno.reta(j.pos, p):
                viva._empurrar(j, p, [j.pos, p])
                return

    # --- o risco no chão --------------------------------------------------------------------------------------------
    def _comecar_o_risco(self, viva: ZonaViva, c: Criatura, de_pe: list[Jogador]) -> None:
        j = self.rng.choice(sorted(de_pe, key=lambda o: o.pid))
        a0, melhor = math.atan2(c.pos[1] - j.pos[1], c.pos[0] - j.pos[0]), None
        la = j.pos if viva.terreno is None else viva.terreno.livre_perto(j.pos) or j.pos      # encostar numa pedra não esconde ninguém dele
        for giro in (0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.3, -2.3, math.pi):
            p = (j.pos[0] + TOMA_DISTANCIA * math.cos(a0 + giro), j.pos[1] + TOMA_DISTANCIA * math.sin(a0 + giro))
            if viva.terreno is None or viva.terreno.livre(p) and viva.terreno.reta(p, la):
                if melhor is None or _dist(p, self.p.onde) < _dist(melhor, self.p.onde) - 6.0:
                    melhor = p
        if melhor is None:
            self.proximo = viva.t + 3.0
            return
        self.risco = {"fase": "afasta", "ate": viva.t + AFASTA_EM, "quem": j.pid, "para": melhor, "correu": 0.0, "v": V0, "rumo": None, "resta": None,
                      "pegou": set(), "livres": set()}

    def _riscar(self, viva: ZonaViva, c: Criatura) -> None:
        r, t = self.risco, viva.t
        j = viva._de_pe(r["quem"])
        if r["fase"] == "afasta":
            c.pos = _rumo(c.pos, r["para"], AFASTA_V * PASSO)
            if _dist(c.pos, r["para"]) < 0.3 or t >= r["ate"]:
                if j is None:
                    self.risco, self.proximo = None, t + 4.0
                    return
                r.update(fase="risca", ate=t + AVISO, mira=j.pos)
                viva._ev("risco", criatura=c.id, jogador=j.pid, fim=round(t + AVISO, 3))
            return
        if j is not None and r["rumo"] is None:
            r["mira"] = j.pos                                                 # a linha acompanha a pessoa: correr de lado não adianta
        if r["fase"] == "risca":
            if t + 1e-9 >= r["ate"]:
                r["fase"] = "corre"
            return
        r["v"] = min(VMAX, r["v"] + EMBALA * PASSO)
        anda = r["v"] * PASSO
        if r["rumo"] is None:
            d = _dist(c.pos, r["mira"])
            if d <= max(anda, 0.6) or j is None and d <= 2.0:
                r["rumo"], r["resta"] = r.get("ultimo") or (1.0, 0.0), PASSA
            else:
                r["ultimo"] = ((r["mira"][0] - c.pos[0]) / d, (r["mira"][1] - c.pos[1]) / d)
        ux, uz = r["rumo"] or r["ultimo"]
        p = (c.pos[0] + ux * anda, c.pos[1] + uz * anda)
        bateu = viva.terreno is not None and not viva.terreno.livre(p)
        if not bateu:
            c.pos = p
        r["correu"] += anda
        if r["resta"] is not None:
            r["resta"] -= anda
        for o in list(viva.jogadores.values()):
            if o.caido(t) or o.pid in r["pegou"] or o.pid in r["livres"] or _dist(o.pos, c.pos) > LARGO or o.pid not in self.quedas or self.fora(o.pid):
                continue
            if r["correu"] < SEM_FORCA:
                r["livres"].add(o.pid)                                        # passou por ele antes de ele embalar
            else:
                r["pegou"].add(o.pid)
                self._atropelar(viva, c, o)
        if bateu or r["correu"] >= CORRE_ATE or r["resta"] is not None and r["resta"] <= 0:
            self._terminar_o_risco(viva, c, parou_na_pedra=bateu and not r["livres"])

    def _atropelar(self, viva: ZonaViva, c: Criatura, o: Jogador) -> None:
        d = self.dela(o.pid)
        if o.pid not in self.lidos and not (d is not None and d["marca"]):
            self.lidos.add(o.pid)
            if d is not None:
                d["licao"] = True
            tirou = max(0.0, min(o.hp - 1.0, o.vida / 2))
            o.hp, o.ultimo_dano = o.hp - tirou, viva.t
            viva._ev("ferido", para=o.pid, criatura=c.id, golpe="risco_licao", valor=round(tirou, 1))
            viva._ev("acertou", criatura=c.id, jogador=o.pid, golpe="risco")
            self._dizer(viva, o.pid, "licao", RISCA_LICAO)
            return
        o.escudo_ate = o.defesa_ate = o.segunda_ate = -1.0                    # nem guarda nem escudo seguram; quem sabe ficar de pé, fica
        o.hp = min(o.hp, 0.5)
        viva._sofrer(c, o, o.vida, "risco")

    def _terminar_o_risco(self, viva: ZonaViva, c: Criatura, parou_na_pedra: bool = False) -> None:
        r, t = self.risco, viva.t
        self.risco, self.proximo = None, t + (ENTRE_RISCOS_NA_FURIA if c.vida < FURIA * c.vida_total else ENTRE_RISCOS)
        c.proximo_ataque = max(c.proximo_ataque, t + 1.5)
        if r["pegou"] or parou_na_pedra:                                      # a pedra protege quem está atrás dela, mas não dá a abertura
            return
        # errou todo mundo: a lâmina crava no chão
        self.preso_ate = c.atordoada_ate = t + PRESO
        c.marcada_ate, c.marcada_em = t + PRESO, ABERTURA
        viva._ev("cravou", criatura=c.id, ate=round(self.preso_ate, 3))
        for pid in self.quedas:
            if pid in viva.jogadores:
                self._dizer(viva, pid, "cravou", RISCA_CRAVOU)

    def _cair(self, viva: ZonaViva, c: Criatura) -> None:
        pids = sorted(p for p in self.participou(c) if p in viva.jogadores)
        c.estado, c.vida, c.piso, c.pesado_ate = "deitada", 0.0, 0.0, -1.0
        self.some_em = viva.t + 60.0
        self._zerar()
        for j in viva.jogadores.values():
            for campo in ("alvo", "engajado", "atacando"):
                if getattr(j, campo) == ID:
                    setattr(j, campo, None)
        self.ao_vencer(pids)

    # --- o que se vê --------------------------------------------------------------------------------------------------
    def retrato(self, viva: ZonaViva, j: Jogador) -> Optional[dict[str, Any]]:
        """Nada, para quem está longe de tudo isto."""
        onde = self.caiu()
        if onde is not None:
            c = self.bicho(viva)
            if _dist(j.pos, LUGARES[onde][0]) > VISTA:
                return None
            return {"caiu": True, "perigo": False, "luta": False, "riscos": riscos_de(onde), "velhos": True, "risco": None, "preso": 0.0, "resta": 0, "quedas": -1,
                    "deitado": c is not None}
        riscos = riscos_de(self.p.lugar) if _dist(j.pos, self.p.onde) <= VISTA else []
        velhos = False
        if not riscos and self.p.antes >= 0 and _dist(j.pos, LUGARES[self.p.antes][0]) <= VISTA:
            riscos, velhos = rastro_para(self.p.antes, self.p.lugar), False
        if not riscos:
            return None
        c, t, r, risco = self.bicho(viva), viva.t, self.risco, None
        if r is not None and c is not None and r["fase"] != "afasta":
            ux, uz = r["rumo"] or self._para(c.pos, r["mira"])
            fim = r["resta"] if r["resta"] is not None else _dist(c.pos, r["mira"]) + PASSA
            risco = {"fase": r["fase"], "de": [round(x, 2) for x in c.pos], "ate": [round(c.pos[0] + ux * fim, 2), round(c.pos[1] + uz * fim, 2)],
                     "falta": round(max(0.0, r["ate"] - t), 2) if r["fase"] == "risca" else 0.0, "aviso": AVISO, "livre": round(max(0.0, SEM_FORCA - r["correu"]), 2),
                     "em_voce": r["quem"] == j.pid}
        d = self.dela(j.pid)
        return {"caiu": False, "diz": bool(d and (d["licao"] or d["perdeu"])), "perigo": c is not None and c.estado in ("ociosa", "voltando") and _dist(j.pos, c.pos) <= PERIGO_A, "luta": self.na_luta(j.pid), "riscos": riscos, "velhos": velhos,
                "risco": risco, "preso": round(max(0.0, self.preso_ate - t), 2), "resta": int(max(0.0, LIMITE - (t - self.comecou))) if self.na_luta(j.pid) else 0,
                "quedas": QUEDAS_MAX - self.quedas[j.pid] if self.na_luta(j.pid) else -1, "deitado": False}

    @staticmethod
    def _para(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        d = _dist(a, b)
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d) if d > 1e-6 else (1.0, 0.0)
