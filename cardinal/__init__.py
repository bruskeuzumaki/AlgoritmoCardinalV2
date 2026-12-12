"""Algoritmo Cardinal - protótipo do ciclo completo (Vila Piloto).

Camadas (de baixo para cima):
  1. constituicao  - regras imutáveis; o Cardinal só lê
  2. mundo         - simulação determinística (economia, facções)
  3. guilda        - gerador de pedidos a partir de necessidades do mundo
  4. telemetria    - eventos anonimizados, só com consentimento
  5. propostas     - automelhoria: o Cardinal sugere, o Admin decide
  + consequencias  - falhas reais e coletivas mudam o mundo
  + privacidade    - perfil do jogador fora do alcance do Cardinal
"""

__version__ = "0.1.0"
