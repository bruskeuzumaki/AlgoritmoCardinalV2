"""Os ladrilhos do Andar que têm conteúdo, e a regra de quem passa de um para o outro.

O Andar é uma grade de ladrilhos de `mapa.LADO` metros (`mapa.ladrilho`). Só os que estão em mundos/<mundo>/andar1/ladrilhos.json existem para
quem joga: cada um é uma zona do servidor, com id próprio. O de origem, (0, 0), é o Andar de hoje e continua se chamando `campo_aberto`.
As coordenadas são sempre as globais do Andar, em metros: uma posição vale em qualquer zona, e a zona é só dona de um retângulo.

A regra da borda (decidida pelo autor em 22/12/2026):
- ladrilho sem conteúdo é fechado: a borda para quem chega nela, e ninguém entra no vazio;
- quem está em luta não cruza (como a fornalha: nunca no meio de uma luta), e bicho nunca cruza;
- quem atravessa de verdade só vai para um ladrilho que existe.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from . import acervo, mapa

Ladrilho = mapa.Ladrilho
Ponto = tuple[float, float]
MARGEM = 0.05                       # m: onde se para dentro da borda quando ela está fechada

FICA, PASSA, BARRA = "fica", "passa", "barra"


@dataclass(frozen=True)
class Existente:
    t: Ladrilho
    zona: str
    nome: str


_D = acervo.ler("andar1/ladrilhos")
with acervo.conferindo("andar1/ladrilhos"):
    LADRILHOS = tuple(Existente((int(x["t"][0]), int(x["t"][1])), str(x["zona"]), str(x["nome"])) for x in _D["ladrilhos"])
if len({e.t for e in LADRILHOS}) != len(LADRILHOS) or len({e.zona for e in LADRILHOS}) != len(LADRILHOS):
    raise acervo.ErroNoAcervo("andar1/ladrilhos.json: ladrilho ou zona repetidos")
if mapa.ORIGEM not in {e.t for e in LADRILHOS} or next(e for e in LADRILHOS if e.t == mapa.ORIGEM).zona != "campo_aberto":
    raise acervo.ErroNoAcervo("andar1/ladrilhos.json: o ladrilho (0, 0) tem de existir e se chamar campo_aberto")

_POR_T = {e.t: e for e in LADRILHOS}
_POR_ZONA = {e.zona: e for e in LADRILHOS}


def existe(t: Ladrilho) -> bool:
    return t in _POR_T


def zona_do(t: Ladrilho) -> Optional[str]:
    return _POR_T[t].zona if t in _POR_T else None


def ladrilho_da_zona(zona: str) -> Optional[Ladrilho]:
    return _POR_ZONA[zona].t if zona in _POR_ZONA else None


def retangulo(t: Ladrilho) -> tuple[float, float, float, float]:
    """(x0, z0, x1, z1) em metros do Andar."""
    x0, z0 = mapa.canto_do(t)
    return x0, z0, x0 + mapa.LADO, z0 + mapa.LADO


def _para_dentro(pos: Ponto, t: Ladrilho) -> Ponto:
    x0, z0, x1, z1 = retangulo(t)
    return min(max(pos[0], x0 + MARGEM), x1 - MARGEM), min(max(pos[1], z0 + MARGEM), z1 - MARGEM)


def conferir(pos: Ponto, t: Ladrilho, em_luta: bool = False) -> tuple[str, Any]:
    """Quem está no ladrilho `t` foi parar em `pos`. O que o servidor faz com ela:
    (FICA, pos): continua na zona; (PASSA, novo ladrilho): vai para a zona vizinha, no mesmo ponto; (BARRA, pos'): a borda para e a põe de volta dentro."""
    novo = mapa.ladrilho(pos)
    if novo == t:
        return FICA, pos
    if em_luta or not existe(novo):
        return BARRA, _para_dentro(pos, t)
    return PASSA, novo
