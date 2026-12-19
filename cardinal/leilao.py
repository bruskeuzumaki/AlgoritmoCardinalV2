"""A casa de leilões: onde as peças trocam de mão entre jogadores e a Guilda. Núcleo puro; o servidor move moedas e obras.

Regras do mundo, as mesmas para todos:
  - o valor de referência de uma peça vem da receita, da nota, da raridade e do desgaste (`valor_de_referencia`);
  - o lance mínimo é esse valor, e quem vende NÃO escolhe preço: só a duração e se aceita "compre já";
  - o preço fixo é o valor mais um ágio pequeno que cresce com a raridade; é o TETO de todo lote, tenha o vendedor ligado o
    "compre já" ou não: ninguém paga mais que isso, então não há como inflar nem lavar moedas entre contas por um preço absurdo;
  - cada lance sobe no mínimo `SOBE_PELO_MENOS` do anterior; quem é coberto recebe as moedas de volta na hora;
  - o imposto (da Constituição) sai de quem vende e sai do mundo;
  - quem não vendeu recebe a peça de volta; nada some;
  - a Guilda vende peças de lote só no "compre já", sem lance.
O estado é um dicionário simples (`mundo.leilao`): a foto do mundo o guarda sem precisar saber o que ele é.
"""

from __future__ import annotations

import copy
import math
from typing import Any, Optional

from .constituicao import CONSTITUICAO
from .ferraria.receitas import RECEITAS
from .raridade import MULTIPLICADOR_DE_VALOR, RARIDADES, indice

GUILDA = "guilda"
SIMULADO = "sim:"                  # o vendedor de um aventureiro simulado: "sim:" mais o id dele
DURACOES = (2, 6, 14)              # dias do mundo (provisório)
ABERTOS_POR_PESSOA = 5
ESTOQUE_DA_GUILDA_MAX = 80
SOBE_PELO_MENOS = 0.05
AGIO_BASE, AGIO_POR_DEGRAU = 0.15, 0.05      # normal 15%, incomum 20%, rara 25%, épica 30%, lendária 35% (provisório)
CAIXA_MAX = 60                     # obras guardadas por pessoa na leitura de um estado de antes


class ErroDoLeilao(ValueError):
    """A mensagem é para o jogador."""


def _inteiro(x: Any) -> bool:
    return type(x) is int


def novo() -> dict[str, Any]:
    return {"prox": 1, "lotes": [], "caixa": {}, "imposto": 0}


def valor_de_referencia(obra: dict[str, Any]) -> int:
    """O que a peça vale: a receita, a nota (ao quadrado, como na forja), a raridade e o que o uso gastou."""
    r = RECEITAS.get(obra.get("receita"))
    if r is None:
        raise ErroDoLeilao("essa peça não tem valor de tabela")
    nota = obra["nota"] if isinstance(obra.get("nota"), (int, float)) and math.isfinite(obra["nota"]) else 0.0
    dur = obra["durabilidade"] if isinstance(obra.get("durabilidade"), (int, float)) and math.isfinite(obra["durabilidade"]) else 1.0
    base = r["valor_base"] * (0.25 + 1.75 * (min(100.0, max(0.0, nota)) / 100.0) ** 2)
    raridade = obra.get("raridade") if obra.get("raridade") in MULTIPLICADOR_DE_VALOR else "normal"
    return max(1, round(base * MULTIPLICADOR_DE_VALOR[raridade] * (0.5 + 0.5 * min(1.0, max(0.0, dur)))))


def agio(raridade: str) -> float:
    return AGIO_BASE + AGIO_POR_DEGRAU * indice(raridade if raridade in RARIDADES else "normal")


def preco_fixo(obra: dict[str, Any]) -> int:
    """O "compre já": o valor mais o ágio da raridade. Nunca igual ao lance mínimo, para o lance ter o que disputar."""
    v = valor_de_referencia(obra)
    return max(v + 1, math.ceil(v * (1.0 + agio(obra.get("raridade", "normal")))))


def proximo_lance_minimo(lote: dict[str, Any]) -> int:
    if lote["lance_de"] is None:
        return lote["minimo"]
    return lote["lance"] + max(1, math.ceil(lote["lance"] * SOBE_PELO_MENOS))


def _abertos_de(estado: dict[str, Any], pid: str) -> int:
    return sum(1 for l in estado["lotes"] if l["vendedor"] == pid)


def _lote(estado: dict[str, Any], lote_id: Any) -> dict[str, Any]:
    if not _inteiro(lote_id):
        raise ErroDoLeilao("esse lote não existe mais")
    for l in estado["lotes"]:
        if l["id"] == lote_id:
            return l
    raise ErroDoLeilao("esse lote não existe mais")


def _novo_lote(estado: dict[str, Any], vendedor: str, obra: dict[str, Any], minimo: Optional[int], teto: int, compre_ja: bool, dia: int, dias: int) -> dict[str, Any]:
    l = {"id": estado["prox"], "vendedor": vendedor, "obra": copy.deepcopy(obra), "minimo": minimo, "teto": teto, "compre_ja": teto if compre_ja else None,
         "lance": 0, "lance_de": None, "inicio": int(dia), "fim": int(dia) + dias}
    estado["prox"] += 1
    estado["lotes"].append(l)
    return l


def anunciar(estado: dict[str, Any], pid: str, obra: dict[str, Any], dia: int, dias: Any, com_compre_ja: Any) -> dict[str, Any]:
    """Um jogador põe uma peça sua. O preço não é dele: lance mínimo é o valor, e o "compre já" é a fórmula."""
    if type(dias) is not int or dias not in DURACOES:
        raise ErroDoLeilao(f"o leilão dura {', '.join(map(str, DURACOES))} dias")
    if obra.get("trincou"):
        raise ErroDoLeilao("peça trincada não se leiloa")
    if _abertos_de(estado, pid) >= ABERTOS_POR_PESSOA:
        raise ErroDoLeilao("você já tem leilões demais abertos")
    return _novo_lote(estado, pid, obra, valor_de_referencia(obra), preco_fixo(obra), com_compre_ja is True, dia, dias)


def guilda_poe(estado: dict[str, Any], obra: dict[str, Any], preco: int, dia: int) -> dict[str, Any]:
    """A Guilda revende peça de lote, só no preço fixo e sem prazo (vence quando alguém comprar)."""
    if obra.get("trincou"):
        raise ErroDoLeilao("a Guilda não revende peça trincada")
    do_estoque = [l for l in estado["lotes"] if l["vendedor"] == GUILDA]
    if len(do_estoque) >= ESTOQUE_DA_GUILDA_MAX:
        estado["lotes"].remove(min(do_estoque, key=lambda l: l["id"]))         # a mais velha encalhou: sai do estoque, para a saída do lote nunca travar
    l = _novo_lote(estado, GUILDA, obra, None, max(1, int(preco)), True, dia, 0)
    l["fim"] = None
    return l


def dar_lance(estado: dict[str, Any], lote_id: Any, pid: str, valor: Any, saldo: int, dia: int) -> dict[str, Any]:
    """Cobre o lance de quem lidera. Devolve o que o servidor precisa mover: moedas a tirar de quem deu e a devolver ao coberto."""
    l = _lote(estado, lote_id)
    if l["minimo"] is None:
        raise ErroDoLeilao("esse lote só se compra pelo preço fixo")
    if l["fim"] is not None and dia >= l["fim"]:
        raise ErroDoLeilao("esse leilão já acabou")
    if l["vendedor"] == pid:
        raise ErroDoLeilao("você não dá lance na própria peça")
    if l["lance_de"] == pid:
        raise ErroDoLeilao("você já lidera esse leilão")
    if not _inteiro(valor):
        raise ErroDoLeilao("o lance é um número inteiro de moedas")
    if valor < proximo_lance_minimo(l):
        raise ErroDoLeilao(f"o lance mínimo agora é {proximo_lance_minimo(l)}")
    if valor >= l["teto"]:
        raise ErroDoLeilao(f"nada se paga acima do preço fixo ({l['teto']}): " + ("use \"compre já\"" if l["compre_ja"] is not None else "o lance máximo é um a menos"))
    if valor > saldo:
        raise ErroDoLeilao("moedas insuficientes")
    coberto, antes = l["lance_de"], l["lance"]
    l["lance"], l["lance_de"] = valor, pid
    return {"tirar": valor, "devolver": (coberto, antes) if coberto else None}


def comprar_ja(estado: dict[str, Any], lote_id: Any, pid: str, saldo: int, dia: int) -> dict[str, Any]:
    """Fecha agora pelo preço fixo. Devolve o que mover: quanto tirar, quem era coberto e o resultado da venda."""
    l = _lote(estado, lote_id)
    if l["compre_ja"] is None:
        raise ErroDoLeilao("esse lote não tem preço fixo")
    if l["fim"] is not None and dia >= l["fim"]:
        raise ErroDoLeilao("esse leilão já acabou")
    if l["vendedor"] == pid:
        raise ErroDoLeilao("ninguém compra a própria peça")
    if l["lance_de"] == pid:
        saldo += l["lance"]                                  # o lance dele volta para pagar parte do preço
    if saldo < l["compre_ja"]:
        raise ErroDoLeilao("moedas insuficientes")
    coberto = (l["lance_de"], l["lance"]) if l["lance_de"] else None
    preco = l["compre_ja"]
    estado["lotes"].remove(l)
    return {"tirar": preco, "devolver": coberto, "venda": _fechar_venda(estado, l, pid, preco)}


def cancelar(estado: dict[str, Any], lote_id: Any, pid: str) -> dict[str, Any]:
    """Só quem vendeu, e só enquanto ninguém deu lance. A peça volta."""
    l = _lote(estado, lote_id)
    if l["vendedor"] != pid:
        raise ErroDoLeilao("esse lote não é seu")
    if l["lance_de"] is not None:
        raise ErroDoLeilao("já há lance: o leilão vai até o fim")
    estado["lotes"].remove(l)
    return l


def _fechar_venda(estado: dict[str, Any], l: dict[str, Any], comprador: str, preco: int) -> dict[str, Any]:
    imposto = 0 if l["vendedor"] == GUILDA else max(1, int(preco * CONSTITUICAO.mercado_imposto))
    estado["imposto"] += imposto
    return {"vendedor": l["vendedor"], "comprador": comprador, "obra": l["obra"], "lote": l["id"], "preco": preco, "liquido": preco - imposto,
            "imposto": imposto, "sim": l.get("sim")}


def liquidar(estado: dict[str, Any], dia: int) -> list[dict[str, Any]]:
    """O dia passou: o que venceu com lance é vendido; o que venceu sem lance volta ao dono. Devolve os resultados."""
    saida = []
    for l in list(estado["lotes"]):
        if l["fim"] is None or dia < l["fim"]:
            continue
        estado["lotes"].remove(l)
        if l["lance_de"] is None:
            saida.append({"vendedor": l["vendedor"], "obra": l["obra"], "lote": l["id"], "sem_venda": True, "sim": l.get("sim")})
        else:
            saida.append(_fechar_venda(estado, l, l["lance_de"], l["lance"]))
    return saida


def guardar(estado: dict[str, Any], pid: str, moedas: int = 0, obra: Optional[dict[str, Any]] = None) -> None:
    """Põe na caixa de quem está fora (ou de quem ainda não olhou): moedas e uma obra."""
    c = estado["caixa"].setdefault(pid, {"moedas": 0, "obras": []})
    c["moedas"] += int(moedas)
    if obra is not None:
        c["obras"].append(obra)


def retirar_da_caixa(estado: dict[str, Any], pid: str) -> Optional[dict[str, Any]]:
    return estado["caixa"].pop(pid, None)


def _salvar_do_torto(base: dict[str, Any], l: Any) -> None:
    """Lote que não passou na conferência: a peça volta a quem a pôs e o lance volta a quem o deu. Nada se perde em silêncio."""
    if not isinstance(l, dict):
        return
    o, vendedor = l.get("obra"), l.get("vendedor")
    if isinstance(vendedor, str) and vendedor != GUILDA and not vendedor.startswith(SIMULADO) and isinstance(o, dict) and o.get("receita") in RECEITAS:
        guardar(base, vendedor, 0, {**o, "_volta": l.get("id")})
    if isinstance(l.get("lance_de"), str) and _inteiro(l.get("lance")) and l["lance"] > 0:
        guardar(base, l["lance_de"], l["lance"])


def conferir(s: Any) -> dict[str, Any]:
    """Um estado de antes, ou torto, vira um estado são. Lote torto é descartado e a peça dele vai para a caixa de quem a pôs."""
    base = novo()
    if not isinstance(s, dict):
        return base
    if _inteiro(s.get("prox")) and s["prox"] >= 1:
        base["prox"] = s["prox"]
    if _inteiro(s.get("imposto")) and s["imposto"] >= 0:
        base["imposto"] = s["imposto"]
    ids = set()
    for l in s.get("lotes", []) if isinstance(s.get("lotes"), list) else []:
        if not (isinstance(l, dict) and _inteiro(l.get("id")) and l["id"] not in ids and isinstance(l.get("vendedor"), str) and isinstance(l.get("obra"), dict)
                and l["obra"].get("receita") in RECEITAS and _inteiro(l.get("lance")) and l["lance"] >= 0
                and (l.get("lance_de") is None or isinstance(l["lance_de"], str)) and (l.get("minimo") is None or _inteiro(l["minimo"]))
                and _inteiro(l.get("teto")) and (l.get("compre_ja") is None or _inteiro(l["compre_ja"])) and _inteiro(l.get("inicio")) and (l.get("fim") is None or _inteiro(l["fim"]))):
            _salvar_do_torto(base, l)
            continue
        ids.add(l["id"])
        base["prox"] = max(base["prox"], l["id"] + 1)
        base["lotes"].append(l)
    if isinstance(s.get("caixa"), dict):
        for pid, c in s["caixa"].items():
            if isinstance(pid, str) and isinstance(c, dict) and _inteiro(c.get("moedas")) and c["moedas"] >= 0 and isinstance(c.get("obras"), list):
                base["caixa"][pid] = {"moedas": c["moedas"], "obras": [o for o in c["obras"] if isinstance(o, dict)][:CAIXA_MAX]}
    return base
