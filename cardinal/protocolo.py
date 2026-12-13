"""Protocolo de entrada: qualquer dispositivo (mouse, toque, teclado, voz, câmera, VR)
fala a MESMA língua, e quem interpreta é o servidor.

O cliente nunca diz "acertei o ponto fraco" nem "isto foi uma esquiva": ele manda o que
a mão fez. O servidor traduz para o log de gestos (`combate_gestos`) e reproduz a luta.

Espaço de arena: x de -1 (esquerda) a 1 (direita); y de -1 (topo) a 1 (chão); 1 unidade ~ 1 m.
Tempo: segundos desde o início da luta, no relógio do cliente.

Três tipos de entrada (versão 1):
  {"tipo": "traco", "t": fim, "pontos": [[x, y, t], ...], "habilidade": id opcional}
      - começa no chão (y >= ZONA_DE_ESQUIVA_Y): ESQUIVA para o lado do arrasto (baixo = centro);
      - com "habilidade": o traçado é conferido com o desenho dela (precisão 0..1);
      - senão é um GOLPE: velocidade = comprimento / duração; mira = distância até o ponto
        fraco, que o SERVIDOR calcula (o cliente só o desenha).
  {"tipo": "toque", "t": instante, "x": x, "y": y}          -> APARAR na faixa do toque
  {"tipo": "defesa", "t": instante, "acao": "esquivar"|"aparar", "lado": -1|0|1}
      - teclado, voz ("esquiva esquerda"), câmera ou botão de controle.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from .balanco import limite_pelo_curso
from .combate_gestos import (ALCANCE_DO_BRACO, GESTOS, INTERVALO_MINIMO, LIMITE_DE_LUTA, VELOCIDADE_MAXIMA,
                             Combatente, _reamostrar, precisao_do_gesto)

VERSAO = 1
ZONA_DE_ESQUIVA_Y = 0.55     # arrastar a partir daqui é esquivar
COMPRIMENTO_MINIMO = 0.12    # um traço menor que isto é só um toque
MAX_PONTOS = 600
MAX_ENTRADAS = 4000
FAIXA = 1 / 3                # as três faixas de aparo: esquerda, centro, direita
DENOMINADOR_DA_MIRA = 0.6
FRACO_AMPLITUDE, FRACO_FREQUENCIA = 0.6, 0.9


class ErroDeProtocolo(Exception):
    """Entrada malformada ou impossível."""


def parametros_do_ponto_fraco(semente: int) -> dict[str, float]:
    """O ponto fraco do monstro passeia pela arena; o cliente desenha, o servidor decide."""
    fase = (semente * 2654435761 % 1000) / 1000 * 2 * math.pi
    return {"amplitude": FRACO_AMPLITUDE, "frequencia": FRACO_FREQUENCIA, "fase": round(fase, 6)}


def ponto_fraco(t: float, semente: int) -> float:
    p = parametros_do_ponto_fraco(semente)
    return p["amplitude"] * math.sin(p["frequencia"] * t + p["fase"])


def regras_publicas() -> dict[str, Any]:
    """O que o cliente precisa saber para desenhar e para treinar (nada do que decide a luta)."""
    return {
        "versao": VERSAO,
        "zona_de_esquiva_y": ZONA_DE_ESQUIVA_Y,
        "intervalo_minimo": INTERVALO_MINIMO,
        "limite_de_luta": LIMITE_DE_LUTA,
        "alcance_do_braco": ALCANCE_DO_BRACO,
        "gestos": {k: [[round(x, 4), round(y, 4)] for x, y in v] for k, v in GESTOS.items()},
    }


def _numero(v: Any, nome: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ErroDeProtocolo(f"{nome} inválido")
    return float(v)


def _faixa_do_x(x: float) -> int:
    return -1 if x < -FAIXA else (1 if x > FAIXA else 0)


def _lado(v: Any) -> int:
    if v not in (-1, 0, 1) or isinstance(v, bool):
        raise ErroDeProtocolo("lado inválido")
    return int(v)


def _traco(e: dict[str, Any], quem: int, semente: int, comb: Combatente) -> dict[str, Any]:
    pts = e.get("pontos")
    if not isinstance(pts, list) or not 2 <= len(pts) <= MAX_PONTOS:
        raise ErroDeProtocolo("traço sem pontos suficientes")
    xs, ys, ts = [], [], []
    for p in pts:
        if not isinstance(p, (list, tuple)) or len(p) != 3:
            raise ErroDeProtocolo("ponto malformado")
        x, y, t = (_numero(p[0], "x"), _numero(p[1], "y"), _numero(p[2], "t"))
        if abs(x) > 1.5 or abs(y) > 1.5:
            raise ErroDeProtocolo("ponto fora da arena")
        if ts and t < ts[-1]:
            raise ErroDeProtocolo("pontos fora de ordem")
        xs.append(x), ys.append(y), ts.append(t)
    fim, dur = ts[-1], max(1e-3, ts[-1] - ts[0])
    comprimento = sum(math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]) for i in range(1, len(xs)))
    if comprimento < COMPRIMENTO_MINIMO:
        raise ErroDeProtocolo("traço curto demais: use toque")
    if ys[0] >= ZONA_DE_ESQUIVA_Y:                                  # esquiva
        dx, dy = xs[-1] - xs[0], ys[-1] - ys[0]
        lado = 0 if abs(dx) < 0.15 else (1 if dx > 0 else -1)
        return {"t": fim, "quem": quem, "acao": "esquivar", "lado": lado}
    habilidade = e.get("habilidade")
    if habilidade is not None:                                      # habilidade: o desenho é conferido depois
        h = next((x for x in comb.habilidades if x.id == habilidade and x.gesto), None)
        if h is None:
            raise ErroDeProtocolo("habilidade que este combatente não tem")
        if comprimento > 15.0:
            raise ErroDeProtocolo("traço longo demais para um gesto")
        tr = [[max(-ALCANCE_DO_BRACO, min(ALCANCE_DO_BRACO, x)), max(-ALCANCE_DO_BRACO, min(ALCANCE_DO_BRACO, y))]
              for x, y in _reamostrar(list(zip(xs, ys)), 24)]
        return {"t": fim, "quem": quem, "acao": "habilidade", "id": h.id, "tracado": tr,
                "precisao": round(precisao_do_gesto([tuple(p) for p in tr], h.gesto), 3)}
    # golpe: a velocidade é medida no traço e limitada como a de um braço (teto e curso; ver balanco.py),
    # então um peteleco curto de mouse não vale um golpe cheio de VR
    vel = min(VELOCIDADE_MAXIMA, comprimento / dur, limite_pelo_curso(comprimento))
    t_meio = (ts[0] + ts[-1]) / 2
    x_meio = sum(xs) / len(xs)
    mira = max(-1.0, min(1.0, (x_meio - ponto_fraco(t_meio, semente)) / DENOMINADOR_DA_MIRA))
    return {"t": fim, "quem": quem, "acao": "golpear", "vel": round(vel, 3), "mira": round(mira, 3)}


def traduzir(entradas: list[dict[str, Any]], combatentes: list[Combatente], semente: int,
             quem: int = 0) -> list[dict[str, Any]]:
    """Entradas brutas de UM jogador -> log de gestos (ordenado, com intervalo mínimo respeitado).
    Entradas rápidas demais para um braço humano são descartadas; o que é impossível é recusado."""
    if not isinstance(entradas, list) or len(entradas) > MAX_ENTRADAS:
        raise ErroDeProtocolo("entradas malformadas")
    if not 0 <= quem < len(combatentes):
        raise ErroDeProtocolo("jogador inválido")
    saida: list[dict[str, Any]] = []
    for e in entradas:
        if not isinstance(e, dict):
            raise ErroDeProtocolo("entrada malformada")
        tipo = e.get("tipo")
        if tipo == "traco":
            a = _traco(e, quem, semente, combatentes[quem])
        elif tipo == "toque":
            x, y = _numero(e.get("x"), "x"), _numero(e.get("y"), "y")
            if abs(x) > 1.5 or abs(y) > 1.5:
                raise ErroDeProtocolo("toque fora da arena")
            a = {"t": _numero(e.get("t"), "t"), "quem": quem, "acao": "aparar", "lado": _faixa_do_x(x)}
        elif tipo == "defesa":
            if e.get("acao") not in ("esquivar", "aparar"):
                raise ErroDeProtocolo("defesa desconhecida")
            a = {"t": _numero(e.get("t"), "t"), "quem": quem, "acao": e["acao"], "lado": _lado(e.get("lado"))}
        else:
            raise ErroDeProtocolo("tipo de entrada desconhecido")
        if not 0 <= a["t"] <= LIMITE_DE_LUTA:
            raise ErroDeProtocolo("tempo fora da luta")
        saida.append(a)
    saida.sort(key=lambda a: a["t"])
    limpo: list[dict[str, Any]] = []
    for a in saida:
        if limpo and a["t"] - limpo[-1]["t"] < INTERVALO_MINIMO - 1e-9:
            continue                      # o braço humano não age mais rápido que isto
        limpo.append(a)
    return limpo


def comando_de_voz(texto: str) -> Optional[dict[str, Any]]:
    """Frase falada (em português) -> defesa. Ex.: 'esquiva esquerda', 'apara no centro'.
    O reconhecimento é do navegador; esta função é só o dicionário, e serve de teste."""
    t = " ".join(texto.lower().replace("á", "a").replace("ã", "a").replace("ê", "e").split())
    acao = "esquivar" if t.startswith(("esquiv", "desvi", "pula")) else ("aparar" if t.startswith(("apar", "bloque", "defend")) else None)
    if acao is None:
        return None
    lado = -1 if "esquerd" in t else (1 if "direit" in t else (0 if ("centro" in t or "meio" in t or "baixo" in t) else None))
    return None if lado is None else {"tipo": "defesa", "acao": acao, "lado": lado}
