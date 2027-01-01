"""O arquivo do mundo: o que já aconteceu sai da foto e fica guardado para sempre, à parte.

A foto é tirada com o jogo parado. Se ela levar o histórico inteiro, a espera cresce todo dia (no dia 37055: 92 MB e
segundos de jogo parado). Aqui o histórico é separado em maços. Cada maço aponta para o anterior, e a foto só leva a
ponta: quantos itens já saíram e qual foi o último maço. Quem tem a ponta refaz a lista inteira. Por isso restaurar uma
cópia, e até desfazer a restauração, encontra sempre o histórico daquela cópia: nenhum maço é apagado nem reescrito.

Só entra aqui o item que o jogo não lê mais: o começo de uma lista que só cresce, ou o que já se encerrou. Quem precisa da
contagem usa `quantos`, nunca `len` da lista.
"""

from __future__ import annotations

import pickle
import secrets
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Callable, Iterator

from .guilda import VIVOS

MACO = 500                      # itens: com menos que isto não vale um maço, e ficam na memória e na foto
MACO_MAXIMO = 5_000             # um mundo antigo chega com muito mais de uma vez
FOLGA = 60                      # dias que um pedido encerrado ainda fica na memória, além da janela das consequências


@dataclass(frozen=True)
class Registro:
    """Um lugar do mundo que só cresce: onde mora, o que dele já pode sair, e como fica sem o que saiu."""
    dono: Callable[[Any], Any]                                    # o objeto que guarda o registro
    campo: str
    prontos: Callable[[Any, int], list[tuple[Any, Any]]]          # (ciclo, cronica_vista) -> [(chave, item)], na ordem em que vão para o arquivo
    sem: Callable[[Any, set[Any]], Any]                           # (o registro, as chaves que saem) -> um novo, sem elas


def _do_comeco(ate: Callable[[Any, int], list[Any]]) -> Callable[[Any, int], list[tuple[Any, Any]]]:
    return lambda ciclo, vista: list(enumerate(ate(ciclo, vista)))


def _sem_o_comeco(lista: list[Any], saem: set[int]) -> list[Any]:
    return lista[len(saem):]


def _sem_os_ids(lista: list[Any], saem: set[int]) -> list[Any]:
    return [x for x in lista if x.id not in saem]


def _pedidos_velhos(ciclo: Any, _: int = 0) -> list[tuple[int, Any]]:
    """Encerrados há tempo bastante para nenhuma consequência olhar mais para eles."""
    leitor = ciclo.catalogo
    janela = max([0, *(leitor.atual(k)["gatilho"]["janela_dias"] for k in leitor.chaves("consequencia:"))])
    return [(p.id, p) for p in ciclo.guilda.pedidos if p.estado not in VIVOS
            and (p.expira_em if p.encerrado_em is None else p.encerrado_em) < ciclo.dia - janela - FOLGA]


def _vistos_velhos(ciclo: Any, _: int) -> list[tuple[int, Any]]:
    """Quem viu cada pedido: só serve enquanto ele está no quadro."""
    ficam = {p.id for p in ciclo.guilda.pedidos}
    return [(k, (k, tuple(sorted(quem)))) for k, quem in ciclo.guilda._vistos.items() if k not in ficam]


def _necessidades_velhas(ciclo: Any, _: int) -> list[tuple[int, Any]]:
    """Atendidas, e que nenhum pedido ainda na memória cita."""
    citadas = {p.necessidade_id for p in ciclo.guilda.pedidos}
    return [(n.id, n) for n in ciclo.mundo.necessidades if n.estado == "atendida" and n.id not in citadas]


def _vistos_sem(vistos: dict[int, set[str]], saem: set[int]) -> dict[int, set[str]]:
    return defaultdict(set, {k: v for k, v in vistos.items() if k not in saem})


def _da_ferraria(campo: str) -> Registro:
    return Registro(lambda c: c, campo, _do_comeco(lambda c, _: getattr(c, campo, [])), _sem_o_comeco)


REGISTROS: dict[str, Registro] = {
    "expedicoes": _da_ferraria("expedicoes"),
    "equipamentos": _da_ferraria("equipamentos"),
    # da crônica só sai o que o serviço já leu
    "cronica": Registro(lambda c: c, "cronica", _do_comeco(lambda c, vista: c.cronica[:vista]), _sem_o_comeco),
    "serie": _da_ferraria("serie"),
    "telemetria": Registro(lambda c: c.telemetria, "_eventos", _do_comeco(lambda c, _: c.telemetria.ja_somados()), _sem_o_comeco),
    "pedidos": Registro(lambda c: c.guilda, "pedidos", _pedidos_velhos, _sem_os_ids),
    "vistos": Registro(lambda c: c.guilda, "_vistos", _vistos_velhos, _vistos_sem),
    "necessidades": Registro(lambda c: c.mundo, "necessidades", _necessidades_velhas, _sem_os_ids),
    "ofertas": Registro(lambda c: getattr(c, "mercado", None), "ofertas",
                        lambda c, _: [(k, o) for k, o in c.mercado.ofertas.items() if o.estado != "aberta"] if hasattr(c, "mercado") else [],
                        lambda ofertas, saem: {k: o for k, o in ofertas.items() if k not in saem}),
}


@dataclass(frozen=True)
class Maco:
    id: str
    anterior: str               # "" no primeiro
    registro: str
    comeca: int                 # quantos itens vieram antes deste maço
    quantos: int
    itens: bytes                # cópia em memória; vira JSON na hora de guardar
    chaves: tuple[Any, ...] = ()   # quais são, no registro de onde saem


def na_memoria(ciclo: Any, registro: str) -> Any:
    r = REGISTROS[registro]
    return getattr(r.dono(ciclo), r.campo, ())


def quantos(ciclo: Any, registro: str) -> int:
    """Todos os que já existiram: os arquivados e os que ainda estão na memória."""
    return ciclo.arquivados.get(registro, (0, ""))[0] + len(na_memoria(ciclo, registro))


def ha_estreia(ciclo: Any, cronica_vista: int) -> bool:
    """Algum registro nunca foi arquivado e chega com muita coisa? É um mundo de antes dele."""
    return any(nome not in ciclo.arquivados and len(na_memoria(ciclo, nome)) > MACO_MAXIMO and len(r.prontos(ciclo, cronica_vista)) > MACO_MAXIMO
               for nome, r in REGISTROS.items())


def separar(ciclo: Any, cronica_vista: int) -> list[Maco]:
    """Os maços prontos para sair. Não tira nada do mundo (só põe em dia as somas da telemetria). Chame com ele parado."""
    macos: list[Maco] = []
    for nome, r in REGISTROS.items():
        if len(na_memoria(ciclo, nome)) < MACO:
            continue
        prontos = r.prontos(ciclo, cronica_vista)
        if len(prontos) < MACO:
            continue
        antes, ponta = ciclo.arquivados.get(nome, (0, ""))
        for i in range(0, len(prontos), MACO_MAXIMO):
            pedaco = prontos[i:i + MACO_MAXIMO]
            maco = Maco(secrets.token_hex(8), ponta, nome, antes + i, len(pedaco),
                        pickle.dumps([x for _, x in pedaco], protocol=pickle.HIGHEST_PROTOCOL), tuple(k for k, _ in pedaco))
            macos.append(maco)
            ponta = maco.id
    return macos


def _saem(macos: list[Maco]) -> dict[str, set[Any]]:
    saem: dict[str, set[Any]] = {}
    for m in macos:
        saem.setdefault(m.registro, set()).update(m.chaves)
    return saem


def pontas(ciclo: Any, macos: list[Maco]) -> dict[str, tuple[int, str]]:
    return {**ciclo.arquivados, **{m.registro: (m.comeca + m.quantos, m.id) for m in macos}}


def _trocar(ciclo: Any, macos: list[Maco]) -> dict[str, Any]:
    """Põe em cada registro uma versão sem o que sai. Devolve o que estava lá."""
    antes = {}
    for nome, chaves in _saem(macos).items():
        r = REGISTROS[nome]
        antes[nome] = na_memoria(ciclo, nome)
        setattr(r.dono(ciclo), r.campo, r.sem(antes[nome], chaves))
    return antes


@contextmanager
def como_ficara(ciclo: Any, macos: list[Maco]) -> Iterator[int]:
    """O mundo como vai ficar depois de guardados os maços, só enquanto se tira a foto. Dá quantos saem da crônica."""
    arquivados = ciclo.arquivados
    antes = _trocar(ciclo, macos)
    try:
        ciclo.arquivados = pontas(ciclo, macos)
        yield len(_saem(macos).get("cronica", ()))
    finally:
        ciclo.arquivados = arquivados
        for nome, registro in antes.items():
            setattr(REGISTROS[nome].dono(ciclo), REGISTROS[nome].campo, registro)


def soltar(ciclo: Any, macos: list[Maco]) -> int:
    """Tira da memória o que o banco JÁ confirmou. Chame com o mundo parado. Devolve quantos saíram da crônica."""
    ciclo.arquivados = pontas(ciclo, macos)
    _trocar(ciclo, macos)
    return len(_saem(macos).get("cronica", ()))
