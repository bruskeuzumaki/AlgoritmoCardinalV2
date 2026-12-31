"""Encomendas entre jogadores: quem precisa de uma peça publica o pedido, um ferreiro aceita e entrega. Núcleo puro.

O desenho é o do autor (19/12/2026), no molde dos pedidos de artesanato de Dragonflight:
  - quem pede escolhe a peça, a nota mínima, a raridade mínima, dá os reagentes que quiser (ou nenhum) e põe o ouro;
  - o pedido é ABERTO (qualquer ferreiro aceita) ou DIRECIONADO (um ferreiro, que tem 2 dias para aceitar);
  - o ouro mínimo protege quem recebe o pedido:
      com todos os reagentes dados: só o trabalho (uma fração do valor da qualidade pedida);
      sem reagentes: o trabalho mais o valor-base da peça mais o valor dos reagentes, proporcional à qualidade;
      com parte: a parte que falta, na mesma proporção;
  - o ouro máximo é uma vez e meia o que se pagaria sem nenhum reagente: ninguém usa o pedido para passar moedas entre contas;
  - ouro e reagentes ficam em depósito ao publicar. Os reagentes só passam ao ferreiro na entrega (ele faz a peça com o
    metal dele e é pago em ouro e nos reagentes); se o pedido vence ou é cancelado, tudo volta inteiro;
  - o imposto (da Constituição) sai de quem recebe e sai do mundo.
O estado é um dicionário simples (`mundo.encomendas`); o servidor move moedas, itens e obras.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from .constituicao import CONSTITUICAO
from .ferraria.receitas import RECEITAS
from .leilao import valor_de_referencia
from .minerio import CUSTO_DA_PECA, MATERIAL
from .raridade import RARIDADES, indice

PARTE_DO_TRABALHO = 0.30            # do valor da qualidade pedida (provisório)
ALEM_DA_RARIDADE = 0.5              # cada degrau de raridade encarece o reagente em metade do preço base (provisório)
MAXIMO_SOBRE_O_PISO = 1.5           # o ouro máximo é este tanto do que se pagaria sem reagente
DIAS_PARA_ACEITAR_DIRIGIDO = 2
DIAS_ABERTA = 14
DIAS_PARA_ENTREGAR = 7
ABERTAS_POR_PESSOA = 5
ACEITAS_POR_PESSOA = 3
MAX_NO_QUADRO = 300
DURABILIDADE_MINIMA = 0.9          # peça nova, não a lâmina velha do ferreiro


class ErroDaEncomenda(ValueError):
    """A mensagem é para o jogador."""


def _inteiro(x: Any) -> bool:
    return type(x) is int


def novo() -> dict[str, Any]:
    return {"prox": 1, "lista": [], "caixa": {}, "imposto": 0}


def custo_em_reagentes(receita: str) -> int:
    if not isinstance(receita, str) or receita not in CUSTO_DA_PECA:
        raise ErroDaEncomenda("essa peça não se encomenda ainda")
    return CUSTO_DA_PECA[receita]


def _qualidade(receita: str, nota: Any, raridade: Any) -> tuple[float, str]:
    if type(nota) not in (int, float) or isinstance(nota, bool) or not math.isfinite(nota) or not 0 <= nota <= 100:
        raise ErroDaEncomenda("a nota mínima vai de 0 a 100")
    if raridade not in RARIDADES:
        raise ErroDaEncomenda("raridade desconhecida")
    return float(nota), raridade


def faixa_de_ouro(receita: str, nota_min: Any, raridade_min: Any, reagentes_dados: int, preco_do_reagente: int) -> tuple[int, int]:
    """O mínimo e o máximo de ouro para este pedido, com os reagentes que estão sendo dados."""
    n = custo_em_reagentes(receita)
    nota, raridade = _qualidade(receita, nota_min, raridade_min)
    if not _inteiro(reagentes_dados) or not 0 <= reagentes_dados <= n:
        raise ErroDaEncomenda(f"esta peça leva até {n} reagentes")
    valor = valor_de_referencia({"receita": receita, "nota": nota, "raridade": raridade, "durabilidade": 1.0})
    trabalho = math.ceil(PARTE_DO_TRABALHO * valor)
    material = n * max(1, preco_do_reagente) * (1.0 + ALEM_DA_RARIDADE * indice(raridade))
    sem_reagente = trabalho + RECEITAS[receita]["valor_base"] + material
    falta = (n - reagentes_dados) / n
    minimo = trabalho + round(falta * (RECEITAS[receita]["valor_base"] + material))
    return max(1, minimo), max(1, math.ceil(MAXIMO_SOBRE_O_PISO * sem_reagente))


def _quantas(estado: dict[str, Any], pid: str, campo: str, estados: tuple[str, ...]) -> int:
    return sum(1 for e in estado["lista"] if e[campo] == pid and e["estado"] in estados)


def publicar(estado: dict[str, Any], de: str, receita: Any, nota_min: Any, raridade_min: Any, reagentes: int, ouro: Any,
             dia: int, preco_do_reagente: int, para: Optional[str] = None, reabrir: bool = False) -> dict[str, Any]:
    """Valida e registra. Quem chama já conferiu que a pessoa TEM o ouro e os reagentes e os tira depois deste retorno."""
    if not isinstance(receita, str):
        raise ErroDaEncomenda("essa peça não se encomenda ainda")
    lo, hi = faixa_de_ouro(receita, nota_min, raridade_min, reagentes, preco_do_reagente)
    if not _inteiro(ouro):
        raise ErroDaEncomenda("o ouro é um número inteiro de moedas")
    if not lo <= ouro <= hi:
        raise ErroDaEncomenda(f"o ouro desta encomenda fica entre {lo} e {hi}")
    if para is not None and (not isinstance(para, str) or para == de):
        raise ErroDaEncomenda("escolha outro ferreiro")
    if _quantas(estado, de, "de", ("aberta", "aceita")) >= ABERTAS_POR_PESSOA:
        raise ErroDaEncomenda("você já tem encomendas demais abertas")
    if len(estado["lista"]) >= MAX_NO_QUADRO:
        raise ErroDaEncomenda("o quadro está cheio: tente mais tarde")
    e = {"id": estado["prox"], "de": de, "para": para, "reabrir": bool(reabrir) and para is not None, "receita": receita, "nota_min": float(nota_min),
         "raridade_min": raridade_min, "reagentes": int(reagentes), "ouro": int(ouro), "criada": int(dia),
         "ate": int(dia) + (DIAS_PARA_ACEITAR_DIRIGIDO if para is not None else DIAS_ABERTA), "aceita_por": None, "estado": "aberta"}
    estado["prox"] += 1
    estado["lista"].append(e)
    return e


def _achar(estado: dict[str, Any], eid: Any) -> dict[str, Any]:
    if _inteiro(eid):
        for e in estado["lista"]:
            if e["id"] == eid:
                return e
    raise ErroDaEncomenda("essa encomenda não existe mais")


def aceitar(estado: dict[str, Any], eid: Any, pid: str, dia: int, teto_da_pessoa: str) -> dict[str, Any]:
    e = _achar(estado, eid)
    if e["estado"] != "aberta":
        raise ErroDaEncomenda("essa encomenda já tem quem a faça")
    if e["de"] == pid:
        raise ErroDaEncomenda("você não aceita a própria encomenda")
    if e["para"] is not None and e["para"] != pid:
        raise ErroDaEncomenda("essa encomenda é para outro ferreiro")
    if dia >= e["ate"]:
        raise ErroDaEncomenda("essa encomenda venceu")
    if indice(e["raridade_min"]) > indice(teto_da_pessoa if teto_da_pessoa in RARIDADES else "normal"):
        raise ErroDaEncomenda("a sua mão ainda não chega a essa raridade")
    if _quantas(estado, pid, "aceita_por", ("aceita",)) >= ACEITAS_POR_PESSOA:
        raise ErroDaEncomenda("você já aceitou encomendas demais: entregue alguma")
    e["estado"], e["aceita_por"], e["ate"] = "aceita", pid, int(dia) + DIAS_PARA_ENTREGAR
    return e


def serve(e: dict[str, Any], obra: dict[str, Any], pid: str) -> bool:
    """A obra atende? Feita por quem entrega, da receita, na nota e na raridade pedidas, inteira de história e de uso."""
    return (obra.get("receita") == e["receita"] and obra.get("autor") == pid and not obra.get("entregue") and not obra.get("trincou")
            and not obra.get("em_serie") and isinstance(obra.get("durabilidade"), (int, float)) and obra["durabilidade"] >= DURABILIDADE_MINIMA
            and not obra.get("encanto") and not obra.get("palavras") and not obra.get("complemento") and isinstance(obra.get("nota"), (int, float)) and obra["nota"] >= e["nota_min"]
            and obra.get("raridade") in RARIDADES and indice(obra["raridade"]) >= indice(e["raridade_min"]))


def entregar(estado: dict[str, Any], eid: Any, pid: str, obra: dict[str, Any], dia: int) -> dict[str, Any]:
    """Fecha. Devolve o que o servidor move: ouro líquido e reagentes para quem fez, a obra para quem pediu."""
    e = _achar(estado, eid)
    if e["estado"] != "aceita" or e["aceita_por"] != pid:
        raise ErroDaEncomenda("essa encomenda não é sua")
    if dia >= e["ate"]:
        raise ErroDaEncomenda("o prazo dessa encomenda acabou")
    if not serve(e, obra, pid):
        raise ErroDaEncomenda("essa obra não atende: precisa ser sua, da peça pedida, sem história gravada e com a nota e a raridade pedidas")
    imposto = max(1, int(e["ouro"] * CONSTITUICAO.mercado_imposto))
    estado["lista"].remove(e)
    estado["imposto"] += imposto
    return {"de": e["de"], "para": pid, "ouro": e["ouro"], "liquido": e["ouro"] - imposto, "imposto": imposto, "reagentes": e["reagentes"], "id": e["id"]}


def cancelar(estado: dict[str, Any], eid: Any, pid: str) -> dict[str, Any]:
    e = _achar(estado, eid)
    if e["de"] != pid:
        raise ErroDaEncomenda("essa encomenda não é sua")
    if e["estado"] != "aberta":
        raise ErroDaEncomenda("já há um ferreiro nela: ela vai até o prazo")
    estado["lista"].remove(e)
    return e


def recusar(estado: dict[str, Any], eid: Any, pid: str, dia: int) -> Optional[dict[str, Any]]:
    """O ferreiro de um pedido direcionado diz não: o pedido sai dele (volta ao quadro, se quem pediu deixou)."""
    e = _achar(estado, eid)
    if e["para"] != pid or e["estado"] != "aberta":
        raise ErroDaEncomenda("essa encomenda não é sua")
    return _sai_do_dirigido(estado, e, dia)           # a encomenda desfeita (a devolver), ou nada se foi ao quadro


def _sai_do_dirigido(estado: dict[str, Any], e: dict[str, Any], dia: int) -> Optional[dict[str, Any]]:
    if e["reabrir"]:
        e["para"], e["reabrir"], e["ate"] = None, False, int(dia) + DIAS_ABERTA
        return None
    estado["lista"].remove(e)
    return e


def liquidar(estado: dict[str, Any], dia: int) -> list[dict[str, Any]]:
    """O dia passou: o que venceu devolve ouro e reagentes a quem pediu. Devolve as encomendas desfeitas."""
    desfeitas = []
    for e in list(estado["lista"]):
        if dia < e["ate"]:
            continue
        if e["estado"] == "aberta" and e["para"] is not None:
            r = _sai_do_dirigido(estado, e, dia)
            if r is not None:
                desfeitas.append(r)
            continue
        estado["lista"].remove(e)
        desfeitas.append(e)
    return desfeitas


def guardar(estado: dict[str, Any], pid: str, moedas: int = 0, itens: Optional[list[tuple[str, str]]] = None) -> None:
    c = estado["caixa"].setdefault(pid, {"moedas": 0, "itens": []})
    c["moedas"] += int(moedas)
    c["itens"].extend([list(i) for i in (itens or [])])
    c["itens"] = c["itens"][-200:]


def retirar_da_caixa(estado: dict[str, Any], pid: str) -> Optional[dict[str, Any]]:
    return estado["caixa"].pop(pid, None)


def conferir(s: Any) -> dict[str, Any]:
    """Um estado de antes, ou torto, vira um estado são. Encomenda torta volta o ouro e os reagentes a quem a pôs, se der para ler."""
    base = novo()
    if not isinstance(s, dict):
        return base
    if _inteiro(s.get("prox")) and s["prox"] >= 1:
        base["prox"] = s["prox"]
    if _inteiro(s.get("imposto")) and s["imposto"] >= 0:
        base["imposto"] = s["imposto"]
    ids = set()
    for e in s.get("lista", []) if isinstance(s.get("lista"), list) else []:
        bom = (isinstance(e, dict) and _inteiro(e.get("id")) and e["id"] not in ids and isinstance(e.get("de"), str) and e.get("receita") in CUSTO_DA_PECA
               and (e.get("para") is None or isinstance(e["para"], str)) and type(e.get("reabrir")) is bool and e.get("raridade_min") in RARIDADES
               and type(e.get("nota_min")) in (int, float) and math.isfinite(e["nota_min"]) and _inteiro(e.get("reagentes")) and 0 <= e["reagentes"] <= CUSTO_DA_PECA[e["receita"]]
               and _inteiro(e.get("ouro")) and e["ouro"] >= 0 and _inteiro(e.get("criada")) and _inteiro(e.get("ate")) and e.get("estado") in ("aberta", "aceita")
               and (e["estado"] == "aberta" or isinstance(e.get("aceita_por"), str)))
        if not bom:
            if isinstance(e, dict) and isinstance(e.get("de"), str):          # ainda se lê o dono e o que pôs: devolve
                guardar(base, e["de"], e["ouro"] if _inteiro(e.get("ouro")) and e["ouro"] > 0 else 0,
                        [(MATERIAL, "normal")] * e["reagentes"] if _inteiro(e.get("reagentes")) and 0 < e["reagentes"] <= 4 else None)
            continue
        ids.add(e["id"])
        base["prox"] = max(base["prox"], e["id"] + 1)
        base["lista"].append(e)
    if isinstance(s.get("caixa"), dict):
        for pid, c in s["caixa"].items():
            if isinstance(pid, str) and isinstance(c, dict) and _inteiro(c.get("moedas")) and c["moedas"] >= 0 and isinstance(c.get("itens"), list):
                itens = [list(i) for i in c["itens"] if isinstance(i, (list, tuple)) and len(i) == 2 and all(isinstance(x, str) for x in i)][:200]
                obras = [o for o in c.get("obras", []) if isinstance(o, dict)][:20] if isinstance(c.get("obras"), list) else []
                base["caixa"][pid] = {"moedas": c["moedas"], "itens": itens, "obras": obras}
    return base
