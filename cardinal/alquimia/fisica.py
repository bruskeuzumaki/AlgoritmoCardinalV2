"""Física da alquimia: o calor do frasco e a moagem. Aproximações de jogo, determinísticas, como a da forja.

O jogador nunca vê a temperatura: vê o ASPECTO do frasco (parado, vapor, bolhas, fervura, fumaça) e a TEXTURA do que moeu
(profissao.md, regra 3). Os números ficam aqui.
"""

from __future__ import annotations

import math

from ..oficio import limitar

T_AMBIENTE = 22.0
T_CHAMA_MAX = 200.0       # °C a que o frasco tende com a chama toda
K_AQUECENDO = 0.05        # 1/s: com a chama acesa
K_ESFRIANDO = 0.02        # 1/s: com a chama apagada
T_QUEIMA = 110.0          # acima disto o fundo queima, mexendo ou não
PASSO = 0.5               # s
TAXA_DE_DESPEJO = 0.25    # porções por segundo, na mão de quem derrama
DOSE_MAXIMA = 2.5         # porções de um só ingrediente: o frasco não cabe mais
RENDIMENTO_DA_MOAGEM = 1.0

ASPECTOS = ((40.0, "parado"), (65.0, "vapor"), (90.0, "bolhas"), (T_QUEIMA, "fervura"), (math.inf, "fumaça"))
TEXTURAS = ((0.25, "grosso"), (0.55, "areia"), (0.85, "farinha"), (math.inf, "pó"))


def temperatura(T: float, dt: float, nivel: float) -> float:
    """Exata para a chama constante em `dt`: o frasco tende à temperatura da chama."""
    alvo = T_AMBIENTE + limitar(nivel) * (T_CHAMA_MAX - T_AMBIENTE)
    k = K_AQUECENDO if nivel > 0 else K_ESFRIANDO
    return alvo + (T - alvo) * math.exp(-k * dt)


def aspecto(T: float) -> str:
    return next(nome for ate, nome in ASPECTOS if T < ate)


def moagem(trabalho: float, dureza: float) -> float:
    """O quanto ficou fino (0 inteiro, 1 pó) depois de `trabalho` segundos de mão boa. Duro leva mais tempo."""
    return 1.0 - math.exp(-trabalho * RENDIMENTO_DA_MOAGEM / dureza)


def textura(fino: float) -> str:
    return next(nome for ate, nome in TEXTURAS if fino < ate)
