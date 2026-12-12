"""Habilidades: o que cada classe permite fazer em combate.

Três tipos, de propósito:
  - combate: do especialista; não gasta recurso de forja e vale com qualquer arma.
  - oficio:  habilidade de ferreiro de efeito pequeno em combate (ler a arma).
  - hibrida: poder que vem da MAESTRIA DA FORJA: só funciona com a arma que o próprio
             personagem forjou, gasta "calor da forja" e cresce com a raridade e a
             qualidade dessa arma.

O ferreiro lutador perde do especialista no combate puro, e ganha onde pode usar a
própria obra e o calor da forja. As potências abaixo são marcas de calibração; o teto
total vem da Constituição (`habilidade_potencia_max`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Habilidade:
    id: str
    nome: str
    tipo: str                         # "combate" | "oficio" | "hibrida"
    potencia: float                   # bônus de poder (somado ao multiplicador 1.0)
    custo_calor: float = 0.0
    exige_obra_propria: bool = False  # só vale com arma forjada pelo próprio personagem
    arma_minima: Optional[str] = None  # raridade mínima da arma (qualquer arma)
    gesto: Optional[str] = None       # gesto da VR que a ativa (a validar no simulador de combate)


_H = [
    # --- ferreiro (ofício e híbridas) ---
    Habilidade("olho_de_ferreiro", "Olho de Ferreiro", "oficio", 0.10, 0.0, True),
    Habilidade("brasa_na_lamina", "Brasa na Lâmina", "hibrida", 0.35, 12.0, True, gesto="golpe_de_brasa"),
    Habilidade("martelo_de_batalha", "Martelo de Batalha", "hibrida", 0.60, 20.0, True, gesto="golpe_de_martelo"),
    Habilidade("forja_de_campo", "Forja de Campo", "hibrida", 0.90, 30.0, True, gesto="forja_de_campo"),
    # --- guerreiro (especialista) ---
    Habilidade("golpe_firme", "Golpe Firme", "combate", 0.25, gesto="corte_firme"),
    Habilidade("investida", "Investida", "combate", 0.50, gesto="investida"),
    Habilidade("lamina_ressoante", "Lâmina Ressoante", "combate", 0.85, gesto="lamina_ressoante"),
    Habilidade("juramento_de_aco", "Juramento de Aço", "combate", 1.30, gesto="juramento"),
    # --- linhagem: forjador de guerra (cruza as duas árvores) ---
    Habilidade("tempera_em_batalha", "Têmpera em Batalha", "hibrida", 0.55, 25.0, True, gesto="tempera_em_batalha"),
    Habilidade("golpe_de_forja", "Golpe de Forja", "hibrida", 1.10, 40.0, True, gesto="golpe_de_forja"),
    Habilidade("heranca_da_forja_primordial", "Herança da Forja Primordial", "hibrida", 1.80, 60.0, True,
               gesto="heranca_primordial"),
    # --- linhagem: guardião do aço (o combatente que entende de equipamento) ---
    Habilidade("olhar_do_armeiro", "Olhar do Armeiro", "combate", 0.45, 0.0, arma_minima="incomum", gesto="olhar"),
    Habilidade("couraca_de_ferro", "Couraça de Ferro", "combate", 0.80, 0.0, arma_minima="rara", gesto="couraca"),
    Habilidade("lamina_eterna", "Lâmina Eterna", "combate", 1.40, 0.0, arma_minima="epica", gesto="lamina_eterna"),
]
HABILIDADES: dict[str, Habilidade] = {h.id: h for h in _H}
