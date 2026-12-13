"""Combate clássico: alvo selecionado, ataque automático e barra de habilidades (estilo MMO).

É o modo do cliente Unity "estilo WoW", até o VR chegar. As regras são as do combate por gestos
(`combate_gestos.py`): o mesmo poder, a mesma vida do monstro, as mesmas habilidades, o mesmo teto. Muda só a
forma de agir:
  - ataque automático a cada VELOCIDADE_DA_ARMA segundos enquanto o monstro está ao alcance do corpo;
  - habilidades pela barra, com recarga global (RECARGA_GLOBAL), recarga própria, tempo de conjuração e alcance;
  - conjuração interrompida se o jogador se mexe;
  - sem gesto não há precisão: toda habilidade vale como um gesto bom (PRECISAO_CLASSICA), nunca como um
    perfeito. Quem joga por gesto (e acerta) continua tendo o teto mais alto.

O servidor decide tudo, como sempre: o cliente manda o que o jogador quis fazer (andar até um ponto, usar uma
habilidade), e o servidor reproduz a luta do zero, num passo de tempo fixo, determinístico pela semente.
O movimento é do cliente, mas o servidor limita a velocidade: um teletransporte vira uma corrida e o cliente
é corrigido pelo retrato.

Espaço: metros no chão (x, z). O jogador começa em INICIO_DO_JOGADOR e o monstro em INICIO_DO_MONSTRO.
Números são calibração provisória.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Optional

from .combate import _aplicavel, bonus_da_habilidade, poder_do_monstro
from .combate_gestos import (DANO_DO_JOGADOR, DANO_DO_MONSTRO, ENFURECE_EM, HP_DO_JOGADOR, LIMITE_DE_LUTA, NORMAL,
                             VIDA_DO_MONSTRO, Combatente, Ritmo)
from .constituicao import CONSTITUICAO, Constituicao
from .habilidades import HABILIDADES, Habilidade

PASSO = 0.05                   # s: passo da reprodução
RECARGA_GLOBAL = 1.5           # s entre habilidades
ALCANCE_CORPO = 3.5            # m (inclui a folga da rede)
ALCANCE_DO_MONSTRO = 2.5
VELOCIDADE_DE_CORRIDA = 7.0    # m/s do jogador
FOLGA_DE_MOVIMENTO = 1.3       # o servidor aceita até 30% acima (latência); acima disso, corrige
VELOCIDADE_DO_MONSTRO = 5.5
RAIO_DE_AGGRO = 10.0
VELOCIDADE_DA_ARMA = 2.0       # s entre golpes automáticos
FATOR_AUTOMATICO = 2.0         # o golpe automático é o "golpe bom" do clássico
PRECISAO_CLASSICA = 0.8
TOLERANCIA_NA_CONJURACAO = 0.3  # m que o jogador pode se mexer conjurando
REDUCAO_DA_COURACA = 0.4
FATOR_DE_DANO_DO_MONSTRO = 0.3  # sem esquiva nem aparo, o monstro bate menos (no gesto, defender é habilidade)
LIMITE_DO_MAPA = 200.0
INICIO_DO_JOGADOR = (0.0, 0.0)
INICIO_DO_MONSTRO = (0.0, 14.0)
MAX_ENTRADAS = 6000


class ErroDoClassico(Exception):
    """Entrada malformada ou impossível."""


@dataclass(frozen=True)
class Tecnica:
    """Como uma habilidade funciona no modo clássico."""
    recarga: float
    conjuracao: float = 0.0
    alcance_min: float = 0.0
    alcance_max: float = ALCANCE_CORPO
    efeito: str = "dano"       # dano | investida | defesa
    duracao: float = 0.0


_ESPECIAIS = {
    "investida": Tecnica(12.0, 0.0, 8.0, 25.0, "investida", 1.5),       # corre até o alvo e o atordoa
    "couraca_de_ferro": Tecnica(20.0, 0.0, 0.0, 1e9, "defesa", 6.0),   # reduz o dano recebido
}


def tecnica(h: Habilidade) -> Tecnica:
    """Mais potência, mais recarga e conjuração mais longa. Os casos especiais estão em _ESPECIAIS."""
    if h.id in _ESPECIAIS:
        return _ESPECIAIS[h.id]
    conj = 0.0 if h.potencia < 0.5 else round(min(2.5, 1.5 * h.potencia), 1)
    return Tecnica(round(4.0 + 10.0 * h.potencia, 1), conj)


def regras_publicas() -> dict[str, Any]:
    return {"recarga_global": RECARGA_GLOBAL, "alcance_corpo": ALCANCE_CORPO, "velocidade_de_corrida": VELOCIDADE_DE_CORRIDA,
            "velocidade_da_arma": VELOCIDADE_DA_ARMA, "raio_de_aggro": RAIO_DE_AGGRO, "limite": LIMITE_DE_LUTA,
            "inicio_do_jogador": list(INICIO_DO_JOGADOR), "inicio_do_monstro": list(INICIO_DO_MONSTRO),
            "tolerancia_na_conjuracao": TOLERANCIA_NA_CONJURACAO}


def barra_de_habilidades(cb: Combatente) -> list[dict[str, Any]]:
    """O que o cliente mostra na barra: só as habilidades ativas que o personagem tem."""
    out = []
    for h in cb.habilidades:
        if h.gesto is None:
            continue
        tc = tecnica(h)
        out.append({"id": h.id, "nome": h.nome, "tipo": h.tipo, "custo_calor": h.custo_calor, "recarga": tc.recarga,
                    "conjuracao": tc.conjuracao, "alcance_min": tc.alcance_min,
                    "alcance_max": min(tc.alcance_max, 999.0), "efeito": tc.efeito})
    return out


# --- tradução e validação -----------------------------------------------------------------
def _num(v: Any, nome: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ErroDoClassico(f"{nome} inválido")
    return float(v)


def traduzir(entradas: Any, cb: Combatente) -> list[dict[str, Any]]:
    if not isinstance(entradas, list) or len(entradas) > MAX_ENTRADAS:
        raise ErroDoClassico("entradas malformadas")
    out = []
    ids = {h.id for h in cb.habilidades if h.gesto is not None}
    for e in entradas:
        if not isinstance(e, dict):
            raise ErroDoClassico("entrada malformada")
        t = _num(e.get("t"), "t")
        if not 0.0 <= t <= LIMITE_DE_LUTA:
            raise ErroDoClassico("tempo fora da luta")
        tipo = e.get("tipo")
        if tipo == "posicao":
            x, z = _num(e.get("x"), "x"), _num(e.get("z"), "z")
            if abs(x) > LIMITE_DO_MAPA or abs(z) > LIMITE_DO_MAPA:
                raise ErroDoClassico("posição fora do mapa")
            out.append({"t": t, "tipo": "posicao", "x": x, "z": z})
        elif tipo == "habilidade":
            if e.get("id") not in ids:
                raise ErroDoClassico("habilidade que este personagem não tem")
            out.append({"t": t, "tipo": "habilidade", "id": e["id"]})
        elif tipo == "cancelar":
            out.append({"t": t, "tipo": "cancelar"})
        else:
            raise ErroDoClassico("tipo de entrada desconhecido")
    out.sort(key=lambda a: a["t"])
    return out


# --- reprodução ------------------------------------------------------------------------------
@dataclass
class RetratoClassico:
    t: float
    venceu: bool
    encerrada: bool
    hp: float
    calor: float
    jogador: tuple[float, float]
    monstro: tuple[float, float]
    vida_do_monstro: float
    vida_total: float
    aggro: bool
    conjurando: Optional[dict[str, Any]]
    gcd_ate: float
    recargas: dict[str, float]
    atordoado_ate: float
    defesa_ate: float
    dano: float
    eventos: list[dict[str, Any]] = field(default_factory=list)
    habilidades_usadas: list[str] = field(default_factory=list)


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _rumo(de: tuple[float, float], para: tuple[float, float], passo: float, parar_a: float = 0.0) -> tuple[float, float]:
    d = _dist(de, para)
    anda = min(passo, max(0.0, d - parar_a))
    if d < 1e-9 or anda <= 0:
        return de
    return (de[0] + (para[0] - de[0]) * anda / d, de[1] + (para[1] - de[1]) * anda / d)


def reproduzir(cb: Combatente, perigo: float, semente: int, log: list[dict[str, Any]], ate: float,
               patamar: float = 1.0, ritmo: Ritmo = NORMAL, c: Constituicao = CONSTITUICAO) -> RetratoClassico:
    ate = min(ate, LIMITE_DE_LUTA)
    M = poder_do_monstro(perigo, patamar)
    vida_total = VIDA_DO_MONSTRO * M * ritmo.vida
    vida = vida_total
    hp, calor = HP_DO_JOGADOR, cb.calor
    pj, desejado, pm = INICIO_DO_JOGADOR, INICIO_DO_JOGADOR, INICIO_DO_MONSTRO
    rng = random.Random(semente * 2654435761 % (2 ** 32) + 17)
    penetracao = min(1.0, 1.2 * (cb.poder / M) ** 0.7)
    golpe = DANO_DO_JOGADOR * cb.poder * penetracao
    passivo = sum(h.potencia for h in cb.habilidades if h.gesto is None and _aplicavel(h, cb.arma, cb.calor))
    teto = 1.0 + 3.0 * (c.habilidade_potencia_max - 1.0)
    aggro, prox_auto, prox_monstro = False, 0.0, 0.0
    gcd, recargas = 0.0, {}
    conj: Optional[dict[str, Any]] = None
    atordoado, defesa = -1.0, -1.0
    dano_total, usadas = 0.0, []
    eventos: list[dict[str, Any]] = []
    i, t = 0, 0.0
    venceu = caiu = False

    def ev(tipo: str, **k: Any) -> None:
        eventos.append({"t": round(t, 3), "tipo": tipo, **k})

    def ferir(valor: float, fonte: str) -> None:
        nonlocal vida, dano_total, aggro, prox_monstro
        vida -= valor
        dano_total += valor
        if not aggro:
            aggro, prox_monstro = True, t + 1.0
        ev("dano", fonte=fonte, valor=round(valor, 1))

    def aplicar(h: Habilidade) -> None:
        nonlocal pj, desejado, atordoado, defesa
        tc = tecnica(h)
        mult = min(teto, 1.0 + 3.0 * bonus_da_habilidade(h, cb.arma, PRECISAO_CLASSICA))
        usadas.append(h.id)
        if tc.efeito == "defesa":
            defesa = t + tc.duracao
            ev("efeito", id=h.id, ate=round(defesa, 3))
            return
        if tc.efeito == "investida":
            d = _dist(pj, pm)
            pj = desejado = _rumo(pj, pm, d, 1.8)
            atordoado = t + tc.duracao
            ev("efeito", id=h.id, ate=round(atordoado, 3))
        ferir(golpe * mult, h.id)

    def tentar(h: Habilidade) -> None:
        nonlocal gcd, calor, conj
        tc = tecnica(h)
        d = _dist(pj, pm)
        motivo = None
        if conj is not None:
            motivo = "já está conjurando"
        elif t + 1e-9 < gcd:
            motivo = "ainda não está pronto"
        elif t + 1e-9 < recargas.get(h.id, 0.0):
            motivo = "em recarga"
        elif not _aplicavel(h, cb.arma, calor):
            motivo = "calor da forja insuficiente" if calor + 1e-9 < h.custo_calor else "a arma não serve para isto"
        elif d > tc.alcance_max:
            motivo = "fora de alcance"
        elif d < tc.alcance_min:
            motivo = "perto demais"
        if motivo:
            ev("falhou", id=h.id, motivo=motivo)
            return
        gcd = t + RECARGA_GLOBAL
        calor -= h.custo_calor
        recargas[h.id] = t + tc.recarga
        if tc.conjuracao > 0:
            conj = {"id": h.id, "inicio": round(t, 3), "fim": round(t + tc.conjuracao, 3), "de": pj}
            ev("conjurando", id=h.id, fim=conj["fim"])
        else:
            aplicar(h)

    passos = int(round(ate / PASSO))
    for k in range(passos + 1):
        t = min(ate, k * PASSO)
        while i < len(log) and log[i]["t"] <= t + 1e-9:
            e = log[i]
            i += 1
            if e["tipo"] == "posicao":
                desejado = (e["x"], e["z"])
            elif e["tipo"] == "cancelar":
                if conj is not None:
                    ev("interrompida", id=conj["id"], motivo="cancelada")
                    conj = None
            else:
                tentar(HABILIDADES[e["id"]])
        if k:
            pj = _rumo(pj, desejado, VELOCIDADE_DE_CORRIDA * FOLGA_DE_MOVIMENTO * PASSO)
        d = _dist(pj, pm)
        if not aggro and d <= RAIO_DE_AGGRO:
            aggro, prox_monstro = True, t + 1.0
        if aggro and t >= atordoado and d > ALCANCE_DO_MONSTRO - 0.5 and k:
            pm = _rumo(pm, pj, VELOCIDADE_DO_MONSTRO * PASSO, ALCANCE_DO_MONSTRO - 0.7)
            d = _dist(pj, pm)
        if conj is not None:
            if _dist(pj, conj["de"]) > TOLERANCIA_NA_CONJURACAO:
                ev("interrompida", id=conj["id"], motivo="você se moveu")
                conj = None
            elif t + 1e-9 >= conj["fim"]:
                h = HABILIDADES[conj["id"]]
                conj = None
                if d > tecnica(h).alcance_max:
                    ev("falhou", id=h.id, motivo="fora de alcance")
                else:
                    aplicar(h)
        if conj is None and d <= ALCANCE_CORPO and t >= prox_auto and (aggro or vida < vida_total):
            ferir(golpe * FATOR_AUTOMATICO * (1.0 + passivo), "automatico")
            prox_auto = t + VELOCIDADE_DA_ARMA
        if vida <= 0:
            venceu = True
            ev("vitoria")
            break
        if ritmo.atacar and aggro and t >= prox_monstro and t >= atordoado and d <= ALCANCE_DO_MONSTRO + 0.5:
            dano = (DANO_DO_MONSTRO * M / math.sqrt(max(0.5, cb.poder)) * (1.0 + t / ENFURECE_EM)
                    * ritmo.dano * FATOR_DE_DANO_DO_MONSTRO)
            if t < defesa:
                dano *= 1.0 - REDUCAO_DA_COURACA
            hp -= dano
            if ritmo.piso_hp:
                hp = max(hp, 1.0)
            ev("ferido", valor=round(dano, 1))
            prox_monstro = t + max(1.2, 2.8 - 1.0 * perigo + rng.uniform(-0.3, 0.3)) + ritmo.espaco_extra
            if hp <= 0:
                caiu = True
                ev("derrota")
                break
    encerrada = venceu or caiu or ate >= LIMITE_DE_LUTA
    return RetratoClassico(round(t, 3), venceu, encerrada, max(0.0, hp), calor, pj, pm, max(0.0, vida), vida_total,
                           aggro, None if conj is None else {k: v for k, v in conj.items() if k != "de"}, gcd,
                           {h: v for h, v in recargas.items() if v > t}, atordoado, defesa, dano_total, eventos, usadas)
