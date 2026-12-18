"""O mapa: onde cada bicho vive, o que cada pessoa já viu e para onde uma missão aponta.

As REGIÕES são os campos de caça. Uma missão aceita marca a região inteira, nunca um ponto: diz para onde ir e deixa o procurar
para quem joga. O mapa de cada pessoa começa em branco e se desenha por onde ela anda. Lugar que ela não viu não aparece, e nada
aqui avisa que há algo a descobrir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from . import andar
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


REGIOES = {"campo_aberto": (Regiao("baixada", "Baixada Mansa", (2.0, 28.0), 13.0, "coelho_chifrudo"),
                            Regiao("mata", "Mata do Uivo", (-25.0, 52.0), 15.0, "lobo_cinzento"),
                            Regiao("lombada", "Lombada de Ferro", (26.0, 57.0), 15.0, "javali_de_ferro"),
                            Regiao("charneca", "Charneca do Vento", (-96.0, -140.0), 30.0, "coelho_chifrudo"),
                            Regiao("barranco", "Barranco Vermelho", (166.0, -214.0), 34.0, "javali_de_ferro"),
                            Regiao("bosque", "Bosque das Mães", (-176.0, -446.0), 38.0, "lobo_cinzento"),
                            Regiao("dentes", "Dentes de Ferro", (170.0, -560.0), 34.0, "javali_de_ferro"),
                            Regiao("campina", "Campina do Pouso", (118.0, -690.0), 32.0, "coelho_chifrudo"),
                            Regiao("cinzal", "Cinzal", (-130.0, -730.0), 36.0, "lobo_cinzento"))}

# (ícone, nome, onde). Os da vila todo mundo conhece; os outros só entram no mapa de quem passou por perto
DA_VILA = (("mp_guilda", "Mestra da Guilda", (-4.5, 5.0)), ("mp_oficina", "Oficina", (7.6, 4.6)))
LUGARES = {"campo_aberto": (("mp_casa", "Chalé", (-13.5, 33.0)), ("mp_ruinas", "As ruínas", (6.0, 79.0)), ("mp_masmorra", "Depósito do Rei Golem", BOCA),
                            ("mp_capela", "A capela sem porta", (-18.0, -26.0)), *andar.LUGARES)}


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
