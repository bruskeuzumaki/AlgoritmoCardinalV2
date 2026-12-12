"""Jogadores simulados (testadores sintéticos).

Representam o MUNDO REAL, não o Cardinal: o Cardinal nunca vê estes atributos
(habilidade, paciência), só os eventos anonimizados que a Telemetria grava.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Iterator


@dataclass
class JogadorSimulado:
    id: str
    habilidade: float
    paciencia: float
    atividade: float
    consente: bool

    @classmethod
    def sortear(cls, indice: int, rng: random.Random, taxa_consentimento: float = 0.8) -> "JogadorSimulado":
        return cls(
            id=f"jogador-{indice:03d}",
            habilidade=rng.uniform(0.25, 0.9),
            paciencia=rng.uniform(0.4, 1.0),
            atividade=rng.uniform(0.2, 0.5),
            consente=rng.random() < taxa_consentimento,
        )

    def ativo_hoje(self, rng: random.Random, multiplicador: float = 1.0) -> bool:
        return rng.random() < self.atividade * multiplicador

    def prob_aceitar(self, recompensa: int, etapas: dict[str, dict]) -> float:
        esforco = 1 + sum(e["distancia"] + e["dificuldade"] for e in etapas.values())
        atratividade = recompensa / (25.0 * esforco)
        return max(0.0, min(0.9, 0.15 * atratividade))

    def tentar(self, etapas: dict[str, dict], rng: random.Random) -> Iterator[dict[str, Any]]:
        """Gera os resultados etapa a etapa; para no primeiro abandono ou falha."""
        nomes = list(etapas)
        total = 0.0
        for i, nome in enumerate(nomes):
            e = etapas[nome]
            p_abandono = 0.05 + 0.80 * e["distancia"] * (1.1 - self.paciencia)
            p_falha = min(0.9, e["dificuldade"] * (1 - self.habilidade) * 1.5)
            duracao = round(3 + 25 * e["distancia"] + rng.uniform(0, 5), 1)
            total += duracao
            percebida = round(max(0.0, min(1.0, e["dificuldade"] + rng.uniform(-0.15, 0.15))), 2)
            r = rng.random()
            if r < p_abandono:
                yield {"tipo": "abandonou", "etapa": nome, "duracao": duracao, "percebida": percebida}
                return
            if r < p_abandono + p_falha:
                yield {"tipo": "falhou", "etapa": nome, "duracao": duracao, "percebida": percebida}
                return
            yield {"tipo": "concluiu_etapa", "etapa": nome, "duracao": duracao, "percebida": percebida}
        yield {"tipo": "concluiu", "etapa": None, "duracao": round(total, 1), "percebida": None}
