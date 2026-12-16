"""Sessão de forja: o ferreiro age por GESTOS, o servidor simula.

Cada método é um gesto que um cliente VR (ou um NPC) pode produzir:
aquecer, martelar(posição, força), temperar(meio), revenir(cor), acabar...

Todo gesto fica num log serializável. Como a simulação é determinística, o
servidor pode REPRODUZIR o log e chegar ao mesmo item (ver `reproduzir`): é a
verificação autoritativa que impede um cliente de declarar uma espada perfeita
sem ter forjado.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Union

from . import fisica as F


@dataclass(frozen=True)
class Material:
    nome: str
    carbono: float   # % em massa
    pureza: float    # 0..1
    qualidade: float  # 0..1: define o TETO de qualidade do item


MATERIAIS = {
    "ferro_bruto": Material("ferro_bruto", 0.20, 0.70, 0.55),
    "ferro_refinado": Material("ferro_refinado", 0.30, 0.90, 0.75),
    "aco": Material("aco", 0.70, 0.92, 0.95),
}

ACOES_PERMITIDAS = ("aquecer", "esperar", "martelar", "temperar", "normalizar", "revenir", "acabar")
LIMITE_SEGUNDOS = 600.0


class ErroDeForja(Exception):
    """Gesto inválido: argumento fora do domínio ou fora de hora."""


def _numero(nome: str, valor: Any, lo: float, hi: float, lo_aberto: bool = False) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ErroDeForja(f"{nome} deve ser um número finito")
    if valor < lo or valor > hi or (lo_aberto and valor == lo):
        raise ErroDeForja(f"{nome} fora do intervalo ({lo}, {hi}]" if lo_aberto else f"{nome} fora de [{lo}, {hi}]")
    return float(valor)


class SessaoDeForja:
    def __init__(self, receita: dict[str, Any], material: Union[str, Material]) -> None:
        self.receita = receita
        self.material = MATERIAIS[material] if isinstance(material, str) else material
        self.n = len(receita["perfil_alvo"])
        self.T = F.T_AMBIENTE
        self.tempo = 0.0
        self.espessura = [1.0] * self.n
        self.carbono = self.material.carbono
        self.tensao = 0.0
        self.fissuras = 0.0
        self.queima = 0.0
        self.grao = 0.0
        self.golpes = 0
        self.golpes_frios = 0
        self.dureza = F.dureza_recozida(self.carbono)
        self.tenacidade = F.tenacidade_base(self.carbono)
        self.acabamento = 0.0
        self.fase = "forja"  # forja -> fria -> acabada
        self.temperada = False
        self.revenida = False
        self.austenitizou = None  # None = não temperou; True/False = resultado
        self.risco_de_tempera = 0.0
        self.trincou = False
        self.severidade_usada = None
        self.T_na_tempera = None
        self.log: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # utilidades
    # ------------------------------------------------------------------
    def _inercia(self) -> float:
        return max(0.3, self.receita["massa_kg"]) ** 0.5

    def _exigir_forja(self, gesto: str) -> None:
        if self.fase != "forja":
            raise ErroDeForja(f"'{gesto}' só é possível enquanto a peça está na forja (fase atual: {self.fase})")

    def _avancar(self, dt: float, na_forja: bool, fole: float = 0.0) -> None:
        passos = max(1, math.ceil(dt / F.PASSO))
        h = dt / passos
        inercia = self._inercia()
        k_ar, k_forja = F.K_AR / inercia, F.K_FORJA / inercia
        T_forja = F.temperatura_da_forja(fole)
        for _ in range(passos):
            if na_forja:
                self.T = F.aquecer_rumo(self.T, T_forja, h, k_forja)
                if self.T > F.T_QUEIMA:
                    self.queima += (self.T - F.T_QUEIMA) / 100.0 * 0.04 * h
                if self.T > 950.0:
                    perda = 0.0002 * h * (self.T - 950.0) / 100.0
                    self.carbono = max(0.02, self.carbono - perda)
            else:
                self.T = F.esfriar(self.T, h, k_ar)
        self.tempo += dt

    def _registrar(self, acao: str, **args: Any) -> None:
        self.log.append({"acao": acao, **args})

    # ------------------------------------------------------------------
    # o que o ferreiro percebe
    # ------------------------------------------------------------------
    def cor(self) -> str:
        return F.cor_aparente(self.T)

    def perfil(self) -> list[float]:
        return list(self.espessura)

    # ------------------------------------------------------------------
    # gestos na forja
    # ------------------------------------------------------------------
    def aquecer(self, segundos: float, fole: float = 0.6) -> None:
        """Põe a peça no fogo. O fole define quão quente o fogo pode ficar."""
        self._exigir_forja("aquecer")
        s = _numero("segundos", segundos, 0.0, LIMITE_SEGUNDOS, lo_aberto=True)
        f = _numero("fole", fole, 0.0, 1.0)
        self._registrar("aquecer", segundos=s, fole=f)
        self._avancar(s, True, f)

    def esperar(self, segundos: float) -> None:
        """Tira a peça do fogo e deixa esfriar ao ar."""
        self._exigir_forja("esperar")
        s = _numero("segundos", segundos, 0.0, LIMITE_SEGUNDOS, lo_aberto=True)
        self._registrar("esperar", segundos=s)
        self._avancar(s, False)

    def martelar(self, posicao: float, forca: float, pausa: float = 1.0, rende: float = 1.0) -> dict[str, Any]:
        """Um golpe. `posicao` 0..1 ao longo da peça; `forca` 0..1.
        `pausa`: segundos que o golpe consome (1 s para os artesãos simulados; 0 na forja ao vivo,
        em que o relógio real do jogador já conta o tempo entre os golpes).
        `rende`: quanto o golpe molda a mais que o de um artesão simulado."""
        self._exigir_forja("martelar")
        p = _numero("posicao", posicao, 0.0, 1.0)
        f = _numero("forca", forca, 0.0, 1.0, lo_aberto=True)
        pz = _numero("pausa", pausa, 0.0, 5.0)
        re = _numero("rende", rende, 0.5, 3.0)
        if re != 1.0:
            self._registrar("martelar", posicao=p, forca=f, pausa=pz, rende=re)
        elif pz == 1.0:
            self._registrar("martelar", posicao=p, forca=f)
        else:
            self._registrar("martelar", posicao=p, forca=f, pausa=pz)
        w = F.trabalhabilidade(self.T)
        cor = self.cor()
        for i in range(self.n):
            centro = (i + 0.5) / self.n
            g = math.exp(-(((centro - p) / 0.09) ** 2))
            self.espessura[i] = max(0.05, self.espessura[i] * (1.0 - 0.12 * re * f * w * g))
        self.golpes += 1
        if w < 0.3:
            self.golpes_frios += 1
            self.tensao += 0.05 * f * (1.0 - w)
            if self.T < F.T_FRIO and f > 0.4:
                self.fissuras += 0.12 * f
        if self.queima > 0.3 and f > 0.6:
            self.fissuras += 0.05  # ferro queimado esfarela
        if pz > 0:
            self._avancar(pz, False)
        return {"trabalhabilidade": round(w, 3), "cor": cor}

    # ------------------------------------------------------------------
    # tratamentos
    # ------------------------------------------------------------------
    def _desuniformidade(self) -> float:
        media = sum(self.espessura) / self.n
        var = sum((e - media) ** 2 for e in self.espessura) / self.n
        return math.sqrt(var) / media if media > 0 else 0.0

    def temperar(self, meio: str) -> dict[str, Any]:
        """Mergulha a peça quente. Endurece se estava acima da temperatura crítica."""
        self._exigir_forja("temperar")
        if meio not in F.SEVERIDADE_DO_MEIO:
            raise ErroDeForja(f"meio desconhecido: {meio!r}")
        self._registrar("temperar", meio=meio)
        self._avancar(1.5, False)  # o transporte até o banho também esfria
        C = self.carbono
        Tc = F.temperatura_critica(C)
        sev = F.SEVERIDADE_DO_MEIO[meio]
        self.severidade_usada = sev
        self.T_na_tempera = self.T
        self.austenitizou = self.T >= Tc
        if self.austenitizou:
            e = F.limitar(sev / F.severidade_necessaria(C))
            self.grao = F.limitar((self.T - Tc - 150.0) / 250.0)
        else:
            e = 0.0
        recozida = F.dureza_recozida(C)
        self.dureza = recozida + e * (F.dureza_maxima(C) - recozida)
        self.tenacidade = (F.tenacidade_base(C) * (1.0 - F.fragilidade_da_tempera(C) * e)
                           * (1.0 - 0.4 * self.grao) * (1.0 - 0.5 * min(1.0, self.queima)))
        risco = 0.0
        if self.austenitizou:
            choque = 0.2 if self.T > Tc + 250.0 else 0.0
            risco = (sev * (0.25 + 0.9 * C) * (0.6 + 2.0 * self._desuniformidade())) + choque
        risco += 0.6 * self.tensao + 0.4 * self.fissuras + 0.3 * min(1.0, self.queima)
        self.risco_de_tempera = risco
        if risco >= 1.0:
            self.trincou = True
        else:
            self.fissuras += max(0.0, risco - 0.6) * 0.5
        self.temperada = True
        self.T = 60.0
        self.fase = "fria"
        return {"endurecimento": round(e, 3), "risco": round(risco, 3), "trincou": self.trincou}

    def normalizar(self) -> None:
        """Deixa esfriar lentamente (sem têmpera): peça macia, tenaz, sem tensões."""
        self._exigir_forja("normalizar")
        self._registrar("normalizar")
        self.dureza = F.dureza_recozida(self.carbono)
        self.grao *= 0.3
        self.tenacidade = F.tenacidade_base(self.carbono) * (1.0 - 0.5 * min(1.0, self.queima))
        self.tensao *= 0.2
        self.T = F.T_AMBIENTE
        self.fase = "fria"

    def revenir(self, cor: str, segundos: float = 60.0) -> dict[str, Any]:
        """Reaquece a peça temperada até a cor do óxido: alivia a fragilidade."""
        if self.fase != "fria" or not self.temperada:
            raise ErroDeForja("só se reveni peça já temperada e fria")
        if self.revenida:
            raise ErroDeForja("a peça já foi revenida")
        if cor not in F.CORES_DE_REVENIMENTO:
            raise ErroDeForja(f"cor de revenimento desconhecida: {cor!r}")
        s = _numero("segundos", segundos, 0.0, LIMITE_SEGUNDOS, lo_aberto=True)
        self._registrar("revenir", cor=cor, segundos=s)
        if self.trincou:
            self.revenida = True
            return {"alivio": 0.0}
        temp = F.CORES_DE_REVENIMENTO[cor]
        a = F.limitar((temp - 150.0) / 450.0) * F.limitar(s / 60.0, 0.3, 1.0)
        C = self.carbono
        self.dureza -= a * (self.dureza - F.dureza_recozida(C))
        tenacidade_alvo = (F.tenacidade_base(C) * (1.0 - 0.4 * self.grao)
                           * (1.0 - 0.5 * min(1.0, self.queima)))
        self.tenacidade += a * 0.9 * (tenacidade_alvo - self.tenacidade)
        self.tensao *= (1.0 - a)
        self.revenida = True
        return {"alivio": round(a, 3)}

    def acabar(self, segundos: float, precisao: float) -> None:
        """Lixar, polir, afiar. `precisao` 0..1 é a qualidade do gesto."""
        if self.fase != "fria":
            raise ErroDeForja("só se acaba a peça fria (depois de temperar ou normalizar)")
        s = _numero("segundos", segundos, 0.0, LIMITE_SEGUNDOS, lo_aberto=True)
        p = _numero("precisao", precisao, 0.0, 1.0)
        self._registrar("acabar", segundos=s, precisao=p)
        ideal = self.receita["tempo_acabamento"]
        self.acabamento = min(1.0, self.acabamento + p * s / ideal)
        self.fase = "acabada"

    # ------------------------------------------------------------------
    def finalizar(self):
        """Encerra a sessão e avalia o item. Peça ainda na forja é normalizada."""
        if self.fase == "forja":
            self.normalizar()
        from .avaliacao import avaliar
        return avaliar(self)


def reproduzir(receita: dict[str, Any], material: Union[str, Material],
               acoes: Iterable[dict[str, Any]]) -> SessaoDeForja:
    """Re-executa um log de gestos. Só aceita gestos da lista permitida."""
    s = SessaoDeForja(receita, material)
    for a in acoes:
        a = dict(a)
        nome = a.pop("acao", None)
        if nome not in ACOES_PERMITIDAS:
            raise ErroDeForja(f"gesto não permitido: {nome!r}")
        getattr(s, nome)(**a)
    return s
