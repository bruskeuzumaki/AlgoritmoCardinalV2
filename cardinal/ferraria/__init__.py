"""Simulador de ferraria: forja manual por gestos, física simplificada e verificável."""

from .artesaos import APRENDIZ, MESTRE, NOVATO, Artesao, forjar
from .avaliacao import ETAPAS, ItemForjado
from .equipe import PAPEIS, SessaoEmEquipe, creditos, escalar, forjar_em_equipe
from .receitas import RECEITAS
from .sessao import MATERIAIS, ErroDeForja, SessaoDeForja, reproduzir

__all__ = [
    "APRENDIZ", "MESTRE", "NOVATO", "Artesao", "forjar", "ETAPAS", "ItemForjado",
    "RECEITAS", "PAPEIS", "SessaoEmEquipe", "creditos", "escalar", "forjar_em_equipe", "MATERIAIS", "ErroDeForja", "SessaoDeForja", "reproduzir",
]
