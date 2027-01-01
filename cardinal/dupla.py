"""A dupla que espera na porta do Depósito: quem são, onde ficam, quando falam e quando aceitam descer.

São dois personagens simulados, de classe comum e força fixa, e nenhum deles cura (decisão D4 do MVP). O corpo deles é o programa `companheiro.py --dupla`,
que joga pela API como qualquer pessoa. O que eles dizem e aceitam mora aqui, no servidor: assim vale igual seja qual for o programa que os move.
Só existem em mundo de teste. O que dizem está em historia.DUPLA.
"""

from __future__ import annotations

import math
from typing import Optional

from . import andar
from .historia import DUPLA, DUPLA_FAZER

QUEM: dict[str, tuple[str, andar.Ponto]] = {"guerreiro": ("Mécia", (19.2, 4.0)), "guardiao": ("Soeiro", (19.2, -2.0))}      # classe -> (nome, onde espera)
NOMES = tuple(n for n, _ in QUEM.values())
NIVEL = 3
PERTO, LONGE = 8.0, 14.0          # m: a que distância puxam conversa, e quanto é preciso se afastar para que puxem outra
DESCANSO = 120.0                  # s: não repetem a mesma conversa antes disto
ENTRE_FALAS = 3.5                 # s entre a fala de um e a do outro
SILENCIO = 5.0                    # s sem notícia do jogo de alguém: se ela reaparece depois disto, o jogo caiu, e não foi ela que saiu
ESPERA = 600.0                    # s que aguardam, no mesmo lugar, quem sumiu lá dentro
DENTRO = ("dungeon", "fundo")


def e_da_dupla(apelido: str) -> bool:
    return apelido.casefold() in {n.casefold() for n in NOMES}


def fala(nome: str, quando: str) -> str:
    return DUPLA[quando][nome]


def nome_de(da_porta: str) -> str:
    return QUEM[da_porta][0]


def porque_nao(aprendiz: bool, lugar: str, da_porta: str) -> str:
    """O que respondem a um convite que não aceitam; vazio se aceitam."""
    quando = "cedo_convite" if aprendiz else "de_dentro" if lugar in DENTRO else ""
    return f"{nome_de(da_porta)}: \"{fala(nome_de(da_porta), quando)}\"" if quando and da_porta else ""


def perto(aqui: andar.Ponto, deles: Optional[andar.Ponto], ja_estava: bool) -> bool:
    return deles is not None and math.dist(aqui, deles) <= (LONGE if ja_estava else PERTO)


def fazer(armados: list[bool]) -> str:
    """A tarefa de quem já chamou a dupla: armar ou descer. `armados`: se cada um dos que estão no grupo tem arma forjada; vazia, se não há nenhum."""
    return "" if not armados else DUPLA_FAZER["descer"] if all(armados) else DUPLA_FAZER["armar"]
