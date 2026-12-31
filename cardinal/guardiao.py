"""O Guardião do primeiro Andar, do lado do mundo: a preparação de todos, até onde já chegaram e o que fica depois.

Ele dorme embaixo do bloco da Pedreira Calada. Para o bloco subir, o Andar inteiro trabalha: peças forjadas viram ELOS, a caravana
acompanhada traz o FERRO, e o que as pessoas contam a Ória vira SABER. As metas seguem quantas pessoas apareceram na semana.
Acordado, cada assalto o enfrenta inteiro: se todos caem, as feridas se fecham (a luta é silencio.py). O mundo só lembra até onde se
chegou. Ele cai uma vez, para sempre, e o prêmio é de quem estava lá. Quem abriu o caminho tem moedas, e o nome na pedra.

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
TRABALHOS = ("elos", "ferro", "saber")
PARADA, PRONTA, ACORDADO, VENCIDO = "parada", "pronta", "acordado", "vencido"
NOMES_NA_PEDRA = 60
PREMIO = ("lasca_do_silencio", "epica")
MOEDAS_DE_QUEM_AJUDOU = 60


class ErroDaPedreira(ValueError):
    """A mensagem é para o jogador."""


def novo() -> dict[str, Any]:
    return {"estado": PARADA, "elos": 0, "ferro": 0, "feitos": [], "pessoas": 1, "ensaio": 0, "comeco": 1, "resta": 1.0, "tentativas": 0, "fase": 1, "fim": "", "dia": -1,
            "ajudaram": {}, "venceram": [], "nomes": {}, "deram": {}}


def completar(g: dict[str, Any]) -> dict[str, Any]:
    """Um mundo salvo antes de um campo existir. Muda o próprio dicionário: os salões o partilham."""
    for k, v in novo().items():
        g.setdefault(k, v)
    return g


def ao_alcance(pos: andar.Ponto) -> bool:
    return math.dist(pos, PEDREIRA) <= 6.5


def metas(pessoas: int, ensaio: int = 0) -> dict[str, int]:
    """Nunca menos do que o menor assalto daria: um Andar se abre com o trabalho de um mundo, não de uma mesa."""
    n = ensaio or max(pessoas, ASSALTO_MIN)
    return {"elos": min(2000, 3 * n), "ferro": min(30, max(2, math.ceil(n / 3))), "saber": min(7, 4 + n // 5)}


def chegar_a(g: dict[str, Any], resta: float, acabou: bool) -> int:
    """Até onde um assalto chegou. Devolve a fase, se é a primeira vez que este mundo a vê; senão, zero."""
    if g["estado"] != ACORDADO:
        return 0
    if acabou:
        g["tentativas"] += 1
    g["resta"] = min(g["resta"], round(max(0.0, resta), 4))
    fase = 1 if resta > 2 / 3 else 2 if resta > 1 / 3 else 3
    if fase <= g["fase"]:
        return 0
    g["fase"] = fase
    return fase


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
    """`fase` só muda no mundo de teste: cada tentativa já começa nela."""
    g.update(estado=ACORDADO, comeco=fase, fase=fase, resta=1.0, tentativas=0, fim="", dia=dia)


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
    if obra.get("complemento"):
        raise ErroDaPedreira("remova antes o complemento desta arma")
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
    boas = [o for o in as_obras if not o.get("entregue") and not o["trincou"] and o["nota"] >= NOTA_DO_ELO and o["id"] != empunhada and o["autor"] != "cavaleiro" and not o.get("complemento")]
    return sorted(boas, key=lambda o: (bool(o["nome"]), o["nota"]))[:5]


def vencer(g: dict[str, Any], em_paz: bool, dia: int, quem: list[str]) -> None:
    g.update(estado=VENCIDO, resta=g["resta"] if em_paz else 0.0, fim="paz" if em_paz else "luta", dia=dia, venceram=list(quem))


def tem_parte(g: dict[str, Any], pid: str) -> bool:
    return pid in g["ajudaram"] or pid in g["venceram"]


def texto(g: dict[str, Any]) -> str:
    return {PARADA: PEDREIRA_PARADA, PRONTA: PEDREIRA_PRONTA, ACORDADO: PEDREIRA_ABERTA, VENCIDO: PEDREIRA_DEPOIS}[g["estado"]]


def para_ver(g: dict[str, Any], saberes: dict[str, int]) -> dict[str, Any]:
    m = metas(g["pessoas"], g["ensaio"])
    return {"estado": g["estado"], "texto": texto(g), "fim": g["fim"], "fase": g["fase"] if g["estado"] == ACORDADO else 0,
            "resta": g["resta"] if g["estado"] == ACORDADO else 0.0, "tentativas": g["tentativas"],
            "trabalhos": [{"id": x, "feito": m[x] if x in g["feitos"] else min(m[x], feito(g, x, saberes)), "meta": m[x], "pronto": x in g["feitos"]} for x in TRABALHOS],
            "venceram": [n for p, n in g["nomes"].items() if p in g["venceram"]],
            "nomes": [n for p, n in g["nomes"].items() if p not in g["venceram"]][:NOMES_NA_PEDRA], "quantos": len(g["ajudaram"])}
