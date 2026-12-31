"""O Cinzal: três rastros, uma loba velha e uma escolha. É a missão `cinzal` da jornada, e só existe para quem está nela.

O encontro é de uma pessoa só, como o do Cavaleiro (divida.py): a loba tem `dono`, e ninguém mais a vê.
  - Os rastros se examinam em qualquer ordem. No terceiro, o bando se deita e ela se levanta no meio da cinza.
  - Ela espera. A luta começa quando a pessoa chega perto ou bate: quem ainda lê o que achou não é atacado.
  - No terceiro golpe, e depois sempre que quem se defende já pode se defender de novo, ela some na cinza e salta. O salto tem aviso, e o Passo para o Lado sempre escapa dele, a qualquer hora do aviso.
  - Ela nunca morre lutando: perto do fim, para e se deita. O que acontece depois é a pessoa quem diz.
  - As duas respostas valem a mesma experiência. O que muda é como o Cinzal trata aquela pessoa dali em diante.
  - Cair não custa nada: acorda-se na beira do campo, e ela volta inteira.
O que fica guardado mora em `jornada["cinzal"]`, no personagem.
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Optional

from . import jornada, mapa, masmorra
from .bestiario import BESTIARIO, Monstro
from .historia import CINZAL_FALTAM, CINZAL_RASTROS, CINZAL_SABE, LOBA_ERGUEU, LOBA_LONGE, LOBA_PAROU, LOBA_POUPADA, LOBA_TERMINADA
from .zona_viva import Criatura, Jogador, ZonaViva, _dist, _rumo

CAMPO = "cinzal"
_R = {r.id: r for r in mapa.REGIOES["campo_aberto"]}
CENTRO = _R[CAMPO].centro                       # onde está o avental, e onde ela se levanta
RASTROS = {"pegadas": (-118.0, -716.0), "coelho": (-147.0, -722.0), "tira": (-112.0, -738.0)}      # longe do meio: dá para ler em paz
BEIRA = (-107.0, -690.2)                        # onde acorda quem caiu
SAIDA = (-160.0, -742.0)                        # para onde ela leva o bando
LONGE = (52.0, 48.0)                            # de onde ela olha a porta, na Lombada
ALCANCE = 3.6                                   # m: dá para examinar
VISTA = 70.0                                    # m: o rastro aparece
ERGUE_A = 26.0                                  # m do meio: a que distância ela se levanta
REPARA_A = 8.0                                  # m dela: a que distância a luta começa
DESISTE_A = 60.0                                # m do meio: quem se afasta tanto recomeça depois
DECIDE_A = 6.0
RESPIRO_DE_QUEM_CAIU = 6.0                      # s: depois de se levantar, até ela aparecer de novo

ID, MONSTRO = "loba", "loba_manca"
PERIGO = 0.3
PATAMAR, MAO, VIDA = 1.0, 1.25, 2.8             # medidos com quem está no nível 5 e ferro bruto na mão (31/12/2026): veja docs/modulos/mundo.md
RENDE = 0.2                                     # da vida: quando ela para de lutar
SOME, AVISO, VOO = 0.8, 1.5, 0.5                # s: na cinza, agachada à vista, e no ar (o voo é o fim do aviso)
SALTO_DE, SALTO_PEGA = 8.5, 2.2                 # m: de onde salta, e o quanto pega em volta de onde a pessoa estava
FATOR_DO_SALTO = 2.8
SALTA_CADA = 14.0 - AVISO + 0.5                # s: do fim de um salto ao começo do outro. O Passo para o Lado (14 s) já voltou quando ela salta de novo
ESCORREGA = 2.0                                 # s: errou, e a pata ruim não segura
MANCA, SAI_EM = 3.0, 9.0                        # m/s, s
VEJA_A_IR = 5.0                                 # s: a missão não se cumpre por cima dela indo embora
RECOLHE_ATE, RESPIRA = 12.0, 1.5                # s: o mais que ela leva para voltar ao couro, e o menos, mesmo caindo ao lado dele
FARO_DE_QUEM_TERMINOU = 1.6                     # o bando a reconhece de mais longe
ACOES = ("poupar", "terminar", "avental", *RASTROS)
VALE_LOBOS = 5                                  # a experiência da missão é a de quando ela pedia cinco lobos: a conta do capítulo não muda
PERIGO_DO_LOBO = next(m.perigo for m in BESTIARIO if m.id == _R[CAMPO].nativo)
MATERIAL = ("couro_da_loba", "incomum")
VISTA_LONGE, SOME_PERTO, OLHA_POR = 42.0, 14.0, 45.0


def nova() -> dict[str, Any]:
    return {"rastros": [], "rendeu": False, "fim": "", "porta": False}


def _sabe(qual: str) -> dict[str, str]:
    return dict(zip(("sabe", "falta"), CINZAL_SABE[qual]))


class Encontro:
    """`ao_decidir(pid, como)` com como = poupou | terminou: quem paga é o serviço. `trato` da criatura: `passo` e `golpe`."""

    def __init__(self, dela: dict[str, Any], ao_decidir: Callable[[str, str], None], rng: Optional[random.Random] = None):
        self.dela, self.ao_decidir, self.rng = dela, ao_decidir, rng or random.Random()
        self.pid = ""
        self.fase = ""                          # "" | espera | luta | recolhe | rendida | indo | morta
        self.ate = 0.0
        self.salto: Optional[dict[str, Any]] = None
        self.saltou_em = self.nao_antes = -99.0
        self.longe_ate = -1.0
        self.disse = False

    @property
    def d(self) -> dict[str, Any]:
        return self.dela.setdefault(CAMPO, nova())

    @property
    def fim(self) -> str:
        return (self.dela.get(CAMPO) or {}).get("fim", "")

    @property
    def em_cena(self) -> bool:
        """Ela está de pé, lutando ou à espera: não é hora de abrir outra janela."""
        return self.fase != ""

    # --- o que anda sozinho --------------------------------------------------------------------------------
    def passar(self, viva: ZonaViva, j: Jogador) -> None:
        t, self.pid = viva.t, j.pid
        na_vez = jornada.agora(self.dela) == CAMPO
        c = self._loba(viva)
        if self.fase in ("espera", "luta", "recolhe", "rendida") and (not na_vez or c is None or _dist(j.pos, CENTRO) > DESISTE_A):
            self._tirar(viva)
        elif self.fase == "espera" and c.estado == "combate":
            self.fase, j.embainhada = "luta", False
        elif self.fase == "luta":
            if j.caido(t):
                j.acorda_onde, self.nao_antes = BEIRA, math.inf
                self._tirar(viva)
            elif c.estado != "combate":
                self._tirar(viva)
            elif c.vida <= c.piso + 1e-6:
                self._render(viva, j, c)
        elif self.fase == "recolhe" and c.estado == "deitada":
            self.fase = "rendida"
            self._dizer(viva, "parou", LOBA_PAROU, **_sabe("escolha"))
        elif self.fase in ("indo", "morta") and t >= self.ate:
            self._tirar(viva)
        if self.nao_antes == math.inf and not j.caido(t):      # quem foi levantado por alguém ali mesmo tem tempo de sair de perto
            self.nao_antes = t + RESPIRO_DE_QUEM_CAIU
        if self.fase == "" and na_vez and t >= self.nao_antes and not self.fim and len(self.d["rastros"]) == len(RASTROS) and not j.caido(t) and _dist(j.pos, CENTRO) <= ERGUE_A:
            self._erguer(viva, j)
        if self.fase not in ("", "indo", "morta"):
            for x in self._bando(viva):
                if x.estado == "ociosa":
                    x.deitada_ate = t + 1.0
        espera_por_ela = na_vez and not self.fim and len(self.d["rastros"]) == len(RASTROS)      # quem caiu e volta para tentar de novo não briga com o bando no caminho
        fator = 0.0 if self.fase or espera_por_ela or self.fim == "poupou" else FARO_DE_QUEM_TERMINOU if self.fim == "terminou" else None
        if fator is None:
            viva.faro.pop(j.pid, None)
        else:
            viva.faro[j.pid] = {CAMPO: fator}
        self._olhar_a_porta(viva, j)

    def _olhar_a_porta(self, viva: ZonaViva, j: Jogador) -> None:
        """Quem a deixou ir a vê uma vez mais, longe, na Lombada. Chegando perto, já não há ninguém."""
        if self.longe_ate > viva.t:
            if _dist(j.pos, LONGE) < SOME_PERTO:
                self.longe_ate = -1.0
        elif (self.fim == "poupou" and not self.d["porta"] and jornada.agora(self.dela) in ("lombada", "classe", "porta")
                and SOME_PERTO * 1.4 < _dist(j.pos, LONGE) <= VISTA_LONGE and not j.caido(viva.t) and not viva.em_combate(j.pid)):
            self.d["porta"], self.longe_ate = True, viva.t + OLHA_POR
            self._dizer(viva, "longe", LOBA_LONGE)

    # --- o que a pessoa faz --------------------------------------------------------------------------------
    def usar(self, viva: ZonaViva, j: Jogador, oque: str) -> Optional[str]:
        """None se valeu; senão, o motivo."""
        self.pid = j.pid
        if j.caido(viva.t):
            return "você caiu"
        if jornada.agora(self.dela) == CAMPO:
            if oque in RASTROS and _dist(j.pos, RASTROS[oque]) <= ALCANCE:
                if oque not in self.d["rastros"]:
                    self.d["rastros"].append(oque)
                titulo, texto = CINZAL_RASTROS[oque]
                self._dizer(viva, "rastro", texto, titulo=titulo, agora=CINZAL_FALTAM[len(RASTROS) - len(self.d["rastros"])], **_sabe(oque))
                return None
            c = self._loba(viva)
            if oque in ("poupar", "terminar") and self.fase == "rendida" and c is not None and _dist(j.pos, c.pos) <= DECIDE_A:
                self._decidir(viva, j, c, oque == "poupar")
                return None
            if oque == "avental" and self._avental(viva.t) and _dist(j.pos, CENTRO) <= ALCANCE:
                jornada.viver(self.dela, CAMPO)
                return None
        return "não há nada assim aqui"

    def sair(self, viva: ZonaViva, pid: str) -> None:
        """A pessoa deixou a zona: a loba, se havia, espera por ela. A que já parou de lutar continua deitada."""
        self.pid = pid
        self._tirar(viva)
        viva.faro.pop(pid, None)
        self.longe_ate, self.nao_antes = -1.0, -99.0

    # --- por dentro ----------------------------------------------------------------------------------------
    def _dizer(self, viva: ZonaViva, momento: str, texto: str, **k: Any) -> None:
        viva._ev("cinzal", para=self.pid, momento=momento, texto=texto, **k)

    def _loba(self, viva: ZonaViva) -> Optional[Criatura]:
        return next((c for c in viva.criaturas if c.id == ID and c.dono == self.pid), None)

    def _tirar(self, viva: ZonaViva) -> None:
        viva.criaturas = [c for c in viva.criaturas if not (c.id == ID and c.dono == self.pid)]
        self.fase, self.salto = "", None

    @staticmethod
    def _bando(viva: ZonaViva) -> list[Criatura]:
        return [c for c in viva.criaturas if c.regiao == CAMPO and c.dono is None and c.monstro is not None and c.monstro.id == _R[CAMPO].nativo]

    def _erguer(self, viva: ZonaViva, j: Jogador) -> None:
        c = Criatura(ID, CENTRO, dono=j.pid, mao=MAO, trato=self)
        viva.criaturas.append(c)
        viva._vestir_criatura(c, Monstro(MONSTRO, "A loba manca", viva.zona, PERIGO, (), "normal", False, 1.0), PATAMAR, True)
        c.vida_total *= VIDA
        c.vida, c.piso, c.foge = c.vida_total, RENDE * c.vida_total, False
        for x in viva.criaturas:                # os outros largam o que faziam com esta pessoa. Quem ela ferir de novo ainda revida
            if x.dono is None and x.regiao == CAMPO and j.pid in x.ameaca:
                x.ameaca.pop(j.pid)
                viva._escolher_alvo(x)
        if self.d["rendeu"]:                    # a conexão caiu, ou a pessoa foi embora, antes de decidir
            c.vida, c.estado, self.fase = c.piso, "deitada", "rendida"
            self._dizer(viva, "parou", LOBA_PAROU, **_sabe("escolha"))
            return
        self.fase, self.saltou_em = "espera", -99.0
        self._dizer(viva, "ergueu", "" if self.disse else LOBA_ERGUEU)
        self.disse = True

    def _render(self, viva: ZonaViva, j: Jogador, c: Criatura) -> None:
        self.d["rendeu"], self.fase, self.salto = True, "recolhe", None
        c.estado, c.destino, c.pesado_ate, c.oculta_ate, c.queima_de, c.ameaca, c.alvo = "mancando", CENTRO, -1.0, -1.0, "", {}, None
        j.alvo = j.engajado = j.atacando = None
        self.ate = viva.t + RECOLHE_ATE
        self._dizer(viva, "cedeu", "")

    def _decidir(self, viva: ZonaViva, j: Jogador, c: Criatura, poupou: bool) -> None:
        self.d["fim"] = "poupou" if poupou else "terminou"
        if poupou:
            self.fase, self.ate, j.embainhada = "indo", viva.t + SAI_EM, True
            c.estado, c.destino = "mancando", SAIDA
            for x in self._bando(viva):         # vão atrás dela um pedaço, e depois cada um volta ao seu canto
                p = _rumo(x.pos, SAIDA, 9.0)
                if x.estado == "ociosa" and (viva.terreno is None or viva.terreno.reta(x.pos, p)):
                    x.destino, x.proxima_vagada, x.deitada_ate = p, viva.t + 9.0, -1.0
        else:
            self.fase, self.ate = "morta", viva.t + 4.0
            c.estado, c.vida, c.renasce_em = "morta", 0.0, math.inf
        self.ao_decidir(j.pid, self.d["fim"])
        self._dizer(viva, self.d["fim"], LOBA_POUPADA if poupou else LOBA_TERMINADA)

    def _avental(self, t: float) -> bool:
        return bool(self.fim) and jornada.agora(self.dela) == CAMPO and (self.fase == "" or self.fase == "indo" and t >= self.ate - SAI_EM + VEJA_A_IR)

    # --- como ela luta -------------------------------------------------------------------------------------
    def passo(self, viva: ZonaViva, c: Criatura) -> bool:
        """Verdadeiro se já cuidou dela neste passo; falso, e ela segue como qualquer bicho."""
        t = viva.t
        j = viva._de_pe(c.dono)
        if c.estado == "ociosa":
            if j is not None and _dist(j.pos, c.pos) <= REPARA_A:
                viva._provocar(c, j.pid, 1.0)
            return True
        if c.estado == "mancando":
            if not viva._andar(c, c.destino, MANCA * 0.05) or self.fase == "recolhe" and t >= self.ate:
                c.pos = _rumo(c.pos, c.destino, MANCA * 0.05) if t < self.ate else c.destino
            if self.fase == "recolhe" and _dist(c.pos, c.destino) < 0.3 and t >= self.ate - RECOLHE_ATE + RESPIRA:
                c.estado = "deitada"
            return True
        if c.estado == "deitada":
            return True
        if self.salto is None or c.estado != "combate":
            return False
        if j is None:
            self.salto = None
            return False
        return self._saltar(viva, c, j)

    def golpe(self, viva: ZonaViva, c: Criatura, j: Jogador) -> bool:
        """No lugar do golpe pesado: some na cinza e reaparece de lado, agachada. Entre um salto e outro, morde como qualquer lobo."""
        if viva.t < self.saltou_em + SALTA_CADA:
            return False
        a0 = self.rng.uniform(0, 2 * math.pi)
        for k in range(12):
            a = a0 + k * math.pi / 6
            p = (round(j.pos[0] + SALTO_DE * math.cos(a), 2), round(j.pos[1] + SALTO_DE * math.sin(a), 2))
            if viva.terreno is None or viva.terreno.livre(p) and viva.terreno.reta(p, j.pos):
                self.salto = {"fase": "some", "ate": viva.t + SOME, "mira": j.pos, "saltos": j.salto, "de": p}
                c.oculta_ate = viva.t + SOME
                self._dizer(viva, "sumiu", "")
                return True
        return False

    def _saltar(self, viva: ZonaViva, c: Criatura, j: Jogador) -> bool:
        s, t = self.salto, viva.t
        if s["fase"] == "some":
            c.pos = s["de"]
            if t + 1e-9 >= s["ate"]:
                s.update(fase="aviso", saltos=j.salto, mira=j.pos)
                c.pesado_ate = t + AVISO
                viva._ev("monstro_conjurando", criatura=c.id, nome="Salto", fim=round(c.pesado_ate, 3), jogador=j.pid)
            return True
        if c.pesado_ate < 0 or t < max(c.atordoada_ate, c.presa_ate):      # interrompida, tonta ou presa pela pata: não há salto
            self.salto, self.saltou_em, c.pesado_ate, c.proximo_ataque = None, t, -1.0, t + viva._intervalo(c.monstro, j)
            return True
        escapou = j.salto != s["saltos"]        # saiu do lugar de um salto só: vale a qualquer hora do aviso
        falta = c.pesado_ate - t
        if s["fase"] == "aviso":
            if not escapou:
                s["mira"] = j.pos
            if falta <= VOO + 1e-9:
                s.update(fase="voo", de=c.pos)
            return True
        k = max(0.0, min(1.0, 1.0 - falta / VOO))
        c.pos = (s["de"][0] + (s["mira"][0] - s["de"][0]) * k, s["de"][1] + (s["mira"][1] - s["de"][1]) * k)
        if falta > 1e-9:
            return True
        self.salto, self.saltou_em, c.pesado_ate, c.rota, c.rota_em = None, t, -1.0, [], -99.0
        if not escapou and _dist(j.pos, s["mira"]) <= SALTO_PEGA:
            viva._acertar(c, j, FATOR_DO_SALTO, "salto")
            c.proximo_ataque = t + viva._intervalo(c.monstro, j)
        else:
            c.atordoada_ate, c.proximo_ataque = t + ESCORREGA, t + ESCORREGA + 0.8
            self._dizer(viva, "errou", "")
        return True

    # --- o que se vê ---------------------------------------------------------------------------------------
    def retrato(self, viva: ZonaViva, j: Jogador) -> Optional[dict[str, Any]]:
        """Nada, para quem não tem nada a ver com isto."""
        na_vez = jornada.agora(self.dela) == CAMPO
        longe = {"pos": list(LONGE), "olha": list(masmorra.BOCA)} if viva.t < self.longe_ate else None
        if not na_vez:
            return {"rastros": [], "couro": None, "avental": False, "pode": "", "longe": longe} if longe else None
        vistos, pode = self.d["rastros"], ""
        rastros = [{"id": k, "nome": CINZAL_RASTROS[k][0], "pos": list(p), "visto": k in vistos} for k, p in RASTROS.items() if _dist(p, j.pos) <= VISTA]
        c = self._loba(viva)
        if self.fase == "rendida" and c is not None:
            pode = "decidir" if _dist(j.pos, c.pos) <= DECIDE_A else ""
        elif self._avental(viva.t) and _dist(j.pos, CENTRO) <= ALCANCE:
            pode = "avental"
        elif self.fase != "luta":
            pode = next((k for k, p in RASTROS.items() if _dist(p, j.pos) <= ALCANCE and k not in vistos), "")
        return {"rastros": rastros, "couro": list(CENTRO) if self.d["rendeu"] else None, "avental": self._avental(viva.t), "pode": "" if j.caido(viva.t) else pode, "longe": longe}
