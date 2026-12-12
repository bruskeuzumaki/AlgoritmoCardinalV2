"""Forja em equipe: várias pessoas, uma peça.

Duas formas, mesmo contrato:
  - SessaoEmEquipe: jogadores reais mandam gestos com o nome do autor; o servidor
    confere se o autor é da equipe e guarda quem fez cada gesto.
  - forjar_em_equipe: artesãos simulados assumem papéis (fornalha, martelo,
    têmpera, acabamento) e passam a peça de mão em mão.

Passar a peça custa tempo (ela esfria), então equipe não é bônus grátis: só
compensa quando cada papel fica com quem faz aquilo melhor.
A divisão do crédito sai dos gestos de cada um, não da palavra de ninguém.
"""

from __future__ import annotations

import random
from typing import Any, Iterable, Mapping, Union

from .artesaos import (Artesao, _aquecer_ate, _martelar_ate_o_perfil, _reverter,
                       _temperar)
from .avaliacao import ItemForjado
from .sessao import ACOES_PERMITIDAS, ErroDeForja, Material, SessaoDeForja
from . import fisica as F

# Cada papel e o atributo que mais pesa nele.
PAPEIS = {
    "fornalha": "leitura_de_cor",     # aquece e vigia a cor
    "martelo": "precisao",           # leva o perfil à medida
    "tempera": "conhecimento",       # têmpera e revenimento
    "acabamento": "dedicacao",       # lixa, poli, afia
}

# Quanto cada etapa vale no crédito (soma 1.0). Martelar e temperar decidem a peça.
PESO_DA_ETAPA = {"aquecer": 0.15, "martelar": 0.35, "temperar": 0.20, "revenir": 0.15, "acabar": 0.15}
_ETAPA_DO_GESTO = {"aquecer": "aquecer", "esperar": "aquecer", "martelar": "martelar",
                   "temperar": "temperar", "normalizar": "temperar", "revenir": "revenir",
                   "acabar": "acabar"}
SEGUNDOS_DE_PASSAGEM = 4.0  # o tempo de passar a peça de uma pessoa para outra


def escalar(membros: Mapping[str, Artesao]) -> dict[str, str]:
    """Escolhe quem assume cada papel: o melhor no atributo do papel que ainda tem mão livre.

    Ninguém faz tudo numa equipe: cada pessoa assume no máximo ceil(4/n) papéis
    (duas pessoas -> dois papéis cada). Os papéis que mais decidem a peça são
    escolhidos primeiro. Sozinha, a pessoa faz tudo.
    """
    if not membros:
        raise ErroDeForja("equipe vazia")
    limite = -(-len(PAPEIS) // len(membros))
    carga = {m: 0 for m in membros}
    saida: dict[str, str] = {}
    for papel in ("martelo", "tempera", "fornalha", "acabamento"):
        livres = [m for m in membros if carga[m] < limite]
        escolhido = max(livres, key=lambda m: getattr(membros[m], PAPEIS[papel]))
        carga[escolhido] += 1
        saida[papel] = escolhido
    return saida


def creditos(autores: Iterable[tuple[str, str]]) -> dict[str, float]:
    """Divide 1.0 entre os autores. `autores` = [(etapa, autor)] um por gesto.

    O peso de cada etapa é repartido pela fração de gestos de cada autor nela.
    Etapas que não aconteceram (peça sem têmpera, por exemplo) têm o peso
    redistribuído entre as que aconteceram, para o total fechar em 1.0.
    """
    por_etapa: dict[str, dict[str, int]] = {}
    for etapa, autor in autores:
        por_etapa.setdefault(etapa, {}).setdefault(autor, 0)
        por_etapa[etapa][autor] += 1
    if not por_etapa:
        return {}
    total_peso = sum(PESO_DA_ETAPA[e] for e in por_etapa)
    saida: dict[str, float] = {}
    for etapa, contagem in por_etapa.items():
        n = sum(contagem.values())
        for autor, k in contagem.items():
            saida[autor] = saida.get(autor, 0.0) + PESO_DA_ETAPA[etapa] / total_peso * k / n
    return saida


class SessaoEmEquipe:
    """Jogadores reais forjando juntos. Só quem é da equipe pode mandar gestos."""

    def __init__(self, receita: dict[str, Any], material: Union[str, Material],
                 membros: Iterable[str]) -> None:
        self.membros = tuple(membros)
        if not self.membros or len(set(self.membros)) != len(self.membros):
            raise ErroDeForja("equipe inválida")
        self.sessao = SessaoDeForja(receita, material)
        self.autores: list[tuple[str, str]] = []  # (etapa, autor) por gesto
        self._ultimo: str | None = None

    def gesto(self, autor: str, acao: str, **args: Any) -> Any:
        if autor not in self.membros:
            raise ErroDeForja(f"{autor!r} não faz parte desta forja")
        if acao not in ACOES_PERMITIDAS:
            raise ErroDeForja(f"gesto não permitido: {acao!r}")
        if self._ultimo is not None and autor != self._ultimo and self.sessao.fase == "forja":
            self.sessao.esperar(SEGUNDOS_DE_PASSAGEM)  # a peça esfria na passagem
            self.autores.append(("aquecer", self._ultimo))
        n_antes = len(self.sessao.log)
        resultado = getattr(self.sessao, acao)(**args)
        if len(self.sessao.log) > n_antes:  # gesto recusado não deixa rastro
            self.autores.append((_ETAPA_DO_GESTO[acao], autor))
        self._ultimo = autor
        return resultado

    def finalizar(self) -> tuple[ItemForjado, dict[str, float]]:
        item = self.sessao.finalizar()
        return item, creditos(self.autores)


def forjar_em_equipe(receita: dict[str, Any], material: Union[str, Material],
                     membros: Mapping[str, Artesao], rng: random.Random,
                     max_golpes: int = 300) -> tuple[ItemForjado, SessaoDeForja, dict[str, float]]:
    """Equipe simulada. Devolve (item, sessão, crédito de cada membro, somando 1.0)."""
    papeis = escalar(membros)
    autores: list[tuple[str, str]] = []
    s = SessaoDeForja(receita, material)
    ultimo: list[str | None] = [None]

    def passar(a: str) -> Artesao:
        if ultimo[0] is not None and ultimo[0] != a and s.fase == "forja":
            s.esperar(SEGUNDOS_DE_PASSAGEM)
            autores.append(("aquecer", ultimo[0]))
        ultimo[0] = a
        return membros[a]

    def marcar(etapa: str, a: str, n_antes: int) -> None:
        autores.extend((etapa, a) for _ in range(len(s.log) - n_antes))

    a = papeis["fornalha"]
    art = passar(a)
    fole = 0.65 if rng.random() < art.conhecimento else rng.uniform(0.6, 1.0)
    n = len(s.log)
    _aquecer_ate(s, art, rng, "laranja", fole)
    marcar("aquecer", a, n)

    a = papeis["martelo"]
    art = passar(a)
    n = len(s.log)
    _martelar_ate_o_perfil(s, art, rng, fole, max_golpes)
    # o martelador também reaquece; esses gestos contam como dele, na etapa certa
    for g in s.log[n:]:
        autores.append((_ETAPA_DO_GESTO[g["acao"]], a))

    a = papeis["tempera"]
    art = passar(a)
    if receita["requer_tempera"]:
        n = len(s.log)
        _temperar(s, art, rng, fole)
        for g in s.log[n:]:
            autores.append((_ETAPA_DO_GESTO[g["acao"]], a))
        if not s.trincou:
            n = len(s.log)
            _reverter(s, art, rng)
            marcar("revenir", a, n)
    else:
        s.normalizar()
        autores.append(("temperar", a))

    if not s.trincou:
        a = papeis["acabamento"]
        art = passar(a)
        tempo = receita["tempo_acabamento"] * (0.4 + 0.7 * art.dedicacao)
        precisao = F.limitar(0.15 + 0.85 * art.precisao + rng.gauss(0.0, 0.05))
        s.acabar(tempo, precisao)
        autores.append(("acabar", a))
    return s.finalizar(), s, creditos(autores)
