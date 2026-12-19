"""Ingredientes e receitas da alquimia, lidos do acervo do mundo (mundos/<mundo>/alquimia.json) e conferidos na porta.

Os ingredientes são materiais da caça (o bestiário diz de quem caem). Receita torta não abre o servidor: o erro diz qual.
"""

from __future__ import annotations

from typing import Any

from .. import acervo
from ..acervo import ErroNoAcervo

PRODUTOS = ("oleo",)
NIVEIS = ("iniciante", "intermediario", "avancado")


def _numero(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def conferir(ficha: Any) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    if not isinstance(ficha, dict) or ficha.keys() != {"ingredientes", "receitas"}:
        raise ErroNoAcervo("alquimia: precisa de ingredientes e receitas, e só disso")
    ings = acervo.fichas(ficha["ingredientes"], "ingrediente", {"nome": str, "dureza": (int, float), "papel": str})
    for i in ings:
        if not _numero(i["dureza"]) or i["dureza"] <= 0:
            raise ErroNoAcervo(f"ingrediente {i['id']!r}: a dureza precisa ser maior que zero")
    por_id = {i["id"]: i for i in ings}
    recs = acervo.fichas(ficha["receitas"], "receita", {"titulo": str, "nivel": str, "produto": str, "itens": list, "aquecer": dict,
                                                       "mexer_segundos": (int, float), "repouso_segundos": (int, float), "valor_base": int})
    for r in recs:
        quem = f"receita {r['id']!r}"
        if r["produto"] not in PRODUTOS or r["nivel"] not in NIVEIS:
            raise ErroNoAcervo(f"{quem}: produto ou nível desconhecido")
        if not r["itens"]:
            raise ErroNoAcervo(f"{quem}: sem ingredientes")
        vistos: set[str] = set()
        for it in r["itens"]:
            if not isinstance(it, dict) or it.keys() != {"ingrediente", "quantidade", "textura"}:
                raise ErroNoAcervo(f"{quem}: cada item precisa de ingrediente, quantidade e textura")
            if it["ingrediente"] not in por_id or it["ingrediente"] in vistos:
                raise ErroNoAcervo(f"{quem}: ingrediente {it['ingrediente']!r} desconhecido ou repetido")
            vistos.add(it["ingrediente"])
            if not (_numero(it["quantidade"]) and 0 < it["quantidade"] <= 2.0) or not (_numero(it["textura"]) and 0.0 <= it["textura"] <= 0.95):
                raise ErroNoAcervo(f"{quem}: quantidade de 0 a 2 porções e textura de 0 a 0,95")
        a = r["aquecer"]
        if a.keys() != {"de", "ate", "segundos"} or not all(_numero(a[k]) for k in a) or not 30 <= a["de"] < a["ate"] <= 105 or a["segundos"] <= 0:
            raise ErroNoAcervo(f"{quem}: aquecer precisa de de < ate (entre 30 e 105 graus) e segundos")
        if r["mexer_segundos"] <= 0 or r["repouso_segundos"] <= 0 or r["valor_base"] <= 0:
            raise ErroNoAcervo(f"{quem}: tempos e valor precisam ser positivos")
    return por_id, {r["id"]: r for r in recs}


INGREDIENTES, RECEITAS = conferir(acervo.ler("alquimia"))
