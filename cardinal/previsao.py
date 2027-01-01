"""O que esperar de uma arma antes da luta: o dano de um ataque comum e, para quem calibra, quantos golpes até o bicho cair.

O dano vai para a tela. A conta dos golpes, não (o autor, 31/12/2026: "o jogador ficará intimidado em enfrentar alguns monstros
por achar que não vale a pena"): ela serve ao observatório (tema "golpes") e aos estudos.

É a conta de `zona_viva` sem sorteio e sem habilidade nenhuma. Não promete a luta de ninguém. `testes/test_previsao.py` a confere com a luta de verdade.
"""
from __future__ import annotations

import math
from typing import NamedTuple

from .artes import PARADO_PARA_TOCAR
from .bestiario import Monstro
from .caminhos import CAMINHOS
from .combate import _aplicavel, poder_do_monstro
from .combate_classico import FATOR_AUTOMATICO, FATOR_DE_DANO_DO_MONSTRO, VELOCIDADE_DA_ARMA
from .combate_gestos import DANO_DO_JOGADOR, DANO_DO_MONSTRO, VIDA_DO_MONSTRO, Combatente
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
    um = DANO_DO_MONSTRO * M / math.sqrt(max(0.5, cb.poder)) * FATOR_DE_DANO_DO_MONSTRO * fere * _soma(cb, "toma") / cb.aguenta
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


NA_TELA = 10                     # vida e dano aparecem vezes dez: a luta é a mesma, e a diferença entre duas notas passa a caber no número


def na_tela(quanto: float) -> int:
    """Um dano ou uma vida como a pessoa os lê. O que vai dentro da luta (`hp`, `valor` dos eventos) segue na medida de sempre, e é o jogo que o multiplica."""
    return round(quanto * NA_TELA)


def dano(cb: Combatente, fio: float) -> float:
    """Um ataque comum num bicho à altura da pessoa. Contra um muito mais forte, parte do golpe raspa (`zona_viva._golpe`)."""
    toque = CAMINHOS[cb.caminho].toque if cb.caminho in CAMINHOS else None
    passivo = sum(h.potencia for h in cb.habilidades if not h.ativa and _aplicavel(h, cb.arma, cb.calor))
    return (DANO_DO_JOGADOR * cb.poder * fio * cb.golpe * (1.0 + passivo) * (toque.forca if toque else FATOR_AUTOMATICO)
            * _soma(cb, "dano") * _soma(cb, "dano_um"))


def luta(cb: Combatente, fio: float, bicho: Monstro, vida: float = 1.0, mao: float = 1.0) -> Previsao:
    """`vida` e `mao`: a medida do lugar (mapa.Regiao.vida, masmorra.VIDA_DAQUI e MAO_DAQUI). Sem elas, a conta é a do pé da vila."""
    M = poder_do_monstro(bicho.perigo, bicho.patamar)
    toque = CAMINHOS[cb.caminho].toque if cb.caminho in CAMINHOS else None
    golpe = dano(cb, fio) * min(1.0, 1.2 * (cb.poder / M) ** 0.7)
    golpes = max(1, math.ceil(VIDA_DO_MONSTRO * M * vida / golpe - 1e-9))
    if golpes > DEMAIS:
        return Previsao(golpes, False)
    cada = (toque.cada if toque else VELOCIDADE_DA_ARMA) / (_soma(cb, "ritmo") * cb.mao)
    comeca = PARADO_PARA_TOCAR if toque else 0.0
    return Previsao(golpes, _apanha(cb, bicho, comeca + (golpes - 1) * cada) * mao < cb.vida)
