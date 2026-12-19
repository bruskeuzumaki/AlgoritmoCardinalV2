"""Avaliação do frasco, com diagnóstico que aponta a ETAPA culpada (profissao.md, regra 4)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..oficio import defeito, limitar, qualidade_da_nota
from . import fisica as F
from .sessao import SessaoDeAlquimia

PESOS = {"moagem": 0.15, "dose": 0.25, "ordem": 0.10, "calor": 0.20, "mistura": 0.15, "repouso": 0.15}
QUEIMOU = 0.6            # daqui para cima o fundo queimou: o lote vira refugo
NOTA_DO_QUEIMADO = 25.0
NOTA_SEM_INGREDIENTE = 40.0
OLEO_BASE, OLEO_EXTRA, OLEO_QUEIMADO, OLEO_POR_RARIDADE = 0.20, 0.10, 0.10, 0.03   # quanto do fio o óleo devolve: o ofício dá um pouco a mais, nunca o essencial


def quanto_repara(nota: float, queimou: bool, raridade: int = 0) -> float:
    """Óleo de Lâmina: devolve OLEO_BASE do fio, até OLEO_EXTRA a mais pela nota e OLEO_POR_RARIDADE por degrau de raridade (índice). O lote queimado ainda serve, fraco."""
    if queimou:
        return OLEO_QUEIMADO
    return round(OLEO_BASE + OLEO_EXTRA * limitar((nota - 40.0) / 60.0, 0.0, 1.0) + OLEO_POR_RARIDADE * max(0, raridade), 3)


def preco_do_frasco(custo: int, nota: float, queimou: bool) -> int:
    """O que a Guilda paga: de metade a uma vez o que custariam os ingredientes vendidos soltos (nota 0 a 100). O lote queimado vale um quarto.
    Nunca mais que o custo: o frasco serve para usar, e vender os ingredientes pagaria o mesmo sem trabalho."""
    return max(1, round(custo * (0.25 if queimou else 0.5 + 0.5 * limitar(nota / 100.0, 0.0, 1.0))))


@dataclass
class Frasco:
    receita_id: str
    produto: str
    nota: float
    qualidade: str
    queimou: bool
    valor: int
    tempo_total: float
    partes: dict[str, float]                      # cada componente da nota, de 0 a 1
    defeitos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def codigos(self) -> list[str]:
        return [d["codigo"] for d in self.defeitos]

    def etapa_critica(self):
        graves = [d for d in self.defeitos if d["gravidade"] >= 2]
        pool = graves or self.defeitos
        return max(pool, key=lambda d: d["gravidade"])["etapa"] if pool else None


def _inversoes(real: list[str], certa: list[str]) -> int:
    pos = {k: i for i, k in enumerate(certa)}
    r = [pos[k] for k in real]
    return sum(1 for i in range(len(r)) for j in range(i + 1, len(r)) if r[i] > r[j])


def partes(s: SessaoDeAlquimia) -> dict[str, float]:
    itens, alvo = s.receita["itens"], s.receita["aquecer"]
    moagem = sum(1.0 - min(1.0, abs(s.fino(i["ingrediente"]) - i["textura"]) / 0.35) for i in itens) / len(itens)
    dose = sum(1.0 - min(1.0, abs(s.dose[i["ingrediente"]] - i["quantidade"]) / (0.6 * i["quantidade"])) for i in itens) / len(itens)
    faltou = len(itens) - len(s.ordem_real)
    ordem = 1.0 - 0.5 * min(1, _inversoes(s.ordem_real, s.ordem_certa)) - 0.5 * min(1, faltou)
    calor = limitar(s.na_janela / alvo["segundos"])
    util = s.mexeu
    mistura = limitar(util / s.receita["mexer_segundos"]) * (s.mexida_boa / util if util > 0 else 0.0)
    repouso = limitar(s.repouso / s.receita["repouso_segundos"])
    return {"moagem": moagem, "dose": dose, "ordem": max(0.0, ordem), "calor": calor, "mistura": mistura, "repouso": repouso}


def diagnosticar(s: SessaoDeAlquimia, p: dict[str, float]) -> list[dict[str, Any]]:
    d: list[dict[str, Any]] = []
    for i in s.receita["itens"]:
        k, nome = i["ingrediente"], s.ingredientes[i["ingrediente"]]["nome"]
        fino = s.fino(k)
        if k not in s.fino_ao_despejar:
            d.append(defeito("faltou", "dosar", 3, f"{nome} nem entrou no frasco."))
            continue
        if fino < i["textura"] - 0.2:
            d.append(defeito("grosso", "moer", 2 if fino < i["textura"] - 0.4 else 1, f"{nome} ficou grosso demais e não soltou o que tinha."))
        elif fino > i["textura"] + 0.2:
            d.append(defeito("po_demais", "moer", 1, f"{nome} foi moído além da conta: perdeu o corpo."))
        rel = (s.dose[k] - i["quantidade"]) / i["quantidade"]
        if rel < -0.2:
            d.append(defeito("dose_curta", "dosar", 2 if rel < -0.5 else 1, f"Faltou {nome} no frasco."))
        elif rel > 0.2:
            d.append(defeito("dose_longa", "dosar", 2 if rel > 0.5 else 1, f"Passou do ponto de {nome}."))
    if _inversoes(s.ordem_real, s.ordem_certa):
        d.append(defeito("ordem_trocada", "dosar", 2, "A ordem em que as coisas entraram estragou a mistura."))
    if p["calor"] < 0.7:
        d.append(defeito("calor_pouco", "aquecer", 2 if p["calor"] < 0.35 else 1, "O frasco não ficou tempo bastante no ponto das bolhas."))
    if s.queima - s.gruda > 0.05:
        d.append(defeito("passou_do_ponto", "aquecer", 3 if s.queima >= QUEIMOU else 2, "Ferveu e fumegou: o calor passou do ponto."))
    if s.gruda > 0.05:
        d.append(defeito("grudou", "mexer", 3 if s.queima >= QUEIMOU else 2, "O fundo grudou porque ficou quente sem ser mexido."))
    if s.mexeu > 0 and s.mexida_boa / s.mexeu < 0.6:
        d.append(defeito("mexida_irregular", "mexer", 1, "A mexida foi irregular: a mistura não ficou uniforme."))
    elif p["mistura"] < 0.6 and s.mexeu / s.receita["mexer_segundos"] < 0.6:
        d.append(defeito("pouca_mexida", "mexer", 2, "Mexeu pouco com o frasco quente."))
    if p["repouso"] < 0.6:
        d.append(defeito("sem_repouso", "descansar", 2 if p["repouso"] < 0.3 else 1, "Engarrafou sem deixar assentar: ficou turvo."))
    return d


def avaliar(s: SessaoDeAlquimia) -> Frasco:
    p = partes(s)
    base = sum(PESOS[k] * p[k] for k in PESOS)
    queimou = s.queima >= QUEIMOU
    nota = NOTA_DO_QUEIMADO * base if queimou else 100.0 * base * (1.0 - 0.8 * min(1.0, s.queima))
    if len(s.ordem_real) < len(s.receita["itens"]):
        nota = min(nota, NOTA_SEM_INGREDIENTE)           # esqueceu um ingrediente: não é mais a receita
    nota = round(limitar(nota, 0.0, 100.0), 1)
    r = s.receita
    valor = round(r["valor_base"] * (0.05 if queimou else 0.25 + 1.75 * (nota / 100.0) ** 2))
    return Frasco(r["id"], r["produto"], nota, qualidade_da_nota(nota), queimou, int(valor), round(s.tempo, 1),
                  {k: round(v, 3) for k, v in p.items()}, diagnosticar(s, p))
