"""O que todo ofício por gestos tem em comum: conferir o que o cliente manda, medir um ritmo, dar nome à nota.

A forja e a alquimia seguem o mesmo molde (docs/modulos/profissao.md): o cliente manda o que a mão fez, com o relógio dele; o
servidor confere o que é possível, reproduz a sessão do zero e dá a nota. Aqui mora só o que não depende de ferro nem de frasco.
Quem tem física própria (fogo, moagem, têmpera) a mantém no seu pacote.
"""

from __future__ import annotations

import math
from typing import Any

# nota (0..100) -> nome da qualidade. A qualidade vem da mão, a raridade vem de outro lugar (profissao.md, regra 2).
TIERS = ((85.0, "Mestre"), (72.0, "Ótima"), (55.0, "Boa"), (35.0, "Simples"), (0.0, "Refugo"))
MAX_TOQUES = 600
PAUSA_MAXIMA = 1.5     # s: entre dois toques, mais do que isto é parar; o tempo parado não é trabalho


class ErroDeProtocoloDeOficio(Exception):
    """Entrada malformada ou impossível. Cada ofício tem o seu filho desta classe, para o servidor saber de quem veio."""


def limitar(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def qualidade_da_nota(nota: float) -> str:
    return next(nome for limite, nome in TIERS if nota >= limite)


def dita(qualidade: str) -> str:
    """A qualidade como se diz hoje. Peça salva antes de 01/01/2027 guarda "Rara" ou "Comum", que se confundiam com a raridade; a peça não muda, só a palavra na tela."""
    return {"Rara": "Ótima", "Comum": "Simples"}.get(qualidade, qualidade)


def numero(v: Any, nome: str, erro: type[Exception] = ErroDeProtocoloDeOficio) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise erro(f"{nome} inválido")
    try:
        x = float(v)
    except OverflowError:                       # um inteiro que não cabe em número de máquina
        raise erro(f"{nome} inválido") from None
    if not math.isfinite(x):
        raise erro(f"{nome} inválido")
    return x


def tempo(v: Any, limite: float, erro: type[Exception] = ErroDeProtocoloDeOficio, nome: str = "t") -> float:
    t = numero(v, nome, erro)
    if not 0.0 <= t <= limite:
        raise erro("tempo fora da sessão")
    return t


def ritmo_dos_toques(toques: Any, limite: float, erro: type[Exception] = ErroDeProtocoloDeOficio, oque: str = "toques") -> tuple[float, float]:
    """Alternar esquerda e direita num ritmo regular, no teclado ou com o mouse cruzando o meio da tela.
    Devolve (segundos de trabalho, precisão 0..1). Quem mede é o servidor: o cliente só diz quando e para que lado."""
    if not isinstance(toques, list) or not 2 <= len(toques) <= MAX_TOQUES:
        raise erro(f"{oque} malformados")
    ts, lados = [], []
    for q in toques:
        if not isinstance(q, (list, tuple)) or len(q) != 2 or q[1] not in (-1, 1) or isinstance(q[1], bool):
            raise erro(f"{oque}: toque malformado")
        t = tempo(q[0], limite, erro)
        if ts and t < ts[-1]:
            raise erro(f"{oque} fora de ordem")
        ts.append(t), lados.append(q[1])
    inter = [b - a for a, b in zip(ts, ts[1:])]
    dur = sum(i for i in inter if i <= PAUSA_MAXIMA)          # só conta o trabalho contínuo: dois toques longe um do outro não rendem nada
    if len(toques) < 3 or dur <= 0:
        return 0.0, 0.0
    alternancia = sum(1 for a, b in zip(lados, lados[1:]) if a != b) / (len(lados) - 1)
    media = sum(inter) / len(inter)
    cv = math.sqrt(sum((i - media) ** 2 for i in inter) / len(inter)) / media if media > 0 else 1.0
    freq = 1.0 / media if media > 0 else 99.0
    ritmo = 1.0 if 2.0 <= freq <= 8.0 else max(0.0, 1.0 - abs(freq - (2.0 if freq < 2.0 else 8.0)) / 1.0)
    parado = dur / max(1e-9, ts[-1] - ts[0])                   # fração do gesto em que realmente se trabalhou
    return dur, limitar((0.4 * alternancia + 0.3 * ritmo + 0.3 * (1.0 - min(1.0, cv))) * parado)


def defeito(codigo: str, etapa: str, gravidade: int, mensagem: str) -> dict[str, Any]:
    """Todo defeito aponta a etapa em que nasceu (profissao.md, regra 4). Gravidade: 1 leve, 2 médio, 3 grave."""
    return {"codigo": codigo, "etapa": etapa, "gravidade": gravidade, "mensagem": mensagem}
