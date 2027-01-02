"""Produção em série: o lote que sai da fila de produção, sem tirar o gesto de quem faz a peça de assinatura.

Regras (docs/modulos/profissao.md, regras 20 a 25):
- O gesto ao vivo ABRE cada raridade (a prova) e faz a peça única. O lote só entrega o que a pessoa já provou saber fazer.
- A maestria é por receita, com uma herança pequena das receitas irmãs da mesma família. Cresce com peças ao vivo e, bem mais
  devagar, com lotes.
- Três degraus por raridade: aberta (provou), crescendo (a chance sobe com a maestria, com retorno decrescente e um teto) e
  dominada (a raridade sai garantida). A dominada só vale para consumível; arma e armadura em lote vão até a rara.
- O material manda no teto: a peça nunca passa da raridade do que a pessoa gastou nem do teto da classe, e material mais rico
  que a raridade sorteada aumenta a chance.
- O lote não vale menos que o ao vivo: o freio é o custo (material e tempo). A nota é a média das últimas peças ao vivo.
- A fila anda com o relógio do mundo e sem a pessoa. O material sai ao começar, volta inteiro se cancelar, e o que ficou
  pronto espera na saída, sem prazo.

Este módulo é puro: não conhece mochila nem servidor. Quem o chama guarda e devolve os itens.
"""

from __future__ import annotations

import math
import random
from typing import Any

from .raridade import RARIDADES

# --- números de equilíbrio (provisórios; tudo aqui, em um lugar só) ---------------------------------------------------------
GANHO_AO_VIVO = 1.0            # maestria por peça feita ao vivo, vezes (0,5 + nota/100)
GANHO_DO_LOTE = 0.05           # maestria por peça tirada de um lote
HERANCA_DA_FAMILIA = 0.25      # quanto da maestria das receitas irmãs conta para uma receita
TETO_DA_CHANCE = (1.0, 0.60, 0.35, 0.18, 0.08)       # por raridade (índice): a chance nunca passa disto, por maior que seja a maestria
ESCALA = (1.0, 3.0, 6.0, 12.0, 24.0)                 # maestria em que a chance chega a 63% do teto
DOMINIO = (0.0, 8.0, 16.0, 32.0, 64.0)               # maestria a partir da qual a raridade sai garantida (só consumível)
BONUS_DO_MATERIAL = 0.15       # por degrau de raridade que o material tem a mais que a peça sorteada
RARIDADE_MAXIMA_DE_EQUIPAMENTO = 2                   # arma e armadura em lote: até a rara
VAGAS_INICIAIS = 1
DIAS_POR_PECA = 1              # dias do mundo por peça (num mundo de teste, 1 dia = segundos; no oficial, 1 hora)
LOTE_MAXIMO = 30
NOTAS_GUARDADAS = 5            # a nota do lote é a média das últimas peças ao vivo

CATEGORIAS = ("consumivel", "equipamento")


class ErroDeSerie(ValueError):
    """A mensagem é para o jogador."""


def nova() -> dict[str, Any]:
    return {"maestria": {}, "provas": {}, "notas": {}, "vagas": VAGAS_INICIAIS, "fila": []}


def _inteiro(x: Any) -> bool:
    return type(x) is int


def _numero(x: Any) -> bool:
    try:
        return type(x) in (int, float) and math.isfinite(x)
    except OverflowError:                       # inteiro maior que qualquer número de máquina
        return False


def _itens_legiveis(grupos: Any, a_partir: int = 0) -> list[tuple[str, str]]:
    """O que ainda dá para devolver de um lote que não passou na conferência."""
    saida: list[tuple[str, str]] = []
    if isinstance(grupos, list):
        for g in grupos[a_partir:]:
            for x in g if isinstance(g, list) else []:
                if isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[0], str) and x[1] in RARIDADES:
                    saida.append((x[0], x[1]))
    return saida


def conferir(s: Any, receitas: Any = None) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    """Um estado de antes, ou torto, vira um estado são. Nada aqui derruba o personagem.
    Devolve também o material dos lotes recusados, para quem chama pôr de volta na mochila: nada se perde em silêncio."""
    base, devolver = nova(), []
    if not isinstance(s, dict):
        return base, devolver
    for k in ("maestria", "provas", "notas"):
        if isinstance(s.get(k), dict):
            for r, v in s[k].items():
                if not isinstance(r, str):
                    continue
                if k == "notas" and isinstance(v, list):
                    base[k][r] = [float(x) for x in v if _numero(x) and 0 <= x <= 100][-NOTAS_GUARDADAS:]
                elif k == "provas" and _inteiro(v) and 0 <= v < len(RARIDADES):
                    base[k][r] = v
                elif k == "maestria" and _numero(v) and v >= 0:
                    base[k][r] = float(v)
    if _inteiro(s.get("vagas")) and 1 <= s["vagas"] <= 8:
        base["vagas"] = s["vagas"]
    for j in s.get("fila", []) if isinstance(s.get("fila"), list) else []:
        if _job_bom(j) and (receitas is None or j["receita"] in receitas):
            base["fila"].append(j)
        elif isinstance(j, dict):
            devolver += _itens_legiveis(j.get("itens"), j["entregues"] if _inteiro(j.get("entregues")) and j["entregues"] > 0 else 0)
    return base, devolver


def _job_bom(j: Any) -> bool:
    try:
        return (isinstance(j, dict) and isinstance(j["receita"], str) and _inteiro(j["pecas"]) and 1 <= j["pecas"] <= LOTE_MAXIMO
                and _inteiro(j["entregues"]) and 0 <= j["entregues"] <= j["pecas"]
                and _inteiro(j["inicio"]) and _inteiro(j["semente"]) and isinstance(j["itens"], list) and len(j["itens"]) == j["pecas"]
                and all(isinstance(g, list) and len(g) >= 1 and all(isinstance(x, list) and len(x) == 2 and isinstance(x[0], str) and x[1] in RARIDADES for x in g)
                        for g in j["itens"])
                and isinstance(j["categoria"], str) and j["categoria"] in CATEGORIAS and _inteiro(j["prova"]) and 0 <= j["prova"] < len(RARIDADES)
                and _numero(j["m"]) and j["m"] >= 0 and _numero(j["nota"]) and 0 <= j["nota"] <= 100
                and _inteiro(j["classe"]) and 0 <= j["classe"] < len(RARIDADES))
    except (KeyError, TypeError):
        return False


def indice(raridade: str) -> int:
    return RARIDADES.index(raridade)


# --- maestria e prova --------------------------------------------------------------------------------------------------------
def registrar_ao_vivo(s: dict[str, Any], receita: str, nota: float, raridade: str, queimou: bool) -> None:
    """Uma peça feita à mão. Lote queimado não prova nada nem ensina nada."""
    if queimou:
        return
    s["maestria"][receita] = round(s["maestria"].get(receita, 0.0) + GANHO_AO_VIVO * (0.5 + max(0.0, min(100.0, nota)) / 100.0), 4)
    s["provas"][receita] = max(s["provas"].get(receita, -1), indice(raridade))
    s["notas"][receita] = [*s["notas"].get(receita, []), float(nota)][-NOTAS_GUARDADAS:]


def prova(s: dict[str, Any], receita: str) -> int:
    """A maior raridade (índice) já feita ao vivo nesta receita; -1 se nunca."""
    return s["provas"].get(receita, -1)


def nota_do_lote(s: dict[str, Any], receita: str) -> float:
    notas = s["notas"].get(receita, [])
    return round(sum(notas) / len(notas), 1) if notas else 0.0


def maestria(s: dict[str, Any], receita: str, irmas: tuple[str, ...] = ()) -> float:
    """A da receita mais um quarto da da irmã em que a pessoa é melhor. Só uma conta: família grande não faz mestre de lugar nenhum."""
    return s["maestria"].get(receita, 0.0) + HERANCA_DA_FAMILIA * max((s["maestria"].get(r, 0.0) for r in irmas if r != receita), default=0.0)


# --- a sorte da peça ---------------------------------------------------------------------------------------------------------
def teto_da_raridade(categoria: str, prova_idx: int, material_idx: int, classe_idx: int) -> int:
    """Até onde a peça pode ir: o que a pessoa provou, o que o material permite e o que a classe alcança."""
    teto = min(prova_idx, material_idx, classe_idx)
    return min(teto, RARIDADE_MAXIMA_DE_EQUIPAMENTO) if categoria == "equipamento" else teto


def chance(k: int, m: float, material_idx: int) -> float:
    """Chance de uma peça subir até a raridade k (índice, de 1 a 4) com maestria m. Cresce com retorno decrescente até o teto."""
    if k <= 0:
        return 1.0
    p = TETO_DA_CHANCE[k] * (1.0 - math.exp(-max(0.0, m) / ESCALA[k]))
    return min(1.0, p * (1.0 + BONUS_DO_MATERIAL * max(0, material_idx - k)))


def piso(categoria: str, m: float, teto: int) -> int:
    """A maior raridade já dominada: sai garantida. Só consumível domina."""
    if categoria != "consumivel":
        return 0
    return max([k for k in range(1, teto + 1) if m >= DOMINIO[k]], default=0)


def sortear(rng: random.Random, categoria: str, m: float, prova_idx: int, material_idx: int, classe_idx: int) -> int:
    teto = teto_da_raridade(categoria, prova_idx, material_idx, classe_idx)
    base = piso(categoria, m, teto)
    for k in range(teto, base, -1):
        if rng.random() < chance(k, m, material_idx):
            return k
    return max(0, base)


def chances(s: dict[str, Any], receita: str, categoria: str, materiais: list[int], classe_idx: int, irmas: tuple[str, ...] = ()) -> list[int]:
    """Em cada cem peças, quantas saem de cada raridade, da mais simples à melhor: a conta exata de `sortear`, na média das peças do lote.
    `materiais`: a raridade (índice) do que cada peça vai gastar. Só vai até onde alguma peça pode chegar: o resto não se mostra."""
    m, aberta, soma = maestria(s, receita, irmas), prova(s, receita), [0.0] * len(RARIDADES)
    if aberta < 0 or not materiais:
        return []
    for material in materiais:
        teto = teto_da_raridade(categoria, aberta, material, classe_idx)
        base, resta = piso(categoria, m, teto), 1.0
        for k in range(teto, base, -1):
            p = chance(k, m, material)
            soma[k] += resta * p
            resta *= 1.0 - p
        soma[max(0, base)] += resta
    partes = [100.0 * x / len(materiais) for x in soma]
    saida = [max(1, int(p)) if p > 0 else 0 for p in partes]                      # o que pode sair nunca aparece como zero
    while sum(saida) != 100:                                                    # o arredondamento fecha em cem
        passo = 1 if sum(saida) < 100 else -1
        i = max((i for i in range(len(saida)) if saida[i] + passo >= 1 and partes[i] > 0), key=lambda i: (partes[i] - saida[i]) * passo)
        saida[i] += passo
    while saida and saida[-1] == 0:
        saida.pop()
    return saida


# --- a fila ------------------------------------------------------------------------------------------------------------------
def iniciar(s: dict[str, Any], receita: str, categoria: str, itens: list[list[tuple[str, str]]], dia: int, semente: int,
            classe_idx: int, irmas: tuple[str, ...] = ()) -> dict[str, Any]:
    """Abre um lote. `itens` tem uma lista de (material, raridade) por peça: o que a pessoa gasta. A conta de mochila é de quem chama."""
    if categoria not in CATEGORIAS:
        raise ErroDeSerie("categoria desconhecida")
    if prova(s, receita) < 0:
        raise ErroDeSerie("faça esta receita com as próprias mãos ao menos uma vez antes de pôr em lote")
    if not 1 <= len(itens) <= LOTE_MAXIMO:
        raise ErroDeSerie(f"um lote tem de 1 a {LOTE_MAXIMO} peças")
    if len(s["fila"]) >= s["vagas"]:
        raise ErroDeSerie("todas as vagas de produção estão ocupadas")
    j = {"receita": receita, "categoria": categoria, "pecas": len(itens), "entregues": 0, "inicio": int(dia), "semente": int(semente),
         "m": round(maestria(s, receita, irmas), 4), "prova": prova(s, receita), "nota": nota_do_lote(s, receita), "classe": int(classe_idx),
         "itens": [[list(x) for x in g] for g in itens]}
    s["fila"].append(j)
    return j


def feitas(j: dict[str, Any], dia: int) -> int:
    """Peças prontas. Nunca menos que as já retiradas, mesmo que o relógio do mundo tenha voltado atrás."""
    return max(j["entregues"], min(j["pecas"], (int(dia) - j["inicio"]) // DIAS_POR_PECA))


def reancorar(s: dict[str, Any], dia: int) -> None:
    """Mundo refeito ou foto antiga: o lote que começaria no futuro passa a contar do dia de hoje, sem perder o que já foi retirado."""
    for j in s["fila"]:
        if j["inicio"] > dia:
            j["inicio"] = int(dia) - j["entregues"] * DIAS_POR_PECA


def peca(j: dict[str, Any], i: int) -> dict[str, Any]:
    """A peça de número i do lote. Só depende do lote: abrir e fechar o jogo, ou olhar duas vezes, dá a mesma peça."""
    rng = random.Random(j["semente"] * 1009 + i)
    material = min(indice(r) for _, r in j["itens"][i])
    k = sortear(rng, j["categoria"], j["m"], j["prova"], material, j["classe"])
    return {"receita": j["receita"], "raridade": RARIDADES[k], "nota": j["nota"], "queimou": False, "em_serie": True}


def prontas(j: dict[str, Any], dia: int) -> list[dict[str, Any]]:
    """As peças prontas e ainda não retiradas."""
    return [peca(j, i) for i in range(j["entregues"], feitas(j, dia))]


def retirar(s: dict[str, Any], j: dict[str, Any], dia: int, espaco: int) -> list[dict[str, Any]]:
    """Tira até `espaco` peças prontas, ensina um pouco à pessoa e fecha o lote quando acaba."""
    saiu = prontas(j, dia)[:max(0, espaco)]
    j["entregues"] += len(saiu)
    s["maestria"][j["receita"]] = round(s["maestria"].get(j["receita"], 0.0) + GANHO_DO_LOTE * len(saiu), 4)
    if j["entregues"] >= j["pecas"]:
        s["fila"].remove(j)
    return saiu


def cancelar(s: dict[str, Any], j: dict[str, Any], dia: int) -> list[tuple[str, str]]:
    """Fecha o lote: o que já está pronto fica para retirar, e o material do que não começou volta inteiro."""
    pronto = feitas(j, dia)
    volta = [tuple(x) for g in j["itens"][pronto:] for x in g]
    j["itens"], j["pecas"] = j["itens"][:pronto], pronto
    if j["entregues"] >= j["pecas"]:
        s["fila"].remove(j)
    return volta
