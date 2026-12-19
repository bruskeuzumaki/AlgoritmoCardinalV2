"""Alquimistas roteirizados: quem prepara frascos sem jogador, para provar que uma receita se faz bem nos dois dispositivos
e que a mão faz diferença (como `ferraria/artesaos.py`). Devolvem as mesmas entradas que o cliente mandaria."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

from ..oficio import ritmo_dos_toques
from . import fisica as F


@dataclass(frozen=True)
class Alquimista:
    nome: str
    ritmo: float          # s entre toques (menor, mais rápido)
    tremor: float         # desvio do ritmo, em fração
    atenção: float        # 0..1: quanto do ponto certo da moagem e do despejo ele acerta
    cuidado: float        # 0..1: quão cedo percebe o frasco passando do ponto, e se lembra de mexer
    paciencia: float      # 0..1: quanto do repouso e da janela de calor espera


MESTRE = Alquimista("mestre", 0.22, 0.05, 1.0, 1.0, 1.0)
APRENDIZ = Alquimista("aprendiz", 0.34, 0.30, 0.4, 0.4, 0.4)
NOVATO = Alquimista("novato", 0.45, 0.40, 0.4, 0.15, 0.2)
DISPOSITIVOS = {"mouse": 1.0, "teclado": 1.1}      # o teclado treme um pouco mais; as regras são as mesmas


def _toques(t0: float, ritmo: float, tremor: float, rng: random.Random, ate: float = 0.0, minimo: float = 0.0, precisao: float = 0.0) -> list[list[float]]:
    """Toques alternados a partir de t0, até chegar a `ate` (tempo) ou a `minimo` segundos de trabalho útil."""
    t, lado, saida = t0, 1, [[round(t0, 3), 1]]
    while True:
        t += min(1.4, max(0.1, rng.gauss(ritmo, ritmo * tremor)))       # parou mais que isso: seria outro gesto, e o servidor recusa o vão
        lado = -lado
        saida.append([round(t, 3), lado])
        if ate and t >= ate:
            return saida
        if minimo and len(saida) >= 3:
            dur, p = ritmo_dos_toques(saida, 1e9)
            if dur * p >= minimo:
                return saida


def preparar(receita: dict[str, Any], ingredientes: dict[str, dict[str, Any]], quem: Alquimista, rng: random.Random, dispositivo: str = "mouse") -> list[dict[str, Any]]:
    tremor = quem.tremor * DISPOSITIVOS[dispositivo]
    entradas: list[dict[str, Any]] = []
    t = 1.0
    for i in receita["itens"]:
        k = i["ingrediente"]
        alvo = min(0.95, i["textura"] + rng.gauss(0.0, 0.25 * (1.0 - quem.atenção)) - 0.25 * (1.0 - quem.atenção))
        precisa = -ingredientes[k]["dureza"] * math.log(1.0 - max(0.02, alvo))
        moido = _toques(t, quem.ritmo, tremor, rng, minimo=precisa)
        entradas.append({"tipo": "moer", "ing": k, "toques": moido})
        t = moido[-1][0] + 0.8
        segundos = i["quantidade"] / F.TAXA_DE_DESPEJO * max(0.3, 1.0 + rng.gauss(0.0, 0.25 * (1.0 - quem.atenção)))
        segundos = min(max(segundos, 0.3), 9.5)
        entradas.append({"tipo": "despejar", "ing": k, "t0": round(t, 3), "t": round(t + segundos, 3)})
        t += segundos + 0.8
    a = receita["aquecer"]
    meio = (a["de"] + a["ate"]) / 2.0 + (1.0 - quem.cuidado) * rng.gauss(0.0, 12.0)
    nivel = min(1.0, max(0.05, (meio - F.T_AMBIENTE) / (F.T_CHAMA_MAX - F.T_AMBIENTE)))
    entradas.append({"tipo": "chama", "t": round(t, 3), "nivel": round(nivel, 3)})
    # tempo até chegar no ponto e quanto ficar nele
    subida = -math.log(max(0.05, 1.0 - (a["de"] - F.T_AMBIENTE) / max(1.0, meio - F.T_AMBIENTE))) / F.K_AQUECENDO
    ficar = a["segundos"] * (0.6 + 0.5 * quem.paciencia) + receita["mexer_segundos"] * 0.0
    comeco_da_mexida = t + max(0.0, subida - 12.0 * (0.5 + 0.5 * quem.cuidado))
    fim_da_mexida = t + subida + ficar
    if quem.cuidado > 0.3:
        entradas.append({"tipo": "mexer", "toques": _toques(comeco_da_mexida, quem.ritmo * 1.3, tremor, rng, ate=min(fim_da_mexida, comeco_da_mexida + 85.0))})
        fim = entradas[-1]["toques"][-1][0]
    else:
        fim = fim_da_mexida
    entradas.append({"tipo": "chama", "t": round(fim + 0.5, 3), "nivel": 0.0})
    espera = receita["repouso_segundos"] * (0.4 + 0.8 * quem.paciencia) + 2.0
    entradas.append({"tipo": "engarrafar", "t": round(fim + 0.5 + espera, 3)})
    return entradas
