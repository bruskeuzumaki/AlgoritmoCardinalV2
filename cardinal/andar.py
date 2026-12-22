"""O desenho do primeiro Andar: estradas, rio, fornalhas, lugares e campos de caça, em metros do servidor (x leste, z norte).

O vale da vila é a cabeceira norte. A estrada desce para o sul por quase um quilômetro até o Pouso das Três Fumaças. Quem desenha a
paisagem (cliente-unreal/Fonte/gerar_terras.py) e quem cuida das regras leem daqui; nada disso se repete em outro lugar.

As FORNALHAS são a viagem rápida, e ela se conquista andando: quem acende uma volta a ela, de qualquer outra acesa.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from . import acervo

Ponto = tuple[float, float]


def _ponto(p: Any) -> Ponto:
    return (float(p[0]), float(p[1]))


def _linha(xs: Any) -> tuple[Ponto, ...]:
    return tuple((float(a), float(b)) for a, b in xs)


@dataclass(frozen=True)
class Fornalha:
    id: str
    nome: str
    pos: Ponto
    texto: str                          # o que se sente ao acendê-la


@dataclass(frozen=True)
class Veio:
    id: str
    nome: str
    pos: Ponto
    texto: str                          # o que se sente ao pôr a mão na rocha
    reserva: float                      # quanto ferro há quando está cheio
    volta: float                        # quanto volta por dia do mundo
    rico: float                         # chance de uma pedra sair melhor que as outras


# O desenho mora em mundos/<mundo>/andar1/andar.json (decisão 5 da arquitetura): aqui só se lê e se confere.
_D = acervo.ler("andar1/andar")
with acervo.conferindo("andar1/andar"):
    CANTO: Ponto = _ponto(_D["canto"])     # o canto sudoeste das terras
    LADO = float(_D["lado"])
    VALE = tuple(float(x) for x in _D["vale"])     # o vale da vila, que tem terreno próprio (x0, z0, x1, z1)

    ESTRADA, OESTE, LESTE, LAGO = (_linha(_D["caminhos"][k]) for k in ("estrada", "oeste", "leste", "lago"))
    CAMINHOS = (ESTRADA, OESTE, LESTE, LAGO)

    RIO = _linha(_D["rio"])
    PONTE: Ponto = _ponto(_D["ponte"])      # onde a estrada cruza o rio
    CASEBRE: tuple[Ponto, float] = (_ponto(_D["casebre"]["pos"]), float(_D["casebre"]["giro"]))      # a casa de quem joga: centro e giro (0 = entrada ao sul)
    SOLEIRA: Ponto = _ponto(_D["soleira"])  # onde se pisa diante da entrada dela
    OLHO_DAGUA: tuple[Ponto, float] = (_ponto(_D["olho_dagua"]["pos"]), float(_D["olho_dagua"]["raio"]))      # o lago: centro e raio

    # As FORNALHAS são a viagem rápida. Os VEIOS são do mundo, não de quem passa: o que um tira, o outro não encontra. Volta com os dias.
    FORNALHAS = tuple(Fornalha(f["id"], f["nome"], _ponto(f["pos"]), f["texto"]) for f in _D["fornalhas"])
    A_DA_VILA = "vila"
    VEIOS = tuple(Veio(v["id"], v["nome"], _ponto(v["pos"]), v["texto"], float(v["reserva"]), float(v["volta"]), float(v["rico"])) for v in _D["veios"])

    ALCANCE = float(_D["alcance"])          # m: perto o bastante para acender ou partir
    VISTA = float(_D["vista"])              # m: de onde se enxerga uma fornalha no mapa


def _onde(x: Any) -> Ponto:
    return {"ponte": PONTE, "casebre": CASEBRE[0]}[x["ref"]] if isinstance(x, dict) else _ponto(x)


# (ícone, nome, onde): entram no mapa de quem passou por perto
with acervo.conferindo("andar1/andar"):
    LUGARES = tuple((x["icone"], x["nome"], _onde(x["onde"])) for x in _D["lugares"])


def _de(fid: Any) -> Optional[Fornalha]:
    return next((f for f in FORNALHAS if f.id == fid), None)


def acesas(dela: Iterable[str]) -> list[str]:
    """As que esta pessoa pode usar. A da vila é de todos."""
    dela = set(dela)
    return [f.id for f in FORNALHAS if f.id == A_DA_VILA or f.id in dela]


def ao_alcance(pos: Ponto) -> Optional[Fornalha]:
    perto = min(FORNALHAS, key=lambda f: math.dist(f.pos, pos))
    return perto if math.dist(perto.pos, pos) <= ALCANCE else None


def veio_ao_alcance(pos: Ponto) -> Optional[Veio]:
    perto = min(VEIOS, key=lambda v: math.dist(v.pos, pos))
    return perto if math.dist(perto.pos, pos) <= ALCANCE else None


def na_soleira(pos: Ponto) -> bool:
    return math.dist(SOLEIRA, pos) <= ALCANCE


def chegada(f: Fornalha) -> Ponto:
    """Quem viaja aparece diante da boca do fogo, do lado sul."""
    return (f.pos[0], f.pos[1] - 2.8)


def distancia(p: Ponto, linha: tuple[Ponto, ...]) -> float:
    """De um ponto até uma estrada ou o rio."""
    menor = math.inf
    for (ax, az), (bx, bz) in zip(linha, linha[1:]):
        dx, dz = bx - ax, bz - az
        k = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - az) * dz) / (dx * dx + dz * dz)))
        menor = min(menor, math.hypot(p[0] - ax - k * dx, p[1] - az - k * dz))
    return menor
