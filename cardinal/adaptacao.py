"""Adaptação da masmorra: quem caça muito acima da faixa da zona faz os monstros se adaptarem.

Resposta ao estudo dos lendários (12/12/2026): com poucos jogadores muito fortes, o conteúdo se esgotava
(estouros e mutações sumiam, zonas de elite sem perigo). Agora o conteúdo acompanha quem o caça.

- Cada incursão em que TODO o grupo está `adaptacao_margem_de_faixas` faixas ou mais acima da zona soma 1
  ao "excesso" da masmorra; o excesso decai 3% ao dia.
- A cada `adaptacao_passo` de excesso, a masmorra ganha 1 nível de adaptação (máx. 3): patamar dos seus
  monstros +10% por nível e os comuns voltam 50% mais depressa por nível (a masmorra enche de novo e o
  Estouro da Dungeon continua possível). Quando os fortes param de aparecer, o excesso decai e o nível volta sozinho.
- Só vê faixas grossas (0 a 4), como a telemetria: não conhece jogadores, classes nem atributos.
- Não pune ninguém: quem caça na faixa certa nunca soma excesso.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .bestiario import ZONAS_DE_MASMORRA
from .cacada_livre import MundoAberto
from .constituicao import CONSTITUICAO, Constituicao

FAIXA_DA_ZONA = {"dungeon": 1, "ruinas_antigas": 2, "abismo_da_forja": 3, "coracao_da_forja": 4}


@dataclass
class EventoDeAdaptacao:
    dia: int
    zona: str
    nivel: int
    texto: str


@dataclass
class GestaoDeAdaptacao:
    c: Constituicao = CONSTITUICAO
    excesso: dict[str, float] = field(default_factory=lambda: {z: 0.0 for z in ZONAS_DE_MASMORRA})
    historico: list[EventoDeAdaptacao] = field(default_factory=list)

    def registrar(self, zona: str, faixas: list[int]) -> None:
        if zona in self.excesso and faixas and min(faixas) >= FAIXA_DA_ZONA[zona] + self.c.adaptacao_margem_de_faixas:
            self.excesso[zona] += 1.0

    def fechar_dia(self, dia: int, mundo: MundoAberto) -> list[EventoDeAdaptacao]:
        eventos = []
        for zona in self.excesso:
            self.excesso[zona] *= self.c.adaptacao_decaimento_diario
            novo = min(self.c.adaptacao_nivel_max, int(self.excesso[zona] // self.c.adaptacao_passo))
            antigo = mundo.adaptacao.get(zona, 0)
            if novo != antigo:
                mundo.adaptacao[zona] = novo
                if novo:
                    eventos.append(EventoDeAdaptacao(dia, zona, novo, f"A masmorra '{zona}' se adapta aos seus caçadores "
                                                     f"(nível {novo})."))
                else:
                    mundo.adaptacao.pop(zona, None)
        self.historico += eventos
        return eventos
