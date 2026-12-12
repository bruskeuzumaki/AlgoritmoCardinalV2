"""Mutação evolutiva dos chefes de masmorra.

Inspirada na "Existence Evolution" de The Exiled Heavy Knight Knows How to Game the System: um chefe que
vive tempo demais sem ser desafiado, ou que devora aventureiros, evolui para uma forma mais forte e a
masmorra inteira fica mais difícil.

- As condições são SECRETAS: três sinais da própria masmorra (aventureiros caídos, tempo sem conquista,
  masmorra lotada) e a mutação exige `mutacao_condicoes_min` deles juntos. Nada disso aparece para o
  jogador nem para o Cardinal; só o resultado (o chefe com outro nome) é visível.
- Efeito: patamar do chefe e dos monstros comuns sobe por nível; o saque do chefe mutante rende rolagens
  extras (a sorte continua sendo a única regra de qualidade).
- Nível máximo na Constituição. Derrotar o chefe encerra a mutação: a masmorra volta ao normal, então ninguém
  fica barrado por ela.
- Mutação acelera o Estouro da Dungeon (a pressão cresce mais rápido).
Só enxerga contagens do território, como o estouro.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .bestiario import FORMAS_EVOLUIDAS, ZONAS_DE_MASMORRA, monstros_da_zona, nome_do_chefe
from .cacada_livre import CAPACIDADE, Expedicao, MundoAberto
from .constituicao import CONSTITUICAO, Constituicao


@dataclass
class EventoDeMutacao:
    dia: int
    zona: str
    tipo: str   # mutou | derrotado
    nivel: int
    texto: str


@dataclass
class _Sinais:
    mortes: float = 0.0
    dias_sem_conquista: int = 0
    dias_lotada: int = 0
    ultima_mutacao: int = -10 ** 6


@dataclass
class GestaoDeMutacao:
    c: Constituicao = CONSTITUICAO
    _sinais: dict[str, _Sinais] = field(default_factory=lambda: {z: _Sinais() for z in ZONAS_DE_MASMORRA})
    historico: list[EventoDeMutacao] = field(default_factory=list)

    def registrar(self, exp: Expedicao) -> None:
        """Só conta quantos caíram numa masmorra; quem eram não importa."""
        if exp.zona in self._sinais and exp.morreu:
            self._sinais[exp.zona].mortes += len(exp.membros)

    def _condicoes(self, s: _Sinais) -> int:
        c = self.c
        return ((s.mortes >= c.mutacao_mortes_limiar) + (s.dias_sem_conquista >= c.mutacao_dias_sem_conquista)
                + (s.dias_lotada >= c.mutacao_dias_lotada))

    def fechar_dia(self, dia: int, mundo: MundoAberto, rng: random.Random) -> list[EventoDeMutacao]:
        c, eventos = self.c, []
        for zona, s in self._sinais.items():
            chefe = monstros_da_zona(zona, chefe=True)[0]
            cap = sum(CAPACIDADE[m.id] for m in monstros_da_zona(zona))
            nivel = mundo.mutacao.get(zona, 0)
            if mundo.abates_do_dia.get(chefe.id, 0) > 0:      # conquista: tudo volta ao normal
                if nivel:
                    eventos.append(EventoDeMutacao(dia, zona, "derrotado", nivel,
                                                   f"{nome_do_chefe(chefe, nivel)} foi derrotado; a masmorra se acalma."))
                mundo.mutacao.pop(zona, None)
                s.mortes, s.dias_sem_conquista, s.dias_lotada = 0.0, 0, 0
                continue
            s.mortes = max(0.0, s.mortes - 0.25)               # a lembrança dos caídos decai
            s.dias_sem_conquista += 1
            s.dias_lotada = s.dias_lotada + 1 if mundo.populacao_da_zona(zona) / cap >= c.estouro_lotacao \
                else max(0, s.dias_lotada - 2)
            if (nivel < c.mutacao_nivel_max and self._condicoes(s) >= c.mutacao_condicoes_min
                    and dia - s.ultima_mutacao >= c.mutacao_intervalo_min and rng.random() < c.mutacao_chance_diaria):
                nivel += 1
                mundo.mutacao[zona] = nivel
                s.ultima_mutacao, s.mortes = dia, 0.0
                eventos.append(EventoDeMutacao(dia, zona, "mutou", nivel,
                                               f"O chefe de '{zona}' evolui: agora é {nome_do_chefe(chefe, nivel)}."))
        self.historico += eventos
        return eventos
