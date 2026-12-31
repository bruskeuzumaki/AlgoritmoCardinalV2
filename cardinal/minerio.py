"""O ferro como coisa que se carrega: veios no chão e o custo de cada peça em lote.

Regras (docs/modulos/profissao.md, regras 26 a 29):
- O ferro bruto cai de alguns bichos e sai dos veios. Os veios são do mundo, não de quem passa: o que uma pessoa tira, a outra não encontra.
  Cada um tem uma reserva que volta com os dias do mundo, e uma mão só tira de um veio a cada poucos segundos.
- Cada peça de um lote de forja gasta ferro da mochila (o mais simples primeiro, e o melhor fica). A forja ao vivo não gasta nada.

Este módulo é puro: não conhece mochila nem servidor. Quem o chama guarda o estado e mexe nos itens.
"""

from __future__ import annotations

import math
import random
from typing import Any, Optional

from .andar import TODOS_OS_VEIOS as VEIOS, Veio

MATERIAL = "ferro_bruto"
ESPERA_ENTRE_GOLPES = 3.0       # s: uma mão só, ninguém esvazia um veio em um minuto
POR_GOLPE = (1, 2)              # quantos pedaços saem de um golpe, de tanto a tanto (com reserva)
# quanto ferro cada peça de um lote gasta (provisório: sem custo o lote de arma não tinha freio)
CUSTO_DA_PECA = {"ferradura": 2, "faca": 2, "espada_curta": 4, "cajado": 4, "arco": 4, "sino": 4}
# receitas do mesmo jeito de fazer, para a maestria de uma ajudar a outra um pouco
_ARMAS = ("faca", "espada_curta", "cajado", "arco", "sino")       # quem aprendeu com espadas não recomeça do zero ao escolher outro caminho
FAMILIA = {"ferradura": (), **{a: tuple(b for b in _ARMAS if b != a) for a in _ARMAS}}

NIVEIS = ("seco", "quase seco", "pela metade", "cheio")


class ErroDoVeio(ValueError):
    """A mensagem é para o jogador."""


def novo() -> dict[str, dict[str, Any]]:
    """Todos os veios cheios, no dia 0."""
    return {v.id: {"reserva": v.reserva, "dia": 0} for v in VEIOS}


def _veio(vid: Any) -> Veio:
    v = next((x for x in VEIOS if x.id == vid), None)
    if v is None:
        raise ErroDoVeio("veio desconhecido")
    return v


def conferir(estado: Any) -> dict[str, dict[str, Any]]:
    """Um estado de antes, ou torto, vira um estado são. Veio que não estava lá nasce cheio."""
    base = novo()
    if not isinstance(estado, dict):
        return base
    for v in VEIOS:
        e = estado.get(v.id)
        if isinstance(e, dict) and type(e.get("dia")) is int and e["dia"] >= 0 and type(e.get("reserva")) in (int, float) \
                and math.isfinite(e["reserva"]) and 0 <= e["reserva"] <= v.reserva:
            base[v.id] = {"reserva": float(e["reserva"]), "dia": e["dia"]}
    return base


def reserva(estado: dict[str, dict[str, Any]], vid: str, dia: int) -> float:
    """O que há no veio hoje. O relógio do mundo pode voltar atrás (mundo refeito): nesse caso o que há fica como está."""
    v, e = _veio(vid), estado[vid]
    return min(v.reserva, e["reserva"] + v.volta * max(0, int(dia) - e["dia"]))


def nivel(estado: dict[str, dict[str, Any]], vid: str, dia: int) -> str:
    """O que a pessoa vê: uma palavra, nunca o número."""
    f = reserva(estado, vid, dia) / _veio(vid).reserva
    return NIVEIS[0] if f < 0.05 else NIVEIS[1] if f < 0.34 else NIVEIS[2] if f < 0.75 else NIVEIS[3]


def tirar(estado: dict[str, dict[str, Any]], vid: str, dia: int, rng: random.Random, espaco: Optional[int] = None) -> list[str]:
    """Um golpe. Devolve a raridade de cada pedaço (de normal a incomum). Seco, ou sem lugar na mochila, é erro e não gasta nada."""
    v = _veio(vid)
    tem = reserva(estado, vid, dia)
    if tem < 1.0:
        raise ErroDoVeio("o veio está seco: o ferro volta com os dias")
    if espaco is not None and espaco < 1:
        raise ErroDoVeio("a mochila está cheia")
    quanto = min(int(tem), rng.randint(*POR_GOLPE), espaco if espaco is not None else POR_GOLPE[1])
    estado[vid] = {"reserva": round(tem - quanto, 3), "dia": max(int(dia), estado[vid]["dia"])}      # o relógio que volta não conta dia duas vezes
    return ["incomum" if rng.random() < v.rico else "normal" for _ in range(quanto)]


def preco_da_peca(custo_em_moedas: int, nota: float, durabilidade: float = 1.0) -> int:
    """O que a Guilda paga por uma peça de lote: de um quarto (nota 0 e fio gasto) a uma vez o que o ferro custaria vendido solto (nota 100 e peça inteira).
    Nunca mais que o custo do ferro: o lote existe para dar peça a quem encomenda, e vender o ferro pagaria o mesmo sem trabalho.
    Vale também para armaduras, quando existirem: o custo é o do material de cada peça."""
    n = min(1.0, max(0.0, nota / 100.0)) if math.isfinite(nota) else 0.0
    d = min(1.0, max(0.0, durabilidade)) if math.isfinite(durabilidade) else 0.0
    return max(1, round(custo_em_moedas * (0.5 + 0.5 * n) * (0.5 + 0.5 * d)))


def custo(receita: str) -> int:
    return CUSTO_DA_PECA[receita]


# Fundição (provisório): o metal refinado rende mais por pedaço, mas custa o dobro para fazer e moedas de carvão.
METAIS = ("ferro_bruto", "ferro_refinado", "aco")
FUNDICAO = {"ferro_refinado": ("ferro_bruto", 2, 4), "aco": ("ferro_refinado", 2, 8)}      # produto: (do que sai, quantos por um, moedas de carvão)
VEZES_POR_FUNDIDA = 10
PECAS_PARA_FUNDIR = {"ferro_refinado": 3, "aco": 8}       # peças suas, forjadas ao vivo, antes de a fornalha lhe dar o metal: a reputação do ferreiro, por etapas


def custo_no_metal(receita: str, metal: str) -> int:
    """Quantos pedaços do metal escolhido a peça gasta: o bruto, o custo cheio; o refinado e o aço, metade (arredondada para cima)."""
    c = CUSTO_DA_PECA[receita]
    return c if metal == MATERIAL else -(-c // 2)


def quantos(bolsa: list[tuple[str, str]], metal: str) -> int:
    return sum(1 for i in bolsa if i[0] == metal)


def gastar(bolsa: list[tuple[str, str]], metal: str, n: int) -> None:
    """Tira n pedaços do metal da bolsa, os de menor raridade primeiro. Quem chama já conferiu que há."""
    for d in sorted((i for i in bolsa if i[0] == metal), key=lambda i: i[1] != "normal")[:n]:
        bolsa.remove(d)


def fundir(bolsa: list[tuple[str, str]], produto: Any, vezes: Any, moedas: int) -> int:
    """Funde `vezes` vezes. Muda a bolsa e devolve as moedas de carvão gastas; sem o que fundir, ou sem moedas, não muda nada."""
    if not isinstance(produto, str) or produto not in FUNDICAO:
        raise ErroDoVeio("isso não se funde")
    if type(vezes) is not int or not 1 <= vezes <= VEZES_POR_FUNDIDA:
        raise ErroDoVeio(f"funda de 1 a {VEZES_POR_FUNDIDA} vezes por vez")
    de, por, carvao = FUNDICAO[produto]
    if quantos(bolsa, de) < por * vezes:
        raise ErroDoVeio(f"faltam pedaços: cada {produto.replace('_', ' ')} leva {por} de {de.replace('_', ' ')}")
    if moedas < carvao * vezes:
        raise ErroDoVeio(f"o carvão custa {carvao} moedas por fundida")
    gastar(bolsa, de, por * vezes)
    bolsa.extend([(produto, "normal")] * vezes)
    return carvao * vezes


def juntar(bolsa: list[tuple[str, str]], receita: str, pecas: int, indice_da_raridade: Any) -> list[list[tuple[str, str]]]:
    """O que cada peça do lote gasta, tirado de `bolsa` (que é uma cópia: quem chama a devolve se tudo der certo). O mais simples primeiro."""
    gastos: list[list[tuple[str, str]]] = []
    por_peca = custo(receita)
    for _ in range(pecas):
        grupo = []
        for _ in range(por_peca):
            tem = [x for x in bolsa if x[0] == MATERIAL]
            if not tem:
                falta = por_peca * pecas - sum(len(g) for g in gastos) - len(grupo)
                raise ErroDoVeio(f"faltam {falta} de ferro bruto para {pecas} peças")
            d = min(tem, key=lambda x: indice_da_raridade(x[1]))
            bolsa.remove(d)
            grupo.append(d)
        gastos.append(grupo)
    return gastos
