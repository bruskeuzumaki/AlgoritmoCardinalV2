"""O mapa: onde cada bicho vive, o que cada pessoa já viu e para onde uma missão aponta.

As REGIÕES são os campos de caça. Uma missão aceita marca a região inteira, nunca um ponto: diz para onde ir e deixa o procurar
para quem joga. O mapa de cada pessoa começa em branco e se desenha por onde ela anda. Lugar que ela não viu não aparece, e nada
aqui avisa que há algo a descobrir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from . import acervo, andar
from .bestiario import BESTIARIO
from .masmorra import BOCA
from .vestigios import VESTIGIOS

# o mapa do Andar inteiro: o canto sudoeste e o lado, em metros (a mesma imagem de gerar_terras.py)
CANTO, LADO = andar.CANTO, andar.LADO
CELULAS = 128
CELULA = LADO / CELULAS
VISTA = 17.0                      # m: até onde os olhos desenham dentro do vale
VISTA_NO_ABERTO = 46.0            # nas terras largas enxerga-se mais longe
MARCA = "a1:"                     # como começa um mapa desenhado nesta grade
_ANTIGA = ((-80.0, -40.0), 32, 5.0)        # a grade de quando só havia o vale: canto, células, tamanho
PONTOS_POR_REGIAO = 3
NOMES = {m.id: m.nome for m in BESTIARIO}


@dataclass(frozen=True)
class Regiao:
    id: str
    nome: str
    centro: tuple[float, float]
    raio: float
    nativo: str                   # quem vive ali


# Os campos e os lugares moram em mundos/<mundo>/andar1/regioes.json (decisão 5 da arquitetura).
_D = acervo.ler("andar1/regioes")
with acervo.conferindo("andar1/regioes"):
    REGIOES = {z: tuple(Regiao(r["id"], r["nome"], (float(r["centro"][0]), float(r["centro"][1])), float(r["raio"]), r["nativo"]) for r in rs) for z, rs in _D["regioes"].items()}


def _lugares(xs: list[dict[str, Any]]) -> tuple[tuple[str, str, tuple[float, float]], ...]:
    """`ref` aponta para o que já tem dono em outro arquivo: a boca da masmorra e os lugares do Andar."""
    saida: list[tuple[str, str, tuple[float, float]]] = []
    for x in xs:
        if x.get("ref") == "andar.lugares":
            saida.extend(andar.LUGARES)
        elif x.get("ref") == "masmorra.boca":
            saida.append((x["icone"], x["nome"], BOCA))
        elif "ref" in x:
            raise acervo.ErroNoAcervo(f"andar1/regioes.json: lugar {x.get('nome', '?')!r} aponta para {x['ref']!r}, que não existe")
        else:
            saida.append((x["icone"], x["nome"], (float(x["onde"][0]), float(x["onde"][1]))))
    return tuple(saida)


# (ícone, nome, onde). Os da vila todo mundo conhece; os outros só entram no mapa de quem passou por perto
with acervo.conferindo("andar1/regioes"):
    DA_VILA = _lugares(_D["da_vila"])
    LUGARES = {z: _lugares(xs) for z, xs in _D["lugares"].items()}


def onde(pos: tuple[float, float]) -> str:
    """O lugar em que alguém está, com um nome que serve para contar."""
    r = next((r for r in REGIOES["campo_aberto"] if math.dist(pos, r.centro) <= r.raio), None)
    if r is not None:
        return r.id
    if math.hypot(*pos) < 26:
        return "vila"
    if math.dist(pos, andar.LUGARES[0][2]) < 60:
        return "pouso"
    return "estrada" if min(andar.distancia(pos, c) for c in andar.CAMINHOS) < 7 else "ermo"


def regiao_de(monstro: str, zona: str) -> Optional[Regiao]:
    return next((r for r in REGIOES.get(zona, ()) if r.nativo == monstro), None)


def regioes_da_missao(aceito: dict[str, Any]) -> list[str]:
    """Para onde a missão aponta. Caçada sem bicho certo vale em qualquer campo da zona."""
    if aceito["tipo"] == "chegar":
        return [aceito["regiao"]]
    if aceito["tipo"] != "caca":
        return []
    return [r.id for r in REGIOES.get(aceito["zona"], ()) if not aceito.get("monstro") or r.nativo == aceito["monstro"]]


def publicas(zona: str) -> list[dict[str, Any]]:
    return [{"id": r.id, "nome": r.nome, "pos": list(r.centro), "raio": r.raio, "nativo": NOMES[r.nativo]} for r in REGIOES.get(zona, ())]


# --- o que a pessoa já viu: um bit por célula, linha 0 = sul, num número em hexadecimal ----------------------------
def celula(pos: tuple[float, float]) -> tuple[int, int]:
    return math.floor((pos[0] - CANTO[0]) / CELULA), math.floor((pos[1] - CANTO[1]) / CELULA)


def _bits(visto: str) -> int:
    """Lê o mapa guardado. O de antes das terras largas é passado para a grade nova: ninguém perde o que já desenhou."""
    if not visto:
        return 0
    if visto.startswith(MARCA):
        return int(visto[len(MARCA):], 16)
    antigo, v, (canto, n, lado) = int(visto, 16), 0, _ANTIGA
    for j in range(n):
        for i in range(n):
            if antigo >> (j * n + i) & 1:
                ci, cj = celula((canto[0] + (i + 0.5) * lado, canto[1] + (j + 0.5) * lado))
                v |= 1 << (cj * CELULAS + ci)
    return v


def _vista(pos: tuple[float, float]) -> float:
    x0, z0, x1, z1 = andar.VALE
    return VISTA if x0 <= pos[0] <= x1 and z0 <= pos[1] <= z1 else VISTA_NO_ABERTO


def olhar(visto: str, pos: tuple[float, float]) -> str:
    v, ate = _bits(visto), _vista(pos)
    ci, cj = celula(pos)
    alcance = math.ceil(ate / CELULA)
    for j in range(max(0, cj - alcance), min(CELULAS, cj + alcance + 1)):
        for i in range(max(0, ci - alcance), min(CELULAS, ci + alcance + 1)):
            centro = (CANTO[0] + (i + 0.5) * CELULA, CANTO[1] + (j + 0.5) * CELULA)
            if math.dist(centro, pos) <= ate:
                v |= 1 << (j * CELULAS + i)
    return f"{MARCA}{v:x}"


def viu(visto: str, pos: tuple[float, float]) -> bool:
    i, j = celula(pos)
    return 0 <= i < CELULAS and 0 <= j < CELULAS and bool(_bits(visto) >> (j * CELULAS + i) & 1)


def linhas(visto: str) -> list[str]:
    """Para o cliente: CELULAS textos de 0 e 1, do sul para o norte e do oeste para o leste."""
    v = format(_bits(visto), f"0{CELULAS * CELULAS}b")[::-1]
    return [v[j * CELULAS:(j + 1) * CELULAS] for j in range(CELULAS)]


def fartura(quantos: float) -> str:
    """O que se conta na Guilda sobre a caça de um lugar. Sem número: é boato de caçador."""
    return ("Os caçadores voltam de lá carregados." if quantos >= 8 else "Há caça, para quem procura." if quantos >= 3
            else "Quase não se vê mais nada por lá. O campo está cansado.")


def desenhar(zona: str, visto: str, vestigios_vistos: Iterable[str], fornalhas: Iterable[str] = (), ouvidos: Iterable[tuple] = ()) -> dict[str, Any]:
    """`ouvidos`: o que a informante contou e a pessoa ainda não foi ver (informante.no_mapa)."""
    vistos = set(vestigios_vistos)
    lugares = list(DA_VILA if zona == "campo_aberto" else ()) + [p for p in LUGARES.get(zona, ()) if viu(visto, p[2])]
    lugares += [("mp_vestigio", v.nome, v.pos) for v in VESTIGIOS if v.zona == zona and v.id in vistos]
    dela = set(andar.acesas(fornalhas))
    if zona == "campo_aberto":
        lugares += [("mp_fornalha" if f.id in dela else "mp_fornalha_fria", f.nome, f.pos) for f in andar.FORNALHAS if f.id in dela or viu(visto, f.pos)]
    lugares += list(ouvidos)
    return {"visto": linhas(visto), "lugares": [{"icone": i, "nome": n, "pos": list(p)} for i, n, p in lugares]}
