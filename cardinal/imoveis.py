"""Imóveis: casebre, casa e mansão. Um sumidouro de moedas com conforto, sem poder.

Cada jogador tem no máximo um imóvel, que pode melhorar de nível. O imóvel dá um depósito (a mochila de saque guarda
mais itens) e é a vitrine do jogador; não dá atributo, poder nem saque melhor. Pagam-se a compra (sai do mundo) e uma
manutenção diária. Se a manutenção atrasa, o conforto é suspenso, mas o imóvel nunca é tomado: basta pagar para voltar.

Não conhece classes nem estatísticas: só moedas e um id opaco de jogador.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .constituicao import CONSTITUICAO, Constituicao


@dataclass
class RegistroDeImoveis:
    c: Constituicao = CONSTITUICAO
    nivel: dict[str, int] = field(default_factory=dict)       # jogador -> 0 (sem imóvel) .. len(c.imoveis)
    atrasados: set[str] = field(default_factory=set)
    acumulo: dict[str, float] = field(default_factory=dict)
    moedas_de_compra: int = 0
    moedas_de_manutencao: int = 0

    def proximo(self, jogador: str) -> tuple | None:
        n = self.nivel.get(jogador, 0)
        return self.c.imoveis[n] if n < len(self.c.imoveis) else None

    def comprar(self, jogador: str, saldo: int) -> int:
        """Compra (ou melhora) o imóvel. Devolve o preço pago, 0 se não coube ou não há mais o que melhorar."""
        prox = self.proximo(jogador)
        if prox is None or saldo < prox[1]:
            return 0
        self.nivel[jogador] = self.nivel.get(jogador, 0) + 1
        self.moedas_de_compra += prox[1]
        return prox[1]

    def manutencao_do_dia(self, jogador: str, saldo: int) -> int:
        """Cobra a manutenção do dia. Sem saldo, atrasa (conforto suspenso) em vez de perder o imóvel."""
        n = self.nivel.get(jogador, 0)
        if n == 0:
            return 0
        custo = self.c.imoveis[n - 1][2]
        self.acumulo[jogador] = self.acumulo.get(jogador, 0.0) + custo   # custos fracionários se acumulam
        devido = int(self.acumulo[jogador] + 1e-9)
        if devido == 0:
            return 0
        if saldo >= devido:
            self.atrasados.discard(jogador)
            self.acumulo[jogador] -= devido
            self.moedas_de_manutencao += devido
            return devido
        self.acumulo[jogador] -= custo   # não acumula dívida: o conforto só fica suspenso
        self.atrasados.add(jogador)
        return 0

    def deposito_extra(self, jogador: str) -> int:
        n = self.nivel.get(jogador, 0)
        return 0 if n == 0 or jogador in self.atrasados else self.c.imoveis[n - 1][3]
