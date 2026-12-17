"""O mapa: onde cada bicho vive, o que cada pessoa já viu e para onde uma missão aponta.

As REGIÕES são os campos de caça. Uma missão aceita marca a região inteira, nunca um ponto: diz para onde ir e deixa o procurar
para quem joga. O mapa de cada pessoa começa em branco e se desenha por onde ela anda. Lugar que ela não viu não aparece, e nada
aqui avisa que há algo a descobrir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from .bestiario import BESTIARIO
from .masmorra import BOCA
from .vestigios import VESTIGIOS

# o mapa do Campo Aberto: o canto sudoeste e o lado, em metros (a mesma imagem de gerar_cena.py --mapa)
CANTO, LADO = (-80.0, -40.0), 160.0
CELULAS = 32
CELULA = LADO / CELULAS
VISTA = 17.0                      # m: até onde os olhos desenham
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
                            Regiao("lombada", "Lombada de Ferro", (26.0, 57.0), 15.0, "javali_de_ferro"))}

# (ícone, nome, onde). Os da vila todo mundo conhece; os outros só entram no mapa de quem passou por perto
DA_VILA = (("mp_guilda", "Mestra da Guilda", (-4.5, 5.0)), ("mp_oficina", "Oficina", (7.6, 4.6)))
LUGARES = {"campo_aberto": (("mp_casa", "Chalé", (-13.5, 33.0)), ("mp_ruinas", "As ruínas", (6.0, 79.0)), ("mp_masmorra", "Depósito do Rei Golem", BOCA),
                            ("mp_capela", "A capela sem porta", (-18.0, -26.0)))}


def regiao_de(monstro: str, zona: str) -> Optional[Regiao]:
    return next((r for r in REGIOES.get(zona, ()) if r.nativo == monstro), None)


def regioes_da_missao(aceito: dict[str, Any]) -> list[str]:
    """Para onde a missão aponta. Caçada sem bicho certo vale em qualquer campo da zona."""
    if aceito["tipo"] != "caca":
        return []
    return [r.id for r in REGIOES.get(aceito["zona"], ()) if not aceito.get("monstro") or r.nativo == aceito["monstro"]]


def publicas(zona: str) -> list[dict[str, Any]]:
    return [{"id": r.id, "nome": r.nome, "pos": list(r.centro), "raio": r.raio, "nativo": NOMES[r.nativo]} for r in REGIOES.get(zona, ())]


# --- o que a pessoa já viu: um bit por célula, linha 0 = sul, num número em hexadecimal ----------------------------
def celula(pos: tuple[float, float]) -> tuple[int, int]:
    return math.floor((pos[0] - CANTO[0]) / CELULA), math.floor((pos[1] - CANTO[1]) / CELULA)


def olhar(visto: str, pos: tuple[float, float]) -> str:
    v = int(visto or "0", 16)
    ci, cj = celula(pos)
    alcance = math.ceil(VISTA / CELULA)
    for j in range(max(0, cj - alcance), min(CELULAS, cj + alcance + 1)):
        for i in range(max(0, ci - alcance), min(CELULAS, ci + alcance + 1)):
            centro = (CANTO[0] + (i + 0.5) * CELULA, CANTO[1] + (j + 0.5) * CELULA)
            if math.dist(centro, pos) <= VISTA:
                v |= 1 << (j * CELULAS + i)
    return f"{v:x}"


def viu(visto: str, pos: tuple[float, float]) -> bool:
    i, j = celula(pos)
    return 0 <= i < CELULAS and 0 <= j < CELULAS and bool(int(visto or "0", 16) >> (j * CELULAS + i) & 1)


def linhas(visto: str) -> list[str]:
    """Para o cliente: CELULAS textos de 0 e 1, do sul para o norte e do oeste para o leste."""
    v = int(visto or "0", 16)
    return ["".join("1" if v >> (j * CELULAS + i) & 1 else "0" for i in range(CELULAS)) for j in range(CELULAS)]


def fartura(quantos: float) -> str:
    """O que se conta na Guilda sobre a caça de um lugar. Sem número: é boato de caçador."""
    return ("Os caçadores voltam de lá carregados." if quantos >= 8 else "Há caça, para quem procura." if quantos >= 3
            else "Quase não se vê mais nada por lá. O campo está cansado.")


def desenhar(zona: str, visto: str, vestigios_vistos: Iterable[str]) -> dict[str, Any]:
    vistos = set(vestigios_vistos)
    lugares = list(DA_VILA if zona == "campo_aberto" else ()) + [p for p in LUGARES.get(zona, ()) if viu(visto, p[2])]
    lugares += [("mp_vestigio", v.nome, v.pos) for v in VESTIGIOS if v.zona == zona and v.id in vistos]
    return {"visto": linhas(visto), "lugares": [{"icone": i, "nome": n, "pos": list(p)} for i, n, p in lugares]}
