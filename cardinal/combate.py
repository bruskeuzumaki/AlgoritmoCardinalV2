"""Poder de combate e resolução de uma luta (abstrata).

`resolver` é o ponto de encaixe do futuro simulador de combate por gestos: ele
vai trocar a probabilidade por física, mantendo a mesma interface de poder.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace
from typing import Optional

from .classes import Personagem, RegistroDeClasses
from .constituicao import CONSTITUICAO, Constituicao
from .habilidades import HABILIDADES, Habilidade
from .progressao import perfil_de_combate, poder_de_classe
from .raridade import MULTIPLICADOR_DE_VALOR, indice

MULT_CLASSE_COMBATE = {"normal": 1.0, "incomum": 1.4, "rara": 2.0, "epica": 2.8, "lendaria": 4.0}


@dataclass(frozen=True)
class Arma:
    raridade: str
    qualidade: float          # nota técnica 0..100
    forjada_por_si: bool = False
    durabilidade: float = 1.0   # 1.0 = nova; a derrota desgasta, o reparo restaura


ARMA_PADRAO = Arma("normal", 50.0, False)


def bonus_da_arma(a: Arma, c: Constituicao = CONSTITUICAO) -> float:
    """Multiplicador da arma sobre o poder da classe. A durabilidade só encolhe o BÔNUS (até o piso):
    uma arma gasta pesa menos, mas o jogador nunca fica sem caminho."""
    cheio = 0.25 * indice(a.raridade) + 0.30 * a.qualidade / 100.0
    return 1.0 + cheio * (c.durabilidade_piso + (1.0 - c.durabilidade_piso) * max(0.0, min(1.0, a.durabilidade)))


def poder_base(raridade_da_classe: str, arma: Optional[Arma], nivel: int = 1, fator: float = 1.0) -> float:
    a = arma or ARMA_PADRAO
    return poder_de_classe(raridade_da_classe, nivel, fator) * bonus_da_arma(a)


def desgastar(arma: Optional[Arma], c: Constituicao = CONSTITUICAO) -> Arma:
    a = arma or ARMA_PADRAO
    return replace(a, durabilidade=max(0.0, a.durabilidade - c.desgaste_por_derrota))


def custo_do_reparo(arma: Arma, c: Constituicao = CONSTITUICAO) -> int:
    return int(math.ceil((1.0 - arma.durabilidade) * c.reparo_custo_base * MULTIPLICADOR_DE_VALOR[arma.raridade]))


def _aplicavel(h: Habilidade, arma: Optional[Arma], calor: float) -> bool:
    a = arma or ARMA_PADRAO
    if h.exige_obra_propria and not a.forjada_por_si:
        return False
    if h.arma_minima is not None and indice(a.raridade) < indice(h.arma_minima):
        return False
    return calor + 1e-9 >= h.custo_calor


def bonus_da_habilidade(h: Habilidade, arma: Optional[Arma], precisao: float) -> float:
    """Quanto a habilidade soma ao multiplicador. A híbrida cresce com a obra; todas
    dependem da precisão do gesto (0..1) que o jogador executou."""
    a = arma or ARMA_PADRAO
    gesto = 0.6 + 0.4 * max(0.0, min(1.0, precisao))
    if h.tipo == "hibrida":
        obra = (0.5 + 0.5 * a.qualidade / 100.0) * (1.0 + 0.15 * indice(a.raridade))
        return h.potencia * obra * gesto
    return h.potencia * gesto


def poder_do_personagem(reg: RegistroDeClasses, p: Personagem, precisao: float = 0.7,
                        usar_habilidades: bool = True, max_habilidades: int = 2,
                        c: Constituicao = CONSTITUICAO) -> tuple[float, list[str]]:
    """Poder total e habilidades usadas. Gasta o calor das usadas.

    O teto da Constituição vale sobre o multiplicador das habilidades, para ninguém
    (nem uma linhagem lendária) virar intocável.
    """
    classe, nivel, fator = perfil_de_combate(reg, p)
    base = poder_base(classe, p.arma, nivel, fator)
    if not usar_habilidades:
        return base, []
    candidatas = []
    for hid in reg.habilidades_de(p):
        h = HABILIDADES[hid]
        if _aplicavel(h, p.arma, p.calor):
            candidatas.append((bonus_da_habilidade(h, p.arma, precisao), h))
    candidatas.sort(key=lambda x: -x[0])
    usadas: list[str] = []
    soma = 0.0
    for bonus, h in candidatas:
        if len(usadas) >= max_habilidades:
            break
        if h.custo_calor > p.calor + 1e-9:
            continue
        p.calor -= h.custo_calor
        soma += bonus
        usadas.append(h.id)
        p.registrar("habilidades_de_oficio_usadas" if h.tipo != "combate" else "habilidades_de_combate_usadas")
    mult = min(c.habilidade_potencia_max, 1.0 + soma)
    return base * mult, usadas


def poder_do_monstro(perigo: float, patamar: float = 1.0) -> float:
    """Poder do monstro. O `patamar` do bestiário (1.0 = zonas iniciais) escala o conteúdo para
    que as classes altas tenham o que enfrentar sem mexer no `perigo` (que dá o ritmo da luta)."""
    return (0.8 + 3.2 * perigo) * patamar


def p_vitoria(poder: float, perigo: float, patamar: float = 1.0) -> float:
    razao = math.log(max(1e-6, poder) / poder_do_monstro(perigo, patamar))
    return max(0.05, min(0.97, 0.5 + 0.5 * math.tanh(1.6 * razao + 0.9)))


def resolver(poder: float, perigo: float, rng: random.Random, patamar: float = 1.0) -> bool:
    """Venceu a luta? Modo abstrato (o padrão agora é o combate por gestos)."""
    return rng.random() < p_vitoria(poder, perigo, patamar)
