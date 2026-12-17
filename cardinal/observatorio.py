"""O observatório: o que as pessoas fazem no mundo de verdade, somado e sem nome, para o Cardinal ter o que ler.

Regras (docs/modulos/cardinal.md):
  - Sem consentimento, nada é anotado. Não existe "anota e depois esconde".
  - Guardam-se contagens por dia, nunca ações de alguém. Para saber quantas pessoas diferentes há numa contagem, usa-se um apelido
    cifrado com um sal que só vive na memória e muda todo dia: nem nós sabemos ligar um dia ao outro.
  - O que vem de companheiro de teste fica separado do que vem de gente.
  - Contagem de gente com poucas pessoas diferentes não sai em nenhum relatório.
Aqui só se junta e se lê; nada aqui muda o mundo. Quem opina com isto é o conselho (conselho.py), e quem decide é o autor.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from typing import Any, Callable, Iterable

from .constituicao import CONSTITUICAO

GENTE, TESTE = "gente", "teste"
TEMAS = ("tempo", "abate", "queda", "habilidade", "contrato", "forja", "fornalha", "viagem", "vestigio", "caravana", "gasto")
AMOSTRA_MINIMA = 30                     # antes disso, uma proporção não quer dizer nada
Chave = tuple[str, str, str, str]       # (dia de verdade, origem, tema, o quê)


class Observatorio:
    def __init__(self, hoje: Callable[[], str] = lambda: time.strftime("%Y-%m-%d")) -> None:
        self._hoje = hoje
        self._dia, self._sal = hoje(), secrets.token_bytes(16)
        self._novas: dict[Chave, list[float]] = {}          # [vezes, soma] desde a última vez que foram guardadas
        self._quem: dict[Chave, set[str]] = {}

    def notar(self, consentiu: str, pid: str, tema: str, oque: str, valor: float = 1.0) -> None:
        """`consentiu` é a origem (gente ou teste); vazio é quem não aceitou."""
        if consentiu not in (GENTE, TESTE) or tema not in TEMAS:
            return
        dia = self._hoje()
        if dia != self._dia:
            self._dia, self._sal, self._quem = dia, secrets.token_bytes(16), {}
        k = (dia, consentiu, tema, oque)
        c = self._novas.setdefault(k, [0.0, 0.0])
        c[0] += 1
        c[1] += valor
        self._quem.setdefault(k, set()).add(hmac.new(self._sal, pid.encode(), hashlib.sha256).hexdigest()[:12])

    def tirar(self) -> list[tuple[Any, ...]]:
        """(dia, origem, tema, o quê, vezes, soma, pessoas) do que ainda não foi guardado."""
        linhas = [(*k, int(n), round(s, 2), len(self._quem.get(k, ()))) for k, (n, s) in self._novas.items()]
        self._novas = {}
        return linhas


def resumir(linhas: Iterable[tuple[Any, ...]], origem: str = GENTE, k: int = CONSTITUICAO.k_anonimato) -> tuple[dict[str, dict[str, dict[str, float]]], int]:
    """Junta os dias. Devolve {tema: {o quê: {vezes, soma, pessoas}}} e quantas contagens foram omitidas por terem pouca gente.
    `pessoas` é o maior número visto num dia só: somar dias contaria a mesma pessoa duas vezes."""
    juntas: dict[tuple[str, str], dict[str, float]] = {}
    for _, de, tema, oque, vezes, soma, pessoas in linhas:
        if de != origem:
            continue
        c = juntas.setdefault((tema, oque), {"vezes": 0, "soma": 0.0, "pessoas": 0})
        c["vezes"] += vezes
        c["soma"] = round(c["soma"] + soma, 2)
        c["pessoas"] = max(c["pessoas"], pessoas)
    out: dict[str, dict[str, dict[str, float]]] = {}
    omitidas = 0
    for (tema, oque), c in sorted(juntas.items()):
        if origem == GENTE and c["pessoas"] < k:
            omitidas += 1
            continue
        out.setdefault(tema, {})[oque] = c
    return out, omitidas


def sinais(resumo: dict[str, dict[str, dict[str, float]]]) -> list[str]:
    """Para onde vale olhar. São perguntas, não respostas: quem conclui é uma pessoa."""
    out = []
    tempo, abate, queda = (resumo.get(t, {}) for t in ("tempo", "abate", "queda"))
    total = sum(c["soma"] for c in tempo.values())
    for lugar, c in queda.items():
        mortes, vitorias = c["vezes"], abate.get(lugar, {}).get("vezes", 0)
        if mortes + vitorias >= AMOSTRA_MINIMA and mortes / (mortes + vitorias) > 0.35:
            out.append(f"Em {lugar} se cai demais: {mortes:.0f} quedas para {vitorias:.0f} abates. Está difícil, ou mal avisado?")
    if total >= 3600:
        for lugar, c in tempo.items():
            if c["soma"] / total < 0.01:
                out.append(f"Quase ninguém fica em {lugar}. Falta motivo para ir, ou falta saber que existe?")
    contratos = resumo.get("contrato", {})
    for nome in sorted({x.split(":", 1)[1] for x in contratos}):
        aceitos, largados = (contratos.get(f"{q}:{nome}", {}).get("vezes", 0) for q in ("aceitou", "abandonou"))
        if aceitos >= AMOSTRA_MINIMA and largados / aceitos > 0.4:
            out.append(f"O contrato {nome} é muito abandonado ({largados:.0f} de {aceitos:.0f}).")
    usos = {h: c["vezes"] for h, c in resumo.get("habilidade", {}).items()}
    if sum(usos.values()) >= 5 * AMOSTRA_MINIMA:
        out += [f"A habilidade {h} quase não é usada." for h, n in usos.items() if n / sum(usos.values()) < 0.05]
    return out
