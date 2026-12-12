"""Níveis dentro da classe e orçamento de atributos.

Premissas do projeto:
  - a árvore é uma só (ver arvore.py); cada classe tem NÍVEIS, e o salto de raridade vem de
    condições secretas ou de missão, nunca de xp;
  - cada nível de uma classe rara vale MUITO mais que o de uma normal: o passo de atributos
    cresce com a raridade e há menos níveis nas raridades altas (cada um é sentido);
  - o orçamento do nível 1 de cada raridade reproduz o multiplicador de poder antigo
    (poder = sqrt(orçamento / 10)), e o topo de uma raridade fica sempre abaixo do nível 1
    da próxima: subir de raridade nunca é perder atributo;
  - ninguém passa do teto da Constituição, e o caminho não decide o orçamento: o híbrido
    ESPALHA o orçamento entre as duas áreas (cada uma fica com ESPALHAMENTO) até a épica; no nó
    lendário a fusão é completa (FUSAO_LENDARIA) e o híbrido fica no nível de quem tem as duas
    lendárias em paralelo. Com 0,72, o total
    do híbrido na porta de cada patamar fica a poucos pontos do total dos pais que o levam até lá
    (a diferença é o preço do compromisso), e ele ganha habilidades que só ele tem. Especialista é mais forte numa área; híbrido, mais versátil;
  - a sorte NÃO faz parte do orçamento: segue sendo a única coisa que mexe nos drops.
Os números são calibração provisória.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from .constituicao import CONSTITUICAO, Constituicao
from .raridade import RARIDADES, indice

BASE = {"normal": 10.0, "incomum": 19.6, "rara": 40.0, "epica": 78.4, "lendaria": 160.0}
PASSO = {"normal": 1.0, "incomum": 2.5, "rara": 5.0, "epica": 12.0, "lendaria": 45.0}
NIVEL_MAX = {"normal": 8, "incomum": 8, "rara": 6, "epica": 5, "lendaria": 5}
ESPALHAMENTO = 0.72   # fatia do orçamento que cada área do híbrido recebe (soma 1,44)
FUSAO_LENDARIA = 1.0  # no nó lendário a fusão é completa: cada área recebe o orçamento INTEIRO. É o bônus
                      # próprio do híbrido: ele é tão difícil de alcançar quanto as duas classes lendárias


def fatia_do_hibrido(raridade: str) -> float:
    """Fatia do orçamento que cada área do híbrido recebe, por patamar."""
    return FUSAO_LENDARIA if raridade == "lendaria" else ESPALHAMENTO
ATRIBUTOS_COMBATE = {"forca": 0.4, "agilidade": 0.3, "vigor": 0.3}
ATRIBUTOS_OFICIO = {"precisao": 0.5, "paciencia": 0.25, "resistencia_ao_calor": 0.25}


def nivel_max(raridade: str) -> int:
    return NIVEL_MAX[raridade]


def orcamento(raridade: str, nivel: int, c: Constituicao = CONSTITUICAO) -> float:
    if not 1 <= nivel <= NIVEL_MAX[raridade]:
        raise ValueError("nível fora do intervalo da raridade")
    return min(c.atributo_orcamento_max, BASE[raridade] + PASSO[raridade] * (nivel - 1))


def poder_de_classe(raridade: str, nivel: int = 1, fator: float = 1.0) -> float:
    """Multiplicador de poder da classe (o que antes era a tabela fixa por raridade)."""
    return math.sqrt(orcamento(raridade, nivel) * fator / 10.0)


def xp_para_subir(raridade: str, nivel: int) -> float:
    """Custo do próximo nível: sobe com o nível e com a raridade (as altas pedem mais jogo)."""
    return 30.0 * nivel * (1.0 + 0.6 * indice(raridade))


def ganhar_xp(reg: Any, p: Any, slot: str, quantidade: float) -> list[int]:
    """Soma xp ao slot ATIVO e devolve os níveis novos. O slot congelado (pai de um híbrido)
    não evolui: todo o progresso passa a ser do nó híbrido. No topo da raridade o xp para."""
    if quantidade <= 0:
        return []
    slot = slot_ativo(p, slot)
    r = reg.raridade_da_classe(p, slot)
    if r is None:
        return []
    novos = []
    p.xp[slot] = p.xp.get(slot, 0.0) + quantidade
    n = p.niveis.get(slot, 1)
    while n < NIVEL_MAX[r] and p.xp[slot] >= xp_para_subir(r, n):
        p.xp[slot] -= xp_para_subir(r, n)
        n += 1
        novos.append(n)
    p.niveis[slot] = n
    if n >= NIVEL_MAX[r]:
        p.xp[slot] = 0.0
    return novos


def slot_ativo(p: Any, slot: str) -> str:
    """Quem tem um híbrido evolui só por ele: os slots de combate e de ofício ficam congelados."""
    return "legado" if "legado" in p.classes and slot in ("combate", "profissao") else slot


def perfil_de_combate(reg: Any, p: Any) -> tuple[str, int, float]:
    """(raridade, nível, fator de espalhamento) da classe que dá o poder de combate."""
    if "legado" in p.classes:
        r = reg.raridade_da_classe(p, "legado")
        return r, p.niveis.get("legado", 1), fatia_do_hibrido(r)
    r = reg.raridade_da_classe(p, "combate") or "normal"
    return r, p.niveis.get("combate", 1), 1.0


def perfil_de_oficio(reg: Any, p: Any) -> tuple[str, int, float]:
    if "legado" in p.classes:
        r = reg.raridade_da_classe(p, "legado")
        return r, p.niveis.get("legado", 1), fatia_do_hibrido(r)
    r = reg.raridade_da_classe(p, "profissao") or "normal"
    return r, p.niveis.get("profissao", 1), 1.0


def atributos(reg: Any, p: Any) -> dict[str, float]:
    """Atributos do personagem (privados: só ele vê). Não inclui sorte."""
    saida: dict[str, float] = {}
    rc, nc, fc = perfil_de_combate(reg, p)
    ro, no, fo = perfil_de_oficio(reg, p)
    tem_combate = "combate" in p.classes or "legado" in p.classes
    tem_oficio = "profissao" in p.classes or "legado" in p.classes
    if tem_combate:
        o = orcamento(rc, nc) * fc
        for k, w in ATRIBUTOS_COMBATE.items():
            saida[k] = round(o * w, 2)
    if tem_oficio:
        o = orcamento(ro, no) * fo
        for k, w in ATRIBUTOS_OFICIO.items():
            saida[k] = round(o * w, 2)
    return saida


def previa_do_hibrido(reg: Any, p: Any, classe_id: str) -> dict[str, Any]:
    """O que o jogador vê ao ser convidado a um híbrido: o próprio estado agora e depois, o
    aviso de que não há volta. NUNCA as condições que levaram à oferta."""
    import copy
    d = reg._def(classe_id)
    depois = copy.copy(p)
    depois.classes = dict(p.classes)
    depois.niveis = dict(p.niveis)
    depois.classes[d.slot] = d.id
    depois.niveis[d.slot] = 1
    return {"classe": reg.descricao_publica(classe_id),
            "aviso": "Sem volta: seus ramos de combate e de ofício ficam congelados e você evolui só por este caminho.",
            "agora": atributos(reg, p), "depois": atributos(reg, depois)}


XP_BASE_DE_ABATE = 3.0
PARTICIPACAO_MINIMA = 0.25   # fração da sua parte justa do dano para valer xp e contadores


def xp_de_abate(perigo: float, patamar: float, poder_do_jogador: float, chefe: bool = False) -> float:
    """XP de um abate. Cai muito quando o monstro está abaixo do jogador (nada de subir de nível
    farmando fracos) e não passa de 1,25x contra monstros acima dele (nada de bônus por suicídio)."""
    from .combate import poder_do_monstro
    razao = poder_do_monstro(perigo, patamar) / max(1e-6, poder_do_jogador)
    return XP_BASE_DE_ABATE * (2.0 if chefe else 1.0) * max(0.05, min(1.25, razao ** 1.5))


def participou(dano_do_membro: float, dano_total: float, n: int) -> bool:
    """Quem não bateu quase nada (carregado por outros) não recebe xp nem contadores."""
    if n <= 1 or dano_total <= 0:
        return True
    return dano_do_membro >= PARTICIPACAO_MINIMA * dano_total / n
