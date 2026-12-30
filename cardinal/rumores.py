"""Rumores do mundo: avisos sem números sobre o que acontece nas masmorras.

O jogador nunca vê pressão, dias nem limiares. Vê só frases vagas, e só sobre o que já é público:
masmorra enchendo (a Guilda chega a convocar por isso) e chefe que mudou depois de mutar.
Nunca fala das condições da mutação: elas continuam secretas.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Optional

from .bestiario import BESTIARIO, FORMAS_EVOLUIDAS
from .constituicao import CONSTITUICAO, Constituicao
from .estouro import ALERTA, CALMA, ESTOURO, GestaoDeEstouro
from .cacada_livre import MundoAberto
from .historia import BATIDA, CAMADAS

NOMES = {"dungeon": "a masmorra velha", "ruinas_antigas": "as Ruínas Antigas", "abismo_da_forja": "o Abismo da Forja",
         "coracao_da_forja": "o Coração da Forja"}

ENCHENDO = ("Caçadores comentam que há barulho demais vindo de {lugar}.",
            "Dizem que, perto de {lugar}, o chão tremeu à noite.",
            "Mercadores evitam a estrada de {lugar}: ouviram rugidos que não eram de lobo.")
LOTADA = ("A Guilda murmura que falta pouco para {lugar} transbordar.",
          "Ninguém quer voltar sozinho de {lugar}; as bestas parecem não caber mais lá dentro.")
TRANSBORDOU = ("Monstros de {lugar} foram vistos nos campos, em fúria.",)
ADAPTOU = ("Os monstros de {lugar} parecem aprender com quem os caça: estão mais ariscos.",)
MUDOU = ("Quem esteve em {lugar} jura que o chefe de lá já não é o mesmo.",)



def _contrair(texto: str) -> str:
    """'de as Ruínas' -> 'das Ruínas', 'em o Abismo' -> 'no Abismo' (só antes dos nomes das masmorras)."""
    for nome in NOMES.values():
        artigo, resto = nome.split(" ", 1)
        texto = texto.replace(f"de {artigo} {resto}", f"d{artigo} {resto}").replace(f"em {artigo} {resto}", f"n{artigo} {resto}")
    return texto


# --- a vitrine: o que da crônica chega à tela de quem joga ---------------------------------------------------------------
VISITAVEIS = ("campo_aberto", "dungeon")                       # onde já se pode ir: notícia de outro lugar não serve a ninguém ainda
_DE_LONGE = tuple(x for z, nome in NOMES.items() if z not in VISITAVEIS
                  for x in (f"'{z}'", nome.split(" ", 1)[1], *(f for m in BESTIARIO if m.zona == z and m.chefe for f in (m.nome, *FORMAS_EVOLUIDAS.get(m.id, ())))))
_PRIMEIRO = re.compile(r"Primeiro a derrotar ([^:]+): .+")
_CAIU = re.compile(r"^(Rei Golem\b.*) foi derrotado")
_CONTA = re.compile(r"^RUMOR \([^)]*\): ")


def para_a_tela(texto: str) -> Optional[str]:
    """A notícia como se conta a quem joga, ou nada se ela fala de um lugar aonde ainda não se vai.

    A crônica, o livro e a simulação ficam como estão: isto só escolhe e veste o que sai."""
    if any(x in texto for x in _DE_LONGE):
        return None
    texto = _CONTA.sub("", texto)
    if m := _PRIMEIRO.fullmatch(texto):                          # os heróis da simulação não têm nome de gente
        return f"Um grupo de aventureiros foi o primeiro a derrotar o {m[1]}."
    texto = _CAIU.sub(r"O \1 foi derrotado", texto).replace("agora é Rei", "agora é o Rei")
    texto = texto.replace("aventureiros de poder alto", "aventureiros experientes")
    for z, nome in NOMES.items():
        texto = texto.replace(f"a masmorra '{z}'", nome).replace(f"A masmorra '{z}'", nome[0].upper() + nome[1:]).replace(f"'{z}'", nome)
    return _contrair(texto)


ANTECEDENCIA_DA_BATIDA = 0.9   # fração da pressão do estouro a partir da qual o chão treme


@dataclass
class Rumores:
    c: Constituicao = CONSTITUICAO
    emitidos: list[tuple[int, str, str]] = field(default_factory=list)   # (dia, zona, texto)
    _ultimo: dict[tuple[str, str], int] = field(default_factory=dict)
    _nivel_visto: dict[str, int] = field(default_factory=dict)
    _adapt_visto: dict[str, int] = field(default_factory=dict)

    def _dizer(self, dia: int, zona: str, tipo: str, frases: tuple[str, ...], rng: random.Random, espera: int,
              lugar: str = ""):
        if dia - self._ultimo.get((zona, tipo), -10 ** 6) < espera:
            return None
        self._ultimo[(zona, tipo)] = dia
        texto = _contrair(rng.choice(frases).format(lugar=lugar or NOMES.get(zona, zona)))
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
        return textos + self._da_historia(dia, estouro)

    def _da_historia(self, dia: int, estouro: GestaoDeEstouro) -> list[str]:
        """A Batida, pouco antes de um estouro, e os rumores em camadas (ver historia.py).

        Usa um sorteio próprio, derivado do dia: contar histórias não muda o rumo da simulação."""
        rng = random.Random(f"historia:{dia}")
        textos: list[str] = []
        escala = dict(self.c.estouro_escala_da_zona)
        for zona, e in estouro.estados.items():
            if e.fase == ALERTA and e.pressao >= ANTECEDENCIA_DA_BATIDA * self.c.estouro_dias_estouro * escala[zona]:
                t = self._dizer(dia, f"historia:{zona}", f"batida:{zona}", BATIDA, rng, 20, NOMES.get(zona, zona))
                if t:
                    textos.append(t)
        ultimo = max((d for d, z, _ in self.emitidos if z == "historia"), default=-10 ** 6)
        if dia - ultimo < 5:
            return textos
        for camada, frases, a_cada in CAMADAS:
            if rng.random() < 1.0 / a_cada:
                recentes = {x for _, z, x in self.emitidos[-12:] if z == "historia"}
                novas = tuple(f for f in frases if f not in recentes)
                t = self._dizer(dia, "historia", camada, novas or frases, rng, 3)
                if t:
                    textos.append(t)
                break                                  # no máximo um rumor de história por dia
        return textos
