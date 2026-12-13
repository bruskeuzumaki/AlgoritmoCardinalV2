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
    hospedes: dict[str, list[str]] = field(default_factory=dict)   # dono do solar -> companheiros hospedados
    nomes: dict[str, str] = field(default_factory=dict)       # nome que o dono dá ao solar (marco no mapa)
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

    def eh_solar(self, jogador: str) -> bool:
        return self.nivel.get(jogador, 0) >= len(self.c.imoveis) and jogador not in self.atrasados

    def nomear(self, jogador: str, nome: str) -> None:
        if self.nivel.get(jogador, 0) < len(self.c.imoveis):
            raise ValueError("só o solar vira marco no mapa")
        self.nomes[jogador] = nome

    def marcos_no_mapa(self) -> list[str]:
        """Solares em dia aparecem no mapa pelo nome que o dono deu (nunca pelo id do jogador)."""
        return sorted(self.nomes.get(j, f"Solar nº {i + 1}") for i, j in enumerate(sorted(self.nivel))
                      if self.eh_solar(j))

    def hospedar(self, dono: str, convidado: str) -> bool:
        """Sede do grupo: o dono de um solar em dia hospeda companheiros de grupo (até o limite). Só conforto."""
        lista = self.hospedes.setdefault(dono, [])
        if (dono == convidado or not self.eh_solar(dono) or convidado in lista
                or len(lista) >= self.c.imovel_sede_max):
            return False
        lista.append(convidado)
        return True

    def sair_da_sede(self, dono: str, convidado: str) -> None:
        if convidado in self.hospedes.get(dono, []):
            self.hospedes[dono].remove(convidado)

    def hospedado_em_dia(self, jogador: str) -> bool:
        return any(jogador in lista and self.eh_solar(dono) for dono, lista in self.hospedes.items())

    def deposito_extra(self, jogador: str) -> int:
        n = self.nivel.get(jogador, 0)
        proprio = 0 if n == 0 or jogador in self.atrasados else self.c.imoveis[n - 1][3]
        return proprio + (self.c.imovel_deposito_do_convidado if self.hospedado_em_dia(jogador) else 0)
