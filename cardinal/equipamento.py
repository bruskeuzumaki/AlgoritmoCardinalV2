"""Equipamento: o item forjado visto pelo mundo (raridade + qualidade + valor).

raridade = min(teto da classe de quem forjou, raridade do material)
qualidade = a nota técnica da forja (Refugo..Mestre)

Lendário só sai de classe lendária; épico, de classe épica ou acima. A técnica
não substitui a classe, e a classe não substitui a técnica.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .ferraria.avaliacao import ItemForjado
from .raridade import MULTIPLICADOR_DE_VALOR, maxima, minima

# Raridade que o próprio metal sustenta. Acima disso, só com um núcleo de monstro.
RARIDADE_DO_METAL = {"ferro_bruto": "normal", "ferro_refinado": "normal", "aco": "incomum"}


@dataclass(frozen=True)
class Equipamento:
    item: ItemForjado
    receita: str
    material: str
    raridade: str
    valor: int
    id: int = 0                      # número da peça no mundo (0 = ainda sem registro)
    autores: tuple[str, ...] = ()    # quem forjou: a marca do artesão na peça

    @property
    def qualidade(self) -> str:
        return self.item.tier

    @property
    def nome_completo(self) -> str:
        return f"{self.receita} {self.raridade} (qualidade {self.item.tier})"


def raridade_possivel(material: str, teto_da_classe: str, nucleo: Optional[str] = None) -> str:
    """Raridade que a peça pode ter ANTES de ver como a forja saiu."""
    base = RARIDADE_DO_METAL[material]
    if nucleo is not None:
        base = maxima(base, nucleo)
    return minima(base, teto_da_classe)


def classificar(item: ItemForjado, material: str, teto_da_classe: str,
                nucleo: Optional[str] = None) -> Equipamento:
    raridade = raridade_possivel(material, teto_da_classe, nucleo)
    if item.trincou:
        raridade = "normal"  # sucata não tem raridade a mostrar
    valor = int(round(item.valor * MULTIPLICADOR_DE_VALOR[raridade]))
    return Equipamento(item, item.receita_id, material, raridade, valor)
