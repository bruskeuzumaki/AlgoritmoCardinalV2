"""O Guardião do primeiro Andar, do lado do mundo: a preparação de todos, a conta da vida dele e o que fica depois.

Ele dorme embaixo do bloco da Pedreira Calada. Para o bloco subir, o Andar inteiro trabalha: peças forjadas viram ELOS, a caravana
acompanhada traz o FERRO, e o que as pessoas contam a Ória vira SABER. As metas seguem quantas pessoas apareceram na semana.
Acordado, a vida dele é uma só, não volta, e cada grupo tira um pouco (a luta é silencio.py). Ele cai uma vez, para sempre.

No mundo oficial a preparação vale, mas o bloco só sobe quando houver o Andar de baixo (ANDAR_DE_BAIXO): a descida não pode dar em nada.
O mundo guarda quem ajudou pelo id público, e só mostra o nome de quem pediu para ser gravado.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from . import andar
from .historia import PEDREIRA_ABERTA, PEDREIRA_DEPOIS, PEDREIRA_PARADA, PEDREIRA_PRONTA

PEDREIRA: andar.Ponto = (322.0, -562.0)         # onde o bloco está pendurado; embaixo dele, a descida
DIANTE: andar.Ponto = (318.5, -560.0)           # onde se reaparece ao subir
ANDAR_DE_BAIXO = False                          # existe o segundo Andar?
NOTA_DO_ELO = 50
MAOS_NA_CORRENTE = 12                           # ninguém faz a corrente sozinho: são precisas pelo menos tantas pessoas
ASSALTO_MIN, ASSALTO_MAX = 10, 40               # a luta se mede por quem desce, entre estes dois (decisão do autor, 17/12/2026)
VIDA_POR_LUGAR = 350.0                          # o que cada lugar de um bom assalto tira numa tentativa (medido em estudos/guardiao.py)
TENTATIVAS, TENTATIVAS_POR_PESSOA = 60, 0.3     # de um assalto do tamanho que este mundo consegue juntar: o mínimo, e o que cada pessoa da semana soma
TRABALHOS = ("elos", "ferro", "saber")
PARADA, PRONTA, ACORDADO, VENCIDO = "parada", "pronta", "acordado", "vencido"
NOMES_NA_PEDRA = 60
PREMIO = ("lasca_do_silencio", "epica")
MOEDAS_DE_QUEM_AJUDOU = 60


class ErroDaPedreira(ValueError):
    """A mensagem é para o jogador."""


def novo() -> dict[str, Any]:
    return {"estado": PARADA, "elos": 0, "ferro": 0, "feitos": [], "pessoas": 1, "ensaio": 0, "vida": 0.0, "vida_total": 0.0, "fase": 1, "fim": "", "dia": -1,
            "ajudaram": {}, "nomes": {}, "deram": {}}


def completar(g: dict[str, Any]) -> dict[str, Any]:
    """Um mundo salvo antes de um campo existir. Muda o próprio dicionário: a conta da vida é partilhada com os salões."""
    for k, v in novo().items():
        g.setdefault(k, v)
    return g


def ao_alcance(pos: andar.Ponto) -> bool:
    return math.dist(pos, PEDREIRA) <= 6.5


def gente(pessoas: int, ensaio: int = 0) -> int:
    """Quantos este mundo consegue pôr juntos no salão. Mundo pequeno não fica congelado à espera de quarenta que não existem."""
    return ensaio or min(ASSALTO_MAX, max(ASSALTO_MIN, pessoas))


def metas(pessoas: int, ensaio: int = 0) -> dict[str, int]:
    """Nunca menos do que o menor assalto daria: um Andar se abre com o trabalho de um mundo, não de uma mesa."""
    n = ensaio or max(pessoas, ASSALTO_MIN)
    return {"elos": min(2000, 3 * n), "ferro": min(30, max(2, math.ceil(n / 3))), "saber": min(7, 4 + n // 5)}


def vida_total(pessoas: int, ensaio: int = 0) -> float:
    """Umas sessenta boas tentativas do maior assalto que este mundo junta; com mais de duzentas pessoas na semana, cresce com elas.
    `ensaio` é só do mundo de teste: a mesma luta, na medida de quem está ali. Com menos de dez, cabe numa noite."""
    n = gente(pessoas, ensaio)
    return VIDA_POR_LUGAR * n * (8 if n < ASSALTO_MIN else max(TENTATIVAS, TENTATIVAS_POR_PESSOA * pessoas))


def reescalar(g: dict[str, Any]) -> None:
    """A população mudou: a vida inteira dele muda de medida, e a PARTE que resta fica igual. O que o mundo tirou não volta."""
    if g["estado"] != ACORDADO or g["ensaio"] or not g["vida_total"]:
        return
    total = vida_total(g["pessoas"])
    g["vida"], g["vida_total"] = g["vida"] / g["vida_total"] * total, total


def elos_por_pessoa(g: dict[str, Any]) -> int:
    """Se um só pudesse dar tudo, o feito seria dele, e não do mundo."""
    return max(3, math.ceil(metas(g["pessoas"], g["ensaio"])["elos"] / MAOS_NA_CORRENTE))


def feito(g: dict[str, Any], trabalho: str, saberes: dict[str, int]) -> int:
    return len(saberes) if trabalho == "saber" else g[trabalho]


def conferir(g: dict[str, Any], saberes: dict[str, int], dia: int, oficial: bool) -> bool:
    """Fecha os trabalhos que chegaram à meta (e não reabrem). Verdadeiro no instante em que o bloco sobe."""
    if g["estado"] in (ACORDADO, VENCIDO):
        return False
    m = metas(g["pessoas"], g["ensaio"])
    for x in TRABALHOS:
        if x not in g["feitos"] and feito(g, x, saberes) >= m[x]:
            g["feitos"].append(x)
    if len(g["feitos"]) < len(TRABALHOS):
        return False
    if oficial and not ANDAR_DE_BAIXO:
        g["estado"] = PRONTA
        return False
    acordar(g, dia)
    return True


def acordar(g: dict[str, Any], dia: int, fase: int = 1) -> None:
    total = vida_total(g["pessoas"], g["ensaio"])
    g.update(estado=ACORDADO, vida_total=total, vida=total * {1: 1.0, 2: 0.66, 3: 0.33}[fase], fase=fase, fim="", dia=dia)


def ajudar(g: dict[str, Any], pid: str, quanto: float = 1.0) -> None:
    g["ajudaram"][pid] = round(g["ajudaram"].get(pid, 0.0) + quanto, 1)


def por_elo(g: dict[str, Any], pid: str, obra: Optional[dict[str, Any]], empunhada: int) -> None:
    """Uma peça forjada vira elo. Ela sai das mãos de quem deu, para sempre."""
    if g["estado"] != PARADA or "elos" in g["feitos"]:
        raise ErroDaPedreira("a corrente já está inteira")
    if obra is None or obra.get("entregue"):
        raise ErroDaPedreira("essa peça não está com você")
    if obra["trincou"] or obra["nota"] < NOTA_DO_ELO:
        raise ErroDaPedreira(f"para virar elo, a peça precisa ser inteira e ter nota {NOTA_DO_ELO} ou mais")
    if obra["id"] == empunhada:
        raise ErroDaPedreira("guarde a lâmina antes: ela está na sua mão")
    if g["deram"].get(pid, 0) >= elos_por_pessoa(g):
        raise ErroDaPedreira("a corrente já tem muito de você. Agora ela precisa de outras mãos")
    obra["entregue"] = True
    g["elos"] += 1
    g["deram"][pid] = g["deram"].get(pid, 0) + 1
    ajudar(g, pid, 1.0)


def servem_de_elo(as_obras: list[dict[str, Any]], empunhada: int) -> list[dict[str, Any]]:
    """As que podem virar elo, da mais simples à melhor, para ninguém dar a lâmina boa sem querer."""
    boas = [o for o in as_obras if not o.get("entregue") and not o["trincou"] and o["nota"] >= NOTA_DO_ELO and o["id"] != empunhada and o["autor"] != "cavaleiro"]
    return sorted(boas, key=lambda o: (bool(o["nome"]), o["nota"]))[:5]


def vencer(g: dict[str, Any], em_paz: bool, dia: int) -> None:
    g.update(estado=VENCIDO, vida=0.0 if not em_paz else g["vida"], fim="paz" if em_paz else "luta", dia=dia)


def texto(g: dict[str, Any]) -> str:
    return {PARADA: PEDREIRA_PARADA, PRONTA: PEDREIRA_PRONTA, ACORDADO: PEDREIRA_ABERTA, VENCIDO: PEDREIRA_DEPOIS}[g["estado"]]


def para_ver(g: dict[str, Any], saberes: dict[str, int]) -> dict[str, Any]:
    m = metas(g["pessoas"], g["ensaio"])
    return {"estado": g["estado"], "texto": texto(g), "fim": g["fim"], "fase": g["fase"] if g["estado"] == ACORDADO else 0,
            "vida": round(g["vida"] / g["vida_total"], 4) if g["estado"] == ACORDADO and g["vida_total"] else 0.0,
            "trabalhos": [{"id": x, "feito": m[x] if x in g["feitos"] else min(m[x], feito(g, x, saberes)), "meta": m[x], "pronto": x in g["feitos"]} for x in TRABALHOS],
            "nomes": [n for n in g["nomes"].values()][:NOMES_NA_PEDRA], "quantos": len(g["ajudaram"])}
