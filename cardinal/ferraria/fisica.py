"""Física simplificada da forja.

As faixas são inspiradas na metalurgia real (cores do aço aquecido, temperatura
crítica pela concentração de carbono, cores de revenimento), mas as fórmulas
são APROXIMAÇÕES de jogo, não um modelo validado. O objetivo é que cada
decisão do ferreiro tenha uma consequência física coerente e previsível.

Tudo aqui é determinístico: o mesmo conjunto de gestos dá sempre o mesmo item.
"""

from __future__ import annotations

import math
from typing import Sequence

from ..oficio import limitar as _limitar

T_AMBIENTE = 25.0
K_AR = 0.015      # resfriamento ao ar (1/s), peça de 1 kg
K_FORJA = 0.12    # aquecimento na forja (1/s), peça de 1 kg
T_FRIO = 600.0    # abaixo disso o ferro não deforma: só trinca
T_QUEIMA = 1300.0  # acima disso o ferro queima (faísca, esfarela)
PASSO = 0.25      # passo da integração, em segundos


limitar = _limitar          # o mesmo de todos os ofícios (cardinal/oficio.py)


def _interpolar(pontos: Sequence[tuple[float, float]], x: float) -> float:
    if x <= pontos[0][0]:
        return pontos[0][1]
    for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pontos[-1][1]


# --- temperatura --------------------------------------------------------
def temperatura_da_forja(fole: float) -> float:
    """O fole controla a temperatura máxima do fogo: 600 °C (fraco) a 1400 °C."""
    return 600.0 + 800.0 * limitar(fole)


def esfriar(T: float, dt: float, k: float) -> float:
    return T_AMBIENTE + (T - T_AMBIENTE) * math.exp(-k * dt)


def aquecer_rumo(T: float, T_forja: float, dt: float, k: float) -> float:
    return T_forja + (T - T_forja) * math.exp(-k * dt)


# --- trabalhabilidade e cor ---------------------------------------------
_TRAB = [(600.0, 0.0), (900.0, 0.8), (1150.0, 1.0), (1300.0, 0.7), (1500.0, 0.3)]


def trabalhabilidade(T: float) -> float:
    """0 = frio demais (só trinca) ... 1 = ideal (laranja/amarelo)."""
    return _interpolar(_TRAB, T)


ESCALA_DE_COR = (
    "fria", "vermelho escuro", "vermelho cereja", "vermelho claro",
    "laranja", "amarelo", "amarelo claro", "branco",
)
_LIMITES_DE_COR = (600.0, 750.0, 850.0, 950.0, 1100.0, 1250.0, 1350.0)


def cor_aparente(T: float) -> str:
    """O que o ferreiro VÊ. Num cliente VR é isto que vai para o shader."""
    for limite, nome in zip(_LIMITES_DE_COR, ESCALA_DE_COR):
        if T < limite:
            return nome
    return ESCALA_DE_COR[-1]


def indice_da_cor(nome: str) -> int:
    return ESCALA_DE_COR.index(nome)


# Cores de revenimento (a película de óxido muda de cor com a temperatura).
CORES_DE_REVENIMENTO = {
    "palha_clara": 220.0, "palha": 240.0, "marrom": 260.0,
    "purpura": 280.0, "azul": 300.0, "azul_claro": 320.0,
}


# --- metalurgia ----------------------------------------------------------
# Meios de têmpera: quão rápido esfriam (severidade). Mais severo = mais duro,
# mais risco de trincar.
SEVERIDADE_DO_MEIO = {"ar": 0.15, "oleo": 0.55, "agua": 1.0}


def temperatura_critica(carbono: float) -> float:
    """Acima dela o aço pode endurecer na têmpera (A3, aproximada)."""
    return max(727.0, 912.0 - 203.0 * math.sqrt(max(carbono, 0.0)))


def dureza_maxima(carbono: float) -> float:
    """Dureza (HRC) máxima alcançável com têmpera total."""
    return 20.0 + 44.0 * math.sqrt(min(max(carbono, 0.0), 0.8))


def dureza_recozida(carbono: float) -> float:
    return 10.0 + 10.0 * max(carbono, 0.0)


def tenacidade_base(carbono: float) -> float:
    """0..1. Mais carbono = mais duro, menos tenaz."""
    return limitar(0.95 - 0.45 * carbono)


def fragilidade_da_tempera(carbono: float) -> float:
    """Quanto da tenacidade a têmpera total destrói. Martensita de muito carbono é bem mais frágil."""
    return min(0.85, 0.15 + 0.9 * max(carbono, 0.0))


def severidade_necessaria(carbono: float) -> float:
    """Aço de pouco carbono precisa de têmpera mais severa para endurecer."""
    return max(0.2, 1.0 - 0.9 * carbono)
