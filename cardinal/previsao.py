"""O que esperar de uma luta comum, antes dela: quantos golpes até o bicho cair, e se a pessoa cai primeiro.

É a conta de `zona_viva` sem sorteio e sem habilidade nenhuma, só com o ataque comum. Serve para comparar uma arma
com a outra na tela da forja; não promete a luta de ninguém. `testes/test_previsao.py` a confere com a luta de verdade.
"""
from __future__ import annotations

import math
from typing import NamedTuple

from .artes import PARADO_PARA_TOCAR
from .bestiario import Monstro
from .caminhos import CAMINHOS
from .combate import _aplicavel, poder_do_monstro
from .combate_classico import FATOR_AUTOMATICO, FATOR_DE_DANO_DO_MONSTRO, VELOCIDADE_DA_ARMA
from .combate_gestos import DANO_DO_JOGADOR, DANO_DO_MONSTRO, HP_DO_JOGADOR, VIDA_DO_MONSTRO, Combatente
from .zona_viva import FATOR_DO_GOLPE_PESADO, TEMPO_DO_GOLPE_PESADO

PRIMEIRO_ATAQUE = 1.0            # s até o bicho dar o primeiro golpe
DEMAIS = 60                      # golpes: daí em diante a luta não existe


class Previsao(NamedTuple):
    golpes: int
    vence: bool


def _soma(cb: Combatente, qual: str) -> float:
    m = 1.0
    for h in cb.habilidades:
        if h.jeito and qual in h.jeito and _aplicavel(h, cb.arma, cb.calor):
            m *= 1.0 + h.jeito[qual]
    return m


def _apanha(cb: Combatente, bicho: Monstro, segundos: float) -> float:
    """O que o bicho tira nesse tempo: a cada terceiro ataque ele ergue um golpe pesado, como na zona."""
    M = poder_do_monstro(bicho.perigo, bicho.patamar)
    fere = CAMINHOS[cb.caminho].fere if cb.caminho in CAMINHOS else 1.0
    um = DANO_DO_MONSTRO * M / math.sqrt(max(0.5, cb.poder)) * FATOR_DE_DANO_DO_MONSTRO * fere * _soma(cb, "toma")
    espera, t, n, total = max(1.2, 2.8 - bicho.perigo), PRIMEIRO_ATAQUE, 0, 0.0
    while t <= segundos:
        n += 1
        if bicho.perigo >= 0.2 and n % 3 == 0:
            t += TEMPO_DO_GOLPE_PESADO
            if t > segundos:
                break
            total += um * FATOR_DO_GOLPE_PESADO
        else:
            total += um
        t += espera
    return total


def luta(cb: Combatente, fio: float, bicho: Monstro) -> Previsao:
    M = poder_do_monstro(bicho.perigo, bicho.patamar)
    toque = CAMINHOS[cb.caminho].toque if cb.caminho in CAMINHOS else None
    passivo = sum(h.potencia for h in cb.habilidades if not h.ativa and _aplicavel(h, cb.arma, cb.calor))
    golpe = (DANO_DO_JOGADOR * cb.poder * min(1.0, 1.2 * (cb.poder / M) ** 0.7) * fio * (1.0 + passivo)
             * (toque.forca if toque else FATOR_AUTOMATICO) * _soma(cb, "dano") * _soma(cb, "dano_um"))
    golpes = max(1, math.ceil(VIDA_DO_MONSTRO * M / golpe - 1e-9))
    if golpes > DEMAIS:
        return Previsao(golpes, False)
    cada = (toque.cada if toque else VELOCIDADE_DA_ARMA) / _soma(cb, "ritmo")
    comeca = PARADO_PARA_TOCAR if toque else 0.0
    return Previsao(golpes, _apanha(cb, bicho, comeca + (golpes - 1) * cada) < HP_DO_JOGADOR)
