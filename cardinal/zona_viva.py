"""Zona viva: o Campo Aberto como lugar, não como duelo.

Várias criaturas do território ao mesmo tempo, cada uma com seu ponto de origem:
  - vagam perto do ponto enquanto estão ociosas;
  - entram em combate quando o jogador chega perto (raio cresce com o perigo; criatura de perigo 0, como o
    Coelho Chifrudo, é pacífica e só reage se for atacada) ou quando são feridas;
  - perseguem, atacam e, a cada terceiro ataque (perigo 0,2 ou mais), preparam um GOLPE PESADO com aviso
    (TEMPO_DO_GOLPE_PESADO s), que Investida (atordoa) ou Martelo de Batalha interrompem;
  - desistem se forem puxadas para longe do ponto (COLEIRA m): voltam correndo e se curam;
  - ao morrer, reaparecem depois de RENASCIMENTO s, escolhidas de novo no território (o mundo decide quem volta).

O jogador usa as regras do combate clássico (`combate_classico.py`): alvo selecionado, ataque automático,
recarga global, conjuração, alcance. Ao cair, renasce na entrada da vila; fora de combate recupera vida.

Diferente da luta isolada, a zona não é reproduzida do zero (pode durar horas): o servidor a avança num passo
fixo e aplica cada entrada no seu instante (ou no instante atual, se ela chegou um pouco atrasada).
O mundo entra por duas funções que o serviço passa: `escolher()` (que monstro ocupa um ponto agora) e
`ao_abater()` (recompensa e um monstro a menos no território).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .bestiario import Monstro
from .combate import _aplicavel, bonus_da_habilidade, poder_do_monstro
from .combate_classico import (ALCANCE_CORPO, ALCANCE_DO_MONSTRO, FATOR_AUTOMATICO, FATOR_DE_DANO_DO_MONSTRO,
                               FOLGA_DE_MOVIMENTO, PRECISAO_CLASSICA, RECARGA_GLOBAL, REDUCAO_DA_COURACA,
                               TOLERANCIA_NA_CONJURACAO, VELOCIDADE_DA_ARMA, VELOCIDADE_DE_CORRIDA, VELOCIDADE_DO_MONSTRO,
                               tecnica)
from .combate_gestos import DANO_DO_JOGADOR, DANO_DO_MONSTRO, HP_DO_JOGADOR, NORMAL, VIDA_DO_MONSTRO, Combatente, Ritmo
from .constituicao import CONSTITUICAO
from .habilidades import HABILIDADES, Habilidade

PASSO = 0.05
VAGAR = 1.6                     # m/s passeando
RAIO_DE_VAGAR = 5.0
COLEIRA = 35.0                  # m do ponto de origem
VOLTA = 9.0                     # m/s voltando para casa
RENASCIMENTO = 30.0             # s até um ponto vazio ganhar outra criatura
TEMPO_DO_GOLPE_PESADO = 1.5
FATOR_DO_GOLPE_PESADO = 2.2
INTERROMPEM = ("investida", "martelo_de_batalha")
CURA_FORA_DE_COMBATE = 6.0      # vida por segundo, depois de 3 s sem apanhar
RENASCER_EM = 5.0
PONTO_DE_RENASCER = (0.0, -6.0)
INICIO_DO_JOGADOR = (0.0, 0.0)
AREA = (-38.0, 38.0, 16.0, 78.0)   # x0, x1, z0, z1 das criaturas (o campo ao norte da vila)
PONTOS = 9
LIMITE_DO_MAPA = 200.0
MAX_EVENTOS = 400
MAX_ATRASO = 120.0              # s: depois de muito tempo sem contato, a zona pula para perto do agora


def raio_de_aggro(m: Monstro) -> float:
    return 0.0 if m.perigo <= 0 else 6.0 + 8.0 * m.perigo


def pontos_de_origem(semente: int, n: int = PONTOS) -> list[tuple[float, float]]:
    """Pontos espalhados pelo campo, a pelo menos 9 m um do outro."""
    rng = random.Random(semente)
    x0, x1, z0, z1 = AREA
    pts: list[tuple[float, float]] = []
    tentativas = 0
    while len(pts) < n and tentativas < 5000:
        tentativas += 1
        p = (round(rng.uniform(x0, x1), 2), round(rng.uniform(z0, z1), 2))
        if all(math.dist(p, q) >= 9.0 for q in pts):
            pts.append(p)
    return pts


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
    estado: str = "morta"            # ociosa | combate | voltando | morta
    renasce_em: float = 0.0
    destino: tuple[float, float] = (0.0, 0.0)
    proxima_vagada: float = 0.0
    proximo_ataque: float = 0.0
    ataques: int = 0
    pesado_ate: float = -1.0         # > t: preparando o golpe pesado
    atordoada_ate: float = -1.0

    @property
    def viva(self) -> bool:
        return self.estado != "morta"


@dataclass
class EstadoDoJogador:
    pos: tuple[float, float] = INICIO_DO_JOGADOR
    desejado: tuple[float, float] = INICIO_DO_JOGADOR
    hp: float = HP_DO_JOGADOR
    calor: float = 0.0
    gcd: float = 0.0
    recargas: dict[str, float] = field(default_factory=dict)
    conj: Optional[dict[str, Any]] = None
    alvo: Optional[str] = None       # selecionado (Tab/clique)
    engajado: Optional[str] = None   # alvo do ataque automático
    prox_auto: float = 0.0
    defesa_ate: float = -1.0
    caido_ate: float = -1.0
    ultimo_dano: float = -99.0


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _rumo(de, para, passo, parar_a=0.0):
    d = _dist(de, para)
    anda = min(passo, max(0.0, d - parar_a))
    if d < 1e-9 or anda <= 0:
        return de
    return (de[0] + (para[0] - de[0]) * anda / d, de[1] + (para[1] - de[1]) * anda / d)


Escolher = Callable[[], Optional[tuple[Monstro, float, bool]]]      # -> (monstro, patamar, errante) ou None
AoAbater = Callable[[Criatura], dict[str, Any]]                      # -> {"xp":..., "drops": [...]}


class ZonaViva:
    def __init__(self, cb: Combatente, zona: str, semente: int, escolher: Escolher, ao_abater: AoAbater,
                 ao_cair: Optional[Callable[[], None]] = None, ritmo: Ritmo = NORMAL):
        self.cb, self.zona, self.ritmo = cb, zona, ritmo
        self.escolher, self.ao_abater, self.ao_cair = escolher, ao_abater, ao_cair
        self.rng = random.Random(semente)
        self.t = 0.0
        self.j = EstadoDoJogador(calor=cb.calor)
        self.criaturas = [Criatura(f"c{i + 1}", p) for i, p in enumerate(pontos_de_origem(semente))]
        self.eventos: list[dict[str, Any]] = []
        self._prox_evento = 1
        self.passivo = sum(h.potencia for h in cb.habilidades if h.gesto is None and _aplicavel(h, cb.arma, cb.calor))
        for c in self.criaturas:
            self._povoar(c)

    # --- utilidades -------------------------------------------------------------------------
    def _ev(self, tipo: str, **k: Any) -> None:
        self.eventos.append({"n": self._prox_evento, "t": round(self.t, 3), "tipo": tipo, **k})
        self._prox_evento += 1
        if len(self.eventos) > MAX_EVENTOS:
            del self.eventos[: len(self.eventos) - MAX_EVENTOS]

    def criatura(self, cid: Optional[str]) -> Optional[Criatura]:
        return next((c for c in self.criaturas if c.id == cid), None)

    def _M(self, c: Criatura) -> float:
        return poder_do_monstro(c.monstro.perigo, c.patamar)

    def _golpe(self, c: Criatura) -> float:
        M = self._M(c)
        return DANO_DO_JOGADOR * self.cb.poder * min(1.0, 1.2 * (self.cb.poder / M) ** 0.7)

    def _povoar(self, c: Criatura) -> None:
        esc = self.escolher()
        if esc is None:
            c.estado, c.renasce_em = "morta", self.t + RENASCIMENTO
            return
        c.monstro, c.patamar, c.errante = esc
        c.vida_total = VIDA_DO_MONSTRO * self._M(c) * self.ritmo.vida
        c.vida = c.vida_total
        c.pos = c.destino = c.ponto
        c.estado = "ociosa"
        c.ataques, c.pesado_ate, c.atordoada_ate = 0, -1.0, -1.0
        c.proxima_vagada = self.t + self.rng.uniform(1.0, 4.0)
        self._ev("apareceu", criatura=c.id, monstro=c.monstro.id)

    @property
    def caido(self) -> bool:
        return self.t < self.j.caido_ate

    def em_combate(self) -> bool:
        return any(c.estado == "combate" for c in self.criaturas)

    # --- entradas -----------------------------------------------------------------------------
    def aplicar(self, e: dict[str, Any]) -> None:
        j = self.j
        if e["tipo"] == "posicao":
            j.desejado = (e["x"], e["z"])
        elif e["tipo"] == "alvo":
            c = self.criatura(e.get("id"))
            j.alvo = c.id if c is not None and c.viva else None
        elif e["tipo"] == "cancelar":
            if j.conj is not None:
                self._ev("interrompida", id=j.conj["id"], motivo="cancelada")
                j.conj = None
        elif e["tipo"] == "habilidade":
            self._tentar(HABILIDADES[e["id"]], e.get("alvo") or j.alvo)

    def _tentar(self, h: Habilidade, alvo_id: Optional[str]) -> None:
        j, tc = self.j, tecnica(h)
        c = self.criatura(alvo_id)
        motivo = None
        precisa_alvo = tc.efeito != "defesa"
        if self.caido:
            motivo = "você caiu"
        elif precisa_alvo and (c is None or not c.viva or c.estado == "voltando"):
            motivo = "nenhum alvo"
        elif j.conj is not None:
            motivo = "já está conjurando"
        elif self.t + 1e-9 < j.gcd:
            motivo = "ainda não está pronto"
        elif self.t + 1e-9 < j.recargas.get(h.id, 0.0):
            motivo = "em recarga"
        elif not _aplicavel(h, self.cb.arma, j.calor):
            motivo = "calor da forja insuficiente" if j.calor + 1e-9 < h.custo_calor else "a arma não serve para isto"
        elif precisa_alvo and _dist(j.pos, c.pos) > tc.alcance_max:
            motivo = "fora de alcance"
        elif precisa_alvo and _dist(j.pos, c.pos) < tc.alcance_min:
            motivo = "perto demais"
        if motivo:
            self._ev("falhou", id=h.id, motivo=motivo)
            return
        j.gcd = self.t + RECARGA_GLOBAL
        j.calor -= h.custo_calor
        j.recargas[h.id] = self.t + tc.recarga
        if precisa_alvo:
            j.engajado = c.id
            self._provocar(c)
        if tc.conjuracao > 0:
            j.conj = {"id": h.id, "alvo": c.id if c else None, "inicio": round(self.t, 3),
                      "fim": round(self.t + tc.conjuracao, 3), "de": j.pos}
            self._ev("conjurando", id=h.id, fim=j.conj["fim"])
        else:
            self._efeito(h, c)

    def _provocar(self, c: Criatura) -> None:
        if c.estado == "ociosa":
            c.estado = "combate"
            c.proximo_ataque = self.t + 1.0
            self._ev("aggro", criatura=c.id)

    def _efeito(self, h: Habilidade, c: Optional[Criatura]) -> None:
        j, tc = self.j, tecnica(h)
        teto = 1.0 + 3.0 * (CONSTITUICAO.habilidade_potencia_max - 1.0)
        mult = min(teto, 1.0 + 3.0 * bonus_da_habilidade(h, self.cb.arma, PRECISAO_CLASSICA))
        if tc.efeito == "defesa":
            j.defesa_ate = self.t + tc.duracao
            self._ev("efeito", id=h.id, ate=round(j.defesa_ate, 3))
            return
        if c is None or not c.viva:
            return
        if tc.efeito == "investida":
            j.pos = j.desejado = _rumo(j.pos, c.pos, _dist(j.pos, c.pos), 1.8)
            c.atordoada_ate = self.t + tc.duracao
        if c.pesado_ate > self.t and (tc.efeito == "investida" or h.id in INTERROMPEM):
            c.pesado_ate = -1.0
            self._ev("interrompeu", criatura=c.id, id=h.id)
        self._ferir(c, self._golpe(c) * mult, h.id)

    def _ferir(self, c: Criatura, valor: float, fonte: str) -> None:
        c.vida -= valor
        self._provocar(c)
        self._ev("dano", criatura=c.id, fonte=fonte, valor=round(valor, 1))
        if c.vida <= 0:
            c.estado, c.renasce_em = "morta", self.t + RENASCIMENTO
            recompensa = self.ao_abater(c)
            self._ev("abateu", criatura=c.id, monstro=c.monstro.id, nome=c.monstro.nome, **recompensa)
            if self.j.engajado == c.id:
                self.j.engajado = None
            if self.j.alvo == c.id:
                self.j.alvo = None

    # --- o tempo --------------------------------------------------------------------------------
    def avancar(self, ate: float) -> None:
        if ate - self.t > MAX_ATRASO:
            self.t = ate - MAX_ATRASO
        while self.t + PASSO <= ate + 1e-9:
            self.t = round(self.t + PASSO, 6)
            self._passo()

    def _passo(self) -> None:
        j, t = self.j, self.t
        if j.caido_ate > 0 and t >= j.caido_ate:
            j.caido_ate = -1.0
            j.hp = HP_DO_JOGADOR
            j.pos = j.desejado = PONTO_DE_RENASCER
            self._ev("renasceu")
        vivo = not self.caido
        if vivo:
            j.pos = _rumo(j.pos, j.desejado, VELOCIDADE_DE_CORRIDA * FOLGA_DE_MOVIMENTO * PASSO)
            if t - j.ultimo_dano > 3.0 and not self.em_combate() and j.hp < HP_DO_JOGADOR:
                j.hp = min(HP_DO_JOGADOR, j.hp + CURA_FORA_DE_COMBATE * PASSO)
        for c in self.criaturas:
            self._passo_da_criatura(c, vivo)
        if not vivo:
            return
        if j.conj is not None:
            alvo = self.criatura(j.conj["alvo"])
            h = HABILIDADES[j.conj["id"]]
            if _dist(j.pos, j.conj["de"]) > TOLERANCIA_NA_CONJURACAO:
                self._ev("interrompida", id=h.id, motivo="você se moveu")
                j.conj = None
            elif t + 1e-9 >= j.conj["fim"]:
                j.conj = None
                if tecnica(h).efeito != "defesa" and (alvo is None or not alvo.viva):
                    self._ev("falhou", id=h.id, motivo="nenhum alvo")
                elif alvo is not None and _dist(j.pos, alvo.pos) > tecnica(h).alcance_max:
                    self._ev("falhou", id=h.id, motivo="fora de alcance")
                else:
                    self._efeito(h, alvo)
        alvo = self.criatura(j.engajado)
        if (j.conj is None and alvo is not None and alvo.estado == "combate" and t >= j.prox_auto
                and _dist(j.pos, alvo.pos) <= ALCANCE_CORPO):
            self._ferir(alvo, self._golpe(alvo) * FATOR_AUTOMATICO * (1.0 + self.passivo), "automatico")
            j.prox_auto = t + VELOCIDADE_DA_ARMA

    def _passo_da_criatura(self, c: Criatura, jogador_vivo: bool) -> None:
        j, t = self.j, self.t
        if c.estado == "morta":
            if t >= c.renasce_em:
                self._povoar(c)
            return
        m = c.monstro
        if c.estado == "voltando":
            c.pos = _rumo(c.pos, c.ponto, VOLTA * PASSO)
            if _dist(c.pos, c.ponto) < 0.2:
                c.estado, c.vida, c.pesado_ate = "ociosa", c.vida_total, -1.0
                self._ev("voltou", criatura=c.id)
            return
        d = _dist(c.pos, j.pos)
        if c.estado == "ociosa":
            if t >= c.proxima_vagada:
                ang, r = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(0, RAIO_DE_VAGAR)
                c.destino = (c.ponto[0] + r * math.cos(ang), c.ponto[1] + r * math.sin(ang))
                c.proxima_vagada = t + self.rng.uniform(3.0, 7.0)
            c.pos = _rumo(c.pos, c.destino, VAGAR * PASSO)
            if jogador_vivo and d <= raio_de_aggro(m):
                self._provocar(c)
            return
        # combate
        if not jogador_vivo or _dist(c.pos, c.ponto) > COLEIRA:
            c.estado = "voltando"
            if self.j.engajado == c.id:
                self.j.engajado = None
            self._ev("desistiu", criatura=c.id)
            return
        if t < c.atordoada_ate:
            return
        if c.pesado_ate > 0:
            if t + 1e-9 >= c.pesado_ate:
                c.pesado_ate = -1.0
                if d <= ALCANCE_DO_MONSTRO + 1.0:
                    self._acertar(c, FATOR_DO_GOLPE_PESADO, "golpe_pesado")
                c.proximo_ataque = t + self._intervalo(m)
            return
        if d > ALCANCE_DO_MONSTRO - 0.5:
            c.pos = _rumo(c.pos, j.pos, VELOCIDADE_DO_MONSTRO * PASSO, ALCANCE_DO_MONSTRO - 0.7)
            d = _dist(c.pos, j.pos)
        if self.ritmo.atacar and t >= c.proximo_ataque and d <= ALCANCE_DO_MONSTRO + 0.5:
            c.ataques += 1
            if m.perigo >= 0.2 and c.ataques % 3 == 0:
                c.pesado_ate = t + TEMPO_DO_GOLPE_PESADO
                self._ev("monstro_conjurando", criatura=c.id, nome="Golpe pesado", fim=round(c.pesado_ate, 3))
                return
            self._acertar(c, 1.0, "ataque")
            c.proximo_ataque = t + self._intervalo(m)

    def _intervalo(self, m: Monstro) -> float:
        return max(1.2, 2.8 - 1.0 * m.perigo + self.rng.uniform(-0.3, 0.3)) + self.ritmo.espaco_extra

    def _acertar(self, c: Criatura, fator: float, tipo: str) -> None:
        j = self.j
        dano = (DANO_DO_MONSTRO * self._M(c) / math.sqrt(max(0.5, self.cb.poder)) * self.ritmo.dano
                * FATOR_DE_DANO_DO_MONSTRO * fator)
        if self.t < j.defesa_ate:
            dano *= 1.0 - REDUCAO_DA_COURACA
        j.hp -= dano
        j.ultimo_dano = self.t
        if self.ritmo.piso_hp:
            j.hp = max(j.hp, 1.0)
        self._ev("ferido", criatura=c.id, golpe=tipo, valor=round(dano, 1))
        if j.hp <= 0:
            j.hp = 0.0
            j.caido_ate = self.t + RENASCER_EM
            j.conj, j.engajado, j.alvo = None, None, None
            self._ev("derrota", criatura=c.id)
            if self.ao_cair:
                self.ao_cair()

    # --- o que o cliente vê ---------------------------------------------------------------------
    def retrato(self, desde: int = 0) -> dict[str, Any]:
        j, t = self.j, self.t
        conj = j.conj or {}
        return {
            "t": round(t, 3),
            "jogador": {"hp": round(j.hp, 1), "hp_max": HP_DO_JOGADOR, "calor": round(j.calor, 1),
                        "pos": [round(j.pos[0], 3), round(j.pos[1], 3)], "caido": self.caido,
                        "renasce_em": round(max(0.0, j.caido_ate - t), 2) if self.caido else 0.0,
                        "alvo": j.alvo or "", "em_combate": self.em_combate(),
                        "conjurando": {"id": conj.get("id", ""), "alvo": conj.get("alvo") or "",
                                       "inicio": conj.get("inicio", 0.0), "fim": conj.get("fim", 0.0)},
                        "recarga_global": round(max(0.0, j.gcd - t), 2),
                        "recargas_lista": [{"id": k, "resta": round(v - t, 2)} for k, v in j.recargas.items() if v > t],
                        "defesa": round(max(0.0, j.defesa_ate - t), 2)},
            "criaturas": [{"id": c.id, "monstro": c.monstro.id if c.monstro else "", "nome": c.monstro.nome if c.monstro else "",
                           "pos": [round(c.pos[0], 3), round(c.pos[1], 3)], "estado": c.estado,
                           "vida": round(max(0.0, c.vida) / c.vida_total, 4) if c.viva else 0.0,
                           "contra_voce": c.estado == "combate", "pacifica": bool(c.monstro and c.monstro.perigo <= 0),
                           "errante": c.errante,
                           "golpe_pesado": round(max(0.0, c.pesado_ate - t), 2) if c.pesado_ate > t else 0.0,
                           "atordoada": round(max(0.0, c.atordoada_ate - t), 2)}
                          for c in self.criaturas],
            "eventos": [e for e in self.eventos if e["n"] > desde],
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
    """posicao {t,x,z} · alvo {t,id|null} · habilidade {t,id,alvo?} · cancelar {t}. Ordenadas no tempo."""
    if not isinstance(entradas, list) or len(entradas) > MAX_ENTRADAS_POR_LOTE:
        raise ErroDaZona("entradas malformadas")
    ids = {h.id for h in cb.habilidades if h.gesto is not None}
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
            if abs(x) > LIMITE_DO_MAPA or abs(z) > LIMITE_DO_MAPA:
                raise ErroDaZona("posição fora do mapa")
            out.append({"t": t, "tipo": "posicao", "x": x, "z": z})
        elif tipo == "alvo":
            out.append({"t": t, "tipo": "alvo", "id": alvo})
        elif tipo == "habilidade":
            if e.get("id") not in ids:
                raise ErroDaZona("habilidade que este personagem não tem")
            out.append({"t": t, "tipo": "habilidade", "id": e["id"], "alvo": alvo})
        elif tipo == "cancelar":
            out.append({"t": t, "tipo": "cancelar"})
        else:
            raise ErroDaZona("tipo de entrada desconhecido")
    out.sort(key=lambda a: a["t"])
    return out
