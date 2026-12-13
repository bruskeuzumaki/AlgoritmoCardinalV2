"""O balanço do braço: a mesma lei para mouse, teclado, câmera e VR.

O servidor nunca acredita na velocidade que o cliente declara: ele a mede na trajetória da mão
(ou do martelo) e a limita pelo que um braço humano consegue.

Dois limites valem para qualquer dispositivo:
  - um teto absoluto (o braço não passa de certa velocidade);
  - o CURSO: para chegar a uma velocidade v a mão precisa percorrer pelo menos v² / (2·a), em que `a`
    é a aceleração que um braço consegue dar. Um peteleco curto de mouse, por mais rápido que seja na
    tela, não vira um golpe cheio: é preciso levantar o martelo (ou armar a espada) como no VR.

Assim um jogador de mouse e um de VR batem com a mesma força quando fazem o mesmo movimento, e
nenhum dispositivo tem um atalho que o outro não tem.
"""

from __future__ import annotations

import math

ACELERACAO_DO_BRACO = 60.0   # m/s²: o que um braço consegue acelerar uma lâmina ou um martelo


def limite_pelo_curso(curso: float) -> float:
    """Maior velocidade (m/s) alcançável percorrendo `curso` metros a partir do repouso."""
    return math.sqrt(2.0 * ACELERACAO_DO_BRACO * max(0.0, curso))
