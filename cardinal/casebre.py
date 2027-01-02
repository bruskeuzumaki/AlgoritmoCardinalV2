"""O casebre e a bolsa: o que cabe com a pessoa, o que fica guardado em casa, e quanto custa ter um teto.

As regras de preço e manutenção são as mesmas dos imóveis do mundo simulado (imoveis.py); aqui elas valem para quem joga.
  - Conforto, nunca poder. Dá um baú, que a Guilda não leva quando compra tudo o que está na bolsa.
  - A manutenção só é cobrada nos dias em que a pessoa esteve no mundo. Quem some por um mês não volta devendo.
  - Atraso fecha o baú para guardar, nunca para tirar, e acaba na primeira moeda. A casa nunca é tomada.
  - Bolsa cheia não some com nada que já estava nela: a presa nova fica no chão, ou toma o lugar da mais comum.
"""

from __future__ import annotations

from typing import Any, Optional

from .constituicao import CONSTITUICAO, Constituicao
from .historia import CASEBRE_NOTAS
from .imoveis import RegistroDeImoveis
from .raridade import indice

EU = "eu"
ABERTOS = 1                    # até que nível quem joga pode ter; os maiores ainda são só do mundo simulado
Item = tuple[str, str]         # (material, raridade)
DE_UMA_VEZ = ("couro_da_loba", "lasca_da_lamina", "pedra_da_conta")      # o que só se ganha uma vez: a Mestra não compra, e a bolsa cheia não o troca por nada


class ErroDaCasa(ValueError):
    """Não dá, e a mensagem é para o jogador."""


def nova() -> dict[str, Any]:
    return {"nivel": 0, "acumulo": 0.0, "atrasada": False, "bau": []}


def _livro(casa: dict[str, Any], c: Constituicao) -> RegistroDeImoveis:
    return RegistroDeImoveis(c, {EU: casa["nivel"]} if casa["nivel"] else {}, {EU} if casa["atrasada"] else set(), {EU: casa["acumulo"]})


def _anotar(casa: dict[str, Any], r: RegistroDeImoveis) -> None:
    casa["nivel"], casa["atrasada"], casa["acumulo"] = r.nivel.get(EU, 0), EU in r.atrasados, round(r.acumulo.get(EU, 0.0), 4)


def preco(casa: dict[str, Any], c: Constituicao = CONSTITUICAO) -> int:
    """Quanto custa o próximo teto; 0 se não há outro à venda."""
    return c.imoveis[casa["nivel"]][1] if casa["nivel"] < ABERTOS else 0


def comprar(casa: dict[str, Any], moedas: int, c: Constituicao = CONSTITUICAO) -> int:
    if not preco(casa, c):
        raise ErroDaCasa("ele já é seu")
    r = _livro(casa, c)
    pago = r.comprar(EU, moedas)
    if not pago:
        raise ErroDaCasa(f"faltam {preco(casa, c) - moedas} moedas")
    _anotar(casa, r)
    return pago


def passar_o_dia(casa: dict[str, Any], moedas: int, c: Constituicao = CONSTITUICAO) -> int:
    """Um dia do mundo com a pessoa nele. Devolve o que sai da bolsa dela."""
    r = _livro(casa, c)
    pago = r.manutencao_do_dia(EU, moedas)
    _anotar(casa, r)
    return pago


def acertar(casa: dict[str, Any], moedas: int) -> int:
    """Quem chega devendo e tem com o que pagar paga na entrada, sem precisar esperar o dia virar."""
    if not casa["atrasada"] or moedas < 1:
        return 0
    casa["atrasada"], casa["acumulo"] = False, 0.0
    return 1


def cabe_no_bau(casa: dict[str, Any], c: Constituicao = CONSTITUICAO) -> int:
    return c.imoveis[casa["nivel"] - 1][3] if casa["nivel"] else 0


def _mudar(de: list, para: list, item: Item, quantos: int, cabe: int) -> int:
    foram = min(quantos, sum(1 for x in de if tuple(x) == item), max(0, cabe - len(para)))
    for _ in range(foram):
        de.remove(next(x for x in de if tuple(x) == item))
        para.append(item)
    return foram


def guardar(casa: dict[str, Any], bolsa: list[Item], item: Item, quantos: int, c: Constituicao = CONSTITUICAO) -> int:
    if not casa["nivel"]:
        raise ErroDaCasa("o casebre ainda não é seu")
    if casa["atrasada"]:
        raise ErroDaCasa("o baú só volta a receber quando a manutenção estiver em dia; tirar, pode")
    if item not in bolsa:
        raise ErroDaCasa("isso não está na sua bolsa")
    foram = _mudar(bolsa, casa["bau"], item, quantos, cabe_no_bau(casa, c))
    if not foram:
        raise ErroDaCasa("o baú está cheio")
    return foram


def tirar(casa: dict[str, Any], bolsa: list[Item], item: Item, quantos: int, c: Constituicao = CONSTITUICAO) -> int:
    if item not in [tuple(x) for x in casa["bau"]]:
        raise ErroDaCasa("isso não está no baú")
    foram = _mudar(casa["bau"], bolsa, item, quantos, c.bolsa_max)
    if not foram:
        raise ErroDaCasa("a bolsa está cheia")
    return foram


def recolher(bolsa: list[Item], achados: list[Item], c: Constituicao = CONSTITUICAO, trocados: Optional[list[tuple[Item, Item]]] = None) -> tuple[list[Item], int]:
    """Põe na bolsa o que a caça deixou. Devolve (o que entrou, quantas coisas ficaram no chão). Em `trocados`, se vier, ficam os pares (saiu, entrou)."""
    entrou, ficou = [], 0
    for item in sorted(achados, key=lambda i: -indice(i[1])):
        if len(bolsa) >= c.bolsa_max:
            ficou += 1
            pior = min((i for i in bolsa if i[0] not in DE_UMA_VEZ), key=lambda i: indice(i[1]), default=None)
            if pior is None or indice(pior[1]) >= indice(item[1]):
                continue
            bolsa.remove(pior)
            if trocados is not None:
                trocados.append((pior, item))
        bolsa.append(item)
        entrou.append(item)
    return entrou, ficou


def nota(dia: int, pid: str) -> str:
    """O que se encontra ao chegar em casa: uma coisa por dia do mundo, e não a mesma para todos."""
    return CASEBRE_NOTAS[(dia * 7 + sum(map(ord, pid))) % len(CASEBRE_NOTAS)]
