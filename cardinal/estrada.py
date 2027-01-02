"""A estrada: como alguém que acorda sem nada vira alguma coisa. Duas árvores lado a lado, a de combate e a de ofício.

Todos acordam como Aprendiz (decisão do autor, 18/12/2026). O nível sobe por viver; a raridade, só por condição que ninguém conta.
  aprendiz   níveis 1 a 8. Ganha três ferramentas, abre o ofício com a primeira lâmina, prova os caminhos no nível 6 e escolhe um no 8.
  normal     a primeira classe, ainda COMUM: escolher um caminho não é subir de raridade.
  incomum, rara    vêm quando a pessoa já é aquilo, e o nível recomeça. Subir nunca tira força: cada degrau começa acima do fim do outro.
Quem já existia com um caminho pronto continua como estava: a estrada dele é um dicionário vazio.
  híbrido    quando as duas árvores foram longe e viveram juntas, ele se oferece. É escolha, e sem volta: as duas param, e uma só cresce no
             lugar. Cada uma deixa uma HERANÇA fixa, que é um jeito de jogar e nunca mais força (decisão do autor, 18/12/2026).
As condições e as frases moram em mundos/<mundo>/estrada.json. Nada daqui diz a ninguém o que falta para a raridade seguinte.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from .raridade import NA_TELA
from . import acervo, atributos
from .caminhos import CAMINHOS
from .combate import Arma, bonus_da_arma
from .habilidades import HABILIDADES, Habilidade
from .progressao import ESPALHAMENTO

DEGRAUS = ("aprendiz", "normal", "incomum", "rara")
NIVEIS = {"aprendiz": 8, "normal": 8, "incomum": 8, "rara": 6}
PROVA, ESCOLHE = 6, 8
# força do degrau: (no nível 1, a cada nível). Incomum e rara são as de progressao.py; o comum foi dividido entre o Aprendiz e a primeira classe
FORCA = {"aprendiz": (10.0, 0.5), "normal": (14.0, 0.7), "incomum": (19.6, 2.5), "rara": (40.0, 5.0)}
RITMO_DO_NORMAL = 2.0       # o custo do degrau Normal é a tabela base vezes isto (decisão do autor, 20/12/2026: "um pouco mais", desde que haja o que fazer até lá; sobe de novo quando os anéis 2 e 3 existirem)
CUSTO = {"aprendiz": (4.0, 8.0, 14.0, 20.0, 28.0, 36.0, 45.0), "normal": tuple(round(x * RITMO_DO_NORMAL, 1) for x in (16.0, 20.0, 24.0, 30.0, 36.0, 42.0, 48.0)),
         "incomum": (20.0, 24.0, 28.0, 33.0, 38.0, 44.0, 50.0), "rara": (60.0, 75.0, 90.0, 110.0, 130.0)}
FERRAMENTAS = (("golpe_firme", 1), ("guarda", 2), ("folego", 3), ("passo_para_o_lado", 5))
ARMA = {"aprendiz": Arma("normal", 50.0), "normal": Arma("normal", 50.0), "incomum": Arma("incomum", 57.0)}      # na rara, a da ficha do caminho
ANDAR_DO_DEGRAU = {"incomum": 2, "rara": 3}      # a subida espera o Andar: a condição vale a qualquer hora, o degrau só vem quando ele abre (decisão do autor, 20/12/2026)
JEITO_NO = 7                                      # no nível 7 do degrau Normal se escolhe um de dois jeitos de jogar
MAESTRIA = ((40.0, "Mão calejada"), (120.0, "Mão de confiança"), (260.0, "Mão de mestre"))      # no topo do degrau a experiência não se perde: vira maestria, só título
POR_PASSO, POR_PEDIDO = 3.0, 2.0                  # experiência de um passo da jornada e de um pedido cumprido
OFICIO = "ferreiro"
OFICIO_PEDE = {"incomum": {"forjou_boa": 12}, "rara": {"forjou_excelente": 20, "forjou_boa": 40}}
BOA, EXCELENTE = 60, 80
FICHA = ("papel", "luta", "so", "grupo", "atencao")      # o que a pessoa lê antes de escolher a classe: claro, sem poesia
NOME_DO_DEGRAU = {"aprendiz": "aprendiz", "normal": "comum", "incomum": "incomum", "rara": "rara"}
NOME_DO_OFICIO = {"normal": "Ferreiro", "incomum": "Ferreiro", "rara": "Mestre Ferreiro"}


class ErroDaEstrada(ValueError):
    """A mensagem é para quem joga."""


def conferir(xs: Any) -> dict[str, dict[str, Any]]:
    out = {}
    for x in acervo.fichas(xs, "caminho da estrada", {"golpe_firme": bool, "ficha": dict, "aprende": list, "jeitos": list, "pede": dict, "escolheu": str, "sobe": dict}, ()):
        quem = f"estrada {x['id']!r}"
        if set(x["ficha"]) != set(FICHA) or not all(isinstance(t, str) and t for t in x["ficha"].values()):
            raise acervo.ErroNoAcervo(f"{quem}: a ficha da tela de escolha tem {', '.join(FICHA)}")
        if sem := [h for d, _, h in x["aprende"] if d == "normal" and h in HABILIDADES and not HABILIDADES[h].faz] + [h for h in x["jeitos"] if h in HABILIDADES and not HABILIDADES[h].faz]:
            raise acervo.ErroNoAcervo(f"{quem}: falta dizer o que faz {', '.join(sem)} (campo `faz` em habilidades.json)")
        if x["id"] not in CAMINHOS or set(x["pede"]) != {"incomum", "rara"} or set(x["sobe"]) != {"incomum", "rara"}:
            raise acervo.ErroNoAcervo(f"{quem}: caminho ou degrau desconhecido")
        for d, n, h in x["aprende"]:
            if d not in DEGRAUS[1:] or not 1 <= n <= NIVEIS[d] or h not in HABILIDADES:
                raise acervo.ErroNoAcervo(f"{quem}: não dá para aprender {h!r} ali")
        if len(set(x["jeitos"])) != 2 or any(h not in HABILIDADES or HABILIDADES[h].jeito is None for h in x["jeitos"]):
            raise acervo.ErroNoAcervo(f"{quem}: o nível 7 é a escolha entre dois jeitos diferentes")
        if {h for _, _, h in x["aprende"]} | {"golpe_firme"} < set(CAMINHOS[x["id"]].habilidades):
            raise acervo.ErroNoAcervo(f"{quem}: a estrada não chega a tudo o que o caminho sabe")
        out[x["id"]] = x
    return out


ESTRADAS = conferir(acervo.ler("estrada"))


def conferir_hibridos(xs: Any) -> dict[str, dict[str, Any]]:
    out = {}
    for x in acervo.fichas(xs, "híbrido", {"nome": str, "combate": str, "oficio": str, "pede": dict, "aprende": list, "herancas": list, "chama": str, "preco": str, "virou": str}, ()):
        quem = f"híbrido {x['id']!r}"
        if x["id"] not in CAMINHOS or x["id"] in ESTRADAS or x["combate"] not in ESTRADAS or x["oficio"] != OFICIO:
            raise acervo.ErroNoAcervo(f"{quem}: nasce de árvores que não existem")
        if sorted(h["de"] for h in x["herancas"]) != ["combate", "oficio"]:
            raise acervo.ErroNoAcervo(f"{quem}: guarda uma herança de cada árvore, nem mais nem menos")
        if any(not 1 <= n <= NIVEIS["rara"] or h not in HABILIDADES for n, h in x["aprende"]):
            raise acervo.ErroNoAcervo(f"{quem}: não dá para aprender isso ali")
        out[x["id"]] = x
    return out


HIBRIDOS = conferir_hibridos(acervo.ler("hibridos"))
TOPO_DO_HIBRIDO = ESPALHAMENTO * (FORCA["rara"][0] + FORCA["rara"][1] * (NIVEIS["rara"] - 1))      # a fatia de cada área, como na simulação


def nova() -> dict[str, Any]:
    return {"degrau": "aprendiz", "nivel": 1, "xp": 0.0, "prova": "", "contas": {}, "oficio": {}, "convite": "", "hibrido": {}, "jeito": "", "maestria": 0.0, "atributos": atributos.novos()}


def forca(degrau: str, nivel: int) -> float:
    base, passo = FORCA[degrau]
    return base + passo * (nivel - 1)


def arma(e: dict[str, Any], caminho: str) -> Arma:
    if e.get("hibrido"):
        return CAMINHOS[HIBRIDOS[e["hibrido"]["id"]]["combate"]].arma          # a mesma de quem seguiu só a espada
    return ARMA.get(e["degrau"]) or CAMINHOS[caminho].arma


def forca_do_hibrido(h: dict[str, Any]) -> float:
    """Da força com que entrou até o topo dele, por igual. O topo fica abaixo do de quem seguiu só a espada."""
    return h["entrou"] + (max(h["entrou"], TOPO_DO_HIBRIDO) - h["entrou"]) * (h["nivel"] - 1) / (NIVEIS["rara"] - 1)


def heranca(e: dict[str, Any]) -> tuple[str, ...]:
    return tuple(x["id"] for x in HIBRIDOS[e["hibrido"]["id"]]["herancas"]) if e and e.get("hibrido") else ()


def poder(e: dict[str, Any], caminho: str) -> float:
    if e.get("hibrido"):
        return math.sqrt(forca_do_hibrido(e["hibrido"]) / 10.0) * bonus_da_arma(arma(e, caminho))
    return math.sqrt(forca(e["degrau"], e["nivel"]) / 10.0) * bonus_da_arma(arma(e, caminho))


def habilidades(e: dict[str, Any], caminho: str) -> tuple[Habilidade, ...]:
    """O que a pessoa sabe agora, na ordem da barra. Quem prova um caminho sabe o primeiro nível dele."""
    if hib := e.get("hibrido"):                          # tudo o que o guerreiro sabia, o que as duas fizeram juntas, e as ferramentas
        x = HIBRIDOS[hib["id"]]
        antes = [h for h in habilidades({**e, "hibrido": {}}, x["combate"])]
        novas = [HABILIDADES[h] for n, h in x["aprende"] if n <= hib["nivel"]]
        ferramentas = {h for h, _ in FERRAMENTAS[1:]}
        return tuple([h for h in antes if h.id not in ferramentas] + novas + [h for h in antes if h.id in ferramentas])
    onde = (DEGRAUS.index(e["degrau"]), e["nivel"])
    f = ESTRADAS.get(caminho)
    dele = [h for d, n, h in f["aprende"] if (DEGRAUS.index(d), n) <= (onde if onde[0] else (1, 1))] if f else []
    if f and e.get("jeito") in f["jeitos"] and _tem_jeito(e):
        dele.append(e["jeito"])                          # passiva: não vai à barra, vale o tempo todo
    minhas = [h for h, n in FERRAMENTAS if (onde[0] or e["nivel"] >= n) and (h != "golpe_firme" or f is None or f["golpe_firme"])]
    return tuple(HABILIDADES[h] for h in dict.fromkeys([*minhas[:1], *dele, *minhas[1:]] if "golpe_firme" in minhas else [*dele, *minhas]))


def _tem_jeito(e: dict[str, Any]) -> bool:
    return e["degrau"] not in ("aprendiz", "normal") or (e["degrau"] == "normal" and e["nivel"] >= JEITO_NO)


def escolher_jeito(e: dict[str, Any], caminho: str, jeito: str) -> dict[str, Any]:
    """No nível 7 do Normal: um jeito de jogar, que troca uma coisa por outra e nunca soma força. Pode trocar de ideia, sem custo."""
    if not e or e.get("hibrido") or e["degrau"] == "aprendiz" or caminho not in ESTRADAS or not _tem_jeito(e):
        raise ErroDaEstrada("ainda não é hora de escolher um jeito")
    if jeito not in ESTRADAS[caminho]["jeitos"]:
        raise ErroDaEstrada("esse jeito não é da sua classe")
    e["jeito"] = jeito
    h = HABILIDADES[jeito]
    return {"titulo": h.nome, "texto": h.texto, "aprendeu": [h.nome]}


def teto_do_oficio(e: dict[str, Any]) -> str:
    hib = e.get("hibrido")
    return "rara" if hib and hib["nivel"] >= 4 else e["oficio"].get("degrau", "normal")


def rotulo(e: dict[str, Any], caminho: str) -> str:
    """Como as contagens sem nome chamam esta pessoa: quem só prova um caminho ainda é aprendiz, e um mago comum não é um mago raro."""
    return caminho if not e else f"{caminho}.hibrido" if e.get("hibrido") else "aprendiz" if e["degrau"] == "aprendiz" else f"{caminho}.{e['degrau']}"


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


def pontos_do_proximo(e: dict[str, Any]) -> int:
    """Quantos pontos de atributo o próximo nível traz: nenhum no topo, nem na fusão enquanto ela repete níveis que a pessoa já viveu."""
    x = (e.get("hibrido") or e) if e else None
    if x is None or x["nivel"] >= NIVEIS["rara" if e.get("hibrido") else e["degrau"]]:
        return 0
    depois = {**e, "hibrido": {**x, "nivel": x["nivel"] + 1}} if e.get("hibrido") else {**e, "nivel": x["nivel"] + 1}
    return atributos.total(depois) - atributos.total(e)


def _virar(x: dict[str, Any], degrau: str) -> None:
    if "atributos" in x:                             # o ofício também sobe por aqui, e não tem pontos
        atributos.guardar(x)
    x["degrau"], x["nivel"], x["xp"] = degrau, 1, 0.0


def _maestria(e: dict[str, Any], quanto: float) -> list[dict[str, Any]]:
    antes = e.get("maestria", 0.0)
    e["maestria"] = round(antes + quanto, 3)
    return [{"titulo": nome, "texto": "O que sobrou da estrada virou costume.", "aprendeu": []} for marco, nome in MAESTRIA if antes < marco <= e["maestria"]]


def ganhar(e: dict[str, Any], caminho: str, quanto: float, andar: Optional[int] = None) -> list[dict[str, Any]]:
    """Experiência de viver. Devolve o que mudou: {titulo, texto, aprendeu}. `andar` é o último Andar aberto: sem ele, nada espera."""
    if not e:
        return []
    if e["prova"]:
        caminho = "aprendiz"
    sabia, mudou, tinha = {h.id for h in habilidades(e, caminho)}, [], atributos.total(e)
    if hib := e.get("hibrido"):
        if quanto > 0 and _encher(hib, quanto):
            mudou.append({"titulo": f"{HIBRIDOS[hib['id']]['nome']}, nível {hib['nivel']}", "texto": "As duas mãos aprenderam a mesma coisa.", "aprendeu": [h.nome for h in habilidades(e, caminho) if h.id not in sabia], "pontos": atributos.ganhos(tinha, e)})
        return mudou
    if quanto > 0 and e["degrau"] != "aprendiz" and e["nivel"] >= NIVEIS[e["degrau"]]:
        mudou += _maestria(e, quanto)
    elif quanto > 0 and _encher(e, quanto):
        mudou.append({"titulo": f"Nível {e['nivel']}", "texto": _do_nivel(e)})
    d = DEGRAUS.index(e["degrau"])
    if 0 < d < len(DEGRAUS) - 1 and caminho in ESTRADAS and (andar is None or andar >= ANDAR_DO_DEGRAU[DEGRAUS[d + 1]]) and _cumpre(e, ESTRADAS[caminho]["pede"][DEGRAUS[d + 1]]):
        _virar(e, DEGRAUS[d + 1])
        mudou.append({"titulo": f"{CAMINHOS[caminho].nome}: {NA_TELA[e['degrau']]}", "texto": ESTRADAS[caminho]["sobe"][e["degrau"]]})
    for m in mudou[-1:]:
        m["aprendeu"] = [h.nome for h in habilidades(e, caminho) if h.id not in sabia]
        if pontos := atributos.ganhos(tinha, e):
            m["pontos"] = pontos
    return mudou + _convidar(e, caminho)


def _convidar(e: dict[str, Any], caminho: str) -> list[dict[str, Any]]:
    """As duas árvores se encontram quando ambas já são incomuns e viveram juntas. Ele se oferece uma vez, e fica esperando."""
    if e.get("convite") or e.get("hibrido") or min(DEGRAUS.index(e["degrau"]), DEGRAUS.index(e["oficio"].get("degrau", "aprendiz"))) < DEGRAUS.index("incomum"):
        return []
    x = next((x for x in HIBRIDOS.values() if (x["combate"], x["oficio"]) == (caminho, e["oficio"]["id"]) and _cumpre(e, x["pede"])), None)
    if x is None:
        return []
    e["convite"] = x["id"]
    return [{"titulo": "As duas árvores se tocaram", "texto": x["chama"], "aprendeu": []}]


def fundir(e: dict[str, Any], qual: str) -> dict[str, Any]:
    """Sem volta. Quem chama já mostrou o preço."""
    if not e or e.get("hibrido") or not e.get("convite") or e["convite"] != qual:
        raise ErroDaEstrada("as suas árvores não pediram isso")
    x, tinha = HIBRIDOS[qual], atributos.total(e)
    e["hibrido"] = {"id": qual, "degrau": "rara", "nivel": 1, "xp": 0.0, "entrou": min(TOPO_DO_HIBRIDO, forca(e["degrau"], e["nivel"]))}       # quem já era raro perde um pouco, e isso é dito antes
    e["convite"] = ""
    return {"pontos": atributos.ganhos(tinha, e), "titulo": x["nome"], "texto": x["virou"], "aprendeu": [HABILIDADES[h].nome for n, h in x["aprende"] if n == 1] + [h["nome"] for h in x["herancas"]]}


def _do_nivel(e: dict[str, Any]) -> str:
    if e["degrau"] != "aprendiz":
        return "A mão está mais certa do que ontem."
    return {PROVA: "Na estrada há quem empreste o cajado, o arco, o sino. Abra as suas árvores (T) e prove uma classe.",
            ESCOLHE: "Você já não é só alguém que acordou na estrada. Abra as suas árvores (T) e escolha."}.get(e["nivel"], "Um pouco menos perdido.")


def forjou(e: dict[str, Any], nota: float, trincou: bool) -> list[dict[str, Any]]:
    """A primeira peça inteira abre o ofício. Depois dela, cada uma ensina conforme a nota."""
    if not e or trincou:
        return []
    contar(e, "forjou_boa", int(nota >= BOA))
    contar(e, "forjou_excelente", int(nota >= EXCELENTE))
    o = e["oficio"]
    if e.get("hibrido"):
        return ganhar(e, e["hibrido"]["id"], nota / 12.0)          # a árvore é uma só: a forja também a faz crescer
    if not o:
        e["oficio"] = {"id": OFICIO, "degrau": "normal", "nivel": 1, "xp": 0.0}
        return [{"titulo": "Um ofício: Ferreiro", "texto": "O fogo da oficina aprendeu o seu nome. Agora há duas árvores crescendo em você.", "aprendeu": []}]
    mudou = []
    if _encher(o, nota / 12.0):
        mudou.append({"titulo": f"Ferreiro, nível {o['nivel']}", "texto": "O martelo pesa menos. Ou o braço é outro.", "aprendeu": []})
    d = DEGRAUS.index(o["degrau"])
    if d < len(DEGRAUS) - 1 and _cumpre(e, OFICIO_PEDE[DEGRAUS[d + 1]]):
        _virar(o, DEGRAUS[d + 1])
        mudou.append({"titulo": f"{NOME_DO_OFICIO[o['degrau']]}: {NA_TELA[o['degrau']]}", "texto": "O metal bom já não se recusa a você.", "aprendeu": []})
    return mudou


def provar(e: dict[str, Any], caminho: str) -> None:
    """Andar com a arma de outro caminho, com a força que já se tem. `aprendiz` devolve o que foi emprestado."""
    if not e or e["degrau"] != "aprendiz":
        raise ErroDaEstrada("a sua classe já foi escolhida")
    if e["nivel"] < PROVA:
        raise ErroDaEstrada("ninguém empresta uma arma a quem chegou ontem")
    if caminho != "aprendiz" and caminho not in ESTRADAS:
        raise ErroDaEstrada("essa classe não se prova")
    e["prova"] = "" if caminho == "aprendiz" else caminho


def escolher(e: dict[str, Any], caminho: str) -> dict[str, Any]:
    if not e or e["degrau"] != "aprendiz":
        raise ErroDaEstrada("a sua classe já foi escolhida")
    if e["nivel"] < ESCOLHE:
        raise ErroDaEstrada("ainda é cedo para escolher")
    if caminho not in ESTRADAS:
        raise ErroDaEstrada("essa classe não se escolhe aqui")
    e["prova"], e["contas"] = "", {k: v for k, v in e["contas"].items() if k.startswith("forjou")}        # o que conta para a classe se vive nela
    tinha = atributos.total(e)
    _virar(e, "normal")
    atributos.devolver(e)                            # quem tinha posto tudo em Força e virou Mago não estragou o personagem
    return {"pontos": {**atributos.ganhos(tinha, e), "tinha": tinha, "principal": atributos.NOMES[atributos.principal(e, caminho)]}, "titulo": f"{CAMINHOS[caminho].nome}, comum", "texto": ESTRADAS[caminho]["escolheu"], "aprendeu": [HABILIDADES[h].nome for d, n, h in ESTRADAS[caminho]["aprende"] if (d, n) == ("normal", 1)]}


def proximo(e: dict[str, Any], caminho: str) -> Optional[dict[str, Any]]:
    """O próximo prêmio da subida, para a pessoa saber por que lutar mais um pouco. Nada quando o degrau já deu tudo o que tinha.

    O nível pode ser o de agora: é uma escolha que está à espera dela."""
    if hib := e.get("hibrido"):
        vem = [(n, HABILIDADES[h].nome) for n, h in HIBRIDOS[hib["id"]]["aprende"] if n > hib["nivel"]]
    elif e["degrau"] == "aprendiz":
        vem = [(n, HABILIDADES[h].nome) for h, n in FERRAMENTAS if n > e["nivel"]] + [(ESCOLHE, "Escolher a sua classe")]
        if not e["prova"] and e["nivel"] <= PROVA:
            vem.append((PROVA, "Provar uma classe"))
    else:
        vem = [(n, HABILIDADES[h].nome) for d, n, h in ESTRADAS.get(caminho, {"aprende": ()})["aprende"] if d == e["degrau"] and n > e["nivel"]]
        if e["degrau"] == "normal" and caminho in ESTRADAS and not e.get("jeito"):
            vem.append((JEITO_NO, "Escolher o seu jeito de lutar"))
    if not vem:
        return None
    nivel, nome = min(vem, key=lambda x: x[0])
    return {"nivel": nivel, "nome": nome}


def resumo(e: dict[str, Any], caminho: str) -> dict[str, Any]:
    """Para a moldura da pessoa, a cada instante: pouco e barato."""
    if not e:
        return {}
    if hib := e.get("hibrido"):
        falta = CUSTO["rara"][hib["nivel"] - 1] if hib["nivel"] < NIVEIS["rara"] else 0.0
        return {"degrau": HIBRIDOS[hib["id"]]["nome"], "raridade": "rara", "nivel": hib["nivel"], "parte": round(hib["xp"] / falta, 3) if falta else 1.0, "proximo": proximo(e, caminho), "pontos": atributos.livres(e)}
    custo = CUSTO[e["degrau"]][e["nivel"] - 1] if e["nivel"] < NIVEIS[e["degrau"]] else 0.0
    return {"degrau": "Aprendiz" if e["degrau"] == "aprendiz" else f"{CAMINHOS[caminho].nome} · {NA_TELA[e['degrau']]}", "raridade": "" if e["degrau"] == "aprendiz" else e["degrau"], "nivel": e["nivel"], "parte": round(e["xp"] / custo, 3) if custo else 1.0, "proximo": proximo(e, caminho), "pontos": atributos.livres(e)}


def _no(nome: str, degrau: str, situacao: str, nivel: int = 0, traz: Optional[list[str]] = None) -> dict[str, Any]:
    return {"nome": nome, "degrau": NOME_DO_DEGRAU.get(degrau, ""), "situacao": situacao, "raridade": degrau if degrau in NOME_DO_DEGRAU and degrau != "aprendiz" else "", "nivel": nivel, "ate": NIVEIS.get(degrau, 0), "traz": traz or []}


def _subida(nomes: dict[str, str], x: dict[str, Any], traz: Any) -> list[dict[str, Any]]:
    """Os degraus por onde já se passou, o de agora, e um véu no lugar do seguinte."""
    ate = DEGRAUS.index(x["degrau"])
    nos = [_no(nomes[d], d, "agora" if i + 1 == ate else "feito", x["nivel"] if i + 1 == ate else NIVEIS[d], traz(d, x["nivel"] if i + 1 == ate else NIVEIS[d])) for i, d in enumerate(DEGRAUS[1:ate + 1])]
    return nos + [_no("", "", "veu")]


def _para_escolher(e: dict[str, Any], c: str) -> dict[str, Any]:
    """Uma classe na tela da escolha: como ela luta, o que se aprende até o fim do comum e o que muda para quem a escolher.
    As habilidades aparecem todas (decisão do autor, 31/12/2026): é escolha sem volta, e ninguém escolhe bem no escuro. O véu fica nos degraus seguintes."""
    f, k = ESTRADAS[c], CAMINHOS[c]
    aprende = [{"nivel": n, "id": h, "nome": HABILIDADES[h].nome, "faz": HABILIDADES[h].faz} for d, n, h in f["aprende"] if d == "normal"]
    jeitos = " ".join(f"{HABILIDADES[h].nome.removeprefix('Jeito: ')}: {HABILIDADES[h].faz}." for h in f["jeitos"])
    aprende.append({"nivel": JEITO_NO, "id": "", "nome": "O seu jeito", "faz": "Você escolhe um, e pode trocar quando quiser. " + jeitos})
    da_espada, dela = k.na_mao == "espada", atributos.principal({}, c)
    tem, mais = atributos.total(e), atributos.POR_NIVEL["normal"]
    return {"id": c, "nome": k.nome, "dom": k.dom, "habilidades": [h for d, n, h in f["aprende"] if (d, n) == ("normal", 1)], **f["ficha"],
            "na_mao": k.na_mao, "alcance": k.toque.alcance if k.toque else 0.0, "aprende": sorted(aprende, key=lambda x: x["nivel"]),
            "arma": "A mesma de hoje. A espada que você forjou continua valendo." if da_espada else f"Você recebe um {k.na_mao} comum e pode forjar um melhor. As espadas ficam guardadas, para vender ou dar.",
            "atributo": atributos.NOMES[dela], "atributo_faz": atributos.do_principal(dela, c),
            "nivel": f"Os seus {tem} pontos de atributo voltam livres, com mais {mais}, para você distribuir de novo." if e["nivel"] >= ESCOLHE else "Os pontos de atributo que você ganhar até lá voltam livres, para distribuir de novo.",
            "fica": "Golpe Firme, Guarda, Fôlego e Passo para o Lado." if f["golpe_firme"] else "Guarda, Fôlego e Passo para o Lado. O Golpe Firme é da espada e fica para trás."}


def para_ver(e: dict[str, Any], caminho: str) -> dict[str, Any]:
    """As duas árvores, só com o que a pessoa já sabe."""
    if not e:                                            # quem já existia com um caminho pronto
        c = CAMINHOS[caminho]
        return {"pronto": True, "nivel": c.nivel, "degrau": NOME_DO_DEGRAU.get(c.classe, "épica" if c.classe == "epica" else c.classe), "xp": 0.0, "falta": 0.0, "prova": "", "pode_provar": False, "pode_escolher": False,
                "combate": [_no(c.nome, "", "agora", c.nivel, [HABILIDADES[h].id for h in c.habilidades])], "oficio": [], "caminhos": []}
    hib = e.get("hibrido")
    if hib:
        antes = para_ver({**e, "hibrido": {}, "convite": ""}, HIBRIDOS[hib["id"]]["combate"])
        x, custo = HIBRIDOS[hib["id"]], CUSTO["rara"]
        paradas = {k: [{**n, "situacao": "feito"} for n in antes[k] if n["situacao"] != "veu"] for k in ("combate", "oficio")}
        return {**antes, **paradas, "nivel": hib["nivel"], "degrau": "híbrido", "xp": round(hib["xp"], 1), "falta": custo[hib["nivel"] - 1] if hib["nivel"] < NIVEIS["rara"] else 0.0,
                "hibrido": [_no(x["nome"], "rara", "agora", hib["nivel"], [h for n, h in x["aprende"] if n <= hib["nivel"]]), _no("", "", "veu")], "herancas": x["herancas"]}
    f = ESTRADAS.get(caminho)
    aprendiz = e["degrau"] == "aprendiz"
    ferramentas = [h for h, n in FERRAMENTAS if not aprendiz or e["nivel"] >= n]
    combate = [_no("Aprendiz", "aprendiz", "agora" if aprendiz else "feito", e["nivel"] if aprendiz else NIVEIS["aprendiz"], ferramentas)]
    combate += [_no("", "", "veu")] if aprendiz else _subida({d: CAMINHOS[caminho].nome for d in DEGRAUS}, e, lambda d, n: [h for g, m, h in f["aprende"] if g == d and m <= n])
    o = e["oficio"]
    teto = NIVEIS[e["degrau"]]
    return {"pronto": False, "nivel": e["nivel"], "degrau": NOME_DO_DEGRAU[e["degrau"]], "xp": round(e["xp"], 1), "falta": CUSTO[e["degrau"]][e["nivel"] - 1] if e["nivel"] < teto else 0.0,
            "prova": e["prova"], "pode_provar": aprendiz and e["nivel"] >= PROVA, "pode_escolher": aprendiz and e["nivel"] >= ESCOLHE,
            "jeitos": [{"id": h, "nome": HABILIDADES[h].nome, "texto": HABILIDADES[h].texto} for h in f["jeitos"]] if f and _tem_jeito(e) else [], "jeito": e.get("jeito", ""),
            "maestria": round(e.get("maestria", 0.0), 1), "titulo": next((n for m, n in reversed(MAESTRIA) if e.get("maestria", 0.0) >= m), ""),
            **({"convite": {k: HIBRIDOS[e["convite"]][k] for k in ("id", "nome", "chama", "preco", "herancas")}} if e.get("convite") else {}),
            "combate": combate, "oficio": _subida(NOME_DO_OFICIO, o, lambda d, n: []) if o else [],
            "caminhos": [_para_escolher(e, c) for c in ESTRADAS] if aprendiz else []}
