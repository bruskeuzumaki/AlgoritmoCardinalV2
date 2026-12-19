"""A sessão de alquimia: o estado do frasco e o que cada gesto faz com ele.

Mesmo molde da forja: gestos validados, relógio do jogador, reprodução do zero. Quem avança o tempo é `ao_vivo.reproduzir`;
aqui só se muda o estado. Nada de sorteio: o mesmo conjunto de gestos dá sempre o mesmo frasco.
"""

from __future__ import annotations

from typing import Any

from . import fisica as F

ETAPAS = ("moer", "dosar", "aquecer", "mexer", "descansar")
SEM_MEXER_MAX = 8.0       # s com o fundo quente e sem mexer, e ele começa a grudar
GRUDA_POR_SEGUNDO = 0.02
QUEIMA_POR_GRAU = 1.0 / 40.0


class ErroDeAlquimia(Exception):
    """Gesto inválido: ingrediente que não é da receita, ou fora de hora."""


class SessaoDeAlquimia:
    def __init__(self, receita: dict[str, Any], ingredientes: dict[str, dict[str, Any]]) -> None:
        self.receita = receita
        self.ingredientes = ingredientes                       # id -> ficha (dureza, nome)
        self.itens = {i["ingrediente"]: i for i in receita["itens"]}
        self.ordem_certa = [i["ingrediente"] for i in receita["itens"]]
        self.T = F.T_AMBIENTE
        self.nivel = 0.0
        self.tempo = 0.0
        self.trabalho = {k: 0.0 for k in self.itens}           # segundos de mão boa moendo
        self.fino_ao_despejar: dict[str, float] = {}           # o quanto estava fino quando foi para o frasco
        self.dose = {k: 0.0 for k in self.itens}
        self.ordem_real: list[str] = []
        self.queima = 0.0
        self.gruda = 0.0                                       # a parte da queima que veio de não mexer
        self.na_janela = 0.0
        self.mexeu = 0.0                                       # segundos de mexida com o frasco quente
        self.mexida_boa = 0.0                                  # esses segundos, pesados pela precisão
        self.parou_de_mexer_em = -1e9
        self.aqueceu = False
        self.repouso = 0.0
        self.pronta = False

    # --- tempo ------------------------------------------------------------------------------
    @property
    def volume(self) -> float:
        return sum(self.dose.values())

    def avancar(self, dt: float, mexendo: bool = False) -> None:
        """Passa `dt` segundos com a chama como está."""
        alvo = self.receita["aquecer"]
        while dt > 1e-9:
            p = min(dt, F.PASSO)
            self.T = F.temperatura(self.T, p, self.nivel)
            self.tempo += p
            if self.volume > 0:
                if self.T > F.T_QUEIMA:
                    self.queima += (self.T - F.T_QUEIMA) * QUEIMA_POR_GRAU * p
                parado = not mexendo and self.tempo - self.parou_de_mexer_em > SEM_MEXER_MAX
                if parado and self.T >= alvo["de"]:
                    self.queima += GRUDA_POR_SEGUNDO * p
                    self.gruda += GRUDA_POR_SEGUNDO * p
                if alvo["de"] <= self.T <= alvo["ate"]:
                    self.na_janela += p
                    self.aqueceu = True
                if self.nivel == 0 and self.aqueceu:
                    self.repouso += p
            dt -= p
        if mexendo:
            self.parou_de_mexer_em = self.tempo

    # --- gestos -----------------------------------------------------------------------------
    def _do_frasco(self, ing: str) -> dict[str, Any]:
        if ing not in self.itens:
            raise ErroDeAlquimia("isso não entra nesta receita")
        return self.itens[ing]

    def _aberta(self) -> None:
        if self.pronta:
            raise ErroDeAlquimia("o frasco já foi fechado")

    def chama(self, nivel: float) -> None:
        self._aberta()
        self.nivel = nivel

    def moer(self, ing: str, segundos: float, precisao: float) -> None:
        self._aberta()
        self._do_frasco(ing)
        if ing in self.fino_ao_despejar:
            raise ErroDeAlquimia("isso já foi para o frasco: não dá mais para moer")
        self.trabalho[ing] += segundos * precisao

    def fino(self, ing: str) -> float:
        return self.fino_ao_despejar.get(ing, F.moagem(self.trabalho[ing], self.ingredientes[ing]["dureza"]))

    def despejar(self, ing: str, segundos: float) -> None:
        self._aberta()
        self._do_frasco(ing)
        if ing not in self.fino_ao_despejar:
            self.fino_ao_despejar[ing] = self.fino(ing)
            self.ordem_real.append(ing)
        self.dose[ing] += F.TAXA_DE_DESPEJO * segundos
        if self.dose[ing] > F.DOSE_MAXIMA + 1e-9:
            raise ErroDeAlquimia("o frasco não cabe mais disso")

    def mexer(self, segundos: float, precisao: float) -> None:
        """Os segundos já passaram em `avancar(mexendo=True)`; aqui só se conta o que valeu."""
        self._aberta()
        if self.volume <= 0:
            raise ErroDeAlquimia("não há o que mexer: o frasco está vazio")
        if self.T >= self.receita["aquecer"]["de"] - 10.0:
            self.mexeu += segundos
            self.mexida_boa += segundos * precisao

    def fechar(self) -> None:
        self._aberta()
        self.pronta = True
