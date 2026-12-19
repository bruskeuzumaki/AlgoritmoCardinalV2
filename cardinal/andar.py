"""O desenho do primeiro Andar: estradas, rio, fornalhas, lugares e campos de caça, em metros do servidor (x leste, z norte).

O vale da vila é a cabeceira norte. A estrada desce para o sul por quase um quilômetro até o Pouso das Três Fumaças. Quem desenha a
paisagem (cliente-unreal/Fonte/gerar_terras.py) e quem cuida das regras leem daqui; nada disso se repete em outro lugar.

As FORNALHAS são a viagem rápida, e ela se conquista andando: quem acende uma volta a ela, de qualquer outra acesa.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

Ponto = tuple[float, float]

CANTO: Ponto = (-512.0, -904.0)        # o canto sudoeste das terras
LADO = 1024.0
VALE = (-80.0, -40.0, 80.0, 120.0)     # o vale da vila, que tem terreno próprio (x0, z0, x1, z1)

ESTRADA: tuple[Ponto, ...] = ((-7, -36), (-9, -62), (-10, -95), (4, -130), (30, -168), (58, -215), (66, -262), (46, -312), (30, -362), (8, -410), (-30, -462),
                              (-58, -520), (-52, -580), (-26, -634), (4, -684), (20, -720))
OESTE: tuple[Ponto, ...] = ((30, -168), (-20, -182), (-82, -204), (-150, -240), (-214, -252), (-268, -236))
LESTE: tuple[Ponto, ...] = ((30, -362), (70, -392), (138, -414), (212, -452), (274, -506), (322, -552))
LAGO: tuple[Ponto, ...] = ((-58, -520), (-118, -548), (-190, -576), (-250, -618), (-286, -646))
CAMINHOS = (ESTRADA, OESTE, LESTE, LAGO)

RIO: tuple[Ponto, ...] = ((-512, -318), (-430, -338), (-350, -312), (-270, -336), (-190, -372), (-110, -356), (-40, -340), (30, -350), (110, -332), (190, -300), (280, -322), (370, -366), (440, -352), (512, -372))
PONTE: Ponto = (35.4, -345.6)          # onde a estrada cruza o rio
CASEBRE: tuple[Ponto, float] = ((35.0, -150.0), -12.0)          # a casa de quem joga, junto da encruzilhada: centro e giro (0 = entrada ao sul)
SOLEIRA: Ponto = (33.0, -153.4)        # onde se pisa diante da entrada dela
OLHO_DAGUA: tuple[Ponto, float] = ((-322.0, -676.0), 38.0)      # o lago: centro e raio


@dataclass(frozen=True)
class Fornalha:
    id: str
    nome: str
    pos: Ponto
    texto: str                          # o que se sente ao acendê-la


FORNALHAS = (
    Fornalha("vila", "Fornalha da Vila", (-3.5, -8.5),
             "Esta nunca apagou. A vila se reveza para alimentá-la, e ninguém sabe dizer quem começou a escala."),
    Fornalha("encruzilhada", "Fornalha da Encruzilhada", (40.0, -160.0),
             "O carvão pega de primeira, como se esperasse. Por um instante o calor chega de longe, e você sabe, sem saber como, que a da vila sentiu."),
    Fornalha("vigia", "Fornalha do Vigia", (-258.0, -228.0),
             "A fuligem desenha, por dentro, a mão de quem a acendeu da última vez. É maior que a sua. Bem maior."),
    Fornalha("pedreira", "Fornalha da Pedreira", (312.0, -540.0),
             "Alguém deixou a lenha arrumada e a isca seca, com cuidado, para quem viesse depois. A poeira em cima tem séculos."),
    Fornalha("lago", "Fornalha do Olho d'Água", (-276.0, -634.0),
             "O fogo sobe e a água do lago treme em círculos, de dentro para fora. Depois se aquieta."),
    Fornalha("pouso", "Fornalha do Pouso", (9.0, -706.0),
             "Três chaminés, um fogo só. Do povoado vem um silêncio, e depois uma porta que se abre."),
)
A_DA_VILA = "vila"

@dataclass(frozen=True)
class Veio:
    id: str
    nome: str
    pos: Ponto
    texto: str                          # o que se sente ao pôr a mão na rocha
    reserva: float                      # quanto ferro há quando está cheio
    volta: float                        # quanto volta por dia do mundo
    rico: float                         # chance de uma pedra sair melhor que as outras


# Os veios são do mundo, não de quem passa: o que um tira, o outro não encontra. Volta com os dias.
VEIOS = (
    Veio("encruzilhada", "Veio da Encruzilhada", (58.0, -176.0),
         "Raso, quase à flor da terra. Alguém já tirou daqui, e há muito tempo: a marca da picareta está arredondada de musgo.",
         18.0, 6.0, 0.04),
    Veio("vigia", "Veio do Vigia", (-246.0, -214.0),
         "A rocha tem fendas retas demais para serem do acaso. Dizem que o Vigia Cego batia aqui, para escutar o que respondia.",
         24.0, 7.0, 0.06),
    Veio("pedreira", "Veio da Pedreira", (326.0, -558.0),
         "Fundo, e quente por dentro. A pedra solta lascas pretas que cheiram a forja, como se a rocha tivesse lembrado de ser ferro.",
         36.0, 10.0, 0.12),
)

ALCANCE = 4.2                           # m: perto o bastante para acender ou partir
VISTA = 60.0                            # m: de onde se enxerga uma fornalha no mapa

# (ícone, nome, onde): entram no mapa de quem passou por perto
LUGARES = (("mp_casa", "Pouso das Três Fumaças", (20.0, -740.0)), ("mp_ruinas", "Torre do Vigia Cego", (-284.0, -244.0)),
           ("mp_ruinas", "A Pedreira Calada", (336.0, -566.0)), ("mp_casa", "Ponte do Meio", PONTE),
           ("mp_casa", "Casebre da Encruzilhada", CASEBRE[0]))


def _de(fid: Any) -> Optional[Fornalha]:
    return next((f for f in FORNALHAS if f.id == fid), None)


def acesas(dela: Iterable[str]) -> list[str]:
    """As que esta pessoa pode usar. A da vila é de todos."""
    dela = set(dela)
    return [f.id for f in FORNALHAS if f.id == A_DA_VILA or f.id in dela]


def ao_alcance(pos: Ponto) -> Optional[Fornalha]:
    perto = min(FORNALHAS, key=lambda f: math.dist(f.pos, pos))
    return perto if math.dist(perto.pos, pos) <= ALCANCE else None


def veio_ao_alcance(pos: Ponto) -> Optional[Veio]:
    perto = min(VEIOS, key=lambda v: math.dist(v.pos, pos))
    return perto if math.dist(perto.pos, pos) <= ALCANCE else None


def na_soleira(pos: Ponto) -> bool:
    return math.dist(SOLEIRA, pos) <= ALCANCE


def chegada(f: Fornalha) -> Ponto:
    """Quem viaja aparece diante da boca do fogo, do lado sul."""
    return (f.pos[0], f.pos[1] - 2.8)


def distancia(p: Ponto, linha: tuple[Ponto, ...]) -> float:
    """De um ponto até uma estrada ou o rio."""
    menor = math.inf
    for (ax, az), (bx, bz) in zip(linha, linha[1:]):
        dx, dz = bx - ax, bz - az
        k = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - az) * dz) / (dx * dx + dz * dz)))
        menor = min(menor, math.hypot(p[0] - ax - k * dx, p[1] - az - k * dz))
    return menor
