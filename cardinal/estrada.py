"""A estrada: como alguém que acorda sem nada vira alguma coisa. Duas árvores lado a lado, a de combate e a de ofício.

Todos acordam como Aprendiz (decisão do autor, 18/12/2026). O nível sobe por viver; a raridade, só por condição que ninguém conta.
  aprendiz   níveis 1 a 8. Ganha três ferramentas, abre o ofício com a primeira lâmina, prova os caminhos no nível 6 e escolhe um no 8.
  normal     a primeira classe, ainda COMUM: escolher um caminho não é subir de raridade.
  incomum, rara    vêm quando a pessoa já é aquilo, e o nível recomeça. Subir nunca tira força: cada degrau começa acima do fim do outro.
Quem já existia com um caminho pronto continua como estava: a estrada dele é um dicionário vazio.
As condições e as frases moram em mundos/<mundo>/estrada.json. Nada daqui diz a ninguém o que falta para a raridade seguinte.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from . import acervo
from .caminhos import CAMINHOS
from .combate import Arma, bonus_da_arma
from .habilidades import HABILIDADES, Habilidade
from .raridade import RARIDADES

DEGRAUS = ("aprendiz", "normal", "incomum", "rara")
NIVEIS = {"aprendiz": 8, "normal": 8, "incomum": 8, "rara": 6}
PROVA, ESCOLHE = 6, 8
# força do degrau: (no nível 1, a cada nível). Incomum e rara são as de progressao.py; o comum foi dividido entre o Aprendiz e a primeira classe
FORCA = {"aprendiz": (10.0, 0.5), "normal": (14.0, 0.7), "incomum": (19.6, 2.5), "rara": (40.0, 5.0)}
CUSTO = {"aprendiz": (4.0, 8.0, 14.0, 20.0, 28.0, 36.0, 45.0), "normal": (16.0, 20.0, 24.0, 30.0, 36.0, 42.0, 48.0),
         "incomum": (20.0, 24.0, 28.0, 33.0, 38.0, 44.0, 50.0), "rara": (60.0, 75.0, 90.0, 110.0, 130.0)}
FERRAMENTAS = (("golpe_firme", 1), ("guarda", 2), ("folego", 3), ("passo_para_o_lado", 5))
ARMA = {"aprendiz": Arma("normal", 50.0), "normal": Arma("normal", 50.0), "incomum": Arma("incomum", 57.0)}      # na rara, a da ficha do caminho
POR_PASSO, POR_PEDIDO = 3.0, 2.0                  # experiência de um passo da jornada e de um pedido cumprido
OFICIO = "ferreiro"
OFICIO_PEDE = {"incomum": {"forjou_boa": 12}, "rara": {"forjou_excelente": 20, "forjou_boa": 40}}
BOA, EXCELENTE = 60, 80
NOME_DO_DEGRAU = {"aprendiz": "aprendiz", "normal": "comum", "incomum": "incomum", "rara": "rara"}
NOME_DO_OFICIO = {"normal": "Ferreiro", "incomum": "Ferreiro", "rara": "Mestre Ferreiro"}


class ErroDaEstrada(ValueError):
    """A mensagem é para quem joga."""


def conferir(xs: Any) -> dict[str, dict[str, Any]]:
    out = {}
    for x in acervo.fichas(xs, "caminho da estrada", {"golpe_firme": bool, "aprende": list, "pede": dict, "escolheu": str, "sobe": dict}, ()):
        quem = f"estrada {x['id']!r}"
        if x["id"] not in CAMINHOS or set(x["pede"]) != {"incomum", "rara"} or set(x["sobe"]) != {"incomum", "rara"}:
            raise acervo.ErroNoAcervo(f"{quem}: caminho ou degrau desconhecido")
        for d, n, h in x["aprende"]:
            if d not in DEGRAUS[1:] or not 1 <= n <= NIVEIS[d] or h not in HABILIDADES:
                raise acervo.ErroNoAcervo(f"{quem}: não dá para aprender {h!r} ali")
        if {h for _, _, h in x["aprende"]} | {"golpe_firme"} < set(CAMINHOS[x["id"]].habilidades):
            raise acervo.ErroNoAcervo(f"{quem}: a estrada não chega a tudo o que o caminho sabe")
        out[x["id"]] = x
    return out


ESTRADAS = conferir(acervo.ler("estrada"))


def nova() -> dict[str, Any]:
    return {"degrau": "aprendiz", "nivel": 1, "xp": 0.0, "prova": "", "contas": {}, "oficio": {}}


def forca(degrau: str, nivel: int) -> float:
    base, passo = FORCA[degrau]
    return base + passo * (nivel - 1)


def arma(e: dict[str, Any], caminho: str) -> Arma:
    return ARMA.get(e["degrau"]) or CAMINHOS[caminho].arma


def poder(e: dict[str, Any], caminho: str) -> float:
    return math.sqrt(forca(e["degrau"], e["nivel"]) / 10.0) * bonus_da_arma(arma(e, caminho))


def habilidades(e: dict[str, Any], caminho: str) -> tuple[Habilidade, ...]:
    """O que a pessoa sabe agora, na ordem da barra. Quem prova um caminho sabe o primeiro nível dele."""
    onde = (DEGRAUS.index(e["degrau"]), e["nivel"])
    f = ESTRADAS.get(caminho)
    dele = [h for d, n, h in f["aprende"] if (DEGRAUS.index(d), n) <= (onde if onde[0] else (1, 1))] if f else []
    minhas = [h for h, n in FERRAMENTAS if (onde[0] or e["nivel"] >= n) and (h != "golpe_firme" or f is None or f["golpe_firme"])]
    return tuple(HABILIDADES[h] for h in dict.fromkeys([*minhas[:1], *dele, *minhas[1:]] if "golpe_firme" in minhas else [*dele, *minhas]))


def teto_do_oficio(e: dict[str, Any]) -> str:
    return e["oficio"].get("degrau", "normal")


def rotulo(e: dict[str, Any], caminho: str) -> str:
    """Como as contagens sem nome chamam esta pessoa: quem só prova um caminho ainda é aprendiz, e um mago comum não é um mago raro."""
    return caminho if not e else "aprendiz" if e["degrau"] == "aprendiz" else f"{caminho}.{e['degrau']}"


def contar(e: dict[str, Any], oque: str, n: int = 1) -> None:
    if e:
        e["contas"][oque] = e["contas"].get(oque, 0) + n


def _cumpre(e: dict[str, Any], pede: dict[str, int]) -> bool:
    return all(e["contas"].get(k, 0) >= n for k, n in pede.items())


def _encher(x: dict[str, Any], quanto: float) -> int:
    """Soma experiência a um degrau, e devolve quantos níveis subiu. No topo, ela para."""
    antes, custo = x["nivel"], CUSTO[x["degrau"]]
    x["xp"] += quanto
    while x["nivel"] < NIVEIS[x["degrau"]] and x["xp"] >= custo[x["nivel"] - 1]:
        x["xp"] = round(x["xp"] - custo[x["nivel"] - 1], 3)
        x["nivel"] += 1
    if x["nivel"] >= NIVEIS[x["degrau"]]:
        x["xp"] = 0.0
    return x["nivel"] - antes


def _virar(x: dict[str, Any], degrau: str) -> None:
    x["degrau"], x["nivel"], x["xp"] = degrau, 1, 0.0


def ganhar(e: dict[str, Any], caminho: str, quanto: float) -> list[dict[str, Any]]:
    """Experiência de viver. Devolve o que mudou: {titulo, texto, aprendeu}."""
    if not e:
        return []
    if e["prova"]:
        caminho = "aprendiz"
    sabia, mudou = {h.id for h in habilidades(e, caminho)}, []
    if quanto > 0 and _encher(e, quanto):
        mudou.append({"titulo": f"Nível {e['nivel']}", "texto": _do_nivel(e)})
    d = DEGRAUS.index(e["degrau"])
    if 0 < d < len(DEGRAUS) - 1 and caminho in ESTRADAS and _cumpre(e, ESTRADAS[caminho]["pede"][DEGRAUS[d + 1]]):
        _virar(e, DEGRAUS[d + 1])
        mudou.append({"titulo": f"{CAMINHOS[caminho].nome}, {NOME_DO_DEGRAU[e['degrau']]}", "texto": ESTRADAS[caminho]["sobe"][e["degrau"]]})
    for m in mudou[-1:]:
        m["aprendeu"] = [h.nome for h in habilidades(e, caminho) if h.id not in sabia]
    return mudou


def _do_nivel(e: dict[str, Any]) -> str:
    if e["degrau"] != "aprendiz":
        return "A mão está mais certa do que ontem."
    return {PROVA: "Na estrada há quem empreste o cajado, o arco, o sino. Abra as suas árvores (T) e prove um caminho.",
            ESCOLHE: "Você já não é só alguém que acordou na estrada. Abra as suas árvores (T) e escolha."}.get(e["nivel"], "Um pouco menos perdido.")


def forjou(e: dict[str, Any], nota: float, trincou: bool) -> list[dict[str, Any]]:
    """A primeira peça inteira abre o ofício. Depois dela, cada uma ensina conforme a nota."""
    if not e or trincou:
        return []
    contar(e, "forjou_boa", int(nota >= BOA))
    contar(e, "forjou_excelente", int(nota >= EXCELENTE))
    o = e["oficio"]
    if not o:
        e["oficio"] = {"id": OFICIO, "degrau": "normal", "nivel": 1, "xp": 0.0}
        return [{"titulo": "Um ofício: Ferreiro", "texto": "O fogo da oficina aprendeu o seu nome. Agora há duas árvores crescendo em você.", "aprendeu": []}]
    mudou = []
    if _encher(o, nota / 12.0):
        mudou.append({"titulo": f"Ferreiro, nível {o['nivel']}", "texto": "O martelo pesa menos. Ou o braço é outro.", "aprendeu": []})
    d = DEGRAUS.index(o["degrau"])
    if d < len(DEGRAUS) - 1 and _cumpre(e, OFICIO_PEDE[DEGRAUS[d + 1]]):
        _virar(o, DEGRAUS[d + 1])
        mudou.append({"titulo": f"{NOME_DO_OFICIO[o['degrau']]}, {NOME_DO_DEGRAU[o['degrau']]}", "texto": "O metal bom já não se recusa a você.", "aprendeu": []})
    return mudou


def provar(e: dict[str, Any], caminho: str) -> None:
    """Andar com a arma de outro caminho, com a força que já se tem. `aprendiz` devolve o que foi emprestado."""
    if not e or e["degrau"] != "aprendiz":
        raise ErroDaEstrada("o seu caminho já foi escolhido")
    if e["nivel"] < PROVA:
        raise ErroDaEstrada("ninguém empresta uma arma a quem chegou ontem")
    if caminho != "aprendiz" and caminho not in ESTRADAS:
        raise ErroDaEstrada("esse caminho não se prova")
    e["prova"] = "" if caminho == "aprendiz" else caminho


def escolher(e: dict[str, Any], caminho: str) -> dict[str, Any]:
    if not e or e["degrau"] != "aprendiz":
        raise ErroDaEstrada("o seu caminho já foi escolhido")
    if e["nivel"] < ESCOLHE:
        raise ErroDaEstrada("ainda é cedo para escolher")
    if caminho not in ESTRADAS:
        raise ErroDaEstrada("esse caminho não se escolhe aqui")
    e["prova"], e["contas"] = "", {k: v for k, v in e["contas"].items() if k.startswith("forjou")}        # o que conta para a classe se vive nela
    _virar(e, "normal")
    return {"titulo": f"{CAMINHOS[caminho].nome}, comum", "texto": ESTRADAS[caminho]["escolheu"], "aprendeu": [HABILIDADES[h].nome for d, n, h in ESTRADAS[caminho]["aprende"] if (d, n) == ("normal", 1)]}


def resumo(e: dict[str, Any], caminho: str) -> dict[str, Any]:
    """Para a moldura da pessoa, a cada instante: pouco e barato."""
    if not e:
        return {}
    custo = CUSTO[e["degrau"]][e["nivel"] - 1] if e["nivel"] < NIVEIS[e["degrau"]] else 0.0
    return {"degrau": "Aprendiz" if e["degrau"] == "aprendiz" else f"{CAMINHOS[caminho].nome} {NOME_DO_DEGRAU[e['degrau']]}", "nivel": e["nivel"], "parte": round(e["xp"] / custo, 3) if custo else 1.0}


def _no(nome: str, degrau: str, situacao: str, nivel: int = 0, traz: Optional[list[str]] = None) -> dict[str, Any]:
    return {"nome": nome, "degrau": NOME_DO_DEGRAU.get(degrau, ""), "situacao": situacao, "nivel": nivel, "ate": NIVEIS.get(degrau, 0), "traz": traz or []}


def _subida(nomes: dict[str, str], x: dict[str, Any], traz: Any) -> list[dict[str, Any]]:
    """Os degraus por onde já se passou, o de agora, e um véu no lugar do seguinte."""
    ate = DEGRAUS.index(x["degrau"])
    nos = [_no(nomes[d], d, "agora" if i + 1 == ate else "feito", x["nivel"] if i + 1 == ate else NIVEIS[d], traz(d, x["nivel"] if i + 1 == ate else NIVEIS[d])) for i, d in enumerate(DEGRAUS[1:ate + 1])]
    return nos + [_no("", "", "veu")]


def para_ver(e: dict[str, Any], caminho: str) -> dict[str, Any]:
    """As duas árvores, só com o que a pessoa já sabe."""
    if not e:                                            # quem já existia com um caminho pronto
        c = CAMINHOS[caminho]
        return {"pronto": True, "nivel": c.nivel, "degrau": NOME_DO_DEGRAU.get(c.classe, "épica" if c.classe == "epica" else c.classe), "xp": 0.0, "falta": 0.0, "prova": "", "pode_provar": False, "pode_escolher": False,
                "combate": [_no(c.nome, "", "agora", c.nivel, [HABILIDADES[h].id for h in c.habilidades])], "oficio": [], "caminhos": []}
    f = ESTRADAS.get(caminho)
    aprendiz = e["degrau"] == "aprendiz"
    ferramentas = [h for h, n in FERRAMENTAS if not aprendiz or e["nivel"] >= n]
    combate = [_no("Aprendiz", "aprendiz", "agora" if aprendiz else "feito", e["nivel"] if aprendiz else NIVEIS["aprendiz"], ferramentas)]
    combate += [_no("", "", "veu")] if aprendiz else _subida({d: CAMINHOS[caminho].nome for d in DEGRAUS}, e, lambda d, n: [h for g, m, h in f["aprende"] if g == d and m <= n])
    o = e["oficio"]
    teto = NIVEIS[e["degrau"]]
    return {"pronto": False, "nivel": e["nivel"], "degrau": NOME_DO_DEGRAU[e["degrau"]], "xp": round(e["xp"], 1), "falta": CUSTO[e["degrau"]][e["nivel"] - 1] if e["nivel"] < teto else 0.0,
            "prova": e["prova"], "pode_provar": aprendiz and e["nivel"] >= PROVA, "pode_escolher": aprendiz and e["nivel"] >= ESCOLHE,
            "combate": combate, "oficio": _subida(NOME_DO_OFICIO, o, lambda d, n: []) if o else [],
            "caminhos": [{"id": c, "nome": CAMINHOS[c].nome, "dom": CAMINHOS[c].dom, "habilidades": [h for d, n, h in ESTRADAS[c]["aprende"] if (d, n) == ("normal", 1)]} for c in ESTRADAS] if aprendiz else []}
