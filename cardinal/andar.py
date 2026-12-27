"""O desenho do primeiro Andar: estradas, rio, fornalhas, lugares e campos de caça, em metros do servidor (x leste, z norte).

O vale da vila é a cabeceira norte. A estrada desce para o sul por quase um quilômetro até o Pouso das Três Fumaças. Quem desenha a
paisagem (cliente-unreal/Fonte/gerar_terras.py) e quem cuida das regras leem daqui; nada disso se repete em outro lugar.

As FORNALHAS são a viagem rápida, e ela se conquista andando: quem acende uma volta a ela, de qualquer outra acesa.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from . import acervo, terreno

Ponto = tuple[float, float]


def _ponto(p: Any) -> Ponto:
    x, z = float(p[0]), float(p[1])
    if not (math.isfinite(x) and math.isfinite(z)):
        raise ValueError(f"ponto que não é número de verdade: {p!r}")
    return (x, z)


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


def _fornalhas(xs: Any) -> tuple[Fornalha, ...]:
    return tuple(Fornalha(f["id"], f["nome"], _ponto(f["pos"]), f["texto"]) for f in xs)


def _veios(xs: Any) -> tuple[Veio, ...]:
    feitos = tuple(Veio(v["id"], v["nome"], _ponto(v["pos"]), v["texto"], float(v["reserva"]), float(v["volta"]), float(v["rico"])) for v in xs)
    for v in feitos:
        if not (0 < v.reserva < math.inf and 0 <= v.volta < math.inf and 0 <= v.rico <= 1):
            raise ValueError(f"veio {v.id!r}: reserva acima de 0, volta a partir de 0 e rico entre 0 e 1")
    return feitos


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
    # Estas quatro constantes (e RIO, PONTE, LUGARES...) são as do VALE, o ladrilho (0, 0): quem desenha o vale as lê. O que os outros ladrilhos têm está em PARTES.
    FORNALHAS = _fornalhas(_D["fornalhas"])
    A_DA_VILA = "vila"
    VEIOS = _veios(_D["veios"])

    ALCANCE = float(_D["alcance"])          # m: perto o bastante para acender ou partir
    VISTA = float(_D["vista"])              # m: de onde se enxerga uma fornalha no mapa


def _onde(x: Any) -> Ponto:
    return {"ponte": PONTE, "casebre": CASEBRE[0]}[x["ref"]] if isinstance(x, dict) else _ponto(x)


# (ícone, nome, onde): entram no mapa de quem passou por perto
with acervo.conferindo("andar1/andar"):
    LUGARES = tuple((x["icone"], x["nome"], _onde(x["onde"])) for x in _D["lugares"])


# --- o que cada ladrilho tem ------------------------------------------------------------------------------------
# O Andar é uma grade de ladrilhos de LADO metros (índices com sinal a partir do vale, que é o (0, 0); as posições são sempre as globais). O vale
# mora em andar.json. Cada outro ladrilho que existe (ladrilhos.json) pode ter o seu arquivo `andar1/<id da zona, com ':' e ',' trocados por '_'>.json`
# (ex.: campo_aberto_-1_0.json), todos os campos opcionais: `fornalhas` e `veios` (as mesmas fichas do vale) e `caminhos` (nome -> linha).
# Os lugares do mapa dos outros ladrilhos já são por zona, em regioes.json. Sem o arquivo, o ladrilho não tem fornalha, veio nem caminho.
Ladrilho = tuple[int, int]
ORIGEM: Ladrilho = (0, 0)


def ladrilho_de(pos: Ponto) -> Ladrilho:
    """O ladrilho em que cai um ponto do Andar."""
    return math.floor((pos[0] - CANTO[0]) / LADO), math.floor((pos[1] - CANTO[1]) / LADO)


@dataclass(frozen=True)
class Parte:
    """O que um ladrilho tem de fornalhas, veios e estradas."""
    fornalhas: tuple[Fornalha, ...] = ()
    veios: tuple[Veio, ...] = ()
    caminhos: tuple[tuple[Ponto, ...], ...] = ()


_CAMPOS_DO_LADRILHO = {"fornalhas", "veios", "caminhos"}


def _ladrilhos_do_mundo() -> list[tuple[str, Ladrilho]]:
    """(id da zona, ladrilho) de cada ladrilho que existe, menos o vale. Aqui só se lê o que se precisa; `ladrilhos.py` confere o resto e reclama do arquivo torto."""
    d = acervo.ler("andar1/ladrilhos")
    fichas = d.get("ladrilhos") if isinstance(d, dict) else None
    feitos: list[tuple[str, Ladrilho]] = []
    for x in fichas if isinstance(fichas, list) else ():
        if not isinstance(x, dict) or not isinstance(x.get("id"), str):
            continue
        t = x.get("t")
        if isinstance(t, list) and len(t) == 2 and all(type(n) is int for n in t) and tuple(t) != ORIGEM:
            feitos.append((x["id"], (t[0], t[1])))
    return feitos


def _parte_do_ladrilho(zona: str, t: Ladrilho) -> Optional[Parte]:
    nome = f"andar1/{terreno.arquivo_da_zona(zona)}"
    if not (acervo.MUNDOS / acervo.MUNDO / f"{nome}.json").exists():
        return None
    d = acervo.ler(nome)
    if not isinstance(d, dict) or d.keys() - _CAMPOS_DO_LADRILHO or not isinstance(d.get("caminhos", {}), dict):
        raise acervo.ErroNoAcervo(f"{nome}.json: só pode ter {', '.join(sorted(_CAMPOS_DO_LADRILHO))} (e `caminhos` é um nome para cada linha de pontos)")
    with acervo.conferindo(nome):
        parte = Parte(_fornalhas(d.get("fornalhas", ())), _veios(d.get("veios", ())), tuple(_linha(c) for c in d.get("caminhos", {}).values()))
    for oque, itens in (("a fornalha", parte.fornalhas), ("o veio", parte.veios)):
        for x in itens:
            if ladrilho_de(x.pos) != t:
                raise acervo.ErroNoAcervo(f"{nome}.json: {oque} {x.id!r} está em {x.pos}, fora do ladrilho {t} (as posições são as globais do Andar)")
    return parte


PARTES: dict[Ladrilho, Parte] = {ORIGEM: Parte(FORNALHAS, VEIOS, CAMINHOS)}
_DOS_LADRILHOS = _ladrilhos_do_mundo()
for _zona, _t in _DOS_LADRILHOS:
    if (_p := _parte_do_ladrilho(_zona, _t)) is not None:
        PARTES[_t] = _p
# arquivo de ladrilho que nenhuma ficha de ladrilhos.json pede (nome errado, ladrilho esquecido) não passa em silêncio
if _sobras := sorted(a.stem for a in (acervo.MUNDOS / acervo.MUNDO / "andar1").glob("*.json")
                     if a.stem not in {"andar", "ladrilhos", "regioes", *(terreno.arquivo_da_zona(z) for z, _ in _DOS_LADRILHOS)}):
    raise acervo.ErroNoAcervo(f"andar1: arquivo sem ladrilho em ladrilhos.json: {', '.join(_sobras)} (o de um ladrilho se chama como a zona dele, com ':' e ',' trocados por '_')")

# Tudo do Andar inteiro, para quem procura por posição ou por id (o ferro do mundo, a viagem, o rótulo do lugar). Id nenhum se repete entre ladrilhos.
TODAS_AS_FORNALHAS = tuple(f for p in PARTES.values() for f in p.fornalhas)
TODOS_OS_VEIOS = tuple(v for p in PARTES.values() for v in p.veios)
TODOS_OS_CAMINHOS = tuple(c for p in PARTES.values() for c in p.caminhos)
for _oque, _itens in (("fornalha", TODAS_AS_FORNALHAS), ("veio", TODOS_OS_VEIOS)):
    if _repetidos := sorted({x.id for x in _itens if sum(y.id == x.id for y in _itens) > 1}):
        raise acervo.ErroNoAcervo(f"andar1: {_oque} com o mesmo id em dois lugares: {', '.join(_repetidos)}")


def fornalhas_de(t: Ladrilho) -> tuple[Fornalha, ...]:
    return PARTES.get(t, Parte()).fornalhas


def veios_de(t: Ladrilho) -> tuple[Veio, ...]:
    return PARTES.get(t, Parte()).veios


def _de(fid: Any) -> Optional[Fornalha]:
    return next((f for f in TODAS_AS_FORNALHAS if f.id == fid), None)


def acesas(dela: Iterable[str]) -> list[str]:
    """As que esta pessoa pode usar. A da vila é de todos."""
    dela = set(dela)
    return [f.id for f in TODAS_AS_FORNALHAS if f.id == A_DA_VILA or f.id in dela]


def ao_alcance(pos: Ponto) -> Optional[Fornalha]:
    perto = min(TODAS_AS_FORNALHAS, key=lambda f: math.dist(f.pos, pos))
    return perto if math.dist(perto.pos, pos) <= ALCANCE else None


def veio_ao_alcance(pos: Ponto) -> Optional[Veio]:
    perto = min(TODOS_OS_VEIOS, key=lambda v: math.dist(v.pos, pos))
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
