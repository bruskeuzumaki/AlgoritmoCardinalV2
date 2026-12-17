"""Bestiário: monstros do campo aberto e das dungeons, e o que eles deixam cair.

REGRA DO PROJETO: a raridade de um drop é afetada SOMENTE pela sorte de quem
abateu o monstro. Nível, classe, grupo, hora do dia, nada disso entra. Por isso
`rolar_raridade` recebe só (sorte, teto do monstro, rng) e a sorte só desloca
o peso das raridades; ela não muda QUANTO nem SE o monstro deixa cair algo.
A sorte é uma estatística privada do personagem.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Optional

from .constituicao import CONSTITUICAO, Constituicao
from .raridade import PESOS_DE_DROP_BASE, RARIDADES, indice

ZONAS = ("campo_aberto", "dungeon", "ruinas_antigas", "abismo_da_forja", "coracao_da_forja")
ZONAS_DE_MASMORRA = ("dungeon", "ruinas_antigas", "abismo_da_forja", "coracao_da_forja")   # contam como dungeon completa

TOPO = 2.6   # patamar da zona de topo

# uso "nucleo": serve de núcleo na forja e eleva a raridade da peça (até o teto da classe).
MATERIAIS_DE_MONSTRO = {
    "pele_de_lobo": {"uso": "comum"},
    "presa_afiada": {"uso": "comum"},
    "nucleo_de_ferro_selvagem": {"uso": "nucleo"},
    "nucleo_de_minerio": {"uso": "nucleo"},
    "nucleo_de_brasa": {"uso": "nucleo"},
    "nucleo_de_runa": {"uso": "nucleo"},
    "nucleo_do_abismo": {"uso": "nucleo"},
    "nucleo_primordial": {"uso": "nucleo"},
    "lasca_do_silencio": {"uso": "nucleo"},      # não cai de ninguém: é de quem ajudou a vencer o primeiro Guardião
}


@dataclass(frozen=True)
class Monstro:
    id: str
    nome: str
    zona: str
    perigo: float                              # só para o designer: não entra no drop
    materiais: tuple[tuple[str, float], ...]   # (material, chance de cair)
    raridade_max: str                          # teto do que este monstro pode soltar
    chefe: bool = False
    patamar: float = 1.0   # escala o poder do monstro: o conteúdo das classes altas


BESTIARIO: tuple[Monstro, ...] = (
    Monstro("coelho_chifrudo", "Coelho Chifrudo", "campo_aberto", 0.0,
            (("pele_de_lobo", 0.3),), "normal"),   # o primeiro passo: quem acabou de começar consegue vencer
    Monstro("lobo_cinzento", "Lobo Cinzento", "campo_aberto", 0.2,
            (("pele_de_lobo", 0.6), ("presa_afiada", 0.3)), "incomum"),
    Monstro("javali_de_ferro", "Javali de Ferro", "campo_aberto", 0.35,
            (("nucleo_de_ferro_selvagem", 0.30), ("pele_de_lobo", 0.2)), "rara"),
    Monstro("golem_de_minerio", "Golem de Minério", "dungeon", 0.6,
            (("nucleo_de_minerio", 0.45),), "epica"),
    Monstro("elemental_de_brasa", "Elemental de Brasa", "dungeon", 0.7,
            (("nucleo_de_brasa", 0.35),), "epica"),
    Monstro("rei_golem", "Rei Golem", "dungeon", 0.95,
            (("nucleo_de_minerio", 1.0),), "lendaria", chefe=True),
    # conteúdo das classes altas: o perigo dá o ritmo da luta, o patamar escala o poder
    Monstro("aprendiz_de_pedra", "Aprendiz de Pedra", "ruinas_antigas", 0.3,
            (("nucleo_de_runa", 0.25),), "rara", patamar=1.5),   # o degrau de entrada das Ruínas
    Monstro("sentinela_de_pedra", "Sentinela de Pedra", "ruinas_antigas", 0.5,
            (("nucleo_de_runa", 0.40),), "epica", patamar=1.5),
    Monstro("guardiao_das_ruinas", "Guardião das Ruínas", "ruinas_antigas", 0.85,
            (("nucleo_de_runa", 1.0),), "lendaria", chefe=True, patamar=1.5),
    Monstro("salamandra_do_abismo", "Salamandra do Abismo", "abismo_da_forja", 0.6,
            (("nucleo_do_abismo", 0.35),), "epica", patamar=2.0),
    Monstro("tita_de_brasa", "Titã de Brasa", "abismo_da_forja", 0.9,
            (("nucleo_do_abismo", 1.0),), "lendaria", chefe=True, patamar=2.0),
    # a zona de topo: existe para quem já passou da épica (os lendários não esgotam o conteúdo)
    Monstro("guardiao_do_nucleo", "Guardião do Núcleo", "coracao_da_forja", 0.65,
            (("nucleo_primordial", 0.30),), "epica", patamar=TOPO),
    Monstro("colosso_do_coracao", "Colosso do Coração", "coracao_da_forja", 0.95,
            (("nucleo_primordial", 1.0),), "lendaria", chefe=True, patamar=TOPO),
)


# Formas evoluídas dos chefes (inspiração: a "Existence Evolution" de The Exiled Heavy Knight). O jogador só
# fica sabendo que o chefe mudou ao reencontrá-lo; as condições nunca aparecem em lugar nenhum.
FORMAS_EVOLUIDAS = {
    "rei_golem": ("Rei Golem Devorador", "Rei Golem Ancestral"),
    "guardiao_das_ruinas": ("Guardião Corrompido", "Guardião Desperto"),
    "tita_de_brasa": ("Titã de Brasa Voraz", "Titã de Brasa Primordial"),
    "colosso_do_coracao": ("Colosso Desperto", "Colosso Primevo"),
}


def nome_do_chefe(m: Monstro, nivel_de_mutacao: int = 0) -> str:
    if nivel_de_mutacao <= 0 or m.id not in FORMAS_EVOLUIDAS:
        return m.nome
    formas = FORMAS_EVOLUIDAS[m.id]
    return formas[min(nivel_de_mutacao, len(formas)) - 1]


def monstros_da_zona(zona: str, chefe: bool = False) -> list[Monstro]:
    return [m for m in BESTIARIO if m.zona == zona and m.chefe == chefe]


def pesos_com_sorte(sorte: float, teto: str, c: Constituicao = CONSTITUICAO) -> dict[str, float]:
    """Peso de cada raridade possível, dado a sorte. Sorte alta puxa para as raras."""
    s = max(0.0, min(c.sorte_max, float(sorte))) / c.sorte_max
    k = c.sorte_forca_maxima * s
    return {r: PESOS_DE_DROP_BASE[r] * math.exp(k * indice(r)) for r in RARIDADES[: indice(teto) + 1]}


def rolar_raridade(sorte: float, teto: str, rng: random.Random, c: Constituicao = CONSTITUICAO) -> str:
    pesos = pesos_com_sorte(sorte, teto, c)
    total = sum(pesos.values())
    x = rng.random() * total
    acc = 0.0
    for r, w in pesos.items():
        acc += w
        if x < acc:
            return r
    return teto


def rolar_drops(monstro: Monstro, sorte: float, rng: random.Random,
                c: Constituicao = CONSTITUICAO) -> list[tuple[str, str]]:
    """Os drops de UM abate: [(material, raridade)]. A chance de cair é fixa do monstro."""
    drops: list[tuple[str, str]] = []
    for material, chance in monstro.materiais:
        if rng.random() < chance:
            drops.append((material, rolar_raridade(sorte, monstro.raridade_max, rng, c)))
    return drops


def eh_nucleo(material: str) -> bool:
    return MATERIAIS_DE_MONSTRO[material]["uso"] == "nucleo"


class Armazem:
    """Estoque de materiais que a Guilda comprou dos caçadores e revende às oficinas."""

    def __init__(self, constituicao: Constituicao = CONSTITUICAO) -> None:
        self.c = constituicao
        self.estoque: dict[tuple[str, str], int] = {}
        self.gasto_em_compras = 0
        self.recebido_em_vendas = 0

    # --- preços (a Guilda compra barato e vende com margem: a diferença sai do mundo) ---
    def preco_de_compra(self, raridade: str) -> int:
        from .raridade import MULTIPLICADOR_DE_VALOR
        return max(1, int(round(self.c.preco_compra_base * MULTIPLICADOR_DE_VALOR[raridade])))

    def preco_de_venda(self, raridade: str) -> int:
        return int(math.ceil(self.preco_de_compra(raridade) * (1.0 + self.c.margem_da_guilda)))

    # --- compra dos caçadores ---------------------------------------------
    def comprar(self, drops: list[tuple[str, str]]) -> int:
        """Recebe os drops e devolve o total a pagar ao caçador."""
        total = 0
        for material, raridade in drops:
            self.estoque[(material, raridade)] = self.estoque.get((material, raridade), 0) + 1
            total += self.preco_de_compra(raridade)
        self.gasto_em_compras += total
        return total

    # --- consulta ---------------------------------------------------------
    def nucleos(self, raridade_min: str = "normal") -> int:
        return sum(q for (m, r), q in self.estoque.items()
                   if eh_nucleo(m) and indice(r) >= indice(raridade_min))

    def melhor_nucleo(self, teto: str, alvo: Optional[str] = None,
                      orcamento: Optional[int] = None) -> Optional[tuple[str, str]]:
        """O núcleo de menor raridade que ainda atende `alvo` (ou o maior que couber no teto
        e no orçamento). Devolve (material, raridade) ou None."""
        candidatos = [(m, r) for (m, r), q in self.estoque.items()
                      if q > 0 and eh_nucleo(m) and indice(r) <= indice(teto)
                      and (orcamento is None or self.preco_de_venda(r) <= orcamento)]
        if not candidatos:
            return None
        if alvo is not None:
            ok = [x for x in candidatos if indice(x[1]) >= indice(alvo)]
            return min(ok, key=lambda x: indice(x[1])) if ok else None
        return max(candidatos, key=lambda x: indice(x[1]))

    # --- venda às oficinas ------------------------------------------------
    def vender(self, material: str, raridade: str, cofre: int) -> int:
        """Vende um núcleo. Devolve o preço pago (que sai do cofre da oficina)."""
        preco = self.preco_de_venda(raridade)
        if self.estoque.get((material, raridade), 0) <= 0:
            raise ValueError("sem estoque desse núcleo")
        if cofre < preco:
            raise ValueError("a oficina não tem moedas para esse núcleo")
        self.estoque[(material, raridade)] -= 1
        self.recebido_em_vendas += preco
        return preco
