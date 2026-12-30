"""Os chamados: a missão que aparece onde você está, por causa do que está acontecendo ali.

Ninguém precisa voltar a um balcão. Quem chega à Mata do Uivo e encontra lobos vê a janela se abrir; quem encontra a
caravana na estrada, também. Aceita-se com uma tecla, cumpre-se no lugar, e o pagamento vem na hora.
  - O chamado sai do que o mundo tem agora: sem bicho de pé no campo, não há chamado de caça; sem caravana na estrada, não há escolta.
  - A janela nunca se abre no meio de uma luta, nunca vem duas de uma vez, e espera entre uma e outra. Recusada, demora a voltar.
  - Deixar passar não custa nada, e nenhum chamado é o único caminho para coisa nenhuma.
Os textos moram em mundos/<mundo>/chamados.json. O que o cliente recebe é só conteúdo: a mesma janela serve presa na tela ou no ar.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Optional

from . import acervo, andar, mapa
from .bestiario import BESTIARIO, PLURAL

ZONA = "campo_aberto"
PREFIXO = "chamado:"
PRIMEIRO_PASSO = 4                   # da jornada: depois da Mestra, da caça, da venda e do veio (quem pede peça já sabe de onde sai o metal)
FICA = 30.0                          # s que a janela espera uma resposta
ENTRE, DEPOIS_DE_CUMPRIR = 90.0, 20.0
DESCANSA = {"recusou": 1800.0, "passou": 600.0, "cumpriu": 2700.0}
BICHOS = 2                           # menos do que isto de pé no campo, e ninguém chama para caçar
PERTO_DA_CARAVANA = 40.0
TIPOS = {"caca": {"monstro": str, "total": int}, "caravana": {"total": int}, "chegar": {"regiao": str}}


def conferir(xs: Any) -> tuple[dict[str, Any], ...]:
    regioes = {r.id for r in mapa.REGIOES[ZONA]}
    for x in acervo.fichas(xs, "chamado", {"titulo": str, "onde": str, "objetivo": dict, "moedas": int, "texto": str, "fim": str}):
        o, quem = x["objetivo"], f"chamado {x['id']!r}"
        campos = TIPOS.get(o.get("tipo"))
        if campos is None or set(o) != {"tipo", *campos} or not all(isinstance(o[k], t) for k, t in campos.items()):
            raise acervo.ErroNoAcervo(f"{quem}: objetivo torto: {o!r}")
        if x["onde"] not in regioes and not (o["tipo"] == "caravana" and not x["onde"]):
            raise acervo.ErroNoAcervo(f"{quem}: não existe a região {x['onde']!r}")
        if o["tipo"] == "chegar" and (o["regiao"] not in regioes or o["regiao"] == x["onde"]):
            raise acervo.ErroNoAcervo(f"{quem}: não se pode chegar a {o['regiao']!r}")
        if o["tipo"] == "caca" and not any(m.id == o["monstro"] and m.zona == ZONA for m in BESTIARIO):
            raise acervo.ErroNoAcervo(f"{quem}: {o['monstro']!r} não vive no campo")
        if o.get("total", 1) < 1 or x["moedas"] < 0:
            raise acervo.ErroNoAcervo(f"{quem}: conta impossível")
    return tuple(xs)


CHAMADOS = conferir(acervo.ler("chamados"))
_R = {r.id: r for r in mapa.REGIOES[ZONA]}


def novo() -> dict[str, Any]:
    """O que se lembra de uma pessoa enquanto o servidor está ligado. Nada disso vai para o banco."""
    return {"aberta": None, "ate": 0.0, "proxima": 0.0, "descansa": {}}


def qual(cid: Any) -> Optional[dict[str, Any]]:
    cid = cid.removeprefix(PREFIXO) if isinstance(cid, str) else cid
    return next((c for c in CHAMADOS if c["id"] == cid), None)


def _cabe(c: dict[str, Any], pos: andar.Ponto, de_pe: Callable[[str, mapa.Regiao], int], caravana: Optional[andar.Ponto]) -> bool:
    if c["objetivo"]["tipo"] == "caravana":
        return caravana is not None and math.dist(pos, caravana) <= PERTO_DA_CARAVANA
    r = _R[c["onde"]]
    return math.dist(pos, r.centro) <= r.raio and (c["objetivo"]["tipo"] != "caca" or de_pe(c["objetivo"]["monstro"], r) >= BICHOS)


def olhar(m: dict[str, Any], agora: float, pode: bool, pos: andar.Ponto, aceitos: dict[str, Any], de_pe: Callable[[str, mapa.Regiao], int],
          caravana: Optional[andar.Ponto], fora: str = "") -> Optional[dict[str, Any]]:
    """A janela que esta pessoa vê agora. `pode`: não está lutando, nem no chão, nem cheia de missões. `fora`: o campo de que a jornada já está falando."""
    if m["aberta"] is not None:
        if agora < m["ate"] and pode:
            return m["aberta"]
        fechar(m, agora, "passou")
    if not pode or agora < m["proxima"]:
        return None
    m["proxima"] = agora + 1.0                              # olha em volta uma vez por segundo, e não a cada retrato
    c = next((c for c in CHAMADOS if PREFIXO + c["id"] not in aceitos and not (fora and c["onde"] == fora) and agora >= m["descansa"].get(c["id"], 0.0) and _cabe(c, pos, de_pe, caravana)), None)
    if c is not None:
        m["aberta"], m["ate"] = c, agora + FICA
    return c


def fechar(m: dict[str, Any], agora: float, como: str) -> None:
    """`como`: aceitou, recusou ou passou (ninguém respondeu)."""
    if m["aberta"] is not None and como in DESCANSA:
        m["descansa"][m["aberta"]["id"]] = agora + DESCANSA[como]
    m["aberta"], m["proxima"] = None, agora + ENTRE


def cumpriu(m: dict[str, Any], cid: str, agora: float) -> None:
    m["descansa"][cid.removeprefix(PREFIXO)] = agora + DESCANSA["cumpriu"]
    m["proxima"] = max(m["proxima"], agora + DEPOIS_DE_CUMPRIR)


def pedido(c: dict[str, Any]) -> str:
    o = c["objetivo"]
    if o["tipo"] == "caca":
        return f"Abater {o['total']} {PLURAL.get(o['monstro'], mapa.NOMES[o['monstro']])}"
    return f"Andar {o['total']} m ao lado da caravana" if o["tipo"] == "caravana" else f"Chegar a {_R[o['regiao']].nome}"


def aceito(c: dict[str, Any], ao_lado: float = 0.0) -> dict[str, Any]:
    """`ao_lado`: o que já andou com a caravana nesta viagem, e não conta. O que fica guardado com a pessoa. Leva tudo o que precisa: a ficha pode mudar ou sumir do acervo antes de ela terminar."""
    o = c["objetivo"]
    return {"tipo": o["tipo"], "zona": ZONA, "monstro": o.get("monstro", ""), "regiao": o.get("regiao", ""), "feitos": 0, "total": o.get("total", 1),
            "titulo": c["titulo"], "pedido": pedido(c), "recompensa": c["moedas"], "fim": c["fim"], "visto": ao_lado, "andou": 0.0}


def andamento(a: dict[str, Any], pos: andar.Ponto, ao_lado: float) -> bool:
    """Conta o que não é caça (a caça se conta no abate). `ao_lado`: metros andados nesta viagem da caravana. Verdadeiro se acabou."""
    if a["tipo"] == "chegar" and a["regiao"] in _R:
        a["feitos"] = int(math.dist(pos, _R[a["regiao"]].centro) <= _R[a["regiao"]].raio)
    elif a["tipo"] == "caravana":
        a["andou"] += ao_lado - a["visto"] if ao_lado >= a["visto"] else ao_lado        # a conta dela recomeça a cada viagem
        a["visto"] = ao_lado
        a["feitos"] = min(a["total"], int(a["andou"]))
    return a["feitos"] >= a["total"]


def para_ver(c: dict[str, Any], resta: float) -> dict[str, Any]:
    return {"id": PREFIXO + c["id"], "titulo": c["titulo"], "texto": c["texto"], "objetivo": pedido(c), "moedas": c["moedas"], "resta": round(resta, 1), "total": FICA}


def em_curso(aceitos: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"id": k, "titulo": a["titulo"], "objetivo": a["pedido"], "tipo": a["tipo"], "monstro": a["monstro"], "feitos": a["feitos"], "total": a["total"], "regioes": mapa.regioes_da_missao(a)}
            for k, a in aceitos.items() if k.startswith(PREFIXO)]
