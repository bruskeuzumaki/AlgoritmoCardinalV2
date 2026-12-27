"""Os ladrilhos do Andar que têm conteúdo, e a regra de quem passa de um para o outro.

O Andar é uma grade de ladrilhos de `mapa.LADO` metros (`mapa.ladrilho`). Só os que estão em mundos/<mundo>/andar1/ladrilhos.json existem para
quem joga: cada um é uma zona do servidor, com id próprio. O de origem, (0, 0), é o Andar de hoje e continua se chamando `campo_aberto`.
As coordenadas são sempre as globais do Andar, em metros: uma posição vale em qualquer zona, e a zona é só dona de um retângulo.

A regra da borda (decidida pelo autor em 22/12/2026):
- ladrilho sem conteúdo é fechado: a borda para quem chega nela, e ninguém entra no vazio; nos lados fechados ela vale `RECUO` (4 m) antes do fim do terreno;
- quem está em luta não cruza (como a fornalha: nunca no meio de uma luta), e bicho nunca cruza;
- quem atravessa de verdade só vai para um ladrilho que existe.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Optional

from . import acervo, andar, mapa, terreno

Ladrilho = mapa.Ladrilho
Ponto = tuple[float, float]
MARGEM = 0.05                       # m: onde se para dentro da borda quando ela está fechada
RECUO = 4.0                         # m: nos lados sem vizinho a borda vale 4 m antes do fim do terreno, porque a correção do servidor chega depois do passo do cliente (quem corre passava da beira e caía)
FAIXA = 1.0                         # m: onde há vizinho, só passa quem vai mais de 1 m além da linha; quem anda em cima dela não fica cruzando e voltando

FICA, PASSA, BARRA = "fica", "passa", "barra"


@dataclass(frozen=True)
class Existente:
    t: Ladrilho
    zona: str
    nome: str


_ID = re.compile(r"[a-z][a-z0-9_]*(:-?\d+,-?\d+)?")      # o id da zona vira chave e nome: letras minúsculas, números e _; zona de ladrilho novo: campo_aberto:1,0


def _carregar(dados: Any) -> tuple[Existente, ...]:
    fichas = acervo.fichas(dados.get("ladrilhos") if isinstance(dados, dict) else None, "ladrilho", {"t": list, "nome": str})
    feitos: list[Existente] = []
    for x in fichas:
        t = x["t"]
        if len(t) != 2 or not all(isinstance(n, int) and not isinstance(n, bool) for n in t):
            raise acervo.ErroNoAcervo(f"ladrilho {x['id']!r}: t são dois números inteiros, como [0, 0]; veio {t!r}")
        if not _ID.fullmatch(x["id"]) or not x["nome"].strip():
            raise acervo.ErroNoAcervo(f"ladrilho {x['id']!r}: o id usa letras minúsculas, números e _, e o nome não pode ficar vazio")
        feitos.append(Existente((t[0], t[1]), x["id"], x["nome"]))
    if len({e.t for e in feitos}) != len(feitos):
        raise acervo.ErroNoAcervo("ladrilho: dois ladrilhos no mesmo lugar")
    if len({terreno.arquivo_da_zona(e.zona) for e in feitos}) != len(feitos):
        raise acervo.ErroNoAcervo("ladrilho: dois ids dariam o mesmo arquivo de mapa (campo_aberto_1_0 e campo_aberto:1,0 são o mesmo nome)")
    if next((e.zona for e in feitos if e.t == mapa.ORIGEM), None) != "campo_aberto":
        raise acervo.ErroNoAcervo("ladrilho: o ladrilho (0, 0) tem de existir e se chamar campo_aberto")
    return tuple(feitos)


with acervo.conferindo("andar1/ladrilhos"):
    LADRILHOS = _carregar(acervo.ler("andar1/ladrilhos"))

def conferir_campos(regioes: dict[str, tuple], lugares: dict[str, tuple], existentes: tuple[Existente, ...] = LADRILHOS) -> None:
    """Os campos e os lugares de `regioes.json` são de zonas que existem, e nenhuma região tem o mesmo id em duas zonas (o conselho do campo conta por id)."""
    zonas = {e.zona for e in existentes}
    for nome, quais in (("regiões", regioes), ("lugares", lugares)):
        if torto := sorted(set(quais) - zonas):
            raise acervo.ErroNoAcervo(f"andar1/regioes.json: {nome} de zona que não existe em ladrilhos.json: {', '.join(torto)}")
    por_zona = {e.zona: e.t for e in existentes}
    for zona, rs in regioes.items():
        x0, z0, x1, z1 = retangulo(por_zona[zona])
        for r in rs:
            if not (x0 <= r.centro[0] - r.raio and r.centro[0] + r.raio <= x1 and z0 <= r.centro[1] - r.raio and r.centro[1] + r.raio <= z1):
                raise acervo.ErroNoAcervo(f"andar1/regioes.json: a região {r.id!r} não cabe no ladrilho de {zona} (x {x0:g} a {x1:g}, z {z0:g} a {z1:g}); as posições são as globais do Andar")
    for zona, ls in lugares.items():
        x0, z0, x1, z1 = retangulo(por_zona[zona])
        for _, nome, (x, z) in ls:
            if not (x0 <= x <= x1 and z0 <= z <= z1):
                raise acervo.ErroNoAcervo(f"andar1/regioes.json: o lugar {nome!r} não está no ladrilho de {zona} (x {x0:g} a {x1:g}, z {z0:g} a {z1:g}); as posições são as globais do Andar")
    ids = [r.id for rs in regioes.values() for r in rs]
    if len(ids) != len(set(ids)):
        raise acervo.ErroNoAcervo(f"andar1/regioes.json: id de região repetido entre zonas: {', '.join(sorted({i for i in ids if ids.count(i) > 1}))}")

_POR_T = {e.t: e for e in LADRILHOS}
_POR_ZONA = {e.zona: e for e in LADRILHOS}


def existe(t: Ladrilho) -> bool:
    return t in _POR_T


def nome_do(t: Ladrilho) -> str:
    return _POR_T[t].nome


def zona_do(t: Ladrilho) -> Optional[str]:
    return _POR_T[t].zona if t in _POR_T else None


def ladrilho_da_zona(zona: str) -> Optional[Ladrilho]:
    return _POR_ZONA[zona].t if zona in _POR_ZONA else None


def retangulo(t: Ladrilho) -> tuple[float, float, float, float]:
    """(x0, z0, x1, z1) em metros do Andar."""
    x0, z0 = mapa.canto_do(t)
    return x0, z0, x0 + mapa.LADO, z0 + mapa.LADO


LIMITE_MINIMO = 1000.0              # m: o menor limite de posição que o servidor aceita do cliente (o Andar de hoje cabe nele)
FOLGA_DO_LIMITE = 64.0              # m além do canto mais longe de um ladrilho que existe


def limite_do_mapa() -> float:
    """Até onde uma posição vinda do cliente pode ir, em x ou z. Acompanha os ladrilhos que existem: com só o (0, 0) fica nos 1000 m de sempre."""
    mais_longe = max((max(abs(c) for c in retangulo(e.t)) for e in _POR_T.values()), default=0.0)
    return max(LIMITE_MINIMO, mais_longe + FOLGA_DO_LIMITE)


def _firme(t: Ladrilho) -> tuple[float, float, float, float]:
    """O retângulo onde se pode pisar: o do ladrilho, puxado `RECUO` para dentro nos lados em que não há ladrilho vizinho."""
    x0, z0, x1, z1 = retangulo(t)
    i, j = t
    return (x0 + (0.0 if existe((i - 1, j)) else RECUO), z0 + (0.0 if existe((i, j - 1)) else RECUO),
            x1 - (0.0 if existe((i + 1, j)) else RECUO), z1 - (0.0 if existe((i, j + 1)) else RECUO))


def _para_dentro(pos: Ponto, t: Ladrilho) -> Ponto:
    x0, z0, x1, z1 = _firme(t)
    return min(max(pos[0], x0 + MARGEM), x1 - MARGEM), min(max(pos[1], z0 + MARGEM), z1 - MARGEM)


def conferir_andar(partes: dict[Ladrilho, andar.Parte], existentes: tuple[Existente, ...] = LADRILHOS) -> None:
    """As fornalhas e os veios de cada ladrilho ficam na área firme dele (onde se pisa, sem a faixa de recuo), e o ladrilho existe."""
    por_t = {e.t: e for e in existentes}
    for t, parte in partes.items():
        if t not in por_t:
            raise acervo.ErroNoAcervo(f"andar1: há fornalha ou veio no ladrilho {t}, que não está em ladrilhos.json")
        x0, z0, x1, z1 = _firme(t)
        arquivo = "andar.json" if t == mapa.ORIGEM else f"{terreno.arquivo_da_zona(por_t[t].zona)}.json"
        for oque, itens in (("a fornalha", parte.fornalhas), ("o veio", parte.veios)):
            for x in itens:
                if not (x0 <= x.pos[0] <= x1 and z0 <= x.pos[1] <= z1):
                    raise acervo.ErroNoAcervo(f"andar1/{arquivo}: {oque} {x.id!r} em {x.pos} está fora da área firme do ladrilho {t} (x {x0:g} a {x1:g}, z {z0:g} a {z1:g}); as posições são as globais do Andar")


conferir_campos(mapa.REGIOES, mapa.LUGARES)
conferir_andar(andar.PARTES)


def conferir(pos: Ponto, t: Ladrilho, em_luta: bool = False, bicho: bool = False) -> tuple[str, Any]:
    """Quem está no ladrilho `t` foi parar em `pos`. O que o servidor faz com ela:
    (FICA, pos): continua na zona; (PASSA, novo ladrilho): vai para a zona vizinha, no mesmo ponto; (BARRA, pos'): a borda para e a põe de volta dentro.
    `bicho`: criatura nunca cruza. Posição que não é número de verdade (vinda de cliente torto) é BARRA com None: quem chama fica com a última boa."""
    if not (math.isfinite(pos[0]) and math.isfinite(pos[1])):
        return BARRA, None
    novo = mapa.ladrilho(pos)
    if novo == t:
        x0, z0, x1, z1 = _firme(t)
        if x0 <= pos[0] <= x1 and z0 <= pos[1] <= z1:
            return FICA, pos
        return BARRA, _para_dentro(pos, t)             # nos últimos metros de um lado sem vizinho: o fim do terreno está perto demais
    if em_luta or bicho or not existe(novo):
        return BARRA, _para_dentro(pos, t)             # borda fechada: para na linha, sem faixa
    x0, z0, x1, z1 = retangulo(t)
    if x0 - FAIXA <= pos[0] < x1 + FAIXA and z0 - FAIXA <= pos[1] < z1 + FAIXA:
        return FICA, pos                               # a faixa só vale onde há para onde ir: quem anda em cima da linha não fica cruzando
    return PASSA, novo
