"""Raridade: a escala que vale para classes, materiais e equipamentos.

Duas coisas diferentes, de propósito:
  - RARIDADE (normal a lendária) vem da classe de quem faz e do material usado;
    habilidade não compra raridade.
  - QUALIDADE (Refugo a Mestre) é a nota técnica da forja; mostra o quão bem
    feito o item ficou dentro da sua raridade.
"""

from __future__ import annotations

RARIDADES = ("normal", "incomum", "rara", "epica", "lendaria")
# Como se diz a quem joga (o autor, 01/01/2027). A tela nunca conta quantas existem: só mostra as que a pessoa já conhece,
# para que uma nova possa chegar um dia sem ter sido anunciada.
NA_TELA = {"normal": "Comum", "incomum": "Incomum", "rara": "Raro", "epica": "Épico", "lendaria": "Lendário"}

# Quanto a raridade multiplica o valor de um item.
MULTIPLICADOR_DE_VALOR = {"normal": 1.0, "incomum": 2.0, "rara": 4.0, "epica": 8.0, "lendaria": 20.0}

# Peso de cada raridade num drop, antes da sorte (somam 100).
PESOS_DE_DROP_BASE = {"normal": 70.0, "incomum": 22.0, "rara": 6.5, "epica": 1.4, "lendaria": 0.1}


def indice(raridade: str) -> int:
    try:
        return RARIDADES.index(raridade)
    except ValueError:
        raise ValueError(f"raridade desconhecida: {raridade!r}") from None


def minima(*raridades: str) -> str:
    return min(raridades, key=indice)


def maxima(*raridades: str) -> str:
    return max(raridades, key=indice)


def pode_atender(teto: str, exigida: str) -> bool:
    """Uma classe faz itens até a sua raridade. Lendário só sai de classe lendária."""
    return indice(exigida) <= indice(teto)
