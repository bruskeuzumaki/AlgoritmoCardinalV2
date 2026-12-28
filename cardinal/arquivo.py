"""O arquivo do mundo: o que já aconteceu sai da foto e fica guardado para sempre, à parte.

A foto é tirada com o jogo parado. Se ela levar o histórico inteiro, a espera cresce todo dia (no dia 37055: 92 MB e
segundos de jogo parado). Aqui o histórico é separado em maços. Cada maço aponta para o anterior, e a foto só leva a
ponta: quantos itens já saíram e qual foi o último maço. Quem tem a ponta refaz a lista inteira. Por isso restaurar uma
cópia, e até desfazer a restauração, encontra sempre o histórico daquela cópia: nenhum maço é apagado nem reescrito.

Só entra aqui o registro de que o jogo não lê o começo. Quem precisa da contagem usa `quantos`, nunca `len` da lista.
"""

from __future__ import annotations

import pickle
import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterator

REGISTROS = ("expedicoes", "equipamentos", "cronica", "serie")      # listas do Ciclo que só crescem
MACO = 500                      # itens: com menos que isto não vale um maço, e ficam na memória e na foto
MACO_MAXIMO = 5_000             # um mundo antigo chega com centenas de milhares de uma vez


@dataclass(frozen=True)
class Maco:
    id: str
    anterior: str               # "" no primeiro
    registro: str
    comeca: int                 # quantos itens vieram antes deste maço
    quantos: int
    itens: bytes                # cópia em memória; vira JSON na hora de guardar


def quantos(ciclo: Any, registro: str) -> int:
    """Todos os que já existiram: os arquivados e os que ainda estão na memória."""
    return ciclo.arquivados.get(registro, (0, ""))[0] + len(getattr(ciclo, registro, ()))


def ha_o_que_sair(ciclo: Any) -> bool:
    return any(len(getattr(ciclo, r, ())) >= MACO for r in REGISTROS)


def separar(ciclo: Any, cronica_vista: int) -> list[Maco]:
    """Os maços prontos para sair. Não muda nada no mundo. Chame com ele parado.
    Da crônica só sai o que o serviço já leu (`cronica_vista`)."""
    macos: list[Maco] = []
    for registro in REGISTROS:
        lista = getattr(ciclo, registro, [])
        ate = cronica_vista if registro == "cronica" else len(lista)
        if ate < MACO:
            continue
        antes, ponta = ciclo.arquivados.get(registro, (0, ""))
        for i in range(0, ate, MACO_MAXIMO):
            itens = lista[i:min(i + MACO_MAXIMO, ate)]
            maco = Maco(secrets.token_hex(8), ponta, registro, antes + i, len(itens), pickle.dumps(itens, protocol=pickle.HIGHEST_PROTOCOL))
            macos.append(maco)
            ponta = maco.id
    return macos


def _saem(macos: list[Maco]) -> dict[str, int]:
    n: dict[str, int] = {}
    for m in macos:
        n[m.registro] = n.get(m.registro, 0) + m.quantos
    return n


def pontas(ciclo: Any, macos: list[Maco]) -> dict[str, tuple[int, str]]:
    return {**ciclo.arquivados, **{m.registro: (m.comeca + m.quantos, m.id) for m in macos}}


@contextmanager
def como_ficara(ciclo: Any, macos: list[Maco]) -> Iterator[int]:
    """O mundo como vai ficar depois de guardados os maços, só enquanto se tira a foto. Dá quantos saem da crônica."""
    antes = {r: getattr(ciclo, r) for r in _saem(macos)}
    arquivados = ciclo.arquivados
    try:
        for r, n in _saem(macos).items():
            setattr(ciclo, r, antes[r][n:])
        ciclo.arquivados = pontas(ciclo, macos)
        yield _saem(macos).get("cronica", 0)
    finally:
        ciclo.arquivados = arquivados
        for r, lista in antes.items():
            setattr(ciclo, r, lista)


def soltar(ciclo: Any, macos: list[Maco]) -> int:
    """Tira da memória o que o banco JÁ confirmou. Chame com o mundo parado. Devolve quantos saíram da crônica."""
    ciclo.arquivados = pontas(ciclo, macos)
    for r, n in _saem(macos).items():
        del getattr(ciclo, r)[:n]
    return _saem(macos).get("cronica", 0)
