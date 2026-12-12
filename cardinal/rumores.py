"""Rumores do mundo: avisos sem números sobre o que acontece nas masmorras.

O jogador nunca vê pressão, dias nem limiares. Vê só frases vagas, e só sobre o que já é público:
masmorra enchendo (a Guilda chega a convocar por isso) e chefe que mudou depois de mutar.
Nunca fala das condições da mutação: elas continuam secretas.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .constituicao import CONSTITUICAO, Constituicao
from .estouro import ALERTA, CALMA, ESTOURO, GestaoDeEstouro
from .cacada_livre import MundoAberto

NOMES = {"dungeon": "a masmorra velha", "ruinas_antigas": "as Ruínas Antigas", "abismo_da_forja": "o Abismo da Forja",
         "coracao_da_forja": "o Coração da Forja"}

ENCHENDO = ("Caçadores comentam que {lugar} anda mais barulhenta que o normal.",
            "Dizem que, perto de {lugar}, o chão tremeu à noite.",
            "Mercadores evitam a estrada de {lugar}: ouviram rugidos que não eram de lobo.")
LOTADA = ("A Guilda murmura que {lugar} está prestes a transbordar.",
          "Ninguém quer voltar sozinho de {lugar}; as bestias parecem não caber mais lá dentro.")
TRANSBORDOU = ("Monstros de {lugar} foram vistos nos campos, em fúria.",)
ADAPTOU = ("Os monstros de {lugar} parecem aprender com quem os caça: estão mais ariscos.",)
MUDOU = ("Quem esteve em {lugar} jura que o chefe de lá já não é o mesmo.",)


@dataclass
class Rumores:
    c: Constituicao = CONSTITUICAO
    emitidos: list[tuple[int, str, str]] = field(default_factory=list)   # (dia, zona, texto)
    _ultimo: dict[tuple[str, str], int] = field(default_factory=dict)
    _nivel_visto: dict[str, int] = field(default_factory=dict)
    _adapt_visto: dict[str, int] = field(default_factory=dict)

    def _dizer(self, dia: int, zona: str, tipo: str, frases: tuple[str, ...], rng: random.Random, espera: int):
        if dia - self._ultimo.get((zona, tipo), -10 ** 6) < espera:
            return None
        self._ultimo[(zona, tipo)] = dia
        texto = rng.choice(frases).format(lugar=NOMES.get(zona, zona))
        self.emitidos.append((dia, zona, texto))
        return texto

    def do_dia(self, dia: int, estouro: GestaoDeEstouro, mundo: MundoAberto, rng: random.Random) -> list[str]:
        textos: list[str] = []
        escala = dict(self.c.estouro_escala_da_zona)
        for zona, e in estouro.estados.items():
            alerta = self.c.estouro_dias_alerta * escala[zona]
            if e.fase == ESTOURO:
                t = self._dizer(dia, zona, "transbordou", TRANSBORDOU, rng, 10)
            elif e.fase == ALERTA:
                t = self._dizer(dia, zona, "lotada", LOTADA, rng, 15)
            elif e.fase == CALMA and e.pressao >= 0.6 * alerta:
                t = self._dizer(dia, zona, "enchendo", ENCHENDO, rng, 20)
            else:
                t = None
            if t:
                textos.append(t)
            nivel = mundo.mutacao.get(zona, 0)
            if nivel > self._nivel_visto.get(zona, 0):
                t = self._dizer(dia, zona, "mudou", MUDOU, rng, 0)
                if t:
                    textos.append(t)
            self._nivel_visto[zona] = nivel
            adapt = mundo.adaptacao.get(zona, 0)
            if adapt > self._adapt_visto.get(zona, 0):
                t = self._dizer(dia, zona, "adaptou", ADAPTOU, rng, 0)
                if t:
                    textos.append(t)
            self._adapt_visto[zona] = adapt
        return textos
