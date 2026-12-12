"""Estouro da Dungeon (stampede).

Uma masmorra que fica lotada de monstros e sem conquista por muito tempo transborda: seus monstros
vazam para o campo de caça, em fúria, e o campo para de se regenerar. Antes disso a Guilda convoca
os aventureiros de poder alto (chamado emergencial, pago com orçamento próprio e limitado).

Estados por masmorra: calma -> alerta (chamado) -> estouro -> contido | dissipado.
- A pressão sobe 1 por dia com a masmorra cheia e o chefe vivo; cai 2 por dia se ela esvazia.
- Conquista (chefe abatido) zera a pressão e encerra o estouro.
- Se ninguém contém, o estouro se dissipa sozinho após `estouro_duracao_max` dias, deixando o campo
  devastado e a masmorra esvaziada: o mundo segue, o jogador nunca fica sem caminho.

Só olha contagens do território (MundoAberto): não conhece jogadores, classes nem estatísticas.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .bestiario import ZONAS_DE_MASMORRA, BESTIARIO, monstros_da_zona
from .cacada_livre import CAPACIDADE, MundoAberto
from .constituicao import CONSTITUICAO, Constituicao

CALMA, ALERTA, ESTOURO = "calma", "alerta", "estouro"


@dataclass
class EventoDeEstouro:
    dia: int
    zona: str
    tipo: str   # alerta | estouro | contido | dissipado | normalizado
    texto: str


@dataclass
class EstadoDaMasmorra:
    pressao: float = 0
    fase: str = CALMA
    inicio_do_estouro: int | None = None


@dataclass
class GestaoDeEstouro:
    c: Constituicao = CONSTITUICAO
    estados: dict[str, EstadoDaMasmorra] = field(default_factory=lambda: {z: EstadoDaMasmorra() for z in ZONAS_DE_MASMORRA})
    historico: list[EventoDeEstouro] = field(default_factory=list)
    estouros: int = 0

    def convocadas(self) -> list[str]:
        """Masmorras com chamado emergencial aberto (alerta ou estouro)."""
        return [z for z, e in self.estados.items() if e.fase in (ALERTA, ESTOURO)]

    def em_estouro(self) -> list[str]:
        return [z for z, e in self.estados.items() if e.fase == ESTOURO]

    def _capacidade(self, zona: str) -> int:
        return sum(CAPACIDADE[m.id] for m in monstros_da_zona(zona))

    def fechar_dia(self, dia: int, mundo: MundoAberto) -> list[EventoDeEstouro]:
        """Chamar uma vez por dia, depois das caçadas. Atualiza o território e devolve os eventos."""
        eventos: list[EventoDeEstouro] = []
        c = self.c
        for zona, e in self.estados.items():
            chefe = monstros_da_zona(zona, chefe=True)[0]
            conquistada = mundo.abates_do_dia.get(chefe.id, 0) > 0
            cap = self._capacidade(zona)
            cheia = mundo.populacao_da_zona(zona) / cap >= c.estouro_lotacao if cap else False
            if conquistada and e.fase == CALMA:
                e.pressao = 0   # conquista rotineira: só zera a pressão, sem barulho
            elif conquistada:
                eventos += self._encerrar(dia, zona, e, mundo, "contido" if e.fase == ESTOURO else "normalizado",
                                          "a masmorra foi conquistada")
            elif e.fase == ESTOURO:
                if mundo.populacao_da_zona(zona) / cap < c.estouro_contencao:
                    eventos += self._encerrar(dia, zona, e, mundo, "contido", "a horda foi contida")
                elif dia - e.inicio_do_estouro >= c.estouro_duracao_max:
                    eventos += self._dissipar(dia, zona, e, mundo)
                else:
                    self._devastar(mundo)
            else:
                e.pressao = e.pressao + 1 + 0.5 * mundo.mutacao.get(zona, 0) if cheia else max(0, e.pressao - 2)
                f = dict(c.estouro_escala_da_zona)[zona]
                dias_alerta, dias_estouro = c.estouro_dias_alerta * f, c.estouro_dias_estouro * f
                if e.pressao >= dias_estouro:
                    e.fase, e.inicio_do_estouro = ESTOURO, dia
                    self.estouros += 1
                    mundo.transbordando.add(zona)
                    mundo.campo_devastado = True
                    eventos.append(EventoDeEstouro(dia, zona, "estouro", f"A masmorra '{zona}' transborda: "
                                                   "monstros em fúria avançam sobre os campos de caça."))
                elif e.pressao >= dias_alerta and e.fase == CALMA:
                    e.fase = ALERTA
                    eventos.append(EventoDeEstouro(dia, zona, "alerta", f"A Guilda convoca aventureiros de poder alto: "
                                                   f"a masmorra '{zona}' está lotada e ninguém a conquista."))
                elif e.fase == ALERTA and e.pressao < dias_alerta:
                    e.fase = CALMA
                    eventos.append(EventoDeEstouro(dia, zona, "normalizado", f"O chamado para '{zona}' foi encerrado."))
        mundo.abates_do_dia.clear()
        self.historico += eventos
        return eventos

    def _devastar(self, mundo: MundoAberto) -> None:
        for m in BESTIARIO:
            if m.zona == "campo_aberto":
                mundo.atual[m.id] *= 1.0 - self.c.estouro_devastacao_diaria

    def _encerrar(self, dia: int, zona: str, e: EstadoDaMasmorra, mundo: MundoAberto, tipo: str, motivo: str):
        e.pressao, e.fase, e.inicio_do_estouro = 0, CALMA, None
        mundo.transbordando.discard(zona)
        mundo.campo_devastado = bool(mundo.transbordando)
        return [EventoDeEstouro(dia, zona, tipo, f"Fim do chamado em '{zona}': {motivo}.")]

    def _dissipar(self, dia: int, zona: str, e: EstadoDaMasmorra, mundo: MundoAberto):
        """Ninguém conteve: a horda se espalha e some. O campo fica vazio e a masmorra, esvaziada."""
        for m in monstros_da_zona(zona):
            if not m.chefe:
                mundo.atual[m.id] = CAPACIDADE[m.id] * 0.4
        for m in BESTIARIO:
            if m.zona == "campo_aberto":
                mundo.atual[m.id] = CAPACIDADE[m.id] * 0.3
        e.pressao, e.fase, e.inicio_do_estouro = 0, CALMA, None
        mundo.transbordando.discard(zona)
        mundo.campo_devastado = bool(mundo.transbordando)
        return [EventoDeEstouro(dia, zona, "dissipado", f"O estouro de '{zona}' se dissipa por conta própria, "
                                "deixando os campos devastados.")]
