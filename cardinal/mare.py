"""Maré de Monstros: evento mundial nas zonas comuns de nivelamento.

Quando uma zona onde se sobe de nível (campo, masmorra, Ruínas) fica mortal demais por muito tempo, a Guilda
convoca uma maré: a zona se enche de monstros por poucos dias e quem luta em grupo ganha a reanimação (um aliado
de pé levanta quem caiu: sem derrota, sem desgaste da arma). Os veteranos são chamados para ajudar e recebem
bônus de moedas da Guilda; os novatos têm só o saque dos monstros. O XP de todos cai durante o evento, para não
virar power-leveling, e missões e contadores contam normalmente.

Só olha contagens agregadas por zona (saídas e derrotas): não conhece jogadores, classes nem estatísticas.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from .constituicao import CONSTITUICAO, Constituicao

ZONAS_COMUNS = ("campo_aberto", "dungeon", "ruinas_antigas")
FAIXA_DA_ZONA_COMUM = {"campo_aberto": 0, "dungeon": 1, "ruinas_antigas": 2}


@dataclass
class EventoDeMare:
    dia: int
    zona: str
    tipo: str   # mare | encerrada
    texto: str


@dataclass
class GestaoDeMare:
    c: Constituicao = CONSTITUICAO
    janela: dict[str, deque] = field(default_factory=dict)       # por zona: (saídas, derrotas) dos últimos dias
    hoje: dict[str, list[int]] = field(default_factory=dict)
    ativas: dict[str, int] = field(default_factory=dict)         # zona -> dia em que acaba
    ultima: dict[str, int] = field(default_factory=dict)
    historico: list[EventoDeMare] = field(default_factory=list)

    def registrar(self, zona: str, morreu: bool) -> None:
        if zona in ZONAS_COMUNS:
            h = self.hoje.setdefault(zona, [0, 0])
            h[0] += 1
            h[1] += 1 if morreu else 0

    def em_andamento(self) -> list[str]:
        return sorted(self.ativas)

    def mortalidade(self, zona: str) -> tuple[int, float]:
        j = self.janela.get(zona, ())
        saidas = sum(s for s, _ in j)
        return saidas, (sum(d for _, d in j) / saidas if saidas else 0.0)

    def fechar_dia(self, dia: int) -> list[EventoDeMare]:
        eventos: list[EventoDeMare] = []
        c = self.c
        for zona in ZONAS_COMUNS:
            j = self.janela.setdefault(zona, deque(maxlen=c.mare_janela_dias))
            j.append(tuple(self.hoje.get(zona, [0, 0])))
        self.hoje = {}
        for zona, fim in list(self.ativas.items()):
            if dia >= fim:
                del self.ativas[zona]
                eventos.append(EventoDeMare(dia, zona, "encerrada", "A maré de monstros recua."))
        for zona in ZONAS_COMUNS:
            if len(self.janela[zona]) < 7:   # sem dados suficientes não há sinal
                continue
            if zona in self.ativas or dia - self.ultima.get(zona, -10 ** 6) < c.mare_intervalo:
                continue
            saidas, taxa = self.mortalidade(zona)
            if saidas >= c.mare_saidas_min and taxa >= c.mare_mortalidade_min:
                self.ativas[zona] = dia + c.mare_duracao
                self.ultima[zona] = dia
                eventos.append(EventoDeMare(dia, zona, "mare", "Uma maré de monstros toma a região: a Guilda chama os aventureiros."))
        self.historico += eventos
        return eventos
